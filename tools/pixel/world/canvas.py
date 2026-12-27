"""A tela em que o chão do mundo é pintado. Cada ponto guarda uma rampa da paleta e
um tom dela, em vez de uma cor: a sombra só desce o tom e continua na paleta.

Ficam aqui também os carimbos miúdos do chão inteiro, as folhas e as pedrinhas.
"""

from copy import copy

import numpy as np
from scipy import ndimage

from .. import palette
from ..ground import Rng
from . import layout as L

SHAPE = (L.HEIGHT * L.T, L.WIDTH * L.T)
NAMES = list(palette.RAMPS)

BLADES = [
    ["a..a", ".aa.", ".bb."],
    ["..a", "a.a", "aba", ".b."],
    ["a...a", ".a.a.", ".aba.", "..b.."],
    ["a.", "ab", ".b"],
    [".a.", "aab", ".b."],
]
PEBBLES = [
    [".ll.", "lmmd", ".dd."],
    ["ll", "md"],
    [".lll.", "lmmmd", "mmmdd", ".ddd."],
    ["lm", "dd"],
]


class Terrain:
    """A tela. alpha é a água, que o shader anima (terrain.py), hard, onde há uma laje por
    cima do chão, e flood, onde se cai na água: ela e a face do barranco da margem."""

    def __init__(self):
        self.ramp = np.zeros(SHAPE, np.int16)
        self.tone = np.zeros(SHAPE, np.int16)
        self.alpha = np.full(SHAPE, 255, np.uint8)
        self.hard = np.zeros(SHAPE, bool)
        self.flood = np.zeros(SHAPE, bool)

    def part(self, window):
        """Um pedaço da tela, com os mesmos pincéis, que pinta nela mesma."""
        piece = copy(self)
        for layer in ("ramp", "tone", "alpha", "hard", "flood"):
            setattr(piece, layer, getattr(self, layer)[window])
        return piece

    def fill(self, mask, ramp, tone):
        self.ramp[mask] = NAMES.index(ramp)
        self.tone[mask] = tone[mask] if isinstance(tone, np.ndarray) else tone

    def shade(self, mask, by=1):
        """Escurece por tons, sem descer do primeiro."""
        self.tone[mask] = np.maximum(self.tone[mask] - by, 0)

    def light(self, mask, by=1):
        tops = np.array([len(palette.RAMPS[n]) - 1 for n in NAMES])
        self.tone[mask] = np.minimum(self.tone[mask] + by, tops[self.ramp[mask]])

    def dot(self, y, x, rows, ramps):
        """Carimbo com o pé em (y, x). ramps dá rampa e tom de cada letra."""
        height, width = self.ramp.shape
        top, left = y - len(rows) + 1, x - len(rows[0]) // 2
        for a, row in enumerate(rows):
            for b, char in enumerate(row):
                if char in " .":
                    continue
                py, px = top + a, left + b
                if 0 <= py < height and 0 <= px < width:
                    name, tone = ramps[char]
                    if name is None:
                        self.tone[py, px] = max(0, self.tone[py, px] + tone)
                    else:
                        self.ramp[py, px] = NAMES.index(name)
                        self.tone[py, px] = tone

    def stamp(self, image, top, left, ramps):
        """Carimba um desenho pronto, pintado só com as rampas dadas, e devolve
        onde ele ficou."""
        known = {rgb: (NAMES.index(name), tone) for name in ramps for tone, rgb in enumerate(palette.ramp(name))}
        known[palette.rgb(palette.INK)] = (NAMES.index(ramps[0]), 0)
        mask = np.zeros(SHAPE, bool)
        for y, x in np.argwhere(image[..., 3]):
            at = top + y, left + x
            self.ramp[at], self.tone[at] = known[tuple(int(v) for v in image[y, x, :3])]
            mask[at] = True
        self.alpha[mask] = 255
        return mask

    def image(self):
        steps = max(len(r) for r in palette.RAMPS.values())
        table = np.zeros((len(NAMES), steps, 3), np.uint8)
        for i, name in enumerate(NAMES):
            colors = palette.ramp(name)
            for j in range(steps):
                table[i, j] = colors[min(j, len(colors) - 1)]
        out = np.zeros(SHAPE + (4,), np.uint8)
        out[..., :3] = table[self.ramp, np.clip(self.tone, 0, steps - 1)]
        out[..., 3] = self.alpha
        return out


def disc(y, x, rx, ry):
    """Fatia de linhas e colunas de uma elipse, como índice."""
    top, left = max(0, int(y - ry)), max(0, int(x - rx))
    bottom, right = min(SHAPE[0], int(y + ry) + 1), min(SHAPE[1], int(x + rx) + 1)
    j, i = np.mgrid[top : max(top, bottom), left : max(left, right)]
    inside = ((i - x) / max(rx, 0.5)) ** 2 + ((j - y) / max(ry, 0.5)) ** 2 <= 1.0
    return j[inside], i[inside]


def pebbles(t, mask, count, seed, ramp, top=5):
    """Pedrinhas soltas. top é o tom do lado que pega luz."""
    rng = Rng(seed)
    ys, xs = np.nonzero(mask)
    for k in rng.randint(0, len(ys), count):
        colors = {"l": (ramp, top), "m": (ramp, top - 1), "d": (ramp, top - 3)}
        t.dot(ys[k], xs[k], PEBBLES[rng.randint(len(PEBBLES))], colors)


def tufts_on_edge(t, soft, ground, seed, ramp="grass", tone=4):
    """Folhas da relva por cima da borda de outro chão."""
    rng = Rng(seed)
    rim = soft & (ndimage.distance_transform_edt(soft) < 2.5) & ndimage.binary_dilation(ground, iterations=3)
    ys, xs = np.nonzero(rim)
    if not len(ys):
        return
    for k in rng.randint(0, len(ys), len(ys) // 9):
        rows = BLADES[rng.randint(len(BLADES))]
        t.dot(ys[k] + 2, xs[k], rows, {"a": (ramp, tone + rng.randint(0, 2)), "b": (ramp, tone - 2)})
