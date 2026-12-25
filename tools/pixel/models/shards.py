"""Os cacos em que a casca de um chefe se parte (enemies/shell_shards.gd), no material que ele
veste: as peças que se reconhecem dele e os pedaços soltos. Cada peça está deitada como fica no
chão, com o meio na origem."""

import math

import numpy as np

from ..sdf import Material, Model
from .bosses import PLATE, PLATE_DARK, STEEL, TRIM, VISOR, WOOD
from .common import chip, crack, stripes
from .crab import SHELLS
from .hound import ARMOR, ARMOR_CHIP, ARMOR_CRACK, ICICLE, MOSSY, STONE, STONE_CHIP, Coat, head
from .props import grain

STONE_CLAW = Material("cement", shift=0.26)
# A estátua sem a luz dos olhos.
BLIND = Coat.shell(STONE, {"y": "#717073", "k": "#1e1c23"}, {"k": "#17151f", "w": "#d4d1ca"}, 0.0, chips=STONE_CHIP)
# O avesso de uma peça oca, que aparece quando ela vira no ar.
HOLLOW = Material("iron", shift=-0.40, contrast=0.2)
# O gelo do guardião antigo, escuro e fosco: a luz para no quinto tom da rampa. A neve e os
# pingentes são o claro dele.
OLD_ICE, OLD_TIP = (Material("blue", shift=shift, contrast=0.95, sheen=lambda value, *_: ({}, np.minimum(value, 0.70))) for shift in (-0.17, -0.34))
SNOW = Material("frost", contrast=1.05)
DRIP = Material("ice", shift=0.14, contrast=0.9, gloss=0.3)
# O arpão que estava cravado nele.
SHAFT = grain("wood", -0.15, 1.0)
SPLINTER = Material("wood", shift=0.20)
IRON = Material("iron", shift=0.02, gloss=0.3)
BARB = Material("steel", shift=-0.06, gloss=0.4)
ROPE = stripes("tan", scale=2.2, gate=0.2, drop=0.20, shift=0.20)


def _axis(way, turn):
    """Giro de turn voltas em torno da direção way."""
    x, y, z = np.array(way, float) / np.linalg.norm(way)
    a = turn * math.tau
    c, s = math.cos(a), math.sin(a)
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * cross + (1 - c) * cross @ cross


# ------------------------------------------------------------ guardiões de gelo


def _horn(m, plate, horn, tip, snow=False):
    """O gelo que cobria um espinho da casca, ainda com a placa de onde ele saía."""
    with m.push((-5.0, -2.0, 0), (6, 0, -62)):
        _plate(m, ((-2.4, -1.6, 5.4, 4.0, 14), (3.0, -1.0, 4.6, 5.0, 58)), 2.4, plate)
        m.limb((0, 0.6, 0.6), (0.2, 9.6, 0.6), 6.2, 3.8, horn, blend=1)
        m.limb((0.2, 9.6, 0.6), (2.6, 19.0, 0.6), 3.7, 0.5, tip)
        if snow:
            # Do lado que ficou para cima.
            m.ball((-4.4, 2.4, 2.0), (3.0, 4.6, 3.6), SNOW)
            m.ball((-3.4, 7.4, 1.6), (2.0, 3.4, 2.6), SNOW, blend=2)


def _claw(m, skin):
    """Um dedo da pinça, curvo, com os dentes de dentro e a ponta escura."""
    _low, high, _horn_, claw, tip = SHELLS[skin]
    points = ((-9.6, -7.0, 0), (-8.6, -0.4, 0), (-4.0, 4.6, 0), (2.8, 5.0, 0), (8.4, 1.0, 0), (11.6, -5.4, 0))
    with m.push((0, 0, 0), (-10, 0, 10)):
        for a, b, ra, rb, hue in zip(points, points[1:], (4.6, 5.2, 5.0, 4.2, 2.9), (5.2, 5.0, 4.2, 2.9, 0.6), (claw, claw, claw, claw, tip)):
            m.limb(a, b, ra, rb, hue, blend=1.5)
        for x, y, u, v in ((-4.0, -1.0, 2.0, -3.6), (0.6, 0.6, 1.2, -4.4), (4.8, -0.6, 0.0, -4.0)):
            m.limb((x, y, 1.0), (x + u, y + v, 1.6), 2.0, 0.5, high)


def _icicle(m, long=1.0):
    """Um pingente do guardião antigo, com a raiz de gelo escuro de que ele pendia."""
    with m.push((0, 0, 0), (0, 0, 66)):
        _plate(m, ((0, 0, 4.6, 3.4, 10), (1.0, 0.4, 3.6, 4.0, 50)), 1.6, OLD_ICE, (0, 7.4 * long, 0))
        m.limb((0, 7.0 * long, 0), (0.4, -2.0 * long, 0), 3.5, 2.0, DRIP)
        m.limb((0.4, -2.0 * long, 0), (0.2, -11.0 * long, 0), 2.0, 0.4, DRIP)


def _fringe(m, skin):
    """Uma lasca da barriga da Sentinela, com três pingentes."""
    with m.push((0, 3.4, 0), (0, 0, -14)):
        _plate(m, ((0, 0, 9.4, 4.0, 4), (2.0, 0, 6.6, 4.8, -14)), 2.4, skin)
        for x, long in ((-6.4, 9.0), (-0.4, 13.4), (5.6, 7.4)):
            m.limb((x, -1.0, 1.0), (x + 0.5, -2.0 - long, 1.0), 2.7, 0.5, ICICLE)


def _harpoon(m):
    """O arpão partido que estava cravado no guardião antigo: a ponta de ferro, as farpas, a
    corda enrolada, com o resto dela solto, e o cabo que estalou de viés."""
    with m.push((0, 1.0, 0), (0, 0, -66), 0.84):
        m.limb((0, 13.0, 0), (0, 24.6, 0), 1.9, 0.6, IRON)
        for side in (-1, 1):
            m.limb((side * 0.4, 20.4, 0), (side * 6.4, 12.6, 0), 2.3, 0.6, BARB)
        m.limb((0, 13.6, 0), (0, 8.4, 0), 2.0, 3.0, BARB)
        m.limb((0, 9.0, 0), (0, -17.0, 0), 2.5, 2.4, SHAFT)
        for x, end, r in ((-1.4, -21.6, 1.3), (0.4, -18.8, 1.4), (1.6, -20.2, 1.0)):
            m.limb((x, -16.0, 0.4), (x * 1.2, end, 0.4), r, 0.6, SPLINTER)
        for y in (6.6, 4.2, 1.8):
            m.ring((0, y, 0), 2.7, 1.5, ROPE, rot=(0, 0, 9))
        curl = ((2.0, 2.0, 1.4), (6.6, 0.6, 1.4), (8.8, -4.0, 1.4), (6.8, -8.6, 1.4), (7.8, -13.2, 1.4))
        for a, b in zip(curl, curl[1:]):
            m.limb(a, b, 1.5, 1.4, ROPE)


# -------------------------------------------------------------------- os cães


def _face(m):
    """A cara da estátua, de olhos apagados, sem a bochecha e a ponta da orelha de um lado, que
    se perderam na quebra."""
    with m.push((1.4, 0.6, -3.0), (6, 20, -15), 0.70):
        head(m, BLIND, "fierce", 0.0)
        at, turn = m.here().at, m.here().turn

    def window(point):
        x, y, z = ((np.asarray(point, np.float32) - at) @ turn).T / 0.70
        return (z < 0) | (x - np.maximum(y, -4.0) * 0.35 < 12.0 + 1.9 * np.sign(np.sin(y * 0.46 + 0.9)) + np.sin(y * 0.9))

    m.window = window


def _paw(m, material, claw):
    """Uma pata, com os dedos e as garras."""
    with m.push((0, 3.4, -2.0), (30, 24, -10)):
        m.limb((0, 4.6, -7.0), (0, 1.0, 0), 5.6, 6.2, material, blend=2)
        m.ball((0, 0, 1.6), (7.4, 5.0, 6.4), material, blend=2)
        for side in (-1, 0, 1):
            m.ball((side * 5.2, -0.8, 7.6 - abs(side) * 1.6), (3.1, 3.6, 4.0), material, blend=0.4)
            m.limb((side * 5.4, -1.0, 10.6 - abs(side) * 1.6), (side * 6.2, -3.0, 14.0 - abs(side) * 1.8), 1.4, 0.5, claw)


def _breastplate(m):
    """A placa do peito do Cérbero, com a rachadura que a bomba abre."""
    with m.push((0, 0, 0), (-52, 0, 9)):
        m.stone((0, 0, 0), (13.4, 11.4, 5.4), ARMOR)
        crack(m, "short", (-1.0, 0.0, 5.0), (0, 0.4, 1), ARMOR_CRACK)
        chip(m, "small", (7.0, 5.0, 4.4), (0.2, 0.5, 1), ARMOR_CHIP)


def _shoulder(m):
    """A placa do ombro, com o musgo e o espigão."""
    with m.push((1.0, -1.6, 0), (-20, 26, 16)):
        m.stone((0, 0, 0), (10.8, 6.0, 9.4), MOSSY)
        m.cylinder((-1.0, 9.4, -1.0), 4.6, 6.4, ARMOR, rot=(-8, 0, 10), top=0.5, round=0.4)


# -------------------------------------------------------------------- o Rei


def _pauldron(m):
    """A ombreira redonda, de borco, com o debrum de ouro e o avesso escuro."""
    with m.push((0, -1.0, 0), (14, 0, -14)):
        m.ball((0, -4.0, 0), (14.4, 11.4, 11.4), PLATE, rot=(0, 0, 90), half=1)
        m.cylinder((0, -4.8, 0), 10.0, 0.9, HOLLOW)
        m.ring((0, -4.0, 0), 11.0, 2.0, TRIM)
        m.limb((-9.6, 4.4, 3.4), (0, 10.4, 1.6), 1.7, 1.5, TRIM)
        m.limb((0, 10.4, 1.6), (9.0, 5.0, -1.4), 1.5, 1.7, TRIM)


def _helm(m):
    """O elmo vazio, tombado, com a fenda em T escura. A coroa fica na cabeça dele."""
    with m.push((0, 0, 0), (4, 12, 17)):
        m.ball((0, 1.0, 0), (9.8, 11.0, 10.2), PLATE)
        m.limb((0, -4.4, 3.0), (0, -8.8, 4.8), 7.2, 5.0, PLATE, blend=2)
        m.box((0, 1.2, 9.2), (7.4, 1.9, 2.2), VISOR, round=0.6)
        m.box((0, -4.0, 10.0), (1.5, 5.4, 1.8), VISOR, round=0.6)
        m.box((0, 7.0, 8.8), (1.4, 4.6, 1.8), TRIM, round=0.6)
        m.limb((0, 9.6, -6.0), (0, -4.0, -9.8), 1.5, 1.5, TRIM)
        m.cylinder((0, -7.8, -0.8), 10.8, 2.4, PLATE_DARK, top=9.0, round=0.8)
        m.cylinder((0, -9.8, -0.8), 9.2, 1.4, HOLLOW)


# ------------------------------------------------------------ pedaços soltos


def _plate(m, sides, thick, material, at=(0, 0, 0), tilt=0.0):
    """Uma placa partida, de quinas vivas, de frente para quem joga: retângulos finos, um torto
    sobre o outro. Cada um traz o meio, metade da largura, metade da altura e o giro. Com tilt,
    cada um pende para um lado, e a face da placa se parte em facetas."""
    for i, (x, y, wide, high, turn) in enumerate(sides):
        lean = (0, 0) if not tilt else ((-tilt, tilt * 0.8), (tilt * 0.9, tilt), (-tilt * 0.3, -tilt * 1.3))[i % 3]
        with m.push((at[0] + x, at[1] + y, at[2])), m.push(rot=(*lean, 0)):
            m.box((0, 0, 0), (wide, high, thick), material, rot=(0, 0, turn), round=0.3)


def _lying(m, rng):
    """No chão, visto do alto, um caco mostra a face inteira e um pouco da quina de baixo."""
    return m.push(rot=(rng.uniform(-30, -14), rng.uniform(-12, 12), 0)).push(rot=(0, 0, rng.uniform(0, 360)))


def _splinter(m, size, material, rng):
    """Lasca de gelo: comprida e de ponta viva, com a face em facetas."""
    _lying(m, rng)
    wide = rng.uniform(0.40, 0.50)
    sides = ((-size * 0.20, 0, size * 0.62, size * wide, 0), (-size * 0.46, -size * 0.10, size * 0.44, size * 0.50, -34))
    _plate(m, sides, size * 0.24, material, tilt=15.0)
    m.limb((size * 0.1, size * 0.02, 0), (size * 1.24, size * rng.uniform(-0.3, 0.3), 0), size * 0.44, 0.3, material)


def _slab(m, size, material, rng):
    """Laje de pedra ou cimento, de quinas quebradas e beira grossa."""
    _lying(m, rng)
    sides = ((0, 0, size * 0.80, size * 0.58, 0), (size * 0.20, size * 0.12, size * 0.60, size * 0.66, rng.uniform(28, 50)), (-size * 0.28, -size * 0.12, size * 0.58, size * 0.52, rng.uniform(-34, -18)))
    _plate(m, sides, size * 0.34, material, tilt=11.0)


def _sheeting(m, size, material, rng):
    """Chapa de ferro dobrada, com o friso de ouro numa das beiras e os rebites."""
    _lying(m, rng)
    thick = max(0.9, size * 0.14)
    _plate(m, ((0, 0, size * 0.92, size * 0.60, 0), (size * 0.30, size * 0.06, size * 0.58, size * 0.62, 26)), thick, material)
    m.box((-size * 0.86, 0, size * 0.22), (size * 0.40, size * 0.56, thick), material, rot=(0, 40, 0), round=0.3)
    if size > 4:
        m.limb((-size * 0.8, -size * 0.66, thick), (size * 0.86, -size * 0.60, thick), 1.5, 1.5, TRIM)
        for x in (-0.5, 0.44):
            m.ball((size * x, size * 0.24, thick), 1.3, STEEL)


FROST = Material("ice", shift=-0.06, gloss=0.6, contrast=1.1)
CLEAR = Material("ice", shift=-0.02, gloss=0.6, contrast=1.1)
PLAIN_IRON = Material("iron", shift=0.05, gloss=0.8)
LOW, _HIGH, HORN, _CLAW, TIP = SHELLS["shell"]
# De cada casca: as peças dela, com a parte do corpo de que saem, e o que o resto dela vira.
KINDS = {
    "crab": ({"head": lambda m: _horn(m, LOW, HORN, TIP), "body": lambda m: _claw(m, "shell")}, _splinter, CLEAR),
    "elder": (
        {"head": _harpoon, "body": _icicle, "body_low": lambda m: _icicle(m, 0.7), "head_back": lambda m: _horn(m, OLD_ICE, OLD_ICE, OLD_TIP, True)},
        _splinter,
        OLD_ICE,
    ),
    "cement": ({"head": _face, "foot": lambda m: _paw(m, STONE, STONE_CLAW)}, _slab, STONE),
    "frost": ({"body": lambda m: _fringe(m, FROST), "foot": lambda m: _paw(m, FROST, ICICLE)}, _splinter, FROST),
    "colossus": ({"body": _breastplate, "head": _shoulder}, _slab, ARMOR),
    "king": ({"head": _helm, "body": _pauldron}, _sheeting, PLAIN_IRON),
}


def named(kind, piece, turn):
    """Uma das peças que se reconhecem. turn de 0 a 1 dá uma volta no ar e acaba deitada."""
    m = Model()
    m.push(rot=_axis((1.0, 0.25, 0.3), turn))
    KINDS[kind][0][piece](m)
    return m


def loose(kind, size, seed, turn):
    """Um pedaço solto, desse tamanho."""
    _pieces, shape, material = KINDS[kind]
    rng = np.random.default_rng(seed)
    m = Model()
    m.push(rot=_axis((1.0, rng.uniform(-0.4, 0.4), rng.uniform(-0.6, 0.6)), turn))
    shape(m, size, material, rng)
    return m
