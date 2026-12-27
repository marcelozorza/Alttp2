"""O buraco negro do castelo final (world/black_hole.gd): as pinceladas que o shader enrola em
espiral, a rampa delas e as lascas do piso que ele puxa."""

import math

import numpy as np

from .. import sdf
from ..ground import Rng
from ..sdf import Material, Model
from ..sheet import Ramp, Sheet, Still

# Na folha das pinceladas, a largura é a volta inteira e a altura, o caminho até o meio. Cada
# uma vai com a ponta larga na frente e o rabo que afina atrás. Quantas são, a meia largura e o
# comprimento de cada uma, em pixels.
STROKES = (192, 96)
COUNT, HALF, LONG = 26, (4, 15), (40, 90)
# O redondo da ponta e o amaciado da borda delas.
NOSE, EDGE = 6.0, 1.8
SEED = 5

CELL, FOOT = (39, 39), (18, 18)
TURNS = 8
# Meio comprimento das lascas, da que se solta do piso à que some no meio.
CHIPS = {"big": 8.0, "mid": 5.4, "small": 3.2}
SLAB = Material("keep_floor", shift=0.16, contrast=1.1)
BROKEN = Material("keep_floor", shift=-0.10)


def items():
    chips = Sheet("black_hole_chips", CELL, FOOT)
    for name, size in CHIPS.items():
        chips.run(name, lambda t, size=size: _chip(size, t), TURNS)
    return [Still("black_hole_strokes", _strokes), Ramp("black_hole_ramp", "void"), chips]


def _strokes():
    """As pinceladas, em branco, com a força na transparência. A folha se repete nos dois sentidos."""
    w, h = STROKES
    rng = Rng(SEED)
    v, u = np.mgrid[0:h, 0:w] + 0.5
    force = np.zeros((h, w))
    for _stroke in range(COUNT):
        at, along = rng.uniform(0, w), rng.uniform(0, h)
        half = HALF[0] + (HALF[1] - HALF[0]) * rng.rand() ** 1.6
        long, strong = rng.uniform(*LONG), rng.uniform(0.5, 1.0)
        aside = np.abs((u - at + w / 2) % w - w / 2)
        behind = (v - along) % h
        tail = np.clip(1 - behind / long, 0, 1)
        nose = np.clip(1 + (behind - h) / NOSE, 0, 1)
        wide = half * np.maximum(tail**0.6, nose) + 0.01
        force = np.maximum(force, strong * np.maximum(tail**0.7, nose) * np.clip((1 - aside / wide) * EDGE, 0, 1))
    image = np.full((h, w, 4), 255, np.uint8)
    image[..., 3] = np.round(force * 255)
    return image


def _chip(size, t):
    """Uma lasca de laje, com a face lisa em cima e a quebra dos lados, que gira no ar."""
    m = Model()
    turn = t * math.tau
    with m.push((0, 0, 0), (34 * math.sin(turn), t * 360.0, 30 * math.cos(turn))):
        m.box((0, 0, 0), (size, size * 0.24, size * 0.70), BROKEN, round=0.6)
        m.box((size * 0.06, size * 0.20, -size * 0.04), (size * 0.86, size * 0.10, size * 0.58), SLAB, round=0.4)
        m.box((-size * 0.74, 0, size * 0.44), (size * 0.40, size * 0.22, size * 0.40), BROKEN, rot=(0, 38, 0), round=0.5)
    return sdf.render(m, CELL, FOOT)
