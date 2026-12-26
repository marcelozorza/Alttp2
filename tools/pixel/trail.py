"""O piso gasto de tanto passar gente, que liga uma porta à outra nos temas sem passadeira. É só
desenho, rente ao chão, e quase da cor dele: some quando não se olha para ele e aparece quando se
procura a saída. Por isso não tem moldura, e a beira se desfaz.

Cada peça tem uma casa, e a coluna diz por onde o caminho passa nela (SIDES): por um dos lados,
por dois que se encontram ou só pela quina. A linha é a do lugar da casa num quadrado de PERIOD
casas, que se repete. O desenho é um só para o quadrado inteiro, e por isso as peças se encontram
sem emenda. Onde as lajes são do próprio caminho, há um grupo de linhas para cada altura do piso.
Quem põe cada peça no lugar é o RoomFloor.
"""

import math

import numpy as np

from . import palette
from .emblems import paw
from .ground import T, bevel, edge_distance, fbm, per_label, quantize, relief
from .track import shift

PERIOD = 4
SPAN = PERIOD * T
# Os lados da casa por onde ele passa, um bit para cada um, na ordem de FloorPath.Way. Depois
# deles vêm as quinas: a de cima à direita, a de baixo à direita, a de baixo à esquerda e a de
# cima à esquerda.
SIDES = (1, 2, 4, 8, 3, 6, 12, 9)
COLUMNS = len(SIDES) + 4
# Do meio do caminho à beira dele, e o raio da curva por dentro.
HALF = 33
TURN = 16
# Onde começa cada laje das duas fiadas, uma de cada lado do caminho.
COURSES = ((12, 41, 76, 104, 141, 170), (0, 37, 66, 101, 131, 167))


class Tread:
    """O quadrado inteiro, com a mesma forma de caminho em todas as casas dele."""

    def __init__(self, column, spec, level=0):
        self.level, self.seed, self.floor = level, spec["seed"] + 700, spec["f"]
        self.sides = [side for side in range(4) if column < len(SIDES) and SIDES[column] >> side & 1]
        self.corner = column - len(SIDES)
        self.y, self.x = np.mgrid[0:SPAN, 0:SPAN]
        self.far = self.reach(self.x + 0.5, self.y + 0.5)
        self.image = np.zeros((SPAN, SPAN, 4), np.uint8)

    def away(self, side):
        """A que distância de um dos lados da casa fica cada pixel."""
        u, v = self.x % T + 0.5, self.y % T + 0.5
        return (v, T - u, T - v, u)[side]

    def reach(self, x, y):
        """A que distância do meio do caminho fica um ponto, pela casa de cada pixel."""
        u, v = x - self.x // T * T, y - self.y // T * T
        away = [np.abs(gap) for gap in (v, T - u, T - v, u)]
        if not self.sides:
            return np.hypot(away[self.corner], away[(self.corner + 1) % 4])
        far = np.min([away[side] for side in self.sides], axis=0)
        if len(self.sides) == 2:
            a, b = (HALF + TURN - away[side] for side in self.sides)
            far = np.where((a > 0) & (b > 0), np.minimum(far, HALF + TURN - np.hypot(a, b)), far)
        return far

    def pieces(self, labels):
        """Os números das peças do piso, em ordem, e a distância do meio de cada uma ao do
        caminho. A que passa de uma casa para a outra vale o mesmo nas duas."""
        _names, labels = np.unique(labels, return_inverse=True)
        labels = labels.reshape(self.x.shape)
        count = np.bincount(labels.ravel())

        def middle(at):
            turn = at / SPAN * math.tau
            up, along = (np.bincount(labels.ravel(), way(turn).ravel()) / count for way in (np.sin, np.cos))
            return at + ((np.arctan2(up, along)[labels] - turn + math.pi) % math.tau - math.pi) / math.tau * SPAN

        return labels, self.reach(middle(self.x + 0.5), middle(self.y + 0.5))

    def noise(self, size, salt, octaves=3):
        """Ruído de 0 a 1 em manchas de uns size pixels."""
        return fbm(self.x.shape, max(1, round(SPAN / size)), self.seed + salt, octaves)

    def veil(self, mask, index, alpha, ramp=None):
        """Um tom por cima do piso, que o deixa ver embaixo."""
        self.image[mask, :3] = palette.ramp(ramp or self.floor)[index]
        self.image[mask, 3] = alpha

    def dot(self, spot, index, ramp=None, alpha=255):
        """Um ponto só, que dá a volta no quadrado."""
        self.image[spot[0] % SPAN, spot[1] % SPAN] = (*palette.ramp(ramp or self.floor)[index], alpha)

    def fill(self, mask, index, ramp=None):
        colors = np.array(palette.ramp(ramp or self.floor), np.uint8)
        self.image[mask, :3] = colors[np.broadcast_to(index, mask.shape)[mask]]
        self.image[mask, 3] = 255

    def prints(self, size, kept=0.75, lane=13):
        """Pegadas em duas filas, uma para cada lado, como quem vai e quem volta. Só onde o
        caminho segue reto."""
        out = np.zeros(self.x.shape, bool)
        if len(self.sides) != 1:
            return out
        side = self.sides[0]
        draw = np.random.default_rng(self.seed + side)
        lying = side % 2 == 0
        for row in range(PERIOD):
            for i in range(PERIOD * 2):
                keep, jump, sway = draw.uniform(), draw.uniform(-3, 3), draw.uniform(-1.5, 1.5)
                if keep > kept:
                    continue
                along = (i + 0.5) * 24 + jump
                across = row * T + (lane if side in (0, 3) else T - lane) + (4.5 if i % 2 else -4.5) + sway
                x, y = (along, across) if lying else (across, along)
                # Quem vai anda pela direita.
                turn = {0: 1, 1: 0, 2: 3, 3: 2}[side] * math.pi / 2
                u, v = self.x + 0.5 - x, self.y + 0.5 - y
                out |= paw(u * math.cos(turn) + v * math.sin(turn), v * math.cos(turn) - u * math.sin(turn), size)
        return out

    def strewn(self, count, near, far, salt=0):
        """Lugares sorteados na beira do caminho, a mais de near e a menos de far do meio dele,
        com o sorteio de cada um."""
        draw = np.random.default_rng(self.seed + 90 + salt)
        for x, y, turn, pick in zip(*(draw.uniform(0, 1, count) for _ in range(4))):
            row, column = int(y * SPAN), int(x * SPAN)
            if near < self.far[row, column] < far:
                yield row, column, turn, pick


def _paving(c, tones, share, gone):
    """Lajes atravessadas, no lugar das do piso, uma fiada de cada lado do caminho. Cada uma vai até
    onde quer, umas se partiram em duas e de outras, gone de cada uma, só ficou o buraco, que o piso
    tapou. tones são os dois tons delas em cada altura, e share, quantas ficam com o mais claro.
    Devolve onde elas estão e o que é junta."""
    wave = [(c.noise(26, salt, 2) - 0.5) * 7 for salt in (5, 6)]
    near = np.argmin([c.away(side) for side in c.sides], axis=0) if c.sides else np.zeros(c.x.shape, int)
    side = np.array(c.sides or [c.corner])[near]
    along = np.where(side % 2 == 0, c.x + wave[0], c.y + wave[1]) % SPAN
    course = np.where(side % 3 == 0, *(np.searchsorted(starts, along, "right") % 6 for starts in COURSES))
    slab = side * 10 + course if c.sides else side
    draw = np.random.default_rng(c.seed).uniform(0, 1, (4, 60))[:, slab]
    split = (draw[0] < 0.4) & (c.far > 12 + 8 * draw[1] + wave[0] * 0.3)
    labels = slab * 2 + split
    slope, distance = bevel(labels, 2.5)
    laid = c.far + wave[1] * 0.6 < HALF - 9 * draw[2] ** 2
    laid &= (per_label(labels, c.seed + 3) > gone) | (c.far < 5)
    # A quina de fora some, como numa laje gasta.
    full = np.mean([shift(laid, a, b) for a in (-3, 0, 3) for b in (-3, 0, 3)], axis=0)
    laid &= (full > 0.5) | (c.far < 6)
    low, high = tones[c.level]
    # Cada fiada tem as mesmas tantas claras, para um lado do caminho não pesar mais que o outro.
    turns = np.random.default_rng(c.seed + 2).uniform(0, 1, (4, 6)).argsort(axis=1)
    base = np.where((turns[side, course] < round(share[c.level] * 6)) & bool(c.sides), high, low)
    joint = laid & (distance < 1)
    # O meio, onde mais se pisa, é liso.
    value = (base + 0.5) / 7 + relief(slope * 1.2 + c.noise(9, 7) * 0.9, 0.11) + np.where(c.far < 18, 0.03, 0)
    c.fill(laid, quantize(value, c.floor))
    c.fill(joint, low - 1 - (c.far > 20))
    rim = laid & ~(shift(laid, 1) & shift(laid, -1) & shift(laid, 0, 1) & shift(laid, 0, -1)) & (c.far > 6)
    c.fill(rim, low - 1)
    return laid, joint | rim


def stone(c):
    """Lajes gastas."""
    _paving(c, ((3, 4), (4, 4), (5, 5)), (0.17, 0.0, 0.0), 0.10)


def moss(c):
    """Lajes claras com capim nas juntas. Uma ou outra já se soltou."""
    _laid, joint = _paving(c, ((2, 3), (3, 4), (4, 5)), (0.5, 0.5, 0.5), 0.2)
    c.fill(joint & (c.noise(16, 20) > 0.5), 2, "moss_wall")


def kennel(c):
    """Tijolo polido, com a junta quase cheia, e uns fios de palha nas beiras."""
    row, column = c.y // 12, c.x // 12
    a = (column + row) % 4
    # A espinha do piso (themes.floor_kennel), que se repete de casa em casa.
    bond = np.where(a < 2, row * 100 + (column - a % 2) % 16, 10000 + column * 100 + (row - a + 2) % 16)
    labels, far = c.pieces(bond)
    joint = edge_distance(labels, 2) < 1
    worn = far + (per_label(labels, c.seed) - 0.5) * 24 < HALF - 1
    smooth = far + (per_label(labels, c.seed + 1) - 0.5) * 20 < HALF - 17
    c.veil(worn, 6, 12)
    c.veil(smooth, 6, 23)
    c.veil(worn & joint, 4, 44)
    c.veil(smooth & joint, 4, 76)
    for row, column, turn, pick in c.strewn(70, HALF - 15, HALF + 4):
        for step in range(round(5 + 5 * pick)):
            spot = row + round(math.sin(turn * 3) * step), column + round(math.cos(turn * 3) * step)
            c.dot(spot, 3 if pick > 0.4 else 2, "leaf_dry", 170)


def windmill(c):
    """Tábuas gastas no meio, com farinha pisada."""
    plank = c.y // 16
    labels = plank * 2 + (c.x + np.random.default_rng(c.seed).integers(0, SPAN, SPAN // 16)[plank]) % SPAN // 96
    lying = [side for side in c.sides if side % 2 == 0]
    far = c.reach(c.x + 0.5, plank * 16 + 8.0) if lying else c.far
    edge = far + (per_label(labels, c.seed + 1) - 0.5) * 24 + (c.noise(6, 3, 2) - 0.5) * 8
    c.veil(edge < HALF, 5, 15)
    c.veil(edge < HALF - 15, 5, 25)
    flour = c.noise(30, 9) - c.far * 0.006
    c.veil((flour > 0.42) & (edge < HALF - 6), 3, 32, "bone")
    c.veil(c.prints(5.2, 0.45) & (c.image[..., 3] > 0), 1, 64)


def ice(c):
    """Neve batida, com as pegadas de quem passou."""
    lumps, crumbs = c.noise(26, 1), c.noise(6, 2, 2)
    edge = c.far + (lumps - 0.5) * 22 + (crumbs - 0.5) * 12
    c.veil(edge < HALF, 3, 34)
    c.veil(edge < HALF - 12, 3, 56)
    marks = c.prints(5.6, 0.8)
    c.veil(shift(marks, 1) & ~marks, 6, 150)
    c.veil(marks, 2, 104)


def mine(c):
    """Terra batida, com cascalho nas beiras, para onde os pés e as rodas o empurraram."""
    lumps, crumbs = c.noise(26, 1), c.noise(6, 2, 2)
    edge = c.far + (lumps - 0.5) * 16 + (crumbs - 0.5) * 10
    c.veil(edge < HALF - 2, 5, 36)
    c.veil(edge < HALF - 13, 5, 60)
    c.veil(c.prints(5.2, 0.5), 0, 84)
    for row, column, turn, pick in c.strewn(520, HALF - 8, HALF + 7, 5):
        wide, tall = 2 + round(pick * 1.6), 2 + (turn > 0.75)
        for b in range(wide):
            c.dot((row + tall, column + b), 1, None, 200)
            for a in range(tall):
                c.dot((row + a, column + b), 5 - (a > 0) - (b == wide - 1), None, 255)


TRAILS = {"stone": stone, "ice": ice, "moss": moss, "kennel": kennel, "windmill": windmill, "mine": mine}
# Os temas em que o caminho tem lajes próprias, uma cor para cada altura do piso.
PAVED = ("stone", "moss")


def sheet(name, spec):
    levels = 3 if name in PAVED else 1
    out = np.zeros((levels * PERIOD**2 * T, COLUMNS * T, 4), np.uint8)
    for level in range(levels):
        for column in range(COLUMNS):
            tread = Tread(column, spec, level)
            TRAILS[name](tread)
            for i in range(PERIOD**2):
                top, left = i // PERIOD * T, i % PERIOD * T
                row = (level * PERIOD**2 + i) * T
                out[row : row + T, column * T : (column + 1) * T] = tread.image[top : top + T, left : left + T]
    return out
