"""As colunas encostadas na face das paredes e o topo delas nas quinas, uma de
cada tema. Elas dividem a parede em vãos e guardam as passagens.
"""

import numpy as np

from . import palette
from .ground import T, Rng, fbm
from .masonry import CAP

# A coluna ocupa o meio da casa. O capitel e a base passam um pouco dela.
SHAFT, WIDE = (15, 33), (12, 36)
FOOT = T
POST = 18


class Piece:
    """Uma casa em que se empilham pedras, tábuas e aros."""

    def __init__(self):
        self.image = np.zeros((T, T, 4), np.uint8)

    def slab(self, across, down, ramp, tone, rim=True):
        """Bloco com luz no alto e à esquerda e a beira escura dos outros
        lados. across e down são os limites, sem contar o último."""
        (x0, x1), (y0, y1) = across, down
        colors = palette.ramp(ramp)
        at = lambda i: colors[max(0, min(len(colors) - 1, i))]
        part = self.image[y0:y1, x0:x1]
        part[..., 3] = 255
        part[..., :3] = at(tone)
        part[:, -4:, :3] = at(tone - 1)
        part[-1, :, :3] = at(tone - 2)
        part[0, :, :3] = at(tone + 2)
        part[1:-1, 0, :3] = at(tone + 1)
        if rim:
            part[:, -1, :3] = at(0)
            part[1:, 0, :3] = at(tone - 1)
            part[1:-1, 1, :3] = at(tone + 1)

    def dot(self, x, y, ramp, tones):
        """Cravo de dois por dois: luz em cima, sombra embaixo."""
        colors = palette.ramp(ramp)
        for dy, dx, tone in ((0, 0, 2), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
            self.image[y + dy, x + dx] = (*colors[tones[tone]], 255)

    def line(self, across, y, ramp, tone):
        self.image[y, across[0] : across[1]] = (*palette.ramp(ramp)[tone], 255)

    def down(self, x, down, ramp, tone):
        self.image[down[0] : down[1], x] = (*palette.ramp(ramp)[tone], 255)

    def rough(self, ramp, seed, amount=0.16):
        """Desgaste: pontos um tom abaixo, em manchas."""
        colors = np.array(palette.ramp(ramp), int)
        grain = fbm((T, T), 14, seed, 2)
        flat = self.image[..., :3].astype(int)
        index = ((flat[..., None, :] - colors) ** 2).sum(-1).argmin(-1)
        worn = (self.image[..., 3] > 0) & (grain > np.quantile(grain, 1 - amount)) & (index > 1) & (flat == colors[index]).all(-1)
        self.image[worn, :3] = colors[np.maximum(0, index - 1)][worn]

    def shaded(self):
        """A sombra que a coluna joga na parede, à direita dela."""
        body = self.image[..., 3] > 0
        for step, alpha in ((1, 150), (2, 110), (3, 70), (4, 40)):
            cast = np.zeros_like(body)
            cast[step // 2 :, step:] = body[: T - step // 2, : T - step]
            cast[: CAP + 1] = False
            spot = cast & (self.image[..., 3] == 0)
            self.image[spot] = (*palette.rgb(palette.INK), alpha)
        return self.image


def _stacked(piece, ramp, tone, seed, course=9):
    """Coluna de pedras, uma larga e uma estreita, até o chão."""
    rng = Rng(seed)
    y, wide = 16, True
    while y < FOOT - 5:
        end = min(FOOT - 5, y + course)
        grow = 1 if wide else 0
        piece.slab((SHAFT[0] - grow, SHAFT[1] + grow), (y, end), ramp, tone - int(rng.randint(0, 2)))
        y, wide = end, not wide


def pier(name, spec):
    piece, ramp, seed = Piece(), spec["w"], spec["seed"] + 400
    if name in ("stone", "moss", "ice"):
        _stacked(piece, ramp, 4, seed, 9 if name != "ice" else 13)
        piece.slab(WIDE, (FOOT - 6, FOOT), ramp, 4)
        piece.slab(WIDE, (9, 17), ramp, 4)
        piece.rough(ramp, seed)
        if name == "ice":
            _snow_cap(piece, seed)
        elif name == "moss":
            _creeper(piece, seed)
    elif name in ("castle", "keep", "sky"):
        metal, inlay = {"castle": (3, None), "keep": (2, "red"), "sky": (3, None)}[name]
        piece.slab(SHAFT, (16, FOOT - 5), ramp, 4)
        for x in (19, 23, 27):
            piece.down(x, (20, FOOT - 7), ramp, 2)
            piece.down(x + 1, (20, FOOT - 7), ramp, 5)
        if inlay:
            for x in range(20, 28):
                piece.down(x, (22, FOOT - 9), inlay, 1 if x in (20, 27) else 2 if x > 21 else 3)
            piece.dot(23, 27, "gold", (1, 3, 4))
        piece.slab(WIDE, (FOOT - 7, FOOT), ramp, 4)
        piece.slab(WIDE, (9, 16), ramp, 5 if name == "sky" else 4)
        for y in (17, FOOT - 9):
            piece.line(SHAFT, y, "gold", metal)
            piece.line(SHAFT, y + 1, "gold", metal - 2)
        piece.dot(23, 12, "gold", (metal - 2, metal, metal + 1))
    elif name == "kennel":
        for i, y in enumerate(range(16, FOOT - 6, 6)):
            split = 22 if i % 2 else 27
            piece.slab((SHAFT[0], split), (y, y + 6), ramp, 4)
            piece.slab((split, SHAFT[1]), (y, y + 6), ramp, 3 + i % 2)
        for down in ((9, 16), (FOOT - 7, FOOT)):
            piece.slab(WIDE, down, "kennel_floor", 4)
        piece.rough("kennel_floor", seed)
    elif name == "windmill":
        piece.slab(SHAFT, (9, FOOT), "windmill_floor", 3)
        for x, tone in ((20, 2), (21, 4), (26, 2)):
            piece.down(x, (12, FOOT - 2), "windmill_floor", tone)
        for y in (14, FOOT - 10):
            piece.slab((SHAFT[0] - 1, SHAFT[1] + 1), (y, y + 5), "iron", 3)
            piece.dot(17, y + 1, "iron", (1, 4, 5))
            piece.dot(29, y + 1, "iron", (1, 3, 5))
    else:
        piece.slab(SHAFT, (9, FOOT), "wood", 2)
        for x, tone in ((19, 1), (20, 3), (25, 1), (28, 1)):
            piece.down(x, (13, FOOT - 1), "wood", tone)
        piece.slab(WIDE, (9, 16), "wood", 2)
        piece.dot(23, 12, "iron", (1, 4, 5))
        piece.slab((SHAFT[0] - 2, SHAFT[1] + 2), (FOOT - 5, FOOT), "mine_wall", 4)
    return piece.shaded()


def _snow_cap(piece, seed):
    """Neve assentada no capitel, com a beira escorrida."""
    colors = palette.ramp("ice_floor")
    rng = Rng(seed)
    for x in range(WIDE[0] - 1, WIDE[1] + 1):
        edge = min(x - WIDE[0] + 1, WIDE[1] - x)
        top, low = 8 - min(3, edge // 2), 12 + int(rng.randint(0, 4))
        for y in range(top, low):
            tone = 6 if y < top + 3 else 5 if y < low - 1 else 4
            piece.image[y, x] = (*colors[tone], 255)


def _creeper(piece, seed):
    """Ramo de trepadeira enrolado na coluna."""
    colors = palette.ramp("green")
    rng = Rng(seed)
    x = 18
    for y in range(12, FOOT - 3):
        x += 1 if (y // 8) % 2 == 0 else -1 if y % 2 else 0
        x = min(SHAFT[1] - 3, max(SHAFT[0] + 1, x))
        piece.image[y, x] = (*colors[1], 255)
        if y % 4 == 0:
            side = int(rng.choice([-1, 1]))
            for dy, dx, tone in ((0, side, 4), (0, 2 * side, 3), (1, side, 2), (-1, side, 3)):
                piece.image[y + dy, x + dx] = (*colors[tone], 255)


def post(name, spec):
    """O topo da coluna visto de cima, um por quina da casa."""
    ramp = {"windmill": "windmill_floor", "mine": "wood", "kennel": "kennel_floor"}.get(name, spec["w"])
    colors = palette.ramp(ramp)
    lift = {"windmill": -1, "mine": -1}.get(name, 0)
    block = np.zeros((POST, POST, 4), np.uint8)
    block[..., 3] = 255
    y, x = np.mgrid[0:POST, 0:POST]
    away = np.minimum(np.minimum(x, POST - 1 - x), np.minimum(y, POST - 1 - y))
    index = np.full((POST, POST), 3 + lift)
    index[away == 0] = 0
    lit = (np.minimum(x, y) == away) & (away > 0)
    index[(away > 0) & (away < 3)] = np.where(lit, 5 + lift, 2 + lift)[(away > 0) & (away < 3)]
    index[(away == 4)] = np.where(lit, 2 + lift, 4 + lift)[away == 4]
    block[..., :3] = np.array(colors, np.uint8)[index]
    if name in ("castle", "keep", "sky"):
        gold = np.array(palette.ramp("gold"), np.uint8)
        stud = np.abs(x - (POST - 1) / 2) + np.abs(y - (POST - 1) / 2)
        block[stud < 4, :3] = gold[2]
        block[(stud < 4) & (x + y < POST - 1), :3] = gold[3]
    image = np.zeros((T, T, 4), np.uint8)
    for sy in (0, T - POST):
        for sx in (0, T - POST):
            image[sy : sy + POST, sx : sx + POST] = block
    if name == "ice":
        snow = np.array(palette.ramp("ice_floor"), np.uint8)
        for sy in (0, T - POST):
            for sx in (0, T - POST):
                part = image[sy + 2 : sy + POST - 2, sx + 2 : sx + POST - 2]
                y, x = np.mgrid[0 : part.shape[0], 0 : part.shape[1]]
                part[..., :3] = snow[5]
                part[(x + y < 12) & (x > 0) & (y > 0), :3] = snow[6]
                part[-2:, :, :3] = snow[4]
                part[:, -2:, :3] = snow[4]
    return image
