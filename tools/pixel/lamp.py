"""A lâmpada pequena, com aro de ferro e vidro na cor da porta. Na grade que pede vários
acionadores há uma para cada um, e ela acende quando ele é acionado. É a mesma que acende no
meio do cata-vento travado."""

import math

import numpy as np

from . import fx, palette

# O lado do desenho, com o contorno, e os raios do aro e do vidro.
SIDE = 15
RIM, GLASS = 6.5, 4.4
# O quadro das folhas, com folga para os raios do acender, e onde fica o meio da lâmpada.
CELL, MIDDLE = 27, 12
# O acender, quadro a quadro: o vidro e até onde vai cada raio, de onde ele sai. O último
# quadro é o que fica.
STEPS = (("warm", None), ("white", (7, 11)), ("white", (9, 11)), ("lit", (10, 11)), ("lit", None))
# Pontos por lado de um pixel, na conta do que o cobre.
FINE = 5


def lamp(ramp, state="off"):
    """A lâmpada, de SIDE pixels de lado: off, warm, white ou lit."""
    tones, iron = palette.RAMPS[ramp], palette.RAMPS["iron"]
    y, x = np.mgrid[0 : SIDE * FINE, 0 : SIDE * FINE]
    x, y = (x + 0.5) / FINE - SIDE / 2.0, (y + 0.5) / FINE - SIDE / 2.0
    far = np.hypot(x, y)
    # Quanto cada ponto olha para a luz, que vem do alto, à esquerda.
    toward = -(x + y) / np.maximum(far, 0.01) / math.sqrt(2)
    lit = state != "off"
    colors = [*iron, *tones, palette.WHITE, palette.INK]
    first = len(iron)
    white, ink = first + len(tones), first + len(tones) + 1
    ring = np.select([toward > 0.55, toward > -0.1, toward > -0.7], [4, 3, 2], 1) + int(lit)
    core = np.hypot(x + 0.7, y + 0.7)
    if state == "white":
        glass = np.where(far < GLASS - 0.9, white, first + 5)
    elif state == "lit":
        glass = np.select([core < 1.3, core < 2.6, core < 4.2], [white, first + 5, first + 4], first + 3)
    else:
        glint = np.hypot(x + 1.7, y + 1.7) < 1.0
        low = (toward < -0.5) & (far > 2.4) & (far < 3.7)
        glass = np.select([glint, low], [first + 3, first + 2], first + 1) + 2 * int(lit)
    # A sombra do aro no vidro, só do lado da luz.
    shade = (far >= GLASS) & (far < GLASS + 0.75) & (toward > -0.2)
    kind = np.where(far < GLASS, glass, np.where(shade, first + 2 if lit else ink, ring))
    kind = np.where(far < RIM, kind, -1)
    cells = kind.reshape(SIDE, FINE, SIDE, FINE).swapaxes(1, 2).reshape(SIDE, SIDE, -1)
    votes = (cells[..., None] == np.arange(-1, len(colors))).sum(axis=2)
    chosen = votes.argmax(axis=2) - 1
    out = fx.blank(SIDE, SIDE)
    for index, color in enumerate(colors):
        out[chosen == index] = (*palette.rgb(color), 255)
    return fx.outline(out)


def lighting(ramp, step):
    """Um quadro do acender, com o meio da lâmpada em MIDDLE."""
    state, rays = STEPS[step]
    out = shown(ramp, state)
    if rays:
        near, end = rays
        for away in range(near, end + 1):
            color = palette.WHITE if away < end - 1 else palette.RAMPS[ramp][5]
            for x, y in ((away, 0), (-away, 0), (0, away), (0, -away)):
                out[MIDDLE + y, MIDDLE + x] = (*palette.rgb(color), 255)
    return out


def shown(ramp, state="off"):
    """A lâmpada parada, no quadro da folha."""
    out = fx.blank(CELL, CELL)
    corner = MIDDLE - SIDE // 2
    out[corner : corner + SIDE, corner : corner + SIDE] = lamp(ramp, state)
    return out
