"""O chão da sala da toupeira, que é só de terra (Marcelo, 2026-12-27): as cristas dos túneis em que
ela corre, que se cruzam e chegam à cova rasa em que ela dorme, no meio, e os que desabaram ao pé da
parede do sul. A crista é mais escura que o monte em que ela anda, e nenhum túnel tem boca, para não
parecer passagem.
"""

import numpy as np

from .emblems import Canvas
from .ground import T, per_label, quantize, relief, voronoi
from .patches import _segment, _wander
from .track import shift

# O piso da sala, em casas, com o meio dela no meio dele.
AREA = 8, 18
# Por onde os túneis passam, em pixels de arte a partir do meio, e a cova: o raio e o quanto a terra
# que saiu dela se espalha em volta.
TUNNELS = (
    ((-432, -92), (-298, -122), (-170, -96), (-112, -26), (-52, -14)),
    ((432, 88), (308, 122), (196, 104), (124, 34), (56, 18)),
    ((-330, 192), (-262, 96), (-150, 70), (-40, 122), (92, 128), (188, 44), (212, -62), (320, -118), (432, -84)),
    ((-150, -192), (-92, -128), (22, -142), (118, -96), (172, -8)),
)
NEST, HEAP = 50.0, 26.0


def dug(spec):
    # Nasce com uma casa de sobra em volta, porque os torrões dão a volta na borda.
    c, seed, ramp = Canvas(((AREA[0] + 2) * T, (AREA[1] + 2) * T)), spec["seed"] + 440, spec["f"]
    draw = np.random.default_rng(seed)
    height, spine = np.zeros(c.shape), np.zeros(c.shape, bool)
    for stops in TUNNELS:
        path = [stops[0]]
        for start, end in zip(stops, stops[1:]):
            path += _wander(draw, start, end, 36, 9)[1:]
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
    # A cova: a terra que ela tirou fica em volta, em montes desiguais, e o fundo é liso, do corpo
    # dela. Inteira, a volta parecia a beira de um poço.
    away = np.hypot(c.x, c.y / 0.80) + (c.noise(26, seed + 10) - 0.5) * 20
    thick = HEAP * np.clip(0.25 + 0.55 * np.sin(c.a * 2 + 2.6) + 0.45 * np.sin(c.a * 3 + 0.6), 0, 1)
    height = np.maximum(height, np.clip(1 - ((away - NEST - HEAP * 0.4) / np.maximum(thick, 1)) ** 2, 0, 1))
    labels, gap = voronoi(c.shape, (56, 112), seed + 1)
    count = np.maximum(1, np.bincount(labels.ravel()))
    middle = (np.bincount(labels.ravel(), height.ravel()) / count)[labels]
    clod = (sunk > 0) | (middle > 0.16 + 0.34 * per_label(labels, seed + 2))
    clod &= (away > NEST - HEAP * 0.5) | (per_label(labels, seed + 11) < 0.10)
    c.fill((shift(clod, 2, 1) | shift(clod, 1, 2)) & ~clod, 1, ramp)
    swell = np.sqrt(np.clip(height, 0, 1)) * 10 + np.minimum(gap, 2.6) * 1.5 + c.noise(7, seed + 3, 2) * 2
    value = 0.27 + 0.07 * per_label(labels, seed + 4) - 0.13 * sunk + relief(swell - 7 * sunk, 0.15)
    c.fill(clod, quantize(value, ramp, 0, 4), ramp)
    c.fill(clod & (gap < 0.8), 1, ramp)
    # A terra abre no alto da crista, como em toda galeria rasa.
    c.fill(clod & spine & (c.noise(12, seed + 5, 2) > 0.47), 0, ramp)
    big, gap = voronoi(c.shape, (32, 65), seed + 7)
    fallen = rocks & (per_label(big, seed + 8) < 0.42) & (gap > 2)
    c.fill(shift(fallen, 2, 1) & ~fallen & rocks, 0, ramp)
    value = 0.36 + 0.08 * per_label(big, seed + 9) + relief(np.minimum(gap, 5) * 1.4, 0.2)
    c.fill(fallen, quantize(value, ramp, 1, 5), ramp)
    return c.image[T:-T, T:-T]
