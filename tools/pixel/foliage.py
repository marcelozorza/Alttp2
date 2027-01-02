"""Folhagem: copas, moitas e pinheiros pintados tufo a tufo.

A copa nasce de algumas bolas em profundidade, que dão a luz e as sombras
grandes. Depois, tufos de folha pequenos são carimbados de trás para a frente,
cada um com o tom do ponto onde cai. O contorno sai recortado e o volume lê de
longe, na mesma luz dos personagens.
"""

import numpy as np

from . import palette
from .ground import Rng
from .sdf import LIGHT

# Tufos de folha: 2 é a folha acesa, 1 a do meio e 0 a sombra embaixo.
LEAVES = [
    ["..22..", ".2211.", "221110", ".1100."],
    [".22...", "22211.", ".11110", "...00."],
    ["..222.", ".22111", "111110", ".0000."],
    [".22.", "2211", "1110", ".00."],
    ["..2..", ".221.", "22110", ".110."],
]

# As almofadas do musgo, menores e mais fechadas que uma folha, com um tufo mais alto a cada
# tantas.
MOSS = [
    [".2.", "211", ".10"],
    ["22.", "2111", ".110"],
    [".22", "2111", "110."],
    ["21", "10"],
    ["2.", "11", ".0"],
    [".22.", "2211", "1110"],
    [".2..", ".221", "2110", ".10."],
]


def _volume(size, balls):
    """Altura e luz de um punhado de bolas (x, y, z, raio), vistas de frente."""
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(float)
    top = np.full((h, w), -1e9)
    light = np.zeros((h, w))
    for bx, by, bz, r in balls:
        dx, dy = (x - bx) / r, (y - by) / r
        inside = 1.0 - dx * dx - dy * dy
        nz = np.sqrt(np.clip(inside, 0, 1))
        z = np.where(inside > 0, bz + nz * r, -1e9)
        shade = dx * LIGHT[0] - dy * LIGHT[1] + nz * LIGHT[2]
        nearer = z > top
        light = np.where(nearer, shade, light)
        top = np.maximum(top, z)
    return top, light


def crown(size, balls, ramp="grass", seed=1, leaves=LEAVES, step=4.6, lift=0.0):
    """Copa de folhas. Devolve a imagem, sem tronco."""
    w, h = size
    rng = Rng(seed)
    top, light = _volume(size, balls)
    solid = top > -1e8
    # Quem fica atrás de um tufo grande escurece perto dele.
    gap = np.zeros((h, w))
    for dy, dx, weight in ((2, 0, 1.0), (4, 1, 0.9), (6, 1, 0.7), (8, 2, 0.5), (3, 3, 0.7), (3, -2, 0.6)):
        front = np.full((h, w), -1e9)
        front[: h - dy, max(0, -dx) : w - max(0, dx)] = top[dy:, max(0, dx) : w + min(0, dx)]
        gap = np.maximum(gap, np.where(solid & (front - top > 5.0), weight, 0.0))
    ys, xs = np.nonzero(solid)
    middle = (ys.min() + ys.max()) / 2.0
    tall = max(1.0, (ys.max() - ys.min()) / 2.0)
    y = np.arange(h)[:, None]
    value = 0.36 + 0.46 * light - 0.30 * gap - 0.13 * (y - middle) / tall + lift
    steps = len(palette.RAMPS[ramp])
    # Por baixo dos tufos, a folhagem um tom mais escura, para não abrir buraco.
    inner = solid.copy()
    for shift, axis in ((2, 0), (-2, 0), (2, 1), (-2, 1)):
        inner &= np.roll(solid, shift, axis)
    tone = np.where(inner, np.clip((value - 0.13) * steps, 0, steps - 1).astype(int), -1)
    places = []
    for row, j in enumerate(np.arange(ys.min(), ys.max() + 1, step * 0.72)):
        for i in np.arange(xs.min() + (row % 2) * step / 2.0, xs.max() + 1, step):
            places.append((int(j + rng.uniform(-1.6, 1.6)), int(i + rng.uniform(-1.6, 1.6))))
    # De trás para a frente, e em cada altura de cima para baixo.
    places = [(j, i) for j, i in places if 0 <= j < h and 0 <= i < w and solid[j, i]]
    for j, i in sorted(places, key=lambda at: top[at] * 0.35 + at[0]):
        base = int(np.clip((value[j, i] + rng.uniform(-0.05, 0.05)) * steps, 0, steps - 1))
        _stamp(tone, leaves[rng.randint(len(leaves))], j, i, base, steps, rng.rand() < 0.4)
    return _colored(tone, ramp)


def moss(mask, value, seed, period=None, step=3.2):
    """Musgo visto de cima: uma almofada em cada ponto de uma malha torta em que mask manda, de
    trás para a frente. Cada uma entra inteira ou não entra, e a beira do musgo sai recortada.
    value é o tom delas. Devolve o tom de cada ponto, com -1 onde não há musgo. O desenho se
    repete de period em period pixels e emenda nas bordas."""
    h, w = mask.shape
    high, wide = period or (h, w)
    rng = Rng(seed)
    tone = np.full((h, w), -1)
    rows, columns = round(high / (step * 0.72)), round(wide / step)
    drawn = rng.uniform(-0.45, 0.45, (rows, columns, 2)), rng.randint(0, len(MOSS), (rows, columns)), rng.rand(rows, columns)
    for row in range(rows * (h // high)):
        for column in range(columns * (w // wide)):
            at = row % rows, column % columns
            y = int((row + 0.5 + drawn[0][at][0]) * high / rows) % h
            x = int((column + 0.5 + (row % 2) * 0.5 + drawn[0][at][1]) * wide / columns) % w
            if not mask[y, x]:
                continue
            leaf = MOSS[drawn[1][at]]
            for a, line in enumerate(leaf):
                for b, char in enumerate(line[::-1] if drawn[2][at] < 0.4 else line):
                    if char != ".":
                        spot = (y + a - len(leaf) // 2) % h, (x + b - len(line) // 2) % w
                        tone[spot] = max(0, int(value[y, x] + drawn[2][at] * 0.8) + int(char) - 1)
    return tone


def _stamp(tone, leaf, j, i, base, steps, flip=False):
    h, w = tone.shape
    for a, line in enumerate(leaf):
        for b, char in enumerate(line[::-1] if flip else line):
            py, px = j + a - len(leaf) // 2, i + b - len(line) // 2
            if char != "." and 0 <= py < h and 0 <= px < w:
                tone[py, px] = np.clip(base + int(char) - 1, 0, steps - 1)


def _colored(tone, ramp):
    out = np.zeros(tone.shape + (4,), np.uint8)
    solid = tone >= 0
    out[solid, :3] = np.array(palette.ramp(ramp), np.uint8)[tone[solid]]
    out[solid, 3] = 255
    return out


def outline(image, color=palette.INK):
    """Contorno de um pixel por fora do desenho."""
    solid = image[..., 3] > 0
    padded = np.pad(solid, 1)
    edge = padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:]
    edge &= ~solid
    image[edge, :3] = palette.rgb(color)
    image[edge, 3] = 255
    return image


def cluster(center, radius, count, seed, squash=0.72, ball=(0.36, 0.50)):
    """Bolas em volta de um miolo, para uma copa cheia e irregular."""
    rng = Rng(seed)
    cx, cy = center
    balls = [(cx, cy, -radius * 0.2, radius * 0.66)]
    for i in range(count):
        a = np.pi * 2 * (i + rng.uniform(-0.22, 0.22)) / count
        r = radius * rng.uniform(*ball)
        far = radius - r * 0.92
        x, y = cx + np.cos(a) * far, cy + np.sin(a) * far * squash
        balls.append((x, y, np.sin(a) * radius * 0.42, r))
    for i in range(max(2, count // 3)):
        a, r = rng.uniform(0, np.pi * 2), radius * rng.uniform(0.30, 0.40)
        balls.append((cx + np.cos(a) * radius * 0.3, cy + np.sin(a) * radius * 0.22, radius * 0.30, r))
    return balls


def fir(size, foot, height, width, tiers, ramp="green", seed=1, snow=0.0, lift=0.0):
    """Pinheiro: saias de agulhas com a barra recortada, a de cima cobrindo a
    de baixo. snow põe neve no alto de cada saia."""
    w, h = size
    rng = Rng(seed)
    steps = len(palette.RAMPS[ramp])
    tone = np.full((h, w), -1)
    frost = np.full((h, w), -1)
    fx, fy = foot
    for t in range(tiers):
        k = t / max(1, tiers - 1)
        base = fy - height * (0.08 + 0.70 * k)
        half = width / 2.0 * (1.0 - 0.80 * k)
        tall = height * (0.40 - 0.10 * k)
        teeth = rng.uniform(0, 5, w + 8)
        for x in range(int(fx - half) - 1, int(fx + half) + 2):
            u = (x - fx) / half
            if abs(u) > 1 or not 0 <= x < w:
                continue
            tooth = (x + int(teeth[x // 6])) % 6
            low = base - 5.0 * u * u + 3.2 * abs(tooth - 2.5) / 2.5 * -1.4 + 3
            high = base - tall * (1 - abs(u) ** 0.8)
            for y in range(max(0, int(high)), min(h, int(low) + 1)):
                v = (y - high) / max(1.0, low - high)
                near = low - y
                value = 0.30 - 0.20 * u + 0.30 * v + lift
                if near < 2:
                    value += 0.16
                elif (x * 2 + y + int(teeth[x // 6] * 2)) % 7 < 2:
                    value -= 0.12
                if v < 0.34 and t < tiers - 1:
                    value -= 0.14
                tone[y, x] = np.clip(value * steps, 0, steps - 1)
                cap = snow * (1.05 - 0.55 * u) * (0.55 + 0.45 * np.sin(x * 0.9 + t * 2.0) ** 2)
                frost[y, x] = (5 if near > 3 else 4) - (u > 0.25) - (u > 0.6) if near < 3 + cap * 6 and near > 0.8 and snow else -1
    image = _colored(tone, ramp)
    white = frost >= 0
    image[white, :3] = np.array(palette.ramp("ice"), np.uint8)[np.clip(frost[white], 0, 5)]
    return image
