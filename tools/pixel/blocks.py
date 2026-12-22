"""Bloqueios pintados: gelo, muralha de ferro, poças e molduras de chão.

Cada um é pintado inteiro, no tamanho em casas em que aparece no jogo, com o
topo nas casas de trás e a face na da frente. A folha tem uma sequência por
tamanho, com o nome "LxA", e o pé fica no meio da base.
"""

import numpy as np

from . import fx, palette
from .ground import T, Rng, edge_distance, fbm, quantize, relief, voronoi

# Quanto o desenho passa acima da primeira casa.
RISE = 9
FACE = 38


def _frame(w, h, cut=4):
    """Máscara do bloco com cantos cortados, e a linha entre topo e face."""
    wide, tall = w * T - 2, h * T + RISE - 2
    y, x = np.mgrid[0:tall, 0:wide]
    corner = np.minimum(x, wide - 1 - x) + np.minimum(y, tall - 1 - y)
    return corner >= cut, x, y, tall - FACE


def _ink(image):
    """Contorno de tinta por fora, com a imagem um pixel maior de cada lado."""
    h, w = image.shape[:2]
    out = np.zeros((h + 2, w + 2, 4), np.uint8)
    out[1:-1, 1:-1] = image
    return fx.outline(out)


def ice(w, h, kind="ice", seed=5):
    """Bloco de gelo. ice é o comum, claro. thick tem capa de geada branca e
    miolo azul. eternal é quase preto, com veios brancos."""
    mask, x, y, line = _frame(w, h, 5)
    shape = mask.shape
    ramp, top, low, high = {
        "ice": ("ice", 0.80, 0.60, 0.34),
        "thick": ("blue", 0.62, 0.46, 0.20),
        "eternal": ("blue", 0.44, 0.24, 0.08),
    }[kind]
    seed += w * 7 + h * 13
    cells = max(4, w * h * 4)
    labels, gap = voronoi(shape, cells, seed, 0.8)
    tilt = Rng(seed + 1).rand(labels.max() + 1)[labels] - 0.5
    grain = fbm(shape, 6, seed + 2, 2) - 0.5
    face = y >= line
    depth = np.clip((y - line) / FACE, 0, 1)
    value = np.where(face, low + (high - low) * depth, top)
    value = value + tilt * np.where(face, 0.16, 0.09) + grain * 0.10
    # Facetas: aresta clara de um lado e escura do outro.
    edge = gap < 1.0
    value += np.where(edge, 0.14, 0.0)
    # Reflexos compridos, na diagonal.
    slant = (x + np.where(face, y - line, y * 0.8)) % 58
    value += np.where((slant < 5) | ((slant > 8) & (slant < 10)), 0.13, 0.0)
    # Quinas: a luz pega o alto e a esquerda.
    value += np.where(face & (y < line + 2), 0.30, 0.0)
    value += np.where(x < 2, 0.16, 0.0) - np.where(x > shape[1] - 4, 0.12, 0.0)
    value += np.where(~face & (y < 2), 0.18, 0.0)
    value -= np.where(y > shape[0] - 4, 0.14, 0.0)
    if kind == "eternal":
        _l, veins = voronoi(shape, max(3, w * h * 2), seed + 9, 0.7)
        wave = fbm(shape, 9, seed + 4, 2) * 5
        value = np.where(np.abs(veins - wave) < 0.9, 0.95, np.where(np.abs(veins - wave) < 2.1, 0.62, value))
    steps = len(palette.RAMPS[ramp])
    image = np.zeros(shape + (4,), np.uint8)
    colors = np.array(palette.ramp(ramp), np.uint8)
    image[..., :3] = colors[np.clip((value * steps).astype(int), 0, steps - 1)]
    image[..., 3] = np.where(mask, 255, 0)
    if kind == "thick":
        _frost(image, mask, x, y, line, seed)
    return _ink(image)


def _frost(image, mask, x, y, line, seed):
    """Capa de geada: cobre a borda do topo e escorre pela face."""
    rng = Rng(seed + 20)
    wide = image.shape[1]
    drip = np.zeros(wide)
    at = 0
    while at < wide:
        size = rng.randint(7, 14)
        long = rng.randint(4, 15)
        for i in range(size):
            if at + i < wide:
                u = (i + 0.5) / size * 2 - 1
                drip[at + i] = long * np.sqrt(max(0.0, 1 - u * u))
        at += size
    inner = np.minimum(np.minimum(x, wide - 1 - x), y)
    rough = fbm(image.shape[:2], 8, seed + 3, 2) * 7
    top = (y < line) & (inner < 5 + rough)
    lip = (y >= line - 7 - rough * 0.6) & (y < line + 2 + drip[x])
    snow = mask & (top | lip)
    colors = palette.ramp("ice")
    image[snow, :3] = colors[5]
    below = np.roll(snow, -1, 0) & snow
    rim = snow & ~below
    image[rim, :3] = colors[3]
    shade = snow & (y >= line) & (x % 2 == 0) & (y % 2 == 0)
    image[shade, :3] = colors[4]
    drop = np.roll(snow, 2, 0) & ~snow & mask
    image[drop, :3] = palette.ramp("blue")[1]


def iron(w, h, seed=3):
    """Muralha de ferro: chapas rebitadas, com ferrugem escorrendo."""
    mask, x, y, line = _frame(w, h, 3)
    shape = mask.shape
    face = y >= line
    row = np.where(face, 1000 + (y - line) // 20, y // 24)
    offset = np.where(face & ((y - line) // 20 % 2 == 1), 24, 0)
    column = (x + offset) // 48
    _u, labels = np.unique(row * 100 + column, return_inverse=True)
    labels = labels.reshape(shape)
    away = edge_distance(labels, 6)
    away = np.minimum(away, np.minimum(np.minimum(x, shape[1] - 1 - x), np.minimum(y, shape[0] - 1 - y)))
    grain = fbm(shape, 10, seed, 3) - 0.5
    value = np.where(face, 0.44, 0.62) + relief(np.minimum(away, 2.0) * 1.5, 0.15) + grain * 0.12
    value -= np.where(away < 1, 0.2, 0.0)
    value += np.where(((x + y) % 40 < 3) & (away > 2), 0.08, 0.0)
    image = np.zeros(shape + (4,), np.uint8)
    colors = np.array(palette.ramp("iron"), np.uint8)
    image[..., :3] = colors[np.clip((value * 6).astype(int), 0, 5)]
    rust = np.array(palette.ramp("orange"), np.uint8)
    run = fbm(shape, (3, 16), seed + 8, 2)
    old = face & (run > 0.66) & (away > 0)
    image[old, :3] = rust[np.clip(((run - 0.66) * 9).astype(int), 0, 1)][old]
    # Rebites nos quatro cantos de cada chapa.
    for part in np.unique(labels):
        ys, xs = np.nonzero(labels == part)
        if xs.max() - xs.min() < 10 or ys.max() - ys.min() < 10:
            continue
        for ry in (ys.min() + 4, ys.max() - 4):
            for rx in (xs.min() + 4, xs.max() - 4):
                for dy, dx, tone in ((0, 0, 5), (0, 1, 4), (1, 0, 4), (1, 1, 2), (2, 0, 0), (2, 1, 0), (0, 2, 1), (1, 2, 1)):
                    if ry + dy < shape[0] and rx + dx < shape[1]:
                        image[ry + dy, rx + dx, :3] = colors[tone]
    image[..., 3] = np.where(mask, 255, 0)
    return _ink(image)


def placed(image, cell, base=0):
    """Encosta o desenho no meio da base do quadro."""
    w, h = cell
    out = np.zeros((h, w, 4), np.uint8)
    ih, iw = image.shape[:2]
    left, top = (w - iw) // 2, h - base - ih
    crop = max(0, -top)
    out[top + crop : top + ih, left : left + iw] = image[crop:]
    return out


def puddle(w, h, stage):
    """Poça do gelo derretido: 0 cheia, 1 secando, 2 as últimas gotas."""
    wide, tall = w * T, h * T
    rng = Rng(w * 31 + h * 17 + 4)
    count = w * h * 3
    size = (1.0, 0.72, 0.36)[stage]
    balls = []
    for i in range(count):
        cx = wide * (0.5 + (rng.rand() - 0.5) * 0.56)
        cy = tall * (0.52 + (rng.rand() - 0.5) * 0.50)
        r = (13 + rng.rand() * 7) * size
        balls.append((cx, cy, r))
    return fx.pool(wide, tall, balls, 7 + w, "ice", low=0.30, high=0.86, rim=1, shine=palette.WHITE)
