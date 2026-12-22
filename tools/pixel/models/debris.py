"""Pedaços de parede: tijolo, pedra, lasca, tábua e chapa de ferro. E as
tábuas pregadas que seguram a parede mais forte."""

import math

import numpy as np

from ..sdf import Material, Model
from .doors import GOLD, IRON, deep, up
from .props import grain

PLANK = grain("wood", shift=0.03, axis=0, strength=0.20)
# Deitada no topo da parede, a tábua pega mais luz.
PLANK_FLAT = grain("wood", shift=-0.13, axis=0, strength=0.15)


def _brick(m, s, material, rng):
    m.box((0, 0, 0), (s, s * 0.55, s * 0.62), material, round=s * 0.10)
    at = (s * rng.uniform(-0.35, 0.35), s * 0.12, s * rng.uniform(-0.1, 0.1))
    m.box(at, (s * 0.62, s * 0.52, s * 0.60), material, rot=tuple(rng.uniform(-16, 16, 3)), round=s * 0.12)


def _rock(m, s, material, rng):
    for _ in range(3):
        at, half = rng.uniform(-0.28, 0.28, 3) * s, rng.uniform(0.5, 0.82, 3) * s
        m.box(tuple(at), tuple(half), material, rot=tuple(rng.uniform(-40, 40, 3)), round=s * 0.14)


def _splinter(m, s, material, _rng):
    thick = s * 0.36
    m.box((0, 0, 0), (s, thick * 0.45, thick), material, round=0.4)
    m.box((s * 0.9, 0, thick * 0.35), (s * 0.55, thick * 0.42, thick * 0.45), material, rot=(0, 8, 0), round=0.3)
    m.box((-s, 0, -thick * 0.4), (s * 0.5, thick * 0.42, thick * 0.5), material, rot=(0, -9, 0), round=0.3)


def _board(m, s, material, _rng):
    m.box((0, 0, 0), (s, s * 0.14, s * 0.34), material, round=0.5)
    m.box((s * 0.95, 0, s * 0.12), (s * 0.34, s * 0.13, s * 0.16), material, rot=(0, 10, 0), round=0.3)
    for z in (-0.12, 0.12):
        m.ball((-s * 0.72, s * 0.14, s * z), s * 0.09, IRON)


def _plate(m, s, material, rng):
    """Chapa rasgada, com uma ponta dobrada e os rebites."""
    m.box((0, 0, 0), (s, s * 0.10, s * 0.66), material, round=0.4)
    m.box((s * 0.95, s * 0.16, s * 0.1), (s * 0.42, s * 0.10, s * 0.50), material, rot=(0, rng.uniform(-8, 8), 24), round=0.4)
    for x, z in ((-0.7, -0.4), (-0.7, 0.4), (0.3, -0.4), (0.3, 0.4)):
        m.ball((s * x, s * 0.12, s * z), s * 0.12, GOLD)


SHAPES = {"bricks": _brick, "rock": _rock, "planks": _splinter, "board": _board, "plate": _plate}


def chunk(shape, ramp, size, seed, turn):
    """Pedaço que gira no ar. turn de 0 a 1 dá uma volta."""
    rng = np.random.default_rng(seed)
    if shape in ("planks", "board"):
        material = grain(ramp, shift=-0.03 if shape == "planks" else 0.04, axis=0)
    else:
        material = Material(ramp, shift=-0.05, gloss=0.12)
    m = Model()
    m.push((0, 0, 0), (rng.uniform(-40, 40), rng.uniform(0, 360), rng.uniform(-40, 40)))
    m.push((0, 0, 0), (360 * turn, 0, 0))
    SHAPES[shape](m, size, material, rng)
    return m


def boards(w, h):
    """Tábuas pregadas: um xis na frente e, na parede comprida, mais duas
    atravessadas no topo."""
    m = Model()
    half = w * 24 - 4
    rise = 20 if w > 1 else 19
    for i, side in enumerate((-1, 1)):
        with m.push((0, up(18.5), 2.2 + i * 2.6), (0, 0, side * math.degrees(math.atan2(up(rise), half * 2)))):
            _nailed(m, PLANK, math.hypot(half, up(rise) / 2), 4.4, 1.5)
    if h > 1:
        for y, turn in ((60, 5), (79, -6)):
            with m.push((0, up(36) + 1.5, -deep(y - 36)), (0, turn, 0)), m.push((0, 0, 0), (-90, 0, 0)):
                _nailed(m, PLANK_FLAT, half + 0.6, deep(4.4), 1.5)
    return m


def _nailed(m, material, half, wide, thick):
    m.box((0, 0, 0), (half, wide, thick), material, round=0.8)
    for s in (-1, 1):
        for y in (-0.42, 0.42):
            m.ball((s * (half - 4.5), y * wide, thick), 1.25, IRON)
