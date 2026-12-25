"""Objetos do mundo: árvores, moitas, pedras, colunas, placa, cerca e trigo."""

import functools
import math

import numpy as np
from scipy import ndimage

from .. import foliage as F
from .. import palette, sdf
from ..ground import Rng, over
from ..models.props import DARK_WOOD, GOLD, IRON, grain, rock
from ..sdf import Material, Model
from . import layout as L

TREE = (126, 156)
TREE_FOOT = (63, 144)
PROP = (78, 84)
PROP_FOOT = (39, 72)
SPRING_SIZE = (222, 168)
SPRING_FOOT = (111, 141)
BARK = grain("brown", 0.02)
STONE = Material("stone_wall", shift=0.10)


def _trunk(material=BARK, lean=0, tall=50, thick=8.0):
    m = Model()
    m.limb((0, 0, 0), (lean, tall, 0), thick, thick * 0.72, material, blend=3)
    for angle in (20, 95, 160, 250, 320):
        a = math.radians(angle)
        m.limb((0, 7, 0), (math.cos(a) * thick * 1.9, 0, math.sin(a) * thick * 1.5), thick * 0.55, 1.8, material, blend=4)
    m.limb((lean * 0.7, tall * 0.62, 2), (lean + 16, tall + 8, 4), 3.4, 2.4, material, blend=3)
    m.limb((lean * 0.7, tall * 0.68, 2), (lean - 17, tall + 6, 4), 3.4, 2.4, material, blend=3)
    return m


def oak(seed, ramp="grass", radius=48, count=9, lift=0.0, lean=0):
    image = sdf.render(_trunk(lean=lean), TREE, TREE_FOOT)
    # A copa faz sombra no alto do tronco.
    center = (63 + lean * 0.6, 14 + radius * 0.98)
    leaves = F.crown(TREE, F.cluster(center, radius, count, seed, 0.80), ramp, seed, lift=lift)
    F.outline(leaves)
    return over(_under(image, leaves), leaves)


def _under(image, leaves, reach=9):
    """Escurece o que fica logo abaixo da copa."""
    cover = leaves[..., 3] > 0
    dark = np.zeros_like(cover)
    for step in range(1, reach):
        dark |= np.roll(cover, step, 0)
    dark &= (image[..., 3] > 0) & ~cover
    colors = {palette.rgb(c): palette.rgb(r[max(0, i - 2)]) for r in (palette.RAMPS["brown"],) for i, c in enumerate(r)}
    for y, x in zip(*np.nonzero(dark)):
        here = tuple(int(v) for v in image[y, x, :3])
        image[y, x, :3] = colors.get(here, here)
    return image


def fir(seed, snow=0.0, height=128, width=84):
    m = Model()
    m.limb((0, 0, 0), (0, 26, 0), 6.0, 5.0, BARK, blend=2)
    for angle in (30, 150, 270):
        a = math.radians(angle)
        m.limb((0, 4, 0), (math.cos(a) * 11, 0, math.sin(a) * 8), 3.2, 1.5, BARK, blend=3)
    image = sdf.render(m, TREE, TREE_FOOT)
    leaves = F.outline(F.fir(TREE, (63, 136), height, width, 5, seed=seed, snow=snow))
    return over(_under(image, leaves), leaves)


def dead(seed):
    """Árvore seca da terra queimada do castelo final."""
    rng = Rng(seed)
    bark = grain("keep_wall", 0.06)
    m = Model()

    def grow(at, angle, tilt, long, thick, level):
        a, b = math.radians(angle), math.radians(tilt)
        to = (at[0] + math.sin(b) * math.cos(a) * long, at[1] + math.cos(b) * long, at[2] + math.sin(b) * math.sin(a) * long * 0.5)
        m.limb(at, to, thick, thick * 0.66, bark, blend=2)
        if level:
            for side in (-1, 1):
                grow(to, angle + side * rng.uniform(10, 60), tilt * 0.4 + side * 0 + rng.uniform(26, 58), long * 0.66, thick * 0.64, level - 1)
                angle += 180
    grow((0, 0, 0), rng.uniform(0, 360), 6, 46, 7.5, 3)
    for angle in (20, 100, 180, 300):
        a = math.radians(angle)
        m.limb((0, 6, 0), (math.cos(a) * 15, 0, math.sin(a) * 11), 4.2, 1.4, bark, blend=4)
    return sdf.render(m, TREE, TREE_FOOT)


def bush(seed, ramp="grass", berries=None, wide=27):
    w, h = PROP
    x, y = PROP_FOOT
    balls = [(x - wide * 0.42, y - 14, 0, 15), (x + wide * 0.45, y - 13, 2, 14), (x, y - 21, -3, 17), (x + 2, y - 10, 6, 12)]
    image = F.crown((w, h), balls, ramp, seed, step=4.2)
    if berries:
        rng = Rng(seed + 5)
        ys, xs = np.nonzero(image[3:-3, 3:-3, 3])
        colors = palette.ramp(berries)
        for k in rng.randint(0, len(ys), 15):
            j, i = ys[k] + 3, xs[k] + 3
            if image[j - 2 : j + 3, i - 2 : i + 3, 3].all():
                image[j - 1 : j + 2, i, :3] = colors[4]
                image[j, i - 1 : i + 2, :3] = colors[4]
                image[j, i, :3] = palette.rgb(palette.RAMPS["gold"][4])
                image[j + 1, i, :3] = colors[2]
    return F.outline(image)


def boulder(seed, moss=True):
    m = Model()
    with m.push((0, 0, 0)):
        rock(m, (-5, 0, 0), 17, STONE, seed)
        rock(m, (13, 0, 7), 9, STONE, seed + 1)
        rock(m, (-19, 0, 8), 6, STONE, seed + 2)
    if moss:

        def green(local, model, _part):
            top = model[:, 1] + 2.2 * np.sin(model[:, 0] * 0.7) > 19
            return {"grass": top}, np.where(top, -0.27, 0.0).astype(np.float32)

        moss_stone = Material("stone_wall", shift=0.10, paint=green)
        m.materials = [moss_stone if k is STONE else k for k in m.materials]
    return sdf.render(m, PROP, PROP_FOOT)


def spring():
    """As pedras da nascente: a boca no alto do barranco, o degrau que parte a
    queda e as que ficam no poço, com a água na altura zero. O vão é
    transparente."""

    def mossy(_local, model, part):
        shift = np.where((np.abs(model[:, 0]) < 62) & (model[:, 1] < 50), -0.08, 0.0).astype(np.float32)
        moss = np.zeros(len(part), bool)
        for i in np.unique(part):
            mine = part == i
            x, y = model[mine, 0], model[mine, 1]
            # Só o alto de algumas pedras pega musgo.
            if i % 5 < 2:
                moss[mine] = y > y.max() - 4.5 + 1.6 * np.sin(x * 1.3 + i)
        shift[moss] = -0.20
        return {"grass": moss}, shift

    stone = Material("mine_wall", shift=0.05, paint=mossy)
    rng = Rng(5)
    m = Model()
    m.hole = 0.0
    # Os lados abrem para baixo: distância do meio, altura, frente e tamanho.
    sides = (
        (76, -2, 8, 16), (74, 16, 0, 17), (80, 38, -4, 16), (64, 44, 4, 14), (62, 62, -2, 16),
        (74, 78, -8, 17), (57, 84, -3, 15), (66, 102, -6, 17), (52, 108, -2, 13),
    )
    for side in (-1, 1):
        for i, (away, y, z, size) in enumerate(sides):
            at = (side * (away + rng.uniform(-3, 3)), y + rng.uniform(-3, 3), z)
            rock(m, at, size * rng.uniform(0.92, 1.08), stone, 160 + i * 2 + (side > 0))
    for x, y, wide in ((-34, 121, 17), (-6, 124, 15), (22, 122, 17), (44, 120, 12)):
        turn = (rng.uniform(-6, 6), rng.uniform(-12, 12), rng.uniform(-6, 6))
        m.box((x, y, -3), (wide, 11, 12), stone, rot=turn, round=4)
    for x, y, z, size in ((-15, 42, 7, 10), (20, 40, 8, 12), (-48, -5, 22, 11), (47, -5, 26, 13), (-67, -4, 26, 8), (69, -4, 28, 7), (10, -5, 20, 7)):
        rock(m, (x, y, z), size, stone, 200 + abs(x))
    return sdf.render(m, SPRING_SIZE, SPRING_FOOT)


def _vines(local, model, _part):
    """Trepadeira subindo em volta da coluna."""
    angle = np.arctan2(model[:, 2], model[:, 0])
    band = np.abs((model[:, 1] * 0.10 - angle * 1.2 + np.sin(model[:, 1] * 0.4) * 0.5) % 3.4) < 0.75
    flute = np.cos(np.arctan2(local[:, 2], local[:, 0]) * 10) < -0.5
    return {"green": band}, np.where(band, 0.05, np.where(flute, -0.14, 0.0)).astype(np.float32)


def pillar(broken=False):
    sand = Material("tan", shift=0.08)
    shaft = Material("tan", shift=0.06, paint=_vines)
    m = Model()
    m.box((0, 3, 0), (15, 3.4, 12), sand, round=1.0)
    m.cylinder((0, 8.4, 0), 12, 2.4, sand, top=11, round=1.0)
    if broken:
        m.cylinder((0, 22, 0), 9.6, 13, shaft, top=9.2)
        m.box((-3, 34, 0), (6, 4, 6), sand, rot=(10, 20, 24), round=1.0)
        with m.push((22, 6.4, 12), (0, 24, 90)):
            m.cylinder((0, 0, 0), 7.6, 8, shaft)
        rock(m, (-19, 0, 9), 5, sand, 4)
    else:
        m.cylinder((0, 32, 0), 9.6, 23, shaft, top=8.4)
        m.cylinder((0, 56, 0), 9, 2.2, sand, top=12, round=0.8)
        m.box((0, 61, 0), (15, 3.4, 11), sand, round=1.0)
    return sdf.render(m, PROP, PROP_FOOT)


def sign():
    m = Model()
    wood = grain("wood", 0.04, axis=0)
    m.limb((0, 0, 0), (0, 31, 0), 2.8, 2.6, DARK_WOOD)
    m.box((0, 29, 2.6), (17, 9.4, 1.8), wood, round=1.2)
    m.box((14, 29, 2.4), (8, 6.4, 1.6), wood, rot=(0, 0, 45), round=1.0)
    for x in (-12, 8):
        m.ball((x, 29, 4.6), 1.3, IRON)
    m.stamp((-1, 29, 5), ["..k.k..", ".k.k.k.", "..kkk..", ".kkkkk.", "..k.k.."], {"k": "#45272a"}, depth=8)
    rock(m, (-6, 0, 4), 3.6, STONE, 3)
    rock(m, (6, 0, 3), 3.0, STONE, 5)
    return sdf.render(m, PROP, PROP_FOOT)


def fence():
    m = Model()
    wood = grain("wood", 0.04, axis=1)
    rail = grain("wood", 0.0, axis=0)
    for x in (-27, -9, 9, 27):
        m.box((x, 13, 0), (4.2, 13, 2.2), wood, round=1.2)
        m.box((x, 27, 0), (3.0, 3.0, 2.0), wood, rot=(0, 0, 45), round=0.8)
    for y in (9, 19):
        m.box((0, y, 2.6), (33, 2.4, 1.4), rail, round=0.8)
    for x in (-27, -9, 9, 27):
        for y in (9, 19):
            m.ball((x, y, 4.2), 1.0, IRON)
    return sdf.render(m, PROP, PROP_FOOT)


def lantern_post():
    m = Model()
    post = grain("wood", -0.04)
    m.box((0, 25, 0), (3.4, 25, 3.0), post, round=0.8)
    m.box((7, 47, 0), (11, 2.4, 2.4), post, round=0.8)
    m.limb((1, 36, 0), (11, 46, 0), 1.8, 1.8, post)
    m.limb((15, 46, 0), (15, 41, 0), 0.8, 0.8, IRON)
    m.cylinder((15, 39, 0), 6.0, 1.8, IRON, top=2.6, round=0.6)
    m.cylinder((15, 31, 0), 4.8, 6.2, Material("fire", glow=0.86), round=1.6)
    for a in range(4):
        t = math.radians(45 + a * 90)
        x, z = 15 + math.cos(t) * 5.2, math.sin(t) * 5.2
        m.limb((x, 24.4, z), (x, 38, z), 0.8, 0.8, IRON)
    m.cylinder((15, 24, 0), 5.6, 1.6, IRON, round=0.6)
    rock(m, (-6, 0, 3), 4.6, Material("mine_wall", shift=0.10), 8)
    return sdf.render(m, PROP, PROP_FOOT)


def ore_pile():
    m = Model()
    stone = Material("mine_wall", shift=0.12)
    rock(m, (-4, 0, 0), 12, stone, 31)
    rock(m, (10, 0, 3), 9, stone, 32)
    rock(m, (1, 8, 0), 9, stone, 33)
    for x, y, z, r in ((-10, 13, 9, 3.0), (-2, 19, 7, 2.4), (6, 14, 9, 2.2), (13, 9, 9, 2.6), (-16, 7, 8, 2.0), (2, 9, 12, 2.0)):
        m.ball((x, y, z), r, GOLD)
    with m.push((17, 0, 8), (0, 0, -24)):
        m.limb((0, 0, 0), (0, 25, 0), 1.7, 1.6, DARK_WOOD)
        m.limb((-10, 21, 0), (0, 26, 0), 1.0, 2.4, IRON, blend=1)
        m.limb((0, 26, 0), (11, 22, 0), 2.4, 1.0, IRON, blend=1)
    return sdf.render(m, PROP, PROP_FOOT)


def campfire():
    """A fogueira sem as chamas, que são animadas no jogo."""
    m = Model()
    for i in range(9):
        a = math.tau * i / 9
        rock(m, (math.cos(a) * 17, 0, math.sin(a) * 13), 5.0, STONE, 60 + i)
    for angle in (15, 75, 135):
        a = math.radians(angle)
        x, z = math.cos(a) * 12, math.sin(a) * 9
        m.limb((-x, 2.4, -z), (x * 0.4, 9, z * 0.4), 3.0, 2.6, grain("brown", 0.0))
    m.ball((0, 3, 0), (9, 3.4, 7), Material("fire", glow=0.42))
    return sdf.render(m, PROP, PROP_FOOT)


# O trigal: a distância entre dois feixes de uma fileira e entre duas fileiras, em pixels, a
# folga do desenho em volta das casas, quanto a beira dele entra nelas e quanto o desenho de
# uma casa passa para a do lado.
SHEAF = (13, 14)
MARGIN = 30
RAGGED = 9
SEAM = 3
# As espigas, que pendem para o lado do vento: 3 é a luz, 2 o meio e 1 a sombra.
EARS = [
    ["..2..", ".32..", ".3221", ".3322", "33221", ".3322", "33221", ".3221", ".221.", "..1.."],
    ["....2", "...32", "..322", ".3321", ".3322", "33221", ".3322", "3322.", ".221.", ".1..."],
    [".2...", ".32..", "3221.", "3322.", ".3321", "3322.", ".3321", ".322.", "..21.", "..1.."],
]
# As quatro espigas de um feixe, na ordem em que uma tapa a outra: o lado e quanto ela fica
# abaixo da mais alta.
DOMES = (((-1.5, 3.4), (1.6, 3.8), (-0.5, 0.8), (0.6, 0.0)), ((1.5, 4.2), (-1.6, 2.6), (0.5, 1.6), (-0.5, 0.0)))
FIELD = {(x, y) for x0, y0, w, h in L.WHEAT for y in range(y0, y0 + h) for x in range(x0, x0 + w)}


def _sown(shape, left, top, rng):
    """Onde nasce cada feixe: o pé, o tamanho, a luz do lugar e a casa dele. As fileiras são
    desencontradas, e na beira do campo, que é irregular, os feixes são mais baixos."""
    land = np.zeros(shape)
    # A fachada do moinho tapa duas casas do campo, que segue atrás dela.
    for x, y in FIELD | {(x + i, y) for x, y in L.entrances().values() for i in range(2)}:
        j, i = (y - top) * L.T + MARGIN, (x - left) * L.T + MARGIN
        if min(i, j) >= 0:
            land[j : j + L.T, i : i + L.T] = 1
    ragged, wave = ndimage.gaussian_filter(rng.rand(*shape), 7), ndimage.gaussian_filter(rng.rand(*shape), (10, 20))
    inside = ndimage.distance_transform_edt(ndimage.gaussian_filter(land, 7) > 0.5) - RAGGED * (ragged - ragged.min()) / np.ptp(ragged)
    wave = (wave - wave.mean()) / wave.std()
    for row, column in np.ndindex(shape[0] // SHEAF[1], shape[1] // SHEAF[0]):
        x = round((column + row % 2 / 2) * SHEAF[0] + rng.uniform(-1.6, 1.6)) + 6
        y = round(row * SHEAF[1] + rng.uniform(-2.2, 2.2)) + 13
        # O da beira de cima de uma casa fica com a de trás, onde ele cabe inteiro.
        cell = left + (x - MARGIN) // L.T, top + (y - MARGIN - 6) // L.T
        if cell in FIELD and inside[y, x] > (-2 if rng.rand() < 0.6 else 2):
            yield y, x, min(1.0, 0.62 + 0.035 * inside[y, x]), wave[y, x], cell


def _sheaf(shape, x, foot, size, wave, rng):
    """Um feixe: as hastes, juntas no pé e abertas em cima, e as espigas por cima delas."""
    tone = np.full(shape, -1)
    tall, lean = rng.uniform(22, 27) * size, rng.uniform(0.0, 2.2)
    # As ondas do vento clareiam uns feixes e escurecem outros.
    lift = 0 if abs(wave) < 0.9 else int(np.sign(wave))
    ears = [(side, tall - down * size + rng.uniform(-0.8, 0.8)) for side, down in DOMES[rng.randint(2)]]
    for side, high in ears:
        for i in range(rng.randint(4), int(high) - 6):
            s = i / high
            at = round(x + side * 1.6 + (side * (4.0 * size - 1.6) + lean / 2) * s**0.8)
            level = 0 if i < 3 else 1 if s < 0.42 else 2
            tone[foot - i, at - 1 : at + 2] = level
            # A sombra entre uma haste e outra.
            tone[foot - i, at + 1 + (s > 0.3)] = max(0, level - 1)
    bright = lift >= 0 and rng.rand() < 0.2
    for side, high in ears:
        lit = side < 0
        base = 1 - (side > 1) + (lift if lift < 0 or lit else 0)
        top, left = foot - round(high) - 1, round(x + side * 4.0 * size + lean) - 2
        for (a, b), char in np.ndenumerate([list(line) for line in EARS[rng.randint(3)]]):
            if char != ".":
                tone[top + a, left + b] = min(5, base + int(char) + (bright and lit and char == "3" and a < 6))
    return tone


@functools.lru_cache(maxsize=None)
def _crop():
    """O trigal, desenhado inteiro, feixe por feixe, e cortado em casas. A espiga clara fica só
    no alto de cada fileira, e o escuro, só no pé, como nas copas das árvores."""
    left, top = np.min(list(FIELD), axis=0)
    wide, high = np.max(list(FIELD), axis=0) + 1 - (left, top)
    shape = high * L.T + 2 * MARGIN, wide * L.T + 2 * MARGIN
    rng = Rng(7)
    tones = {cell: np.full(shape, -1) for cell in FIELD}
    owner = np.full(shape + (2,), -1)
    for y, x, size, wave, cell in sorted(_sown(shape, left, top, rng)):
        one = _sheaf(shape, x, y, size, wave, rng)
        tones[cell][one >= 0] = one[one >= 0]
        owner[one >= 0] = cell
    solid = owner[..., 0] >= 0
    # O contorno e os furos ficam com o feixe mais perto.
    dark = (ndimage.binary_dilation(solid) | ndimage.binary_fill_holes(solid)) & ~solid
    owner = owner[tuple(ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True))]
    images, colors = {}, np.array(palette.ramp("leaf_dry"), np.uint8)
    regions = {cell: (owner == cell).all(axis=2) for cell in FIELD}
    whole = np.full(shape, -1)
    for cell, mine in regions.items():
        tones[cell][mine & dark] = 0
        whole[mine] = tones[cell][mine]
    for (x, y), tone in tones.items():
        # O que a casa do lado tapa sai do desenho, porque as duas têm o pé na mesma linha. Fica
        # só uma beira, igual nas duas, para o vento não abrir uma fresta entre elas. Embaixo da
        # fileira da frente, a beira é escura.
        beside = (owner[..., 1] == y) & ~regions[x, y]
        seam = beside & ndimage.binary_dilation(regions[x, y], np.ones((1, 2 * SEAM + 1)))
        under = (owner[..., 1] > y) & (whole >= 0) & (tone < 0) & ndimage.binary_dilation(tone >= 0, iterations=SEAM)
        tone[beside] = -1
        tone[seam] = whole[seam]
        tone[under] = 0
        j, i = (y - top + 1) * L.T + MARGIN - PROP_FOOT[1], (x - left) * L.T + L.T // 2 + MARGIN - PROP_FOOT[0]
        part = tone[j : j + PROP[1], i : i + PROP[0]]
        images[x, y] = np.dstack([colors[part], np.where(part < 0, 0, 255).astype(np.uint8)]) * (part >= 0)[..., None]
    return images


WHEAT = {(x, y): f"wheat_{x}_{y}" for x, y in sorted(FIELD)}
TREES = {
    "oak_a": lambda: oak(1),
    "oak_b": lambda: oak(5, count=8, lean=2),
    "oak_c": lambda: oak(13, radius=45, count=8, lean=-3),
    "oak_d": lambda: oak(21, radius=50, count=10, lift=-0.05),
    "gold_a": lambda: oak(9, "leaf_dry", lift=-0.10),
    "gold_b": lambda: oak(17, "orange", radius=45, count=8, lift=-0.04),
    "gold_c": lambda: oak(29, "leaf_dry", radius=44, count=8, lift=-0.06),
    "fir_a": lambda: fir(4),
    "fir_b": lambda: fir(8, height=118, width=76),
    "fir_c": lambda: fir(15, height=102, width=72),
    "snow_a": lambda: fir(4, 1.0),
    "snow_b": lambda: fir(8, 1.2, 118, 76),
    "snow_c": lambda: fir(15, 1.1, 102, 72),
    "dead_a": lambda: dead(3),
    "dead_b": lambda: dead(11),
    "dead_c": lambda: dead(19),
}
PROPS = {
    "bush_a": lambda: bush(1),
    "bush_b": lambda: bush(7, wide=30),
    "bush_flower": lambda: bush(3, berries="pink"),
    "rock_a": lambda: boulder(3),
    "rock_b": lambda: boulder(8),
    "column": lambda: pillar(),
    "column_broken": lambda: pillar(True),
    "sign": sign,
    "fence": fence,
    "lantern_post": lantern_post,
    "ore_pile": ore_pile,
    "campfire": campfire,
}
for _cell, _name in WHEAT.items():
    PROPS[_name] = functools.partial(lambda cell: _crop()[cell], _cell)
