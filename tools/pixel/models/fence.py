"""As estacas da grade e o cristal, que têm a mesma gema, o mesmo ferro e as mesmas
garras. Cada estaca é uma peça em pé, que sobe de um buraco no chão, e por isso a
perspectiva da grade está certa em qualquer sentido. A cabeça diz o que a abre."""

import math
from functools import partial

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .doors import up
from .objects import STONE, STONE_LOW

IRON = Material("iron", gloss=0.4, shift=0.03)
DARK = Material("iron", shift=-0.12)
STEEL = Material("steel", gloss=0.8)
GOLD = Material("gold", gloss=0.7, shift=0.03)
# Alto da coluna e raio dela e do buraco, em pixels de arte.
TALL = 28
COLUMN = 7.2
SOCKET = 10.0
# Quanto da estaca está fora do chão em cada tick da subida, com o tranco no alto, e da
# descida. No chão, só a ponta aparece no buraco.
RISE = (0.12, 0.14, 0.30, 0.52, 0.74, 0.92, 1.05, 1.08, 1.05, 1.0)
SINK = (1.0, 1.04, 0.97, 0.78, 0.52, 0.28, 0.12)
REST = 0.02
# O esmalte de cada tipo, o mesmo do que o abre.
ENAMEL = {
    "gate": "steel",
    "shutter": "red",
    "barrier": "blue",
    "barrier_alt": "ember",
    "torch": "gold",
    "timed": "green",
    "eye": "purple",
    "pinwheel": "teal",
}
# A luz de cada tipo quando se move. A da grade comum é o ouro do interruptor aceso.
LIGHT = {**ENAMEL, "gate": "gold"}


def _paint(ramp, shift=0.06):
    return Material(ramp, gloss=0.55, shift=shift)


def facets(turn):
    """Seis faces que giram: o tom de cada uma vem de para onde ela olha."""

    def paint(local, _model, _part):
        angle = np.arctan2(local[:, 0], local[:, 2]) / math.tau * 6 + turn
        side = np.floor(angle)
        toward = (side + 0.5 - turn) * math.tau / 6
        shift = 0.24 * np.cos(toward + 0.9) - 0.04
        edge = (angle - side) < 0.10
        return {}, (shift + np.where(edge, 0.24, 0.0)).astype(np.float32)

    return paint


def _claws(m, y, low, high, reach, thick=1.7, metal=STEEL):
    """Garras de aço que seguram a gema."""
    for angle in (45, -45, 135, -135):
        x, z = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        m.limb((x * low, y, z * low), (x * reach, y + high, z * reach), thick, thick * 0.6, metal)


def _gem(ramp):
    """A gema do cristal, que troca as grades azuis pelas laranja."""

    def head(m, y):
        gem = Material(ramp, shift=-0.10, gloss=0.6, contrast=0.7, paint=facets(0.18))
        m.cylinder((0, y + 5.0, 0), 3.0, 5.2, gem, top=9.4)
        m.cylinder((0, y + 16.0, 0), 9.4, 6.0, gem, top=0.8)
        _claws(m, y, 4.4, 7.6, 8.4)

    return head


def _mace(m, y):
    """Bola de aço com espinhos, da arena."""
    red = _paint("red", 0.04)
    m.ball((0, y + 8.4, 0), 7.6, red)
    for angle in (0, 52, -52, 104, -104):
        x, h = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        m.limb((x * 5, y + 8.4 + h * 5, 0), (x * 10.2, y + 8.4 + h * 13.4, 0), 3.2, 0.4, STEEL)
    m.limb((0, y + 9.4, 5), (0, y + 11.4, 12), 3.0, 0.6, STEEL)


def _flame(m, y, lit=False):
    """Chama das tochas. Apagada, ela é de ferro, com uma miúda de ouro na frente: toda de
    ouro, a fila parecia acesa e se juntava ao que há de ouro atrás dela."""
    body = _paint("gold", 0.0) if lit else Material("iron", gloss=0.5, shift=-0.08)
    heart = Material("fire", glow=0.86) if lit else Material("gold", gloss=0.4, shift=-0.16)
    m.ball((0, y + 6.2, 0), (8.2, 6.8, 7.0), body)
    m.limb((-1.0, y + 9, 0), (2.6, y + 16, 0), 5.0, 2.6, body, blend=2)
    m.limb((2.6, y + 16, 0), (-0.6, y + 23, 0), 2.6, 0.4, body, blend=1.5)
    m.limb((-5.4, y + 8, 1), (-7.4, y + 16, 1), 2.8, 0.4, body, blend=1)
    m.limb((5.6, y + 7, 1), (7.8, y + 13.5, 1), 2.6, 0.4, body, blend=1)
    m.ball((0, y + 5.4, 6.0), (4.0, 4.6, 2.0), heart)
    m.limb((0, y + 8, 6.4), (0.8, y + 13, 4.6), 2.4, 0.6, heart)


def _clock(m, y):
    """Mostrador com a ampulheta, da placa de tempo."""
    with m.push((0, y + 9.0, 0), (66, 0, 0)):
        m.cylinder((0, 0, 0), 9.8, 3.4, _paint("green", 0.02), round=1.4)
        m.cylinder((0, 2.6, 0), 7.4, 1.4, Material("green", shift=-0.26))
    rows = ["nnnnnnn", ".n...n.", "..nmn..", "...m...", "..n.n..", ".nmmmn.", "nnnnnnn"]
    m.stamp((0, y + 9.6, 6), rows, {"n": palette.RAMPS["green"][6], "m": palette.RAMPS["gold"][4]}, depth=22)


def _eye(m, y):
    """Olho com a pálpebra, dos olhos de pedra."""
    m.ball((0, y + 8.8, 0), 9.2, Material("bone", shift=0.10, gloss=0.6, contrast=0.8))
    m.ball((0, y + 8.4, 6.6), (4.9, 4.9, 3.6), Material("magenta", glow=0.50))
    m.ball((0, y + 8.4, 9.4), (1.8, 3.4, 1.5), Material("coat", shift=-0.5))
    m.ball((0, y + 12.6, -0.6), (9.9, 7.2, 9.4), _paint("purple", 0.0))
    m.stamp((0, y + 10.0, 10.4), ["w"], {"w": palette.WHITE}, depth=24)


def _wheel(m, y):
    """As quatro pás do cata-vento."""
    m.limb((0, y, 0), (0, y + 12, -1), 1.7, 1.5, STEEL)
    with m.push((0, y + 13.0, 1), (-8, 0, 20)):
        for i, ramp in enumerate(("red", "gold", "teal", "purple")):
            paint, fold = Material(ramp, shift=0.08, gloss=0.3), Material(ramp, shift=-0.16)
            with m.push((0, 0, 0), (0, 0, 90 * i)):
                m.limb((0, 1.5, 0.4), (0, 8.0, 1.0), 1.4, 2.3, paint)
                m.limb((0, 8.0, 1.0), (4.8, 6.6, 1.6), 2.3, 2.0, paint, blend=1.5)
                m.limb((1.2, 2.2, 1.0), (4.8, 6.6, 1.6), 1.0, 1.9, fold, blend=1)
        m.ball((0, 0, 3.0), 2.4, GOLD)


def _block(m, y):
    """O bloco pesado, com o losango do interruptor."""
    m.box((0, y + 6.8, 0), (8.8, 6.8, 7.4), Material("slate", shift=0.05, gloss=0.2), round=1.8)
    rows = ["...g...", "..grg..", ".grRrg.", "grRrrrg", ".grrrg.", "..grg..", "...g..."]
    red, gold = palette.RAMPS["red"], palette.RAMPS["gold"]
    m.stamp((0, y + 7.0, 8), rows, {"g": gold[4], "r": red[3], "R": red[5]}, depth=22)


# De cada tipo, quem desenha a cabeça e a altura dela.
HEADS = {
    "gate": (_block, 13.6),
    "shutter": (_mace, 22.2),
    "barrier": (_gem("blue"), 22.0),
    "barrier_alt": (_gem("ember"), 22.0),
    "torch": (_flame, 23.4),
    "timed": (_clock, 18.4),
    "eye": (_eye, 19.8),
    "pinwheel": (_wheel, 23.0),
}
# A cabeça que muda quando a grade abre: a chama pega fogo e desce acesa.
OPENED = {"torch": partial(_flame, lit=True)}


def post(kind, out=1.0, opened=False):
    """Coluna de ferro canelada com a cabeça do tipo. out é quanto dela já saiu do
    chão, e passa de 1 no tranco da subida."""
    m = Model()
    m.hole = SOCKET
    enamel = _paint(ENAMEL[kind])
    head, tall = HEADS[kind]
    head = OPENED.get(kind, head) if opened else head
    # Toda recolhida, a ponta fica logo abaixo do chão.
    with m.push((0, (out - 1.0) * (up(TALL) + tall + 1.5), 0)):
        m.cylinder((0, up(TALL / 2) - 8, 0), COLUMN, up(TALL / 2) + 8, IRON, round=0.6)
        for angle in (-52, -18, 18, 52):
            x, z = math.sin(math.radians(angle)) * COLUMN, math.cos(math.radians(angle)) * COLUMN
            m.limb((x, -14, z), (x, up(TALL) - 5, z), 0.8, 0.8, DARK)
        m.cylinder((0, up(6.5), 0), COLUMN + 1.4, 2.2, enamel, round=0.8)
        m.cylinder((0, up(TALL - 6.0), 0), COLUMN + 1.0, 1.6, enamel, round=0.7)
        m.cylinder((0, up(TALL - 1.5), 0), COLUMN + 2.0, 2.2, STEEL, round=1.0)
        head(m, up(TALL))
    return m


def crystal(t, lit=False):
    """Gema grande que gira nas garras de um pedestal, azul ou laranja, a cor das grades
    que estão de pé. As duas pedras do pé mostram as duas cores, com a da vez acesa."""
    m = Model()
    z = -9
    with m.push((0, 0, z)):
        m.cylinder((0, 2.6, 0), 16.5, 2.6, STONE_LOW, round=1.4)
        m.cylinder((0, 7.6, 0), 13.2, 2.8, STONE, round=1.2)
        m.cylinder((0, 12.6, 0), 7.2, 3.4, IRON, round=0.8)
        m.cylinder((0, 16.4, 0), 9.4, 2.0, GOLD, round=1.0)
        for side, ramp in ((-1, "blue"), (1, "ember")):
            on = lit == (side > 0)
            stone = Material(ramp, shift=0.16, gloss=0.9) if on else Material(ramp, shift=-0.34)
            m.ball((side * 6.0, 7.4, 11.8), (3.5, 3.3, 2.6), stone)
        gem = Material("ember" if lit else "blue", shift=-0.08, gloss=0.7, contrast=0.7, paint=facets(t))
        y = 20.4 + 1.2 * math.sin(t * math.tau)
        m.cylinder((0, y + 8.0, 0), 2.2, 8.4, gem, top=14.4)
        m.cylinder((0, y + 27.6, 0), 14.4, 11.4, gem, top=0.8)
        _claws(m, 17.0, 7.4, 11.0, 10.8, 1.7, GOLD)
    return m
