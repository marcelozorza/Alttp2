"""Os corações da vida: cheio, pela metade e vazio, o que se parte com uma pancada, o
que se enche e o que bate quando é o último."""

import math

import numpy as np

from . import fx, palette, sdf
from .plates import grid

# O quadro de um coração, com folga em volta para o que se quebra e salta. A origem é o
# canto do coração parado.
CELL = (45, 45)
CORNER = (9, 9)
SIZE = 6.4
# O tamanho do coração a cada quadro de uma batida, que são duas, a segunda mais fraca.
BEATS = (7.3, 6.9, SIZE, 6.9, 6.6, SIZE)
LIGHT = "#fffdf6"
# Cada caco do coração que se parte: para onde voa e o raio dele, em pixels.
SHARDS = ((-1.0, -0.8, 2.6), (-0.4, -1.25, 1.9), (0.35, -1.3, 2.6), (1.0, -0.75, 2.0), (1.2, 0.0, 2.4), (-1.25, 0.1, 1.9))
# As faíscas do coração que se enche: onde cada uma está e quando se abre, de 0 a 1.
GLINTS = ((9.5, -8.5, 0.35), (-10.5, -5.0, 0.55), (8.5, 6.5, 0.7))


def _edge(x, y, r):
    """Quanto o ponto está para dentro de um coração de lóbulos de raio r."""
    side = np.abs(x)
    lobe = r - np.hypot(side - r * 0.86, y + r * 0.62)
    # Do lóbulo à ponta, pela reta que encosta no círculo.
    flank = (r * 1.72 - y * 0.98 - side * 1.0) * 0.71
    body = np.minimum(flank, np.minimum(y + r * 0.62, (r * 1.75 - side)))
    return np.maximum(lobe, body)


def shape(points, r, ramp="red", shine=True):
    """Coração roliço, com brilho no lóbulo da esquerda. points são as coordenadas de
    cada pixel a partir do meio dele."""
    x, y = points[0], points[1] + r * 0.02
    d = _edge(x, y, r)
    image = np.zeros(d.shape + (4,), np.uint8)
    image[(d <= 0) & (d > -1.05)] = (*palette.rgb(palette.INK), 255)
    side = np.abs(x)
    # Em cima, cada lóbulo é uma bola. Embaixo, o corpo é um só.
    apart = np.clip((r * 0.35 - y) / (r * 0.9), 0, 1)
    nx, ny = (side - r * 0.80) * np.sign(x) * apart + x * 0.55 * (1 - apart), y + r * 0.55
    round_x, round_y = nx / (r * 1.1), ny / (r * 1.5)
    light = 0.56 - 0.30 * round_x - 0.42 * round_y - 0.34 * np.clip(1 - d / (r * 0.34), 0, 1) * (round_x + round_y > -0.35)
    if not shine:
        light = np.where(d < 1.4, 0.80, 0.44) - 0.10 * round_y
    colors = np.array(palette.ramp(ramp), np.uint8)
    tone = np.clip((light * len(colors)).astype(int), 1, len(colors) - 2)
    image[d > 0, :3] = colors[tone[d > 0]]
    image[d > 0, 3] = 255
    if shine:
        spot = np.hypot((x + r * 0.98) / 1.25, y + r * 0.86) < r * 0.30
        image[spot & (d > 1)] = (*palette.rgb(LIGHT), 255)
    return image


def heart(points, r=SIZE):
    """Coração de dois pontos de vida: cheio, pela metade e vazio."""
    full = shape(grid(*CELL), r)
    if points == 2:
        return full
    empty = shape(grid(*CELL), r, "iron", False)
    if points == 1:
        half = CELL[0] // 2
        empty[:, : half + 1] = full[:, : half + 1]
        ink = full[:, half, 3] > 0
        empty[ink, half, :3] = palette.rgb(palette.RAMPS["red"][1])
        empty[ink & (full[:, half, 0] < 60), half, :3] = palette.rgb(palette.INK)
    return empty


def _glare(r, color=LIGHT):
    """A silhueta do coração, de uma cor só."""
    x, y = grid(*CELL)
    out = fx.blank(*CELL)
    out[_edge(x, y + r * 0.02, r) > -1.05] = (*palette.rgb(color), 255)
    return out


def _half(side, turn, dx, dy, r):
    """Metade do coração partido, virada turn graus e fora do lugar. O corte é em
    dentes."""
    x, y = grid(*CELL)
    x, y = x - side * dx, y - dy
    c, s = math.cos(math.radians(side * turn)), math.sin(math.radians(side * turn))
    x, y = x * c + y * s, y * c - x * s
    out = shape((x, y), r)
    teeth = np.abs((y + 80) % 5 - 2.5) - 1.2
    out[(x - teeth) * side < 0] = 0
    whole = out[..., 3] > 0
    out[whole & ~sdf.move(whole, 0, side)] = (*palette.rgb(palette.INK), 255)
    return out


def crack(t):
    """O coração que se parte, com t de 0 a 1: o clarão, as duas metades que se abrem e
    caem e os cacos que voam."""
    if t == 0:
        return _glare(SIZE + 0.6)
    out = fx.blank(*CELL)
    if t < 0.9:
        for side in (-1, 1):
            out = fx.over(out, _half(side, 34 * t, 1 + 5 * t, 9 * t * t - 1, SIZE * (1.06 - 0.5 * t * t)))
    colors = palette.ramp("red")
    x, y = grid(*CELL)
    for along, up, r in SHARDS:
        away, fallen = 5 + 12 * t, 14 * t * t
        side, down = x - round(along * away), y - round(up * away + fallen)
        chip = np.abs(side) + np.abs(down) < r * (1.2 - 0.75 * t)
        out[chip] = (*colors[2], 255)
        out[chip & (side + down < 0.5)] = (*colors[4], 255)
    return out


def fill(t):
    """O coração que se enche, com t de 0 a 1: um clarão que cresce, passa do tamanho e
    se apaga em faíscas."""
    out = fx.blank(*CELL)
    if t < 0.15:
        return _glare(SIZE * 0.72)
    if t < 0.32:
        return _glare(SIZE + 1.0)
    if t < 0.48:
        out = heart(2, SIZE + 0.7)
        inside = out[..., 0] > palette.rgb(palette.INK)[0]
        out[inside, :3] = np.maximum(out[inside, :3], palette.ramp("red")[4])
        return out
    for x, y, start in GLINTS:
        reach = round(4.6 * math.sin(math.pi * min(1.0, max(0.0, (t - start + 0.25) / 0.5))))
        j, i = int(CELL[1] / 2 + y), int(CELL[0] / 2 + x)
        for k in range(-reach, reach + 1):
            color = LIGHT if abs(k) < reach / 2 else palette.RAMPS["red"][5]
            out[j + k, i] = out[j, i + k] = (*palette.rgb(color), 255)
    return out
