"""A grade de lanças no alto das paredes que não se pulam (world/railing.gd), uma por tema.

Há uma lança a cada 16 pixels, três por casa, nos dois sentidos. Vista de frente ou de lado ela é
a mesma, de pé: de lado, uma fica na frente da outra, e só a ponta da de trás aparece.
"""

import numpy as np

from . import palette

# A lança e a trave, linha por linha, do alto ao pé: contorno, haste (clara, escura), ponta (clara,
# média, escura) e anel (claro, escuro).
SPEAR = """
.....oo.....
....oAoo....
....oACo....
...oABCo....
...oABCCo...
..oAABCCo...
..oAABCCCo..
..oABBCCCo..
...oBBCCo...
....oBCo....
...oRRrro...
...orrrro...
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
....oHho....
"""
PITCH = 16
# As linhas das duas travessas, de cima, e o que elas têm: contorno, clara, escura e contorno.
RAILS = (12, 19)
RAIL = "oHho"
# A folha tem quatro desenhos: a lança sozinha, com as travessas para a esquerda, para a direita e
# para os dois lados. A sobra completa o múltiplo de 3.
SIDES = ((), (0,), (1,), (0, 1))
SPARE = 2
# De cada tema: a rampa e os tons da haste (claro, escuro), os da ponta (claro, médio, escuro) e os do
# anel (claro, escuro).
METALS = {
    "stone": (("iron", 4, 2), ("gold", 4, 3, 2), ("iron", 5, 3)),
    "castle": (("iron", 4, 2), ("gold", 4, 3, 2), ("gold", 3, 2)),
    "ice": (("steel", 3, 1), ("gold", 5, 4, 2), ("steel", 4, 2)),
    "moss": (("brown", 4, 2), ("orange", 4, 3, 2), ("brown", 5, 3)),
    "kennel": (("iron", 4, 2), ("bone", 4, 3, 2), ("iron", 4, 3)),
    "windmill": (("iron", 4, 2), ("steel", 5, 4, 2), ("orange", 3, 2)),
    "sky": (("slate", 3, 1), ("gold", 4, 3, 2), ("gold", 3, 2)),
    "mine": (("iron", 4, 2), ("steel", 4, 3, 2), ("orange", 3, 2)),
    "keep": (("iron", 4, 2), ("steel", 5, 4, 2), ("gold", 3, 2)),
}


def _inks(theme):
    """A cor de cada letra de SPEAR."""
    shaft, tip, ring = METALS[theme]
    tone = lambda metal, i: palette.ramp(metal[0])[metal[i]]
    return {
        "o": palette.rgb(palette.INK),
        "H": tone(shaft, 1),
        "h": tone(shaft, 2),
        "A": tone(tip, 1),
        "B": tone(tip, 2),
        "C": tone(tip, 3),
        "R": tone(ring, 1),
        "r": tone(ring, 2),
    }


def _spear(inks, sides):
    """Uma lança e, por trás dela, as travessas que vão até as vizinhas de sides."""
    rows = SPEAR.split()
    image = np.zeros((len(rows), PITCH, 4), np.uint8)
    for side in sides:
        half = slice(side * PITCH // 2, (side + 1) * PITCH // 2)
        for top in RAILS:
            for step, letter in enumerate(RAIL):
                image[top + step, half] = (*inks[letter], 255)
    left = (PITCH - len(rows[0])) // 2
    for y, row in enumerate(rows):
        for x, letter in enumerate(row, left):
            if letter != ".":
                image[y, x] = (*inks[letter], 255)
    return image


def sheet(theme):
    inks = _inks(theme)
    spears = [_spear(inks, sides) for sides in SIDES]
    return np.pad(np.hstack(spears), ((0, 0), (0, SPARE), (0, 0)))
