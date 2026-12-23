"""Enfeites das dungeons: o que fica pendurado na parede e o que fica no chão."""

import math

import numpy as np

from ..sdf import Material, Model

IRON = Material("iron", gloss=0.35, shift=0.04)
DARK_IRON = Material("iron", shift=-0.14)
STEEL = Material("steel", gloss=0.7)
GOLD = Material("gold", gloss=0.7, shift=0.02)
WOOD = Material("wood", shift=-0.02)
DARK_WOOD = Material("wood", shift=-0.18)
BONE = Material("bone", shift=0.04)
RED = Material("red")
WAX = Material("bone", shift=0.12)
SNOW = Material("ice", shift=0.22, contrast=0.8)
GRASS = Material("green", shift=0.02)
SACK = Material("tan", shift=0.02)
ROPE = Material("brown", shift=0.1)
EMBER = Material("fire", glow=0.45)


def grain(ramp="wood", shift=0.0, scale=0.9, axis=1, strength=0.13):
    """Madeira com veios ao longo de um eixo."""
    cross = [i for i in range(3) if i != axis]

    def paint(local, _model, _part):
        a, b, c = local[:, axis], local[:, cross[0]], local[:, cross[1]]
        lines = np.sin((b + np.sin(a * 0.18) * 1.2) * scale * 2.2) * np.sin(a * 0.35 + b * 1.3 + c)
        return {}, np.where(lines > 0.45, -strength, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def torch():
    """Tocheiro de ferro em forma de cálice, com dois aros de ouro."""
    m = Model()
    m.box((0, 13, -1), (5.4, 10.4, 1.2), DARK_IRON, round=1.6)
    m.ball((0, 3.4, 5), (2.4, 2.8, 2.4), GOLD)
    m.cylinder((0, 7.0, 5), 3.0, 2.6, IRON, top=5.2, round=0.8)
    m.cylinder((0, 15.4, 5), 6.0, 6.4, IRON, top=9.2, round=0.8)
    m.cylinder((0, 10.0, 5), 6.6, 1.2, GOLD, round=0.6)
    m.cylinder((0, 21.4, 5), 10.2, 1.7, GOLD, round=0.8)
    m.cylinder((0, 22.8, 5), 8.0, 0.9, EMBER)
    return m


def candelabra():
    """Três velas em braços de ouro, com um espelho oval atrás."""
    m = Model()
    m.ball((0, 20, -2), (12.6, 18.4, 1.8), GOLD)
    m.ball((0, 20, -0.8), (9.4, 15.0, 1.6), Material("gold", shift=-0.34, gloss=0.5))
    m.ball((0, 40.4, 0), (3.0, 2.4, 1.8), GOLD)
    m.ball((0, 10, 2.4), 2.8, Material("red", gloss=0.9, shift=0.1))
    for x in (-15.6, 0, 15.6):
        z = 6 if x else 8
        if x:
            m.limb((0, 10, 1), (x * 0.62, 7.4, 4), 1.9, 1.7, GOLD, blend=1)
            m.limb((x * 0.62, 7.4, 4), (x, 14, 6), 1.7, 1.5, GOLD, blend=1)
        else:
            m.limb((0, 11, 1), (0, 15, 8), 1.9, 1.6, GOLD, blend=1)
        top = 15 if x else 17
        m.cylinder((x, top, z), 2.6, 1.4, GOLD, top=4.4, round=0.5)
        m.cylinder((x, top + 7.0, z), 2.7, 6.0, WAX, round=0.6)
    return m


def _cloth(ramp, half_width, height, mark):
    """Pano com dobras, barra e um desenho no meio."""

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        folds = np.sin(x * 0.72) * 0.13 - np.clip(y / height, -1, 1) * 0.02
        names = {}
        edge = np.abs(x) > half_width - 2.6
        gold = edge | mark(x, y)
        names["gold"] = gold
        return names, folds.astype(np.float32) + np.where(gold, 0.27, 0.0)

    return Material(ramp, paint=paint, contrast=0.7, shift=-0.17)


def _paw_mark(cy, scale=1.0):
    def mark(x, y):
        x, y = x / scale, (y - cy) / scale
        out = (x / 3.8) ** 2 + ((y + 1.6) / 3.2) ** 2 < 1
        for tx, ty, r in ((-4.6, 1.6, 1.6), (-1.7, 4.4, 1.7), (1.7, 4.4, 1.7), (4.6, 1.6, 1.6)):
            out |= (x - tx) ** 2 + ((y - ty) * 0.85) ** 2 < r**2
        return out

    return mark


def banner(mark=None, fork=False):
    """Estandarte vermelho de barra de ouro. Acaba em ponta ou, com fork, em
    duas pontas."""
    m = Model()
    m.limb((-14.4, 45, 2), (14.4, 45, 2), 1.7, 1.7, GOLD)
    for side in (-1, 1):
        m.ball((side * 15.4, 45, 2), 2.4, GOLD)
    cloth = _cloth("red", 12.6, 16, mark or _paw_mark(1.5, 1.5))
    m.box((0, 28.0, 1), (12.6, 16.2, 0.9), cloth, round=0.4)
    for i in range(12):
        # A bainha, em fatias que estreitam até a ponta.
        y, cut = 11.2 - i, 12.6 * (i + 1) / 12
        if fork:
            for side in (-1, 1):
                m.box((side * (12.6 + cut * 0.55) / 2, y, 1), ((12.6 - cut * 0.55) / 2, 0.7, 0.9), cloth)
        else:
            m.box((0, y, 1), (12.6 - cut * 0.92, 0.7, 0.9), cloth)
            for side in (-1, 1):
                m.box((side * (12.4 - cut * 0.92), y, 1.6), (1.5, 0.9, 0.9), GOLD)
    if not fork:
        m.ball((0, -0.6, 1.6), 1.9, GOLD)
    return m


def shield():
    m = Model()

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        gold = (np.abs(x) < 1.5) | (np.abs(y - 2) < 1.5)
        half = ((x > 0) == (y > 2)) & ~gold
        return {"gold": gold, "slate": half}, np.zeros(len(x), np.float32)

    for side in (-1, 1):
        m.limb((side * -14, 4, -1), (side * 13, 32, -1), 1.3, 1.1, STEEL)
        m.box((side * -10.6, 7.6, -1), (4.4, 1.2, 1.4), GOLD, rot=(0, 0, side * 44), round=0.6)
    m.ball((0, 19.4, 1), (12.4, 12.6, 4.4), IRON)
    m.ball((0, 19.4, 2.4), (10.4, 10.8, 4.2), Material("red", paint=paint, gloss=0.4))
    m.ball((0, 21.4, 6.2), 2.6, GOLD)
    return m


def chain():
    m = Model()
    m.box((0, 40, -1), (3.4, 2.4, 1.2), DARK_IRON, round=0.8)
    for i in range(6):
        y = 35 - i * 5.4
        side = i % 2
        m.ring((math.sin(i * 0.8) * 0.8, y, 1.4), 2.9 if not side else 2.6, 1.1, IRON, rot=(90, 90 if side else 0, 0))
    m.ring((0.4, 3.6, 1.6), 4.2, 1.4, IRON, rot=(90, 0, 0))
    return m


def _outdoors(local, _model, _part):
    """O céu com uma nuvem, do lado de fora de uma janela."""
    x, y = local[:, 0], local[:, 2]
    cloud = ((x + 3) / 6) ** 2 + ((y - 4) / 2.6) ** 2 < 1
    cloud |= ((x - 1) / 4) ** 2 + ((y - 3) / 3.0) ** 2 < 1
    return {"sky_floor": cloud}, np.where(cloud, 0.34, -y * 0.012).astype(np.float32)


OUTDOORS = Material("blue", glow=0.68, paint=_outdoors)


def kennel_bars():
    m = Model()
    with m.push((0, 18, -3.4), (90, 0, 0)):
        m.box((0, 0, 0), (15, 1, 15), OUTDOORS)
    for x in (-10, -3.4, 3.4, 10):
        m.limb((x, 4, 0), (x, 32, 0), 1.6, 1.6, IRON)
    for y in (4, 32):
        m.box((0, y, 0.4), (16.4, 2.2, 2), DARK_IRON, round=0.8)
        for x in (-13.6, 13.6):
            m.ball((x, y, 2.4), 1.2, IRON)
    return m


def gear(size=15.0, turn=0.0):
    """Engrenagem de parede. turn é quanto ela já girou, em graus."""
    m = Model()
    brass = Material("gold", gloss=0.3, shift=-0.12)
    with m.push((0, 18, 0), (90, 0, 8)), m.push(rot=(0, turn, 0)):
        m.cylinder((0, 0, 0), size * 0.74, 1.8, brass, round=0.6)
        m.cylinder((0, 1.6, 0), size * 0.50, 1.4, Material("gold", shift=-0.3), round=0.4)
        for i in range(8):
            a = i * math.tau / 8
            m.box((math.cos(a) * size * 0.84, 0, math.sin(a) * size * 0.84), (2.6, 1.8, 2.4), brass, rot=(0, -math.degrees(a), 0), round=0.5)
        for i in range(4):
            a = i * math.tau / 4 + 0.4
            m.limb((0, 2.0, 0), (math.cos(a) * size * 0.62, 2.0, math.sin(a) * size * 0.62), 1.6, 1.4, brass)
        m.cylinder((0, 2.4, 0), 3.4, 2.2, IRON, round=0.8)
    return m


def window():
    """Janela redonda com o céu do lado de fora."""
    m = Model()
    with m.push((0, 18, 0), (90, 0, 0)):
        m.cylinder((0, -1, 0), 12.4, 1.0, OUTDOORS)
        m.ring((0, 0.4, 0), 12.8, 2.7, WOOD)
    m.limb((0, 7, 1), (0, 29, 1), 1.3, 1.3, DARK_WOOD)
    m.limb((-11, 18, 1), (11, 18, 1), 1.3, 1.3, DARK_WOOD)
    return m


def pennants(wind=None):
    """Bandeirolas numa corda. wind, de 0 a 1, faz cada uma tremular no vento."""
    m = Model()
    colors = ("red", "gold", "teal", "purple", "orange")
    for i in range(12):
        a, b = i / 12, (i + 1) / 12
        drop = lambda t: 28 - 26 * t * (1 - t)
        m.limb((-22 + 44 * a, drop(a), 0), (-22 + 44 * b, drop(b), 0), 0.9, 0.9, ROPE)
    for i, color in enumerate(colors):
        t = (i + 0.5) / 5
        x, y = -22 + 44 * t, 28 - 26 * t * (1 - t)
        cloth = Material(color, shift=0.08, contrast=0.8)
        for j in range(7):
            blown = 0.0 if wind is None else 1.9 * j / 6 * math.sin(math.tau * (wind - 0.09 * j + 0.23 * i))
            m.box((x + blown, y - 1.6 - j * 1.7, 0.6), (3.9 - j * 0.55, 1.1, 0.7), cloth)
    m.ball((-22, 28, 0.4), 1.6, GOLD)
    m.ball((22, 28, 0.4), 1.6, GOLD)
    return m


def lantern():
    m = Model()
    m.push(scale=1.16)
    m.limb((0, 34, -1), (0, 34, 7), 1.5, 1.4, IRON)
    m.box((0, 32, -1.4), (2.6, 4.6, 1), DARK_IRON, round=0.6)
    m.ring((0, 30.6, 7), 2.4, 0.8, IRON, rot=(90, 0, 0))
    m.cylinder((0, 26.4, 7), 5.4, 1.6, IRON, top=2.4, round=0.6)
    m.cylinder((0, 19.4, 7), 4.6, 5.6, Material("fire", glow=0.70), round=1.6)
    m.ball((0, 18.0, 9.4), (2.2, 3.6, 2.6), Material("fire", glow=0.95))
    for a in range(4):
        t = math.radians(45 + a * 90)
        m.limb((math.cos(t) * 4.8, 13.6, 7 + math.sin(t) * 4.8), (math.cos(t) * 4.8, 25.4, 7 + math.sin(t) * 4.8), 0.8, 0.8, IRON)
    m.cylinder((0, 12.8, 7), 5.2, 1.6, IRON, round=0.6)
    m.pop()
    return m


def beam():
    """Escora da mina: dois postes, a trave e os pregos."""
    m = Model()
    post = grain("wood", -0.10)
    for x in (-16.5, 16.5):
        m.box((x, 20, 1), (4.2, 20, 3), post, round=1.0)
        m.limb((x * 0.94, 27, 2.6), (x * 0.40, 37, 3), 2.3, 2.3, post)
    m.box((0, 42, 2.4), (23, 4.8, 3.6), grain("wood", -0.06, axis=0), round=1.0)
    for x in (-16.5, 16.5):
        m.ball((x, 42, 6.2), 1.5, IRON)
    return m


# ------------------------------------------------------------------ no chão


def skull(m, at, rot=(0, 0, 0), scale=1.0):
    with m.push(at, rot, scale):
        m.ball((0, 5.4, 0), (5.6, 5.0, 5.4), BONE)
        m.ball((0, 3.0, 3.4), (3.6, 2.8, 3.6), BONE, blend=1.5)
        m.stamp((-2.4, 5.0, 4.6), ["kk", "kk"], {"k": "#120d18"}, (-0.2, 0, 1), depth=6)
        m.stamp((2.4, 5.0, 4.6), ["kk", "kk"], {"k": "#120d18"}, (0.2, 0, 1), depth=6)


def bone(m, a, b, r=1.5):
    m.limb(a, b, r, r, BONE)
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.cross(d, [0, 1, 0])
    side /= max(1e-6, np.linalg.norm(side))
    for end, way in ((a, -1), (b, 1)):
        for s in (-1, 1):
            m.ball(end + d * way * 0.8 + side * s * 1.5, r * 1.25, BONE)


def bones_pile():
    m = Model()
    bone(m, (-13, 1.6, 4), (0, 1.6, 9))
    bone(m, (3, 1.8, 8), (14, 1.6, 2))
    bone(m, (-10, 1.6, -2), (4, 3.2, 1))
    skull(m, (5, 0.4, -1), (0, 18, 0))
    return m


def rock(m, at, size, material, seed=0):
    x, y, z = at
    r = np.random.default_rng(seed)
    for _ in range(3):
        d = r.uniform(-0.35, 0.35, 3) * size
        half = r.uniform(0.62, 0.85, 3) * size
        m.box((x + d[0], y + abs(d[1]) + half[1] * 0.5, z + d[2]), half, material, rot=tuple(r.uniform(-28, 28, 3)), round=size * 0.22)


def rubble():
    m = Model()
    stone = Material("stone_wall", shift=0.06)
    rock(m, (-7, 0, 1), 6.4, stone, 1)
    rock(m, (5, 0, -2), 5.4, stone, 2)
    rock(m, (11, 0, 5), 3.4, stone, 3)
    rock(m, (0, 0, 7), 2.8, stone, 5)
    return m


def snow_pile():
    m = Model()
    m.ball((-4, 3, 0), (11.5, 13, 9), SNOW)
    m.ball((8, 1, 2), (10, 9, 7), SNOW, blend=3)
    m.ball((-13.4, 0, 4), (6.4, 6, 5), SNOW, blend=2)
    return m


def tuft(m, at, height=9.0, count=7, seed=0, material=GRASS, spread=4.0):
    r = np.random.default_rng(seed)
    for i in range(count):
        a = r.uniform(0, math.tau)
        lean = r.uniform(0.2, 1.0)
        base = (at[0] + math.cos(a) * 1.4, at[1], at[2] + math.sin(a) * 1.4)
        tip = (at[0] + math.cos(a) * spread * lean, at[1] + height * (1.15 - lean * 0.4), at[2] + math.sin(a) * spread * lean)
        m.limb(base, tip, 1.5, 0.5, material)


def grass_tuft():
    """Moita baixa de capim: lâminas em leque, as de trás mais altas."""
    m = Model()
    back, front = Material("green", shift=0.02), Material("green", shift=0.20)
    for row, (count, reach, height, z, blade) in enumerate(((5, 11.0, 18, -3, back), (6, 14.0, 13, 1, front), (3, 6.5, 9, 5, front))):
        for i in range(count):
            u = i / (count - 1) * 2 - 1
            tall = height * (1 - 0.42 * u * u) * (1.0 if (i + row) % 2 else 0.86)
            m.limb((u * reach * 0.42, 0, z), (u * reach, tall, z + 1), 3.0, 0.7, blade)
    m.ball((6.4, 9.0, 6), 1.8, Material("gold", shift=0.15))
    return m


def dog_bowl():
    m = Model()
    m.cylinder((0, 3, 0), 11, 3.2, Material("red", gloss=0.6), top=8.6, round=1.0)
    m.cylinder((0, 5.6, 0), 7.4, 1.0, Material("brown", shift=-0.05), round=0.4)
    for x, z in ((-3, 1), (2, 2), (0, -2), (4, -1), (-1, 3)):
        m.ball((x, 6.8, z), 1.7, Material("tan"))
    m.stamp((0, 2.6, 10.4), ["www.www", ".wwwww.", "www.www"], {"w": "#ffe0dc"}, (0, 0.3, 1), depth=5)
    return m


def flour_sack():
    m = Model()
    m.ball((0, 9, 0), (10, 10, 7.6), SACK)
    m.ball((0, 4, 0), (10.6, 5.4, 8), SACK, blend=4)
    m.limb((0, 17, 0), (0, 23, 0), 3.0, 5.0, SACK, blend=2)
    m.ring((0, 18.6, 0), 3.4, 1.2, ROPE)
    m.stamp((0, 8, 7.4), ["..w..", "w.w.w", ".www.", "..w..", "..w.."], {"w": "#80431f"}, depth=6)
    m.ball((9, 0.4, 7), (6, 1.4, 3), Material("bone", shift=0.2))
    return m


def column():
    m = Model()
    m.push(scale=1.12)
    marble = Material("sky_wall", shift=0.16)
    m.box((0, 3, 0), (11, 3, 9), marble, round=0.8)
    m.cylinder((0, 7.6, 0), 9, 1.8, GOLD, round=0.8)
    flutes = Material("sky_wall", shift=0.20, paint=lambda p, _m, _i: ({}, np.where(np.cos(np.arctan2(p[:, 2], p[:, 0]) * 12) < -0.45, -0.16, 0.0).astype(np.float32)))
    m.cylinder((0, 31, 0), 7.6, 23, flutes, top=6.8)
    m.cylinder((0, 54, 0), 7.4, 1.6, GOLD, top=8.4, round=0.8)
    m.box((0, 58.4, 0), (10.6, 2.8, 8.6), marble, round=0.8)
    m.pop()
    return m


def ore():
    m = Model()
    stone = Material("mine_wall", shift=0.08)
    rock(m, (-3, 0, 0), 10, stone, 11)
    rock(m, (9, 0, 3), 6, stone, 12)
    for x, y, z, r in ((-6, 9, 6, 2.6), (0, 6, 9, 2.0), (-10, 5, 6, 1.8), (9, 5.4, 8, 2.0), (3, 11, 4, 1.7)):
        m.ball((x, y, z), r, GOLD)
    return m


def cart():
    m = Model()
    for x in (-10, 10):
        for z in (-7, 8):
            with m.push((x, 4.4, z), (90, 0, 0)):
                m.cylinder((0, 0, 0), 4.4, 1.2, IRON, round=0.5)
                m.cylinder((0, 1.2, 0), 1.6, 0.6, GOLD)
    side = grain("wood", -0.06, axis=0)
    m.box((0, 14, 0), (15.4, 7.4, 8.8), side, round=0.8)
    for y in (8.0, 20.4):
        m.box((0, y, 0), (16.2, 1.3, 9.6), IRON, round=0.5)
    for x in (-15.6, 15.6):
        m.box((x, 14, 0), (1.0, 7.6, 9.2), IRON, round=0.4)
    stone = Material("mine_wall", shift=0.10)
    for i, (x, z) in enumerate(((-8, 0), (0, -2), (8, 1), (-3, 4), (4, 5))):
        rock(m, (x, 19, z), 4.6, stone if i % 2 else GOLD, 20 + i)
    return m


def armor():
    """Armadura vazia de guarda no castelo final."""
    m = Model()
    m.box((0, 2, 0), (10, 2, 8), Material("keep_wall", shift=0.05), round=0.8)
    for x in (-4, 4):
        m.limb((x, 5, 0), (x, 18, 0), 3.0, 3.4, STEEL)
        m.ball((x, 5.2, 2), (3.4, 2.2, 4.4), STEEL)
    m.ball((0, 24, 0), (8.2, 8.6, 6.2), STEEL)
    m.box((0, 17, 0), (7, 1.6, 5.4), GOLD, round=0.8)
    for x in (-9, 9):
        m.ball((x, 29, 0), (4.4, 3.8, 4.4), STEEL)
        m.limb((x, 27, 0), (x * 0.7, 18, 6), 2.8, 2.4, STEEL)
    m.ball((0, 37, 0.4), (6.2, 7.0, 6.2), STEEL)
    m.box((0, 37, 5.6), (4.6, 1.0, 1.2), Material("nose", shift=-0.4, contrast=0.1), round=0.4)
    m.limb((0, 43, -1), (0, 48, -5), 2.0, 3.0, RED)
    m.ball((0, 45, -7), (2.4, 3.4, 5), RED, blend=2)
    m.limb((0, 3, 9), (0, 26, 8), 1.2, 1.2, WOOD)
    m.box((0, 13, 8.6), (2.2, 9.4, 0.8), STEEL, round=0.4)
    m.box((0, 23.4, 8.4), (6, 1.3, 1.4), GOLD, round=0.6)
    return m
