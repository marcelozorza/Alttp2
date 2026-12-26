"""A lâmpada pequena, com aro de ferro e vidro na cor da porta. Na grade que pede vários
acionadores há uma para cada um, numa placa de ferro, e ela acende quando ele é acionado. É a
mesma que acende no meio do cata-vento travado."""

import math

import numpy as np

from . import fx, palette

# O lado da lâmpada solta e o da que vai na placa, com o contorno, e o lado da placa. Postas a
# cada 24 pixels, as placas encostam e viram uma régua só.
SIDE, SET, PLATE = 15, 17, 23
# A largura do aro.
RING = 2.0
# O quadro da folha, com folga para os raios do acender, e onde fica o meio da lâmpada.
CELL, MIDDLE = 39, 18
# O acender, quadro a quadro: o vidro, e onde cada raio começa e acaba, a partir do meio. O
# último quadro é o que fica.
STEPS = (("warm", None), ("white", (9, 17)), ("white", (12, 17)), ("lit", (15, 17)), ("lit", None))
# Pontos por lado de um pixel, na conta do que o cobre.
FINE = 5


def lamp(ramp, state="off", side=SIDE):
    """A lâmpada, de side pixels de lado: off, warm, white ou lit."""
    tones, iron = palette.RAMPS[ramp], palette.RAMPS["iron"]
    rim = side / 2.0 - 1.0
    edge, size = rim - RING, side / SIDE
    y, x = np.mgrid[0 : side * FINE, 0 : side * FINE]
    x, y = (x + 0.5) / FINE - side / 2.0, (y + 0.5) / FINE - side / 2.0
    far = np.hypot(x, y)
    # Quanto cada ponto olha para a luz, que vem do alto, à esquerda.
    toward = -(x + y) / np.maximum(far, 0.01) / math.sqrt(2)
    lit = state != "off"
    colors = [*iron, *tones, palette.WHITE, palette.INK]
    first = len(iron)
    white, ink = first + len(tones), first + len(tones) + 1
    ring = np.select([toward > 0.55, toward > -0.1, toward > -0.7], [4, 3, 2], 1) + int(lit)
    core = np.hypot(x + 0.7 * size, y + 0.7 * size) / size
    if state == "white":
        glass = np.where(far < edge - 0.9, white, first + 5)
    elif state == "lit":
        glass = np.select([core < 1.3, core < 2.6, core < 4.2], [white, first + 5, first + 4], first + 3)
    else:
        glint = np.hypot(x + 1.7 * size, y + 1.7 * size) < size
        low = (toward < -0.5) & (far > 2.4 * size) & (far < 3.7 * size)
        glass = np.select([glint, low], [first + 3, first + 2], first + 1) + 2 * int(lit)
    # A sombra do aro no vidro, só do lado da luz.
    shade = (far >= edge) & (far < edge + 0.75) & (toward > -0.2)
    kind = np.where(far < edge, glass, np.where(shade, first + 2 if lit else ink, ring))
    kind = np.where(far < rim, kind, -1)
    cells = kind.reshape(side, FINE, side, FINE).swapaxes(1, 2).reshape(side, side, -1)
    votes = (cells[..., None] == np.arange(-1, len(colors))).sum(axis=2)
    chosen = votes.argmax(axis=2) - 1
    out = fx.blank(side, side)
    for index, color in enumerate(colors):
        out[chosen == index] = (*palette.rgb(color), 255)
    return fx.outline(out)


def _plate(flash):
    """A placa de ferro, com um rebite em cada canto. flash são os tons que ela clareia."""
    tones = [(*palette.rgb(color), 255) for color in palette.RAMPS["iron"]]
    out = fx.blank(PLATE, PLATE)
    out[1:-1, 1:-1] = tones[2 + flash]
    out[1:-1, 1] = tones[3 + flash]
    out[1:-1, -2] = out[-2, 1:-1] = tones[1 + flash]
    out[1, 1:-1] = tones[4 + flash]
    for corner in np.ix_((1, -2), (1, -2)), np.ix_((3, -4), (3, -4)):
        out[corner] = tones[4 + flash] if corner[0][0, 0] == 3 else 0
    return fx.outline(out)


def shown(ramp, state="off"):
    """A lâmpada na placa, com o meio em MIDDLE."""
    out = fx.blank(CELL, CELL)
    for piece in (_plate(int(state == "white")), lamp(ramp, state, SET)):
        side = len(piece)
        corner = MIDDLE - side // 2
        part = out[corner : corner + side, corner : corner + side]
        part[:] = fx.over(part, piece)
    return out


def lighting(ramp, step):
    """Um quadro do acender."""
    state, rays = STEPS[step]
    out = shown(ramp, state)
    if rays:
        for away in range(rays[0], rays[1] + 1):
            color = palette.WHITE if away < rays[1] - 1 else palette.RAMPS[ramp][5]
            for x, y in ((away, 0), (-away, 0), (0, away), (0, -away)):
                out[MIDDLE + y, MIDDLE + x] = (*palette.rgb(color), 255)
    return out
