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


class Tread:
    """O quadrado inteiro, com a mesma forma de caminho em todas as casas dele."""

    def __init__(self, column, spec, level=0):
        self.level, self.seed, self.floor = level, spec["seed"] + 700, spec["f"]
        self.sides = [side for side in range(4) if column < len(SIDES) and SIDES[column] >> side & 1]
        self.corner = column - len(SIDES)
        self.y, self.x = np.mgrid[0:SPAN, 0:SPAN]
        self.far = self.reach(self.x + 0.5, self.y + 0.5)
        self.image = np.zeros((SPAN, SPAN, 4), np.uint8)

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


def _flags(seed):
    """Lajes de uma a duas meias casas de lado, num quadrado que se repete."""
    side = SPAN // 24
    grid = -np.ones((side, side), int)
    draw = np.random.default_rng(seed)
    for count, spot in enumerate(np.ndindex(side, side)):
        if grid[spot] >= 0:
            continue
        sizes = [(2, 2), (1, 2), (2, 1), (2, 2), (1, 2)] if draw.uniform() < 0.7 else []
        for tall, wide in [*(sizes[i] for i in draw.permutation(len(sizes))), (1, 1)]:
            cells = [((spot[0] + a) % side, (spot[1] + b) % side) for a in range(tall) for b in range(wide)]
            if all(grid[cell] < 0 for cell in cells):
                for cell in cells:
                    grid[cell] = count
                break
    return grid


def _paving(c, tones, share, loose=26):
    """Lajes do próprio caminho, no lugar das do piso, com a junta rasa e a quina redonda. tones
    são os dois tons delas em cada altura, e share, quantas ficam com o mais claro. Devolve onde
    elas estão e o que é junta."""
    wave = [np.round((c.noise(24, salt, 2) - 0.5) * 3.4).astype(int) for salt in (5, 6)]
    grid = _flags(c.seed)
    labels = grid[(c.y + wave[0]) % SPAN // 24, (c.x + wave[1]) % SPAN // 24]
    labels, far = c.pieces(labels)
    slope, distance = bevel(labels, 2.5)
    laid = far + (per_label(labels, c.seed + 1) - 0.5) * loose < HALF - 3
    # A quina de fora some, como numa laje gasta.
    full = np.mean([shift(laid, a, b) for a in (-3, 0, 3) for b in (-3, 0, 3)], axis=0)
    laid &= (full > 0.5) | (c.far < 6)
    low, high = tones[c.level]
    base = np.where(per_label(labels, c.seed + 2) < share[c.level], high, low)
    grain = c.noise(9, 7)
    # O meio, onde mais se pisa, é liso, e a junta quase some.
    deep = np.where(c.far < 16, 0.07, 0.13)
    value = (base + 0.5) / 7 + relief(slope * 1.3 + grain * 1.0, 0.11) - deep * (distance < 1)
    c.fill(laid, quantize(value, c.floor))
    rim = laid & ~(shift(laid, 1) & shift(laid, -1) & shift(laid, 0, 1) & shift(laid, 0, -1)) & (c.far > 6)
    c.fill(rim, np.maximum(low - 2, 0))
    return laid, laid & (distance < 1)


def stone(c):
    """Lajes gastas, um pouco mais claras."""
    _paving(c, ((3, 3), (3, 4), (4, 5)), (0.0, 0.7, 0.4))


def moss(c):
    """Lajes claras com capim nas juntas. Uma ou outra já se soltou."""
    laid, joint = _paving(c, ((2, 3), (3, 4), (4, 5)), (0.6, 0.6, 0.5), 34)
    green = joint & (c.noise(16, 20) > 0.52)
    c.fill(green, 2, "moss_wall")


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
    c.veil(worn, 6, 16)
    c.veil(smooth, 6, 30)
    c.veil(worn & joint, 4, 60)
    c.veil(smooth & joint, 4, 100)


def windmill(c):
    """Tábuas gastas no meio, com farinha pisada."""
    plank = c.y // 16
    labels = plank * 2 + (c.x + np.random.default_rng(c.seed).integers(0, SPAN, SPAN // 16)[plank]) % SPAN // 96
    lying = [side for side in c.sides if side % 2 == 0]
    far = c.reach(c.x + 0.5, plank * 16 + 8.0) if lying else c.far
    edge = far + (per_label(labels, c.seed + 1) - 0.5) * 24 + (c.noise(6, 3, 2) - 0.5) * 8
    c.veil(edge < HALF, 5, 22)
    c.veil(edge < HALF - 15, 5, 36)
    flour = c.noise(30, 9) - c.far * 0.006
    c.veil((flour > 0.42) & (edge < HALF - 6), 3, 44, "bone")
    c.veil(c.prints(5.4) & (c.image[..., 3] > 0), 1, 90)


def ice(c):
    """Neve batida, com as pegadas de quem passou."""
    lumps, crumbs = c.noise(26, 1), c.noise(6, 2, 2)
    edge = c.far + (lumps - 0.5) * 22 + (crumbs - 0.5) * 12
    c.veil(edge < HALF, 3, 34)
    c.veil(edge < HALF - 12, 3, 56)
    marks = c.prints(5.6, 0.9)
    c.veil(shift(marks, 1) & ~marks, 6, 150)
    c.veil(marks, 2, 110)


def mine(c):
    """Terra batida, com cascalho nas beiras."""
    lumps, crumbs = c.noise(26, 1), c.noise(6, 2, 2)
    edge = c.far + (lumps - 0.5) * 20 + (crumbs - 0.5) * 12
    c.veil(edge < HALF + 2, 5, 34)
    c.veil(edge < HALF - 12, 5, 54)
    c.veil(c.prints(5.4, 0.6), 0, 80)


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
