"""As peças de chão que não são redondas, uma de cada por tema: a comprida, de 6 por 3 casas,
para o meio dos salões em que a do centro (emblems.py) não cabe, e a soleira, uma meia-lua
encostada em toda passagem que leva ao chefe, inteira, de 4 por 2, ou achatada, de 4 por 1,
onde só há uma fileira de piso. Rentes ao chão e nas cores dele, como as do centro.
"""

import math

import numpy as np

from . import track
from .backdrop import worn
from .emblems import (
    Canvas,
    _weave,
    _wear,
    bone,
    braided_rug,
    carpet,
    crown,
    frost_seal,
    hew,
    mosaic,
    paw,
    stones,
    sun_mosaic,
    sunken,
    swords,
    wind_rose,
)
from .ground import T, bevel, per_label, quantize, relief, slabs
from .patches import _box, _raised
from .track import shift, tone

LONG = (3 * T, 6 * T)


class Half(Canvas):
    """Uma meia-lua com o lado reto em cima, encostado na passagem, e a origem no meio dele. A
    de uma fileira é a mesma, achatada."""

    def __init__(self, rows):
        super().__init__((rows * T, 4 * T))
        self.y = (self.y + self.shape[0] / 2) * 2 / rows
        self.r = np.hypot(self.x, self.y)
        self.a = np.arctan2(self.y, self.x)


def _limb(c, a, b, wide, narrow=None):
    """Um membro de bicho: o trecho de a a b, com wide de raio numa ponta e narrow na outra."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    along = np.clip(((c.x - a[0]) * dx + (c.y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    far = np.hypot(c.x - a[0] - along * dx, c.y - a[1] - along * dy)
    return far < wide + ((wide if narrow is None else narrow) - wide) * along


def _disc(c, x, y, wide, tall=None):
    return np.hypot((c.x - x) / wide, (c.y - y) / (tall or wide)) < 1


# ---------------------------------------------------------------- compridas


def basset(spec):
    """Um cachorro comprido gravado numa laje comprida."""
    c, ramp, seed = Canvas(LONG), spec["f"], spec["seed"] + 360
    away = _box(c, 3)
    ring, field = (away >= 0) & (away < 17), away >= 20
    level = np.abs(c.y) - c.shape[0] / 2 > np.abs(c.x) - c.shape[1] / 2
    blocks = np.where(level, (c.x + 160) // 47 + 10 * (c.y > 0), 30 + (c.y + 80) // 48 + 10 * (c.x > 0))
    labels = np.where(ring, 10 + blocks, np.where(field, 1, 0)).astype(int)
    dog = _limb(c, (-40, 0), (56, 1), 19, 17) | _disc(c, -46, 4, 17, 20)
    dog |= _disc(c, -66, -18, 15, 14) | _limb(c, (-68, -14), (-94, -8), 11, 7)
    for at, lean in ((-50, -3), (-32, -3), (44, -2), (62, -3)):
        dog |= _limb(c, (at, 16), (at, 34), 7, 6) | _limb(c, (at, 35), (at + lean * 2, 35), 5)
    dog |= _limb(c, (68, -6), (86, -22), 6, 4) | _limb(c, (86, -22), (88, -38), 4, 2)
    ear = _limb(c, (-60, -20), (-52, 6), 7, 10)
    dog |= ear
    # A orelha, o olho e a boca são o que a talha deixou no alto.
    dog &= ~(ear & ~_limb(c, (-60, -20), (-52, 6), 5, 8)) & ~_disc(c, -74, -20, 2.4)
    hew(c, ramp, seed, labels, np.where(ring, 0.57, 0.48), dog & field)
    c.fill((away >= 17) & (away < 20) | (away >= -1.5) & (away < 0), 1, ramp)
    return c.image


def narwhal(spec):
    """Um narval gravado no calçamento antigo, que a neve cobre pelas beiradas."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    bow = c.y - 10 + (c.x / 62) ** 2 * 5
    body = np.sqrt(np.clip(1 - ((c.x - 2) / 62) ** 2, 0, 1)) * np.where(c.x < 0, 25, 23)
    whale = (np.abs(bow) < body) & (c.x < 52) | _limb(c, (44, 4), (74, -12), 11, 4)
    whale |= _limb(c, (72, -11), (92, -30), 5, 2) | _limb(c, (72, -11), (100, -6), 5, 2)
    whale |= _limb(c, (-14, 30), (4, 44), 7, 3)
    horn = _limb(c, (-54, 0), (-116, -26), 3.6, 1)
    twist = ((c.x + 200) * 0.9 - c.y * 0.6) % 8 < 1.6
    belly = (bow > 9 + np.sin(c.x / 9)) & (np.abs(bow) < body - 1.5) & (c.x < 40)
    marks = _disc(c, -44, 5, 2.6) | _limb(c, (-56, 13), (-46, 15), 1)
    for x, y, big in ((-22, -5, 3), (-6, -9, 4), (10, -4, 3), (24, -8, 3.4), (38, -4, 2.4), (-34, -8, 2)):
        marks |= _disc(c, x, y, big, big * 0.7)
    grain, snow = c.noise(8, seed), c.noise(30, seed + 4, 3)
    # As juntas dizem que é laje. Sem elas, um azul redondo na neve parecia o lago.
    labels = slabs(c.shape, seed + 1, T, 0.35)
    height, distance = bevel(labels, 2.2)
    value = 0.40 + per_label(labels, seed, -0.04, 0.04) + relief(height * 1.6 + grain * 1.6, 0.13)
    value += (grain - 0.5) * 0.12 - 0.15 * (distance < 1)
    bare = np.hypot(c.x, c.y * 2.0) + (snow - 0.5) * 46 < 130
    c.fill(bare, quantize(value, "ice_floor"), "ice_floor")
    whole = (whale | horn & ~twist) & bare
    c.fill(shift(whole, 2, 1) & bare, 0, "ice_floor")
    c.fill(whole, tone(whole, 4) + (belly & whole), "ice_floor")
    c.fill(marks & whole, 2, "ice_floor")
    # A neve tem altura: joga sombra na laje e a beira dela pega luz.
    c.fill(bare & ~shift(bare, 2), 1, "ice_floor")
    c.fill(~bare & shift(bare, 1), 6, "ice_floor")
    return c.image


def prowler(spec):
    """O gato das ruínas de corpo inteiro, à espreita, em pedrinhas, que perdeu algumas."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    row = np.floor(c.y / 5)
    cells = (row + 40) * 100 + np.floor((c.x + (row % 2) * 2.5) / 5) + 50
    middle, tone_of, loose = stones(c, seed, cells, 0.22)
    away = middle(_box(c, 4))
    # As que faltam são quase todas da beira.
    kept = (away > 0) & (loose - np.minimum(away, 40) * 0.009 <= -0.10)
    c.fill(kept, tone_of(3), "brown")
    c.fill(kept & (away > 6), tone_of(4), "moss_floor")
    c.fill(kept & (away > 11), tone_of(3), "gold")
    c.fill(kept & (away > 16), tone_of(2), "teal")
    body = _limb(c, (-32, -2), (44, -6), 14, 13) | _disc(c, -62, -12, 16, 14)
    body |= _limb(c, (-60, -8), (-30, -2), 9, 13)
    for a, b in (((-36, 6), (-56, 38)), ((-26, 6), (-20, 38)), ((38, 2), (26, 38)), ((48, 0), (62, 38))):
        body |= _limb(c, a, b, 8, 5)
    body |= _limb(c, (52, -8), (82, -4), 6, 5) | _limb(c, (82, -4), (100, -22), 5)
    body |= _limb(c, (100, -22), (94, -38), 5, 4)
    ears = _limb(c, (-74, -18), (-78, -34), 7, 2) | _limb(c, (-54, -20), (-50, -35), 7, 2)
    mostly = lambda mask: middle(mask.astype(float)) > 0.5
    whole = body | ears
    c.fill(kept & mostly(whole), tone_of(3), "gold")
    stripes = (np.abs((c.x + c.y * 0.3) % 20 - 10) < 3) & (c.y < 4) & (c.x > -40)
    c.fill(kept & mostly(whole & stripes), tone_of(3), "brown")
    c.fill(kept & mostly(_disc(c, -69, -12, 4.5)), 4, "green")
    c.fill(kept & ~shift(kept, 1), 1, "moss_floor")
    return c.image


def patchwork(spec):
    """Colcha de retalhos esticada no chão, com ossos e patas costurados em alguns."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    wave = [(c.noise(46, seed + i, 2) - 0.5) * 9 for i in range(2)]
    x, y = c.x + wave[0], c.y + wave[1]
    cloth = (np.abs(x) < 130) & (np.abs(y) < 62)
    column, line = np.floor((x + 130) / 52), np.floor((y + 62) / 62)
    u, v = (x + 130) % 52 - 26, (y + 62) % 62 - 31
    kinds = (column + line * 2).astype(int) % 5
    checks = ((u + 60) % 13 < 6).astype(int) + ((v + 60) % 13 < 6)
    slanted, level = np.abs((u - v) % 14 - 7) < 1.5, np.abs(v % 12 - 6) < 1.5
    cuts = (("teal", 1 + (checks == 2)), ("tan", 2 - slanted), ("red", 1), ("brown", 3 - level), ("teal", 1))
    for kind, (ramp, index) in enumerate(cuts):
        c.fill(cloth & (kinds == kind), index, ramp)
    c.fill(cloth & (kinds == 2) & paw(u, v - 1, 15), 3, "tan")
    c.fill(cloth & (kinds == 4) & bone(u * 0.92 + v * 0.39, v * 0.92 - u * 0.39, 17), 2, "bone")
    seam = np.minimum(26 - np.abs(u), 31 - np.abs(v))
    c.fill(cloth & (seam < 1), 0, "brown")
    thread = (seam >= 2) & (seam < 3) & ((u + v).astype(int) % 7 < 3)
    c.fill(cloth & thread, 2, "bone")
    fringe = (np.abs(x) >= 130) & (np.abs(x) < 136) & (np.abs(y) < 60) & (y.astype(int) % 5 < 3)
    c.fill(fringe, 2, "tan")
    solid = c.image[..., 3] > 0
    c.fill(shift(solid, 3, 1) & ~solid, 0, spec["f"])
    c.fill(solid & ~shift(solid, -1), 0, "brown")
    return c.image


def wheat_band(spec):
    """Duas espigas pintadas nas tábuas, uma para cada lado de uma flor, gastas de tanto
    passar gente."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    side = np.abs(c.x)
    away = np.minimum(_box(c, 6), (138 - side) * 0.5 + (66 - np.abs(c.y)) * 0.5 - 6)
    c.fill((away >= 0) & (away < 4), 2, "red")
    c.fill((away >= 7) & (away < 9), 2, "bone")

    def leaf(x, y, turn, long, fat):
        """Uma folha deitada, com a ponta para fora, e o lado de cada ponto dela."""
        u = (side - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
        v = (c.y - y) * math.cos(turn) - (side - x) * math.sin(turn)
        return np.abs(v) < fat * np.sqrt(np.clip(1 - (u / long) ** 2, 0, 1)), v > 0

    c.fill((np.abs(c.y) < 2) & (side > 24) & (side < 100), 1, "teal")
    for way in (-1, 1):
        blade, low = leaf(44, way * 15, way * 0.75, 17, 6)
        c.fill(blade, np.where(low, 1, 2), "teal")
        for i in range(4):
            grain, low = leaf(66 + i * 14, way * (13 - i), way * 0.55, 12, 6.6)
            c.fill(grain, np.where(low, 2, 3), "leaf_dry")
    tip, low = leaf(120, 0, 0, 11, 6)
    c.fill(tip, np.where(low, 2, 3), "leaf_dry")
    a = (c.a + math.pi / 6) % (math.pi / 3) - math.pi / 6
    along, across = np.cos(a) * c.r, np.sin(a) * c.r
    c.fill(np.hypot((along - 17) / 16, across / 8.5) < 1, np.where(across > 0, 1, 2), "red")
    c.fill(c.r < 7, 3, "bone")
    return _wear(c, seed)


def wings(spec):
    """Duas asas abertas de um lado e do outro do sol, num azulejo comprido de ouro e céu."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    away = 66 - np.hypot(np.maximum(np.abs(c.x) - 72, 0), c.y)
    grain = c.noise(10, seed)
    c.fill(away > 0, 2 + (grain > 0.56) - (away < 18), "blue")
    side = np.abs(c.x)
    for i in range(7):
        # As penas abrem em leque, das de cima, compridas, às de baixo, curtas.
        turn = -0.30 + i * 0.17
        long, root = 96 - i * 9.5, (20, -12 + i * 4.2)
        u = (side - root[0]) * math.cos(turn) + (c.y - root[1]) * math.sin(turn)
        v = (c.y - root[1]) * math.cos(turn) - (side - root[0]) * math.sin(turn)
        v -= 7 * np.sin(np.clip(u / long, 0, 1) * math.pi) * -0.6
        width = 6.4 * np.sqrt(np.clip(np.minimum(u / 14, (long - u) / 16), 0, 1))
        feather = (np.abs(v) < width) & (u > 0) & (away > 20)
        c.fill(feather, np.where(v < -1, 5, 4) - (np.abs(v) > width - 1.4) * 2, "sky_floor")
    for low in (14, 0):
        c.fill((away >= low) & (away < low + 3), np.where((c.x + c.y) % 48 < 6, 4, 3), "gold")
    c.fill((away >= -1.5) & (away < 0), 1, spec["f"])
    a = (c.a + math.pi / 8) % (math.pi / 4) - math.pi / 8
    rays = np.abs(a) < 0.26 * (1 - (c.r - 14) / 18) * 1.4
    c.fill((c.r < 17), 1, "blue")
    c.fill(rays & (c.r < 31) & (c.r > 12), np.where(a > 0, 2, 3), "gold")
    c.fill(c.r < 15, 1, "gold")
    c.fill(c.r < 13, np.where(c.x + c.y < -4, 4, 3), "gold")
    return c.image


def siding(spec):
    """Um desvio que ninguém usa mais: o que sobrou da via, e a terra batida em volta dela."""
    c, seed = Canvas(LONG), spec["seed"] + 360
    lump, grain = c.noise(34, seed, 3), c.noise(7, seed + 1)
    away = 134 - np.hypot(c.x, c.y * 2.05) + (lump - 0.5) * 34
    c.fill(away > 0, np.where(away > 9, 3, 2) + (grain > 0.62) - (grain < 0.36), "mine_earth")
    # Os sulcos das botas de quem empurrava, de um lado e do outro da via.
    ruts = (np.abs(np.abs(c.y + np.sin(c.x / 40) * 2) - 37) < 1.8) & (away > 14)
    c.fill(shift(ruts, 1), 4, "mine_earth")
    c.fill(ruts, 1, "mine_earth")
    # O meio inteiro e uma ponta quebrada de cada lado.
    lines = [track.Line(c.x + T, c.y, seed, 2 * T, np.abs(c.x) < T)]
    for way in (-1, 1):
        lines.append(track.Line(c.x * way - T, c.y * way, seed + way, T, c.x * way >= T, broken=True))
    # A brita é clara, para o vão dos dormentes não parecer uma grade em cima de um buraco.
    ballast = np.hypot(np.maximum(np.abs(c.x) - 70, 0), c.y) + (lump - 0.5) * 16 < 23
    c.fill(ballast, 2 + (grain > 0.60) + (grain > 0.70), "mine_earth")
    for draw in (track.Line.ties, track.Line.rails):
        for line in lines:
            draw(line, c.image)
    return c.image


def banner_rug(spec, center, sides, bar):
    """Tapete comprido dos castelos, com três losangos no lugar do medalhão."""
    c = Canvas(LONG)
    carpet(c, "wine", spec["seed"] + 360, bar)
    for x, big, emblem in ((-80, 34, sides), (80, 34, sides), (0, 46, center)):
        far = np.abs(c.x - x) + np.abs(c.y)
        shine = np.where((c.x + c.y) % 60 < 7, 3, 2)
        c.fill(far < big, 1, "wine")
        c.fill((far >= big - 3) & (far < big), shine, "gold")
        c.fill((far >= big - 7) & (far < big - 5.6), shine - 1, "gold")
        mark = emblem(c.x - x, c.y, big * 0.44)
        c.fill(shift(mark, 2, 1), 0, "wine")
        c.fill(mark, np.where(shift(mark, 2, 2), 2, 3), "gold")
    return c.image


def crossed(x, y, size):
    """As espadas cruzadas numa peça só, para bordar."""
    blades, edges, hilts = swords(x, y, size * 1.25)
    return blades & ~edges | hilts


def yard(spec):
    """O chão pisado em roda de umas escoras: terra clara, pegadas e lascas de madeira."""
    c, seed = Canvas(LONG), spec["seed"] + 390
    lump, grain = c.noise(34, seed, 3), c.noise(7, seed + 1)
    away = 90 - np.hypot(c.x * 0.66, c.y * 1.40) + (lump - 0.5) * 26
    # O meio é a parte mais clara. Mais escuro que a beira, ele parecia um buraco.
    index = 2 + (away > 7) + (away + (lump - 0.5) * 24 > 20)
    c.fill(away > 0, index + (grain > 0.66) - (grain < 0.36), "mine_earth")
    draw = np.random.default_rng(seed)

    def around(turn, reach):
        """Os eixos de um ponto da roda: ao longo dela e para fora."""
        x, y = c.x - math.cos(turn) * reach / 0.66, c.y - math.sin(turn) * reach / 1.40
        way = math.atan2(math.cos(turn) / 1.40, -math.sin(turn) / 0.66)
        return x * math.cos(way) + y * math.sin(way), y * math.cos(way) - x * math.sin(way)

    for i in range(30):
        along, across = around((i + draw.uniform(-0.2, 0.2)) / 30 * math.tau, 66 if i % 2 else 57)
        boot = (np.hypot(along / 5.2, across / 2.6) < 1) & (away > 0)
        c.fill(shift(boot, 1, 1) & (away > 0), 5, "mine_earth")
        c.fill(boot, 2, "mine_earth")
    for _ in range(12):
        along, across = around(draw.uniform(0, math.tau), draw.uniform(24, 80))
        chip = (np.abs(along * 0.8 + across * 0.6) < 5) & (np.abs(across * 0.8 - along * 0.6) < 1.4)
        c.fill(shift(chip, 1, 1), 1, "mine_earth")
        c.fill(chip, np.where(shift(chip, 1), 3, 4), "brown")
    return c.image


# ---------------------------------------------------------------- soleiras


def fan(spec, c):
    """Leque de aduelas com a pata do Giorgino no meio."""
    outer, hub = (c.r >= 68) & (c.r < 90), c.r < 42
    labels = np.where(outer, 20 + c.wedges(22), np.where(hub, 1, np.where(c.r < 65, 2 + c.wedges(12), 0)))
    hew(c, spec["f"], spec["seed"] + 380, labels, np.where(outer, 0.57, 0.50), paw(c.x, c.y - 19, 15))
    c.fill((c.r >= 65) & (c.r < 68) | (c.r >= 90) & (c.r < 91.5), 1, spec["f"])
    return c.image


def half_carpet(emblem, bar):
    """Meia-lua do pano dos tapetes da casa, com o emblema em ouro velho."""

    def paint(spec, c):
        c.fill(c.r < 88, _weave(c, spec["seed"] + 380, 2), "wine")
        c.fill((c.r >= 68) & (c.r < 88), bar, "wine")
        beads = np.abs((c.a / math.pi * 18) % 1 - 0.5) * math.pi / 18 * 78 + np.abs(c.r - 78)
        c.fill(beads < 6, bar + 1, "wine")
        c.fill(beads < 3, bar + 2, "wine")
        shine = np.where((c.x + c.y) % 60 < 7, 3, 2)
        for low in (66, 85):
            c.fill((c.r >= low) & (c.r < low + 2.4), shine, "gold")
        c.fill((c.r >= 87.4) & (c.r < 88.4), 0, "wine")
        threads = (c.r >= 88.4) & (c.r < 94) & ((c.a / math.pi * 72) % 1 < 0.5)
        c.fill(threads, np.where(c.r < 92, 2, 1), "gold")
        mark = emblem(c.x, c.y - 31, 20)
        c.fill(shift(mark, 2, 1), 0, "wine")
        c.fill(mark, np.where(shift(mark, 2, 2), 2, 3), "gold")
        return c.image

    return paint


def deck(spec, c):
    """O tablado por onde o carrinho entra: tábuas atravessadas na passagem, retas, gastas e de
    pontas desiguais, rentes à terra, como as do fim dos trilhos (emblems.plank_deck). Era uma
    meia-lua com aro de ferro e rebites, e parecia meio disco de vitrola (2027-01-02)."""
    seed, rows = spec["seed"] + 380, c.shape[0] // T
    # As tábuas têm a mesma largura na soleira inteira e na achatada.
    down = c.y * rows / 2
    labels = np.where(down < rows * T - 12, 1 + (down // 12).astype(int), 0)
    left = -80 + per_label(labels, seed + 1, -8, 8).round()
    right = 80 + per_label(labels, seed + 2, -8, 8).round()
    split = per_label(labels, seed + 3, -44, 44).round()
    boards = (labels > 0) & (c.x > left) & (c.x < right)
    c.fill(shift(boards, 1) & ~boards, 1, "mine_earth")
    plank = np.where(per_label(labels * 2 + (c.x > split), seed + 5) < 0.4, 2, 3)
    veins = np.sin(down * 1.9 + c.noise(30, seed + 6) * 13 + labels * 1.3) > 0.72
    seams = (shift(labels, -1) != labels) | (np.abs(c.x - split) < 0.6)
    c.fill(boards, np.where(seams, 1, plank - veins), "brown")
    ends = np.minimum(np.abs(c.x - left - 6), np.abs(c.x - right + 6))
    nails = np.minimum(ends, np.abs(np.abs(c.x - split) - 5))
    c.fill(boards & (np.abs(down % 12 - 6) < 0.9) & (nails < 0.9), 3, "iron")
    # A terra sobe pelas pontas das tábuas.
    deep = np.clip((np.abs(c.x) - 62) / 30, 0, 1)
    c.fill(boards & (c.noise(9, seed + 7) > 0.92 - 0.44 * deep), 3, "mine_earth")
    c.image = sunken(c.image, spec["f"])
    return c.image


LANDMARKS = {
    "stone": (basset, fan),
    "castle": (lambda spec: banner_rug(spec, paw, bone, 1), half_carpet(paw, 1)),
    "ice": (narwhal, lambda spec, c: frost_seal(spec, c, 0.86)),
    "moss": (worn(prowler), worn(lambda spec, c: mosaic(spec, c, 0.10))),
    "kennel": (worn(patchwork), worn(lambda spec, c: braided_rug(spec, c, 15, 17))),
    "windmill": (worn(wheat_band), worn(wind_rose)),
    "sky": (worn(wings), worn(sun_mosaic)),
    "mine": (siding, worn(deck)),
    "keep": (lambda spec: banner_rug(spec, crossed, crown, 0), half_carpet(crown, 0)),
}


def sheet(name, spec):
    """A comprida e, ao lado, as duas soleiras, uma embaixo da outra. Na mina vem depois o chão
    das escoras. Há uma faixa para cada altura do piso."""
    long, doorstep = LANDMARKS[name]
    row = np.hstack([long(spec), np.vstack([doorstep(spec, Half(rows)) for rows in (2, 1)])])
    if name == "mine":
        row = np.hstack([row, yard(spec)])
    rows = [row]
    for _ in range(2):
        rows.append(_raised(rows[-1], spec["f"]))
    return np.vstack(rows)
