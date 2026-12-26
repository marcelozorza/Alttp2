"""O encaixe do frisbee, na sala da pantera: um buraco redondo na parede, do tamanho do
disco, com o avesso dele no fundo, a mesma faixa e a mesma patinha. O esmalte da beira é do
verde da borracha. Aberto, ele e as duas lâmpadas acendem. Quatro dentes de aço esperam
dobrados para fora e se fecham na beira do frisbee. Usado, uma porta de ferro o tapa."""

import math

import numpy as np

from ..sdf import Material, Model
from . import items

# O raio do buraco e a fundura dele.
HOLE = 18.0
DEEP = 9.0
IRON = Material("iron", gloss=0.5, shift=-0.08)
DARK_IRON = Material("iron", gloss=0.3, shift=-0.22)
TOOTH = Material("steel", gloss=0.7, shift=0.04)
TUNNEL = Material("iron", shift=-0.34, contrast=0.8)
FLOOR = Material("green", glow=0.02)
GROOVE = Material("green", glow=0.24)
PRINT = Material("green", glow=0.40)
# A beira esmaltada e as lâmpadas de quem está fechado.
DULL = Material("iron", shift=-0.24, contrast=0.6)
FACING = (90, 0, 0)
# O dente: onde ele gira, a partir da beira do buraco, o comprimento e o ângulo dele dobrado
# para fora e fechado, contado de quem aponta para o meio do buraco.
HINGE = 4.4
BITE = 9.6
FOLDED, SHUT = 158.0, 6.0


def socket(state="open", disc=None, lit=0.5, bite=0.0, aside=False):
    """Virado para +z, com o meio do buraco na origem. disc é quanto o frisbee está para fora,
    quanto treme para um lado e quanto ainda está deitado. lit é a força da luz, e bite,
    quanto os dentes se fecharam, de 0 a 1. aside é o da parede do oeste, com o alto para fora
    da sala."""
    m = Model()
    m.push(rot=(0, 0, 90) if aside else (0, 0, 0))
    lamp = Material("green", glow=0.36 + 0.58 * lit) if lit else DULL
    enamel = Material("green", glow=0.80) if lit > 0.9 else Material("green", shift=0.28 * lit - 0.02, gloss=0.7) if lit else DULL
    if state == "shut":
        lamp = enamel = DULL
    # A trave de ferro que o prende nos tijolos, com uma lâmpada em cada ponta.
    for way in (-1, 1):
        m.box((way * 29.0, 0, -6.0), (8.0, 7.0, 2.6), DARK_IRON, round=1.6)
        m.box((way * 34.0, 0, -4.4), (7.0, 10.4, 2.8), IRON, round=2.4)
        m.ring((way * 34.0, 0, -1.4), 4.4, 1.5, IRON, rot=FACING)
        m.ball((way * 34.0, 0, -1.8), (3.9, 3.9, 2.6), lamp)
    # O tubo: anéis até o fundo, para se ver a parede de dentro dele.
    m.ring((0, 0, -4.0), HOLE + 3.4, 3.8, IRON, rot=FACING)
    for step in range(1, 5):
        m.ring((0, 0, -step * DEEP / 4), HOLE + 0.8, 1.6, TUNNEL, rot=FACING)
    m.ring((0, 0, 0.0), HOLE + 1.4, 1.9, enamel, rot=FACING)
    _teeth(m, bite)
    if state == "shut":
        m.cylinder((0, 0, -2.4), HOLE, 1.0, DARK_IRON, rot=FACING)
        for way in (-1, 1):
            m.box((way * 7.0, 0, -1.0), (1.2, 13.0, 0.8), IRON, round=0.6)
        m.box((0, 0, -0.6), (HOLE - 1.4, 2.0, 1.0), IRON, round=0.8)
        return m
    m.cylinder((0, 0, -DEEP), HOLE, 0.8, FLOOR, rot=FACING)
    m.ring((0, 0, -DEEP + 1.0), 12.2, 1.0, GROOVE, rot=FACING)
    _print(m, -DEEP + 1.0)
    if disc:
        out, sway, lying = disc
        with m.push((sway, 0, out - 3.4), (90.0 - lying, 0, sway * 3.0)):
            items.disc(m)
    return m


def _teeth(m, bite):
    """Os quatro dentes, nas diagonais, para não tapar a patinha."""
    turn = math.radians(FOLDED + (SHUT - FOLDED) * bite)
    inward, out = math.cos(turn), math.sin(turn)
    for i in range(4):
        a = (i + 0.5) * math.tau / 4
        way = np.array([math.cos(a), math.sin(a), 0.0])
        root = way * (HOLE + HINGE) + (0, 0, 0.6)
        tip = root - way * BITE * inward + (0, 0, BITE * out * 0.8 + 1.0)
        m.ball(root, 2.6, IRON)
        m.limb(root, tip, 2.3, 0.9, TOOTH)


def _print(m, z):
    """A patinha do frisbee, afundada."""
    m.ball((0, -3.2, z), (4.6, 3.4, 0.7), PRINT)
    for x, y in items.TOES:
        m.ball((x, -y, z), (2.0, 2.4, 0.7), PRINT)
