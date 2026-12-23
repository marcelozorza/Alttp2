"""Água do gelo que derrete, que é a poça no chão, as gotas e o respingo, a água
parada das dungeons com a goteira que a enche, e a névoa da cascata.

A poça é chata e deixa ver o chão por baixo. O que diz que é água são a beirada
e o reflexo comprido: a margem de trás é escura, e a da frente pega a luz.
"""

import math

import numpy as np

from . import fx, palette
from .ground import T, Rng, over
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


def _depth(w, h, variant=0):
    """Distância até a margem, em pixels: manchas redondas fundidas numa poça."""
    wide, tall = w * T, h * T
    y, x = np.mgrid[0:tall, 0:wide] + 0.5
    rng = Rng(w * 31 + h * 17 + 4 + variant * 101)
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
    return depth + fx.noise(wide, tall, 9, w + h * 5 + variant) * 1.6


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


def _shine(out, calm, w, h, count=None, tones=((1.35, 4, 200), (1.0, 6, 255)), ramp=RAMP):
    """Reflexos deitados, finos nas pontas, só longe da margem."""
    y, x = np.mgrid[0 : h * T, 0 : w * T] + 0.5
    for across, along, half, thick in GLINTS[: count or 1 + w * h]:
        dx = (x - (0.5 + across) * w * T) / half
        dy = np.abs(y - (0.5 + along) * h * T)
        for grow, tone, alpha in tones:
            out[calm & (dy < thick * grow * (1 - (dx / grow) ** 2))] = (*ramp[tone], alpha)


# As poças de água parada: canto e tamanho de cada uma na folha, em casas, que
# world/room_floor.gd repete, e a forma dela (_depth).
POOLS = ((0, 0, 3, 2, 1), (3, 0, 3, 2, 8), (6, 0, 2, 1, 4), (6, 1, 2, 1, 6))
POOL_ROWS = 2
# As águas, uma embaixo da outra na folha, na ordem de world/dungeon_theme.gd: a
# rampa e quanto cada uma esconde do piso, na margem, no meio e no fundo. A
# pedra clara das ruínas pede um véu mais ralo, verde como o musgo dela.
WATERS = (("slate", (128, 150, 172)), ("green", (108, 130, 154)))


def pools():
    """Folha das poças. A água é um véu escuro que deixa ver a cor do piso, e o
    reflexo de quem passa e das tochas (world/mirror.gd) faz o resto. Em volta
    dela o piso está molhado."""
    out = fx.blank(max(x + w for x, _y, w, _h, _v in POOLS) * T, len(WATERS) * POOL_ROWS * T)
    for row, (name, veil) in enumerate(WATERS):
        for x, y, w, h, variant in POOLS:
            top = (row * POOL_ROWS + y) * T
            out[top : top + h * T, x * T : (x + w) * T] = _pool(w, h, variant, palette.ramp(name), veil)
    return out


def _pool(w, h, variant, ramp, veil):
    depth = _depth(w, h, variant) - 4
    mask = _smooth(depth > 0)
    out = np.zeros(mask.shape + (4,), np.uint8)
    out[_smooth(depth > -4)] = (*ramp[0], 62)
    for deep, alpha in zip((-9, 3, 8), veil):
        out[mask & (depth > deep)] = (*ramp[0], alpha)
    _shine(out, mask & (depth > 3), w, h, count=2, tones=((1.35, 2, 170), (1.0, 4, 200)), ramp=ramp)
    out[mask & ~shift(mask, 1, 0)] = (*palette.rgb(palette.INK), 190)
    out[mask & ~shift(mask, -1, 0)] = (*ramp[4], 190)
    return out


# Quadro da goteira, o ponto da água nele e os quadros da queda, dos anéis que
# ela abre e do anel de um passo.
LEAK_SIZE = (54, 132)
LEAK_FOOT = (27, 114)
FALLING, RIPPLING, STEPPING = 7, 13, 10


def leak():
    """Uma gota que cai do teto e abre dois anéis na poça."""
    falls = [lambda i=i: _falling((i + 1) / FALLING) for i in range(FALLING)]
    return falls + [lambda i=i: _splashed(i / RIPPLING) for i in range(RIPPLING)]


def tread():
    """O anel que cada passo abre na poça."""
    return [lambda i=i: _rippled([(4, 14, 5, i / STEPPING)]) for i in range(STEPPING)]


def _falling(t):
    out = fx.blank(*LEAK_SIZE)
    x, y = LEAK_FOOT[0], LEAK_FOOT[1] - int(round(104 * (1 - t * t)))
    out[max(y - 3 - int(5 * t), 0) : y, x] = (*RAMP[4], 200)
    out[y - 1 : y + 1, x - 1 : x + 2] = (*RAMP[5], 255)
    out[y - 1, x] = (*RAMP[6], 255)
    return out


def _splashed(t):
    """Os anéis e, no começo, três pingos que sobem e caem. t vai de 0 a 1."""
    out = _rippled([(2, 19, 4, (t - 0.3) / 0.7), (2, 19, 5, t)])
    if t < 0.35:
        for side in (-1, 0, 1):
            y = LEAK_FOOT[1] - int(4 + (10 - 4 * abs(side)) * math.sin(math.pi * t / 0.35))
            out[y : y + 2, LEAK_FOOT[0] + side * int(3 + 14 * t)] = (*RAMP[6], 255)
    return out


def _rippled(rings):
    """Anéis deitados que crescem e somem. De cada um: o raio no começo, quanto
    ele cresce, o tom e quanto já passou, de 0 a 1."""
    wide, tall = LEAK_SIZE[0], 36
    out = fx.blank(*LEAK_SIZE)
    for start, grows, tone, t in rings:
        if t >= 0:
            alpha = int(235 * (1 - t) ** 0.8)
            ring = fx.ring(wide, tall, start + grows * t, 1.9 - 0.9 * t, palette.RAMPS["slate"][tone], flat=0.5, alpha=alpha)
            over(out, ring, (LEAK_FOOT[1] - tall // 2, 0))
    return out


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
