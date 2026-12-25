"""A luminária de cada tema. Todas têm a caixa e o pavio da tocha da pedra crua (props.py),
para a luz e as salas ficarem como estão. side é a parede de onde ela sai: 0 é a do fundo, 1
a do oeste e -1 a do leste. O que segura o fogo é igual nas três vistas, porque a chama de
cada tema é uma folha só, cortada pelo que passa na frente dela."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .furniture import aged
from .props import DARK_IRON, IRON, grain

# Onde passa o eixo do fogo: quanto à frente da parede do fundo e, nas de lado, a que
# distância do pé do desenho.
OUT = 5.0
ARM = 4.0


def _wall_plate(m, side, y, tall, deep, material):
    """A chapa presa na parede do lado."""
    m.box((side * -9.4, y, OUT), (1.5, tall, deep), material, round=1.0)


# ------------------------------------------------------------- ruínas

MOSS_STONE = aged("moss_floor", 0.02, "green", 1.0, 0.7)
MOSS_LIP = Material("moss_floor", shift=0.12)
MOSS_DARK = Material("moss_floor", shift=-0.20)
COALS = Material("fire", glow=0.42)


def cat_bowl(side=0):
    """Tigela de pedra com cara de gato, brasa nos olhos e musgo escorrendo da beira. Das
    paredes dos lados a cabeça sai virada para a sala, com a cara ainda à vista."""
    m = Model()
    x = side * ARM
    if side:
        _wall_plate(m, side, 12.6, 8.4, 5.4, MOSS_DARK)
        m.limb((side * -8, 11, OUT), (x, 12, OUT), 4.6, 5.0, MOSS_DARK, blend=2)
    ink = {"k": palette.RAMPS["moss_wall"][0], "e": palette.RAMPS["fire"][3], "f": palette.RAMPS["fire"][4], "w": palette.RAMPS["moss_floor"][5]}
    with m.push((x, 0, OUT), (0, side * 40, 0)):
        m.cylinder((0, 22.4, 0), 10.0, 1.4, MOSS_LIP, round=0.8)
        m.cylinder((0, 23.4, 0), 7.8, 0.9, COALS)
        m.cylinder((0, 16.4, 0), 8.4, 5.4, MOSS_STONE, top=9.4, round=1.6)
        m.ball((0, 11.8, 0), (9.0, 7.2, 7.4), MOSS_STONE, blend=2)
        for way in (-1, 1):
            for root in (5.6, 7.6, 9.4):
                m.limb((way * root, 20.4, -1), (way * 9.6, 28.4, -1), 1.5, 0.6, MOSS_STONE, blend=0.6)
            m.ball((way * 2.5, 8.8, 6.4), (3.2, 2.6, 2.4), MOSS_STONE, blend=1)
            m.stamp((way * 7.4, 9.4, 6.0), ["www", "...", "www"], ink, (way * 0.7, 0, 1), depth=9)
        m.stamp((-4.8, 15.6, 8.0), ["kk...", "kkkkk", "kefek", ".kkk."], ink, (-0.3, 0, 1), depth=9)
        m.stamp((4.8, 15.6, 8.0), ["...kk", "kkkkk", "kefek", ".kkk."], ink, (0.3, 0, 1), depth=9)
        m.stamp((0, 9.4, 9.0), ["kkkk", ".kk.", "k..k"], ink, depth=9)
    _drip(m, x + 7.0, 23.0, 9)
    _drip(m, x + 4.2, 23.4, 4)
    return m


def _drip(m, x, top, drop):
    """Musgo que escorre da beira."""
    for i in range(int(drop / 1.8)):
        size = 2.0 - 1.0 * i * 1.8 / drop
        m.ball((x + 0.5 * math.sin(i * 1.9), top - i * 1.8, OUT + 7.4 - 0.3 * i), (size, 1.5, 1.8), Material("green", shift=-0.16 + 0.10 * (i % 2)))


# ------------------------------------------------------------- canil

ENAMEL = Material("teal", gloss=0.5, shift=-0.08)
ENAMEL_LIP = Material("teal", gloss=0.4, shift=0.10)
ENAMEL_DARK = Material("teal", shift=-0.26)


def enamel_cup(side=0):
    """Arandela de lata esmaltada, com o recorte de um osso por onde se vê a brasa."""
    m = Model()
    x = side * ARM
    if side:
        _wall_plate(m, side, 14, 11.0, 7.0, ENAMEL_DARK)
        m.limb((side * -8.0, 8.0, OUT), (x, 5.4, OUT), 1.6, 1.8, DARK_IRON)
    else:
        m.cylinder((0, 18.4, -1), 10.8, 1.2, ENAMEL_DARK, rot=(90, 0, 0), round=0.8)
        m.box((0, 11, -1), (4.4, 8.6, 1.2), ENAMEL_DARK, round=1.0)
    m.ball((x, 4.6, OUT), (2.2, 2.4, 2.2), IRON)
    m.cylinder((x, 13.8, OUT), 6.4, 7.4, ENAMEL, top=9.4, round=1.0)
    m.cylinder((x, 22.0, OUT), 10.4, 1.3, ENAMEL_LIP, round=0.8)
    m.cylinder((x, 23.0, OUT), 8.2, 0.9, COALS)
    glow = {"a": palette.RAMPS["fire"][2], "b": palette.RAMPS["fire"][3], "c": palette.RAMPS["fire"][4], "k": palette.RAMPS["teal"][0]}
    bone = ["..kk.....kk..", ".kcck...kcck.", "kcccckkkcccck", ".kccccccccck.", ".kbbbbbbbbbk.", "kbbbbkkkbbbbk", ".kaak...kaak.", "..kk.....kk.."]
    m.stamp((x, 13.8, OUT + 9), bone, glow, depth=9)
    return m


def ember_basket(side=0):
    """Cesto de ferro com a brasa aparecendo entre as barras."""
    m = Model()
    x = side * ARM
    rust = Material("orange", shift=-0.24)
    if side:
        _wall_plate(m, side, 13, 9.0, 5.0, DARK_IRON)
        m.limb((side * -8.0, 7.0, OUT), (x, 4.6, OUT), 1.6, 1.8, IRON)
    else:
        m.box((0, 13, -1), (5.0, 10.0, 1.2), DARK_IRON, round=1.4)
    m.cylinder((x, 12.6, OUT), 4.2, 7.6, Material("fire", glow=0.30), top=8.2, round=1.0)
    rng = np.random.default_rng(4)
    for i in range(16):
        turn, y = rng.uniform(0, math.tau), rng.uniform(8, 19)
        r = 4.0 + 4.0 * (y - 5) / 15
        m.box((x + math.sin(turn) * r, y, OUT + math.cos(turn) * r), (1.7, 1.5, 1.5), Material("fire", glow=(0.42, 0.60, 0.18)[i % 3]), rot=(20 * i, 31 * i, 0), round=0.6)
    for i in range(8):
        turn = math.tau * (i + 0.5) / 8
        a, b = math.sin(turn), math.cos(turn)
        m.limb((x + a * 4.6, 4.6, OUT + b * 4.6), (x + a * 9.4, 20.6, OUT + b * 9.4), 1.0, 1.0, rust if i == 1 else IRON)
    m.cylinder((x, 21.6, OUT), 10.4, 1.3, IRON, round=0.8)
    m.cylinder((x, 22.6, OUT), 8.4, 0.9, COALS)
    m.cylinder((x, 4.0, OUT), 5.4, 1.4, IRON, round=0.6)
    m.ball((x, 1.6, OUT), (2.0, 1.8, 2.0), DARK_IRON)
    return m


# ------------------------------------------------------------- moinho

TIN = Material("iron", gloss=0.5, shift=0.12)
TIN_LIP = Material("iron", gloss=0.6, shift=0.24)
BRASS = Material("gold", gloss=0.6, shift=-0.12)
# O pavio do lampião fica no meio do vidro.
MILL_WICK = 12.4


def _pane(local, _model, _part):
    """Vidro âmbar: aceso no meio, escuro na beira e com um reflexo do lado da luz."""
    x, y = local[:, 0], local[:, 1]
    far = np.hypot(x / 4.8, (y + 1.5) / 7.0)
    shine = (x < -2.0) & (x > -3.6) & (y > -1.6) & (y < 4.6)
    return {}, np.where(shine, 0.50, 0.20 - 0.34 * far).astype(np.float32)


def _dish(local, _model, _part):
    """O prato é fundo: a beira pega a luz e o meio fica na sombra do lampião."""
    return {}, np.where(np.hypot(local[:, 0], local[:, 2]) < 8.4, -0.14, 0.04).astype(np.float32)


def mill_lamp(side=0):
    """Lampião de celeiro numa prateleira, com o prato de lata que devolve a luz."""
    m = Model()
    x = side * ARM
    wood = grain("wood", -0.06, axis=0)
    glass = Material("orange", glow=0.46, paint=_pane)
    if side:
        m.box((side * -9.6, 12, OUT), (1.4, 11.0, 2.6), grain("wood", -0.12), round=0.6)
        m.ball((side * -6.6, 18.4, OUT), (1.6, 10.4, 9.6), TIN)
        m.limb((side * -8.6, 3.6, OUT), (x, 3.6, OUT), 1.6, 1.6, wood)
    else:
        m.cylinder((0, 18.0, -1.0), 10.9, 1.2, Material("iron", gloss=0.5, shift=0.12, paint=_dish), rot=(90, 0, 0), round=0.8)
        m.ring((0, 18.0, 0.2), 10.0, 0.9, TIN_LIP, rot=(90, 0, 0))
    m.cylinder((x, 4.2, OUT), 6.6, 1.2, wood, round=0.5)
    m.cylinder((x, 7.4, OUT), 5.4, 2.2, BRASS, round=1.2)
    m.cylinder((x, 10.2, OUT), 3.6, 1.0, BRASS, round=0.4)
    m.cylinder((x, 17.0, OUT), 4.8, 6.6, glass, round=2.4)
    m.cylinder((x, 24.4, OUT), 4.6, 1.2, BRASS, top=3.4, round=0.4)
    m.cylinder((x, 26.4, OUT), 2.4, 1.2, TIN, round=0.4)
    for way in (-1, 1):
        m.limb((x + way * 5.6, 8.4, OUT), (x + way * 6.0, 20.0, OUT), 0.6, 0.6, DARK_IRON)
        m.limb((x + way * 6.0, 20.0, OUT), (x + way * 3.0, 29.4, OUT), 0.6, 0.6, DARK_IRON)
    m.limb((x - 3.0, 29.4, OUT), (x + 3.0, 29.4, OUT), 0.6, 0.6, DARK_IRON)
    return m


# ------------------------------------------------------------- geleira

TUSK = Material("bone", shift=-0.04, gloss=0.3)
COLD_STONE = Material("slate", shift=-0.02, gloss=0.2)
COLD_DARK = Material("slate", shift=-0.18)
RIME = Material("ice", shift=0.16, contrast=0.8)
COLD_COALS = Material("blue_fire", glow=0.36)


def tusk_cradle(side=0):
    """Duas presas de morsa que seguram uma bacia de pedra com geada na beira."""
    m = Model()
    x = side * ARM
    m.cylinder((x, 16.0, OUT), 4.8, 5.2, COLD_STONE, top=7.8, round=1.6)
    m.cylinder((x, 21.6, OUT), 8.4, 1.3, RIME, round=0.8)
    m.cylinder((x, 22.6, OUT), 6.4, 0.9, COLD_COALS)
    if side:
        _wall_plate(m, side, 10.4, 7.6, 5.0, COLD_DARK)
        _tusk(m, [(side * -8.4, 11.0, OUT), (side * -3.0, 7.4, OUT), (x, 7.0, OUT), (x + side * 5.4, 9.0, OUT), (x + side * 9.0, 14.6, OUT), (x + side * 10.0, 21.6, OUT), (x + side * 8.8, 28.8, OUT)])
    else:
        m.box((0, 9.0, -1), (5.0, 6.4, 1.4), COLD_DARK, round=1.2)
        for way in (-1, 1):
            _tusk(m, [(way * 1.6, 5.4, OUT), (way * 5.8, 7.6, OUT), (way * 9.0, 13.4, OUT), (way * 9.8, 20.6, OUT), (way * 8.6, 28.8, OUT)])
        m.cylinder((0, 7.2, OUT + 1), 3.2, 2.6, COLD_STONE, round=1.0)
    return m


def _tusk(m, points):
    """Uma presa que afina até a ponta."""
    count = len(points) - 1
    size = lambda i: 2.5 - 1.9 * (i / count) ** 1.4
    for i, (a, b) in enumerate(zip(points, points[1:])):
        m.limb(a, b, size(i), size(i + 1), TUSK, blend=0.8)


# ------------------------------------------------------------- castelo final

BLACK_IRON = Material("iron", gloss=0.5, shift=-0.10)
IRON_EDGE = Material("iron", gloss=0.6, shift=0.10)
IRON_TIP = Material("iron", gloss=0.6, shift=0.22)
RED_COALS = Material("fire", glow=0.24)


def iron_crown(side=0):
    """Coroa de ferro preto, a de três pontas do estandarte, com a chama no lugar da cabeça
    do rei."""
    m = Model()
    x = side * ARM
    if side:
        _wall_plate(m, side, 12, 9.6, 5.0, BLACK_IRON)
        m.limb((side * -8.0, 9.0, OUT), (x, 8.0, OUT), 1.8, 2.4, BLACK_IRON, blend=1)
    else:
        m.box((0, 11, -1), (5.0, 9.4, 1.2), BLACK_IRON, round=1.4)
    m.limb((x, 2.6, OUT), (x, 11.0, OUT), 1.2, 5.6, BLACK_IRON)
    m.cylinder((x, 14.6, OUT), 8.6, 3.0, BLACK_IRON, top=9.2, round=0.6)
    m.cylinder((x, 11.6, OUT), 9.2, 1.0, IRON_EDGE, round=0.5)
    m.cylinder((x, 17.0, OUT), 7.8, 0.9, RED_COALS)
    # Só as pontas da frente: a chama tapa as de trás. Cada uma é um leque da base ao bico.
    for along, tall in ((-8.4, 9.0), (0, 9.6), (8.4, 9.0)):
        tip = (x + along * 1.06, 17.0 + tall, OUT + _round_at(along))
        for root in (-2.6, -1.3, 0, 1.3, 2.6):
            foot = max(-9.4, min(9.4, along + root))
            m.limb((x + foot, 17.0, OUT + _round_at(foot) - 0.2), tip, 0.9, 0.5, BLACK_IRON)
        m.ball(tip, 1.5, IRON_TIP)
    red, iron = palette.RAMPS["red"], palette.RAMPS["iron"]
    m.stamp((x, 15.0, OUT + 9), [".r.", "rRr", ".d."], {"r": red[3], "R": red[4], "d": red[1]}, depth=9)
    for way in (-1, 1):
        m.stamp((x + way * 5.6, 14.6, OUT + 9), ["i"], {"i": iron[5]}, depth=9)
    return m


def _round_at(along, radius=9.6):
    """A que distância do eixo, para a frente, passa a borda redonda da coroa."""
    return math.sqrt(max(0.0, radius**2 - along**2))
