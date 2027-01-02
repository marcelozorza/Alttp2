"""Pedaços de parede: tijolo, pedra, lasca, tábua e chapa de ferro. E o que segura uma
parede rachada: as tábuas pregadas e, na mais forte, as chapas de ferro."""

import math

import numpy as np

from ..ground import T, fbm
from ..sdf import Material, Model
from .doors import GOLD, IRON, up
from .props import grain

PLANK = grain("wood", shift=0.11, axis=0, strength=0.20)
BOLT = Material("iron", gloss=1.0, shift=0.18)
# Quanto a tábua passa da parede vista de lado, para cada sala.
OVERHANG = 12
# A face de uma parede de lado, vista de cima: o pé fica na borda da casa, e ela se inclina
# um pouco para dentro. As colunas dizem para onde vão o comprimento, a altura e a frente.
TILT = math.radians(13)
WEST_FACE = np.array([[0, math.cos(TILT), -math.sin(TILT)], [0, math.sin(TILT), math.cos(TILT)], [1, 0, 0]])
EAST_FACE = np.array([[0, -math.cos(TILT), math.sin(TILT)], [0, math.sin(TILT), math.cos(TILT)], [-1, 0, 0]])
# As chapas por comprimento em casas, de frente e de lado: o meio, ao longo da face e a
# partir do chão, metade de cada lado, a inclinação e o tom. A última fica por cima.
PLATES = {
    2: ((-25, 19.5, 22, 14.0, -5, 0.0), (26, 17.5, 21, 14.5, 4, -0.05), (1, 18.0, 19, 15.0, 2, 0.05)),
    1: ((0, 26.0, 21, 8.5, -7, -0.04), (0, 11.5, 21.5, 9.5, 4, 0.04)),
}
SIDE_PLATES = {
    2: ((-27, 10.5, 19, 8.0, -5, 0.0), (28, 10.5, 18, 8.0, 5, -0.05), (0, 11.0, 17, 8.8, 3, 0.05)),
    1: ((-8, 11.0, 14, 7.8, -7, -0.04), (9, 10.0, 13, 8.2, 6, 0.04)),
}


def _brick(m, s, material, rng):
    m.box((0, 0, 0), (s, s * 0.55, s * 0.62), material, round=s * 0.10)
    at = (s * rng.uniform(-0.35, 0.35), s * 0.12, s * rng.uniform(-0.1, 0.1))
    m.box(at, (s * 0.62, s * 0.52, s * 0.60), material, rot=tuple(rng.uniform(-16, 16, 3)), round=s * 0.12)


def _rock(m, s, material, rng):
    m.stone((0, 0, 0), rng.uniform(0.88, 1.12, 3) * s * (1.1, 0.86, 0.96), material, tuple(rng.uniform(0, 360, 3)))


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


def _coated(coat, size):
    """A cobertura de uma face só, na rampa dada, com a beira roída."""

    def paint(local, _model, _part):
        x, y, z = local[:, 0], local[:, 1], local[:, 2]
        rough = np.sin(x * 2.3 + z * 1.1) + np.sin(z * 2.9 - x * 0.7)
        return {coat: y > size * (0.26 + 0.07 * rough)}, np.zeros(len(local), np.float32)

    return paint


def chunk(shape, ramp, size, seed, turn, coat=None):
    """Pedaço que gira no ar. turn de 0 a 1 dá uma volta. coat é a rampa do que cobria a parede,
    que sobra numa face dele."""
    rng = np.random.default_rng(seed)
    if shape in ("planks", "board"):
        material = grain(ramp, shift=-0.03 if shape == "planks" else 0.04, axis=0)
    else:
        material = Material(ramp, shift=-0.05, gloss=0.12, paint=coat and _coated(coat, size))
    m = Model()
    m.push((0, 0, 0), (rng.uniform(-40, 40), rng.uniform(0, 360), rng.uniform(-40, 40)))
    m.push((0, 0, 0), (360 * turn, 0, 0))
    SHAPES[shape](m, size, material, rng)
    return m


def boards(w):
    """Tábuas pregadas: um xis na frente."""
    return _crossed(w * T / 2 - 4, 20 if w > 1 else 19, 18.5)


def side_boards(h):
    """As mesmas tábuas na parede vista de lado. Cada face só tem meia casa na tela, e um xis em cada
    uma parecia um feixe de varas. Um só cruza a parede inteira e sai dela para as duas salas."""
    return _crossed(T / 2 + OVERHANG, h * T - 14, h * T / 2)


def _crossed(half, rise, middle):
    """Um xis de duas tábuas: metade da largura dele, a altura e o meio, em pixels da tela."""
    m = Model()
    for i, side in enumerate((-1, 1)):
        with m.push((0, up(middle), 2.2 + i * 2.6), (0, 0, side * math.degrees(math.atan2(up(rise), half * 2)))):
            _nailed(m, PLANK, math.hypot(half, up(rise) / 2), 4.4, 1.5)
    return m


def _nailed(m, material, half, wide, thick):
    m.box((0, 0, 0), (half, wide, thick), material, round=0.8)
    for s in (-1, 1):
        for y in (-0.42, 0.42):
            m.ball((s * (half - 4.5), y * wide, thick), 1.25, IRON)


def plates(w):
    """Chapas de ferro rebitadas, uma por cima da outra, na parede vista de frente."""
    m = Model()
    _bolted(m, PLATES[w], up(1.0))
    return m


def side_plates(h):
    """As mesmas chapas nas duas faces da parede vista de lado, de cima."""
    m = Model()
    for turn, x in ((WEST_FACE, -T / 2), (EAST_FACE, T / 2)):
        with m.push((x, 0, 0), turn):
            _bolted(m, SIDE_PLATES[h], 1.0)
    return m


def _bolted(m, spots, tall):
    for i, (x, y, long, high, turn, tone) in enumerate(spots):
        with m.push((x, y * tall, 1.6 + 1.9 * i), (0, 0, turn)):
            top = i == len(spots) - 1
            m.box((0, 0, 0), (long, high * tall, 1.6), _worn_iron(41 + i * 7, tone, 13.0 * top), round=1.0)
            for along in (-1, 0, 1) if long > 18 else (-1, 1):
                for side in (-1, 1):
                    at = along * (long - 3.4), side * (high - 3.0) * tall, 1.5
                    m.ball(at, (1.9, 1.9 * tall, 1.4), BOLT)


def _worn_iron(seed, tone, blast):
    """Ferro com manchas e ferrugem. blast é o raio da marca de uma explosão que só
    amassou a chapa: ela diz que ali é preciso uma mais forte."""

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        at = tuple(np.floor(v + 480).astype(int) % 96 for v in (y, x))
        rust = fbm((96, 96), (7, 12), seed + 5, 2)[at] > 0.70
        value = (fbm((96, 96), 12, seed, 3)[at] - 0.5) * 0.18 - 0.20 * rust
        if blast:
            far = np.hypot(x, y) / blast * (0.65 + 0.7 * fbm((96, 96), 8, 47, 2)[at])
            # O amassado: sombra do lado da luz e brilho do outro.
            slope = (0.55 * x - 0.8 * y) / blast * 0.7
            value += np.where(far < 0.6, slope * np.sqrt(np.clip(1 - far / 0.6, 0, 1)), 0) - 0.36 * np.exp(-(far**2) * 1.5)
            rust &= far > 1.1
        return {"orange": rust}, value.astype(np.float32)

    return Material("iron", gloss=0.30, shift=0.02 + tone, paint=paint)
