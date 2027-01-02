"""Os trilhos da mina: dormentes de madeira velha, dois trilhos de ferro gasto e
a brita embaixo. É só desenho, rente ao chão. O canal do bloco pesado, que é do
jogo, está em plates.rail e não tem dormente.

Quem põe cada peça no lugar é o MineTrack. A folha tem, em casas:

- as retas em pé, na primeira linha, e as deitadas, na segunda, com o cruzamento ao lado;
- as pontas, na terceira: quatro quebradas e quatro que entram no tablado do meio da sala
  (emblems.plank_deck);
- as curvas de cada raio, quatro de lado a lado, com as chaves embaixo: uma linha das que
  saem da via deitada e outra das que saem da via em pé;
- os desvios em S de uma, duas e três casas para o lado, aos pares, os deitados e os em pé.
"""

import math

import numpy as np

from . import palette
from .ground import T, Rng, fbm

# Do meio da via ao meio de cada trilho, meio dormente e de um ao outro.
GAUGE = 10.5
SLEEPER = 19.0
STEP = 16.0
STRAIGHTS = 4
# O canto, na folha, das curvas de cada raio e dos desvios de cada largura, em casas. Um
# desvio anda SWAY casas.
CURVES = {1: (10, 0), 2: (0, 3)}
LEVEL_SWAYS = {1: (10, 4.5), 2: (10, 6.5), 3: (10, 9.5)}
UPRIGHT_SWAYS = {1: (0, 10.5), 2: (4, 10.5), 3: (10, 13.5)}
CROSSING = (4, 0)
SWAY = 4
SHEET = (17.5, 18)
# Do meio do tablado até onde entram os trilhos que vêm pelas pontas das tábuas. Os de cima e os
# de baixo param na beira dele.
RIM = 65
# Na chave, até onde o dormente da reta se estica para levar também os trilhos da curva.
SHARED = 40.0


def shift(mask, down, right=0):
    """A máscara empurrada. O que entra pela borda repete a borda, como a via
    que segue na peça do lado."""
    rows = np.clip(np.arange(mask.shape[0]) - down, 0, mask.shape[0] - 1)
    columns = np.clip(np.arange(mask.shape[1]) - right, 0, mask.shape[1] - 1)
    return mask[np.ix_(rows, columns)]


def tone(mask, base):
    """O tom de cada ponto de uma peça baixa, com luz de cima e da esquerda."""
    lit = mask & ~(shift(mask, 1) & shift(mask, 0, 1))
    dark = mask & ~(shift(mask, -1) & shift(mask, 0, -1))
    return base + (lit & ~dark).astype(int) - (dark & ~lit).astype(int)


def paint(image, mask, index, ramp, alpha=255):
    colors = np.array(palette.ramp(ramp), np.uint8)
    index = np.clip(np.broadcast_to(index, mask.shape), 0, len(colors) - 1)
    image[mask, :3] = colors[index[mask]]
    image[mask, 3] = np.maximum(image[mask, 3], alpha)


def rails(image, across, ends=None):
    """Os dois trilhos, com o topo gasto pelas rodas e a sombra embaixo."""
    ends = np.ones(across.shape, bool) if ends is None else ends
    mask = (np.abs(np.abs(across) - GAUGE) <= 1.5) & ends
    rust = fbm(across.shape, tuple(s // 8 for s in across.shape), 4, 2) > 0.64
    paint(image, (shift(mask, 2, 1) | shift(mask, 1, 1)) & ~mask, 0, "mine_wall")
    index = tone(mask, 3)
    index[index == 2] = 1
    paint(image, mask, index, "iron")
    paint(image, mask & rust, tone(mask, 1), "orange")


class Line:
    """Um trecho de via, da brita aos trilhos. along anda por ele, e across vai de um lado
    ao outro. inside é o pedaço do desenho em que ele está."""

    def __init__(self, along, across, seed, length=T, inside=None, broken=False):
        self.along, self.across, self.length, self.broken = along, across, length, broken
        self.inside = np.ones(along.shape, bool) if inside is None else inside
        self.rng = Rng(seed)
        self.count = round(length / STEP)
        self.step = length / self.count
        self.order = np.clip(np.floor(along / self.step), 0, self.count - 1).astype(int)
        self.grain = fbm(along.shape, tuple(max(1, s // 12) for s in along.shape), seed + 1, 3)

    def pick(self, low, high):
        """Um número sorteado para cada dormente."""
        return (low + (high - low) * self.rng.rand(self.count))[self.order]

    def bed(self, image):
        """Brita: o chão mais escuro em volta, de beirada irregular, e pedrinhas. Nas
        emendas a beirada tem sempre a mesma largura."""
        wave = np.sin(math.pi * self.along / self.length)
        bed = self.inside & (np.abs(self.across) < 22 + (self.grain - 0.5) * 14 * wave)
        if self.broken:
            bed &= self.along < 34 + self.grain * 16
        paint(image, bed, 1, "mine_earth", 140)
        stones = self.rng.rand(*self.across.shape) > 0.985
        stones = (stones | shift(stones, 0, 1)) & bed
        paint(image, shift(stones, 1) & bed, 0, "mine_wall")
        paint(image, stones, 4, "mine_earth")

    def ties(self, image, kept=None, reach=None):
        """Dormentes: cada um com o seu tamanho, tom e folga. kept diz quais existem, e
        reach, até onde cada um vai do lado em que across cresce."""
        pick, across, order = self.pick, self.across, self.order
        lean = pick(-0.05, 0.05)
        slip = pick(-1.4, 1.4)
        if self.broken:
            lean = np.where(order == self.count - 1, 0.24, lean)
            slip = np.where(order == self.count - 1, 2.0, slip)
        off = self.along - (order + 0.5) * self.step - slip - across * lean
        far = SLEEPER if reach is None else np.asarray(reach)[order]
        ends = np.where(across > 0, far, SLEEPER)
        ends = ends - pick(0.0, 2.6) * (across < 0) - pick(0.0, 2.6) * (across > 0)
        wood = self.inside & (np.abs(off) < 3.9) & (np.abs(across) < ends)
        snapped = (pick(0, 1) < 0.16) & (across > 2 + self.grain * 8)
        if reach is not None:
            snapped &= np.asarray(reach)[order] <= SLEEPER
        wood &= ~snapped
        if kept is not None:
            wood &= np.asarray(kept)[order]
        paint(image, (shift(wood, 2) | shift(wood, 1, 1) | shift(wood, 3)) & ~wood, 0, "mine_wall")
        veins = np.sin(off * 2.1 + self.grain * 9 + order * 1.7) > 0.55
        index = tone(wood, np.where(pick(0, 1) < 0.4, 2, 3)) - (veins & (np.abs(off) < 3)).astype(int)
        paint(image, wood, np.maximum(index, 1), "brown")
        # Pregos de cada lado do trilho.
        spike = wood & (np.abs(off) < 1.1) & (np.abs(np.abs(np.abs(across) - GAUGE) - 3.5) < 0.6)
        paint(image, spike, 4, "iron")

    def rails(self, image):
        if not self.broken:
            rails(image, self.across, self.inside)
            return
        # Na ponta, um trilho acaba antes e o outro abre para fora.
        along, across = self.along, self.across
        bend = np.where(across > 0, np.maximum(0, along - 24) ** 2 * 0.022, 0)
        rails(image, across - bend, self.inside & (along < np.where(across > 0, 41, 29)))


def drawn(line):
    """Um trecho sozinho."""
    image = np.zeros(line.along.shape + (4,), np.uint8)
    line.bed(image)
    line.ties(image)
    line.rails(image)
    return image


def _grid(width, height=None):
    y, x = np.mgrid[0 : height or width, 0:width]
    return x + 0.5, y + 0.5


class Bend:
    """O encontro de uma via em pé, que vem de side_y, com uma deitada, que vem de side_x,
    num quadrado que passa meia casa do meio das duas. o é a distância de cada ponto ao
    meio da via em pé, para o lado da outra, e e, ao da deitada."""

    def __init__(self, radius, side_x, side_y):
        self.radius = radius * T
        size = self.radius + T // 2
        x, y = _grid(size)
        # O meio de cada via, a meia casa da beira do lado de onde ela vem.
        left, top = (T / 2 if side > 0 else size - T / 2 for side in (side_x, side_y))
        self.x, self.y = (x - left) * side_x, (y - top) * side_y
        self.side_x, self.side_y = side_x, side_y

    def curve(self, seed):
        u, v = self.radius - self.x, self.radius - self.y
        inside = (u >= 0) & (v >= 0)
        along = np.arctan2(v, np.maximum(u, 1e-6)) * self.radius
        quarter = self.radius * math.pi / 2
        return Line(np.where(inside, along, 0), np.hypot(u, v) - self.radius, seed, quarter, inside)

    def switch(self, seed, level):
        """A chave: a curva entra na reta, deitada ou em pé. Perto dela, os dormentes da reta
        se esticam para levar os trilhos das duas."""
        size, radius = self.x.shape[0], self.radius
        curve = self.curve(seed)
        # Da reta: along conta do lado de cima ou da esquerda do desenho, e across cresce
        # para a curva.
        x, y = _grid(size)
        ahead, across = (self.x, self.y) if level else (self.y, self.x)
        along = x if level else y
        begin = T // 2 if (self.side_x if level else self.side_y) > 0 else 0
        straight = Line(along - begin, across, seed + 7, radius, ahead >= 0)
        spots = (np.arange(straight.count) + 0.5) * straight.step
        if (self.side_x if level else self.side_y) < 0:
            spots = radius - spots
        rest = (radius - GAUGE) ** 2 - (radius - spots) ** 2
        far = radius - np.sqrt(np.maximum(rest, 0)) + 8
        reach = np.where((rest > 0) & (far < SHARED + 8), np.maximum(far, SLEEPER), SLEEPER)
        turned = (np.arange(curve.count) + 0.5) * curve.step / radius
        away = radius * (1 - (np.sin(turned) if level else np.cos(turned)))
        image = np.zeros((size, size, 4), np.uint8)
        curve.bed(image)
        straight.bed(image)
        curve.ties(image, away > SHARED)
        straight.ties(image, reach=reach)
        curve.rails(image)
        straight.rails(image)
        return image


def crossing(seed):
    """Duas vias que se cruzam, num quadrado de duas casas."""
    x, y = _grid(2 * T)
    level, upright = Line(x, y - T, seed, 2 * T), Line(y, x - T, seed + 1, 2 * T)
    image = np.zeros((2 * T, 2 * T, 4), np.uint8)
    level.bed(image)
    upright.bed(image)
    upright.ties(image, [True, False, False, False, False, True])
    level.ties(image)
    upright.rails(image)
    level.rails(image)
    return image


def sway(aside, seed, level, rising):
    """O desvio em S: a via anda SWAY casas e sai aside para o lado, em dois arcos iguais.
    level é a deitada. rising sobe para a direita."""
    length, over = SWAY * T, aside * T
    x, y = _grid(length, over + T) if level else _grid(over + T, length)
    # Do canto de cima, à esquerda, para o de baixo, à direita, ou espelhado.
    ahead, across = (x, y - T / 2) if level else (y, x - T / 2)
    if rising:
        across = over - across
    radius = (length**2 + over**2) / (4 * over)
    half = 2 * math.atan2(over, length)
    turned = np.arctan2(ahead, radius - across)
    back = np.arctan2(length - ahead, across - (over - radius))
    middle = (ahead - length / 2) * math.cos(half) + (across - over / 2) * math.sin(half) < 0
    along = np.where(middle, radius * turned, 2 * radius * half - radius * back)
    off = np.where(
        middle,
        radius - np.hypot(ahead, radius - across),
        np.hypot(length - ahead, across - (over - radius)) - radius,
    )
    whole = 2 * radius * half
    return drawn(Line(np.clip(along, 0, whole - 0.01), -off if rising else off, seed, whole))


def track_sheet():
    out = np.zeros((int(SHEET[0] * T), SHEET[1] * T, 4), np.uint8)

    def put(image, left, top):
        left, top = int(left * T), int(top * T)
        out[top : top + image.shape[0], left : left + image.shape[1]] = image

    x, y = _grid(T)
    half = T / 2
    for i in range(STRAIGHTS):
        put(drawn(Line(y, x - half, 30 + i)), i, 0)
        put(drawn(Line(x, y - half, 40 + i)), i, 1)
    put(crossing(44), *CROSSING)
    # De onde vem a via que se quebra: de cima, da direita, de baixo, da esquerda.
    ways = ((y, x - half), (T - x, y - half), (T - y, x - half), (x, y - half))
    for i, (along, across) in enumerate(ways):
        put(drawn(Line(along, across, 50 + i, broken=True)), i, 2)
        level = i % 2 == 1
        dock, line = np.zeros((T, T, 4), np.uint8), Line(along, across, 54 + i, inside=along < (15 if level else T))
        line.bed(dock)
        line.ties(dock, [True, not level, not level])
        rails(dock, across, along < 2 * T - RIM if level else None)
        put(dock, 4 + i, 2)
    for radius, (left, top) in CURVES.items():
        side = radius + 0.5
        for i, sides in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
            bend = Bend(radius, *sides)
            seed = 60 + i if radius == 2 else 160 + i
            put(drawn(bend.curve(seed)), left + i * side, top)
            put(bend.switch(seed + 10, True), left + i * side, top + side)
            put(bend.switch(seed + 20, False), left + i * side, top + 2 * side)
    for aside in LEVEL_SWAYS:
        for i in range(2):
            left, top = LEVEL_SWAYS[aside]
            put(sway(aside, 200 + aside * 4 + i, True, i == 1), left + i * SWAY, top)
            left, top = UPRIGHT_SWAYS[aside]
            put(sway(aside, 220 + aside * 4 + i, False, i == 1), left + i * (aside + 1), top)
    return out
