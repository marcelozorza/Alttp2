"""A peça do centro das salas, duas por tema, para salas vizinhas não ficarem
iguais: selo e laje de pedra, tapete e estrela de mármore, mosaicos, rosa dos
ventos. É só desenho, e fica rente ao piso para ninguém a tomar por um
mecanismo.

Cada função pinta uma peça de 6 por 4 casas (tapete) ou de 4 por 4 (as
redondas). O lado de fora fica transparente e mostra o piso.
"""

import math

import numpy as np

from . import palette, track
from .backdrop import sunken, worn
from .ground import T, bevel, fbm, per_label, quantize, relief

ROUND, WIDE = (4 * T, 4 * T), (4 * T, 6 * T)
# O tablado dos trilhos da mina: a largura das tábuas, do meio para fora, e quanto ele vai do meio
# a cada ponta.
DECK_BOARDS = (12, 11, 13, 12)
DECK_END = 74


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


def hew(c, ramp, seed, labels, base, carved=0.0, width=2.4):
    """Pedra lavrada: cada peça de labels com a quina clara e a junta escura, e o que está em
    carved afundado nela."""
    height, distance = bevel(labels, width)
    grain = c.noise(8, seed)
    value = base + per_label(labels, seed, -0.04, 0.04)
    value += relief(height * 1.7 - carved * 2.2 + grain * 1.5, 0.14) + (grain - 0.5) * 0.12
    value -= 0.18 * (distance < 1) + 0.11 * carved
    c.fill(labels > 0, quantize(value, ramp), ramp)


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


def cat(x, y, size):
    """Cara de gato, com as orelhas em pé: o rosto, o de dentro das orelhas, os
    olhos e os traços."""
    x, y = x / size, y / size
    side = np.abs(x)
    face = (x / 0.92) ** 2 + ((y - 0.20) / 0.66) ** 2 < 1
    # Cada orelha é um triângulo: dois lados que sobem até a ponta.
    ear = (y > -0.98) & (y < 0.2) & (side < 0.82 + (y + 0.98) * 0.12) & (side > 0.82 - (y + 0.98) * 1.0)
    inner = (y > -0.60) & (y < -0.24) & (side < 0.75) & (side > 0.75 - (y + 0.60) * 0.80)
    eyes = ((side - 0.40) / 0.21) ** 2 + ((y - 0.10) / 0.17) ** 2 < 1
    slit = eyes & (np.abs(side - 0.40) < 0.06)
    nose = (y > 0.36) & (y < 0.52) & (side < 0.15 - (y - 0.36) * 0.8)
    mouth = (np.abs(np.hypot(side - 0.15, y - 0.50) - 0.15) < 0.05) & (y > 0.52)
    return face | ear, inner, eyes & ~slit, slit | nose | mouth


def swords(x, y, size):
    """Duas espadas cruzadas de ponta para cima: as lâminas, o fio e os cabos."""
    blades, edges, hilts = (np.zeros(x.shape, bool) for _ in range(3))
    for side in (-1, 1):
        # v anda pela espada, do pomo para a ponta.
        v = (x * side - y) / math.sqrt(2) / size
        u = (x * side + y) / math.sqrt(2) / size
        blade = (np.abs(u) < 0.095 - np.clip(v - 0.80, 0, 1) * 0.5) & (v > -0.52)
        hilts &= ~blade
        blades |= blade
        edges = edges & ~blade | blade & (u * side < 0)
        guard = (np.abs(v + 0.55) < 0.055) & (np.abs(u) < 0.27)
        hilts |= guard | (np.abs(u) < 0.06) & (v < -0.55) & (v > -0.88) | (np.hypot(u, v + 0.90) < 0.10)
    return blades & ~hilts, edges & ~hilts, hilts


def seal(spec):
    """Selo de pedra: um anel de aduelas em volta da pata do Giorgino."""
    c, ramp, seed = Canvas(ROUND), spec["f"], spec["seed"] + 300
    outer = (c.r >= 66) & (c.r < 90)
    inner = c.r < 63
    around = np.where(c.y + c.x * 0.25 > 0, 1, 2) * 2 + (c.x - c.y * 0.25 > 0)
    labels = np.where(outer, 10 + c.wedges(18, 0.5), np.where(inner, np.where(c.r < 47, 1, 2 + around), 0))
    hew(c, ramp, seed, labels, np.where(outer, 0.56, 0.49), paw(c.x, c.y - 3, 30))
    c.fill((c.r >= 63) & (c.r < 66) | (c.r >= 90) & (c.r < 91.5), 1, ramp)
    return c.image


def _weave(c, seed, field):
    """A malha do tapete: fios um tom abaixo do de base e losangos com um nó no meio, que
    somem nos trechos gastos de tanto pisar."""
    x, y = np.ceil(c.x).astype(int), np.ceil(c.y).astype(int)
    threads = ((x + y) % 6 == 0) & (y % 2 == 0)
    u, v = np.abs((c.x + 12) % 24 - 11.5), np.abs((c.y + 12) % 24 - 11.5)
    worn = c.noise(44, seed, 2)
    kept = worn < np.quantile(worn, 0.80)
    index = np.full(c.shape, field)
    index[(threads | (u + v == 11)) & kept] = field - 1
    index[(u + v < 2) & kept] = field + 1
    return index


def carpet(c, ramp, seed, bar=1, field=2, fringes=("left", "right")):
    """Tapete de sala nobre: malha fina com losangos e a barra entre dois filetes de ouro
    velho. field é o tom da malha, e fringes, os lados que levam franja. Devolve a
    distância de cada ponto à beira do pano e o brilho do ouro."""
    h, w = c.shape
    sides = {"left": c.x + w / 2, "right": w / 2 - c.x, "top": c.y + h / 2, "bottom": h / 2 - c.y}
    sides = {name: far - 0.5 - 6 * (name in fringes) for name, far in sides.items()}
    away = np.min(list(sides.values()), axis=0).round()
    cloth = away >= 0
    c.fill(cloth, _weave(c, seed, field), ramp)
    c.fill(cloth & (away < 20), bar, ramp)
    level = np.minimum(sides["top"], sides["bottom"]) < np.minimum(sides["left"], sides["right"])
    lozenge = np.abs((np.where(level, c.x, c.y) + 8) % 16 - 7.5) + np.abs(away - 11.5)
    c.fill(cloth & (lozenge < 6), bar + 1, ramp)
    c.fill(cloth & (lozenge < 3), bar + 2, ramp)
    shine = np.where((c.x + c.y) % 60 < 7, 3, 2)
    for low in (3, 18):
        c.fill((away >= low) & (away < low + 2), shine, "gold")
    c.fill((away >= 0) & (away < 1), 0, ramp)
    # Os fios da franja saem de dois em dois.
    for name in fringes:
        across = c.y if name in ("left", "right") else c.x
        long = (h if name in ("left", "right") else w) / 2 - 2
        threads = (sides[name] < 0) & (sides[name] > -6) & (np.abs(across) < long) & (across.astype(int) % 4 < 2)
        c.fill(threads, np.where(sides[name] > -4, 2, 1), "gold")
    return away, shine


def medallion(c, ramp, emblem, shine):
    """O oval do meio do tapete, com o emblema da casa em ouro."""
    oval = np.hypot(c.x / 1.25, c.y)
    c.fill(oval < 50, 1, ramp)
    ring = (oval >= 47) & (oval < 50) | (oval >= 41) & (oval < 42.4)
    petals = np.abs(oval - 44.5) < 1.2
    c.fill(petals & (np.sin(np.arctan2(c.y, c.x / 1.25) * 24) > 0.2), 3, ramp)
    mark = emblem(c.x, c.y, 27)
    c.fill(np.roll(mark, (2, 1), (0, 1)), 0, ramp)
    c.fill(ring, shine, "gold")
    c.fill(mark, np.where(np.roll(mark, (2, 2), (0, 1)), 2, 3), "gold")


def rug(ramp, emblem, seed, bar=1):
    """O tapete do centro das salas dos castelos, com um medalhão no meio e um leque em
    cada quina."""
    c = Canvas(WIDE)
    h, w = c.shape
    away, shine = carpet(c, ramp, seed, bar)
    medallion(c, ramp, emblem, shine)
    corner = np.hypot(np.abs(c.x) - (w / 2 - 26), np.abs(c.y) - (h / 2 - 20))
    c.fill((away >= 20) & (corner < 22) & (corner >= 20), shine - 1, "gold")
    c.fill((away >= 20) & (corner < 16), 1, ramp)
    return c.image


def frost_seal(spec, c=None, bared=0.66):
    """Calçamento antigo com um floco gravado, meio coberto de neve. bared é quanto dela já
    saiu de cima."""
    c, seed = c or Canvas(ROUND), spec["seed"] + 300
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
    bare = (c.r < 88) & (snow < np.quantile(snow, bared) - np.clip(c.r - 60, 0, 30) * 0.003)
    c.fill(bare, quantize(value, "ice_floor"), "ice_floor")
    c.fill(bare & (c.r >= 65) & (c.r < 68), 1, "ice_floor")
    # A neve tem altura: joga sombra na pedra e a beira dela pega luz.
    c.fill(bare & ~np.roll(bare, 2, 0), 1, "ice_floor")
    c.fill(~bare & np.roll(bare, 1, 0) & (c.r < 90), 6, "ice_floor")
    return c.image


def stones(c, seed, cells, share):
    """Pedrinhas de mosaico, com cells dizendo em qual cai cada ponto. Devolve a função que
    dá a cada uma o valor médio dela, porque cada pedrinha tem uma cor só, a que dá volume a
    um tom e o quanto cada uma está solta: acima de 0, a parte share que mais se soltou."""
    _u, labels = np.unique(cells, return_inverse=True)
    labels = labels.reshape(c.shape)
    height, distance = bevel(labels, 1.6)
    size = np.bincount(labels.ravel())
    shade = relief(height * 1.4, 0.8) + (per_label(labels, seed) - 0.5) * 1.3 - (distance < 1) * 1.4
    grain = c.noise(30, seed + 2, 4)
    loose = grain + (per_label(labels, seed + 3) - 0.5) * 0.12 - np.quantile(grain, 1 - share)

    def middle(value):
        return (np.bincount(labels.ravel(), value.ravel()) / size)[labels]

    def tone(base):
        return np.clip(np.round(base + shade), max(0, base - 2), base + 1)

    return middle, tone, loose


def mosaic(spec, c=None, share=0.28):
    """Mosaico de flor, com a parte share das pedrinhas caída e o piso no lugar delas."""
    c, seed = c or Canvas(ROUND), spec["seed"] + 300
    ring = (c.r / 7).astype(int)
    count = np.maximum(6, ring * 6)
    piece = ((c.a / math.tau * count + (ring % 2) * 0.5) % count).astype(int)
    middle, tone, loose = stones(c, seed, ring * 200 + piece, share)
    far = middle(c.r)
    petal = middle(np.abs(np.cos(c.a * 3)))
    reach = 24 + 44 * petal
    kept = (c.r < 90) & (loose <= 0)
    c.fill(kept, tone(4), "moss_floor")
    c.fill(kept & (far < reach), tone(2), "teal")
    c.fill(kept & (far < reach - 14), tone(4), "moss_wall")
    c.fill(kept & (far < 17), tone(2), "gold")
    c.fill(kept & (far > 76), tone(1), "teal")
    c.fill(kept & (far > 69) & (far < 76), tone(3), "brown")
    c.fill(kept & ~np.roll(kept, 1, 0), 1, "moss_floor")
    return c.image


def braided_rug(spec, c=None, down=0, size=25):
    """Tapete redondo de trança, com um osso de size pixels, down abaixo do meio."""
    c = c or Canvas(ROUND)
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
    y = c.y - down
    mark = bone(c.x * 0.94 + y * 0.34, y * 0.94 - c.x * 0.34, size)
    c.fill(np.roll(mark, (2, 1), (0, 1)), 0, "red")
    c.fill(mark, np.where(np.roll(mark, (-3, -2), (0, 1)), 3, 2) + (~np.roll(mark, (2, 2), (0, 1))), "bone")
    c.fill((c.r >= 88) & (c.r < 91) & (c.x * 0.4 + c.y > -20), 0, spec["f"])
    return c.image


def _wear(c, seed):
    """Gasta a tinta de um desenho pintado em tábuas: ela falha nas juntas, nos veios e onde
    se pisa mais."""
    y = np.mgrid[0 : c.shape[0], 0 : c.shape[1]][0]
    grain = fbm(c.shape, (64, 5), seed, 2) * 0.55 + c.noise(40, seed + 3) * 0.45
    thin = (grain > np.quantile(grain, 0.70)) | (y % 16 == 15) | (y % 16 == 0) & (grain > np.quantile(grain, 0.4))
    c.image[thin] = 0
    return c.image


def wind_rose(spec, c=None):
    """Rosa dos ventos pintada nas tábuas, gasta de tanto passar gente."""
    c, seed = c or Canvas(ROUND), spec["seed"] + 300

    def star(turn, long, wide):
        """As quatro pontas de uma estrela e o lado de cada ponto delas."""
        a = (c.a + turn + math.pi / 4) % (math.pi / 2) - math.pi / 4
        along, across = np.cos(a) * c.r, np.sin(a) * c.r
        return np.abs(across) < (1 - along / long) * wide, across > 0

    c.fill((c.r >= 84) & (c.r < 88), 2, "red")
    c.fill((c.r >= 79) & (c.r < 81), 2, "bone")
    ticks = np.abs((c.a + math.pi / 32) % (math.pi / 16) - math.pi / 32) * c.r < 1.2
    c.fill(ticks & (c.r >= 72) & (c.r < 79), 2, "bone")
    points, side = star(math.pi / 4, 62, 17)
    c.fill(points, np.where(side, 1, 2), "teal")
    points, side = star(0.0, 78, 17)
    c.fill(points, np.where(side, 1, 2), "red")
    c.fill(points & side, 2, "bone")
    c.fill((c.r < 10), 1, "red")
    c.fill((c.r < 6), 3, "bone")
    return _wear(c, seed)


def _gilt(c, spec):
    """Os dois filetes de ouro de um azulejo redondo e o rejunte em volta."""
    shine = np.where((c.x + c.y) % 48 < 6, 4, 3)
    for low in (63, 87):
        c.fill((c.r >= low) & (c.r < low + 3), shine, "gold")
    c.fill((c.r >= 90) & (c.r < 91.5), 1, spec["f"])
    return c.image


def sun_mosaic(spec, c=None):
    """Sol de ouro num céu de azulejo."""
    c, seed = c or Canvas(ROUND), spec["seed"] + 300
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
    return _gilt(c, spec)


def plank_deck(spec):
    """O tablado dos trilhos: a passagem de tábuas por cima da via, rente à terra. As tábuas
    correm no sentido do trilho, retas, gastas e de pontas desiguais, e um só par de trilhos vai
    de um lado ao outro, no tom dos da sala. Era redondo, com os trilhos em cruz, e parecia um
    disco de vitrola ou um girador que se aciona (2027-01-02)."""
    c, seed = Canvas(ROUND), spec["seed"] + 300
    # As beiras das tábuas, do meio para fora: duas entre os trilhos e as outras dos lados.
    half, edges = len(DECK_BOARDS), np.cumsum([0, *DECK_BOARDS])
    rows = np.searchsorted(edges, np.abs(c.y), "right") - 1
    labels = np.where(rows < half, 1 + rows + half * (c.y > 0), 0)
    # Cada tábua acaba onde quer e é feita de dois pedaços, emendados num lugar qualquer.
    left = -DECK_END + per_label(labels, seed + 1, -7, 5).round()
    right = DECK_END + per_label(labels, seed + 2, -5, 7).round()
    split = per_label(labels, seed + 3, -52, 52).round()
    boards = (labels > 0) & (c.x > left) & (c.x < right)
    c.fill(track.shift(boards, 1) & ~boards, 1, "mine_earth")
    # O veio corre com a tábua, e cada pedaço dela tem o tom dele.
    tone = np.where(per_label(labels * 2 + (c.x > split), seed + 5) < 0.4, 2, 3)
    veins = np.sin(c.y * 1.9 + c.noise(30, seed + 6) * 13 + labels * 1.3) > 0.72
    seams = (track.shift(labels, -1) != labels) | (np.abs(c.x - split) < 0.6)
    c.fill(boards, np.where(seams, 1, tone - veins), "brown")
    # Um prego em cada ponta e dos dois lados da emenda, no meio da tábua.
    middle = np.abs(np.abs(c.y) - (edges[:-1] + edges[1:])[np.minimum(rows, half - 1)] / 2)
    ends = np.minimum(np.abs(c.x - left - 6), np.abs(c.x - right + 6))
    nails = np.minimum(ends, np.abs(np.abs(c.x - split) - 5))
    c.fill(boards & (middle < 0.9) & (nails < 0.9), 3, "iron")
    # A terra que sobe pelas pontas assenta o tablado no chão.
    deep = np.clip((np.abs(c.x) - DECK_END + 26) / 30, 0, 1)
    c.fill(boards & (c.noise(9, seed + 7) > 0.92 - 0.44 * deep), 3, "mine_earth")
    c.image = sunken(c.image, spec["f"])
    track.rails(c.image, c.y, np.abs(c.x) < track.RIM + 1)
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


def bone_slab(spec):
    """Laje de oito lados com um osso gravado, numa moldura de pedras compridas."""
    c, ramp, seed = Canvas(ROUND), spec["f"], spec["seed"] + 340
    side = np.maximum(np.maximum(np.abs(c.x), np.abs(c.y)), (np.abs(c.x) + np.abs(c.y)) / 1.42)
    outer, inner = (side >= 64) & (side < 86), side < 60
    labels = np.where(outer, 10 + c.wedges(8, 0.5), np.where(inner, 1 + (side < 41), 0))
    lean = c.x * 0.92 + c.y * 0.39, c.y * 0.92 - c.x * 0.39
    hew(c, ramp, seed, labels, np.where(outer, 0.57, np.where(side < 41, 0.52, 0.45)), bone(*lean, 29))
    c.fill((side >= 60) & (side < 64) | (side >= 86) & (side < 87.5), 1, ramp)
    return c.image


def marble_star(spec):
    """Estrela de oito pontas em mármore de duas cores, com filetes de ouro."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    veins = np.abs(c.noise(34, seed, 4) - 0.5) < 0.012
    shine = np.where((c.x + c.y) % 52 < 6, 4, 3)

    def star(turn, long, wide, light, ramp):
        a = (c.a + turn + math.pi / 4) % (math.pi / 2) - math.pi / 4
        along, across = np.cos(a) * c.r, np.sin(a) * c.r
        reach = (1 - along / long) * wide
        c.fill(np.abs(across) < reach + 1.6, shine - 1, "gold")
        inside = np.abs(across) < reach
        c.fill(inside, np.where(across > 0, light - 1, light) - (veins & inside), ramp)

    c.fill(c.r < 90, 1 + veins, "castle_wall")
    c.fill(c.r < 66, 2 + veins, "castle_wall")
    beads = np.abs((c.a / math.tau * 32) % 1 - 0.5) * math.tau / 32 * 76
    c.fill(beads + np.abs(c.r - 76) < 5.5, 3, "castle_wall")
    star(math.pi / 4, 60, 17, 4, "castle_wall")
    star(0.0, 78, 17, 6, "castle_floor")
    c.fill(c.r < 13, shine, "gold")
    c.fill(c.r < 11, 1, "castle_wall")
    mark = paw(c.x, c.y - 1, 8)
    c.fill(mark, 4, "gold")
    for low in (64, 86):
        c.fill((c.r >= low) & (c.r < low + 2), shine, "gold")
    c.fill((c.r >= 88) & (c.r < 90), 1, "castle_floor")
    return c.image


def fossil(spec):
    """Um peixe de outro tempo numa laje escura, que a neve cobre pelas beiradas."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    # O corpo é um arco: u anda da cabeça ao rabo e v sai dele para os lados.
    far = np.hypot(c.x, c.y - 74)
    u, v = np.arctan2(c.x, 74 - c.y) * 78, far - 78
    body = np.sqrt(np.clip(1 - ((u - 4) / 52) ** 2, 0, 1))
    spine = (np.abs(v) < 2.4) & (u > -30) & (u < 54)
    lean = u - np.abs(v) * 0.55
    ribs = (lean % 9 < 3.6) & (np.abs(v) < body * 25) & (np.abs(v) > 4) & (u > -22) & (u < 46)
    head = ((u + 40) / 23) ** 2 + (v / 18.5) ** 2 < 1
    head &= ~(np.hypot(u + 45, v - 4) < 4.4)
    head &= ~((u < -48) & (np.abs(v + 5 + (u + 48) * 0.12) < 1.5))
    head &= ~(np.abs(np.hypot(u + 58, v) - 31) < 1.5)
    tail = (u > 50) & (u < 74) & (np.abs(v) < 3 + (u - 50) * 0.95) & (np.abs(v) > (u - 60) * 1.05)
    tail &= (np.abs(v) - (u - 50) * 0.3) % 6 > 1.4
    fish = spine | ribs | head | tail
    cracks = np.abs(c.noise(46, seed + 1, 3) - 0.5) < 0.008
    grain = c.noise(8, seed)
    value = 0.32 + relief(grain * 1.6 - cracks * 1.5, 0.12) + (grain - 0.5) * 0.12 - 0.10 * cracks
    snow = c.noise(30, seed + 4, 3)
    bare = c.r + (snow - 0.5) * 44 < 82
    c.fill(bare, quantize(value, "ice_floor"), "ice_floor")
    c.fill(np.roll(fish, (2, 1), (0, 1)) & bare, 0, "ice_floor")
    c.fill(fish & bare, track.tone(fish, 5), "ice_floor")
    # A neve tem altura: joga sombra na laje e a beira dela pega luz.
    c.fill(bare & ~np.roll(bare, 2, 0), 0, "ice_floor")
    c.fill(~bare & np.roll(bare, 1, 0), 6, "ice_floor")
    return c.image


def cat_mosaic(spec):
    """O gato das ruínas em pedrinhas, que perdeu algumas."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    # No meio as pedrinhas andam em fileiras. A roda de fora segue a volta.
    row = np.floor(c.y / 5)
    square = (row + 40) * 100 + np.floor((c.x + (row % 2) * 2.5) / 5) + 50
    ring = (c.r / 7).astype(int)
    count = np.maximum(6, ring * 6)
    wedge = 20000 + ring * 200 + ((c.a / math.tau * count + (ring % 2) * 0.5) % count).astype(int)
    middle, tone, loose = stones(c, seed, np.where(c.r < 63, square, wedge), 0.20)
    mostly = lambda mask: middle(mask.astype(float)) > 0.5
    # As que faltam são quase todas da roda de fora.
    kept = (c.r < 90) & (loose + c.r * 0.007 <= 0.47)
    far = middle(c.r)
    c.fill(kept, tone(2), "teal")
    c.fill(kept & (far > 63) & (far < 70), tone(3), "gold")
    c.fill(kept & (far > 70) & (far < 77), tone(4), "moss_floor")
    c.fill(kept & (far > 77), tone(3), "brown")
    face, inner, eyes, lines = cat(c.x, c.y - 1, 55)
    c.fill(kept & mostly(face), tone(3), "gold")
    stripes = (np.abs(c.x) < 3) | (np.abs(np.abs(c.x) - 12) < 3) & (c.y > -26)
    c.fill(kept & mostly(face & stripes & (c.y < -12)), tone(3), "brown")
    c.fill(kept & mostly(inner), tone(2), "red")
    c.fill(kept & mostly(eyes), tone(4), "green")
    c.fill(kept & mostly(lines), 1, "brown")
    c.fill(kept & ~np.roll(kept, 1, 0), 1, "moss_floor")
    return c.image


def blanket(spec):
    """Cobertor xadrez jogado no chão, com um remendo e um canto roído."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    # Um pouco torto, e a beira ondula com as dobras.
    turn = 0.10
    x = c.x * math.cos(turn) + c.y * math.sin(turn)
    y = c.y * math.cos(turn) - c.x * math.sin(turn)
    wave = c.noise(48, seed, 2) - 0.5
    x, y = x + wave * 13, y + (c.noise(44, seed + 1, 2) - 0.5) * 13
    away = np.minimum(82 - np.abs(x), 66 - np.abs(y))
    bite = np.hypot(x - 80, y + 62) < 19 + 3 * np.sin(c.a * 40)
    cloth = (away >= 0) & ~bite
    # Xadrez: faixas nos dois sentidos, e o tom sobe onde elas se cruzam.
    across, down = (x + 200) % 36, (y + 200) % 36
    broad = (across < 15).astype(int) + (down < 15)
    index = broad
    folds = c.noise(40, seed + 2, 3)
    light = relief(folds * 26, 0.30)
    index = index + np.where(light > 0.17, 1, 0) - np.where(light < -0.17, 1, 0)
    c.fill(cloth, index, "teal")
    thin = (np.abs(across - 25) < 1.2) | (np.abs(down - 25) < 1.2)
    c.fill(cloth & thin, 1 + (light > 0), "bone")
    hem = cloth & (away < 5)
    c.fill(hem, 1 + (light > 0), "red")
    stitch = hem & (np.abs(away - 2.5) < 1) & ((x + y).astype(int) % 7 < 3)
    c.fill(stitch, 3, "red")
    # O remendo, costurado por cima.
    px, py = x + 38, y - 26
    patch = (np.abs(px + py * 0.12) < 17) & (np.abs(py - px * 0.12) < 14)
    c.fill(patch, 1 + (light > 0), "red")
    mark = paw(px, py - 1, 9)
    c.fill(mark, 3, "red")
    rim = patch & ~((np.abs(px + py * 0.12) < 15) & (np.abs(py - px * 0.12) < 12))
    c.fill(rim & ((px + py).astype(int) % 6 < 3), 3, "bone")
    # Franja nos lados curtos, e a sombra que o pano faz no piso.
    fringe = (np.abs(x) >= 82) & (np.abs(x) < 88) & (np.abs(y) < 64) & (y.astype(int) % 5 < 3)
    c.fill(fringe, 2, "teal")
    solid = c.image[..., 3] > 0
    under = np.roll(solid, (3, 1), (0, 1)) & ~solid
    c.fill(under, 0, spec["f"])
    c.fill(solid & ~np.roll(solid, -1, 0), 0, "teal")
    return c.image


def barn_star(spec):
    """A flor de seis pétalas que se pinta nos celeiros para dar sorte."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    c.fill((c.r >= 84) & (c.r < 88), 2, "teal")
    # A barra de meias-luas.
    count = 24
    turn = (c.a / math.tau * count) % 1 - 0.5
    along = turn * math.tau / count * 74
    c.fill((np.hypot(along, c.r - 83) < 9.4) & (c.r < 82) & ~(np.hypot(along, c.r - 83) < 6), 2, "red")
    c.fill((c.r >= 66) & (c.r < 68), 2, "bone")

    def petals(turn, long, fat):
        """Seis pétalas: cada uma é o encontro de dois círculos."""
        a = (c.a + turn + math.pi / 6) % (math.pi / 3) - math.pi / 6
        along, across = np.cos(a) * c.r, np.sin(a) * c.r
        reach = long / 2
        round_ = (reach**2 + fat**2) / (2 * fat)
        return np.hypot(along - reach, np.abs(across) + round_ - fat) < round_, across > 0

    leaf, side = petals(math.pi / 6, 58, 7)
    c.fill(leaf, np.where(side, 1, 2), "teal")
    leaf, side = petals(0.0, 63, 13)
    c.fill(leaf, np.where(side, 1, 2), "red")
    leaf, side = petals(0.0, 50, 5)
    c.fill(leaf, np.where(side, 1, 2), "bone")
    c.fill(c.r < 9, 2, "leaf_dry")
    c.fill(c.r < 5, 3, "leaf_dry")
    return _wear(c, seed)


def moon_mosaic(spec):
    """Lua crescente e estrelas num azulejo de noite."""
    c, seed = Canvas(ROUND), spec["seed"] + 340
    grain = c.noise(10, seed)
    c.fill(c.r < 90, 1, "blue")
    band = np.abs((c.x + c.y * 1.4) / 1.72 - 10) + (c.noise(22, seed + 1, 3) - 0.5) * 34
    c.fill((c.r < 63) & (band < 22), 2, "blue")
    c.fill((c.r < 63) & (band < 9) & (grain > 0.44), 3, "blue")
    # As fases da lua dão a volta na barra.
    for i in range(12):
        turn = i / 12 * math.tau
        x, y = c.x - math.cos(turn) * 76, c.y - math.sin(turn) * 76
        disc = np.hypot(x, y) < 6
        lit = x > -7 + abs(i - 6) * 2.2 if i % 2 == 0 else np.hypot(x, y) < 2.4
        c.fill(disc & (i % 2 == 0), 3, "blue")
        c.fill(disc & lit, 4 if i % 2 == 0 else 3, "sky_floor" if i % 2 == 0 else "gold")
    moon = (np.hypot(c.x + 6, c.y) < 44) & ~(np.hypot(c.x - 12, c.y - 5) < 37)
    edge = np.hypot(c.x + 6, c.y) > 38
    c.fill(np.roll(moon, (3, 2), (0, 1)) & (c.r < 62), 0, "blue")
    c.fill(moon, np.where(edge & (c.x + c.y < 8), 6, np.where(np.hypot(c.x - 9, c.y - 4) < 41, 4, 5)), "sky_floor")
    for x, y, big in ((18, -8, 15), (30, 20, 8), (2, 18, 6), (40, -26, 6), (10, -34, 5)):
        u, v = np.abs(c.x - x), np.abs(c.y - y)
        # Estrela de quatro pontas: a soma das raízes afina as pontas.
        spot = np.sqrt(u / big) + np.sqrt(v / big)
        c.fill(spot < 1.0, 3, "gold")
        c.fill((spot < 1.0) & (c.x - x + (c.y - y) < 0), 4, "gold")
    return _gilt(c, spec)


def iron_seal(spec):
    """O selo do Rei de Ferro: duas espadas e a coroa em esmalte vermelho, embutidos rente à laje.
    Sem aro de ferro nem rebites, que o faziam parecer um alçapão (2027-01-01)."""
    c = Canvas(ROUND)
    inlay = (c.r >= 60) & (c.r < 63)
    c.fill(inlay, 2, "gold")
    enamel = c.r < 60
    rays = np.abs((c.a / math.tau * 16) % 1 - 0.5) < 0.25
    c.fill(enamel, 2 + rays, "wine")
    c.fill(enamel & (c.r > 55), 0, "wine")
    blades, edges, hilts = swords(c.x, c.y - 2, 52)
    whole = blades | hilts
    c.fill(np.roll(whole, (3, 2), (0, 1)) & enamel, 0, "wine")
    c.fill(blades, np.where(edges, 4, 3), "steel")
    c.fill(hilts, track.tone(hilts, 3), "gold")
    top = crown(c.x, c.y + 36, 13)
    c.fill(np.roll(top, (2, 1), (0, 1)), 0, "wine")
    c.fill(top, track.tone(top, 3), "gold")
    return c.image


# As duas peças de cada tema. A mina tem uma só, porque os trilhos dela se
# encontram no tablado.
EMBLEMS = {
    "stone": (seal, bone_slab),
    "castle": (lambda spec: rug("wine", paw, spec["seed"] + 300), worn(marble_star)),
    "ice": (frost_seal, fossil),
    "moss": (worn(mosaic), worn(cat_mosaic)),
    "kennel": (worn(braided_rug), worn(blanket)),
    "windmill": (worn(wind_rose), worn(barn_star)),
    "sky": (worn(sun_mosaic), worn(moon_mosaic)),
    "mine": (plank_deck,),
    "keep": (lambda spec: rug("wine", crown, spec["seed"] + 300, 0), worn(iron_seal)),
}


def pieces(name, spec):
    return [paint(spec) for paint in EMBLEMS[name]]
