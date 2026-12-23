"""A peça do centro das salas, uma por tema: selo de pedra, tapete, mosaico,
rosa dos ventos. É só desenho, e tem pouco contraste com o piso para ninguém a
tomar por um mecanismo.

Cada função pinta uma peça de 6 por 4 casas (tapete) ou de 4 por 4 (as
redondas). O lado de fora fica transparente e mostra o piso.
"""

import math

import numpy as np

from . import palette, track
from .ground import T, bevel, fbm, per_label, quantize, relief

ROUND, WIDE = (4 * T, 4 * T), (4 * T, 6 * T)


class Canvas:
    """Um pedaço de chão com o centro na origem, em pixels e em ângulo."""

    def __init__(self, shape):
        self.shape = shape
        y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(float)
        self.x, self.y = x - (shape[1] - 1) / 2, y - (shape[0] - 1) / 2
        self.r = np.hypot(self.x, self.y)
        self.a = np.arctan2(self.y, self.x) % math.tau
        self.image = np.zeros(shape + (4,), np.uint8)

    def noise(self, size, seed, octaves=3):
        """Ruído de manchas de uns size pixels."""
        return fbm(self.shape, tuple(max(1, round(s / size)) for s in self.shape), seed, octaves)

    def fill(self, mask, index, ramp):
        colors = np.array(palette.ramp(ramp), np.uint8)
        index = np.clip(np.broadcast_to(index, self.shape), 0, len(colors) - 1).astype(int)
        self.image[mask, :3] = colors[index[mask]]
        self.image[mask, 3] = 255

    def wedges(self, count, turn=0.0):
        """O número da fatia, de count em volta do centro."""
        return ((self.a / math.tau * count + turn) % count).astype(int)


def paw(x, y, size):
    """Pata de cachorro: a almofada e os quatro dedos."""
    x, y = x / size, y / size
    pad = (x / 0.50) ** 2 + ((y - 0.34) / 0.40) ** 2 < 1
    pad |= (np.abs(x) < 0.62) & (((np.abs(x) - 0.34) / 0.28) ** 2 + ((y - 0.52) / 0.26) ** 2 < 1)
    out = pad
    for tx, ty, rx, ry in ((0.76, -0.10, 0.20, 0.27), (0.29, -0.46, 0.21, 0.30)):
        out = out | (((np.abs(x) - tx) / rx) ** 2 + ((y - ty) / ry) ** 2 < 1)
    return out


def bone(x, y, size):
    """Osso deitado."""
    x, y = np.abs(x / size), np.abs(y / size)
    return (x < 0.66) & (y < 0.17) | (np.hypot(x - 0.74, y - 0.19) < 0.25)


def crown(x, y, size):
    """Coroa de cinco pontas, com a faixa embaixo."""
    x, y = x / size, y / size
    out = (np.abs(x) < 0.80) & (y > 0.30) & (y < 0.62)
    for at, tall in ((0.0, 0.92), (0.40, 0.70), (0.80, 0.84)):
        out |= (y < 0.36) & (np.abs(np.abs(x) - at) < (y + tall) * 0.26) & (y > -tall)
        out |= np.hypot(np.abs(x) - at, y + tall - 0.08) < 0.10
    return out & (np.abs(x) < 0.98)


def seal(spec):
    """Selo de pedra: um anel de aduelas em volta da pata do Giorgino."""
    c, ramp, seed = Canvas(ROUND), spec["f"], spec["seed"] + 300
    outer = (c.r >= 66) & (c.r < 90)
    inner = c.r < 63
    around = np.where(c.y + c.x * 0.25 > 0, 1, 2) * 2 + (c.x - c.y * 0.25 > 0)
    labels = np.where(outer, 10 + c.wedges(18, 0.5), np.where(inner, np.where(c.r < 47, 1, 2 + around), 0))
    height, distance = bevel(labels, 2.4)
    grain = c.noise(8, seed)
    carved = paw(c.x, c.y - 3, 30)
    value = np.where(outer, 0.56, 0.49) + per_label(labels, seed, -0.04, 0.04)
    value += relief(height * 1.7 - carved * 2.2 + grain * 1.5, 0.14) + (grain - 0.5) * 0.12
    value -= 0.18 * (distance < 1) + 0.11 * carved
    c.fill(c.r < 90, quantize(value, ramp), ramp)
    c.fill((c.r >= 63) & (c.r < 66) | (c.r >= 90) & (c.r < 91.5), 1, ramp)
    return c.image


def _weave(c, seed):
    """Trama do tapete: o tom de base com fios um tom abaixo e trechos gastos."""
    index = np.full(c.shape, 2)
    x, y = c.x.astype(int), c.y.astype(int)
    index[((x + y) % 6 == 0) & (y % 2 == 0)] = 1
    worn = c.noise(44, seed, 2)
    index[(worn > np.quantile(worn, 0.80)) & (x % 4 == 0) & (y % 4 == 0)] = 3
    return index


def rug(ramp, emblem, seed, bar=1):
    """Tapete de sala nobre: barra com losangos entre dois filetes de ouro,
    malha fina e um medalhão no meio. As franjas ficam nos lados curtos."""
    c = Canvas(WIDE)
    h, w = c.shape
    away = np.minimum(h / 2 - 0.5 - np.abs(c.y), w / 2 - 0.5 - 6 - np.abs(c.x)).round()
    field = away >= 0
    index = _weave(c, seed)
    u, v = np.abs((c.x + 12) % 24 - 11.5), np.abs((c.y + 12) % 24 - 11.5)
    index[(u + v > 10) & (u + v < 12)] = 1
    index[u + v < 2] = 3
    c.fill(field, index, ramp)
    # Barra.
    c.fill(field & (away < 20), bar, ramp)
    along = np.where(h / 2 - np.abs(c.y) < w / 2 - 6 - np.abs(c.x), c.x, c.y)
    lozenge = np.abs((along + 8) % 16 - 7.5) + np.abs(away - 11.5)
    c.fill(field & (lozenge < 6), bar + 1, ramp)
    c.fill(field & (lozenge < 3), bar + 2, ramp)
    shine = np.where((c.x + c.y) % 60 < 7, 4, 3)
    # Medalhão.
    oval = np.hypot(c.x / 1.25, c.y)
    c.fill(oval < 50, 1, ramp)
    ring = (oval >= 47) & (oval < 50) | (oval >= 41) & (oval < 42.4)
    petals = np.abs(np.hypot(c.x / 1.25, c.y) - 44.5) < 1.2
    c.fill(petals & (np.sin(np.arctan2(c.y, c.x / 1.25) * 24) > 0.2), 3, ramp)
    mark = emblem(c.x, c.y, 27)
    c.fill(np.roll(mark, (2, 1), (0, 1)), 0, ramp)
    c.fill(ring, shine, "gold")
    c.fill(mark, np.where(np.roll(mark, (2, 2), (0, 1)), 3, 4) - (c.y > 12), "gold")
    for low in (3, 18):
        c.fill((away >= low) & (away < low + 2), shine, "gold")
    # Quinas do campo.
    corner = np.hypot(np.abs(c.x) - (w / 2 - 26), np.abs(c.y) - (h / 2 - 20))
    c.fill((away >= 20) & (corner < 22) & (corner >= 20), shine - 1, "gold")
    c.fill((away >= 20) & (corner < 16), 1, ramp)
    # Beira escura e franja.
    c.fill((away >= 0) & (away < 1), 0, ramp)
    fringe = (away < 0) & (np.abs(c.y) < h / 2 - 2) & (c.y.astype(int) % 4 < 2)
    c.fill(fringe & (away > -6), np.where(away > -4, 3, 2), "gold")
    return c.image


def frost_seal(spec):
    """Calçamento antigo com um floco gravado, meio coberto de neve."""
    c, seed = Canvas(ROUND), spec["seed"] + 300
    spokes = np.abs((c.a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    across, along = np.sin(spokes) * c.r, np.cos(spokes) * c.r
    flake = (across < 2.6) & (c.r < 60)
    for at, long in ((20, 13), (36, 17), (50, 9)):
        flake |= (np.abs((along - at) * 0.80 - across * 0.60) < 2.0) & (across < long)
    flake |= (c.r > 7) & (c.r < 11)
    outer = (c.r >= 68) & (c.r < 88)
    labels = np.where(outer, 10 + c.wedges(16), np.where(c.r < 65, 1 + c.wedges(6), 0))
    height, distance = bevel(labels, 2.2)
    grain = c.noise(8, seed)
    value = np.where(outer, 0.44, 0.38) + per_label(labels, seed, -0.03, 0.04)
    value += relief(height * 1.6 + grain * 1.6 - flake * 1.6, 0.13) + (grain - 0.5) * 0.12
    value += 0.20 * flake - 0.15 * (distance < 1)
    snow = c.noise(38, seed + 4, 4)
    bare = (c.r < 88) & (snow < np.quantile(snow, 0.66) - np.clip(c.r - 60, 0, 30) * 0.003)
    c.fill(bare, quantize(value, "ice_floor"), "ice_floor")
    c.fill(bare & (c.r >= 65) & (c.r < 68), 1, "ice_floor")
    # A neve tem altura: joga sombra na pedra e a beira dela pega luz.
    c.fill(bare & ~np.roll(bare, 2, 0), 1, "ice_floor")
    c.fill(~bare & np.roll(bare, 1, 0) & (c.r < 90), 6, "ice_floor")
    return c.image


def mosaic(spec):
    """Mosaico de flor, com pedrinhas que caíram e o piso no lugar delas."""
    c, seed = Canvas(ROUND), spec["seed"] + 300
    ring = (c.r / 7).astype(int)
    count = np.maximum(6, ring * 6)
    piece = ((c.a / math.tau * count + (ring % 2) * 0.5) % count).astype(int)
    _u, labels = np.unique(ring * 200 + piece, return_inverse=True)
    labels = labels.reshape(c.shape)
    height, distance = bevel(labels, 1.6)
    # Cada pedrinha tem uma cor só, a do ponto do desenho em que ela cai.
    size = np.bincount(labels.ravel())
    middle = lambda value: (np.bincount(labels.ravel(), value.ravel()) / size)[labels]
    far = middle(c.r)
    petal = middle(np.abs(np.cos(c.a * 3)))
    reach = 24 + 44 * petal
    shade = relief(height * 1.4, 0.8) + (per_label(labels, seed) - 0.5) * 1.3 - (distance < 1) * 1.4
    grain = c.noise(30, seed + 2, 4)
    gone = grain + (per_label(labels, seed + 3) - 0.5) * 0.12 > np.quantile(grain, 0.72)
    kept = (c.r < 90) & ~gone
    tone = lambda base: np.clip(np.round(base + shade), max(0, base - 2), base + 1)
    c.fill(kept, tone(4), "moss_floor")
    c.fill(kept & (far < reach), tone(2), "teal")
    c.fill(kept & (far < reach - 14), tone(4), "moss_wall")
    c.fill(kept & (far < 17), tone(2), "gold")
    c.fill(kept & (far > 76), tone(1), "teal")
    c.fill(kept & (far > 69) & (far < 76), tone(3), "brown")
    c.fill(kept & ~np.roll(kept, 1, 0), 1, "moss_floor")
    return c.image


def braided_rug(spec):
    """Tapete redondo de trança, com um osso no meio."""
    c = Canvas(ROUND)
    ring = (c.r / 8).astype(int)
    twist = (c.a * np.maximum(4, np.round(ring * 6.3)) / math.tau + (c.r % 8) / 8 * 0.9 + ring * 0.37) % 1
    strand = np.where(twist < 0.5, 0, 1)
    rounded = 1 - np.abs((c.r % 8) - 3.5) / 4
    bend = 1 - np.abs((twist % 0.5) * 4 - 1)
    tone = np.round(0.7 + rounded * 1.3 + bend * 0.9)
    colors = ["tan", "red", "tan", "brown", "tan", "red", "brown", "tan", "red", "brown", "tan"]
    inside = c.r < 88
    for i, ramp in enumerate(colors):
        lift = {"tan": 0, "red": 0, "brown": 1}[ramp]
        c.fill(inside & (ring == i), np.clip(tone + lift - strand, 0, 4), ramp)
    c.fill(inside & (c.r % 8 >= 7) & (c.r > 26), 0, "brown")
    c.fill(c.r < 34, np.where((c.x + c.y).astype(int) % 4 == 0, 1, 2), "red")
    c.fill((c.r >= 32) & (c.r < 34), 3, "tan")
    mark = bone(c.x * 0.94 + c.y * 0.34, c.y * 0.94 - c.x * 0.34, 25)
    c.fill(np.roll(mark, (2, 1), (0, 1)), 0, "red")
    c.fill(mark, np.where(np.roll(mark, (-3, -2), (0, 1)), 3, 2) + (~np.roll(mark, (2, 2), (0, 1))), "bone")
    c.fill((c.r >= 88) & (c.r < 91) & (c.x * 0.4 + c.y > -20), 0, spec["f"])
    return c.image


def wind_rose(spec):
    """Rosa dos ventos pintada nas tábuas, gasta de tanto passar gente."""
    c, seed = Canvas(ROUND), spec["seed"] + 300

    def star(turn, long, wide):
        """As quatro pontas de uma estrela e o lado de cada ponto delas."""
        a = (c.a + turn + math.pi / 4) % (math.pi / 2) - math.pi / 4
        along, across = np.cos(a) * c.r, np.sin(a) * c.r
        return np.abs(across) < (1 - along / long) * wide, across > 0

    paint = np.zeros(c.shape, bool)

    def coat(mask, index, ramp):
        c.fill(mask, index, ramp)
        paint[mask] = True

    coat((c.r >= 84) & (c.r < 88), 2, "red")
    coat((c.r >= 79) & (c.r < 81), 2, "bone")
    ticks = np.abs((c.a + math.pi / 32) % (math.pi / 16) - math.pi / 32) * c.r < 1.2
    coat(ticks & (c.r >= 72) & (c.r < 79), 2, "bone")
    points, side = star(math.pi / 4, 62, 17)
    coat(points, np.where(side, 1, 2), "teal")
    points, side = star(0.0, 78, 17)
    coat(points, np.where(side, 1, 2), "red")
    coat(points & side, 2, "bone")
    coat((c.r < 10), 1, "red")
    coat((c.r < 6), 3, "bone")
    # A tinta falha nas juntas das tábuas, nos veios e onde se pisa mais.
    y = np.mgrid[0 : c.shape[0], 0 : c.shape[1]][0]
    grain = fbm(c.shape, (64, 5), seed, 2) * 0.55 + c.noise(40, seed + 3) * 0.45
    thin = (grain > np.quantile(grain, 0.70)) | (y % 16 == 15) | (y % 16 == 0) & (grain > np.quantile(grain, 0.4))
    c.image[thin | ~paint] = 0
    return c.image


def sun_mosaic(spec):
    """Sol de ouro num céu de azulejo."""
    c, seed = Canvas(ROUND), spec["seed"] + 300
    grain = c.noise(10, seed)
    blue = 2 + (grain > 0.56) - (c.r > 66)
    c.fill(c.r < 90, blue, "blue")
    c.fill((c.r < 64), blue + 1, "blue")
    for i in range(16):
        turn = (i + 0.5) / 16 * math.tau
        x, y, big = math.cos(turn) * 76, math.sin(turn) * 76, 2.6 if i % 2 else 4.6
        spot = np.abs(c.x - x) + np.abs(c.y - y)
        c.fill(spot < big, 4 - (spot > big * 0.5), "gold")
    for count, long, wide, turn in ((8, 56, 0.20, 0.0), (8, 44, 0.16, math.pi / 8)):
        step = math.tau / count
        a = (c.a + turn + step / 2) % step - step / 2
        ray = np.abs(a) < wide * (1 - (c.r - 18) / (long - 18)) * 1.6
        c.fill(ray & (c.r < long) & (c.r > 16), np.where(a > 0, 2, 3) + (turn == 0), "gold")
    c.fill(c.r < 24, 1, "gold")
    c.fill(c.r < 22, np.where(c.x + c.y < -8, 4, 3), "gold")
    c.fill((c.r > 14) & (c.r < 16), 2, "gold")
    shine = np.where((c.x + c.y) % 48 < 6, 4, 3)
    for low in (63, 87):
        c.fill((c.r >= low) & (c.r < low + 3), shine, "gold")
    c.fill((c.r >= 90) & (c.r < 91.5), 1, spec["f"])
    return c.image


def turntable(spec):
    """Plataforma de virar o carrinho: um tablado redondo no chão, com os trilhos
    em cruz, a roda de ferro em volta e as picaretas dos mineiros no pino."""
    c, seed = Canvas(ROUND), spec["seed"] + 300
    ring = (c.r >= 67) & (c.r < 88)
    deck = c.r < 63
    labels = np.where(ring, 100 + c.wedges(16, 0.5), np.where(deck, 1 + ((c.y + 96) // 9).astype(int), 0))
    height, distance = bevel(labels, 2.4)
    grain = c.noise(9, seed)
    value = 0.48 + per_label(labels, seed, -0.07, 0.07)
    value += relief(height * 1.8 + grain * 2.0, 0.14) + (grain - 0.5) * 0.18 - 0.16 * (distance < 1)
    c.fill(c.r < 90, 0, "mine_wall")
    c.fill(ring, quantize(value, "mine_wall"), "mine_wall")
    # Tábuas, com o veio deitado e uma emenda em cada.
    veins = np.sin(c.y * 2.2 + c.noise(26, seed + 1) * 16 + labels * 1.3) > 0.62
    seam = np.abs(c.x - (per_label(labels, seed + 2, -44, 44)).round()) < 0.6
    board = np.where(per_label(labels, seed + 3) < 0.45, 2, 3) - veins + (np.roll(labels, 1, 0) != labels)
    board[(np.roll(labels, -1, 0) != labels) | seam] = 1
    c.fill(deck, np.maximum(board, 1), "brown")
    # O aro por onde a plataforma corre, com um pino a cada oitavo de volta.
    rim = (c.r >= 60) & (c.r < 66)
    c.fill(rim, track.tone(rim, 2), "iron")
    bolts = rim & (np.abs((c.a / math.tau * 8 + 0.5) % 1 - 0.5) * math.tau / 8 * 63 < 2) & (np.abs(c.r - 63) < 2)
    c.fill(bolts, track.tone(bolts, 4), "iron")
    for across in (c.x, c.y):
        track.rails(c.image, across, c.r < 60)
    _picks(c)
    return c.image


def _picks(c):
    """Duas picaretas cruzadas em cobre, numa chapa de ferro."""
    plate = c.r < 24
    c.fill(c.r < 26, 0, "mine_wall")
    c.fill(plate, track.tone(plate, 2), "iron")
    c.fill(c.r < 21, 1, "iron")
    shafts, heads = np.zeros(c.shape, bool), np.zeros(c.shape, bool)
    for side in (-1, 1):
        # v anda pelo cabo, do pé para a ponta. A cabeça cruza o cabo no alto.
        v = (c.x * side - c.y) / math.sqrt(2)
        u = (c.x * side + c.y) / math.sqrt(2)
        shafts |= (np.abs(u) < 1.5) & (v > -18) & (v < 15)
        bow = v - 13.5 + (u / 7) ** 2 * 3.4
        heads |= (np.abs(u) < 7.4) & (np.abs(bow) < 2.0 - np.abs(u) / 14)
    c.fill(track.shift(shafts | heads, 1, 1) & (c.r < 21), 0, "iron")
    c.fill(shafts, track.tone(shafts, 4), "brown")
    c.fill(heads, track.tone(heads, 3), "orange")


EMBLEMS = {
    "stone": seal,
    "castle": lambda spec: rug("red", paw, spec["seed"] + 300),
    "ice": frost_seal,
    "moss": mosaic,
    "kennel": braided_rug,
    "windmill": wind_rose,
    "sky": sun_mosaic,
    "mine": turntable,
    "keep": lambda spec: rug("red", crown, spec["seed"] + 300, 0),
}


def emblem(name, spec):
    return EMBLEMS[name](spec)
