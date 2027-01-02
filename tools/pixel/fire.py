"""Fogo que corre: a bola de fogo e o estouro dela.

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


def braid(t, size, radius, tail=1.0):
    """A bola do Fogo x3: o fogo sai dela em três línguas, que se trançam na cauda. Numa volta de
    t, a trança dá uma volta. As medidas são as de comet."""
    x, y = fx.grid(size, size)
    back, side = size / 2 + radius * 0.35 - x, y - size / 2
    u, far = np.clip(back / (radius * 3.5 * tail), 0, 1.4), np.hypot(side, back) / radius
    along, across = back * 24 / radius - t * FIELD[1], side * 30 / radius
    lick = _flow(LICK, along + _flow(FINE, along, across + 17) * 18, across + 40)
    heat = np.where(back > radius * 1.2, -1, 1.18 - far**1.8 * 0.86 + lick * 0.22)
    near, hot, edges = [], [], []
    for i in range(3):
        turn = math.tau * (i / 3 + t - 0.95 * u)
        near.append(np.cos(turn))
        wide = radius * 0.56 * (1 + 0.18 * near[i]) * (1 - 0.55 * np.clip(u, 0, 1) ** 1.5) * (1 + 0.7 * np.clip(1 - u * 3, 0, 1))
        v = np.abs(side - np.sin(turn) * radius * 0.52 * np.clip(u * 2.4, 0, 1) * (1 - 0.15 * u)) / wide
        tongue = 1.10 - v**1.9 * 0.95 - u * 0.62 + lick * (0.10 + 0.95 * u) + near[i] * 0.05
        tongue -= fx.ease(u, 0.72 + 0.10 * (i * 2 % 3), 1.08 + 0.06 * i) * 1.6
        hot.append(np.where(back < -radius * 0.2, -1, tongue))
        # Quanto ela apaga a que passa por trás: mais na beira, que assim tem contorno.
        edges.append(np.where(v < 1, 0.55 + 0.75 * v**4, 1.3 * np.clip(1 - (v - 1) / 0.28, 0, 1)))
    loose = fx.ease(far, 0.9, 1.7)
    for i in range(3):
        hidden = sum(edges[j] * fx.ease(near[j] - near[i], 0.0, 0.7) for j in range(3) if j != i)
        # O sulco entre duas línguas é brasa. Vazado, ele cortava a cauda em pedaços.
        heat = np.maximum(heat, np.maximum(hot[i] - hidden * loose, np.minimum(hot[i], 0.15)))
    image = fx.levels(heat, "fire", (0.08, 0.20, 0.40, 0.62, 0.84, 1.02), (1, 2, 3, 4, 5, palette.WHITE))
    for a, b, _c, _d in fx.scatter(9, 31):
        age = (t + a) % 1.0
        if age <= tail:
            top = size / 2 + (b - 0.5) * 2 * radius * (0.8 + 0.8 * age)
            _spark(image, size / 2 - radius * (0.6 + 3.0 * age), top, 3 if age < 0.35 else 2 if age < 0.7 else 1, 4 if age < 0.5 else 3)
    return image


def _unwound(angle, far, t, opened):
    """O calor das três línguas da trança, que se abrem girando. far é a distância do meio, em
    raios."""
    heat, out = np.full_like(far, -1), far / (0.75 + 1.05 * opened)
    half = 0.46 * np.clip(1 - out, 0, 1) ** 0.75 + 0.02
    for i in range(3):
        off = (angle - i / 3 * math.tau - 0.5 - t * 1.5 + out * (1.9 - 0.9 * opened) + math.pi) % math.tau - math.pi
        tongue = 1.26 - (off * far / half) ** 2 * 0.9 - 0.62 * out**1.5
        heat = np.maximum(heat, np.where((out < 1) & (np.abs(off) < 1.6), tongue, -1))
    return heat


def burst(t, size, radius, braided=False):
    """Estouro da bola de fogo: um clarão de onde saem línguas curtas, que esfriam presas a
    ele. O que se solta são brasas, que voam e caem, e a fumaça, que se abre em crescentes. No da
    bola trançada, as três línguas se desenrolam, e o miolo fica branco por mais tempo."""
    white, embers, puffs = (0.4, 19, 8) if braided else (0.2, 13, 6)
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
    if braided:
        heat = np.maximum(heat, _unwound(angle, far / radius, t, opened))
    # Ele esfria da beira para o meio e aos pedaços, para não sobrar uma bola inteira.
    heat -= fx.ease(t, 0.06, 0.86) * (1.42 + 0.45 * far / radius) - grain * 0.8 * fx.ease(t, 0.1, 0.5)
    image = fx.blank(size, size)
    if t >= 0.2:
        u = (t - 0.2) / 0.8
        balls, bites = fx.lobes(u, (c, c), puffs, 7, 6 * k, (6 * k, 17 * k), (6.0 * k, 10.5 * k), 10.5 * k, slow=0.55, shut=0.10)
        mask, light, _ = fx.cloud(size, size, balls, 7, rough=0.10, merge=1.8 * k, bites=bites, frayed=0.15)
        image = fx.paint(mask, 0.03 + 0.60 * light**1.8, "fur")
    image = fx.over(image, fx.levels(heat, "fire", (0.06, 0.20, 0.38, 0.58, 0.82), (1, 2, 3, 4, 5)))
    if t < white:
        image[heat > 0.98] = (*palette.rgb(palette.WHITE), 255)
    for i, (a, b, late, d) in enumerate(fx.scatter(embers, 80) if t >= 0.2 else ()):
        turn, age = (i + 1.6 * a) / embers * math.tau, t - 0.25 * late
        run = radius * (0.4 + (0.25 + 1.35 * b) * opened)
        left, top = c + math.cos(turn) * run, c + math.sin(turn) * run * 0.9 + 16 * k * t * t
        wide = 3 if age < 0.25 + 0.2 * d else 2 if age < 0.6 else 1
        tone = 5 if age < 0.2 else 4 if age < 0.4 else 3 if age < 0.62 else 2
        left, top = int(left), int(top)
        image[top : top + wide, left : left + wide] = (*palette.ramp("fire")[tone], 255)
    return image
