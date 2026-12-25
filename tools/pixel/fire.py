"""Fogo que corre: o jato do lança-chamas, a bola de fogo e o estouro dela.

O calor de cada ponto vem de ruídos que se repetem e correm com o fogo. Numa
volta de t eles andam o próprio comprimento, então o laço fecha. Tudo é
desenhado para a direita, e quem usa gira."""

import math

import numpy as np

from . import fx, palette
from .ground import fbm

FIELD = (128, 192)


def _noise(cells, seed, octaves=3):
    return fbm(FIELD, cells, seed, octaves) - 0.5


SLOW, LICK, FINE = _noise((3, 4), 5), _noise((9, 5), 11), _noise((14, 14), 23, 2)


def _flow(field, along, across):
    rows, columns = FIELD
    return field[np.floor(across).astype(int) % rows, np.floor(along).astype(int) % columns]


def _spark(image, left, top, size, tone):
    """Uma fagulha quadrada, só onde ainda não há fogo."""
    left, top = int(left), int(top)
    if left < 0 or top < 0:
        return
    spot = image[top : top + size, left : left + size]
    if spot.size and not spot[..., 3].any():
        spot[:] = (*palette.ramp("fire")[tone], 255)


JET_SIZE, JET_NOZZLE, JET_REACH = (222, 186), 8, 200.0


def jet(t, born=1.0, gone=0.0):
    """Jato que sai do bico, no meio da borda esquerda, e se abre em línguas.
    born é até onde ele já chegou, e gone, até onde já se soltou do bico."""
    x, y = fx.grid(*JET_SIZE)
    side = y - JET_SIZE[1] / 2
    far = np.hypot(x - JET_NOZZLE, side * 0.80) / JET_REACH
    u = np.clip((x - JET_NOZZLE) / JET_REACH, 0, 1.2)
    wide = 4.5 + 66 * u**0.78
    along, across = x - t * FIELD[1], side / (0.5 + 0.5 * wide / 34)
    sway = _flow(SLOW, along - x * 0.3 + 40, 64 + side * 0.2)
    bent = _flow(FINE, along, across + 17)
    core = 1 - np.abs((side + sway * 70 * u) / wide) ** 1.6
    heat = core * 0.66 + 0.30 - 0.36 * u**1.4
    churn = _flow(SLOW, along + bent * 26, across) * 1.3 + _flow(LICK, along + bent * 34, across + 40 + sway * 20) * 1.7
    heat += churn * (0.08 + 0.72 * u**0.9)
    if born < 1:
        heat -= fx.ease(far, born - 0.25, born + 0.03) * 1.3
    else:
        heat -= fx.ease(far, 0.70, 1.05) * 0.85 + fx.ease(x, JET_SIZE[0] - 18, JET_SIZE[0] - 3) * 1.2
    if gone:
        heat -= (1 - fx.ease(far, gone - 0.35, gone + 0.12)) * 1.4 + gone * gone * 0.16
    heat[(core < -0.6) | (x < JET_NOZZLE)] = -1
    image = fx.levels(heat, "fire", (0.10, 0.19, 0.36, 0.56, 0.78), (1, 2, 3, 4, 5))
    for a, b, c, _d in fx.scatter(11, 31):
        age = (t + a) % 1.0
        run = 0.45 + 0.60 * age
        if gone * 0.9 < run <= born:
            top = JET_SIZE[1] / 2 + (b - 0.5) * 2 * (18 + 62 * run) + math.sin(age * 7 + c * 6) * 4
            _spark(image, JET_NOZZLE + run * JET_REACH, top, 3 if age < 0.35 else 2 if age < 0.75 else 1, 4 if age < 0.6 else 3)
    return image


def comet(t, size, radius, white=False, tail=1.0):
    """Bola de fogo com o miolo no centro do quadro e a cauda em línguas. tail é o
    quanto da cauda já saiu."""
    x, y = fx.grid(size, size)
    back, side = size / 2 + radius * 0.35 - x, y - size / 2
    u = np.clip(back / (radius * 3.3 * tail), 0, 1.4)
    fine = 10 / radius
    along, across = back * 2.4 * fine - t * FIELD[1], side * 3.0 * fine
    bent = _flow(FINE, along, across + 17)
    sway = _flow(SLOW, along + 20, np.full_like(x, 64)) * 26 / fine * u
    wide = radius * (1 - 0.42 * np.clip(u, 0, 1) ** 1.4)
    v = np.where(back < 0, np.hypot(side, back) / radius, np.abs(side + sway) / wide)
    heat = 1.12 - v**1.8 * 0.86 - u * 0.90 + _flow(LICK, along + bent * 18, across + 40) * (0.15 + 2.3 * u)
    heat -= fx.ease(u, 0.80, 1.20) * 1.6
    heat[v > 1.35] = -1
    if tail < 1:
        heat = np.maximum(heat, 1.12 - (np.hypot(side, back) / radius) ** 1.8 * 0.86)
    image = fx.levels(heat, "fire", (0.10, 0.22, 0.42, 0.64, 0.90), (1, 2, 3, 4, 5))
    if white:
        image[heat > 1.02] = (*palette.rgb(palette.WHITE), 255)
    for a, b, _c, _d in fx.scatter(6, 31):
        age = (t + a) % 1.0
        if age > tail:
            continue
        top = size / 2 + (b - 0.5) * 2 * radius * (0.7 + 0.6 * age)
        _spark(image, size / 2 - radius * (0.6 + 2.8 * age), top, 2 if age < 0.6 else 1, 4 if age < 0.5 else 3)
    return image


def burst(t, size, radius):
    """Estouro da bola de fogo: um clarão de onde saem línguas curtas, que esfriam presas a
    ele. O que se solta são brasas, que voam e caem, e a fumaça, que se abre em crescentes."""
    x, y = fx.grid(size, size)
    c, k = size / 2, radius / 22
    dx, dy = x - c, (y - c) / 0.94
    angle, opened = np.arctan2(dy, dx), 1 - (1 - t) ** 2.4
    grain = fx.noise(size, size, 5.0 * k, 9)
    core = radius * (0.58 + 0.26 * opened) * (1 + 0.13 * np.sin(angle * 3 + 1.1) + 0.09 * np.sin(angle * 5 + 4 + t * 3))
    far = np.hypot(dx, dy)
    heat = 1.30 - (far / core) ** 2 * 0.9
    for i, (a, b, bend, d) in enumerate(fx.scatter(9, 3)):
        turn = (i + 0.7 * a) / 9 * math.tau
        long = radius * (0.72 + 0.50 * b) * (0.62 + 0.62 * opened)
        along = dx * math.cos(turn) + dy * math.sin(turn)
        aside = dy * math.cos(turn) - dx * math.sin(turn) - (bend - 0.5) * 1.5 * along * along / long
        s = np.clip(along / long, 0, 1)
        half = radius * (0.27 + 0.12 * d) * (1 - s) ** 0.7 + 0.01
        heat = np.maximum(heat, np.where((along > 0) & (along < long), 1.12 - (aside / half) ** 2 * 0.9 - 0.55 * s, -1))
    # Ele esfria da beira para o meio e aos pedaços, para não sobrar uma bola inteira.
    heat -= fx.ease(t, 0.06, 0.86) * (1.42 + 0.45 * far / radius) - grain * 0.8 * fx.ease(t, 0.1, 0.5)
    image = fx.blank(size, size)
    if t >= 0.2:
        u = (t - 0.2) / 0.8
        balls, bites = fx.lobes(u, (c, c), 6, 7, 6 * k, (6 * k, 17 * k), (6.0 * k, 10.5 * k), 10.5 * k, slow=0.55, shut=0.10)
        mask, light, _ = fx.cloud(size, size, balls, 7, rough=0.10, merge=1.8 * k, bites=bites, frayed=0.15)
        image = fx.paint(mask, 0.03 + 0.60 * light**1.8, "fur")
    image = fx.over(image, fx.levels(heat, "fire", (0.06, 0.20, 0.38, 0.58, 0.82), (1, 2, 3, 4, 5)))
    if t < 0.2:
        image[heat > 0.98] = (*palette.rgb(palette.WHITE), 255)
        return image
    for i, (a, b, late, d) in enumerate(fx.scatter(13, 80)):
        turn, age = (i + 1.6 * a) / 13 * math.tau, t - 0.25 * late
        run = radius * (0.4 + (0.25 + 1.35 * b) * opened)
        left, top = c + math.cos(turn) * run, c + math.sin(turn) * run * 0.9 + 16 * k * t * t
        wide = 3 if age < 0.25 + 0.2 * d else 2 if age < 0.6 else 1
        tone = 5 if age < 0.2 else 4 if age < 0.4 else 3 if age < 0.62 else 2
        left, top = int(left), int(top)
        image[top : top + wide, left : left + wide] = (*palette.ramp("fire")[tone], 255)
    return image
