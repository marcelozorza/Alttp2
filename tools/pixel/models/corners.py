"""Os enfeites de canto que têm volume: escora, pedras, roldana, vassoura, lanças e o saco de
farinha. O canto é um Nook (tools/pixel/nook.py), e estes modelos ficam no lugar dele no
quadro."""

import math

import numpy as np

from .. import palette
from ..sdf import PITCH, Material, Model
from .props import GOLD, IRON, SACK, grain, rock

UP, DEEP = math.cos(PITCH), math.sin(PITCH)


def spot(nook, u, v, high=0.0):
    """Um ponto do chão do canto, a high do chão, nas medidas do modelo."""
    return np.array([nook.sx * u, high, nook.sy * v / DEEP])


def leant(nook, u, v, front=0.0):
    """Um ponto da parede, que se deita para fora: o que aparece em (u, v) do canto."""
    return np.array([nook.sx * u, -v / UP + front * DEEP / UP, front])


def timber(m, a, b, wide, material, roll=0.0):
    """Viga de quatro quinas entre dois pontos."""
    a, b = np.array(a, float), np.array(b, float)
    axis = b - a
    long = float(np.linalg.norm(axis))
    axis /= long
    side = np.cross(axis, (0, 0, 1.0))
    side = side / max(1e-6, np.linalg.norm(side)) if np.linalg.norm(side) > 1e-3 else np.array([1.0, 0, 0])
    front = np.cross(side, axis)
    turn = np.stack([side, axis, front], 1)
    with m.push((a + b) / 2, turn):
        m.box((0, 0, 0), (wide[0], long / 2, wide[1]), material, rot=(0, roll, 0), round=0.7)


def brace(nook):
    """Escora da mina: um esteio na dobra, uma viga no alto de cada parede e a mão
    francesa entre eles, com chapa e parafuso."""
    m, w = Model(), nook.wide
    wood = grain("wood", -0.15, axis=1)
    dark = grain("wood", -0.21, axis=1)
    timber(m, leant(nook, -w + 3, 5, 3), leant(nook, -w + 3, -36, 3), (3.4, 3.4), dark)
    timber(m, leant(nook, 2, -35, 5), leant(nook, -w + 1, -35, 5), (3.6, 3.6), wood)
    timber(m, leant(nook, 1, 3, 6), leant(nook, -w + 6, -33, 6), (4.0, 3.6), wood)
    timber(m, leant(nook, -w * 0.30, -13, 8), leant(nook, -3, -31, 7), (2.3, 2.0), dark)
    for u, v in ((-w + 5, -34), (-2, -34)):
        x, y, z = leant(nook, u, v, 10)
        m.box((x, y, z), (2.6, 2.6, 0.8), IRON, round=0.4)
        m.ball((x, y, z + 1.2), 1.1, Material("steel", shift=0.05))
    return m


def rocks(nook):
    """Pedra solta que rolou para o canto, com um ou outro grão de ouro."""
    m = Model()
    stone, pale = Material("mine_wall", shift=-0.07), Material("mine_floor", shift=-0.06)
    r = np.random.default_rng(40 + nook.seed)
    lift = 0 if nook.sy > 0 else 5
    heap = [(5, 5, 7.4), (15, 6, 5.8), (4, 14, 6.2), (12, 12, 4.8), (23, 6, 4.2), (6, 23, 4.4), (30, 8, 3.1), (7, 31, 3.2), (19, 13, 2.9), (37, 6, 2.1), (5, 38, 2.3), (13, 20, 2.3), (26, 13, 1.8), (11, 29, 1.7), (43, 8, 1.5), (8, 44, 1.6)]
    for i, (u, v, size) in enumerate(heap):
        at = spot(nook, u + r.uniform(-1, 1), v + lift + r.uniform(-1, 1))
        rock(m, at, size * r.uniform(0.92, 1.08), stone if i % 3 else pale, int(r.integers(1, 99)))
    for u, v, high, size in ((8, 9, 5.4, 1.5), (16, 9, 4.0, 1.3)):
        m.ball(spot(nook, u, v + lift, high), size, GOLD)
    return m


def twisted(local, _model, _part):
    """O torcido da corda."""
    turn = np.arctan2(local[:, 2], local[:, 0])
    return {}, np.where((local[:, 1] * 0.9 + turn) % 2.2 < 0.7, -0.14, 0.0).astype(np.float32)


CORD = Material("tan", shift=-0.04, paint=twisted)


def pulley(nook):
    """Roldana do moinho num braço de madeira, com um saquinho de farinha içado e a corda que
    sobra enrolada no chão."""
    m, w = Model(), nook.wide
    dark = grain("wood", -0.12, axis=1)
    timber(m, leant(nook, -w + 3, -31, 2), leant(nook, -1, -31, 2), (2.8, 2.8), grain("wood", -0.05, axis=1))
    middle, big = -w * 0.42, 6.2
    timber(m, leant(nook, -w + 6, -13, 1), leant(nook, middle - 1, -29, 1), (1.9, 1.8), dark)
    x, y, z = leant(nook, middle, -20, 6)
    # A roda, entre as duas chapas que a prendem na viga, e a corda só por cima dela.
    m.limb((x, y + big + 3, z), (x, y, z), 1.5, 1.5, IRON)
    with m.push((x, y, z - 0.5), (90, 0, 0)):
        m.cylinder((0, 0, 0), big, 1.3, grain("wood", 0.10), round=0.5)
        m.cylinder((0, 1.6, 0), big * 0.62, 0.4, grain("wood", -0.06), round=0.3)
    m.ball((x, y, z + 2.0), 1.9, IRON)
    arch = [(x - math.cos(t) * big, y + math.sin(t) * big, z + 0.4) for t in np.linspace(0, math.pi, 9)]
    neck, foot = leant(nook, middle, -11, 6)[1], leant(nook, middle, 3, 8)[1]
    line = [(x - big, neck, z)] + arch + [(x + big, foot, z + 2)]
    for a, b in zip(line, line[1:]):
        m.limb(a, b, 1.15, 1.15, CORD)
    # O saco pende do lado que não encosta no chão.
    sack(m, (x - big, neck - 11.8, z), 0.64)
    # O rolo de corda, no pé da dobra, com a ponta solta.
    cx, _y, cz = spot(nook, 11, 11)
    for r, high in ((9.4, 1.2), (6.5, 1.2), (3.6, 1.2), (8.0, 3.4), (5.0, 3.4)):
        m.ring((cx, high, cz), r, 1.35, CORD)
    tail = [spot(nook, *p, 1.0) for p in ((19, 15), (25, 18), (31, 16), (36, 17))]
    for a, b in zip(tail, tail[1:]):
        m.limb(a, b, 1.15, 1.1, CORD)
    return m


def heap(m, nook, cones, material):
    """Pó amontoado: cones de lado reto e ponta mole, um escorrendo do outro. Cada um traz
    o lugar no canto, o raio do pé e a altura."""
    for u, v, wide, high in cones:
        x, _y, z = spot(nook, u, v)
        m.cylinder((x, high / 2 - 0.5, z), wide, high / 2, material, top=wide * 0.16, round=1.2, blend=3.0)


def dusty(ramp, shift, seed, contrast=1.0):
    """Pó: liso, com um grão ou outro mais claro ou mais escuro."""

    def paint(local, _model, _part):
        r = np.random.default_rng(seed)
        cell = np.floor(local[:, 0] * 0.8) * 7 + np.floor(local[:, 1] * 0.8) * 131 + np.floor(local[:, 2] * 0.5) * 17
        table = r.uniform(0, 1, 997)
        k = table[(cell.astype(int)) % 997]
        return {}, np.where(k > 0.93, 0.13, np.where(k < 0.06, -0.12, 0.0)).astype(np.float32)

    return Material(ramp, shift=shift, contrast=contrast, paint=paint)


def flour(nook):
    """Farinha varrida para o canto."""
    m = Model()
    cones = ((14, 11, 12.0, 10.5), (28, 9, 8.5, 5.6), (7, 21, 7.0, 5.0), (37, 9, 4.0, 2.4))
    if nook.sy < 0:
        cones = ((14, 9, 12.0, 10.5), (28, 7, 8.5, 5.6), (22, 14, 6.0, 3.6), (37, 8, 4.0, 2.4))
    heap(m, nook, cones, dusty("bone", -0.05, 5))
    return m


# A espiga pintada na frente dos sacos.
EAR = ["..k..", "k.k.k", ".kkk.", "k.k.k", ".kkk.", "..k..", "..k.."]


def sack(m, at, size, rot=(0, 0, 0)):
    """Saco de farinha: quadrado e murcho, com a boca costurada e as duas orelhas do pano.
    Redondo e de gargalo amarrado, ele parecia um vaso."""
    with m.push(at, rot, size):
        m.box((0, 7.6, 0), (7.4, 7.4, 4.6), SACK, round=3.4)
        m.box((0, 3.6, 0.6), (8.6, 3.5, 5.6), SACK, round=3.0, blend=3)
        m.box((0, 15.2, 0), (6.6, 1.5, 2.2), SACK, round=1.2, blend=1.2)
        for side in (-1, 1):
            m.limb((side * 6.0, 15.0, 0), (side * 9.2, 18.4, 0), 2.0, 1.1, SACK, blend=1.0)
        if size > 0.8:
            m.stamp((-0.5, 8.6, 5.0), EAR, {"k": palette.RAMPS["brown"][3]}, depth=9)


def torn_sack(nook):
    """Saco encostado no canto, com um rasgo por onde a farinha sai."""
    m = Model()
    x, _y, z = spot(nook, 7.5, 3 if nook.sy > 0 else 16)
    sack(m, (x, 0, z), 1.08, (-8, 0, 8 * nook.sx))
    m.ball((x + 6.5 * nook.sx, 4.6, z + 6.0), (3.2, 3.4, 1.8), Material("bone", shift=0.12))
    return m


def bristles(local, _model, _part):
    """As cerdas da vassoura, em riscos ao longo dela."""
    return {}, (np.sin(np.arctan2(local[:, 2], local[:, 0]) * 9 + local[:, 1] * 0.2) * 0.12).astype(np.float32)


def broom(nook):
    """Vassoura de palha encostada na dobra."""
    m = Model()
    w = nook.wide
    straw = Material("leaf_dry", shift=0.03, paint=bristles)
    foot, neck = leant(nook, 9, 6, 4), leant(nook, 1.0, -7, 6)
    tip = leant(nook, -w * 0.52, -33, 4)
    m.limb(neck, tip, 1.35, 1.2, grain("wood", 0.06, axis=1))
    m.ball(tip, 1.6, grain("wood", 0.0))
    axis = (foot - neck) / np.linalg.norm(foot - neck)
    m.limb(neck, neck + axis * 5, 2.6, 4.0, straw, blend=1)
    m.limb(neck + axis * 4, foot, 4.2, 6.6, straw, blend=1)
    for along, wide in ((1.0, 3.0), (5.0, 4.4)):
        m.limb(neck + axis * along, neck + axis * (along + 1.2), wide, wide + 0.3, Material("red", shift=-0.06))
    return m


def spears(nook):
    """Duas lanças da guarda encostadas na dobra, com a borla cor de vinho embaixo da
    ponta."""
    m = Model()
    w = nook.wide
    blade, cloth = Material("steel", gloss=0.5, shift=-0.10), Material("wine", shift=0.10)
    # Com uma coluna no canto, a segunda se encosta na parede do lado, e não na frente dela.
    second = ((3, 18), (-w * 0.72, -11), -0.14) if nook.pier else ((14, 4), (-w * 0.10, -26), -0.14)
    for foot, tip, shade in (second, ((5, 9), (-w * 0.50, -23), -0.04))[:: -1 if nook.pier else 1]:
        a, b = leant(nook, *foot, 4), leant(nook, *tip, 5)
        axis = (b - a) / np.linalg.norm(b - a)
        m.limb(a, b, 1.35, 1.25, grain("wood", shade, axis=1))
        # A lâmina em folha: abre depressa e fecha numa ponta fina.
        m.limb(b, b + axis * 3.4, 1.2, 2.9, blade)
        m.limb(b + axis * 3.4, b + axis * 13.0, 2.9, 0.35, blade)
        m.limb(b - axis * 2.6, b + axis * 0.4, 2.0, 1.8, IRON)
        for side in (-1.4, 0, 1.4):
            m.limb(b - axis * 2.8 + np.array([side * 0.7, 0, 0.8]), b - axis * 9.5 + np.array([side * 1.9, -0.8, 1.6]), 1.5, 0.7, cloth)
    return m
