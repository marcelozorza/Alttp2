"""O pergaminho em que o mapa da dungeon é desenhado: borda rasgada, dobras,
manchas, uma rosa dos ventos apagada no meio e, nos cantos, os rabiscos e as
patas de quem o carrega."""

import math

import numpy as np
from PIL import Image, ImageDraw

from . import fx, palette
from .emblems import paw
from .ground import Rng, fbm, noise, quantize

SIZE = (672, 516)
RAMP = "paper"
# Quanto o papel fica para dentro da imagem, e onde passa o filete da margem.
INSET, LINE = 5, 19


def _torn(x, y, seed):
    """Distância de cada ponto à borda rasgada, positiva dentro do papel."""
    width, height = SIZE
    edge = np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y)).astype(float)
    ragged = fbm((height, width), (24, 32), seed, 3) * 7 + noise((height, width), (130, 170), seed + 5) * 2.2
    rng = Rng(seed)
    for along, length in ((x, width), (y, height)):
        for far in (False, True):
            across = (height if along is x else width) - 1 - (y if along is x else x) if far else (y if along is x else x)
            for _ in range(3):
                at, deep = rng.randint(40, length - 40), rng.randint(9, 17)
                ragged = np.maximum(ragged, np.where(across < 24, deep - np.abs(along - at + across * 0.3) * 2.6, 0))
    return edge - INSET - ragged


def _rose(x, y, radius):
    """Rosa dos ventos: oito pontas, metade cheia, e dois aros."""
    r, angle = np.hypot(x, y), np.arctan2(x, -y)
    out = np.zeros(x.shape)
    ring = np.abs(r - radius * 0.72)
    out[(ring < 1.0) | (np.abs(r - radius * 0.78) < 0.6)] = 0.10
    tick = np.abs((angle / math.tau * 48 + 0.5) % 1 - 0.5) * r * math.tau / 48
    out[(tick < 0.7) & (r > radius * 0.72) & (r < radius * 0.78)] = 0.10
    for turns, reach, wide in ((0.125, 0.70, 0.13), (0.0, 1.0, 0.16)):
        near = (angle / math.tau - turns) * 4
        side = (near + 0.5) % 1 - 0.5
        turn = side * math.tau / 4
        along, across = r * np.cos(turn), r * np.sin(turn)
        # De onde a ponta é mais larga até o bico.
        waist = radius * reach * 0.20
        half = np.where(along < waist, along / waist, (radius * reach - along) / (radius * reach - waist)) * radius * wide
        inside = np.abs(across) < half
        out[inside] = np.where(across > 0, 0.10, 0.02)[inside]
        out[inside & (np.abs(across) > half - 1.0) | inside & (np.abs(across) < 0.6)] = 0.12
    return out


# Rabiscos a lápis: cada traço é uma lista de pontos a partir do meio dele.
BONE = [
    [(-22, 9), (-27, 5), (-31, 9), (-29, 15), (-24, 16), (-24, 21), (-18, 22), (-15, 17), (-17, 13)],
    [(-17, 13), (15, -8)],
    [(15, -8), (20, -5), (26, -8), (25, -14), (20, -15), (20, -20), (14, -22), (10, -17), (12, -12)],
    [(12, -12), (-22, 9)],
]
CAT = [
    [(-22, 4), (-20, -22), (-9, -13), (9, -13), (20, -22), (22, 4), (15, 18), (-15, 18), (-22, 4)],
    [(-14, -5), (-6, 3)],
    [(-6, -5), (-14, 3)],
    [(6, -5), (14, 3)],
    [(14, -5), (6, 3)],
    [(-7, 9), (-3, 13), (0, 8), (3, 13), (7, 9)],
    [(-17, 8), (-31, 5)],
    [(-17, 11), (-30, 14)],
    [(17, 8), (31, 5)],
    [(17, 11), (30, 14)],
]
KENNEL = [
    [(-27, -1), (0, -23), (27, -1), (21, -2), (21, 22), (-21, 22), (-21, -2), (-27, -1)],
    [(-9, 22), (-9, 7), (-5, 1), (5, 1), (9, 7), (9, 22)],
    [(-5, -9), (5, -9)],
    [(12, -13), (12, -22), (17, -22), (17, -9)],
    [(14, -27), (18, -30), (14, -34), (19, -38)],
]
DOODLES = ((82, 76, BONE), (592, 78, CAT), (80, 438, KENNEL))


def _scribble(seed):
    """Os rabiscos, cada traço passado duas vezes, sem cair no mesmo lugar."""
    image = Image.new("L", SIZE)
    pen, rng = ImageDraw.Draw(image), Rng(seed)
    for left, top, strokes in DOODLES:
        for stroke in strokes:
            for strength in (255, 120):
                shake = rng.randint(-1, 2, (len(stroke), 2)) * (strength < 255)
                pen.line([(left + x + a, top + y + b) for (x, y), (a, b) in zip(stroke, shake)], strength)
    return np.asarray(image) / 255.0


def parchment(seed=11):
    width, height = SIZE
    y, x = np.mgrid[0:height, 0:width]
    deep = _torn(x, y, seed)
    shape = (height, width)
    value = 0.76 + (fbm(shape, (3, 4), seed + 1, 3) - 0.5) * 0.34
    # Fibras deitadas.
    value += (noise(shape, (170, 42), seed + 2) - 0.5) * 0.07
    # A borda é mais escura, queimada de tempo.
    value -= 0.34 * np.clip(1 - deep / 46, 0, 1) ** 2.2
    value -= _rose(x - width / 2 + 0.5, y - height / 2 + 0.5, 214)
    # Dobras: a quina gasta fica clara de um lado e na sombra do outro.
    for along, at in ((x, width // 3), (x, width * 2 // 3), (y, height // 2)):
        off = along - at
        value += np.where(off >= 0, -0.09, 0.05) * np.clip(1 - np.abs(off) / 16, 0, 1)
        value[off == 0] -= 0.13
        value[off == -1] += 0.08
    # Filete da margem, com um losango em cada canto.
    inner = np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y))
    value[inner == LINE] -= 0.17
    value[inner == LINE + 3] -= 0.08
    corner = np.abs(np.minimum(x, width - 1 - x) - LINE) + np.abs(np.minimum(y, height - 1 - y) - LINE)
    value[corner < 8] = 0.74
    value[(corner < 8) & (corner > 5) | (corner < 3)] = 0.42
    # As patas do Giorgino, de quando ele andou por cima do papel.
    for left, top, turn in ((width - 108, height - 66, 0.55), (width - 66, height - 104, 0.35)):
        px, py = x - left, y - top
        mark = paw(px * math.cos(turn) + py * math.sin(turn), py * math.cos(turn) - px * math.sin(turn), 19)
        value[mark] = np.where(value > 0.62, 0.50, 0.40)[mark]
    index = quantize(np.clip(value, 0.16, 0.999), RAMP, 1)
    pencil = _scribble(seed)
    index = np.where(pencil > 0, np.where(pencil > 0.6, 2, 3), index)
    image = fx.blank(width, height)
    inside = deep > 0
    image[inside, :3] = np.array(palette.ramp(RAMP), np.uint8)[index][inside]
    image[inside, 3] = 255
    rim = inside & (deep <= 1.6)
    image[rim, :3] = palette.rgb(palette.RAMPS[RAMP][1])
    # A espessura do papel, na borda de baixo.
    under = np.zeros_like(inside)
    under[2:] = inside[:-2]
    edge = under & ~inside
    image[edge] = (*palette.rgb(palette.RAMPS[RAMP][0]), 255)
    return image
