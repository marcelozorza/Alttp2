"""Itens e o que eles soltam: bomba, osso, bumerangue, foguete, relíquia,
ponta da guia e os ícones."""

import math

import numpy as np

from ..sdf import Material, Model

IRON = Material("iron", gloss=0.9, shift=-0.12)
STEEL = Material("steel", gloss=0.8, shift=0.05)
GOLD = Material("gold", gloss=0.7, shift=0.03)
RED = Material("red", gloss=0.7, shift=0.02)
HOT = Material("red", glow=0.72)
ROPE = Material("tan", shift=0.05)
BONE = Material("bone", shift=0.10, gloss=0.3)
BURNT = Material("orange", shift=0.16, gloss=0.3)
SPARK = Material("fire", glow=0.99)
EMBER = Material("fire", glow=0.70)


def spark(m, at, t, size=3.0):
    """Faísca de pavio, com pontas que giram."""
    with m.push(at, (0, 0, 90 * t)):
        for i in range(4):
            a = i * math.tau / 4
            long = size * (1.5 if (i + int(t * 4)) % 2 else 0.9)
            m.limb((0, 0, 0), (math.cos(a) * long, math.sin(a) * long, 0), size * 0.38, 0.4, EMBER)
        m.ball((0, 0, 0.6), size * 0.55, SPARK)


def bomb(t, shell=IRON, lit=True, swell=0.0):
    m = Model()
    m.push(scale=1.0 + swell)
    m.ball((0, 9.6, 0), (9.6, 9.6, 9.6), shell)
    m.push((0, 9.6, 0), (12, 0, -22))
    m.cylinder((0, 9.8, 0), 3.8, 1.8, STEEL, round=0.6)
    m.limb((0, 11.4, 0), (0.6, 14.6, 0), 1.2, 1.1, ROPE)
    m.limb((0.6, 14.6, 0), (3.2, 16.8, 0), 1.1, 1.0, ROPE, blend=1)
    if lit:
        spark(m, (4.0, 17.6, 1.0), t)
    m.pop()
    m.pop()
    return m


def _knobs(m, at, along, r, material):
    """As duas bolinhas da ponta de um osso."""
    x, y = along
    for s in (-1, 1):
        m.ball((at[0] + x * r * 0.35 - y * s * r * 0.95, at[1] + y * r * 0.35 + x * s * r * 0.95, 0), r * 1.12, material)


def bone(t=0.0, material=BONE):
    """Ossinho de vida, inclinado, balançando de leve."""
    m = Model()
    m.push((0, 8.4, 0), (0, 0, 35 + 8 * math.sin(t * math.tau)))
    m.limb((-6.4, 0, 0), (6.4, 0, 0), 2.7, 2.7, material)
    _knobs(m, (-6.8, 0), (-1, 0), 3.0, material)
    _knobs(m, (6.8, 0), (1, 0), 3.0, material)
    m.pop()
    return m


def boomerang(t, material=BONE):
    """Osso em ele, que gira no plano da tela."""
    m = Model()
    m.push((0, 0, 0), (0, 0, -360 * t - 45))
    m.push((-3.0, -3.0, 0))
    m.limb((0, 0, 0), (9.6, 0, 0), 3.0, 2.5, material)
    m.limb((0, 0, 0), (0, 9.6, 0), 3.0, 2.5, material, blend=2)
    _knobs(m, (9.8, 0), (1, 0), 2.7, material)
    _knobs(m, (0, 9.8), (0, 1), 2.7, material)
    m.pop()
    m.pop()
    return m


def rocket(t):
    """Bomba voadora, de bico para a frente do modelo."""
    m = Model()
    m.push((0, 0, 0), (0, 0, 90 * t))
    m.ball((0, 0, 0), (8.6, 8.6, 9.6), IRON)
    m.limb((0, 0, 7.0), (0, 0, 13.0), 4.6, 1.2, RED)
    m.push((0, 0, -9.0), (90, 0, 0))
    m.cylinder((0, 0, 0), 4.6, 2.0, STEEL, round=0.6)
    m.pop()
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        m.box((math.cos(a) * 8.0, math.sin(a) * 8.0, -8.0), (3.6, 0.9, 3.6), GOLD, rot=(0, 0, math.degrees(a)), round=0.4)
    m.pop()
    return m


def collar_tip():
    """Coleira na ponta da guia: argola rosa com a medalha de ouro."""
    m = Model()
    pink = Material("pink", gloss=0.5)
    m.push((0, 0, 0), (62, 0, 0))
    m.ring((0, 0, 0), 6.8, 2.2, pink)
    m.pop()
    for i in range(6):
        a = i / 6 * math.tau
        m.ball((math.cos(a) * 6.8, math.sin(a) * 3.2 - 1.0, math.sin(a) * -6.0), 0.9, GOLD)
    m.ball((0, -6.0, 6.0), 2.6, GOLD)
    return m


WHITE_FUR = Material("fur", shift=0.14, gloss=0.2)
PAD = Material("pink", shift=0.10, gloss=0.5)


def paw(t=0.0, turn=True):
    """Relíquia: a pata branca do Giorgino, com as almofadas rosas."""
    m = Model()
    m.push((0, 15, 0), (0, 26 * math.sin(t * math.tau) if turn else 0, 0))
    m.ball((0, -2.6, 0), (12.0, 10.6, 5.6), WHITE_FUR)
    m.limb((0, -8, -0.5), (0, -14, -1), 7.6, 6.4, WHITE_FUR, blend=4)
    for x, y, r in ((-11.4, 5.0, 4.9), (-4.4, 11.0, 5.3), (4.4, 11.0, 5.3), (11.4, 5.0, 4.9)):
        m.ball((x, y, 0), (r, r * 1.25, 4.8), WHITE_FUR, blend=2)
        m.ball((x, y + 0.4, 4.0), (r * 0.62, r * 0.80, 1.9), PAD)
    m.ball((0, -4.0, 4.4), (7.0, 5.2, 2.6), PAD)
    m.ball((-4.2, -6.4, 4.2), (3.6, 3.2, 2.2), PAD, blend=2)
    m.ball((4.2, -6.4, 4.2), (3.6, 3.2, 2.2), PAD, blend=2)
    m.push((0, -13.4, -1), (0, 0, 0))
    m.ring((0, 0, 0), 6.8, 1.7, GOLD)
    m.pop()
    m.pop()
    return m
