"""O chão da sala da toupeira, por baixo da plataforma giratória e dos trilhos: a terra revolvida em
quatro cristas, de cada lugar em que ela se agarra na parede até a plataforma, e os túneis que
desabaram ao pé da parede do sul. A crista é mais escura que o monte em que ela anda, e nenhum
túnel tem boca, para não parecer passagem.
"""

import numpy as np

from .emblems import Canvas
from .ground import T, per_label, quantize, relief, voronoi
from .patches import _segment, _wander
from .track import shift

# O pedaço da sala, em casas, com a plataforma no meio dele. A primeira linha é do fosso.
AREA = 8, 16


def dug(spec):
    c, seed, ramp = Canvas((AREA[0] * T, AREA[1] * T)), spec["seed"] + 440, spec["f"]
    draw = np.random.default_rng(seed)
    height, spine = np.zeros(c.shape), np.zeros(c.shape, bool)
    for start, end in (((-192, -152), (-50, -56)), ((144, -152), (48, -58)), ((-394, 24), (-76, 8)), ((394, 24), (76, 12))):
        path = _wander(draw, start, end, 36, 13)
        for i, (p, q) in enumerate(zip(path, path[1:])):
            far, along = _segment(c, p, q)
            t = (i + along) / (len(path) - 1)
            wide = 11.5 + 2.0 * np.sin(t * 11 + i) - 6 * np.clip(t * 5 - 4, 0, 1)
            height = np.maximum(height, 1 - (far / wide) ** 2)
            spine |= far < 1.1
    # O túnel é uma cova rasa encostada na parede, com a terra que subiu em volta e as pedras que
    # caíram dentro.
    sunk, rocks = np.zeros(c.shape), np.zeros(c.shape, bool)
    for x, wide in ((-250, 46), (110, 36), (288, 50)):
        away = np.hypot((c.x - x) / wide, (c.y - 192) / (wide * 0.84)) + (c.noise(18, seed + 6 + x) - 0.5) * 0.3
        height = np.maximum(height, np.where(away < 1.05, 1 - np.abs(away - 0.72) * 2.2, 0))
        sunk = np.maximum(sunk, np.clip((0.66 - away) * 4, 0, 1))
        rocks |= away < 0.6
    labels, gap = voronoi(c.shape, (45, 90), seed + 1)
    count = np.maximum(1, np.bincount(labels.ravel()))
    middle = (np.bincount(labels.ravel(), height.ravel()) / count)[labels]
    clod = (sunk > 0) | (middle > 0.16 + 0.34 * per_label(labels, seed + 2))
    clod &= c.y > 3 - 3 * T
    c.fill((shift(clod, 2, 1) | shift(clod, 1, 2)) & ~clod, 1, ramp)
    swell = np.sqrt(np.clip(height, 0, 1)) * 10 + np.minimum(gap, 2.6) * 1.5 + c.noise(7, seed + 3, 2) * 2
    value = 0.27 + 0.07 * per_label(labels, seed + 4) - 0.13 * sunk + relief(swell - 7 * sunk, 0.15)
    c.fill(clod, quantize(value, ramp, 0, 4), ramp)
    c.fill(clod & (gap < 0.8), 1, ramp)
    # A terra abre no alto da crista, como em toda galeria rasa.
    c.fill(clod & spine & (c.noise(12, seed + 5, 2) > 0.47), 0, ramp)
    big, gap = voronoi(c.shape, (26, 52), seed + 7)
    fallen = rocks & (per_label(big, seed + 8) < 0.42) & (gap > 2)
    c.fill(shift(fallen, 2, 1) & ~fallen & rocks, 0, ramp)
    value = 0.36 + 0.08 * per_label(big, seed + 9) + relief(np.minimum(gap, 5) * 1.4, 0.2)
    c.fill(fallen, quantize(value, ramp, 1, 5), ramp)
    return c.image
