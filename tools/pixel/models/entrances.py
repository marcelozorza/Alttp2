"""Fachadas das dungeons no mundo de chegada.

A origem é o meio da soleira, no chão. A abertura tem umas 60 casas de pixel
de largura. Cada fachada recebe closed: com ele, a grade de ferro aparece na
abertura, e a diferença entre os dois desenhos vira a peça que treme.
"""

import math

import numpy as np

from .. import palette
from ..ground import Rng
from ..sdf import Material, Model
from .props import DARK_WOOD, GOLD, IRON, RED, grain, rock, tuft

VOID = Material("nose", shift=-0.5, contrast=0.05)
SOCKET = Material("nose", shift=-0.5, contrast=0.05)
EMBER = Material("fire", glow=0.80)
FLAME = Material("fire", glow=0.92)

# O que é escuro dentro de cada porta, com o que brilha no fundo da gruta de gelo e da boca
# do castelo final. Na dungeon vencida, a luz acesa toma o lugar de tudo isso.
ICE_DARK = [Material("ice_wall", glow=0.05), Material("ice_wall", glow=0.30), Material("ice", glow=0.60)]
THROAT = Material("red", glow=0.22)
MARK = Material("magenta", glow=0.9)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def hollow(model):
    """A mesma fachada com o escuro de dentro da porta marcado."""
    model.materials = [MARK if one in (VOID, *ICE_DARK, THROAT) else one for one in model.materials]
    return model


def lamplight(dark, foot, grown=1.0):
    """A luz acesa lá dentro: três tons do meio do chão para as beiras, com um pontilhado na
    passagem de um ao outro. dark é o escuro da porta, e grown, de 0 a 1, o quanto ela já
    acendeu."""
    rows, columns = np.mgrid[0 : dark.shape[0], 0 : dark.shape[1]]
    far = np.hypot((columns + 0.5 - foot[0]) / 38, (foot[1] - rows - 4) / 54)
    force = 3.7 * grown - 3.5 * far + (BAYER[rows % 4, columns % 4] - 0.5) * 0.8
    tone = np.floor(force).clip(0, 3).astype(int) * dark
    image = np.zeros(dark.shape + (4,), np.uint8)
    for step in (1, 2, 3):
        image[tone == step] = (*palette.ramp("gold")[step - 1], 255)
    return image


def _hash(a, b, seed=0.0):
    value = np.sin(a * 12.9898 + b * 78.233 + seed * 37.7) * 43758.5453
    return value - np.floor(value)


def masonry(ramp, shift=0.0, course=10.0, length=20.0, round_at=None, moss=None, moss_from=0.0, vary=0.10):
    """Fiadas de pedra. round_at é (x, z, raio) numa torre redonda."""

    def paint(_local, model, _part):
        x, y, z = model[:, 0], model[:, 1], model[:, 2]
        if round_at:
            along = np.arctan2(x - round_at[0], z - round_at[1]) * round_at[2]
        else:
            along = x + z * 0.93
        row = np.floor(y / course)
        at = along / length + 0.5 * (row % 2) + 0.12 * _hash(row, 3.0)
        stone = np.floor(at)
        inside_y, inside_x = y / course - row, at - stone
        value = (_hash(row, stone) - 0.5) * vary * 2
        value = np.where(inside_y > 0.82, value + 0.07, value)
        value = np.where((inside_y < 0.14) | (inside_x < 1.4 / length), -0.15, value)
        names = {}
        if moss:
            wave = np.sin(along * 0.21) * 7 + np.sin(along * 0.53 + 1.0) * 5
            names[moss] = y > moss_from + wave
            value = np.where(names[moss], np.sin(along * 1.3 + y * 0.9) * 0.07, value)
        return names, value.astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def shingles(ramp, shift=0.0, course=8.0, length=9.0, round_at=None):
    """Telhas em escama, com a barra de cada fiada na sombra."""

    def paint(_local, model, _part):
        x, y, z = model[:, 0], model[:, 1], model[:, 2]
        along = np.arctan2(x - round_at[0], z - round_at[1]) * 18.0 if round_at else x
        row = np.floor(y / course)
        at = along / length + 0.5 * (row % 2)
        tile = np.floor(at)
        inside_y, inside_x = y / course - row, np.abs(at - tile - 0.5) * 2
        edge = inside_y < 0.12 + 0.30 * inside_x**2
        value = (_hash(row, tile, 2.0) - 0.5) * 0.12 + inside_y * -0.06
        return {}, np.where(edge, -0.20, value).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def planks(ramp="wood", shift=0.0, width=9.0, axis=0):
    """Tábuas em pé (axis 0) ou deitadas (axis 1)."""

    def paint(_local, model, _part):
        across, along = (model[:, 0], model[:, 1]) if axis == 0 else (model[:, 1], model[:, 0])
        plank = np.floor(across / width)
        inside = across / width - plank
        value = (_hash(plank, 1.0) - 0.5) * 0.16
        veins = np.sin(along * 0.22 + plank * 2.1) * np.sin(across * 1.7 + np.sin(along * 0.12) * 2)
        value = np.where(veins > 0.55, value - 0.10, value)
        return {}, np.where(inside < 1.5 / width, -0.22, value).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def _archway(m, half, tall, z, void=VOID):
    """Abertura em arco: um vão escuro na frente da parede."""
    m.box((0, tall / 2, z), (half, tall / 2, 1.0), void)
    with m.push((0, tall, z), (90, 0, 0)):
        m.cylinder((0, 0, 0), half, 1.0, void)


def _arch_stones(m, half, tall, z, material, count=9, size=5.0, key=None):
    """Aduelas em volta do vão e as ombreiras."""
    for side in (-1, 1):
        for i in range(max(1, int(tall / 13))):
            m.box((side * (half + size * 0.8), 6.5 + i * 13, z), (size, 6.0, 3.4), material, round=1.2)
    for i in range(count):
        a = math.pi * (i + 0.5) / count
        x, y = math.cos(a) * (half + size * 0.8), tall + math.sin(a) * (half + size * 0.8)
        long = math.pi * (half + size) / count / 2
        chosen = key if key and i == count // 2 else material
        m.box((x, y, z + (1.0 if chosen is key else 0)), (size, long - 0.4, 3.4), chosen, rot=(0, 0, math.degrees(a)), round=1.2)


def _gate(m, half, tall, z, arch=True, material=IRON):
    """Grade de ferro que fecha o vão."""
    count = max(3, round(half * 2 / 11))
    for i in range(count):
        x = -half + (i + 0.5) * half * 2 / count
        top = tall + (math.sqrt(max(0.0, half**2 - x * x)) if arch else 0)
        m.limb((x, 1, z), (x, top - 1, z), 1.9, 1.9, material)
    for y in (tall * 0.24, tall * 0.62, tall * 1.0):
        m.box((0, y, z + 1.4), (half, 2.2, 1.4), material, round=0.7)
    m.box((0, tall * 0.62, z + 3.4), (6.4, 7.6, 1.8), GOLD, round=1.8)
    m.stamp((0, tall * 0.62, z + 6), [".kk.", "kkkk", ".kk.", ".kk."], {"k": "#120d18"}, depth=8)


def _battlements(m, x0, x1, y, z, material, step=14.0, size=4.6, deep=5.0):
    count = max(2, round((x1 - x0) / step))
    for i in range(count):
        x = x0 + (i + 0.5) * (x1 - x0) / count
        m.box((x, y, z), (size, 6.4, deep), material, round=0.8)


def _tower(m, x, z, radius, tall, stone, roof=None, roof_tall=46, trim=None, teeth=True, window=None):
    with m.push((x, 0, z)):
        m.cylinder((0, 5, 0), radius * 1.14, 5, trim or stone, round=1.4)
        m.cylinder((0, tall / 2, 0), radius, tall / 2, stone)
        m.cylinder((0, tall - 2, 0), radius, 5, trim or stone, top=radius * 1.20, round=1.2)
        if teeth:
            for i in range(9):
                a = math.tau * (i + 0.5) / 9
                m.box(
                    (math.sin(a) * radius * 1.06, tall + 7, math.cos(a) * radius * 1.06),
                    (4.6, 5.4, 2.8),
                    trim or stone,
                    rot=(0, math.degrees(a), 0),
                    round=0.8,
                )
        if roof:
            m.cylinder((0, tall + 6 + roof_tall / 2, 0), radius * 1.24, roof_tall / 2, roof, top=0.8)
            m.ball((0, tall + 8 + roof_tall, 0), 2.6, GOLD)
        for y in window or ():
            m.box((0, y, radius - 0.4), (3.6, 6.4, 1.4), EMBER, round=1.6)
            m.box((0, y - 8, radius + 0.6), (5.4, 1.6, 2.0), trim or stone, round=0.6)
            m.cylinder((0, y + 8.4, radius + 0.4), 5.2, 1.4, trim or stone, round=0.6)


def _banner(m, x, y, z, ramp, tall=34.0, half=8.0, emblem=None):
    def paint(local, _model, _part):
        edge = np.abs(local[:, 0]) > half - 2.0
        return {"gold": edge}, (np.sin(local[:, 0] * 0.8) * 0.10).astype(np.float32)

    cloth = Material(ramp, paint=paint, contrast=0.7, shift=0.04)
    m.limb((x - half - 2, y, z + 1), (x + half + 2, y, z + 1), 1.3, 1.3, GOLD)
    m.box((x, y - tall / 2, z), (half, tall / 2, 0.9), cloth)
    for side in (-1, 1):
        m.limb((x + side * half * 0.6, y - tall, z), (x + side * half * 0.7, y - tall - 6, z), half * 0.42, 0.6, cloth)
    if emblem:
        rows, colors = emblem
        m.stamp((x, y - tall * 0.52, z + 1.4), rows, colors, depth=8)


PAW = ([".g.g.", "g.g.g", ".ggg.", "ggggg", ".g.g."], {"g": "#fbd45e"})
CROWN = (["g..g..g", "gg.g.gg", "ggggggg", ".ggggg."], {"g": "#fbd45e"})


def _torch(m, x, y, z):
    m.box((x, y, z), (2.6, 5.0, 1.4), IRON, round=0.8)
    m.limb((x, y - 3, z + 1), (x, y + 5, z + 5), 1.4, 1.8, DARK_WOOD)
    m.cylinder((x, y + 7, z + 6), 3.0, 2.2, IRON, top=4.4, round=0.5)
    m.ball((x, y + 12, z + 6), (3.2, 5.6, 3.2), FLAME)
    m.limb((x, y + 14, z + 6), (x + 0.6, y + 20, z + 6), 2.0, 0.5, EMBER, blend=2)


# ------------------------------------------------------------------ fachadas


def castle(closed=False):
    """O castelo: pedra violeta, telhados vermelhos e estandartes com a pata."""
    m = Model()
    wall = masonry("castle_wall", 0.02)
    trim = Material("castle_wall", shift=0.16)

    # Torre de menagem ao fundo.
    m.box((0, 61, -44), (44, 61, 20), masonry("castle_wall", -0.08), round=0.8)
    m.box((0, 122, -44), (48, 4, 24), trim, round=1.0)
    _battlements(m, -48, 48, 131, -21, trim)
    m.cylinder((0, 150, -46), 26, 18, shingles("red", -0.02, round_at=(0, -46)), top=1.0)
    m.limb((0, 164, -46), (0, 189, -46), 1.2, 1.0, GOLD)
    m.box((9, 183, -46), (8.4, 4.6, 0.8), RED, rot=(0, 0, -6))
    for x in (-24, 0, 24):
        m.box((x, 106, -23.6), (4.0, 8.0, 1.0), EMBER, round=1.8)
        m.box((x, 96.4, -22.6), (6.0, 1.6, 2.0), trim, round=0.6)
    # Portaria entre as duas torres.
    m.box((0, 40, -8), (50, 40, 12), wall, round=0.8)
    m.box((0, 80, -8), (52, 3.6, 15), trim, round=1.0)
    _battlements(m, -48, 48, 88, 5, trim)
    for x in (-70, 70):
        tower = masonry("castle_wall", 0.04, round_at=(x, -2, 26))
        _tower(m, x, -2, 25, 96, tower, shingles("red", 0.02, round_at=(x, -2)), 44, trim, teeth=False, window=(76,))
        m.limb((x, 144, -2), (x, 164, -2), 1.1, 1.0, GOLD)
        m.box((x + 8, 158, -2), (7.4, 4.2, 0.8), RED, rot=(0, 0, -6))
        _banner(m, x, 61, 25.4, "orange", 32, 8.4, PAW)
    _archway(m, 29, 36, 4.6)
    _arch_stones(m, 29, 36, 5.4, trim, 11, 5.4, GOLD)
    if closed:
        _gate(m, 27, 38, 7.4)
    for x in (-42, 42):
        _torch(m, x, 48, 6)
    m.box((0, 1.4, 12), (36, 1.6, 7), trim, round=0.8)
    return m


def ice(closed=False):
    """A gruta de gelo: um domo de neve com a boca azul."""
    m = Model()

    def frost(_local, model, _part):
        x, y = model[:, 0], model[:, 1]
        band = np.sin(y * 0.26 + np.sin(x * 0.07) * 2.0 + x * 0.05)
        return {}, np.where(band > 0.72, 0.10, np.where(band < -0.80, -0.10, 0.0)).astype(np.float32)

    face = Material("ice_wall", shift=0.04, paint=frost, gloss=0.5)
    white = Material("ice", shift=0.26, contrast=0.8)
    for x, y, z, sx, sy, sz in (
        (0, 0, -16, 86, 118, 30), (-60, 0, -10, 46, 78, 28), (62, 0, -12, 44, 84, 28), (-92, 0, -4, 26, 36, 18), (94, 0, -4, 24, 40, 18),
    ):
        m.ball((x, y, z), (sx, sy, sz), face, blend=8)
    # A neve acumulada no alto, que escorre pela frente.
    for x, y, z, sx, sy, sz in (
        (0, 104, -18, 62, 26, 28), (-46, 84, -14, 36, 20, 26), (46, 88, -16, 36, 20, 26), (-74, 58, -10, 26, 18, 24),
        (78, 60, -12, 26, 18, 24), (-94, 30, -2, 20, 12, 19), (96, 34, -2, 19, 12, 19), (0, 122, -20, 34, 16, 20),
    ):
        m.ball((x, y, z), (sx, sy, sz), white, blend=9)
    rng = Rng(5)
    for i in range(19):
        x = -84 + i * 9.4 + rng.uniform(-2, 2)
        y = 96 - abs(x) * 0.50 + rng.uniform(-4, 4)
        z = 13 - (x / 86) ** 2 * 14
        m.limb((x, y, z - 2), (x, y - rng.uniform(8, 20), z), rng.uniform(5, 8), 1.0, white, blend=5)
    void, deep, core = ICE_DARK
    _archway(m, 30, 34, 15.4, void)
    ring = [(math.cos(math.pi * i / 10) * 34, 34 + math.sin(math.pi * i / 10) * 34, 15) for i in range(11)]
    for a, b in zip(ring, ring[1:]):
        m.limb(a, b, 6.2, 6.2, face, blend=3)
    for side in (-1, 1):
        m.limb((side * 34, 0, 15), (side * 34, 34, 15), 7.4, 6.2, face, blend=3)
        m.ball((side * 44, 0, 20), (16, 12, 11), white, blend=5)
    # Luz azul no fundo do vão.
    m.ball((0, 15, 16.0), (17, 15, 0.8), deep)
    m.ball((0, 10, 16.4), (9, 9, 0.8), core)
    if closed:
        _gate(m, 27, 36, 19.4, material=Material("steel", gloss=0.5, shift=0.06))
    for i in range(7):
        x = -24 + i * 8
        top = 34 + math.sqrt(max(0, 31**2 - x * x))
        long = (10, 15, 8, 13, 7, 16, 9)[i]
        m.limb((x, top + 2, 18), (x, top - long, 18), 3.0, 0.5, Material("ice", shift=0.18, gloss=0.6))
    return m


def ruins(closed=False):
    """O templo: arenito, colunas, um sol de ouro e trepadeiras."""
    m = Model()
    wall = masonry("tan", -0.06, 13, 26, moss="green", moss_from=112)
    trim = Material("tan", shift=0.12)

    def carved(_local, model, _part):
        x, y = model[:, 0], model[:, 1]
        key = (np.floor(x / 5) % 3 == 0) ^ (np.floor(y / 5) % 2 == 0)
        return {}, np.where(key, -0.12, 0.0).astype(np.float32)

    m.box((0, 4, 6), (96, 4, 18), trim, round=1.0)
    m.box((0, 52, -12), (84, 46, 14), wall, round=0.8)
    m.box((0, 102, -8), (92, 7, 22), Material("tan", shift=0.06, paint=carved), round=1.0)
    m.box((0, 111, -8), (96, 3.4, 25), trim, round=1.0)
    # Frontão em degraus, com um canto quebrado.
    for i, (half, y) in enumerate(((70, 121), (52, 133), (34, 145))):
        shift = -6 if i else 0
        m.box((shift, y, -10), (half, 6.4, 18 - i * 3), masonry("tan", 0.0, 13, 22), round=1.0)
    m.box((-6, 152.4, -10), (24, 2.4, 11), trim, round=0.8)
    rock(m, (62, 128, -4), 7, trim, 3)
    rock(m, (84, 0, 24), 9, trim, 6)
    rock(m, (100, 0, 16), 6, trim, 7)
    with m.push((-6, 134, 8), (90, 0, 0)):
        m.cylinder((0, 0, 0), 13, 1.8, GOLD, round=0.8)
        m.cylinder((0, 1.6, 0), 8, 1.4, Material("gold", shift=-0.12), round=0.6)
        for i in range(10):
            a = math.tau * i / 10
            m.limb((math.cos(a) * 13, 0, math.sin(a) * 13), (math.cos(a) * 19, 0, math.sin(a) * 19), 2.6, 0.7, GOLD)
    m.stamp((-6, 134, 12), [".k...k.", "k.k.k.k", ".......", "k.....k", ".kkkkk."], {"k": "#80431f"}, depth=9)

    def vines(at):
        def paint(local, model, _part):
            angle = np.arctan2(model[:, 2] - 14, model[:, 0] - at)
            band = np.abs((model[:, 1] * 0.085 - angle * 1.2 + at + np.sin(model[:, 1] * 0.33) * 0.6) % 3.6) < 0.8
            flute = np.cos(np.arctan2(local[:, 2], local[:, 0]) * 10) < -0.5
            return {"green": band}, np.where(band, 0.06, np.where(flute, -0.14, 0.0)).astype(np.float32)

        return Material("tan", shift=0.06, paint=paint)

    for x in (-76, -46, 46, 76):
        m.box((x, 11, 14), (11.4, 3.4, 10), trim, round=1.0)
        m.cylinder((x, 52, 14), 8.6, 40, vines(x), top=7.6)
        m.cylinder((x, 91, 14), 8, 3.4, trim, top=11.6, round=1.0)
    m.box((0, 38, 3), (32, 32, 1.4), VOID)
    m.box((0, 73, 4), (37, 4.6, 4), trim, round=1.0)
    for side in (-1, 1):
        m.box((side * 34, 38, 4), (4.0, 32, 4), trim, round=1.0)
    m.box((0, 3, 27), (40, 2.6, 5), trim, round=0.8)
    if closed:
        with m.push((0, 8, 0)):
            _gate(m, 29, 58, 6.4, arch=False)
    rng = Rng(8)
    leaf = Material("green", shift=0.06)
    for x in (-88, -62, -58, -28, -14, 22, 58, 64, 88):
        long = rng.uniform(12, 32)
        for i in range(int(long / 5)):
            m.ball((x + math.sin(i * 1.4) * 2.4, 108 - i * 5, 17 + i * 0.1), (4.4 - i * 0.3, 3.4, 2.2), leaf)
    tuft(m, (-92, 0, 26), 13, 8, 3, spread=7)
    tuft(m, (60, 0, 30), 11, 8, 4, spread=6)
    return m


def home():
    """A casa do Giorgino, uma casinha de cachorro: telhado vermelho e um osso no alto. Não
    tem grade nem número, porque não é uma dungeon."""
    m = Model()
    boards = planks("kennel_wall", 0.10, 11)
    trim = grain("wood", 0.16, axis=1)
    roof = shingles("red", 0.04, 9, 12)
    m.box((0, 42, -14), (62, 42, 24), boards, round=1.0)
    # Empena: tábuas que encolhem até a cumeeira.
    for i in range(12):
        half = 62 * (1 - (i + 0.5) / 12.6)
        m.box((0, 85 + i * 4, -14), (half, 2.4, 24), boards)
    slope = math.degrees(math.atan2(52, 76))
    for side in (-1, 1):
        with m.push((side * 38, 106, -10), (0, 0, -side * slope)):
            m.box((0, 0, 0), (50, 4.4, 31), roof, round=1.4)
            m.box((0, 0.4, 31), (51, 5.4, 2.4), Material("bone", shift=0.10), round=1.2)
    m.limb((0, 133, -40), (0, 133, 22), 5.0, 5.0, Material("red", shift=0.12), blend=1)
    _archway(m, 29, 36, 10.6)
    _arch_stones(m, 29, 36, 11.4, Material("wood", shift=0.20), 9, 4.6)
    for side in (-1, 1):
        m.box((side * 59, 42, 10), (4.2, 42, 2.4), trim, round=1.0)
    # O osso no lugar da placa.
    bone = Material("bone", shift=0.16, gloss=0.3)
    m.limb((-17, 86, 13), (17, 86, 13), 5.0, 5.0, bone)
    for side in (-1, 1):
        for up in (-5, 5):
            m.ball((side * 20, 86 + up, 13), 6.2, bone, blend=2)
    # Chaminé, tigela e uma bola.
    m.box((34, 128, -22), (8, 18, 7), masonry("kennel_wall", 0.12, 8, 12), round=0.8)
    m.box((34, 147, -22), (10, 2.4, 9), Material("kennel_wall", shift=0.2), round=0.8)
    m.cylinder((-54, 4, 26), 12, 4, Material("blue", gloss=0.6, shift=0.05), top=9.4, round=1.2)
    m.cylinder((-54, 7.4, 26), 8, 1.0, Material("brown", shift=0.02), round=0.4)
    m.ball((56, 7, 26), 7, Material("teal", gloss=0.6, shift=0.12))
    tuft(m, (70, 0, 14), 11, 8, 5, spread=6)
    tuft(m, (-72, 0, 14), 12, 8, 6, spread=6)
    return m


def _straw(along, down, course=26.0):
    """Luz da palha: fios que descem o telhado em camadas, cada uma com a ponta cortada fora
    de esquadro e a sombra dela na de baixo."""
    strand = np.floor(along / 1.5)
    ragged = down + np.sin(along * 0.11) * 2.6 + np.sin(along * 0.31 + 1.3) * 1.5 + (_hash(strand, 1.0) - 0.5) * 5.0
    row = np.floor(ragged / course)
    inside = ragged / course - row
    long = np.floor((down + _hash(strand, row, 2.0) * 19) / 11.0)
    value = (_hash(strand, long, 4.0) - 0.5) * 0.22 + (_hash(np.floor(along / 5.0), row, 7.0) - 0.5) * 0.14
    return np.where(inside < 0.13, value - 0.20, value + (inside - 0.5) * 0.14)


def thatch(shift=-0.17, ridge=None):
    """Água de palha numa peça deitada: os fios correm em z. ridge é onde acaba a faixa da
    cumeeira, de barra recortada e costurada com varas em ziguezague."""

    def paint(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        value = _straw(x, z)
        if ridge is not None:
            hem = ridge + np.abs(np.sin(x * math.pi / 21.0)) * 5.0
            rods = (np.abs(np.abs((x / 10.5) % 2 - 1) * 9 - (z - ridge + 12)) < 1.0) | (np.abs(z - ridge + 13.5) < 0.8)
            value = np.where(z < hem, np.where(rods, -0.20, 0.05 + value * 0.5), value)
            value = np.where((z >= hem) & (z < hem + 3.0), value - 0.20, value)
        return {}, value.astype(np.float32)

    return Material("tan", shift=shift, paint=paint)


def _arch_thatch(deep, inner, shift=-0.17):
    """Palha num arco (meio cilindro deitado, com o eixo em x): os fios descem dos dois lados
    do alto e, na frente, aparece a ponta cortada deles, mais escura na beira de dentro."""

    def paint(local, _model, _part):
        around, out = np.arctan2(local[:, 2], local[:, 1]), np.hypot(local[:, 2], local[:, 1])
        value = _straw(local[:, 0] + 40, np.abs(around) * out)
        ends = (_hash(np.floor(around * 44), np.floor(out / 3.4), 3.0) - 0.5) * 0.24 + 0.03
        ends = np.where(out < inner + 2.6, ends - 0.22, ends)
        return {}, np.where(np.abs(local[:, 0]) > deep - 1.2, ends, value).astype(np.float32)

    return Material("tan", shift=shift, paint=paint)


def _shaded_plaster(radius):
    """Reboco debaixo do arco de palha, com a sombra dela na beira."""

    def paint(local, _model, _part):
        out = np.hypot(local[:, 2], local[:, 1])
        return {}, np.where(out > radius - 4.0, -0.26, np.where(out > radius - 9.0, -0.12, 0.0)).astype(np.float32)

    return Material("windmill_wall", shift=0.10, contrast=0.7, paint=paint)


def _bloom(i, seed):
    return float(_hash(np.float64(i), np.float64(seed), 6.0))


def _cottage_window(m, x, y, z, half=10.0, tall=9.0):
    """Janela acesa de caixilho em cruz, com as folhas abertas e a jardineira florida."""
    frame, leaf = Material("bone", shift=-0.02), planks("teal", -0.04, 4.0)
    m.box((x, y, z), (half, tall, 1.2), Material("gold", glow=0.80))
    m.box((x, y, z + 1.0), (1.0, tall, 1.0), frame)
    m.box((x, y + 1.0, z + 1.0), (half, 1.0, 1.0), frame)
    for side in (-1, 1):
        m.box((x + side * (half + 0.8), y, z + 0.8), (1.4, tall + 1.4, 1.6), frame, round=0.4)
        m.box((x + side * (half + 6.4), y, z + 0.6), (4.2, tall + 1.0, 1.4), leaf, round=0.5)
    m.box((x, y + tall + 1.2, z + 0.8), (half + 2.2, 1.4, 1.8), frame, round=0.4)
    m.box((x, y - tall - 3.0, z + 4.2), (half + 3.4, 2.6, 3.6), grain("wood", 0.02, axis=0), round=0.8)
    for i in range(9):
        at = (x + (i - 4) * 3.0, y - tall + 0.6 + _bloom(i, 1) * 2.2, z + 4.4 + _bloom(i, 2) * 2)
        m.ball(at, 2.5, Material("green", shift=0.10 if i % 2 else 0.0))
        if i % 2 == 0:
            m.ball((at[0], at[1] + 2.2, at[2] + 1.4), 1.8, Material(("red", "fur", "pink")[i // 2 % 3], shift=0.16))


def _weather_hound(m, x, y, z):
    """Um galgo de ferro correndo em cima da seta que marca o vento."""
    iron = Material("iron", shift=-0.12)
    m.limb((x, y - 24, z), (x, y + 8, z), 1.2, 1.0, iron)
    m.limb((x - 13, y, z), (x + 13, y, z), 0.9, 0.9, iron)
    m.limb((x + 12, y, z), (x + 18, y, z), 3.0, 0.4, iron)
    m.box((x - 14, y, z), (2.6, 2.8, 0.8), iron)
    with m.push((x, y + 11, z)):
        m.limb((-6, 0, 0), (6, 1.4, 0), 2.6, 3.0, iron)
        m.limb((6, 2, 0), (11, 6.4, 0), 1.9, 1.7, iron)
        m.limb((11, 6.6, 0), (16.4, 5.6, 0), 1.8, 1.0, iron)
        m.limb((10, 8, 0), (7, 11, 0), 1.2, 0.6, iron)
        m.limb((5, -0.6, 0), (12, -4.6, 0), 1.4, 0.9, iron)
        m.limb((3, -1, 0), (7, -6, 0), 1.4, 0.9, iron)
        m.limb((-5, -0.4, 0), (-12, -4.4, 0), 1.6, 0.9, iron)
        m.limb((-4, -1, 0), (-7, -6, 0), 1.4, 0.9, iron)
        m.limb((-8, 1, 0), (-15, 5, 0), 1.1, 0.7, iron)


def kennel(closed=False):
    """A casa de campo do dono da matilha: tijolo e enxaimel, telhado de palha que sobe num
    arco em cima da porta, jardineiras e, na cumeeira, um galgo de ferro que marca o vento."""
    m = Model()
    brick = masonry("kennel_wall", 0.10, 6.6, 13, vary=0.08)
    plaster = Material("windmill_wall", shift=0.10, contrast=0.7)
    timber, beam = grain("brown", 0.02, axis=1), grain("brown", 0.04, axis=0)
    stone, step = masonry("stone_wall", 0.10, 7, 15, vary=0.06), Material("stone_wall", shift=0.14)
    wide, eave = 94, 70
    # Baldrame de pedra, tijolo até a janela e, em cima, reboco com as vigas à vista.
    m.box((0, 4, -22), (wide + 2, 4, 32), stone, round=0.8)
    m.box((0, 17, -22), (wide, 15, 30), brick)
    m.box((0, 53, -23), (wide - 1, 22, 30), plaster)
    m.box((0, 32.5, 8), (wide + 1, 2.2, 1.6), beam, round=0.6)
    for x in (-92, 92):
        m.box((x, 50, 8), (3.0, 18, 1.6), timber, round=0.6)
    for side in (-1, 1):
        _cottage_window(m, side * 70, 47, 8)
    # A água da frente, com a cumeeira costurada, e a beira grossa.
    low, high = (eave, 19), (eave + 52, -34)
    rise, run = high[0] - low[0], low[1] - high[1]
    half = math.hypot(rise, run) / 2
    with m.push((0, (low[0] + high[0]) / 2, (low[1] + high[1]) / 2), (math.degrees(math.atan2(rise, run)), 0, 0)):
        m.box((0, 0, 0), (wide + 11, 6.0, half), thatch(ridge=15 - half), round=5.0)
    # A entrada avança, com o telhado num arco em cima dela.
    crown, radius, deep = 72, 44, 27
    m.box((0, 37, 8), (44, 37, 14), plaster)
    for side in (-1, 1):
        m.box((side * 42, 37, 22), (3.2, 37, 1.8), timber, round=0.6)
    m.vault((0, crown - 2, 0), deep, radius + 12, _arch_thatch(deep, radius), rot=(0, 90, 0), round=3.0)
    m.vault((0, crown - 2, 1.6), deep, radius, _shaded_plaster(radius), rot=(0, 90, 0))
    m.box((0, crown - 1, 24), (45, 2.6, 5.6), beam, round=0.6)
    _archway(m, 29, 36, 28.4)
    _arch_stones(m, 29, 36, 29.2, step, 9, 4.8)
    if closed:
        _gate(m, 27, 38, 31.2)
    m.box((0, 1.4, 35), (35, 1.6, 7), step, round=0.8)
    # Chaminé de tijolo e o cata-vento da cumeeira.
    m.box((66, 122, -38), (10, 32, 9), brick, round=0.6)
    m.box((66, 152, -38), (12.4, 3.0, 11), stone, round=0.8)
    m.box((66, 154.6, -38), (6.4, 1.0, 5.6), VOID)
    _weather_hound(m, -62, 146, -34)
    return m


MILL_HUB = (0, 128, 26)


def windmill(closed=False):
    """O moinho: torre caiada, telhado laranja e um vão de madeira. As pás são
    outro desenho, porque giram."""
    m = Model()
    round_wall = masonry("windmill_wall", 0.06, 11, 22, round_at=(0, -20, 48), vary=0.05)
    trim = Material("windmill_wall", shift=0.20)
    m.cylinder((0, 6, -20), 56, 6, masonry("stone_wall", 0.12, 7, 16, round_at=(0, -20, 56)), round=1.4)
    m.cylinder((0, 66, -20), 53, 60, round_wall, top=38)
    m.cylinder((0, 126, -20), 40, 4.6, grain("wood", 0.02), top=43, round=1.4)
    m.cylinder((0, 152, -20), 45, 24, shingles("orange", 0.02, 8, 9, round_at=(0, -20)), top=3)
    m.ball((0, 178, -20), 4, GOLD)
    m.limb((0, 128, 14), MILL_HUB, 5.4, 4.4, DARK_WOOD)
    for x in (-24, 24):
        with m.push((x, 96, 20), (-10, x * 0.9, 0)):
            m.box((0, 0, 0), (7, 9, 2), EMBER, round=1.4)
            m.box((0, 0, 1.4), (0.9, 9, 1.4), DARK_WOOD)
            m.box((0, 0, 1.4), (7, 0.9, 1.4), DARK_WOOD)
            m.box((0, -10.4, 1.8), (9, 1.8, 3), trim, round=0.6)
            m.box((0, 10.4, 1.4), (9, 1.8, 2.4), trim, round=0.6)
    m.box((0, 26, 24), (35, 26, 13), Material("windmill_wall", shift=0.02), round=1.0)
    _archway(m, 28, 36, 37.4)
    _arch_stones(m, 28, 36, 38, grain("wood", 0.12), 9, 4.8, GOLD)
    if closed:
        _gate(m, 26, 38, 40)
    sack = Material("tan", shift=0.12)
    for x, z, s in ((-52, 32, 1.0), (-68, 24, 0.86), (56, 30, 0.95)):
        m.ball((x, 10 * s, z), (11 * s, 12 * s, 9 * s), sack)
        m.limb((x, 19 * s, z), (x, 25 * s, z), 3 * s, 5 * s, sack, blend=2)
        m.ring((x, 20.6 * s, z), 3.6 * s, 1.3 * s, Material("brown", shift=0.1))
    return m


def mill_blades(turn, pitch):
    """As quatro pás do moinho, giradas de turn graus, e o eixo delas, que não gira."""
    m = Model()
    frame = grain("wood", 0.06, axis=1)

    def cloth(local, _model, _part):
        return {}, (np.sin(local[:, 1] * 0.55) * 0.05).astype(np.float32)

    sail = Material("bone", shift=0.08, paint=cloth, contrast=0.7)
    with m.push((0, 0, 0), (0, 0, turn)):
        for i in range(4):
            with m.push((0, 0, 0), (0, 0, i * 90)):
                m.box((0, 38, 0), (2.6, 38, 1.8), frame, round=0.8)
                m.box((9.6, 46, -0.6), (8, 27, 0.8), sail)
                for y in (19, 32.5, 46, 59.5, 73):
                    m.box((9, y, 0.8), (10, 1.3, 0.9), frame)
                m.box((18.4, 46, 0.8), (1.3, 28, 0.9), frame)
    with m.push((0, 0, 3), (90 - math.degrees(pitch), 0, 0)):
        m.cylinder((0, 0, 0), 14.6, 2.4, Material("red", gloss=0.5, shift=0.04), round=1.6)
    return m


def sky_tower(closed=False):
    """A torre suspensa: mármore branco, anéis de ouro e nuvens no pé."""
    m = Model()
    marble = Material("sky_wall", shift=0.16)
    roof = shingles("blue", 0.02, 9, 11, round_at=(0, -20))
    m.cylinder((0, 5, -14), 62, 5, marble, round=1.6)
    m.cylinder((0, 12, -16), 54, 4, marble, round=1.4)
    m.cylinder((0, 82, -20), 42, 70, masonry("sky_wall", 0.12, 14, 28, round_at=(0, -20, 42), vary=0.04), top=36)
    for y, r in ((66, 42.6), (118, 39.4), (150, 38.4)):
        m.cylinder((0, y, -20), r, 2.6, GOLD, round=1.2)
    m.cylinder((0, 158, -20), 37, 6, marble, top=46, round=1.4)
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        m.box((math.sin(a) * 43, 169, -20 + math.cos(a) * 43), (5.6, 5.6, 2.8), marble, rot=(0, math.degrees(a), 0), round=0.8)
    # Mirante aberto e o telhado azul.
    m.cylinder((0, 178, -20), 26, 14, Material("sky_wall", shift=-0.20))
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        m.limb((math.sin(a) * 31, 164, -20 + math.cos(a) * 31), (math.sin(a) * 31, 194, -20 + math.cos(a) * 31), 3.0, 3.0, marble)
    m.ball((0, 178, 6), (9, 9, 2), EMBER)
    m.cylinder((0, 196, -20), 39, 3, GOLD, round=1.2)
    m.cylinder((0, 230, -20), 41, 31, roof, top=1.4)
    m.limb((0, 258, -20), (0, 276, -20), 1.6, 0.8, GOLD)
    m.ball((0, 264, -20), 3.4, GOLD)
    for x, y in ((-17, 134), (17, 134), (-19, 92), (19, 92)):
        z = -20 + math.sqrt(max(0, 41**2 - x * x))
        with m.push((x, y, z - 2), (0, x * 1.4, 0)):
            m.box((0, 0, 0), (4.6, 8, 1.6), Material("blue", glow=0.66), round=2)
            m.box((0, -9.4, 1), (6.4, 1.6, 2.4), GOLD, round=0.6)
    _archway(m, 27, 34, 23)
    _arch_stones(m, 27, 34, 24, marble, 9, 5.0, GOLD)
    for side in (-1, 1):
        m.box((side * 32, 18, 19), (6, 18, 6), marble, round=1.0)
    if closed:
        _gate(m, 25, 36, 26.4, material=Material("gold", gloss=0.6, shift=0.0))
    cloud = Material("sky_wall", shift=0.34, contrast=0.6)
    for x, y, z, r in (
        (-66, 7, 14, 15), (-50, 4, 24, 12), (-80, 3, 12, 11), (-60, 17, 4, 10), (66, 7, 12, 15), (52, 4, 24, 11), (81, 3, 12, 11), (62, 18, 2, 9),
    ):
        m.ball((x, y, z), (r, r * 0.8, r * 0.8), cloud, blend=4)
    return m


def mine(closed=False):
    """A boca da mina: escoras, trave, lampiões e o trilho que sai do escuro."""
    m = Model()
    post = grain("wood", 0.0)
    beam = grain("wood", 0.06, axis=0)
    stone = Material("mine_wall", shift=0.10)
    rng = Rng(12)
    for i in range(17):
        a = math.pi * i / 16
        x, y = math.cos(a) * 66, math.sin(a) * 74 + 6
        rock(m, (x, y, -17), rng.uniform(13, 18), stone, 40 + i)
    for side in (-1, 1):
        rock(m, (side * 72, 0, 6), 15, stone, 70 + side)
        rock(m, (side * 86, 0, 0), 10, stone, 74 + side)
    m.box((0, 34, -2), (38, 34, 1.4), VOID)
    for side in (-1, 1):
        m.box((side * 38, 34, 3), (6.4, 34, 5.4), post, round=1.4)
        m.limb((side * 35, 48, 4), (side * 18, 66, 4), 3.4, 3.4, post)
        m.box((side * 38, 6, 4), (7.6, 2.4, 6.6), IRON, round=0.8)
    m.box((0, 72, 4), (58, 7, 6.4), beam, round=1.6)
    m.box((0, 84, 2), (48, 4.6, 5.4), grain("wood", -0.06, axis=0), round=1.4)
    for x in (-50, -38, 38, 50):
        m.ball((x, 72, 10.6), 1.8, IRON)
    # Placa com a picareta.
    m.box((0, 92, 8), (19, 11, 2), grain("wood", 0.14, axis=0), round=1.6)
    m.stamp((0, 92, 11), ["..iiiiiii..", ".ii..w..ii.", "ii...w...ii", "i....w....i", ".....w.....", ".....w.....", ".....w....."], {"i": "#403f54", "w": "#45272a"}, depth=9)
    for side in (-1, 1):
        x = side * 52
        m.limb((x, 66, 8), (x, 60, 10), 0.9, 0.9, IRON)
        m.cylinder((x, 57, 10), 6, 1.8, IRON, top=2.4, round=0.6)
        m.cylinder((x, 49, 10), 4.8, 6, FLAME, round=1.6)
        for a in (45, 135, 225, 315):
            t = math.radians(a)
            m.limb((x + math.cos(t) * 5.2, 43, 10 + math.sin(t) * 5.2), (x + math.cos(t) * 5.2, 56, 10 + math.sin(t) * 5.2), 0.8, 0.8, IRON)
        m.cylinder((x, 42, 10), 5.6, 1.6, IRON, round=0.6)
    # Trilho: dormentes e as duas barras.
    for z in (6, 20, 34):
        m.box((0, 0.8, z), (24, 1.4, 3.4), DARK_WOOD, round=0.6)
    for side in (-1, 1):
        m.box((side * 15, 2.8, 18), (1.7, 1.5, 21), IRON, round=0.5)
    if closed:
        _gate(m, 31, 62, 5.4, arch=False)
    return m


def keep(closed=False):
    """O castelo do Rei de Ferro: torres negras, lanças e uma bocarra acesa."""
    m = Model()
    wall = masonry("keep_wall", -0.04, 12, 22)
    trim = Material("keep_wall", shift=0.10)

    glow = Material("fire", glow=0.58)
    m.box((0, 66, -46), (50, 66, 20), masonry("keep_wall", -0.12, 12, 22), round=0.8)
    m.box((0, 132, -46), (55, 4, 25), trim, round=1.0)
    _battlements(m, -54, 54, 141, -22, trim, 15, 4.4)
    m.cylinder((0, 163, -48), 30, 22, shingles("purple", -0.08, round_at=(0, -48)), top=0.8)
    m.limb((0, 182, -48), (0, 199, -48), 2.0, 0.5, IRON)
    for x in (-28, 0, 28):
        m.box((x, 116, -25.6), (3.6, 10, 1.0), glow, round=1.8)
    m.box((0, 50, -8), (52, 50, 13), wall, round=0.8)
    m.box((0, 101, -8), (54, 3.8, 16), trim, round=1.0)
    for i in range(9):
        x = -48 + i * 12
        m.limb((x, 102, 6), (x, 119, 6), 2.4, 0.4, IRON)
    for x in (-74, 74):
        tower = masonry("keep_wall", 0.0, 12, 20, round_at=(x, -2, 27))
        _tower(m, x, -2, 26, 108, tower, shingles("purple", -0.04, round_at=(x, -2)), 50, trim, teeth=False)
        m.limb((x, 162, -2), (x, 180, -2), 2.0, 0.5, IRON)
        for y in (90, 68):
            m.box((x, y, 24.4), (3.0, 8.4, 1.4), glow, round=1.6)
        _banner(m, x, 54, 26.4, "purple", 30, 8.4, CROWN)
        for i in range(7):
            a = math.tau * (i + 0.5) / 7
            m.limb((x + math.sin(a) * 28, 106, -2 + math.cos(a) * 28), (x + math.sin(a) * 37, 114, -2 + math.cos(a) * 37), 2.6, 0.5, IRON)
    # O vão é a boca de uma caveira de ferro.
    iron = Material("iron", shift=0.02, gloss=0.4)
    m.ball((0, 78, 4), (37, 24, 11), iron)
    for side in (-1, 1):
        m.ball((side * 31, 50, 5), (10, 24, 8), iron, blend=6)
        m.ball((side * 14.6, 80, 13), (8.4, 7.4, 4), SOCKET)
        m.ball((side * 14.6, 79, 16), (3.4, 3.0, 2), glow)
        m.limb((side * 30, 96, 4), (side * 48, 122, 6), 6.6, 0.8, iron, blend=4)
    m.ball((0, 68, 14.6), (3.4, 4.0, 2.4), SOCKET)
    m.box((0, 30, 8.6), (28, 30, 1.0), VOID)
    m.ball((0, 14, 9), (19, 15, 0.8), THROAT)
    for i in range(5):
        x = -22 + i * 11
        m.limb((x, 62, 12), (x, 49, 12.6), 4.2, 0.5, Material("bone", shift=0.10))
    if closed:
        _gate(m, 27, 46, 12.4, arch=False, material=Material("iron", shift=0.14, gloss=0.5))
    m.box((0, 1.4, 14), (38, 1.8, 8), trim, round=0.8)
    return m


FACADES = {
    1: ("castle", castle, (222, 222)),
    2: ("ice", ice, (246, 186)),
    3: ("ruins", ruins, (222, 186)),
    4: ("kennel", kennel, (240, 216)),
    5: ("windmill", windmill, (186, 222)),
    6: ("sky_tower", sky_tower, (198, 294)),
    7: ("mine", mine, (210, 144)),
    8: ("keep", keep, (228, 234)),
    "h": ("home", home, (198, 192)),
}
