"""As escadas, na pedra de cada tema: o lance de degraus na face de um chão alto (flight) e
o vão na parede do norte que leva a outro andar (well), dentro do mesmo arco dos portões.

Vistas de frente, as duas usam o mesmo degrau: o piso é claro, da cor do chão, e o espelho,
escuro, da cor da parede. É essa troca que se lê de longe como escada.
"""

import numpy as np
from scipy import ndimage

from . import fx, palette
from .ground import T, paint, per_label, quantize

INK, BLACK = (*palette.rgb(palette.INK), 255), (*palette.rgb(palette.BLACK), 255)

# O lance: altura de um degrau e quanto dela é piso, e a guarda de pedra de cada lado, do
# contorno de fora ao de dentro, em tons da rampa.
STEP, TREAD = 16, 10
WEST_RAIL = (None, 6, 5, 5, 5, 4, 4, 2, None)
EAST_RAIL = (None, 6, 5, 5, 5, 4, 4, 2, None)[::-1]
RAIL, STONE = len(WEST_RAIL), 24
# Quanto a guarda do oeste sombreia o piso e o espelho.
SHADE = 5
# As emendas das lajes do lance, nos degraus pares e nos ímpares. O lance tem quatro casas: as
# pontas e as duas do meio, que se revezam nos mais largos. Por isso a emenda dos pares cai na
# divisa das casas, e a laje dos ímpares que passa por ela tem o mesmo tom em todas.
JOINTS = ((22, T, 73, 2 * T, 117, 3 * T, 170), (35, 60, 84, 109, 131, 157))

# O vão: altura do espelho e do piso de cada degrau que sobe, e a dos pisos que descem, cada
# vez mais fundos. Os dois se estreitam para o fundo. A barra do alto da tela cobre o que
# passa de uma casa do chão, e é dentro dela que a luz e o breu têm de aparecer.
RISE, GOING, UPWARD = 6, 5, 3
DOWNWARD = (10, 8, 7, 5)
HALF, NARROWING = 46, 3


def _slabs(row, x, joints, seed):
    """As emendas das lajes, desencontradas das do degrau vizinho, e o número de cada laje no
    degrau dela."""
    rng = np.random.default_rng(seed)
    seam, slab = np.zeros(row.shape, bool), np.zeros(row.shape, int)
    for index in range(row.max() + 1):
        for spot in joints[index % 2]:
            at = spot + (rng.integers(-3, 4) if spot % T else 0)
            seam |= (row == index) & (x == at)
            slab += (row == index) & (x >= at)
    return seam, slab


def _tones(row, slab, seed):
    return per_label(row * 10 + slab, seed, -0.045, 0.045)


def _dim(spec):
    """Quanto o piso do degrau escurece num tema de chão escuro (THEMES). A quina perde o dobro."""
    return 0.07 * spec.get("dim", 0)


def flight(spec, tiles):
    """O lance de quatro casas de largura (JOINTS), com a altura da face: tiles casas. Quanto
    mais baixo o degrau, mais escuro, como o chão a que ele leva."""
    y, x = np.mgrid[0 : tiles * T, 0 : 4 * T]
    row, deep = y // STEP, y % STEP
    fall = row / row.max()
    seam, slab = _slabs(row, x, JOINTS, spec["seed"] + 171)
    tone = _tones(row, np.where(row % 2 & slab % 2, 9, slab), spec["seed"] + 172)
    first = row == 0
    tread = 0.70 - _dim(spec) - 0.15 * fall + tone - 0.14 * seam
    tread = np.where(first, tread, np.select([deep == 0, deep == 1], [0.24, tread - 0.14], tread))
    tread = np.where(deep == TREAD - 1, 0.93 - 2 * _dim(spec) - 0.12 * fall, tread)
    riser = 0.34 - 0.10 * fall + tone - 0.12 * seam
    riser = np.select([deep == TREAD, deep == TREAD + 1], [0.02, riser - 0.10], riser)
    aside = x - RAIL
    tread = tread - 0.16 * (aside < SHADE - deep // 4)
    riser = riser - 0.08 * (aside < SHADE - 2)
    image = _stone(spec, deep < TREAD, tread, riser, 4)
    _rail(image, x, y, spec["w"], WEST_RAIL, 0)
    _rail(image, x - (4 * T - RAIL), y, spec["w"], EAST_RAIL, 9)
    image[-1] = INK
    return image


def _stone(spec, is_tread, tread, riser, highest):
    top, front = quantize(tread, spec["f"], 0, 6), quantize(riser, spec["w"], 0, highest)
    return np.where(is_tread[..., None], paint(top, spec["f"]), paint(front, spec["w"]))


def _rail(image, across, y, ramp, tones, offset):
    """Uma guarda: o alto dela em pedras, e no pé a face, que encosta no chão."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    foot = len(image) - 7
    for column, tone in enumerate(tones):
        here = across == column
        if tone is None:
            image[here] = INK
            continue
        joint = (y + offset) % STONE
        stone = np.select([joint == 0, joint == 1], [max(tone - 3, 0), min(tone + 1, 6)], tone)
        stone = np.select([y > foot + 1, y == foot + 1], [2, 4], stone)
        image[here, :3] = colors[stone[here]]
        image[here & (y == foot)] = INK


def well(spec, arch, foot, up):
    """O vão de duas casas, com o arco por cima. foot é onde fica no quadro o meio do pé."""
    y, x = np.mgrid[0 : arch.shape[0], 0 : arch.shape[1]]
    high, aside = foot[1] - 1 - y, x - foot[0]
    inside = _upward(spec, high, aside) if up else _downward(spec, high, aside)
    inside[~_opening(arch, foot)] = 0
    return fx.over(inside, arch)


def _opening(arch, foot):
    """O que se vê por dentro do arco, até o chão."""
    free = arch[..., 3] == 0
    free[foot[1] :] = False
    parts, _count = ndimage.label(free)
    return parts == parts[foot[1] - 20, foot[0]]


def _upward(spec, high, aside):
    """Degraus que clareiam até a luz do andar de cima, fria. Amarela, ela se confundiria com a
    porta de saída da dungeon."""
    pitch = RISE + GOING
    row, up = np.clip(high // pitch, 0, UPWARD - 1), high % pitch
    lit = row / (UPWARD - 1)
    seam, slab = _slabs(row, aside, ((-4, 22), (-18, 12)), spec["seed"] + 191)
    tone = _tones(row, slab, spec["seed"] + 192)
    riser = 0.24 + 0.26 * lit + tone - 0.12 * seam
    riser = np.select([up == RISE - 1, up == 0], [0.04 + 0.14 * lit, riser - 0.10], riser)
    dim = _dim(spec) * (1 - lit)
    tread = 0.46 - dim + 0.40 * lit + tone - 0.14 * seam
    tread = np.select([up == RISE, up == pitch - 1], [0.72 - 2 * dim + 0.27 * lit, tread - 0.10], tread)
    image = _stone(spec, up >= RISE, tread, riser, 5)
    half = HALF - NARROWING * row
    past, edge = high - UPWARD * pitch, half - np.abs(aside)
    glow = np.select([(past < 1) | (edge < 2), (past < 3) | (edge < 5)], [4, 5], 6)
    image[past >= 0] = paint(glow, "sky_floor")[past >= 0]
    sides = paint(np.clip(1 + high // 13, 1, 6), spec["w"])
    return _between(image, sides, aside, half)


def _downward(spec, high, aside):
    """Pisos que escurecem até o breu do andar de baixo. Descendo, o espelho não se vê: cada
    piso começa na sombra do que veio antes."""
    edges = np.cumsum((0,) + DOWNWARD)
    row = np.clip(np.searchsorted(edges, high, side="right") - 1, 0, len(DOWNWARD) - 1)
    up, size = high - edges[row], np.array(DOWNWARD)[row]
    dark = row / (len(DOWNWARD) - 1)
    seam, slab = _slabs(row, aside, ((-4, 22), (-18, 12)), spec["seed"] + 191)
    tone = _tones(row, slab, spec["seed"] + 192)
    dim = _dim(spec) * (1 - dark)
    tread = 0.50 - dim - 0.44 * dark + tone * (1 - dark) - 0.13 * seam
    tread = np.where((up < 2) & (row > 0), tread - 0.18, tread)
    tread = np.where(up == size - 1, 0.74 - 2 * dim - 0.60 * dark, tread)
    image = paint(quantize(tread, spec["f"], 0, 6), spec["f"])
    sides = paint(np.clip((3.2 - high / 11).astype(int), 0, 3), spec["w"])
    sides[high > 30] = INK
    half = np.where(high >= edges[-1], len(aside[0]), HALF - NARROWING * row)
    image[high >= edges[-1]] = BLACK
    return _between(image, sides, aside, half)


def _between(steps, sides, aside, half):
    """Os degraus entre as duas paredes do vão, com o contorno onde elas se encontram."""
    image = np.where((np.abs(aside) < half)[..., None], steps, sides).astype(np.uint8)
    image[np.abs(aside) == half] = INK
    return image
