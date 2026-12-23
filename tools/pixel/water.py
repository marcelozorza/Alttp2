"""Água do gelo que derrete, que é a poça no chão, as gotas e o respingo, e a
névoa da cascata.

A poça é chata e deixa ver o chão por baixo. O que diz que é água são a beirada
e o reflexo comprido: a margem de trás é escura, e a da frente pega a luz.
"""

import math

import numpy as np

from . import fx, palette
from .ground import T, Rng
from .masonry import shift

TONES = palette.RAMPS["water"]
RAMP = palette.ramp("water")
# Quanto a água cobre o chão, no raso e no fundo.
SHALLOW, DEEP = 96, 150
# O chão é visto de cima e de frente: tudo o que é redondo nele achata.
FLAT = 0.66
# Reflexos, do maior ao menor: distância do meio da poça, em fração do tamanho
# dela, e metade do comprimento e da altura do reflexo.
GLINTS = ((-0.07, -0.13, 11, 1.7), (0.16, 0.11, 7, 1.2), (-0.21, 0.16, 5, 0.9), (0.22, -0.24, 6, 0.9), (0.0, 0.29, 7, 0.9))


def _depth(w, h):
    """Distância até a margem, em pixels: manchas redondas fundidas numa poça."""
    wide, tall = w * T, h * T
    y, x = np.mgrid[0:tall, 0:wide] + 0.5
    rng = Rng(w * 31 + h * 17 + 4)
    spots = [(wide / 2, tall / 2, min(wide * 0.36, tall * 0.36 / FLAT))]
    for _ in range(w * h * 5):
        r = rng.uniform(9, 17)
        spots.append((rng.uniform(r + 3, wide - r - 3), rng.uniform(r * FLAT + 3, tall - r * FLAT - 3), r))
    depth = np.full((tall, wide), -1e3)
    for cx, cy, r in spots:
        near = r - np.hypot(x - cx, (y - cy) / FLAT)
        # Funde as manchas vizinhas numa curva só.
        blend = np.clip(1 - np.abs(depth - near) / 8, 0, 1)
        depth = np.maximum(depth, near) + blend * blend * 2
    return depth + fx.noise(wide, tall, 9, w + h * 5) * 1.6


def puddle(w, h, fill):
    """Poça de w por h casas. fill vai de 1, cheia, a 0, seca."""
    depth = _depth(w, h)
    depth -= (1 - fill) * depth.max()
    mask = _smooth(depth > 0)
    out = np.zeros(mask.shape + (4,), np.uint8)
    out[mask] = (*RAMP[4], SHALLOW)
    out[mask & (depth > 4)] = (*RAMP[3], DEEP)
    _shine(out, mask & (depth > 2.5), w, h)
    out[mask & ~shift(mask, 1, 0)] = (*RAMP[1], 225)
    out[mask & ~shift(mask, -1, 0)] = (*RAMP[5], 255)
    return out


def _smooth(mask):
    """Tira os pontos soltos e as pontas finas que sobram quando a poça seca."""
    core = mask & shift(mask, 1, 0) & shift(mask, -1, 0) & shift(mask, 0, 1) & shift(mask, 0, -1)
    return core | shift(core, 1, 0) | shift(core, -1, 0) | shift(core, 0, 1) | shift(core, 0, -1)


def _shine(out, calm, w, h):
    """Reflexos deitados, finos nas pontas, só longe da margem."""
    y, x = np.mgrid[0 : h * T, 0 : w * T] + 0.5
    for across, along, half, thick in GLINTS[: 1 + w * h]:
        dx = (x - (0.5 + across) * w * T) / half
        dy = np.abs(y - (0.5 + along) * h * T)
        for grow, tone, alpha in ((1.35, 4, 200), (1.0, 6, 255)):
            out[calm & (dy < thick * grow * (1 - (dx / grow) ** 2))] = (*RAMP[tone], alpha)


def drop(size):
    """Gota no ar, comprida e com o brilho no alto."""
    side = 18
    body = fx.disc(side, side, size, TONES[4], flat=1.3)
    light = fx.disc(side, side, size * 0.5, TONES[6], (side / 2 - size * 0.3, side / 2 - size * 0.5), flat=1.3)
    return fx.outline(fx.over(body, light), TONES[1])


def splash(t):
    """Respingo onde a gota cai: um anel que se abre na água, cada vez mais
    fraco, e três pingos que sobem. t vai de 0 a 1."""
    wide, tall = 36, 30
    out = fx.ring(wide, tall, 2 + 6.5 * t, 2.4 - 1.2 * t, TONES[5], flat=0.5, alpha=int(220 - 140 * t))
    for side in (-1, 0, 1):
        at = (wide / 2 + side * (2 + 6 * t), tall / 2 - 3 - (30 - 6 * abs(side)) * t * (1 - t))
        out = fx.over(out, fx.disc(wide, tall, 1.5 - t, TONES[6], at))
    return out


# Quadro da névoa e o meio do pé da queda nele.
MIST_SIZE = (174, 78)
MIST_FOOT = (87, 57)


def mist(t):
    """Névoa ao pé da cascata: flocos de espuma que saltam da água, um véu mais
    alto e ralo por trás e gotas soltas. t de 0 a 1 fecha o laço."""
    wide, tall = MIST_SIZE
    cx, cy = MIST_FOOT
    out = fx.blank(wide, tall)
    for count, seed, reach, rise, size, alpha in ((12, 3, 50, 26, 10.0, 92), (20, 8, 51, 11, 6.4, 255)):
        balls = []
        for i, (a, b, c, d) in enumerate(fx.scatter(count, seed)):
            life = (t + a) % 1.0
            x = ((i + b) / count * 2 - 1) * reach
            fat = size * (0.6 + 0.6 * c) * math.sin(math.pi * life) ** 0.7
            balls.append((cx + x * (1 + 0.10 * life), cy + 3 - life * rise * (0.6 + 0.7 * d), fat))
        mask, light, _thick = fx.cloud(wide, tall, balls, seed, rough=0.16)
        layer = fx.paint(mask, 0.60 + 0.40 * light, "water")
        layer[mask, 3] = alpha
        out = fx.over(out, layer)
    for a, b, c, d in fx.scatter(16, 21):
        life = (t * 2 + a) % 1.0
        x = cx + (b * 2 - 1) * 52 + (c - 0.5) * 18 * life
        y = cy - 4 * (12 + 16 * d) * life * (1 - life)
        if life < 0.9:
            out[int(y) : int(y) + 1 + (d > 0.5), int(x)] = (*RAMP[6], 255)
    return out
