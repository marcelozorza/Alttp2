"""Efeitos em duas dimensões: chama, rastro, nuvem, clarão. Cada função devolve
uma imagem RGBA só com cores da paleta. Sem contorno, porque luz não tem."""

import math

import numpy as np

from . import palette


def grid(width, height):
    """Centro de cada pixel."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    return x + 0.5, y + 0.5


def blank(width, height):
    return np.zeros((height, width, 4), np.uint8)


def levels(value, ramp, cuts, tones, alphas=None):
    """Pinta por faixas: acima de cuts[i] usa o tom tones[i] da rampa."""
    out = np.zeros(value.shape + (4,), np.uint8)
    colors = palette.ramp(ramp)
    for i, (cut, tone) in enumerate(zip(cuts, tones)):
        mask = value > cut
        out[mask, :3] = palette.rgb(tone) if isinstance(tone, str) else colors[tone]
        out[mask, 3] = 255 if alphas is None else alphas[i]
    return out


def over(below, above):
    """Põe um desenho sobre outro, com transparência."""
    a = above[..., 3:4].astype(np.float32) / 255
    b = below[..., 3:4].astype(np.float32) / 255
    alpha = a + b * (1 - a)
    color = np.where(alpha > 0, (above[..., :3] * a + below[..., :3] * b * (1 - a)) / np.maximum(alpha, 1e-6), 0)
    out = np.zeros_like(below)
    out[..., :3] = np.rint(color)
    out[..., 3] = np.rint(alpha[..., 0] * 255)
    return out


def flame(width, height, t, ramp="fire", seed=0.0, base=0.84, fat=0.36, lean=0.0, sparks=2, wild=1.0):
    """Chama que sobe e se desmancha. t de 0 a 1 fecha o laço."""
    x, y = grid(width, height)
    floor = height * base
    h = (floor - y) / floor
    turn = t * math.tau
    sway = (
        np.sin(turn + h * 4.2 + seed) * 0.10 + np.sin(turn * 2 - h * 7.0 + seed * 1.7) * 0.05
    ) * np.clip(h, 0, 1) * width * wild
    center = width / 2 + sway + lean * np.clip(h, 0, 1) * width
    up = np.clip(h, 0, 1)
    body = np.sqrt(np.clip(1 - ((up - 0.22) / 0.80) ** 2, 0, 1)) * np.clip(1.18 - up, 0, 1) ** 0.75
    lick = 1 + 0.22 * np.sin(turn * 2 + up * 11 + seed * 2.3) * up
    half = np.maximum(width * fat * body * lick, 0.01)
    below = np.clip((y - floor) / (height - floor + 1e-6), 0, 1)
    half = np.where(y > floor, width * fat * 0.92 * np.sqrt(np.clip(1 - below**2, 0, 1)) + 0.01, half)
    side = np.abs(x - center) / half
    value = (1 - side**2) * (1.05 - up * 0.62)
    value[(half < 0.6)] = -1
    out = levels(value, ramp, (0.0, 0.24, 0.46, 0.68, 0.86), (1, 2, 3, 4, 5))
    colors = palette.ramp(ramp)
    for i in range(sparks):
        phase = (t + i / max(1, sparks) + seed * 0.37) % 1.0
        sx = width / 2 + math.sin(phase * 5 + i * 2.4 + seed) * width * 0.26 + lean * width * phase
        sy = floor * (0.55 - phase * 0.55)
        px, py = int(sx), int(sy)
        if 0 <= px < width and 0 <= py < height and out[py, px, 3] == 0:
            out[py, px] = (*colors[4 if phase < 0.5 else 3], 255)
            if phase < 0.4 and py + 1 < height and out[py + 1, px, 3] == 0:
                out[py + 1, px] = (*colors[3], 255)
    return out


def crescent(size, center, radius, head, length, width, ramp="steel", fade=1.0, clockwise=True):
    """Rastro de um golpe: a lua entre o ângulo da lâmina (head) e o de trás.
    Ângulos em radianos na tela, com zero para a direita e o sentido do
    relógio positivo."""
    x, y = grid(*size)
    dx, dy = x - center[0], y - center[1]
    r = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    behind = (head - angle if clockwise else angle - head) % math.tau
    u = behind / max(length, 1e-3)
    inside = u <= 1
    thick = width * np.clip(1 - u, 0, 1) ** 0.65 * np.clip(u * 9 + 0.25, 0, 1)
    edge = radius - r
    depth = np.where(inside & (edge > -0.5) & (edge < thick), 1 - np.clip(edge, 0, None) / np.maximum(thick, 0.01), -1)
    value = np.where(depth >= 0, depth * 0.62 + (1 - u) * 0.5, -1) * fade
    return levels(value, ramp, (0.0, 0.34, 0.56, 0.78), (2, 3, 4, 5), (110, 170, 225, 255))


def soft_shadow(width, height, alphas=(46, 78, 104)):
    """Mancha oval de três faixas."""
    x, y = grid(width, height)
    d = np.hypot((x - width / 2) / (width / 2), (y - height / 2) / (height / 2))
    out = blank(width, height)
    out[..., :3] = palette.rgb(palette.INK)
    for limit, alpha in zip((1.0, 0.82, 0.60), alphas):
        out[d < limit, 3] = alpha
    return out


def outline(image, color=palette.INK):
    """Contorno de um pixel em volta do que está pintado."""
    solid = image[..., 3] > 0
    edge = np.zeros_like(solid)
    edge[1:] |= solid[:-1]
    edge[:-1] |= solid[1:]
    edge[:, 1:] |= solid[:, :-1]
    edge[:, :-1] |= solid[:, 1:]
    out = image.copy()
    out[edge & ~solid] = (*palette.rgb(color), 255)
    return out
