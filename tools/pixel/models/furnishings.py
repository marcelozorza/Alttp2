"""O que cada dungeon tem de salão, de cozinha, de oficina e de brincadeira. São peças
grandes como as de furniture.py, em pé junto da parede do norte. As que têm fogo ou roda
recebem t, de 0 a 1, o ponto do laço."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .critters import FLAMES
from .furniture import HOLLOW, aged, ivy, plinth
from .props import BONE, DARK_IRON, DARK_WOOD, GOLD, RED, SNOW, STEEL, WAX, bone, grain, rock, tuft

GLYPH = [
    ".....k..k..", ".....kkkk..", ".....kkkkk.", ".....kkkkkk", ".....kkkk..", "....kkkkk..", "...kkkkkk..", "..kkkkkkk..",
    ".kkkkkkkk..", ".kkkkkk.kk.", ".kkkkkk.kk.", ".kkkkkk.kk.", "kkkkkkk.kkk",
]
SCORE = ["k.kk.k.kkk.k.k", "..............", "kk.k.kkk.k.kk.", "..............", "k.kkk.k.kk.k.."]
SMALL_PAW = [".g.g.", "g.g.g", ".ggg.", ".ggg."]
PAW = ["..gg..gg..", "..gg..gg..", "gg......gg", "gg..gg..gg", "...gggg...", "..gggggg..", "..gggggg..", "...g..g..."]


def bricks(ramp, shift=0.0, wide=9.0, tall=5.0, curved=False):
    """Fiadas de tijolo, com a junta escura. Nas peças redondas, wide conta em graus."""

    def paint(local, _model, _part):
        x, y, z = local.T
        along = np.degrees(np.arctan2(x, z)) if curved else x + z * 0.6
        row = np.floor((y + 200) / tall)
        u = along + 720 + (row % 2) * wide / 2
        seam = ((y + 200) % tall < 1.0) | (u % wide < (2.6 if curved else 1.0))
        tone = np.sin(np.floor(u / wide) * 2.7 + row * 1.9) * 0.05
        return {}, np.where(seam, -0.20, tone).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def blaze(m, at, wide, tall, t, tongues=5):
    """Fogo em leque, com as línguas do meio mais altas e as da frente mais claras."""
    x, y, z = at
    for i in range(tongues):
        u = i / (tongues - 1) * 2 - 1
        sway = math.sin(math.tau * (t + i * 0.37))
        high = tall * (1 - 0.46 * u * u) * (0.84 + 0.16 * math.sin(math.tau * (2 * t + i * 0.61)))
        fat = wide / tongues * 1.7
        waist = (x + u * wide * 0.92 + sway * 0.9, y + high * 0.48, z)
        m.limb((x + u * wide, y, z), waist, fat, fat * 0.72, FLAMES[0], blend=1.5)
        m.limb(waist, (x + u * wide * 0.62 + sway * 2.4, y + high, z - 1), fat * 0.72, 0.6, FLAMES[0], blend=1.5)
    for i in range(tongues - 2):
        u = (i + 0.5) / (tongues - 2) * 2 - 1
        sway = math.sin(math.tau * (t + i * 0.43 + 0.2))
        high = tall * 0.56 * (1 - 0.3 * u * u) * (0.84 + 0.16 * math.sin(math.tau * (2 * t + i * 0.7)))
        m.limb((x + u * wide * 0.7, y, z + 4), (x + u * wide * 0.5 + sway * 1.6, y + high, z + 3), wide / tongues * 1.2, 0.6, FLAMES[1])
    m.limb((x - 1, y, z + 6), (x + math.sin(math.tau * t) * 1.4, y + tall * 0.34, z + 5), wide / tongues, 0.6, FLAMES[2])


# --------------------------------------------------------------- pedra


def bone_shrine():
    """Osso de pedra em pé num pedestal, o monumento que os cães deixaram."""
    m = Model()
    stone = aged("stone_wall", 0.16, "green", 0.0, 2.4)
    base = plinth(m, 16.4, aged("stone_wall", 0.0, "green", 5.0, 4.1), 13.0)
    m.stamp((0, 5.0, 13.4), SMALL_PAW, {"g": palette.RAMPS["gold"][2]}, depth=6)
    m.push((0, base, 0))
    m.limb((0, 8.0, 0), (0, 42.0, 0), 6.0, 6.0, stone)
    for y, way in ((5.4, -1), (44.6, 1)):
        for side in (-1, 1):
            m.ball((side * 6.8, y + way * 1.6, 0), (7.4, 6.6, 6.2), stone, blend=2.5)
    m.ring((0, 25.0, 0), 5.8, 1.5, Material("gold", shift=-0.14), rot=(0, 0, 0))
    m.pop()
    ivy(m, ((-13.0, 14, 13), (12.0, 13, 8)), 14.0)
    return m


def lectern():
    """Livro aberto numa estante de leitura, com a fita vermelha caindo dele."""
    m = Model()
    stone = aged("stone_wall", 0.06, "green", 1.6, 1.9)
    m.box((0, 2.6, 0), (15.0, 2.6, 10.4), stone, round=0.8)
    m.cylinder((0, 7.4, 0), 9.4, 2.4, stone, top=6.4, round=0.8)
    m.cylinder((0, 22.0, 0), 5.0, 13.0, stone, top=4.6)
    m.ring((0, 21.0, 0), 5.2, 1.5, GOLD)
    m.cylinder((0, 36.4, 0), 5.0, 2.4, stone, top=9.4, round=0.8)
    with m.push((0, 43.4, 0.6), (38, 0, 0)):
        m.box((0, 0, 0), (19.4, 1.7, 12.6), grain("wood", -0.10, axis=0), round=0.6)
        m.box((0, 2.6, 0), (18.0, 1.0, 11.4), Material("red", shift=-0.16), round=0.5)

        def lines(local, _model, _part):
            x, z = np.abs(local[:, 0]), local[:, 2]
            text = (z % 3.4 < 1.1) & (x > 2.2) & (np.abs(z) < 6.4) & (np.sin(local[:, 0] * 1.1 + z) > -0.7)
            return {}, np.where(text, -0.30, 0.0).astype(np.float32)

        page = Material("bone", shift=0.10, paint=lines)
        for side in (-1, 1):
            m.box((side * 8.4, 4.4, 0), (8.2, 1.5, 10.2), page, rot=(0, 0, -side * 6), round=1.0)
        m.box((4.0, 5.4, 11.0), (1.6, 0.8, 3.0), RED, round=0.3)
    m.limb((4.0, 36.0, 12.6), (4.4, 27.6, 12.0), 1.7, 1.5, RED)
    return m


# -------------------------------------------------------------- castelo


def hearth(t=0.0, place="castle"):
    """Lareira acesa. A do castelo tem velas na prateleira, e a do castelo final, presas."""
    m = Model()
    dark = place == "keep"
    stone = aged("keep_floor", -0.02, seed=2.0) if dark else aged("castle_wall", 0.22, seed=2.0)
    cap = Material("red", shift=-0.32) if dark else Material("castle_wall", shift=0.36)
    inside = bricks("keep_wall" if dark else "castle_wall", -0.24)
    m.box((0, 1.8, 2), (36.0, 1.8, 11.4), stone, round=0.7)
    m.box((0, 22, -6.4), (23.0, 20, 1.2), inside)
    for side in (-1, 1):
        m.box((side * 27.6, 21.6, 0), (6.6, 19.0, 8.0), stone, round=0.8)
        m.box((side * 27.6, 6.0, 1.2), (7.8, 2.4, 8.6), stone, round=0.7)
        m.box((side * 27.6, 38.0, 1.2), (7.8, 1.8, 8.6), GOLD, round=0.7)
        m.box((side * 27.6, 22.0, 8.0), (2.6, 11.0, 0.8), cap, round=0.6)
        # O canto da boca é em arco.
        m.box((side * 19.0, 35.6, 5.0), (7.0, 3.4, 2.4), stone, rot=(0, 0, side * 32), round=0.8)
    m.box((0, 43.0, 0), (35.4, 4.0, 8.2), stone, round=0.7)
    m.box((0, 48.4, 1.6), (38.0, 2.0, 11.0), cap, round=0.8)
    m.box((0, 60.0, -5), (24.0, 10.0, 4.0), stone, round=0.8)
    m.box((0, 70.0, -4), (26.4, 1.8, 5.4), cap, round=0.7)
    with m.push((0, 60.0, -0.6), (90, 0, 0)):
        m.cylinder((0, 0, 0), 9.6, 1.2, GOLD, round=0.6)
        m.cylinder((0, 1.0, 0), 7.8, 0.8, Material("red", shift=-0.10), round=0.3)
    m.stamp((0, 60.0, 1.4), PAW, {"g": palette.RAMPS["gold"][4]}, depth=8)
    if dark:
        for side in (-1, 1):
            for x, tall in ((30.4, 10.0), (24.6, 13.0), (18.8, 9.0)):
                m.limb((side * x, 50.0, 2), (side * (x + 1.6), 50.0 + tall, 4), 2.8, 0.5, BONE)
    else:
        for side in (-1, 1):
            m.cylinder((side * 30.0, 51.6, 3), 3.4, 1.4, GOLD, top=2.0, round=0.4)
            m.cylinder((side * 30.0, 57.6, 3), 2.2, 5.0, WAX, round=0.5)
            flick = math.sin(math.tau * (t + side * 0.2)) * 0.6
            m.limb((side * 30.0, 63.8, 3), (side * 30.0 + flick, 69.4, 3), 2.1, 0.5, FLAMES[1])
            m.ball((side * 30.0, 64.2, 4.4), (1.1, 1.7, 1.0), FLAMES[2])
    for x in (-14.0, 0.0, 14.0):
        m.limb((x, 4.0, 8.4), (x, 11.4, 8.4), 1.2, 1.2, DARK_IRON)
    m.limb((-16.0, 9.6, 8.4), (16.0, 9.6, 8.4), 1.2, 1.2, DARK_IRON)
    log = grain("brown", -0.08, axis=1)
    m.limb((-14.0, 6.0, 0), (13.0, 7.4, 3), 3.0, 2.8, log)
    m.limb((-11.0, 7.4, 4), (14.4, 5.6, 0), 2.8, 3.0, log)
    m.box((0, 4.4, 1), (17.0, 1.2, 6.0), Material("fire", glow=0.40), round=0.6)
    blaze(m, (0, 8.0, 0.6), 13.4, 25.0, t)
    return m


def organ():
    """Órgão de tubos, com as teclas à espera de quem toque."""
    m = Model()
    case, edge = grain("wood", -0.14), grain("wood", -0.02, axis=0)
    m.box((0, 2.2, 1), (34.6, 2.2, 11.0), DARK_WOOD, round=0.8)
    m.box((0, 13.6, -2.4), (32.4, 10.4, 7.0), case, round=0.7)
    for side in (-1, 1):
        m.box((side * 32.6, 36.0, -4), (2.6, 33.0, 6.4), edge, round=0.7)
        m.ball((side * 32.6, 70.4, -4), 2.8, GOLD)
        m.box((side * 21.4, 12.4, 5.6), (2.4, 9.0, 1.4), edge, round=0.6)
    pipe = Material("gold", gloss=0.7, shift=-0.06)
    for i, tall in enumerate((41.0, 36.0, 31.0, 27.4, 35.0, 45.0, 35.0, 27.4, 31.0, 36.0, 41.0)):
        x, r = (i - 5) * 5.6, 2.7 if i != 5 else 3.4
        z = -3.0 + (2.0 if 3 < i < 7 else 0.0)
        m.cylinder((x, 27.4, z), 1.4, 2.0, pipe, top=r)
        m.cylinder((x, 29.0 + tall / 2, z), r, tall / 2, pipe, round=0.4)
        m.box((x, 33.6, z + r - 0.2), (r * 0.56, 1.5, 0.9), HOLLOW, round=0.3)
    m.box((0, 25.0, -1), (31.4, 1.4, 6.6), edge, round=0.5)
    m.box((0, 45.0, 0.6), (31.0, 1.3, 1.6), grain("wood", 0.06, axis=0), round=0.5)

    def keys(local, _model, _part):
        x = local[:, 0] + 100.5
        black = (x % 4.0 < 1.6) & (np.floor(x / 4.0) % 7 != 2) & (local[:, 2] < 1.4)
        return {"nose": black}, np.where(black, -0.2, np.where(x % 4.0 < 0.9, -0.24, 0.0)).astype(np.float32)

    m.box((0, 18.2, 8.4), (20.0, 1.6, 4.6), DARK_WOOD, round=0.5)
    m.box((0, 20.4, 8.6), (18.4, 0.9, 3.8), Material("bone", shift=0.10, paint=keys), round=0.3)
    m.box((0, 28.4, 6.4), (9.6, 5.6, 0.7), Material("bone", shift=0.08), rot=(-12, 0, 0), round=0.4)
    m.stamp((0, 28.4, 7.4), SCORE, {"k": palette.RAMPS["bone"][1]}, depth=6)
    for i in range(7):
        m.limb((-12.0 + i * 4.0, 4.6, 8.0), (-12.0 + i * 4.0, 4.0, 12.4), 1.1, 1.1, grain("wood", 0.08))
    return m


def globe():
    """Globo de chão, com os mares e as terras em cor de mapa velho."""
    m = Model()
    wood = grain("wood", -0.06)
    m.cylinder((0, 1.8, 0), 15.0, 1.8, wood, top=13.0, round=0.8)
    m.cylinder((0, 10.0, 0), 3.4, 7.0, wood, top=2.6)
    m.ring((0, 10.4, 0), 3.0, 1.4, GOLD)
    for side in (-1, 1):
        for i in range(5):
            a, b = (math.radians(-90 + side * i * 18), math.radians(-90 + side * (i + 1) * 18))
            m.limb((math.cos(a) * 23.4, 40 + math.sin(a) * 23.4, 0), (math.cos(b) * 23.4, 40 + math.sin(b) * 23.4, 0), 2.2, 2.0, wood)
    m.push((0, 40.0, 0), (0, 0, -20))

    def lands(local, _model, _part):
        x, y, z = local.T
        land = np.sin(x * 0.20 + 1.4) * np.sin(y * 0.26 - 0.5) + 0.5 * np.sin(x * 0.36 + y * 0.30 + z * 0.2)
        turn = np.degrees(np.arctan2(x, z)) + 180
        line = (np.abs(turn % 30.0 - 15.0) < 1.4) | (np.abs((y + 95) % 9.5 - 4.75) < 0.42)
        dry = land > 0.26
        return {"tan": dry}, (np.where(dry, 0.02, 0.0) - np.where(line, 0.10, 0.0)).astype(np.float32)

    m.ball((0, 0, 0), 19.4, Material("teal", shift=-0.02, gloss=0.35, paint=lands))
    m.ring((0, 0, 0), 21.2, 1.4, GOLD, rot=(90, 0, 0))
    m.ball((0, 22.6, 0), 2.6, GOLD)
    m.ball((0, -22.6, 0), 2.2, GOLD)
    m.pop()
    m.ring((0, 40.0, 0), 23.6, 1.9, wood, rot=(4, 0, 0))
    return m


# ----------------------------------------------------------------- gelo


def igloo():
    """Casinha de blocos de neve, com a bandeira de osso e a porta em arco."""
    m = Model()
    m.hole = 0.0

    def blocks(local, _model, _part):
        x, y, z = local.T
        row = np.floor((y + 200) / 8.6)
        around = np.degrees(np.arctan2(x, z + 12)) + 360 + (row % 2) * 13
        seam = ((y + 200) % 8.6 < 1.2) | (around % 26 < 2.6)
        tone = np.sin(np.floor(around / 26) * 2.3 + row * 1.7) * 0.05
        return {}, np.where(seam, -0.22, tone).astype(np.float32)

    snow = Material("ice", shift=0.10, contrast=0.9, paint=blocks)
    m.ball((0, -2.0, -3), (32.0, 45.0, 15.0), snow)
    with m.push((0, 14.0, 9.4), (90, 0, 0)):
        m.cylinder((0, 0, 0), 15.4, 4.6, snow, round=1.6)
        m.cylinder((0, 4.4, 0), 10.6, 0.9, HOLLOW)
    m.box((0, 6.0, 9.4), (15.4, 8.0, 4.6), snow, round=1.4)
    m.box((0, 6.4, 13.8), (10.6, 7.8, 0.9), HOLLOW)
    m.ball((0, 1.4, 14.4), (8.4, 6.4, 0.7), Material("fire", glow=0.10))
    m.ball((0, 0.4, 14.9), (5.6, 3.6, 0.6), Material("fire", glow=0.30))
    for x, long in ((-7.4, 6.4), (-2.6, 9.0), (3.2, 5.4), (7.6, 7.4)):
        top = 13.0 + math.sqrt(max(0.0, 10.6**2 - x * x))
        m.limb((x, top, 14.6), (x, top - long, 14.8), 1.7, 0.4, Material("frost", shift=0.10, gloss=0.6))
    m.ball((0, 30.6, 9.8), (15.0, 2.8, 5.0), SNOW)
    m.ball((-4, 42.6, -3), (13.0, 2.6, 6.0), SNOW)
    m.limb((15.4, 34.0, -2), (17.6, 68.0, -3), 1.4, 1.2, grain("wood", 0.02))
    m.box((9.6, 61.4, -2.4), (7.6, 5.4, 0.8), Material("red", shift=-0.04), rot=(0, 0, -4), round=0.4)
    bone(m, (6.0, 60.4, -0.6), (12.6, 61.8, -0.6), 1.1)
    m.ball((17.7, 69.2, -3), 1.9, GOLD)
    m.ball((-20, 0.0, 10), (15, 3.6, 6), SNOW)
    m.ball((22, 0.0, 9), (13, 3.0, 5), SNOW)
    return m


def ski_rack():
    """Esquis, bastões e raquetes de neve no cavalete, e o cachecol secando."""
    m = Model()
    post = grain("wood", -0.08)
    for side in (-1, 1):
        m.box((side * 25.4, 24.0, -2), (2.4, 24.0, 3.0), post, round=0.7)
        m.box((side * 25.4, 1.8, 0), (4.0, 1.8, 9.0), post, round=0.7)
        m.ball((side * 25.4, 49.0, -2), (4.6, 2.2, 4.0), SNOW)
    for y in (13.0, 41.0):
        m.box((0, y, -2), (24.6, 2.0, 2.2), grain("wood", 0.02, axis=0), round=0.6)
    m.ball((-6, 43.4, -1.4), (13, 1.7, 2.6), SNOW)
    for x, lean, ramp in ((-17.6, 3, "red"), (-11.0, -2, "red"), (11.6, 2, "teal"), (18.0, -3, "teal")):

        def stripe(local, _model, _part, x=x):
            band = np.abs(local[:, 1] - 8) < 2.0
            return {"gold": band}, np.where(band, 0.06, 0.0).astype(np.float32)

        plank = Material(ramp, shift=0.02, gloss=0.4, paint=stripe)
        with m.push((x, 0, 3.4), (-3, 0, lean)):
            m.box((0, 29.0, 0), (2.5, 28.0, 1.0), plank, round=0.9)
            m.limb((0, 56.0, 0), (0, 62.0, 3.6), 2.4, 1.0, plank, blend=1.0)
            m.box((0, 27.0, 1.4), (2.9, 3.6, 1.2), DARK_IRON, round=0.6)
    for side in (-1, 1):
        m.limb((side * 4.2, 1.0, 5.4), (side * 2.6, 50.0, 1.6), 0.9, 0.9, STEEL)
        m.ring((side * 4.1, 5.4, 5.2), 2.6, 0.7, DARK_IRON)
        m.limb((side * 2.6, 50.0, 1.6), (side * 2.4, 55.0, 1.2), 1.7, 1.6, RED)
    m.ball((-15, 0.2, 7), (12, 2.6, 5), SNOW)
    m.ball((15, 0.2, 7), (13, 3.0, 5), SNOW)
    return m


def snow_lantern(t=0.0):
    """Lanterna de pedra coberta de neve, com fogo de verdade dentro, o único quente da
    caverna."""
    m = Model()
    stone = aged("ice_wall", 0.02, seed=3.0)
    m.ball((0, 0.2, 2), (19.0, 3.4, 12.0), SNOW)
    for side in (-1, 1):
        m.limb((side * 11.0, 1.0, 6), (side * 9.0, 17.0, 3), 3.4, 3.0, stone, blend=1)
        m.limb((side * 9.0, 1.0, -6), (side * 7.4, 17.0, -4), 3.0, 2.8, stone, blend=1)
    m.box((0, 18.0, 0), (15.4, 2.2, 8.0), stone, round=1.0)
    m.box((0, 31.0, -3), (10.0, 10.0, 3.0), Material("fire", glow=0.24), round=0.6)
    lean = math.sin(math.tau * t) * 1.2
    for size, tall, front, tone in ((7.0, 10.0, 3.0, 0.46), (4.6, 9.4, 4.4, 0.64), (2.6, 4.6, 5.4, 0.86)):
        top = (lean * (8.0 - size) * 0.3, 28.0 + tall + math.cos(math.tau * 2 * t) * 0.8, front - size)
        m.limb((0, 28.0, front - size), top, size, size * 0.2, Material("fire", glow=tone))
    for side in (-1, 1):
        m.box((side * 11.4, 31.0, 5.2), (1.9, 10.0, 1.9), stone, round=0.6)
    m.limb((0, 21.0, 6.6), (0, 41.0, 6.6), 0.9, 0.9, stone)
    m.box((0, 41.6, 0), (12.6, 1.8, 8.8), stone, round=0.8)
    m.cylinder((0, 46.0, 0), 20.4, 3.0, stone, top=11.4, round=0.9)
    m.ball((0, 48.6, 0), (20.0, 6.0, 15.0), SNOW, blend=1)
    m.ball((0, 54.0, 0), (11.4, 6.0, 9.4), SNOW, blend=3)
    m.ball((0, 61.4, 0), (4.6, 4.2, 4.4), stone)
    m.limb((0, 63.0, 0), (0, 68.4, 0), 2.6, 0.6, stone, blend=1)
    m.ball((0, 64.6, 0.6), (3.6, 1.8, 3.4), SNOW)
    for x, long in ((-15.4, 7.4), (-9.6, 4.6), (13.0, 6.4), (16.8, 4.4)):
        m.limb((x, 44.6, 8.6), (x, 44.6 - long, 8.8), 1.5, 0.4, Material("frost", shift=0.10, gloss=0.6))
    return m


# --------------------------------------------------------------- ruínas


def stele():
    """Laje em pé com a história dos gatos: o sol, a fila de figuras e a escrita gasta."""
    m = Model()
    stone = aged("moss_floor", 0.02, "green", 5.0, 1.3)

    def carved(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        front = local[:, 2] > 2.0
        rows = np.abs((y + 60) % 7.6 - 3.8) < 2.2
        signs = np.sin(np.floor((x + 60) / 3.4) * 5.1 + np.floor((y + 60) / 7.6) * 2.9) > -0.35
        cut = rows & signs & ((x + 60) % 3.4 > 1.1) & (np.abs(x) < 12.0) & (y < -7.0) & (y > -24.0)
        frame = (np.abs(np.abs(x) - 14.4) < 0.8) & (y < 24)
        return {"green": y < -26 + 3 * np.sin(x * 0.4)}, np.where((cut | frame) & front, -0.22, 0.0).astype(np.float32)

    slab = Material("moss_floor", shift=0.10, paint=carved)
    m.box((0, 3.0, 0), (22.0, 3.0, 10.0), stone, round=1.0)
    m.box((0, 34.0, -1), (17.0, 29.0, 4.2), slab, round=1.2)
    with m.push((0, 58.0, -1), (90, 0, 0)):
        m.cylinder((0, 0, 0), 17.0, 4.2, Material("moss_floor", shift=0.10), round=1.2)
        m.cylinder((0, 3.8, 0), 8.4, 1.2, Material("gold", shift=-0.12), round=0.5)
        for i in range(9):
            a = math.pi * i / 8
            m.limb((math.cos(a) * 9.8, 4.0, -math.sin(a) * 9.8), (math.cos(a) * 13.4, 4.0, -math.sin(a) * 13.4), 1.1, 0.7, Material("gold", shift=-0.16))
    for side in (-1, 1):
        m.stamp((side * 6.4, 37.0, 4.4), GLYPH, {"k": palette.RAMPS["moss_floor"][1]}, depth=6, flip=side > 0)
    ivy(m, ((-15.6, 60, 40), (-11.0, 68, 20), (15.0, 55, 24)), 6.0)
    tuft(m, (17, 0, 9), 10.0, 7, 3)
    return m


def old_roots():
    """Raízes que arrombaram a parede e desceram até o chão, com as pedras que soltaram."""
    m = Model()
    m.hole = 0.0
    bark = grain("brown", 0.06, scale=0.7, strength=0.16)
    pale = grain("brown", 0.18, scale=0.7, strength=0.14)
    m.ball((0, 58.0, -9), (28.0, 15.0, 4.0), HOLLOW)
    stone = aged("moss_floor", 0.02, "green", 0.0, 2.2)
    for i in range(12):
        a = math.radians(-34 + i * 22.5)
        rock(m, (math.cos(a) * 29.0, 57.0 + math.sin(a) * 15.0, -8), 5.0, stone, 30 + i)
    roots = (
        (((0, 62, -7), (-9, 50, 2), (-17, 30, 3), (-26, 11, 5), (-34, 1, 8)), 7.6, bark),
        (((2, 60, -7), (10, 47, 2), (13, 27, 4), (24, 9, 6), (33, 0, 9)), 7.0, bark),
        (((0, 58, -6), (1, 42, 5), (-4, 25, 7), (3, 8, 9), (6, -2, 12)), 6.2, pale),
        (((-8, 48, 3), (-5, 34, 6), (-14, 17, 8), (-13, 3, 12), (-19, -2, 14)), 3.6, pale),
        (((9, 44, 3), (20, 32, 4), (24, 21, 3), (35, 15, 2), (37, 5, 3)), 3.4, bark),
    )
    for path, thick, tone in roots:
        for i, (a, b) in enumerate(zip(path, path[1:])):
            m.limb(a, b, thick * (1 - 0.17 * i), thick * (1 - 0.17 * (i + 1)), tone, blend=2)
    leaf = Material("green", shift=0.06)
    for x, y, z, r in ((-12, 53, 5, 4.4), (-21, 28, 6, 3.4), (13, 40, 7, 3.8), (4, 30, 10, 2.8), (25, 14, 9, 3.4), (-29, 9, 9, 3.2)):
        m.ball((x, y, z), (r, r * 0.6, r * 0.7), leaf, blend=1.5)
    cap = Material("orange", gloss=0.3, shift=0.04)
    for x, y, z, size in ((-7, 3, 15, 1.0), (-2, 1.4, 16, 0.7), (20, 2, 14, 0.9)):
        with m.push((x, y, z), scale=size):
            m.limb((0, -3, 0), (0, 5, 0), 1.7, 1.4, Material("bone", shift=0.04))
            m.ball((0, 6.0, 0), (5.0, 3.2, 4.6), cap)
            m.ball((-1.6, 7.6, 3.0), 1.0, Material("bone", shift=0.2))
    rock(m, (-22, 0, 14), 5.4, stone, 51)
    rock(m, (14, 0, 15), 4.4, stone, 52)
    return m


def seated_cat():
    """Gata sentada, de coleira de ouro, a dona do templo antes do mato."""
    m = Model()
    stone = aged("moss_floor", 0.14, "green", 0.0, 0.9)
    base = plinth(m, 17.4, aged("moss_floor", -0.04, "green", 6.0, 2.7), 12.0)
    m.push((0, base, -1))
    for side in (-1, 1):
        m.ball((side * 7.4, 7.6, -2), (6.4, 8.6, 8.6), stone, blend=2)
        m.limb((side * 4.6, 24.0, 5.0), (side * 4.6, 2.6, 7.8), 3.4, 2.9, stone, blend=2)
        m.ball((side * 4.6, 2.0, 9.6), (3.8, 2.2, 4.4), stone, blend=1)
    m.limb((0, 9.0, -2), (0, 29.0, 1.4), 9.6, 5.8, stone, blend=3)
    m.limb((0, 28.0, 1.0), (0, 37.0, 1.6), 5.4, 4.8, stone, blend=3)
    m.ring((0, 30.0, 1.8), 6.4, 2.0, Material("gold", shift=-0.08), rot=(14, 0, 0))
    m.ball((0, 26.0, 8.0), 2.2, Material("gold", shift=-0.04))
    with m.push((0, 42.4, 2.6)):
        m.ball((0, 0, 0), (9.6, 8.0, 8.0), stone, blend=2)
        m.ball((0, -2.6, 6.8), (4.4, 3.2, 3.6), stone, blend=2)
        m.ball((0, -1.2, 10.2), (1.5, 1.1, 1.0), Material("moss_wall", shift=-0.2))
        m.limb((-5.6, 5.0, -1), (-8.0, 16.4, -2), 4.4, 0.9, stone, blend=2)
        # A outra orelha se perdeu.
        m.limb((5.6, 5.0, -1), (6.8, 9.6, -1.6), 4.4, 3.2, stone, blend=2)
        for side, name in ((-1, ["kk..", ".kkk"]), (1, ["..kk", "kkk."])):
            m.stamp((side * 4.4, 1.2, 7.0), name, {"k": "#1f2c30"}, (side * 0.3, 0, 1), depth=7)
    m.limb((8.0, 4.0, -4), (14.4, 3.0, 4), 3.0, 2.8, stone, blend=1)
    m.limb((14.4, 3.0, 4), (9.0, 2.4, 11), 2.8, 2.2, stone, blend=1)
    m.pop()
    ivy(m, ((-15.0, 13, 12), (14.0, 13, 8)), 15.0)
    tuft(m, (-14, 0, 12), 9.0, 7, 8)
    return m
