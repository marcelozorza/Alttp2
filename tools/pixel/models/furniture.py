"""Peças grandes que ficam em pé, encostadas na parede do norte: estátuas,
móveis e máquinas. Todas têm a altura do Giorgino ou mais, para ele parecer
estar num lugar feito para gente (e bicho) do tamanho dele."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .props import BONE, DARK_IRON, DARK_WOOD, GOLD, IRON, RED, ROPE, SACK, SNOW, STEEL, grain, rock, tuft

COAL = Material("nose", shift=-0.18, contrast=0.6)
HOLLOW = Material("nose", shift=-0.42, contrast=0.1)


def _aged(ramp, shift=0.0, moss=None, height=0.0, seed=0.0):
    """Pedra lascada. moss cobre de verde o que está abaixo de height."""

    def paint(_local, model, _part):
        x, y, z = model.T
        chip = np.sin(x * 0.61 + seed) * np.sin(y * 0.53 + z * 0.4 + seed * 1.7) + 0.4 * np.sin(x * 1.7 + y * 1.3)
        names = {}
        if moss:
            creep = np.sin(x * 0.34 + seed) * 3.4 + np.sin(x * 0.9 + z * 0.5) * 2.0
            names[moss] = y + creep < height
        return names, np.where(chip > 0.92, -0.14, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def _plinth(m, half, material, height=11.0, trim=None):
    """Pedestal de dois degraus. Devolve a altura do topo."""
    m.box((0, height * 0.42, 0), (half, height * 0.42, half * 0.68), material, round=0.9)
    m.box((0, height * 0.84 + 1.4, 0), (half - 2.0, 1.8, half * 0.68 - 1.6), trim or material, round=0.8)
    return height * 0.84 + 3.2


# ------------------------------------------------------------- estátuas


def stone_hound():
    """Cão de guarda sentado, de pedra: uma orelha em pé e a outra dobrada."""
    m = Model()
    stone = _aged("stone_wall", 0.10, "leaf_dry", 0.0, 0.4)
    base = _plinth(m, 17.5, _aged("stone_wall", -0.02, "green", 4.0, 1.1))
    m.push((0, base, 0))
    for side in (-1, 1):
        m.ball((side * 8.2, 7.0, -1.0), (6.6, 7.6, 8.4), stone, blend=2)
        m.ball((side * 11.4, 2.0, 7.4), (4.2, 2.4, 5.6), stone, blend=1)
    m.limb((0, 9.0, -2.0), (0, 24.0, 1.4), 9.4, 7.8, stone, blend=4)
    m.ball((0, 20.0, 4.6), (8.4, 9.6, 6.4), stone, blend=4)
    for side in (-1, 1):
        m.limb((side * 5.0, 17.0, 6.8), (side * 4.8, 2.4, 9.2), 3.6, 3.0, stone, blend=1)
        m.ball((side * 4.8, 2.0, 11.2), (3.8, 2.4, 4.6), stone, blend=1)
    m.limb((0, 25.0, 1.6), (0, 33.0, 3.0), 7.4, 7.0, stone, blend=3)
    m.ring((0, 29.6, 2.6), 8.0, 1.7, GOLD, rot=(10, 0, 0))
    m.ball((0, 25.2, 10.6), 2.6, GOLD)
    with m.push((0, 40.0, 4.0)):
        m.ball((0, 0, 0), (11.6, 10.0, 9.8), stone, blend=2)
        m.ball((0, -3.4, 8.6), (6.2, 5.0, 6.4), stone, blend=3)
        m.ball((0, -1.4, 14.4), (2.6, 2.0, 1.6), Material("stone_wall", shift=-0.26))
        m.limb((6.8, 7.4, -1.0), (10.4, 18.6, -2.6), 4.4, 1.8, stone, blend=2)
        m.limb((-7.0, 7.6, -0.6), (-12.4, 10.2, 1.4), 4.2, 3.6, stone, blend=2)
        m.limb((-12.4, 10.2, 1.4), (-15.2, 2.4, 4.0), 3.6, 2.4, stone, blend=2)
        for side in (-1, 1):
            m.stamp((side * 4.8, 1.8, 8.8), ["kkkk", ".kk."], {"k": palette.RAMPS["stone_wall"][0]}, (side * 0.3, 0, 1), depth=7)
    m.pop()
    return m


def cat_idol():
    """Cabeça de gato gigante, meio enterrada, com musgo e a orelha quebrada."""
    m = Model()
    stone = _aged("moss_floor", 0.06, "green", 3.0, 0.7)
    dark = Material("moss_wall", shift=-0.24)
    m.ball((0, 23, -1), (28.4, 24.6, 14), stone)
    m.box((0, 9, -1), (22.0, 9, 11), stone, round=5, blend=5)
    for side in (-1, 1):
        m.ball((side * 15.4, 17.6, 6.4), (11.4, 10.0, 8.4), stone, blend=4)
        m.ball((side * 5.2, 14.6, 12.6), (6.8, 5.0, 4.8), stone, blend=2)
        m.ball((side * 11.4, 28.4, 9.4), (7.6, 5.0, 4.4), stone, blend=2)
    # A orelha inteira: um leque da base larga até a ponta.
    for x in (5.4, 10.4, 15.4, 20.4, 24.0):
        m.limb((x, 38.0, -1), (20.6, 60.0, -2), 4.4, 1.5, stone, blend=1)
    for x in (12.6, 16.6, 20.4):
        m.limb((x, 41.0, 3.0), (19.6, 53.0, 0.4), 2.6, 0.9, dark)
    m.box((-15.8, 41.4, -1), (9.4, 6.0, 4.6), stone, rot=(0, 0, 14), round=1.4, blend=2)
    ink = {"k": palette.RAMPS["moss_wall"][0], "d": palette.RAMPS["moss_wall"][2]}
    m.stamp((-11.4, 26.6, 13.4), ["k........", "kk.....kk", ".kkk.kkk.", "...kkk..."], ink, (-0.3, 0, 1), depth=8)
    m.stamp((11.4, 26.6, 13.4), ["........k", "kk.....kk", ".kkk.kkk.", "...kkk..."], ink, (0.3, 0, 1), depth=8)
    m.stamp((0, 16.6, 17.4), [".kkkkkkk.", "..kkkkk..", "...kkk...", "....k....", "....k....", "k..kkk..k", ".kkk.kkk."], ink, depth=9)
    m.stamp((0, 38.0, 12.4), ["d...d...d", "d...d...d", "dd..d..dd", ".d..d..d.", ".d..d..d.", "....d...."], ink, (0, 0.3, 1), depth=9)
    for side, rows in ((-1, ["dddd....", "....dddd", "........", "dddddddd"]), (1, ["....dddd", "dddd....", "........", "dddddddd"])):
        m.stamp((side * 19.4, 17.0, 14.0), rows, ink, (side * 0.5, 0, 1), depth=9)
    rock(m, (-24, 0, 11), 5.4, stone, 31)
    rock(m, (23, 0, 12), 4.4, stone, 33)
    _ivy(m, ((-22, 41, 14), (-9, 48, 6), (22, 39, 10)), 10.4)
    for x, y, r in ((-14, 46.4, 5.4), (-6, 47.8, 6.4), (2, 47.4, 5.0), (-19, 42.4, 4.0)):
        m.ball((x, y, 1), (r, 2.6, 6.8), Material("green", shift=-0.20), blend=1)
    tuft(m, (-15, 0, 15), 9, 6, 3)
    tuft(m, (14, 0, 16), 7, 5, 5)
    return m


def _ivy(m, vines, z):
    """Hera que desce: [x, altura de onde sai, quanto desce]."""
    tones = [Material("green", shift=shift) for shift in (-0.24, -0.12, 0.0)]
    for x, top, drop in vines:
        for i in range(int(drop / 2.6)):
            sway = math.sin(i * 1.1 + x) * 1.5
            size = 2.3 - 1.1 * i * 2.6 / drop
            m.ball((x + sway, top - i * 2.6, z - abs(x) * 0.10 + i * 0.2), (size, size * 0.8, 1.4), tones[(i * 2 + int(abs(x))) % 3])


def broken_column():
    """Coluna quebrada das ruínas, com hera e o capitel caído ao pé."""
    m = Model()
    stone = _aged("moss_floor", 0.06, "green", 4.0, 2.1)

    def flutes(local, _model, _part):
        groove = np.cos(np.arctan2(local[:, 2], local[:, 0]) * 14) < -0.1
        return {}, np.where(groove, -0.17, 0.0).astype(np.float32)

    shaft = Material("moss_floor", shift=0.12, paint=flutes)
    m.box((-5, 4, 0), (17, 4, 11), stone, round=1.0)
    m.cylinder((-5, 10.2, 0), 14.0, 2.4, stone, round=1.2)
    m.cylinder((-5, 31.0, 0), 11.8, 19.0, shaft, top=11.2)
    # O alto partido em lascas de alturas diferentes.
    for x, top, lean in ((-13.0, 53.0, 5), (-7.4, 60.0, 3), (-1.6, 55.0, -4), (3.6, 50.4, -6)):
        m.box((x, top - 6, -0.6), (3.4, 6.4, 8.4), Material("moss_floor", shift=0.10), rot=(0, 0, lean), round=0.9)
    m.box((20.4, 5.4, 8.0), (8.4, 5.0, 7.0), stone, rot=(0, 20, 14), round=1.0)
    m.ball((14.6, 6.0, 12.0), (4.4, 4.4, 2.6), shaft)
    _ivy(m, ((-14.0, 47, 32), (-3.0, 50, 17)), 13.0)
    tuft(m, (-20, 0, 12), 8, 6, 9)
    return m


def column():
    """Coluna de mármore da torre no céu."""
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


def snow_hound():
    """Boneco de neve com orelhas de cachorro e cachecol."""
    m = Model()
    m.ball((0, 0.6, 1), (22.6, 4.6, 15.4), SNOW)
    m.ball((0, 13.4, 0), (17.0, 14.4, 14.6), SNOW, blend=3)
    m.ball((0, 32.0, 0), (12.8, 11.6, 11.4), SNOW, blend=2)
    with m.push((0, 48.8, 1.0)):
        m.ball((0, 0, 0), (12.4, 10.8, 10.8), SNOW)
        m.ball((0, -3.6, 9.0), (6.8, 5.0, 5.4), SNOW, blend=3)
        m.ball((0, -1.6, 14.4), (2.8, 2.2, 1.8), COAL)
        m.limb((7.2, 8.0, -1.0), (10.8, 19.0, -2.4), 4.2, 2.0, SNOW, blend=2)
        m.limb((-7.4, 8.4, -0.6), (-13.2, 11.0, 1.6), 4.0, 3.6, SNOW, blend=2)
        m.limb((-13.2, 11.0, 1.6), (-16.2, 3.4, 4.2), 3.6, 2.6, SNOW, blend=2)
        for side in (-1, 1):
            m.ball((side * 5.0, 2.0, 9.4), (1.9, 2.3, 1.8), COAL)
    m.ring((0, 40.6, 1.0), 10.4, 3.0, RED, rot=(5, 0, 0))
    m.limb((5.6, 39.6, 10.8), (8.6, 25.0, 12.6), 3.2, 3.0, RED)
    m.box((8.7, 24.0, 12.8), (3.4, 1.2, 1.8), Material("gold", shift=0.1), round=0.4)
    for y, z in ((33.4, 11.4), (26.4, 11.8)):
        m.ball((-1.0, y, z), 1.6, COAL)
    twig = Material("brown", shift=-0.12)
    for side, rise in ((-1, 9), (1, 3)):
        elbow = (side * 21.0, 33.0 + rise * 0.6, 5.0)
        m.limb((side * 11.4, 33.0, 3.0), elbow, 1.6, 1.3, twig)
        m.limb(elbow, (side * 26.0, 34.0 + rise * 1.4, 6.0), 1.2, 0.8, twig)
        m.limb(elbow, (side * 25.4, 30.0 + rise * 0.8, 7.0), 1.1, 0.7, twig)
    return m


def armor():
    """Armadura de guarda do castelo final, com a alabarda na mão."""
    m = Model()
    base = _plinth(m, 14.4, _aged("keep_wall", 0.02), 8.0, Material("gold", shift=-0.16))
    m.push((0, base, 0), scale=1.04)
    for x in (-4.6, 4.6):
        m.limb((x, 3.4, 0), (x, 17, 0), 3.4, 3.9, STEEL)
        m.ball((x, 10.6, 2.4), (3.2, 2.8, 2.4), STEEL)
        m.ball((x, 2.2, 2.4), (3.9, 2.4, 5.4), STEEL)
    m.box((0, 17.4, 0), (8.4, 2.6, 6.4), STEEL, round=1.6)
    m.box((0, 20.0, 0), (7.6, 1.4, 6.0), GOLD, round=0.8)
    m.ball((0, 27.6, 0), (9.0, 9.0, 6.8), STEEL)
    m.limb((0, 34.0, 6.0), (0, 23.0, 6.8), 0.9, 0.9, GOLD)
    for x in (-1, 1):
        m.ball((x * 10.4, 32.6, 0), (5.2, 4.4, 5.0), STEEL)
        m.ring((x * 10.4, 30.6, 0), 4.4, 0.9, GOLD)
    m.limb((-10.8, 29.6, 0), (-12.6, 21.6, 5.4), 3.0, 2.7, STEEL)
    m.limb((-12.6, 21.6, 5.4), (-13.6, 26.4, 9.4), 2.6, 2.6, STEEL)
    m.limb((10.8, 29.6, 0), (12.4, 20.0, 3.6), 3.0, 2.7, STEEL)
    m.limb((12.4, 20.0, 3.6), (7.6, 17.4, 7.6), 2.6, 2.6, STEEL)
    with m.push((0, 42.0, 0.6)):
        m.ball((0, 0, 0), (7.2, 8.0, 7.2), STEEL)
        m.box((0, 0.6, 6.4), (5.6, 1.0, 1.4), HOLLOW, round=0.4)
        m.limb((0, 7.0, 3.0), (0, -6.0, 7.2), 0.9, 0.9, GOLD)
        m.limb((0, 7.0, -0.6), (0, 11.6, -4.0), 1.8, 3.2, RED)
        m.limb((0, 11.6, -4.0), (2.0, 7.0, -10.0), 3.4, 2.0, RED, blend=2)
    # A alabarda passa da altura do elmo.
    m.limb((-13.8, 0, 10.0), (-13.8, 55, 8.0), 1.2, 1.2, grain("wood", -0.06))
    m.limb((-13.8, 54, 8.0), (-13.8, 63.6, 7.8), 1.8, 0.4, STEEL)
    m.box((-17.4, 50.6, 8.4), (3.6, 4.4, 0.8), STEEL, round=0.6)
    m.limb((-12.4, 50.6, 8.4), (-8.6, 49.4, 8.6), 1.4, 0.5, STEEL)
    m.ring((-13.8, 45.6, 8.4), 1.6, 0.8, GOLD)
    m.pop()
    return m


# --------------------------------------------------------------- móveis

BOOKS = ("red", "teal", "purple", "gold", "blue", "green", "brown", "magenta")


def _book(m, x, floor, half, height, ramp, band):
    """Livro em pé. band é a altura da nervura de ouro na lombada, de -1 a 1, ou
    nada."""

    def paint(local, _model, _part):
        gold = np.zeros(len(local), bool)
        if band is not None:
            gold = (np.abs(local[:, 1] - height * band) < 0.8) & (local[:, 2] > 0)
        return {"gold": gold}, np.where(gold, 0.18, 0.0).astype(np.float32)

    cover = Material(ramp, shift=-0.07, paint=paint)
    m.box((x, floor + height, 0.6), (half, height, 6.6), cover, round=0.7)


def bookcase():
    """Estante de três prateleiras, com livros, um crânio e uma vela."""
    m = Model()
    wood, edge = grain("wood", -0.12), grain("wood", -0.02, axis=0)
    m.box((0, 32, -7), (30, 32, 1.2), Material("wood", shift=-0.34, contrast=0.5))
    for side in (-1, 1):
        m.box((side * 30.4, 32, 0), (2.6, 32, 8.4), wood, round=0.6)
        m.box((side * 30.4, 61, 8.6), (3.0, 2.6, 1.2), GOLD, round=0.6)
    m.box((0, 3.4, 0), (33, 3.4, 9.4), edge, round=0.8)
    m.box((0, 66.4, 1.6), (34.2, 2.6, 8.6), grain("wood", -0.28, axis=0), round=1.0)
    m.box((0, 63.2, 9.2), (31, 0.8, 1.0), GOLD, round=0.4)
    draw = np.random.default_rng(7)
    for row, floor in enumerate((6.8, 26.2, 45.6)):
        m.box((0, floor + 17.6, 0), (29, 1.4, 8.2), edge, round=0.5)
        x = -27.0
        while x < 26.0:
            gap = {1: (6.0, 17.0), 2: (-22.0, -11.0)}.get(row)
            if gap and gap[0] <= x < gap[1]:
                x = gap[1]
                continue
            half = float(draw.choice([1.7, 2.1, 2.6]))
            ramp = BOOKS[int(draw.integers(len(BOOKS)))]
            band = draw.choice([-0.55, 0.45, 0.6]) if draw.random() < 0.55 else None
            _book(m, x + half, floor, half, float(draw.uniform(5.0, 7.4)), ramp, band)
            x += half * 2 + 0.3
    with m.push((11.6, 26.2, 2.4), scale=0.95):
        m.ball((0, 6.4, 0), (5.4, 5.0, 5.0), BONE)
        m.ball((0, 2.8, 2.6), (3.6, 2.8, 3.6), BONE, blend=1.5)
        for side in (-1, 1):
            m.stamp((side * 2.2, 5.8, 4.8), ["kk", "kk"], {"k": "#120d18"}, (side * 0.2, 0, 1), depth=6)
    m.cylinder((-16.4, 46.8, 3.0), 4.0, 1.2, GOLD, round=0.4)
    m.cylinder((-16.4, 52.0, 3.0), 2.4, 4.4, Material("bone", shift=0.12), round=0.6)
    return m


def clock(swing=0.0):
    """Relógio de coluna. swing, de -1 a 1, leva o pêndulo de um lado ao outro."""
    m = Model()
    wood, dark = grain("wood", -0.12), Material("wood", shift=-0.34, contrast=0.5)
    m.box((0, 3.4, 0), (15.4, 3.4, 9), wood, round=0.8)
    m.box((0, 8.0, 0), (13.4, 1.4, 8), GOLD, round=0.6)
    m.box((0, 24, -2), (11.4, 16, 5.4), dark)
    for side in (-1, 1):
        m.box((side * 10.6, 24, 0), (2.6, 16, 6.6), wood, round=0.6)
    m.box((0, 11.2, 0), (11.4, 2.2, 6.6), wood, round=0.6)
    m.box((0, 53, 0), (15.4, 13.4, 8.4), wood, round=1.2)
    m.box((0, 40.4, 0), (14.6, 1.3, 8.4), GOLD, round=0.6)
    m.ball((0, 65.8, 0), (10.6, 4.2, 6.4), wood)
    m.ball((0, 70.0, 0), 2.2, GOLD)
    with m.push((0, 53.2, 8.4), (90, 0, 0)):
        m.cylinder((0, 0, 0), 11.2, 1.0, GOLD, round=0.6)
        m.cylinder((0, 1.0, 0), 9.2, 0.8, Material("bone", shift=0.10, contrast=0.6))
    m.limb((0, 53.2, 10.4), (0, 59.0, 10.6), 0.9, 0.7, HOLLOW)
    m.limb((0, 53.2, 10.4), (4.4, 51.2, 10.8), 0.9, 0.7, HOLLOW)
    with m.push((0, 39, 5.0), (0, 0, swing * 12)):
        m.limb((0, 0, 0), (0, -17, 0), 0.8, 0.8, GOLD)
        m.ball((0, -19, 0.6), (4.0, 4.0, 1.6), GOLD)
    return m


def fish_rack():
    """Varal de peixes congelados: os gatos da caverna também jantam."""
    m = Model()
    post = grain("wood", -0.06)
    for side in (-1, 1):
        m.limb((side * 25, 0, 6), (side * 21, 52, 0), 2.3, 2.0, post)
        m.limb((side * 19, 0, -6), (side * 22, 52, 0), 2.1, 1.9, post)
        m.ball((side * 25, 0.8, 5), (8.0, 3.0, 6.0), SNOW)
        m.ball((side * 21.4, 54, 0), (3.6, 1.8, 3.0), SNOW)
    m.limb((-26, 50, 0), (26, 50, 0), 2.0, 2.0, grain("wood", -0.02, axis=1))
    for x, half in ((-8, 9), (9, 7)):
        m.ball((x, 52.2, 0), (half, 1.5, 2.6), SNOW)
    for i, (x, size) in enumerate(((-13.6, 1.0), (-4.4, 1.16), (5.2, 0.96), (14.0, 1.08))):
        scales = Material("orange" if i % 2 else "teal", gloss=0.5, shift=0.02)
        with m.push((x, 49, 2.6), (0, 0, math.sin(i * 2.2) * 4), size):
            m.limb((0, 0, 0), (0, -5, 0), 0.7, 0.7, ROPE)
            for side in (-1, 1):
                m.limb((0, -9.4, 0), (side * 3.4, -5.4, 0), 1.7, 1.0, scales)
            m.ball((0, -17.6, 0), (3.9, 9.4, 2.6), scales)
            m.ball((0, -16.6, 1.2), (2.4, 6.6, 1.8), Material("frost", shift=0.24))
            m.ball((0, -25.0, 0.4), (3.0, 3.4, 2.4), scales)
            m.stamp((1.0, -24.4, 2.8), ["wk"], {"w": "#ffffff", "k": "#120d18"}, depth=6)
    return m


def dog_house(color="red"):
    """Casinha de tábuas, com telhado de telhas e um osso na placa."""
    m = Model()
    m.push(scale=0.96)
    planks = grain("wood", 0.0, scale=0.62)
    m.box((0, 1.8, 0), (27.4, 1.8, 16), DARK_WOOD, round=0.6)
    m.box((0, 19.6, 0), (24.4, 18.0, 14), planks, round=0.5)
    m.box((0, 36.6, 12.4), (17.4, 17.4, 1.5), planks, rot=(0, 0, 45), round=0.5)

    def shingles(local, _model, _part):
        row = np.floor((local[:, 0] + 40) / 5.4)
        seam = (local[:, 0] + 40) % 5.4 < 1.2
        seam |= (local[:, 2] + row * 3.1 + 40) % 7.0 < 0.9
        return {}, np.where(seam, -0.20, 0.0).astype(np.float32)

    roof = Material(color, shift=-0.02, paint=shingles)
    for side in (-1, 1):
        m.box((side * 15.6, 47.4, 0), (22.6, 2.6, 18.4), roof, rot=(0, 0, -side * 43), round=0.8)
        m.box((side * 15.6, 45.6, 18.6), (22.4, 1.7, 1.2), grain("wood", 0.08, axis=0), rot=(0, 0, -side * 43), round=0.5)
    m.limb((0, 63.4, -18), (0, 63.4, 19), 2.8, 2.8, Material(color, shift=-0.14))
    # A porta em arco, escura por dentro, com o batente de tábua clara.
    m.box((0, 10.6, 14.0), (10.6, 8.4, 0.9), HOLLOW)
    with m.push((0, 19.0, 14.0), (90, 0, 0)):
        m.cylinder((0, 0, 0), 10.6, 0.9, HOLLOW)
    trim = Material("wood", shift=0.12)
    for side in (-1, 1):
        m.limb((side * 11.4, 3.6, 15), (side * 11.4, 19.0, 15), 1.7, 1.7, trim)
    for i in range(8):
        a, b = math.pi * i / 8, math.pi * (i + 1) / 8
        m.limb((math.cos(a) * 11.4, 19 + math.sin(a) * 11.4, 15), (math.cos(b) * 11.4, 19 + math.sin(b) * 11.4, 15), 1.7, 1.7, trim)
    m.box((0, 40.4, 15.4), (9.0, 2.0, 1.4), BONE, round=1.2)
    for x in (-8.8, 8.8):
        for y in (38.4, 42.4):
            m.ball((x, y, 15.4), (2.8, 2.6, 1.8), BONE)
    m.pop()
    return m


def flour_stack():
    """Três sacos de farinha empilhados."""
    m = Model()
    for x, y, z, size, turn in ((-13.4, 0, 0, 1.32, 4), (13.6, 0, 1, 1.26, -6), (0.6, 20.0, -2, 1.2, 9)):
        with m.push((x, y, z), (0, 0, turn), size):
            m.ball((0, 9, 0), (10.2, 9.6, 7.8), SACK)
            m.ball((0, 4, 0), (10.8, 5.4, 8.2), SACK, blend=4)
            m.limb((0, 16.4, 0), (0, 21.6, 0), 3.0, 5.0, SACK, blend=2)
            m.ring((0, 17.8, 0), 3.4, 1.2, ROPE)
            m.stamp((0, 8, 7.4), ["...w...", ".w.w.w.", "..www..", "w.....w", "..www..", "...w...", "...w..."], {"w": "#80431f"}, depth=6)
    return m


def millstones():
    """Duas mós encostadas uma na outra, com os sulcos à vista."""
    m = Model()

    def grooves(local, _model, _part):
        a = np.arctan2(local[:, 2], local[:, 0])
        r = np.hypot(local[:, 0], local[:, 2])
        cut = (np.cos(a * 12 + r * 0.10) > 0.80) & (r > 6.0) & (r < 19.0)
        ring = np.abs(r - 20.0) < 0.8
        return {}, np.where((cut | ring) & (local[:, 1] > 0), -0.20, 0.0).astype(np.float32)

    stone = Material("slate", shift=0.14, paint=grooves)
    for x, z, size, lean in ((12.0, -5.0, 1.0, 5), (-10.0, 5.0, 0.88, -7)):
        with m.push((x, 22.6 * size, z), (90 - 12, 0, 0), size), m.push(rot=(0, lean * 3, 0)):
            m.cylinder((0, 0, 0), 22.6, 4.4, stone, round=1.4)
            m.box((0, 2.6, 0), (4.0, 2.6, 4.0), HOLLOW, round=0.6)
            m.ring((0, 0, 0), 22.4, 1.1, IRON)
    return m


def armillary():
    """Esfera de aros de ouro num pé de mármore, com o mundo no meio."""
    m = Model()
    marble = Material("sky_wall", shift=0.18)
    m.box((0, 2.6, 0), (13, 2.6, 9.6), marble, round=0.8)
    m.cylinder((0, 7.0, 0), 9.4, 2.0, GOLD, round=0.8)
    m.cylinder((0, 17.0, 0), 5.4, 8.6, marble, top=4.2)
    m.cylinder((0, 26.4, 0), 4.6, 1.4, GOLD, top=8.0, round=0.6)
    m.push((0, 48.0, 0))
    for side in (-1, 1):
        for i in range(6):
            a, b = math.radians(-90 + side * i * 15), math.radians(-90 + side * (i + 1) * 15)
            m.limb((math.cos(a) * 20.4, math.sin(a) * 20.4, 0), (math.cos(b) * 20.4, math.sin(b) * 20.4, 0), 1.5, 1.4, GOLD)
    m.ball((0, 0, 0), 6.6, Material("blue", gloss=0.8, shift=0.12))
    m.ball((-2.2, 2.0, 4.2), (3.4, 2.4, 2.8), Material("green", shift=0.14))
    m.ring((0, 0, 0), 17.4, 1.5, GOLD, rot=(8, 0, 0))
    m.ring((0, 0, 0), 15.4, 1.3, STEEL, rot=(90, 0, 24))
    m.ring((0, 0, 0), 13.4, 1.3, GOLD, rot=(64, 0, -38))
    m.limb((-11.0, -16.0, 0), (11.0, 16.0, 0), 1.0, 1.0, STEEL)
    m.ball((12.6, 18.4, 0), 2.6, GOLD)
    m.ball((-12.0, -17.4, 0), 2.0, GOLD)
    m.pop()
    return m


def tool_rack():
    """Ferramentas de mineiro encostadas na pedra, com um caixote de minério."""
    m = Model()
    handle = grain("wood", 0.04)
    with m.push((-19, 0, -3), (-9, 0, 5)):
        m.limb((0, 0, 0), (0, 52, 0), 1.9, 1.7, handle)
        m.limb((0, 50, 0), (-13, 44.6, 1), 2.8, 1.0, IRON)
        m.limb((0, 50, 0), (13, 44.6, 1), 2.8, 1.0, IRON)
        m.box((0, 50, 0), (3.2, 3.0, 2.8), DARK_IRON, round=0.8)
    with m.push((0, 0, 1), (-9, 0, -7)):
        m.limb((0, 14, 0), (0, 54, 0), 1.7, 1.6, handle)
        m.limb((-4.4, 55, 0), (4.4, 55, 0), 1.6, 1.6, handle)
        m.box((0, 9.4, 0.6), (6.2, 8.0, 1.2), STEEL, round=1.2)
        m.ball((0, 2.4, 0.6), (6.0, 3.4, 1.3), STEEL, blend=1)
    side = grain("wood", -0.06, axis=0)
    m.box((18.4, 10.4, 4), (13.4, 9.4, 9.4), side, round=0.8)
    for y in (3.6, 17.6):
        m.box((18.4, y, 4), (14.2, 1.5, 10.2), IRON, round=0.5)
    stone = Material("mine_wall", shift=0.12)
    for i, (x, z) in enumerate(((10, 2), (18, -1), (26, 3), (14, 8), (23, 9))):
        rock(m, (x, 17.4, z), 5.2, GOLD if i % 2 == 0 else stone, 40 + i)
    return m


def weapon_rack():
    """Cavalete do castelo final com espada, machado e lança."""
    m = Model()
    frame = grain("wood", -0.14, axis=0)
    for side in (-1, 1):
        m.box((side * 27, 25, 0), (2.8, 25, 5), grain("wood", -0.14), round=0.8)
        m.box((side * 27, 2.2, 2), (4.6, 2.2, 9), frame, round=0.8)
        m.ball((side * 27, 52, 0), 3.4, GOLD)
    for y in (16, 42):
        m.box((0, y, 1), (27, 2.4, 3.0), frame, round=0.6)
    blade = Material("steel", gloss=0.7, shift=0.06)
    # Espada de ponta para baixo.
    m.box((-15, 24, 5.6), (3.0, 19, 1.0), blade, round=0.8)
    m.box((-15, 44.4, 5.6), (7.4, 1.7, 2.0), GOLD, round=0.8)
    m.limb((-15, 45.6, 5.6), (-15, 53.4, 5.6), 1.7, 1.7, RED)
    m.ball((-15, 55.4, 5.6), 2.4, GOLD)
    # Machado de dois gumes.
    m.limb((1, 3, 6), (1, 58, 6), 1.7, 1.7, grain("wood", 0.02))
    for side in (-1, 1):
        for rise in (-7.4, 0, 7.4):
            m.limb((1 + side * 2, 50, 6), (1 + side * (10.4 - abs(rise) * 0.2), 50 + rise, 6), 2.6, 1.6, blade, blend=2)
        m.limb((1 + side * 9.6, 58.4, 6), (1 + side * 12.0, 50, 6), 1.0, 1.6, blade)
        m.limb((1 + side * 9.6, 41.6, 6), (1 + side * 12.0, 50, 6), 1.0, 1.6, blade)
    m.box((1, 50, 6), (3.2, 4.4, 2.2), DARK_IRON, round=0.8)
    # Lança.
    m.limb((16.6, 3, 5.6), (16.6, 58, 5.6), 1.5, 1.5, grain("wood", 0.02))
    m.ball((16.6, 63.6, 5.6), (3.0, 7.4, 1.4), blade)
    m.ring((16.6, 56, 5.6), 2.0, 1.0, RED)
    return m


def throne():
    """Trono do castelo final: encosto alto, almofada vermelha e a coroa."""
    m = Model()
    stone = _aged("keep_wall", 0.0)
    m.box((0, 2.4, 2), (31, 2.4, 17), stone, round=0.8)
    m.box((0, 6.6, 1), (26, 2.0, 14), stone, round=0.8)
    m.push((0, 8.6, 0))
    gold, dark = GOLD, Material("gold", shift=-0.22, gloss=0.3)
    m.box((0, 30, -8), (19, 30, 2.6), dark, round=1.6)
    m.box((0, 34, -5.4), (14.6, 21, 1.6), Material("red", shift=-0.10, paint=_quilt), round=1.4)
    for side in (-1, 1):
        m.limb((side * 19.6, 0, -7), (side * 19.6, 60, -7), 2.8, 2.6, gold)
        m.ball((side * 19.6, 63.6, -7), 4.0, gold)
        m.box((side * 18.4, 19.4, 2), (3.0, 1.9, 11), gold, round=1.0)
        m.limb((side * 18.4, 0, 11), (side * 18.4, 19, 11), 2.4, 2.4, gold)
        m.ball((side * 18.4, 20.4, 13), 3.4, gold)
    m.box((0, 7.4, 2), (17, 5.4, 10.6), dark, round=1.0)
    m.box((0, 13.8, 2.4), (16, 2.6, 10.6), Material("red", shift=0.04), round=2.2)
    m.box((0, 62.4, -7), (13, 2.2, 2.4), gold, round=0.8)
    for x, tall in ((-11, 7), (-5.6, 10), (0, 13), (5.6, 10), (11, 7)):
        m.limb((x, 63, -7), (x, 63 + tall, -7), 2.4, 0.8, gold)
        m.ball((x, 64 + tall, -7), 1.7, Material("red", gloss=0.9, shift=0.12))
    m.pop()
    return m


def _quilt(local, _model, _part):
    """Estofado em losangos, com um botão de ouro em cada cruzamento."""
    a, b = (local[:, 0] + local[:, 1]) / 7.4, (local[:, 0] - local[:, 1]) / 7.4
    seam = (np.abs(a - np.round(a)) < 0.09) | (np.abs(b - np.round(b)) < 0.09)
    knob = (np.abs(a - np.round(a)) < 0.17) & (np.abs(b - np.round(b)) < 0.17)
    return {"gold": knob}, np.where(knob, 0.26, np.where(seam, -0.14, 0.0)).astype(np.float32)


def armchair():
    """Poltrona de veludo com botões, na frente das estantes do castelo."""
    m = Model()
    velvet, seat = Material("red", shift=-0.12, paint=_quilt), Material("red", shift=0.0)
    for x in (-15, 15):
        for z in (-5, 9):
            m.limb((x, 0, z), (x, 7, z), 2.0, 2.6, DARK_WOOD)
    m.box((0, 32, -7), (17.4, 22, 4.4), velvet, round=4.0)
    m.ball((0, 53.6, -7), (12.4, 5.6, 4.2), velvet, blend=2)
    m.box((0, 11, 1), (17.4, 5.0, 11), Material("red", shift=-0.18), round=2.0)
    m.box((0, 17.8, 2.4), (12.6, 3.4, 10), seat, round=3.0)
    for side in (-1, 1):
        m.box((side * 17.6, 19, 1.4), (4.4, 9.4, 10.6), Material("red", shift=-0.06), round=3.6)
        m.ball((side * 17.6, 25.4, 11.4), (3.6, 3.6, 1.6), GOLD)
    m.limb((-12, 54.6, -3.4), (0, 59.8, -3.2), 1.2, 1.2, GOLD)
    m.limb((12, 54.6, -3.4), (0, 59.8, -3.2), 1.2, 1.2, GOLD)
    m.ball((0, 60.6, -3.2), 2.6, GOLD)
    return m


def war_drum():
    """Tambor de guerra do castelo final, deitado no cavalete."""
    m = Model()
    for side in (-1, 1):
        m.limb((side * 26, 0, 7), (side * 9, 24, 1), 2.6, 2.6, grain("wood", -0.12))
        m.limb((side * 21, 0, -8), (side * 9, 22, -4), 2.4, 2.4, grain("wood", -0.16))
    with m.push((0, 35, 0), (90 - 8, 0, 0)):

        def crest(local, _model, _part):
            x, y, r = local[:, 0], -local[:, 2], np.hypot(local[:, 0], local[:, 2])
            top = local[:, 1] > 1.0
            out = (np.abs(x) < 8.4) & (y > -6.0) & (y < -1.6)
            for at, tall in ((-7.0, 6.0), (0, 8.4), (7.0, 6.0)):
                out |= (y >= -1.6) & (np.abs(x - at) < (tall - y) * 0.42)
            ring = np.abs(r - 15.4) < 0.9
            return {"red": (out | ring) & top}, np.where((out | ring) & top, -0.24, 0.0).astype(np.float32)

        m.cylinder((0, -3, 0), 23.0, 9.0, Material("red", shift=-0.06), round=1.0)
        m.cylinder((0, 6.4, 0), 21.4, 1.4, Material("bone", shift=0.04, contrast=0.7, paint=crest), round=0.6)
        m.ring((0, 6.4, 0), 22.4, 1.9, GOLD)
        for i in range(12):
            a = i * math.tau / 12
            m.ball((math.cos(a) * 22.6, 8.0, math.sin(a) * 22.6), 1.4, IRON)
    for side, lean in ((-1, 24), (1, -24)):
        with m.push((side * 16.4, 8.0, 12.6), (0, 0, lean)):
            m.limb((0, 0, 0), (0, 21, 0), 1.3, 1.3, grain("wood", 0.08))
            m.ball((0, 23.4, 0), 3.4, Material("bone", shift=0.06))
    return m


def kibble():
    """Saco de ração aberto e uma tigela do tamanho da fome do canil."""
    m = Model()
    sack = Material("tan", shift=0.02)
    m.ball((-9, 13, -2), (16.4, 15, 10.4), sack)
    m.box((-9, 25, -2), (13.6, 15, 8.0), sack, round=5.0, blend=4)
    m.ring((-9, 40.4, -2), 11.6, 2.6, Material("tan", shift=0.10))
    kibbles = Material("brown", shift=0.02)
    draw = np.random.default_rng(4)
    for _ in range(22):
        x, z = draw.uniform(-8.6, 8.6), draw.uniform(-6, 7)
        m.ball((-9 + x, 41.4 + draw.uniform(-0.6, 1.4) - abs(x) * 0.12, -2 + z), 2.3, kibbles)
    m.stamp((-9, 20, 9.4), [
        "..pp...pp..", "..pp...pp..", "pp.......pp", "pp..ppp..pp", "...ppppp...", "..ppppppp..", "..ppppppp..", "...pp.pp...",
    ], {"p": palette.RAMPS["red"][2]}, depth=8)
    with m.push((16.4, 0, 9.0)):
        m.cylinder((0, 5.0, 0), 13.4, 5.0, Material("teal", gloss=0.6), top=10.8, round=1.0)
        m.cylinder((0, 9.6, 0), 9.4, 1.0, kibbles, round=0.4)
        for _ in range(16):
            a, r = draw.uniform(0, math.tau), 8.0 * math.sqrt(draw.uniform(0, 1))
            m.ball((math.cos(a) * r, 11.2 + (8 - r) * 0.34, math.sin(a) * r), 2.2, kibbles)
        m.box((0, 5.0, 11.8), (4.0, 1.1, 1.2), BONE, round=0.6)
        for x in (-4, 4):
            for y in (3.8, 6.2):
                m.ball((x, y, 12.0), (1.6, 1.5, 1.2), BONE)
    return m


def sled():
    """Trenó parado na neve, com a carga coberta por uma manta."""
    m = Model()
    wood = grain("wood", 0.02, axis=0)
    for z in (-7, 9):
        m.limb((-22, 3.4, z), (22, 3.4, z), 1.9, 1.9, Material("red", shift=-0.02))
        for i in range(5):
            a, b = math.radians(-90 + i * 34), math.radians(-90 + (i + 1) * 34)
            m.limb((22 + math.cos(a) * 9, 12.4 + math.sin(a) * 9, z), (22 + math.cos(b) * 9, 12.4 + math.sin(b) * 9, z), 1.9, 1.7, Material("red", shift=-0.02))
        for x in (-16, 0, 15):
            m.limb((x, 4, z), (x, 14, z), 1.7, 1.7, DARK_WOOD)
    m.box((-1, 15, 1), (24, 1.7, 10), wood, round=0.5)
    m.limb((-23, 15, -7), (-29, 42, -7), 1.8, 1.8, wood)
    m.limb((-23, 15, 9), (-29, 42, 9), 1.8, 1.8, wood)
    m.limb((-29, 41, -8), (-29, 41, 10), 2.0, 2.0, Material("red", shift=-0.02))

    def plaid(local, _model, _part):
        x, y = local[:, 0] + local[:, 2] * 0.3, local[:, 1]
        line = (np.abs(x % 9.0 - 4.5) < 1.1) | (np.abs(y % 9.0 - 4.5) < 1.1)
        return {"gold": line}, np.where(line, 0.06, 0.0).astype(np.float32)

    m.box((-7, 26, 0), (13.4, 10.4, 8.6), Material("teal", shift=-0.10, paint=plaid), round=4.0)
    m.ball((11, 22.6, 1), (8.4, 7.4, 7.4), SACK)
    m.limb((11, 28.4, 1), (12, 33.4, 1), 2.4, 4.0, SACK, blend=2)
    m.ring((11, 29.4, 1), 2.8, 1.1, ROPE)
    for x in (-15, 0):
        m.ring((x, 25.4, 0), 11.4, 0.9, ROPE, rot=(0, 0, 90))
    m.ball((-7, 36.8, 0), (10.4, 2.0, 6.4), SNOW)
    m.ball((-14, 0.4, 11), (15, 2.6, 5), SNOW)
    m.ball((17, 0.4, 11), (11, 2.2, 4.4), SNOW)
    return m


FALLS = 8


def fountain(flow=0.0):
    """Fonte de parede: a água sai da boca de um cão de pedra e cai na pia.
    flow, de 0 a 1, é o ponto do laço em que a água está."""
    m = Model()
    stone = _aged("stone_wall", 0.10, "green", 4.0, 3.2)
    m.box((0, 27, -8), (22, 27, 4), stone, round=1.0)
    m.ball((0, 54, -8), (17, 10, 4), stone)
    m.box((0, 54.4, -7), (24, 2.0, 5), stone, round=0.8)
    for side in (-1, 1):
        m.box((side * 19.6, 28, -4.4), (3.0, 25, 2.4), stone, round=0.8)
    with m.push((0, 41, -1.4), scale=0.92):
        m.ball((0, 0, 0), (10.4, 9.4, 7.4), stone)
        m.ball((0, -2.8, 6.4), (6.4, 4.8, 5.8), stone, blend=3)
        m.ball((0, -0.4, 11.8), (2.4, 1.8, 1.4), Material("stone_wall", shift=-0.26))
        for side in (-1, 1):
            m.limb((side * 7.6, 6.4, 0), (side * 13.4, 4.4, 1.4), 3.6, 3.0, stone, blend=2)
            m.limb((side * 13.4, 4.4, 1.4), (side * 14.6, -3.4, 3.4), 3.0, 2.0, stone, blend=2)
            m.stamp((side * 4.2, 2.4, 6.6), ["kkk", "kkk"], {"k": palette.RAMPS["stone_wall"][0]}, (side * 0.3, 0, 1), depth=6)
        m.ball((0, -6.8, 7.6), (3.4, 1.8, 2.6), HOLLOW)

    def running(local, _model, _part):
        band = np.sin((local[:, 1] * 0.42 + flow * math.tau) + np.sin(local[:, 0] * 1.4) * 0.8)
        return {}, np.where(band > 0.5, 0.20, np.where(band < -0.75, -0.08, 0.0)).astype(np.float32)

    water = Material("frost", shift=0.10, contrast=0.5, paint=running)
    m.limb((0, 33.6, 7.0), (0, 30.0, 9.0), 2.0, 2.2, water)
    m.limb((0, 30.0, 9.0), (0, 13.0, 9.8), 2.2, 2.8, water)

    def rippled(local, _model, _part):
        r = np.hypot(local[:, 0], local[:, 2] - 2.4)
        ring = np.sin(r * 0.95 - flow * math.tau)
        return {}, np.where(ring > 0.72, 0.24, 0.0).astype(np.float32)

    m.cylinder((0, 7.4, 4), 24.0, 7.4, stone, top=26.0, round=1.2)
    m.cylinder((0, 14.6, 4), 26.4, 1.8, stone, round=0.9)
    m.cylinder((0, 15.8, 4), 22.0, 0.9, Material("blue", shift=-0.02, contrast=0.6, paint=rippled))
    for i in range(3):
        a = i * 2.1 + 0.5
        reach = 3.4 + 3.0 * ((flow + i / 3) % 1.0)
        m.ball((math.cos(a) * reach, 17.6, 10.6 + math.sin(a) * reach * 0.5), 1.1, Material("frost", shift=0.34))
    return m


def mill_cog(turn=0.0):
    """Roda dentada de madeira que move o moinho, meio enfiada no piso. turn é
    quanto ela já girou, em graus."""
    m = Model()
    m.hole = 200.0
    oak, rim = grain("wood", 0.02), Material("wood", shift=-0.10)
    m.box((0, 2.4, 3), (33, 2.4, 7), DARK_WOOD, round=0.6)
    with m.push((0, 30, 0), (90 - 6, 0, 0)), m.push(rot=(0, turn, 0)):
        m.ring((0, 0, 0), 23.0, 4.4, rim)
        m.ring((0, 2.4, 0), 23.0, 2.6, Material("wood", shift=0.08))
        for i in range(16):
            a = math.tau * i / 16
            m.box((math.cos(a) * 29.4, 0, math.sin(a) * 29.4), (3.4, 2.4, 2.5), oak, rot=(0, -math.degrees(a), 0), round=0.6)
        for i in range(2):
            m.box((0, 1.0, 0), (22, 2.0, 3.0), grain("wood", 0.06, axis=0), rot=(0, i * 90, 0), round=0.6)
        m.cylinder((0, 2.4, 0), 6.4, 3.4, DARK_IRON, round=0.8)
        m.cylinder((0, 5.6, 0), 3.4, 1.4, GOLD, round=0.6)
        for i in range(4):
            a = math.tau * (i + 0.5) / 4
            m.ball((math.cos(a) * 23.0, 4.4, math.sin(a) * 23.0), 1.7, IRON)
    return m


def winch():
    """Guincho da mina: o sarilho de corda e o balde de minério."""
    m = Model()
    post = grain("wood", -0.08)
    for side in (-1, 1):
        m.limb((side * 27, 0, 8), (side * 17, 50, 0), 2.7, 2.4, post)
        m.limb((side * 24, 0, -8), (side * 17, 50, 0), 2.5, 2.2, post)
        m.ball((side * 17, 51.4, 0), (3.6, 2.6, 3.6), IRON)

    def turns(local, _model, _part):
        return {}, np.where(np.abs(local[:, 1] % 3.4 - 1.7) < 0.7, -0.18, 0.0).astype(np.float32)

    m.limb((-26, 44, 0), (28, 44, 0), 1.9, 1.9, grain("wood", 0.02))
    with m.push((0, 44, 0), (0, 0, 90)):
        m.cylinder((0, 0, 0), 6.4, 10.4, Material("tan", shift=-0.02, paint=turns), round=1.0)
        for end in (-11.4, 11.4):
            m.cylinder((0, end, 0), 8.4, 1.2, IRON, round=0.5)
    m.limb((28, 44, 0), (28, 34, 4), 1.7, 1.7, IRON)
    m.limb((28, 34, 4), (33, 34, 5), 1.9, 1.9, grain("wood", 0.10))
    m.limb((0, 38, 5.4), (0, 27, 6.4), 1.1, 1.1, ROPE)
    for side in (-1, 1):
        m.limb((0, 27.6, 6.4), (side * 7.6, 20, 6.4), 1.0, 1.0, IRON)
    m.cylinder((0, 12.4, 6.4), 7.0, 7.4, grain("wood", 0.0), top=9.0, round=0.8)
    for y, r in ((8.0, 7.9), (16.4, 9.0)):
        m.ring((0, y, 6.4), r, 1.1, IRON)
    for i, (x, z) in enumerate(((-3.6, 6), (3.4, 4), (0.4, 9))):
        rock(m, (x, 18.4, z), 4.2, GOLD if i != 1 else Material("mine_wall", shift=0.14), 60 + i)
    return m


def ore_cart():
    """Carrinho cheio de minério, parado num desvio dos trilhos."""
    m = Model()
    for i, x in enumerate((-27, -9.4, 8.6, 27)):
        m.box((x, 0.8, 1.4), (3.7, 1.3, 15.0), grain("brown", -0.02 - 0.06 * (i % 2), axis=2), rot=(0, (-2, 3, -3, 2)[i], 0), round=0.5)
    for z in (-7.4, 10.4):
        m.box((0, 3.2, z), (35.4, 1.3, 1.3), Material("iron", shift=0.04), round=0.4)
        for x in (-15.6, 15.6):
            with m.push((x, 9.6, z), (90, 0, 0)):
                m.cylinder((0, 0, 0), 6.4, 1.5, STEEL, round=0.6)
                m.cylinder((0, 1.6, 0), 4.0, 0.6, DARK_IRON, round=0.3)
                m.cylinder((0, 2.2, 0), 1.8, 0.7, GOLD, round=0.3)
    side = grain("wood", -0.04, axis=0)
    m.box((0, 14.4, 1.4), (22.6, 1.8, 8.6), DARK_IRON, round=0.6)
    # A caçamba abre para cima, em três tábuas.
    for i in range(3):
        m.box((0, 19.0 + i * 5.2, 1.4), (21.0 + i * 1.5, 2.4, 10.2 + i * 0.9), side, round=0.7)
    m.box((0, 32.6, 1.4), (25.4, 1.5, 13.0), IRON, round=0.6)
    for x in (-17.4, 0, 17.4):
        m.box((x, 24.0, 12.0), (1.7, 9.0, 1.4), IRON, rot=(-7, 0, 0), round=0.5)
        for y in (18.6, 29.4):
            m.ball((x, y, 13.4 + (y - 24) * 0.1), 1.0, STEEL)
    m.limb((25, 22, 1.4), (31, 25, 1.4), 1.5, 1.5, IRON)
    m.ball((31.4, 25.2, 1.4), 2.1, IRON)
    stone = Material("mine_wall", shift=0.12)
    for i, (x, y, z) in enumerate(((-15, 32, 0), (-4, 34, -3), (8, 33.4, 0), (17, 32, 2), (-9, 32.4, 7), (3, 33, 8), (12, 32, 8))):
        rock(m, (x, y, z), 6.6, GOLD if i in (1, 4, 6) else stone, 80 + i)
    return m


def telescope():
    """Luneta de latão apontada para as nuvens."""
    m = Model()
    for x, z in ((-17, 8), (17, 8), (0, -10)):
        m.limb((x, 0, z), (0, 33, 0), 2.0, 2.2, grain("wood", -0.02))
        m.ball((x, 0.8, z), (2.8, 1.4, 2.8), GOLD)
    m.cylinder((0, 34, 0), 4.6, 3.4, GOLD, top=3.4, round=0.8)
    brass = Material("gold", gloss=0.6, shift=-0.08)
    with m.push((0, 42, 2), (0, -22, 0)), m.push(rot=(0, 0, -58)):
        m.cylinder((0, -13, 0), 4.6, 9.4, Material("blue", shift=-0.14, gloss=0.5), round=0.8)
        m.cylinder((0, 6, 0), 6.0, 11.4, Material("blue", shift=-0.14, gloss=0.5), top=6.8, round=0.8)
        for y, r in ((-22.4, 5.4), (-4.4, 6.0), (17.4, 8.2)):
            m.cylinder((0, y, 0), r, 1.8, brass, round=0.7)
        m.cylinder((0, 20.0, 0), 7.8, 1.6, brass, top=8.6, round=0.6)
        m.cylinder((0, 21.8, 0), 6.6, 0.5, Material("frost", shift=0.24, gloss=0.6))
        m.cylinder((0, -25.6, 0), 3.4, 2.0, brass, round=0.6)
    return m
