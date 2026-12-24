"""Objetos das salas: baú, caixa, bloco pesado, estaca, totem e os mecanismos
que ficam de pé no chão."""

import math

import numpy as np

from ..sdf import Material, Model
from .doors import KEYHOLE, deep
from .props import grain

IRON = Material("iron", gloss=0.4, shift=0.03)
DARK_IRON = Material("iron", shift=-0.12)
STEEL = Material("steel", gloss=0.8, shift=0.04)
GOLD = Material("gold", gloss=0.7, shift=0.03)
RED = Material("red", gloss=0.35, shift=0.0)
DARK = Material("coat", shift=-0.3)
STONE = Material("slate", shift=0.05, gloss=0.1)
STONE_LOW = Material("slate", shift=-0.08)
STONE_LIGHT = Material("slate", shift=0.16)
WOOD = grain("wood", shift=0.02, axis=0)
WOOD_UP = grain("wood", shift=0.0, axis=1)
WOOD_DEEP = grain("wood", shift=-0.02, axis=2)
GLOW_GOLD = Material("gold", glow=0.95)
WARM = Material("gold", glow=0.72)
COAL = Material("iron", shift=-0.27)
LID = Material("red", gloss=0.35, shift=-0.12)
LINING = Material("red", glow=0.17, paint=lambda local, _point, _part: ({}, local[:, 2] * 0.012))
MOUTH = Material("coat", shift=-0.6)
EMBER = Material("fire", glow=0.62)

PAW = [
    "..kk..kk..",
    "..kk..kk..",
    "k........k",
    "kk.kkkk.kk",
    "k.kkkkkk.k",
    "..kkkkkk..",
    "..kkkkkk..",
    "...kkkk...",
]


def chest(t, full=True):
    """Baú vermelho de cantos de ouro. t é quanto a tampa abriu, de 0 a 1, e
    full acende o brilho do que há dentro."""
    m = Model()
    wide, half, z = 20.0, 13.5, -13.5
    m.box((0, 8.6, z), (wide, 8.6, half), RED, round=1.6)
    for x in (-wide + 2.4, wide - 2.4):
        m.box((x, 8.6, z), (3.0, 9.2, half + 0.8), GOLD, round=1.2)
    m.box((0, 1.8, z), (wide + 0.6, 1.8, half + 0.8), GOLD, round=0.9)
    if t > 0:
        m.box((0, 16.6, z), (wide - 3.0, 1.2, half - 2.6), MOUTH)
        if t > 0.5 and full:
            m.ball((0, 16.0, z), (11, 3.4, 7), WARM)
    m.box((0, 16.2, z + half - 0.6), (wide, 1.7, 1.5), GOLD, round=0.7)
    # Tampa arredondada, com a dobradiça atrás.
    with m.push((0, 17.4, z - half + 1), (-112 * t, 0, 0)):
        m.vault((0, 0.6, half - 1), wide, half + 0.2, LID, round=1.4)
        for x in (-wide + 2.4, wide - 2.4):
            m.vault((x, 0.4, half - 1), 3.0, half + 1.0, GOLD, round=1.0)
        if t > 0:
            # Por dentro, o forro escuro, com a moldura de ouro em volta.
            for edge in (0.4, 2 * half - 2.4):
                m.box((0, 0.8, edge), (wide, 1.2, 1.6), GOLD, round=0.6)
            m.box((0, 0.9, half - 1), (wide - 5.4, 1.0, half - 2.6), LINING)
        else:
            m.box((0, -3.6, half - 1), (wide - 1, 3.8, half - 1), RED)
        m.box((0, 0.6, 2 * half - 1.2), (4.8, 5.6, 1.9), GOLD, round=1.3)
        if t < 0.3:
            m.stamp((0, 0.0, 2 * half + 1.6), KEYHOLE, {"k": "#120d18"}, depth=7)
    return m


def crate():
    """Caixa leve de ripas, com cantoneiras."""
    m = Model()
    wide, tall, half = 22.4, 14.6, 13.0
    m.box((0, tall, -half), (wide - 1.5, tall - 1, half - 1.5), WOOD, round=0.6)
    for y in (3.0, 2 * tall - 3.0):
        m.box((0, y, -0.8), (wide, 2.8, 1.8), WOOD, round=0.8)
        m.box((0, y, -2 * half + 0.8), (wide, 2.8, 1.8), WOOD, round=0.8)
    for x in (-wide + 2.6, wide - 2.6):
        m.box((x, tall, -0.6), (2.8, tall, 2.2), WOOD_UP, round=0.8)
        m.box((x, 2 * tall - 1.0, -half), (2.8, 1.8, half), WOOD_DEEP, round=0.8)
    m.box((0, tall, -0.4), (2.6, 21.5, 1.4), WOOD_UP, rot=(0, 0, 54), round=0.7)
    for x in (-wide + 2.6, wide - 2.6):
        for y in (3.0, 2 * tall - 3.0):
            m.ball((x, y, 2.0), 1.2, IRON)
    return m


def _inlay(local, _model, _part):
    """Moldura rebaixada igual nas seis faces do bloco pesado."""
    a = np.sort(np.abs(local), axis=1)
    mid = a[:, 1]
    groove = (mid > 13.4) & (mid < 15.6)
    center = np.abs(a[:, 0]) + mid < 8.4
    ring = (np.abs(a[:, 0]) + mid < 10.6) & ~center
    shift = np.where(groove, -0.22, 0.0) + np.where(ring, -0.24, 0.0)
    return {"red": center}, shift.astype(np.float32) + np.where(center, 0.10, 0).astype(np.float32)


BLOCK = Material("slate", shift=0.02, gloss=0.15, paint=_inlay)


def heavy_block(progress=0.0, axis="side"):
    """Cubo de pedra com a mesma face dos seis lados. No tombo ele gira sobre a
    aresta. O corpo anda em linha reta, e o modelo leva só a diferença."""
    m = Model()
    half = 21.5
    turn = progress * math.pi / 2
    rise = half * (math.cos(turn) + math.sin(turn))
    along = (1 - (math.cos(turn) - math.sin(turn))) * 0.5 - progress
    ahead = along * 48
    sign = -1 if axis == "up" else 1
    at = (ahead, rise, -half) if axis == "side" else (0, rise, -half + deep(ahead) * sign)
    rot = (0, 0, -90 * progress) if axis == "side" else (90 * progress * sign, 0, 0)
    with m.push(at, rot):
        m.box((0, 0, 0), (half, half, half), BLOCK, round=2.6)
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    m.ball((x * (half - 3.2), y * (half - 3.2), z * (half - 3.2)), 5.0, IRON)
    return m


def stake():
    """Poste de madeira com argola de ferro."""
    m = Model()
    z = -7
    m.cylinder((0, 1.8, z), 13.0, 1.8, STONE, round=1.2)
    for i in range(3):
        a = math.radians(-60 + 60 * i)
        m.limb((math.sin(a) * 6.0, 8.0, z + math.cos(a) * 6.0), (math.sin(a) * 12.0, 2.6, z + math.cos(a) * 9.0), 3.0, 2.2, WOOD_UP, blend=1.5)
    m.cylinder((0, 20, z), 7.8, 18.6, WOOD_UP, top=7.0, round=1.2)
    m.cylinder((0, 39.4, z), 6.2, 0.8, Material("tan", shift=0.10), round=0.4)
    m.cylinder((0, 33.4, z), 8.2, 2.0, IRON, round=0.8)
    m.cylinder((0, 23, z), 8.6, 2.0, IRON, round=0.8)
    m.ball((0, 23, z + 8.8), 2.6, IRON)
    m.ring((0, 16.6, z + 10.2), 6.0, 1.7, STEEL, rot=(78, 0, 0))
    return m


def save_stone(lit=0.0):
    """Totem com a pata gravada. Aceso, a pata e a bacia brilham em ouro."""
    m = Model()
    z = -8
    m.box((0, 2.2, z), (19, 2.2, 13), STONE_LOW, round=1.4)
    m.box((0, 6.0, z), (15.5, 2.4, 9.5), STONE, round=1.4)
    m.box((0, 25, z), (12.5, 18, 5.6), STONE_LIGHT, round=2.4)
    m.cylinder((0, 43, z), 12.6, 5.6, STONE_LIGHT, rot=(90, 0, 0), round=2.2)
    m.ring((0, 43, z + 4.4), 9.4, 1.5, GOLD if not lit else GLOW_GOLD, rot=(90, 0, 0))
    m.box((0, 17, z + 5.0), (8.6, 1.4, 1.3), GOLD, round=0.6)
    m.box((0, 12.6, z + 5.0), (8.6, 1.4, 1.3), GOLD, round=0.6)
    color = {"k": "#fff4b8" if lit > 0.5 else "#fbd45e" if lit else "#282f4a"}
    m.stamp((0, 42.4, z + 8), PAW, color, depth=9)
    m.stamp((0, 28.4, z + 8), ["..k..", ".kkk.", "kkkkk", ".kkk.", "..k.."], color, depth=9)
    for x in (-15.5, 15.5):
        m.ball((x, 6.6, z + 6), (3.4, 2.4, 3.0), Material("green", shift=0.0))
    return m


def _facets(turn):
    """Seis faces que giram: o tom de cada uma vem de para onde ela olha."""

    def paint(local, _model, _part):
        angle = np.arctan2(local[:, 0], local[:, 2]) / math.tau * 6 + turn
        side = np.floor(angle)
        toward = (side + 0.5 - turn) * math.tau / 6
        shift = 0.24 * np.cos(toward + 0.9) - 0.04
        edge = (angle - side) < 0.10
        return {}, (shift + np.where(edge, 0.24, 0.0)).astype(np.float32)

    return paint


def crystal(t, lit=False):
    """Gema lapidada que gira devagar sobre o pedestal. Azul ou laranja, a cor
    da barreira que está aberta."""
    m = Model()
    z = -8
    gem = Material("orange" if lit else "blue", shift=-0.12, gloss=0.6, contrast=0.6, paint=_facets(t))
    m.box((0, 2.4, z), (13, 2.4, 9.5), STONE_LOW, round=1.4)
    m.cylinder((0, 8, z), 8.4, 4.2, STONE, top=6.6, round=1.0)
    m.cylinder((0, 13.4, z), 9.4, 1.6, GOLD, round=0.9)
    lift = 1.2 * math.sin(t * math.tau)
    m.cylinder((0, 24.0 + lift, z), 1.6, 9.0, gem, top=11.6)
    m.cylinder((0, 42.4 + lift, z), 11.6, 9.4, gem, top=0.6)
    return m


def eye_switch(t):
    """Olho de pedra numa coluna: t é quanto a pálpebra abriu."""
    m = Model()
    z = -8
    m.box((0, 2.2, z), (13, 2.2, 9.5), STONE_LOW, round=1.4)
    m.cylinder((0, 10, z), 7.4, 7.0, STONE, top=6.0, round=0.8)
    m.ball((0, 28, z), (14.6, 13.6, 11.0), STONE)
    lid = 1.0 - t
    white = Material("purple", shift=0.36, gloss=0.8, contrast=0.6) if t > 0.3 else STONE_LOW
    m.ball((0, 28, z + 5.4), (9.8, 8.0 * max(0.18, t), 8.0), white)
    if t > 0.3:
        m.ball((0, 28, z + 11.4), (4.2, 4.2 * min(1.0, t + 0.2), 2.8), Material("magenta", glow=0.62))
        m.ball((0, 28, z + 13.4), (1.6, 3.2 * t, 1.4), Material("coat", shift=-0.4))
    if lid > 0.1:
        m.ball((0, 28 + 7 * t, z + 5.0), (11.4, 8.6 * lid + 1.0, 8.0), STONE_LIGHT)
        # A fenda da pálpebra, em arco para baixo.
        low = 26.0 - 2.5 * lid
        for s in (-1, 1):
            m.limb((0, low - 1.6, z + 12.6), (s * 6.4, low - 0.4, z + 10.8), 1.0, 1.0, DARK)
            m.limb((s * 6.4, low - 0.4, z + 10.8), (s * 10.6, low + 2.4, z + 7.6), 1.0, 0.8, DARK)
    # Sobrancelha de pedra.
    m.limb((-11, 37, z + 6), (0, 40.4, z + 8.4), 2.4, 2.8, STONE_LIGHT, blend=2)
    m.limb((0, 40.4, z + 8.4), (11, 37, z + 6), 2.8, 2.4, STONE_LIGHT, blend=2)
    return m


def brazier(lit):
    """Braseiro de ferro no pé de pedra."""
    m = Model()
    z = -8
    m.cylinder((0, 1.8, z), 11.4, 1.8, STONE_LOW, round=1.2)
    m.cylinder((0, 7.2, z), 4.2, 4.6, STONE, top=5.6, round=0.6)
    m.cylinder((0, 16.2, z), 7.4, 4.6, IRON, top=13.0, round=1.2)
    m.cylinder((0, 21.4, z), 14.0, 1.6, GOLD, round=0.8)
    m.cylinder((0, 22.8, z), 11.6, 0.8, EMBER if lit else Material("iron", shift=-0.30))
    live = Material("fire", glow=0.40)
    for i, (x, d) in enumerate(((-6, 2), (1, -3), (6, 3), (-1, 5), (-3, -3), (7, -2))):
        m.box((x, 23.4, z + d), (2.7, 1.9, 2.5), live if lit and i % 3 else COAL, rot=(12 * i, 40 * i, 9 * i), round=0.9)
    return m


BLADES = ("red", "gold", "teal", "purple")


def pinwheel(t):
    """Cata-vento de quatro pás coloridas numa vareta."""
    m = Model()
    z = -4
    m.ball((0, 1.4, z), (8.0, 3.4, 6.6), STONE)
    m.limb((0, 1, z), (0, 37, z), 1.9, 1.7, WOOD_UP)
    with m.push((0, 38, z + 4), (0, 0, -360 * t)):
        for i, ramp in enumerate(BLADES):
            paint = Material(ramp, shift=0.06, gloss=0.3)
            fold = Material(ramp, shift=-0.18)
            with m.push((0, 0, 0), (0, 0, 90 * i)):
                m.limb((0, 1, 0.4), (0, 15, 1.4), 1.6, 3.4, paint)
                m.limb((0, 15, 1.4), (6.6, 10.5, 2.4), 3.4, 2.6, paint, blend=2)
                m.limb((1.6, 3, 1.4), (6.6, 10.5, 2.4), 1.4, 2.4, fold, blend=1)
        m.ball((0, 0, 3.4), 3.0, GOLD)
    return m


def fan(t):
    """Ventilador: tambor de ferro com a hélice, virado para onde sopra."""
    m = Model()
    m.box((0, 2.4, 0), (15, 2.4, 11), STONE_LOW, round=1.4)
    m.box((0, 7.4, 0), (8, 4, 7), STONE, round=1.0)
    with m.push((0, 28, 0)):
        m.cylinder((0, 0, -2), 17.4, 6.4, IRON, rot=(90, 0, 0), round=1.6)
        m.ring((0, 0, 5.4), 15.6, 2.5, GOLD, rot=(90, 0, 0))
        m.cylinder((0, 0, 3.6), 13.6, 1.2, DARK, rot=(90, 0, 0))
        with m.push((0, 0, 6.0), (0, 0, -120 * t)):
            for i in range(3):
                with m.push((0, 0, 0), (0, 0, 120 * i)):
                    m.ball((1.6, 7.2, 0), (4.6, 7.0, 1.6), STEEL, rot=(0, 26, -12))
            m.ball((0, 0, 1.4), 3.2, GOLD)
        m.cylinder((0, 0, -9.6), 9.0, 3.0, DARK_IRON, rot=(90, 0, 0), round=1.4)
        # Seta de bronze no alto, no rumo do sopro.
        m.limb((0, 18.6, -9), (0, 18.6, 2), 1.7, 1.7, GOLD)
        m.cylinder((0, 18.6, 6), 5.0, 4.6, GOLD, rot=(90, 0, 0), top=0.5)
    return m


