"""Acabamento das salas: a moldura do chão, junto das paredes, e a peça do
centro. As duas saem do atlas do tema (ver themes.py), então a sala continua
num pedido de desenho só.

A moldura é pintada numa planta de mentira, com paredes em volta e uma coluna
no meio, e cortada dali em quartos de casa. Assim as tiras e as quinas nascem
de um desenho só e casam entre si.
"""

import numpy as np
from scipy import ndimage

from . import palette
from .foliage import moss
from .ground import T, Rng, fbm, noise, per_label, quantize, relief, voronoi

HALF = T // 2
# A planta, em casas: sala de 2 a 15 nos dois sentidos, para as quinas caírem
# nas colunas em que elas caem no jogo, e uma coluna de parede no meio.
PLAN = 16
FIRST, LAST = 1, 14
PILLAR = slice(7, 9)


class Plan:
    """A planta e, em cada ponto dela, a distância à parede e a posição ao
    longo dela."""

    def __init__(self):
        cells = np.ones((PLAN, PLAN), bool)
        cells[FIRST : LAST + 1, FIRST : LAST + 1] = False
        cells[PILLAR, PILLAR] = True
        self.wall = np.kron(cells, np.ones((T, T), bool))
        self.shape = self.wall.shape
        self.y, self.x = np.mgrid[0 : self.shape[0], 0 : self.shape[1]]
        # Quina viva: a distância de quem mede em quadrado. Quina redonda: em
        # linha reta.
        self.square = ndimage.distance_transform_cdt(~self.wall, "chessboard").astype(int) - 1
        self.round, near = ndimage.distance_transform_edt(~self.wall, return_indices=True)
        self.upright = np.abs(near[1] - self.x) > np.abs(near[0] - self.y)
        self.along = np.where(self.upright, self.y, self.x)
        self.image = np.zeros(self.shape + (4,), np.uint8)

    def grain(self, down, seed, octaves=3, across=None):
        """Ruído que se repete de quatro em quatro casas, como as tiras."""
        tile = fbm((4 * T, 4 * T), (down, across or down), seed, octaves)
        return np.tile(tile, (PLAN // 4, PLAN // 4))

    def fill(self, mask, index, ramp):
        colors = np.array(palette.ramp(ramp), np.uint8)
        index = np.clip(np.broadcast_to(index, self.shape), 0, len(colors) - 1)
        self.image[mask, :3] = colors[index[mask]]
        self.image[mask, 3] = 255

    def cut(self):
        """As quatro peças: a tira de cima e de baixo, a dos lados, a quina de
        dentro e a de fora."""
        cell = lambda row, column: self.image[row * T : (row + 1) * T, column * T : (column + 1) * T]
        blank = lambda columns: np.zeros((T, columns * T, 4), np.uint8)
        along, down, inner, outer = blank(4), blank(4), blank(1), blank(1)
        for i in range(4):
            at = slice(i * T, (i + 1) * T)
            along[:HALF, at] = cell(FIRST, 4 + i)[:HALF]
            along[HALF:, at] = cell(LAST, 4 + i)[HALF:]
            down[:, i * T : i * T + HALF] = cell(4 + i, FIRST)[:, :HALF]
            down[:, i * T + HALF : (i + 1) * T] = cell(4 + i, LAST)[:, HALF:]
        first, last = PILLAR.start - 1, PILLAR.stop
        for row, half in ((0, slice(0, HALF)), (1, slice(HALF, T))):
            for column, side in ((0, slice(0, HALF)), (1, slice(HALF, T))):
                corner = cell((FIRST, LAST)[row], (FIRST, LAST)[column])
                inner[half, side] = corner[half, side]
                # O quarto de baixo e à direita olha a parede da sua diagonal.
                beyond = cell((last, first)[row], (last, first)[column])
                outer[half, side] = beyond[half, side]
        return along, down, inner, outer


def _band(plan, low, high, value, ramp):
    """Uma faixa da moldura, de low a high pixels da parede."""
    mask = (plan.square >= low) & (plan.square < high)
    plan.fill(mask, quantize(np.broadcast_to(value, plan.shape), ramp), ramp)


def _blocks(plan, size, low, high, seed, spread=0.05, round_=2.0, start=0):
    """Pedras em fila na faixa: o relevo delas, o tom de cada uma e onde está a
    junta."""
    at = (plan.along + start) % size
    edge = np.minimum(np.minimum(at, size - 1 - at), np.minimum(plan.square - low, high - 1 - plan.square))
    number = (plan.along + start) // size
    tone = Rng(seed).rand(2, 4 * T // size)[plan.upright.astype(int), number % (4 * T // size)] * 2 - 1
    return np.clip(edge, 0, round_), tone * spread, edge < 1


def frame_stone(plan, spec):
    """Fiada de pedras compridas, mais clara que o piso e gasta na beira."""
    ramp, seed = spec["f"], spec["seed"]
    grain = plan.grain(24, seed + 200)
    height, tone, joint = _blocks(plan, 32, 0, 15, seed)
    value = 0.58 + tone + relief(height * 1.5 + grain * 1.3, 0.14) + (grain - 0.5) * 0.10 - 0.22 * joint
    _band(plan, 0, 15, value, ramp)
    _band(plan, 15, 17, 0.12, ramp)


def frame_castle(plan, spec):
    """Faixa de pedra escura com um filete de ouro."""
    ramp, seed = spec["f"], spec["seed"]
    grain = plan.grain(16, seed + 200)
    height, tone, joint = _blocks(plan, 48, 0, 12, seed, 0.03)
    value = 0.33 + tone + relief(height * 1.4 + grain * 1.2, 0.13) + (grain - 0.5) * 0.08 - 0.14 * joint
    _band(plan, 0, 12, value, ramp)
    _band(plan, 12, 16, 0.18, ramp)
    shine = np.where((plan.x + plan.y) % 48 < 6, 3, 2)
    plan.fill((plan.square >= 13) & (plan.square < 15), shine, "gold")


def frame_keep(plan, spec):
    """Faixa de pedra negra com um filete vermelho."""
    ramp, seed = spec["f"], spec["seed"]
    grain = plan.grain(16, seed + 200)
    height, tone, joint = _blocks(plan, 48, 0, 12, seed, 0.03)
    value = 0.26 + tone + relief(height * 1.4 + grain * 1.2, 0.12) + (grain - 0.5) * 0.06 - 0.12 * joint
    _band(plan, 0, 12, value, ramp)
    _band(plan, 12, 17, 0.08, ramp)
    shine = np.where((plan.x + plan.y) % 48 < 6, 3, 2)
    plan.fill((plan.square >= 13) & (plan.square < 16), shine, "red")


def frame_sky(plan, spec):
    """Faixa da pedra do piso com uma onda azul gravada e um fio de ouro do lado da sala. Ela
    fica no tom do piso, para o branco sobrar para o Giorgino. A onda é igual dos dois lados
    de cada divisa de casa, e por isso fecha nas quinas."""
    ramp, seed = spec["f"], spec["seed"]
    band = plan.square < 12
    plan.fill(band, np.where(plan.grain(8, seed + 3) > 0.70, 4, 3), ramp)
    wave = np.round(6.0 + np.cos((plan.along + 0.5) * np.pi / 12) * 2.6)
    plan.fill(band & (plan.square == wave + 1), 4, ramp)
    plan.fill(band & (np.abs(plan.square - wave) < 1), 3, "sky")
    plan.fill(plan.square < 1, 1, ramp)
    shine = np.where((plan.x + plan.y) % 48 < 6, 4, 3)
    plan.fill((plan.square >= 12) & (plan.square < 14), shine, "gold")
    plan.fill((plan.square == 11) | (plan.square == 14), 1, ramp)


def frame_kennel(plan, spec):
    """Tijolos de topo, lado a lado."""
    ramp, seed = spec["f"], spec["seed"]
    grain = plan.grain(24, seed + 200)
    height, tone, joint = _blocks(plan, 8, 0, 15, seed, 0.07, 1.6)
    value = 0.52 + tone + relief(height * 1.5 + grain, 0.13) - 0.19 * joint + (grain - 0.5) * 0.10
    _band(plan, 0, 15, value, ramp)
    _band(plan, 15, 17, 0.05, ramp)


def frame_windmill(plan, spec):
    """Tábua larga ao longo da parede, pregada nas pontas."""
    ramp, seed = spec["f"], spec["seed"]
    lying = np.tile(noise((4 * T, 4 * T), (96, 6), seed + 201), (PLAN // 4, PLAN // 4))
    grain = np.where(plan.upright, lying.T, lying)
    height, tone, joint = _blocks(plan, 96, 0, 15, seed, 0.03, 1.0)
    value = 0.50 + tone + (grain - 0.5) * 0.22 + relief(height, 0.16) - 0.20 * joint
    _band(plan, 0, 15, value, ramp)
    _band(plan, 15, 17, 0.10, ramp)
    at = plan.along % 96
    nails = np.isin(at, (5, 6, 89, 90)) & np.isin(plan.square, (4, 5, 9, 10))
    plan.fill(nails, np.where(np.isin(plan.square, (4, 9)), 1, 0), ramp)


def _drift(plan, seed, depth, rough, lumps=9):
    """Borda solta, de fundura que varia: neve, mato e cascalho juntam no pé da
    parede."""
    away = plan.round + (plan.grain(lumps, seed, 3) - 0.5) * rough * 2
    return ~plan.wall & (away < depth), depth - away


def frame_ice(plan, spec):
    """Neve que o vento juntou no pé da parede."""
    seed = spec["seed"] + 200
    snow, deep = _drift(plan, seed, 13, 12)
    grain = plan.grain(24, seed + 5)
    value = 0.80 + relief(np.minimum(deep, 9) * 0.9 + grain * 2.4, 0.07) + (grain - 0.5) * 0.10
    shade = np.roll(snow, 2, 0) & ~snow & ~plan.wall
    plan.fill(shade, 3, "ice_floor")
    plan.fill(snow, quantize(value, "ice_floor", 5), "ice_floor")
    lit = snow & ~np.roll(snow, 1, 0) & (plan.square > 3)
    plan.fill(lit, 6, "ice_floor")


def frame_moss(plan, spec):
    """Musgo no pé da parede: uma touceira grande, uma pequena, um trecho limpo, e de novo. No
    trecho limpo fica só a sombra da parede no piso."""
    seed, ramp = spec["seed"] + 200, spec["f"]
    _foot(plan, ramp, seed)
    reach = np.clip((plan.grain(5, seed, 2) - 0.47) * 88, 0, 17) + (plan.grain(20, seed + 4, 2) - 0.5) * 8
    grass = ~plan.wall & (plan.round < reach)
    leaves = moss(grass, 1.2 + (plan.grain(12, seed + 5, 2) - 0.5) * 2.4 + np.clip(plan.round, 0, 12) * 0.08, seed + 7, (4 * T, 4 * T))
    grown = (leaves >= 0) & ~plan.wall
    plan.fill(np.roll(grown, 2, 0) & ~grown & ~plan.wall & (plan.square < HALF - 1), 1, ramp)
    plan.fill(grown, np.clip(leaves, 0, 4), "moss_wall")
    rng = Rng(seed + 9)
    for _ in range(26):
        y, x = rng.randint(0, 4 * T, 2)
        petals = ("bone", "gold", "pink")[rng.randint(0, 3)]
        for dy, dx, tone in ((0, 0, 3), (0, 1, 3), (1, 0, 2), (1, 1, 1)):
            spot = np.zeros((4 * T, 4 * T), bool)
            spot[(y + dy) % (4 * T), (x + dx) % (4 * T)] = True
            spot = np.tile(spot, (PLAN // 4, PLAN // 4)) & grown & (plan.round < reach - 5)
            plan.fill(spot, tone, petals)


def _foot(plan, ramp, seed):
    """A sombra de contato no pé da parede: um fio escuro e uma faixa um tom acima dele, de
    beira torta. É o que resta da moldura nos temas em que o chão chega solto até a parede."""
    edge = 5 + (plan.grain(14, seed + 30, 2) - 0.5) * 7
    plan.fill(~plan.wall & (plan.round < edge), 1, ramp)
    plan.fill(~plan.wall & (plan.square < 2), 0, ramp)


def frame_mine(plan, spec):
    """Pedrisco que se solta da rocha e junta no pé dela, em montes. Entre um monte e outro fica
    só a sombra da parede no piso."""
    seed, ramp = spec["seed"] + 200, spec["f"]
    _foot(plan, ramp, seed)
    labels, gap = voronoi((4 * T, 4 * T), 1100, seed + 3)
    size, tint = per_label(labels, seed + 4), per_label(labels, seed + 8)
    labels, gap, size, tint = (np.tile(part, (PLAN // 4, PLAN // 4)) for part in (labels, gap, size, tint))
    heap = np.clip((plan.grain(5, seed, 2) - 0.46) * 90, 0, 17) - plan.round
    stone = ~plan.wall & (gap > 1.0) & (heap > size * 9) & (plan.square < HALF - 2)
    value = 0.36 + (tint - 0.5) * 0.14 + relief(np.minimum(gap, 3) * 1.4, 0.14)
    plan.fill(np.roll(stone, 1, 0) & ~stone & ~plan.wall, 0, ramp)
    plan.fill(stone, quantize(value, ramp, 1, 4), ramp)


def frame(name, spec):
    plan = Plan()
    globals()["frame_" + name](plan, spec)
    plan.image[plan.wall] = 0
    return plan.cut()
