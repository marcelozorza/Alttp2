"""A muralha de ferro.

É pintada inteira, no tamanho em casas em que aparece no jogo, com o topo nas
casas de trás e a face na da frente. A folha tem uma sequência por tamanho, com
o nome "LxA", e o pé fica no meio da base.
"""

import numpy as np

from . import fx, palette
from .ground import T, edge_distance, fbm, relief

# Quanto o desenho passa acima da primeira casa.
RISE = 9
FACE = 38


def iron(w, h, seed=3):
    """Muralha de ferro: chapas rebitadas, com ferrugem escorrendo."""
    shape = tall, wide = h * T + RISE - 2, w * T - 2
    y, x = np.mgrid[0:tall, 0:wide]
    # Os cantos cortados, e a linha entre o topo e a face.
    mask = np.minimum(x, wide - 1 - x) + np.minimum(y, tall - 1 - y) >= 3
    line = tall - FACE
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
    # O contorno fica por fora, e o desenho cresce um pixel de cada lado.
    return fx.outline(np.pad(image, ((1, 1), (1, 1), (0, 0))))


def placed(image, cell, base=0):
    """Encosta o desenho no meio da base do quadro."""
    w, h = cell
    out = np.zeros((h, w, 4), np.uint8)
    ih, iw = image.shape[:2]
    left, top = (w - iw) // 2, h - base - ih
    crop = max(0, -top)
    out[top + crop : top + ih, left : left + iw] = image[crop:]
    return out
