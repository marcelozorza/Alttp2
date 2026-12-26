"""Caixote de ripas com um osso marcado na frente, e as tábuas dele quando quebra."""

import math

from .. import fx
from ..sdf import Material, Model
from .props import grain

# Quadro, meio do pé e as medidas: metade da largura, a altura e a fundura.
CELL, FOOT = (96, 84), (48, 69)
WIDE, TALL, DEEP = 20.0, 28.0, 24.0
# O escuro de dentro aparece entre as ripas, e é ele que diz que o caixote é frágil.
INSIDE = Material("coat", shift=-0.6)
MARK = Material("bone", shift=0.10, contrast=0.6)
NAIL = Material("iron", gloss=0.9, shift=0.10)
# As ripas da frente: o meio, metade da altura, a inclinação e o tom. A do meio leva o osso.
FRONT = ((-0.6, 4.0, 3.0, -1.6, 0.02), (0.6, 14.2, 5.0, 0.8, 0.10), (-0.4, 24.0, 2.6, -1.0, 0.05))
MARKED = 1
# As de cima: a fundura, o giro e o tom.
TOP = ((-3.2, 1.2, -0.02), (-12.4, -1.6, -0.08), (-21.4, 0.8, -0.04))
# A fundura das duas estacas de cada lado.
POSTS = (-1.4, 1.4 - DEEP)
# Os ticks em que as tábuas chegam ao chão, que são os do som delas (audio/sfx.gd), e a queda.
FALLS = (14, 18, 23)
GRAVITY = 0.62
SPLINTERS = 9


def _wood(tone, axis=0):
    return grain("wood", shift=tone, axis=axis, strength=0.12)


def _slat(m, half, tall, tone, nails=(-1, 1)):
    m.box((0, 0, 0), (half, tall, 1.2), _wood(tone), round=0.6)
    for side in nails:
        m.ball((side * (half - 2.4), 0.2, 1.3), 1.05, NAIL)


def _plank(m, half, tone):
    m.box((0, 0, 0), (half, 1.2, 3.1), _wood(tone), round=0.6)


def _post(m):
    m.box((0, 0, 0), (2.2, TALL / 2, 1.8), _wood(-0.10, axis=1), round=0.6)


def _bone(m, side=0):
    """O osso da marca, ou a metade dele de um lado."""
    m.limb((-6.2 if side <= 0 else 0.4, 0, 1.7), (6.2 if side >= 0 else -0.4, 0, 1.7), 1.8, 1.8, MARK)
    for end in (-1, 1) if side == 0 else (side,):
        for knob in (-2.2, 2.2):
            m.ball((end * 7.2, knob, 1.7), (2.6, 2.6, 1.2), MARK)


def crate():
    m = Model()
    m.box((0, TALL / 2 - 0.6, -DEEP / 2 - 1), (WIDE - 2.6, TALL / 2 - 1.4, DEEP / 2 - 2.4), INSIDE)
    for x in (2.2 - WIDE, WIDE - 2.2):
        for z in POSTS:
            with m.push((x, TALL / 2, z)):
                _post(m)
    for i, (x, y, tall, lean, tone) in enumerate(FRONT):
        with m.push((x, y, 1.2), (0, 0, lean)):
            _slat(m, WIDE, tall, tone)
            if i == MARKED:
                _bone(m)
    for z, yaw, tone in TOP:
        with m.push((0, TALL + 0.9, z), (0, yaw, 0)):
            _plank(m, WIDE + 0.6, tone)
    return m


def _fly(m, tick, at, speed, fall, spin, draw):
    """Um pedaço que voa de at e chega deitado ao chão no tick fall. speed é o que ele anda
    por tick para o lado e para a frente, e spin, o que ele gira no caminho."""
    t = min(tick, fall)
    rise = (1.4 - at[1]) / fall + GRAVITY * fall / 2
    spot = (at[0] + speed[0] * t, at[1] + rise * t - GRAVITY * t * t / 2, at[2] + speed[1] * t)
    with m.push(spot, tuple(angle * t / fall for angle in spin)):
        draw(m)


def burst(tick):
    """As tábuas no ar e, depois de FALLS, no chão. Cada ripa quebra ao meio, e a marca cai
    virada para baixo, para o osso que saiu ser o único à vista."""
    m = Model()
    luck = iter(fx.scatter(16, 11))
    for i, (x, y, tall, _lean, tone) in enumerate(FRONT):
        for side in (-1, 1):
            a, b, c, d = next(luck)

            def slat(m, side=side, tall=tall, tone=tone, marked=i == MARKED):
                _slat(m, WIDE / 2 - 0.5, tall, tone, (side,))
                if marked:
                    with m.push((-side * WIDE / 2, 0, 0)):
                        _bone(m, side)

            speed = (side * (0.45 + 0.85 * a), 0.25 + 0.85 * b)
            _fly(m, tick, (x + side * WIDE / 2, y, 1.2), speed, FALLS[int(c > 1 / 3)], (90, side * (8 + 60 * d), 0), slat)
    for z, _yaw, tone in TOP:
        for side in (-1, 1):
            a, b, c, d = next(luck)
            speed = (side * (0.12 + 0.95 * a), 0.55 * b - 0.45)
            spin = (360 if d > 0.5 else -360, side * (15 + 80 * d), side * 360 * (c > 0.6))
            draw = lambda m, tone=tone: _plank(m, WIDE / 2 - 0.4, tone)
            _fly(m, tick, (side * WIDE / 2, TALL + 0.9, z), speed, FALLS[1 + int(c > 1 / 3)], spin, draw)
    for side in (-1, 1):
        for i, z in enumerate(POSTS):
            a, b, c, _d = next(luck)
            speed = (side * (0.15 + 0.7 * a), 0.8 * b - 0.45)
            _fly(m, tick, (side * (WIDE - 2.2), TALL / 2, z), speed, FALLS[1 - i], (0, side * (10 + 70 * c), -side * 90), _post)
    for i, (a, b, c, d) in enumerate(fx.scatter(SPLINTERS, 5)):
        way = (i + a * 0.6) / SPLINTERS * math.tau
        speed = (math.cos(way) * (0.9 + 0.7 * b), math.sin(way) * (0.7 + 0.5 * b))
        draw = lambda m, tone=0.14 if i % 2 else -0.02: m.box((0, 0, 0), (3.4, 0.7, 0.9), _wood(tone), round=0.3)
        _fly(m, tick, (0, 14, -6), speed, FALLS[int(i % 3 == 1)], (300 * a, 360 * d, 0), draw)
    return m
