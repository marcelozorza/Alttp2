"""O redemoinho do buraco negro do castelo final (world/black_hole.gd), visto lá embaixo, no fundo
dele: um círculo de três braços iguais que descem girando para o miolo preto. Escuro na beira,
para sair do breu do buraco, e um pouco mais claro perto do meio.

Cada ponto do quadro tem o braço em que está, de 0 a 1 de uma beira dele à outra, e a descida, de
0 na beira do círculo a 1 no miolo. As pinceladas se medem nesses dois, e o giro só empurra o
braço: um terço de volta fecha o laço.
"""

import functools
import math

import numpy as np
from scipy import ndimage

from .. import palette
from ..ground import Rng, fbm
from ..sheet import Sheet

CELL, FOOT = (126, 108), (63, 54)
# O círculo, em pixels, e quanto o miolo, que é o mais fundo, desce na tela, em raios.
WIDE, TALL, SINK = 92, 78, 0.16
ARMS, FRAMES, TICKS = 3, 8, 6
# O raio do miolo, em parte do círculo, e as voltas que um braço dá até ele.
CORE, TURNS = 0.17, 1.0
# As pinceladas de um braço, da mais escura à mais clara: o tom, quantas, o lugar no braço, a meia
# largura em pixels na beira do círculo, a descida em que começam e o quanto descem.
STROKES = (
    (1, 3, (0.0, 1.0), (4.0, 6.0), (-0.10, 0.0), (0.40, 0.60)),
    (2, 1, (0.30, 0.30), (9.5, 9.5), (0.16, 0.16), (1.0, 1.0)),
    (2, 6, (0.45, 0.98), (1.7, 3.2), (0.14, 0.45), (0.25, 0.50)),
    (3, 5, (0.14, 0.46), (2.0, 4.2), (0.12, 0.45), (0.22, 0.45)),
    (4, 3, (0.12, 0.34), (1.7, 2.8), (0.42, 0.62), (0.16, 0.34)),
)
SEED = 31
# O quanto a mão treme: o desvio de uma pincelada no braço, o da largura dela e o da beira.
SWAY, FRAY, NIBBLE = 0.14, 0.6, 0.05
# A beira do círculo cheio, em raios, e a menor mancha, em pixels.
RIM, LEAST = 0.93, 6
COLORS = [palette.rgb(palette.BLACK)] + palette.ramp("purple")[:4]


def items():
    return [Sheet("black_hole", CELL, FOOT).run("spin", _whirl, FRAMES, TICKS)]


@functools.cache
def _lay():
    """De cada ponto do quadro: a distância do miolo, o braço, a descida e quanto o braço muda de
    um ponto para o vizinho."""
    y, x = np.mgrid[0 : CELL[1], 0 : CELL[0]] + 0.5
    x, y = (x - FOOT[0]) / (WIDE / 2), (y - FOOT[1]) / (TALL / 2) - SINK
    # Os círculos descem com a fundura: o de raio r tem o centro em SINK * (1 - r).
    share = (y * SINK + np.sqrt((y * SINK) ** 2 + (1 - SINK**2) * (x**2 + y**2))) / (1 - SINK**2)
    down = np.log(np.maximum(share, 1e-3)) / math.log(CORE)
    around = np.arctan2(y + SINK * share, x) / math.tau
    steep = ARMS / (np.maximum(share, 0.02) * (WIDE + TALL) / 4) * math.hypot(1 / math.tau, TURNS / math.log(CORE))
    return share, (around + TURNS * down) * ARMS, down, steep


@functools.cache
def _strokes():
    rng = Rng(SEED)
    return [(tone, *(rng.uniform(*span) for span in spans)) for tone, count, *spans in STROKES for _ in range(count)]


@functools.cache
def _tremble(seed):
    return fbm((96, 96), (8, 5), SEED + seed, 2) * 2 - 1


def _whirl(t):
    """O círculo com t de um terço de volta."""
    share, arm, down, steep = _lay()
    arm = arm - t

    def shake(seed):
        """O tremor da mão, preso ao braço, que gira com ele."""
        across, along = np.mod(arm, 1.0), np.clip((down + 0.3) / 1.6, 0, 0.99)
        return _tremble(seed)[(along * 96).astype(int), (across * 96).astype(int)]

    tones = np.where(share < RIM + NIBBLE * shake(1), 1, -1)
    swayed, frayed = arm + SWAY * shake(0), 1 + FRAY * shake(2)
    for tone, at, half, start, long in _strokes():
        gone = np.clip((down - start) / long, 0, 1)
        # Cheia no começo e em ponta no fim, e mais fina quanto mais funda.
        half = half * frayed * np.minimum(share, 1) ** 0.62 * np.sin(math.pi * gone**0.7) ** 0.65
        away = np.abs(np.mod(swayed - at + 0.5, 1.0) - 0.5) / steep
        tones[(away < half) & (half > 0.5)] = tone
    core = share < CORE
    tones[core] = 1
    tones = _chunky(tones)
    tones[core] = 0
    image = np.zeros(tones.shape + (4,), np.uint8)
    image[tones >= 0] = np.insert(np.array(COLORS, np.uint8), 3, 255, 1)[tones[tones >= 0]]
    return image


def _chunky(tones):
    """Só manchas de dois pontos de largura para cima, e nenhuma menor que LEAST: a que sobra toma
    o tom de quem está em volta."""
    out = np.full(tones.shape, -1)
    for tone in range(1, tones.max() + 1):
        out[ndimage.binary_opening(tones >= tone, np.ones((2, 2)))] = tone
    for tone in range(out.max(), -2, -1):
        spots, _count = ndimage.label(out == tone)
        sizes = np.bincount(spots.ravel())
        for spot in np.nonzero(sizes[1:] < LEAST)[0] + 1:
            here = spots == spot
            around = ndimage.binary_dilation(here) & ~here
            out[here] = np.bincount(out[around] + 1).argmax() - 1
    return out
