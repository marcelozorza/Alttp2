"""O que cada dungeon da segunda metade tem de trabalho, de brincadeira e de realeza: a
banheira do canil, o forno do moinho, a bomba da mina, o rei dos gatos. Peças grandes,
como as de furniture.py. t, de 0 a 1, é o ponto do laço das que se mexem."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .furnishings import blaze, bricks
from .furniture import HOLLOW, aged, plinth, sitting_hound
from .props import DARK_IRON, DARK_WOOD, GOLD, IRON, OLD_BRASS, RED, ROPE, SACK, STEEL, bone, grain

FOAM = Material("frost", shift=0.24, contrast=0.6)


def _oval(m, y, wide, deep, thick, material, start=0.0, end=360.0, steps=18):
    """Aro deitado em elipse, ou um arco dele, em graus a partir da direita."""
    spots = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    for a, b in zip(spots, spots[1:]):
        m.limb((math.cos(a) * wide, y, math.sin(a) * deep), (math.cos(b) * wide, y, math.sin(b) * deep), thick, thick, material)


# --------------------------------------------------------------- canil


def bath_tub():
    """Dia de banho: a tina de aduelas cheia de espuma, com o pato e a escova."""
    m = Model()
    stave = grain("wood", 0.02, scale=0.7)
    pale = grain("wood", 0.12, scale=0.7)
    for i in range(20):
        a = math.tau * i / 20
        turn = math.degrees(math.atan2(math.cos(a) / 28, math.sin(a) / 12))
        m.box((math.cos(a) * 28.0, 13.4, math.sin(a) * 12.0), (4.4, 12.4, 1.6), pale if i % 2 else stave, rot=(0, turn, 0), round=0.6)
    for y in (5.0, 20.0):
        _oval(m, y, 30.4, 14.0, 1.3, IRON, 0, 180)
    m.ball((0, 21.0, 0), (26.0, 3.0, 10.6), Material("frost", shift=-0.10))
    for x, y, z, r in ((-19, 25, 2, 7.6), (-9, 27, 0, 8.6), (1, 25, 4, 6.4), (18, 26, 1, 8.0), (24, 24, 3, 5.0), (-24, 23, 5, 4.6)):
        m.ball((x, y, z), (r, r * 0.84, r * 0.8), FOAM, blend=2)
    for x, y, r in ((-23.0, 37.0, 2.3), (-11.0, 41.0, 3.1), (0.6, 36.0, 1.9), (22.0, 38.4, 2.7)):
        m.ball((x, y, 2), r, Material("blue", shift=0.22, gloss=0.9))
    m.ball((-28.6, 19.0, 9.0), (4.6, 3.6, 3.6), FOAM, blend=2)
    m.limb((-28.6, 18.0, 10.0), (-29.0, 9.6, 11.0), 3.0, 1.4, FOAM, blend=2)
    # O pato de borracha.
    duck = Material("gold", shift=0.20, gloss=0.6)
    with m.push((8.6, 28.4, 7.0)):
        m.ball((0, 0, 0), (6.0, 4.2, 4.6), duck)
        m.limb((4.4, 1.4, 0), (7.6, 4.0, 0), 2.4, 0.8, duck, blend=1)
        m.ball((-2.6, 6.0, 0.4), (4.0, 3.8, 3.8), duck, blend=1)
        m.ball((-6.8, 5.4, 0.8), (2.2, 1.2, 1.7), Material("orange", shift=0.06))
        m.ball((-4.0, 7.2, 3.6), 0.9, HOLLOW)
    # A escova encostada e a toalha na borda.
    with m.push((35.0, 0, 9.0), (0, 0, 12)):
        m.limb((0, 1.0, 0), (0, 27.0, 0), 1.5, 1.4, grain("wood", 0.10))
        m.box((0, 31.0, 0), (3.4, 6.0, 2.0), grain("wood", 0.10), round=1.2)
        m.box((-4.0, 31.0, 0), (1.8, 5.4, 1.8), Material("bone", shift=0.06), round=0.4)

    def striped(local, _model, _part):
        band = np.abs(local[:, 1] + 4.6) < 1.7
        return {"bone": band}, np.where(band, 0.06, 0.0).astype(np.float32)

    m.box((-14.0, 20.4, 13.6), (6.4, 7.4, 1.0), Material("red", shift=0.02, paint=striped), rot=(0, 0, 0), round=0.7)
    m.ball((-14.0, 27.0, 11.6), (6.4, 1.9, 3.0), Material("red", shift=0.02))
    return m


def toy_basket():
    """Cesto de vime transbordando de brinquedos."""
    m = Model()

    def weave(local, _model, _part):
        a = np.degrees(np.arctan2(local[:, 0], local[:, 2])) + 360
        row = np.floor((local[:, 1] + 100) / 3.4)
        over = np.sin(np.radians(a * 10) + (row % 2) * math.pi)
        seam = (local[:, 1] + 100) % 3.4 < 0.9
        return {}, np.where(seam, -0.24, np.where(over > 0.2, 0.08, -0.10)).astype(np.float32)

    m.cylinder((0, 12.0, 0), 17.4, 12.0, Material("tan", shift=0.02, paint=weave), top=22.0, round=1.2)
    m.cylinder((0, 24.0, 0), 20.0, 0.8, HOLLOW)

    def plait(local, _model, _part):
        a = np.arctan2(local[:, 2], local[:, 0])
        return {}, np.where(np.sin(a * 22 + local[:, 1] * 1.6) > 0.1, 0.06, -0.14).astype(np.float32)

    m.ring((0, 24.4, 0), 21.4, 2.6, Material("tan", shift=0.06, paint=plait))

    def seamed(local, _model, _part):
        band = np.abs(local[:, 1] - 0.3 * local[:, 0]) < 1.7
        return {"bone": band}, np.where(band, 0.06, 0.0).astype(np.float32)

    m.ball((-9.0, 31.0, 1.0), 10.4, Material("red", gloss=0.5, paint=seamed))
    m.ball((9.6, 28.4, 5.0), 8.0, Material("teal", gloss=0.5, shift=0.04, paint=seamed))
    with m.push((8.0, 36.0, -5.0), (0, 0, -34)):
        bone(m, (0, -10, 0), (0, 13, 0), 2.7)
    m.ball((0.4, 27.0, 11.6), 5.4, Material("gold", gloss=0.5, shift=0.06, paint=seamed))
    # A corda de cabo de guerra pende para fora.
    tug = Material("bone", shift=0.06, paint=lambda p, _m, _i: ({"blue": np.sin(p[:, 1] * 1.1 + p[:, 0] * 0.9) > 0.1}, np.zeros(len(p), np.float32)))
    m.limb((16.4, 26.4, 13.0), (20.4, 14.0, 17.0), 2.4, 2.4, tug)
    m.ball((20.4, 13.0, 17.0), (4.0, 3.4, 3.4), Material("blue", shift=0.06))
    for lean, ramp in ((-2.6, "bone"), (0, "blue"), (2.6, "bone")):
        m.limb((20.4, 11.0, 17.4), (20.8 + lean, 5.0, 18.6), 1.5, 1.3, Material(ramp, shift=0.06))
    # Um bicho de pano sentado ao pé: a gata de botões.
    plush = Material("purple", shift=0.14)
    with m.push((-22.0, 0, 11.0), (0, 14, 0)):
        m.ball((0, 6.0, 0), (6.4, 6.4, 5.0), plush)
        m.ball((0, 15.6, 0.6), (6.6, 5.6, 5.2), plush, blend=1)
        for side in (-1, 1):
            m.limb((side * 3.6, 19.0, 0), (side * 5.6, 24.6, 0), 2.8, 0.8, plush, blend=1)
            m.ball((side * 4.4, 1.9, 4.6), (2.8, 2.2, 3.6), plush, blend=1)
            m.limb((side * 5.4, 9.0, 1.6), (side * 8.4, 4.6, 3.4), 2.0, 1.8, plush, blend=1)
            m.ball((side * 2.6, 16.2, 5.4), 1.2, HOLLOW)
        m.ball((0, 14.0, 5.8), (1.1, 0.8, 0.7), Material("pink", shift=0.1))
    return m


def trophy_shelf():
    """Estante de taças: os campeões do canil, com as rosetas de fita."""
    m = Model()
    case, board = grain("wood", -0.12), grain("wood", 0.04, axis=0)
    m.box((0, 34.0, -5), (31.0, 34.0, 2.0), Material("wood", shift=-0.26))
    for side in (-1, 1):
        m.box((side * 31.6, 35.0, 0), (2.4, 35.0, 7.0), case, round=0.7)
        m.ball((side * 31.6, 70.4, 0), 2.6, GOLD)
    for y in (2.4, 26.4, 49.0):
        m.box((0, y, 0), (31.0, 1.9, 7.4), board, round=0.6)
    m.box((0, 68.4, 0), (33.0, 2.0, 7.4), board, round=0.7)

    def cup(x, y, size, ramp="gold"):
        metal = Material(ramp, gloss=0.8, shift=0.20)
        with m.push((x, y, 1.6), scale=size):
            m.box((0, 1.8, 0), (4.6, 1.8, 3.6), DARK_WOOD, round=0.4)
            m.cylinder((0, 5.2, 0), 3.2, 1.6, metal, top=1.3)
            m.cylinder((0, 11.0, 0), 2.0, 4.4, metal, top=5.8, round=0.4)
            m.cylinder((0, 15.8, 0), 6.0, 0.7, metal, round=0.3)
            for side in (-1, 1):
                m.ring((side * 5.8, 11.6, 0), 2.8, 0.9, metal, rot=(90, 0, 0))

    cup(0, 51.0, 0.96)
    cup(-18.6, 28.4, 1.0, "steel")
    cup(19.0, 28.4, 0.90, "orange")
    cup(0.4, 28.4, 1.16)
    # As rosetas, com as duas pontas de fita.
    for x, y, ramp in ((-19.0, 60.0, "blue"), (19.4, 60.0, "red")):
        for lean in (-1, 1):
            m.limb((x, y - 3.0, -1.0), (x + lean * 2.8, y - 10.0, -0.8), 1.7, 1.5, Material(ramp, shift=-0.08))
        for i in range(8):
            a = math.tau * i / 8
            m.ball((x + math.cos(a) * 3.8, y + math.sin(a) * 3.8, 0.0), (2.4, 2.4, 1.4), Material(ramp, shift=0.06))
        m.ball((x, y, 1.6), (3.0, 3.0, 1.2), GOLD)
    # Embaixo, a coleira de campeão na almofada e a bola autografada.
    m.box((-13.0, 6.4, 1.6), (11.0, 2.6, 5.0), Material("purple", shift=0.02), round=2.2)
    m.ring((-13.0, 11.0, 1.6), 5.8, 1.5, Material("red", shift=0.04), rot=(20, 0, 0))
    m.ball((-13.0, 8.4, 7.6), 1.8, GOLD)
    m.ball((16.0, 11.6, 1.0), 7.4, Material("bone", shift=0.06, gloss=0.4, paint=lambda p, _m, _i: ({"red": np.abs(np.abs(p[:, 0]) - 4.6 + p[:, 1] ** 2 * 0.03) < 0.7}, np.zeros(len(p), np.float32))))
    return m


# -------------------------------------------------------------- moinho


def bread_oven(t=0.0):
    """Forno de tijolo aceso, com a pá encostada e o pão saindo dele."""
    m = Model()
    m.hole = 0.0
    brick = bricks("orange", -0.20, 10.0, 5.4)
    round_brick = bricks("orange", -0.16, 24.0, 5.4, curved=True)
    slab = aged("windmill_wall", 0.02, seed=1.7)
    m.box((0, 7.6, 0), (32.0, 7.6, 11.0), brick, round=0.7)
    m.box((0, 16.6, 1), (34.4, 1.9, 13.0), slab, round=0.8)
    m.ball((0, 18.0, -2), (29.0, 31.0, 13.0), round_brick)
    m.cylinder((0, 56.0, -6), 7.4, 14.0, brick, top=6.6)
    m.cylinder((0, 66.4, -6), 9.0, 2.4, slab, round=0.7)
    # A boca em arco, com as aduelas claras.
    m.box((0, 22.4, 9.6), (11.6, 4.6, 2.0), HOLLOW)
    with m.push((0, 26.0, 9.6), (90, 0, 0)):
        m.cylinder((0, 0, 0), 11.6, 2.0, HOLLOW)
    for i in range(9):
        a = math.pi * i / 8
        m.box((math.cos(a) * 14.0, 26.0 + math.sin(a) * 14.0, 11.0), (2.8, 2.4, 2.0), slab, rot=(0, 0, math.degrees(a)), round=0.7)
    for side in (-1, 1):
        m.box((side * 14.0, 21.4, 11.0), (2.8, 3.0, 2.0), slab, round=0.7)
    m.box((0, 19.4, 9.0), (10.4, 0.9, 3.4), Material("fire", glow=0.42), round=0.4)
    with m.push((0, 19.6, 9.4), scale=0.80):
        blaze(m, (0, 0, 0), 10.4, 22.0, t)
    crust = Material("orange", shift=0.04, paint=lambda p, _m, _i: ({"tan": np.abs((p[:, 0] + 40) % 5.0 - 2.5) < 0.7}, np.where(np.abs((p[:, 0] + 40) % 5.0 - 2.5) < 0.7, 0.16, 0.0).astype(np.float32)))
    m.ball((-23.4, 21.0, 8.0), (7.8, 4.6, 4.6), crust)
    m.ball((23.0, 20.6, 8.4), (6.0, 4.2, 4.4), crust)
    # A lenha embaixo e a pá de pão.
    m.box((0, 7.0, 11.4), (15.0, 5.4, 0.8), HOLLOW, round=1.0)
    for x, y in ((-10.4, 4.6), (-3.4, 4.8), (3.8, 4.4), (10.6, 4.8), (-7.0, 9.6), (0.2, 9.8), (7.2, 9.4)):
        with m.push((x, y, 11.6), (90, 0, 0)):
            m.cylinder((0, 0, 0), 3.3, 1.4, Material("wood", shift=-0.12), round=0.5)
            m.cylinder((0, 1.2, 0), 2.3, 0.6, Material("tan", shift=0.08))
    with m.push((33.6, 0, 10.0), (-4, 0, 7)):
        m.limb((0, 0, 0), (0, 40.0, 0), 1.4, 1.4, grain("wood", 0.10))
        m.box((0, 48.0, 0), (5.4, 8.4, 0.9), grain("wood", 0.16), round=0.9)
    return m


def hopper(t=0.0):
    """Tremonha do moinho: o grão escorre dela para o saco aberto."""
    m = Model()
    post = grain("wood", -0.08)
    for side in (-1, 1):
        m.limb((side * 25.0, 0, 9), (side * 21.0, 45.0, 6), 2.6, 2.4, post)
        m.limb((side * 24.0, 0, -9), (side * 21.0, 45.0, -6), 2.4, 2.2, post)
        m.limb((side * 24.0, 13.0, 9), (side * 23.4, 13.0, -9), 1.5, 1.5, post)
    m.limb((-24.0, 13.4, 9.4), (24.0, 13.4, 9.4), 1.7, 1.7, grain("wood", -0.02, axis=0))

    def staves(local, _model, _part):
        a = np.degrees(np.arctan2(local[:, 0], local[:, 2])) + 360
        seam = a % 24.0 < 2.8
        return {}, np.where(seam, -0.24, np.sin(np.floor(a / 24.0) * 2.3) * 0.05).astype(np.float32)

    wood = Material("wood", shift=0.06, paint=staves)
    m.cylinder((0, 41.0, 0), 5.4, 11.0, wood, top=20.4)
    m.cylinder((0, 55.6, 0), 20.4, 4.6, wood, round=0.6)
    m.cylinder((0, 28.4, 0), 5.0, 2.4, DARK_IRON, round=0.5)
    for y in (52.0, 59.4):
        m.ring((0, y, 0), 20.6, 1.2, IRON)
    grain_heap = Material("leaf_dry", shift=0.02, paint=lambda p, _m, _i: ({}, np.where(np.sin(p[:, 0] * 2.1) * np.sin(p[:, 2] * 2.3 + p[:, 1]) > 0.35, -0.14, 0.04).astype(np.float32)))
    m.ball((0, 58.6, 0), (18.8, 7.4, 18.0), grain_heap)
    # O fio de grão que cai.
    for i in range(7):
        y = 26.0 - ((i / 7 + t) % 1.0) * 12.0
        m.ball((math.sin(i * 2.4) * 1.2, y, 2.0 + math.cos(i * 1.7)), (1.5, 2.2, 1.4), Material("leaf_dry", shift=0.10))
    sack = SACK
    m.ball((0, 6.4, 2), (13.4, 7.4, 9.4), sack)
    m.cylinder((0, 10.0, 2), 11.4, 4.0, sack, top=9.4, round=1.4, blend=3)
    m.ring((0, 14.6, 2), 9.4, 1.9, Material("tan", shift=0.10))
    m.ball((0, 14.4, 2), (8.4, 2.6, 7.6), grain_heap)
    return m


def wheat_sheaves():
    """Feixes de trigo amarrados, com a foice encostada."""
    m = Model()
    draw = np.random.default_rng(5)
    straw = [Material("leaf_dry", shift=shift) for shift in (-0.10, 0.0, 0.10)]
    ear = [Material("gold", shift=shift) for shift in (0.02, 0.12, 0.20)]

    def sheaf(x, z, size, lean, count):
        with m.push((x, 0, z), (0, 0, lean), size):
            for i in range(count):
                u = (i + 0.5) / count * 2 - 1
                deep = draw.uniform(-1, 1) * math.sqrt(max(0.0, 1 - u * u))
                foot, waist = (u * 9.4, 0, deep * 6.0), (u * 4.6, 21.0, deep * 3.6)
                top = (u * 15.0 + draw.uniform(-1, 1), 43.0 + draw.uniform(-3, 4) - u * u * 7, deep * 9.0)
                tone = int(draw.integers(3))
                m.limb(foot, waist, 1.5, 1.4, straw[tone])
                m.limb(waist, top, 1.4, 1.0, straw[tone])
                tip = (top[0] + u * 3.4, top[1] + 9.4, top[2])
                m.limb(top, tip, 2.3, 1.0, ear[tone])
            m.ring((0, 21.0, 0), 5.6, 1.9, ROPE)
            m.limb((2.0, 20.4, 6.0), (5.0, 13.4, 7.0), 1.2, 0.9, ROPE)

    sheaf(-14.0, -2.0, 1.10, 5, 17)
    sheaf(11.0, 2.0, 1.0, -7, 15)
    # A foice: o cabo de pé e a lâmina virada para a parede.
    with m.push((27.4, 0, 9.0), (0, 0, 8)):
        m.limb((0, 0, 0), (0, 53.0, 0), 1.5, 1.4, grain("wood", 0.06))
        m.limb((0, 26.0, 0), (-4.4, 27.4, 2.0), 1.2, 1.2, grain("wood", 0.06))
        blade = ((0.0, 54.0), (-8.0, 56.4), (-16.0, 55.4), (-23.0, 50.4), (-27.4, 43.6))
        for i, (a, b) in enumerate(zip(blade, blade[1:])):
            m.limb((*a, 0), (*b, 0), 2.6 - i * 0.5, 2.1 - i * 0.5, STEEL)
    return m


# ---------------------------------------------------------------- torre


def winged_hound():
    """Cão alado de mármore, o guarda da torre no céu."""
    m = Model()
    marble = aged("sky_wall", 0.08, seed=0.7)
    base = plinth(m, 19.0, aged("sky_wall", -0.18, seed=2.9), 12.0)
    m.push((0, base, 0))
    for side in (-1, 1):
        for i in range(7):
            # As penas abrem em leque, das do alto, compridas, às de baixo.
            lift = math.radians(74 - i * 17)
            long = 33.0 - i * 2.6
            root = (side * (8.0 + i * 0.5), 27.0 - i * 1.7, -6.0 - i * 0.2)
            mid = (root[0] + side * math.cos(lift) * long * 0.55, root[1] + math.sin(lift) * long * 0.62, -7.0)
            tip = (root[0] + side * math.cos(lift) * long, root[1] + math.sin(lift) * long * 0.92, -8.4)
            tone = Material("sky_wall", shift=0.12 - i * 0.035)
            m.limb(root, mid, 3.4, 3.4, tone)
            m.limb(mid, tip, 3.4, 1.5, tone)
        m.limb((side * 6.0, 26.0, -4), (side * 13.0, 36.0, -5), 4.6, 3.4, marble, blend=2)
    sitting_hound(m, marble)
    m.pop()
    return m


def wind_harp():
    """Harpa de ouro que o vento toca. As cordas são riscadas depois do desenho."""
    m = Model()
    m.box((0, 2.6, 0), (21.0, 2.6, 9.6), Material("sky_wall", shift=0.18), round=0.8)
    m.box((0, 6.4, 0), (17.4, 1.6, 7.4), GOLD, round=0.7)
    gold = Material("gold", gloss=0.8, shift=0.0)
    # A coluna à esquerda, a caixa de som à direita e o pescoço em curva por cima.
    m.limb((-14.4, 8.0, 0), (-18.0, 60.0, 0), 2.7, 2.3, gold)
    for y in (14.0, 34.0, 54.0):
        m.ring((-14.4 - (y - 8) / 52 * 3.6, y, 0), 3.1, 1.1, gold)
    m.limb((-9.0, 9.0, 0), (17.6, 47.0, 0), 4.0, 3.0, grain("wood", 0.02))
    m.limb((-8.0, 7.4, 1.8), (19.0, 46.4, 1.8), 1.9, 1.5, gold)
    neck = [(-18.0, 60.0), (-12.0, 63.6), (-5.0, 60.6), (2.0, 54.4), (10.0, 51.4), (17.6, 52.4), (20.6, 48.6), (17.6, 45.6)]
    for a, b in zip(neck, neck[1:]):
        m.limb((*a, 0), (*b, 0), 2.7, 2.6, gold, blend=1)
    m.ball((-18.6, 63.6, 0), 3.6, gold)
    m.ball((-18.6, 68.0, 0), 1.6, gold)
    return m


def star_chart():
    """Carta do céu no cavalete, com a constelação do Cão ligada a ouro."""
    m = Model()
    leg = grain("wood", -0.06)
    m.limb((-22.0, 0, 9), (-7.0, 66.0, -4), 2.0, 1.7, leg)
    m.limb((22.0, 0, 9), (7.0, 66.0, -4), 2.0, 1.7, leg)
    m.limb((0, 0, -12), (0, 64.0, -6), 1.8, 1.6, leg)
    m.box((0, 16.6, 7.4), (26.0, 1.7, 3.4), grain("wood", 0.06, axis=0), round=0.5)
    stars = np.array([(-17, 5), (-12, 11), (-10.4, 3.6), (-4, 1.6), (5, 2.4), (13, 6.6), (17.6, 11), (8.6, -9.4), (-5.4, -9.6), (2.4, -4.0)])
    lines = ((0, 1), (1, 2), (0, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 7), (3, 8))

    def heavens(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        near = np.full(len(x), 99.0)
        for a, b in lines:
            (ax, ay), (bx, by) = stars[a], stars[b]
            u = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            near = np.minimum(near, np.hypot(x - ax - u * (bx - ax), y - ay - u * (by - ay)))
        dot = np.min([np.hypot(x - a, y - b) for a, b in stars], axis=0)
        arc = np.abs(np.hypot(x - 2, y + 26) - 34.0) < 0.55
        dust = np.mod(np.sin(np.floor(x / 1.5) * 12.99 + np.floor(y / 1.5) * 78.23) * 43758.5, 1.0) > 0.965
        shift = np.where(arc, 0.14, 0.0) + np.where(dust, 0.5, 0.0)
        return {"gold": (near < 0.55) & (dot > 1.5), "bone": dot < 1.5}, np.where(dot < 1.5, 0.3, np.where(near < 0.55, 0.10, shift)).astype(np.float32)

    with m.push((0, 37.6, 5.0), (-8, 0, 0)):
        m.box((0, 0, 0), (25.4, 20.0, 1.4), GOLD, round=0.7)
        m.box((0, 0, 1.2), (22.6, 17.2, 1.0), Material("blue", shift=-0.24, contrast=0.5, paint=heavens))
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.ball((sx * 25.0, sy * 19.6, 1.2), 2.2, GOLD)
    m.ball((0, 68.0, -4), 2.6, GOLD)
    return m


# ----------------------------------------------------------------- mina


def pit_props():
    """Toras de escora empilhadas, com o capacete e a corda em cima."""
    m = Model()
    draw = np.random.default_rng(8)

    def rings(local, _model, _part):
        r = np.hypot(local[:, 0], local[:, 2])
        return {}, np.where(np.abs(r % 2.7 - 1.35) < 0.44, -0.16, 0.0).astype(np.float32)

    cut = Material("tan", shift=0.04, paint=rings)
    for row, (count, y) in enumerate(((5, 7.0), (4, 19.0), (3, 31.0))):
        for i in range(count):
            r = 6.9 + draw.uniform(-0.5, 0.3)
            with m.push(((i - (count - 1) / 2) * 13.8, y, draw.uniform(-1, 1)), (90, 0, 0)):
                m.cylinder((0, 0, 0), r, 9.0, grain("brown", 0.02 + draw.uniform(-0.05, 0.05)), round=0.8)
                m.cylinder((0, 8.8, 0), r - 1.3, 0.8, cut, round=0.2)
    for side in (-1, 1):
        m.limb((side * 37.0, 0, 6), (side * 36.0, 15.0, 5), 2.2, 2.0, DARK_WOOD)
    # O capacete com a lâmpada e o rolo de corda.
    with m.push((-6.4, 38.0, 0), (0, 0, 3)):
        m.ball((0, 2.0, 0), (9.6, 9.0, 8.4), Material("gold", gloss=0.5, shift=0.02))
        m.box((0, 0.4, 1.6), (11.0, 1.2, 10.0), Material("gold", shift=-0.06), round=1.1)
        m.cylinder((0, 5.0, 8.2), 3.4, 2.0, IRON, rot=(90, 0, 0), round=0.5)
        m.ball((0, 5.0, 10.0), (2.4, 2.4, 1.0), Material("fire", glow=0.92))
    twist = Material("bone", shift=-0.10, paint=lambda p, _m, _i: ({}, np.where(np.sin(np.arctan2(p[:, 2], p[:, 0]) * 18 + p[:, 1] * 2) > 0, 0.06, -0.14).astype(np.float32)))
    for y, r in ((38.6, 8.2), (41.2, 7.4), (39.4, 4.4)):
        m.ring((15.0, y, 0), r, 1.8, twist)
    m.limb((22.4, 39.0, 3.0), (26.0, 29.0, 9.4), 1.7, 1.5, twist)
    return m


def canary_cage(t=0.0):
    """Gaiola do canário no poste, de ferro e latão velho: neste jogo ouro é prêmio, e ali o
    único amarelo é o bicho. Ele pula de um lado ao outro do poleiro, e as grades são riscadas
    por cima dele depois do desenho."""
    m = Model()
    m.box((2, 2.0, -2), (13.0, 2.0, 8.4), DARK_WOOD, round=0.7)
    m.limb((12.4, 2.0, -6), (12.4, 66.0, -6), 2.4, 2.1, grain("wood", -0.06))
    m.limb((13.6, 65.0, -6), (-5.6, 65.0, -2), 2.0, 1.8, grain("wood", -0.02, axis=0))
    m.limb((12.4, 53.0, -6), (3.4, 64.0, -4), 1.5, 1.5, grain("wood", -0.06))
    m.push((-4.0, 20.0, 2.0))
    m.cylinder((0, 1.6, 0), 14.0, 1.6, OLD_BRASS, round=0.7)
    m.cylinder((0, 3.2, 0), 12.0, 0.5, Material("tan", shift=-0.10))
    m.ball((0, 41.0, 0), (2.6, 1.7, 2.6), OLD_BRASS)
    m.limb((0, 41.0, 0), (0, 45.4, 0), 0.9, 0.9, OLD_BRASS)
    m.limb((-10.0, 11.0, 0), (10.0, 11.0, 0), 1.0, 1.0, grain("wood", 0.06))
    m.box((-8.6, 5.4, 5.0), (3.0, 1.9, 1.9), Material("blue", shift=0.14), round=0.5)
    # Dois pulos por volta: vai para a direita, espera e volta.
    phase = (t * 2) % 1.0
    jump = min(1.0, phase / 0.34)
    way = 1 if t < 0.5 else -1
    rise = math.sin(math.pi * jump)
    feather = Material("gold", shift=0.26)
    with m.push((way * (-4.0 + 8.0 * jump), 17.0 + rise * 5.0, 0.6)):
        m.ball((0, 0, 0), (4.8, 4.6, 4.0), feather)
        m.ball((way * 2.2, 5.0, 0.4), (3.6, 3.4, 3.2), feather, blend=1)
        m.limb((way * 5.2, 4.6, 0.6), (way * 7.6, 4.2, 0.8), 1.3, 0.4, Material("orange", shift=0.06))
        m.ball((way * 3.0, 5.6, 3.2), 0.9, HOLLOW)
        m.limb((-way * 3.4, -0.8, -0.4), (-way * 9.0, -4.0, -0.8), 2.2, 1.2, Material("gold", shift=0.10), blend=1)
        m.limb((way * 0.6, 0.8, 3.6), (-way * 4.0, -1.2 + rise * 7.0, 4.2), 2.3, 1.1, Material("gold", shift=0.12))
    m.pop()
    return m


def steam_pump(t=0.0):
    """Bomba a vapor da mina: a caldeira de cobre, o pistão e a roda que gira."""
    m = Model()
    m.hole = 200.0
    copper = Material("orange", gloss=0.7, shift=-0.06)
    m.box((0, 2.6, 0), (35.0, 2.6, 11.0), DARK_IRON, round=0.8)
    # A caldeira em pé, com os rebites.
    m.cylinder((-17.0, 25.0, -1), 14.4, 19.0, copper, round=1.4)
    m.ball((-17.0, 44.0, -1), (14.2, 8.0, 14.0), copper)
    for y in (9.0, 30.0, 43.0):
        m.ring((-17.0, y, -1), 14.6, 1.4, Material("gold", shift=-0.10, gloss=0.5))
        for i in range(7):
            a = math.pi * (i + 0.5) / 7
            m.ball((-17.0 + math.cos(a) * 15.4, y, -1 + math.sin(a) * 15.4), 0.9, Material("gold", shift=0.12))
    m.cylinder((-17.0, 58.0, -1), 4.6, 10.0, DARK_IRON, top=4.2)
    m.cylinder((-17.0, 67.0, -1), 5.0, 2.0, IRON, top=7.0, round=0.6)
    # A porta da fornalha, com a brasa atrás da grade.
    m.box((-17.0, 18.0, 13.6), (7.0, 6.4, 1.6), DARK_IRON, round=1.4)
    pulse = 0.5 + 0.14 * math.sin(math.tau * t)
    m.box((-17.0, 18.0, 15.0), (4.8, 4.2, 0.8), Material("fire", glow=pulse), round=0.8)
    for x in (-20.0, -17.0, -14.0):
        m.limb((x, 13.8, 16.0), (x, 22.2, 16.0), 0.7, 0.7, DARK_IRON)
    # O manômetro.
    with m.push((-17.0, 36.6, 13.6), (90, 0, 0)):
        m.cylinder((0, 0, 0), 5.0, 1.6, GOLD, round=0.6)
        m.cylinder((0, 1.6, 0), 3.7, 0.5, Material("bone", shift=0.10))
    swing = 0.6 + 0.5 * math.sin(math.tau * t)
    m.limb((-17.0, 36.2, 15.8), (-17.0 + math.cos(swing + 0.8) * 2.8, 36.2 + math.sin(swing + 0.8) * 2.8, 15.8), 0.6, 0.5, RED)
    # O cano que leva o vapor ao cilindro, a biela e a roda.
    pipe = Material("orange", gloss=0.6, shift=-0.12)
    for a, b in (((-6.0, 50.0, -3), (2.0, 55.0, -3)), ((2.0, 55.0, -3), (8.0, 52.0, -3)), ((8.0, 52.0, -3), (8.0, 40.0, -3))):
        m.limb(a, b, 2.7, 2.7, pipe, blend=1)
    m.cylinder((8.0, 40.4, -3), 3.8, 1.4, GOLD, round=0.5)
    spin = math.tau * t
    with m.push((19.0, 24.0, 2.0), (90 - 4, 0, 0)):
        m.ring((0, 0, 0), 17.0, 2.7, Material("red", shift=-0.04))
        m.ring((0, 1.4, 0), 17.0, 1.7, Material("red", shift=0.10))
        for i in range(6):
            a = spin + math.tau * i / 6
            m.limb((0, 0.6, 0), (math.cos(a) * 16.0, 0.6, math.sin(a) * 16.0), 1.7, 1.3, IRON)
        m.cylinder((0, 1.6, 0), 4.2, 2.6, IRON, round=0.6)
        m.cylinder((0, 4.0, 0), 2.2, 1.0, GOLD, round=0.4)
        crank = (math.cos(spin) * 8.4, 4.2, math.sin(spin) * 8.4)
        m.ball(crank, 2.2, GOLD)
    pin = (19.0 + math.cos(spin) * 8.4, 24.0 - math.sin(spin) * 8.4, 7.0)
    slide = pin[1] + math.sqrt(max(0.0, 24.0**2 - (pin[0] - 19.0) ** 2))
    m.limb(pin, (19.0, slide, 6.0), 1.5, 1.4, STEEL)
    for side in (-1, 1):
        m.limb((19.0 + side * 13.4, 4.0, -7), (19.0 + side * 5.0, 58.0, -2), 2.3, 2.0, DARK_IRON)
    m.box((19.0, 48.4, 0), (9.0, 1.7, 3.4), IRON, round=0.6)
    m.cylinder((19.0, 56.0, 2), 5.4, 8.4, IRON, round=0.8)
    m.cylinder((19.0, 64.6, 2), 6.4, 1.6, GOLD, round=0.5)
    m.limb((19.0, slide, 6.0), (19.0, 50.0, 4.0), 1.3, 1.3, STEEL)
    m.limb((8.0, 44.0, -3), (14.0, 56.0, 0), 2.2, 2.2, pipe, blend=1)
    return m


# --------------------------------------------------------- castelo final


def war_table():
    """Mesa de guerra: o mapa aberto, as peças dos dois lados e o punhal no meio."""
    m = Model()
    for side in (-1, 1):
        for z in (-9, 9):
            m.cylinder((side * 28.0, 12.0, z), 3.4, 12.0, grain("wood", -0.16), top=3.0)
            m.ball((side * 28.0, 3.0, z), (4.2, 3.0, 4.2), GOLD)
    m.box((0, 11.0, 0), (26.0, 1.7, 1.9), DARK_WOOD, round=0.5)
    m.push((0, 27.0, 0), (17, 0, 0))
    m.box((0, 0, 0), (36.0, 2.4, 19.0), grain("wood", -0.10, axis=0), round=0.8)
    m.box((0, -1.0, 19.0), (36.2, 2.0, 1.0), Material("gold", shift=-0.12), round=0.5)

    def terrain(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        sea = np.sin(x * 0.17 + 0.8) + np.sin(z * 0.30 + x * 0.09) > 0.95
        shore = np.abs(np.sin(x * 0.17 + 0.8) + np.sin(z * 0.30 + x * 0.09) - 0.95) < 0.12
        road = (np.abs(z - np.sin(x * 0.2) * 3.4 + 1.0) < 0.6) & (np.sin(x * 1.8) > -0.2) & ~sea
        edge = (np.abs(x) > 27.6) | (np.abs(z) > 13.6)
        return {"teal": sea & ~edge, "red": road & ~edge}, np.where(edge, 0.10, np.where(shore, -0.26, 0.0)).astype(np.float32)

    m.box((0, 2.8, 0), (29.0, 0.8, 15.0), Material("paper", shift=0.10, paint=terrain), rot=(0, 3, 0), round=0.3)
    m.pop()
    m.push((0, 29.6, 0), (17, 0, 0))

    def piece(x, z, ramp, ears):
        body = Material(ramp, gloss=0.4, shift=0.04)
        with m.push((x, 1.0, z), (-17, 0, 0)):
            m.cylinder((0, 1.0, 0), 3.7, 1.0, body, round=0.4)
            m.cylinder((0, 5.6, 0), 2.6, 4.0, body, top=1.7)
            m.ball((0, 11.4, 0), 3.1, body)
            for side in (-1, 1):
                if ears == "cat":
                    m.limb((side * 1.8, 13.0, 0), (side * 2.7, 16.6, 0), 1.4, 0.4, body)
                else:
                    m.limb((side * 2.4, 13.0, 0), (side * 4.4, 9.8, 0.6), 1.4, 1.1, body)

    for x, z in ((-20, -6), (-13, 3), (-22, 8)):
        piece(x, z, "red", "cat")
    for x, z in ((20, -7), (14, 4), (24, 6)):
        piece(x, z, "bone", "dog")
    # O punhal cravado no castelo do meio.
    with m.push((1.0, 1.0, -1.0), (-17, 0, -12)):
        m.limb((0, 0, 0), (0, 12.0, 0), 0.7, 1.9, STEEL)
        m.box((0, 13.0, 0), (4.6, 1.1, 1.3), GOLD, round=0.5)
        m.limb((0, 14.0, 0), (0, 19.0, 0), 1.5, 1.4, Material("red", shift=-0.10))
        m.ball((0, 20.6, 0), 2.0, GOLD)
    m.pop()
    return m


def cat_king():
    """O rei dos gatos em pedra preta, de coroa, capa e espada."""
    m = Model()
    stone = aged("keep_floor", 0.20, seed=1.1)
    base = plinth(m, 19.4, aged("keep_wall", 0.0, seed=2.0), 11.0, Material("gold", shift=-0.16))
    m.push((0, base, 0))
    cape = Material("red", shift=-0.10, paint=lambda p, _m, _i: ({}, np.where(np.sin(p[:, 0] * 0.9) > 0.55, -0.14, 0.0).astype(np.float32)))
    m.cylinder((0, 17.0, -5), 15.4, 17.0, cape, top=9.4, round=1.0)
    for side in (-1, 1):
        m.limb((side * 5.0, 3.0, 2), (side * 4.4, 17.0, 1), 3.9, 4.2, stone, blend=1)
        m.ball((side * 5.4, 1.9, 5.4), (4.2, 2.3, 5.2), stone, blend=1)
    m.ball((0, 22.6, 0.6), (9.0, 10.4, 6.6), stone, blend=2)
    m.box((0, 16.4, 1.4), (8.4, 1.7, 6.2), Material("gold", shift=-0.04), round=0.7)
    m.ring((0, 32.0, 0.4), 8.4, 2.9, Material("bone", shift=0.04), rot=(12, 0, 0))
    # As duas mãos no punho da espada, de ponta no chão.
    for side in (-1, 1):
        m.limb((side * 10.0, 28.0, 1.0), (side * 11.0, 20.0, 7.0), 3.4, 2.9, stone, blend=1)
        m.limb((side * 11.0, 20.0, 7.0), (side * 2.0, 21.6, 11.4), 2.9, 2.6, stone, blend=1)
    m.box((0, 8.6, 12.4), (1.9, 9.0, 0.9), STEEL, round=0.5)
    m.box((0, 18.2, 12.4), (6.0, 1.3, 1.4), GOLD, round=0.6)
    m.limb((0, 19.0, 12.4), (0, 25.4, 12.0), 1.6, 1.5, RED)
    m.ball((0, 27.0, 12.0), 2.2, GOLD)
    with m.push((0, 40.6, 2.0)):
        m.ball((0, 0, 0), (10.4, 8.4, 8.4), stone, blend=2)
        m.ball((0, -3.0, 6.8), (4.8, 3.4, 3.8), stone, blend=2)
        m.ball((0, -1.4, 10.4), (1.6, 1.2, 1.0), HOLLOW)
        for side in (-1, 1):
            m.limb((side * 7.4, 3.4, -1), (side * 13.0, 14.4, -2), 4.4, 0.9, stone, blend=2)
            m.stamp((side * 4.6, 1.0, 7.4), ["rr", "rr"], {"r": palette.RAMPS["red"][3]}, (side * 0.3, 0, 1), depth=7)
        m.cylinder((0, 8.6, -0.6), 5.8, 2.4, GOLD, round=0.5)
        for i in range(8):
            a = math.tau * i / 8
            m.limb((math.cos(a) * 5.6, 10.4, -0.6 + math.sin(a) * 5.6), (math.cos(a) * 6.8, 16.8, -0.6 + math.sin(a) * 6.8), 1.7, 0.7, GOLD)
        m.ball((0, 8.8, 5.4), 1.7, Material("red", gloss=0.9, shift=0.08))
    m.pop()
    return m
