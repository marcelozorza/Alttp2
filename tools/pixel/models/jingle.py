"""O guizo de coleira, o interruptor de golpe: pende de uma tira de couro num gancho de
ferro, e a cor dele diz o que ele move. O mesmo guizo, menor, é a cabeça das estacas da
grade que ele abre."""

import math

import numpy as np

from .. import fx, palette
from ..sdf import Material, Model
from .objects import STONE, STONE_LOW

IRON = Material("iron", gloss=0.6, shift=0.08)
GOLD = Material("gold", gloss=0.7, shift=0.03)
SLIT = Material("nose", shift=-0.5, contrast=0.05)
LEATHER = Material("brown", shift=0.04, gloss=0.25)
# De cada cor, o esmalte e o metal da cinta. O de uma vez só vai do roxo ao cinza em dois
# passos e fica nele.
LOOKS = {
    "blue": (Material("blue", gloss=0.85, contrast=0.9), GOLD),
    "orange": (Material("ember", gloss=0.85, contrast=0.9), GOLD),
    "purple": (Material("purple", shift=0.04, gloss=0.85, contrast=0.9), GOLD),
    "fading": (Material("purple", shift=-0.14, gloss=0.4, contrast=0.75), Material("gold", shift=-0.16, gloss=0.3)),
    "faded": (Material("purple", shift=-0.30, gloss=0.2, contrast=0.6), Material("iron", shift=0.04, gloss=0.3)),
    "spent": (Material("iron", shift=-0.10, gloss=0.15, contrast=0.7), Material("iron", shift=0.02, gloss=0.3)),
}
# Graus do balanço em cada quadro, do lado do poste ao lado livre. O do meio é o repouso.
SWING = (-17, -13, -9, -6, -3, 0, 3, 6, 9, 13, 18, 23, 28)
CELL, FOOT = (75, 87), (36, 75)
# Raio do guizo, e o do que encabeça a estaca.
SIZE, SMALL = 13.4, 9.2
PEAL_CELL, PEAL_FOOT = (39, 45), (0, 21)


def bell(m, size, look):
    """O guizo, pendurado pela argola no ponto de cima."""
    enamel, trim = LOOKS[look]
    y = -size * 1.34
    m.ring((0, -size * 0.14, 0), size * 0.20, size * 0.085, trim, rot=(90, 0, 0))
    m.cylinder((0, y + size * 0.98, 0), size * 0.32, size * 0.08, trim, round=0.4)
    # Inclinado para a câmera, que olha de cima: assim a fenda se vê.
    with m.push((0, y, 0), (-17, 0, 0)):
        m.ball((0, 0, 0), size, enamel)
        m.cylinder((0, size * 0.16, 0), size * 1.05, size * 0.085, trim, round=size * 0.06)
        low = 0.30
        out = math.cos(math.asin(low))
        for angle in range(-44, 45, 4):
            turn = math.radians(angle)
            at = (math.sin(turn) * size * out, -size * low, math.cos(turn) * size * out)
            m.ball(at, (size * 0.07, size * 0.085, size * 0.10), SLIT)
        for angle in (-50, 50):
            turn = math.radians(angle)
            m.ball((math.sin(turn) * size * out, -size * low, math.cos(turn) * size * out), size * 0.19, SLIT)


def hook(look, swing=0.0):
    """O gancho de ferro no bloco de pedra, com o guizo pendurado. swing são os graus dele
    para a direita."""
    m = Model()
    z, post, arm, tall = -8, -14.5, 10.6, 50
    _enamel, trim = LOOKS[look]
    m.box((post + 1.0, 3.0, z), (9.6, 3.0, 8.0), STONE_LOW, round=1.3)
    m.box((post + 0.4, 8.0, z), (6.6, 2.4, 5.6), STONE, round=1.0)
    m.limb((post, 9, z), (post, tall, z), 2.7, 2.4, IRON)
    m.cylinder((post, 13.0, z), 3.9, 1.4, trim, round=0.5)
    bend = [(post + arm * (1 - math.cos(t)), tall + 10.8 * math.sin(t)) for t in np.linspace(0, math.pi * 0.98, 10)]
    for (ax, ay), (bx, by) in zip(bend, bend[1:]):
        m.limb((ax, ay, z), (bx, by, z), 2.4, 2.3, IRON)
    x, y = bend[-1]
    m.limb((x, y, z), (x + 0.4, y - 2.2, z), 2.3, 1.7, IRON)
    with m.push((x + 0.8, y + 0.5, z + 2.0), (0, 0, swing)):
        m.box((0, -5.4, 0), (2.9, 6.2, 1.5), LEATHER, round=0.8)
        m.box((0, -4.6, 1.6), (3.6, 3.2, 0.9), trim, round=0.7)
        m.box((0, -4.6, 2.3), (1.9, 1.7, 0.6), LEATHER, round=0.3)
        # O guizo passa um pouco da tira, como a ponta de um chicote.
        with m.push((0, -10.4, 1.5), (0, 0, swing * 0.35)):
            bell(m, SIZE, look)
    return m


def head(look):
    """O guizo que encabeça a estaca, de pé na coluna."""

    def draw(m, y):
        with m.push((0, y + 1.0 + SMALL * 2.34, 0)):
            bell(m, SMALL, look)

    return draw


def peal(ramp, step):
    """O toque do guizo, com a origem no meio dele: dois arcos à direita, que se afastam e se
    afinam até sumir."""
    width, height = PEAL_CELL
    tones = [palette.rgb(c) for c in palette.RAMPS[ramp]]
    x, y = fx.grid(width, height)
    x, y = x - PEAL_FOOT[0], y - PEAL_FOOT[1]
    far, turn = np.hypot(x, y), np.abs(np.degrees(np.arctan2(y, x)))
    out = fx.blank(width, height)
    for gap, wide, tone in ((0.0, 34, 5), (6.0, 27, 4)):
        wide -= step * 2.5
        thick = (1.7 - step * 0.2) * np.clip(1.25 - (turn / wide) ** 2, 0, 1)
        out[(np.abs(far - SIZE - 5.0 - step * 2.0 - gap) < thick) & (turn < wide)] = (*tones[tone], 255)
    return out
