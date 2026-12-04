"""Decalque das folhas do Magnific para os desenhos do mundo de chegada
(pedido de Marcelo em 2026-12-04, com a referência dele de mundo).

As folhas ficam em /mnt/project-files/mundo-gba/magnific/. Cada peça é
achada sozinha na folha (manchas que não são o fundo branco), o tamanho do
pixel da folha é medido e o decalque leva cada casa à cor mais próxima de
um grupo de cores da paleta mestra.

Uso: python3 tools/art/world_trace.py  (grava a prévia das peças)
"""

import pathlib

import numpy as np
from PIL import Image

import trace

SHEETS = pathlib.Path("/mnt/project-files/mundo-gba/magnific")
GREEN = ["#12332f", "#1f5a3a", "#2f8a45", "#59b84c", "#a4dc5a", "#dff29a"]
EARTH = ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"]
STONE = ["#1b1926", "#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6"]
INKS = ["#0e0b0d", "#1e181e"]
GOLD = ["#d99a1c", "#f7c53a", "#fff1a8", "#c85a1e", "#f08c2e", "#f4f1ea", "#ffffff", "#c7c1cf", "#5e1830", "#9c2338"]
BLUE = ["#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff", "#ffffff"]
PURPLE = ["#1f1238", "#2e1a4f", "#55308f", "#8a59d0", "#c3a0f0"]
RED = ["#5e1830", "#9c2338", "#d83a3f", "#f0705c"]
FROST = ["#5a7fb5", "#86a9d6", "#b4cdec", "#c6efff", "#6cc3f2", "#3b7bdc", "#27409a", "#1a2452", "#f4f1ea", "#ffffff"]
FLOWERS = ["#d83a3f", "#f7c53a", "#6cc3f2", "#e49aa4", "#ffffff"]


def pieces(path, min_area=400):
    """Caixas das peças da folha: manchas ligadas que não são fundo branco."""
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    solid = (np.abs(im - 255).sum(axis=2) > 60)
    small = solid[::4, ::4]
    h, w = small.shape
    seen = np.zeros_like(small)
    boxes = []
    for y in range(h):
        for x in range(w):
            if small[y, x] and not seen[y, x]:
                todo, pts = [(y, x)], []
                seen[y, x] = True
                while todo:
                    cy, cx = todo.pop()
                    pts.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and small[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                todo.append((ny, nx))
                if len(pts) * 16 >= min_area:
                    ys, xs = zip(*pts)
                    boxes.append((max(0, min(xs) * 4 - 8), max(0, min(ys) * 4 - 8), min(w * 4, max(xs) * 4 + 12), min(h * 4, max(ys) * 4 + 12)))
    boxes.sort(key=lambda b: (b[1] // 200, b[0]))
    return boxes


def pixel_size(path, box):
    """Tamanho do pixel da folha dentro da caixa: o maior passo cuja grade
    deixa as casas quase tão uniformes quanto o melhor passo."""
    im = np.asarray(Image.open(path).convert("RGB").crop(box)).astype(float)
    h, w = im.shape[:2]
    scores = {}
    for size in np.arange(4.0, 16.01, 0.25):
        best = None
        for off in np.arange(0, size, 1.0):
            err, n = 0.0, 0
            for j in range(int((h - off) / size)):
                for i in range(0, int((w - off) / size), 2):
                    y0, x0 = int(off + j * size) + 1, int(off + i * size) + 1
                    b = im[y0 : int(off + (j + 1) * size), x0 : int(off + (i + 1) * size)]
                    if b.size:
                        err += b.reshape(-1, 3).std(axis=0).sum()
                        n += 1
            e = err / max(n, 1)
            best = e if best is None else min(best, e)
        scores[size] = best
    low = min(scores.values())
    return max(s for s, e in scores.items() if e <= low * 1.25 + 2)


def take(sheet, index, colors, size=None, soft=None):
    path = SHEETS / sheet
    box = pieces(path)[index]
    size = size or pixel_size(path, box)
    c = trace.trace(path, box, size, colors + INKS)
    if soft is not None:
        c = trace.clean(c, soft)
    return c, size


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        for i, b in enumerate(pieces(SHEETS / name)):
            print(name, i, b)
