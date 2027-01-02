"""A escadaria, na pedra de cada tema: o lance de degraus na face de um chão alto. A escada
entre andares está em spiral.py.

O piso do degrau é claro, da cor do chão, e o espelho, escuro, da cor da parede. É essa troca
que se lê de longe como escada.
"""

import numpy as np

from . import palette
from .ground import T, paint, per_label, quantize

INK = (*palette.rgb(palette.INK), 255)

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


def _slabs(row, x, seed):
    """As emendas das lajes, desencontradas das do degrau vizinho, e o número de cada laje no
    degrau dela."""
    rng = np.random.default_rng(seed)
    seam, slab = np.zeros(row.shape, bool), np.zeros(row.shape, int)
    for index in range(row.max() + 1):
        for spot in JOINTS[index % 2]:
            at = spot + (rng.integers(-3, 4) if spot % T else 0)
            seam |= (row == index) & (x == at)
            slab += (row == index) & (x >= at)
    return seam, slab


def _dim(spec):
    """Quanto o piso do degrau escurece num tema de chão escuro (THEMES). A quina perde o dobro."""
    return 0.07 * spec.get("dim", 0)


def flight(spec, tiles):
    """O lance de quatro casas de largura (JOINTS), com a altura da face: tiles casas. Quanto
    mais baixo o degrau, mais escuro, como o chão a que ele leva."""
    y, x = np.mgrid[0 : tiles * T, 0 : 4 * T]
    row, deep = y // STEP, y % STEP
    fall = row / row.max()
    seam, slab = _slabs(row, x, spec["seed"] + 171)
    slab = np.where(row % 2 & slab % 2, 9, slab)
    tone = per_label(row * 10 + slab, spec["seed"] + 172, -0.045, 0.045)
    first = row == 0
    tread = 0.70 - _dim(spec) - 0.15 * fall + tone - 0.14 * seam
    tread = np.where(first, tread, np.select([deep == 0, deep == 1], [0.24, tread - 0.14], tread))
    tread = np.where(deep == TREAD - 1, 0.93 - 2 * _dim(spec) - 0.12 * fall, tread)
    riser = 0.34 - 0.10 * fall + tone - 0.12 * seam
    riser = np.select([deep == TREAD, deep == TREAD + 1], [0.02, riser - 0.10], riser)
    aside = x - RAIL
    tread = tread - 0.16 * (aside < SHADE - deep // 4)
    riser = riser - 0.08 * (aside < SHADE - 2)
    top, front = quantize(tread, spec["f"], 0, 6), quantize(riser, spec["w"], 0, 4)
    image = np.where((deep < TREAD)[..., None], paint(top, spec["f"]), paint(front, spec["w"]))
    _rail(image, x, y, spec["w"], WEST_RAIL, 0)
    _rail(image, x - (4 * T - RAIL), y, spec["w"], EAST_RAIL, 9)
    image[-1] = INK
    return image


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
