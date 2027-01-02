"""As estacas da grade. Cada uma é uma peça em pé, que sobe de um buraco no chão, e por
isso a perspectiva da grade está certa em qualquer sentido. A cabeça diz o que a abre."""

import math
from functools import partial

from .. import palette
from ..sdf import Material, Model
from . import jingle, pinwheel
from .doors import up

IRON = Material("iron", gloss=0.4, shift=0.03)
DARK = Material("iron", shift=-0.12)
STEEL = Material("steel", gloss=0.8)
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
    """Disco verde com a ampulheta, a do botão de tempo (timed_plate.py)."""
    with m.push((0, y + 9.0, 0), (66, 0, 0)):
        m.cylinder((0, 0, 0), 9.8, 3.4, _paint("green", 0.02), round=1.4)
        m.cylinder((0, 2.6, 0), 7.4, 1.4, Material("green", shift=-0.26))
    rows = ["nnnnnnn", ".n...n.", "..nmn..", "...m...", "..n.n..", ".nmmmn.", "nnnnnnn"]
    m.stamp((0, y + 9.6, 6), rows, {"n": palette.RAMPS["green"][6], "m": palette.RAMPS["gold"][4]}, depth=22)


def _wheel(m, y):
    """O cata-vento, menor, com as pás de papel."""
    m.cylinder((0, y + 0.8, 0), COLUMN + 0.4, 0.6, DARK)
    m.limb((0, y, 0), (0, y + 13, 0), 1.7, 1.5, STEEL)
    pinwheel.wheel(m, (0, y + 14.0, 6), 13, 0.05)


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
    "barrier": (jingle.head("blue"), 23.8),
    "barrier_alt": (jingle.head("orange"), 23.8),
    "torch": (_flame, 23.4),
    "timed": (_clock, 18.4),
    "eye": (jingle.head("purple"), 23.8),
    "pinwheel": (_wheel, 21.5),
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
