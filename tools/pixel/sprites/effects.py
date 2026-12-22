"""Efeitos: chamas, rastro da espada e sombra do chão."""

import math

import numpy as np

from .. import fx, ground, palette
from ..sheet import Sheet, Still

FLAMES = 8


def _flame_sheet(name, size, foot, ramp="fire", ticks=5, **options):
    sheet = Sheet(name, size, foot)
    sheet.clip("burn", [lambda i=i: fx.flame(*size, i / FLAMES, ramp, **options) for i in range(FLAMES)], ticks)
    return sheet


def _slash():
    """Rastro do golpe, no mesmo passo dos quadros de golpe do Giorgino, com o
    eixo da varredura na origem. O giro tem um quadro por tick."""
    size = (162, 162)
    sheet = Sheet("slash", size, (81, 81))
    fronts = {"down": 90.0, "up": -90.0, "side": 0.0}
    steps = ((0.0, 0.0, 1.0), (0.24, 0.24, 1.0), (0.62, 0.55, 1.0), (0.92, 0.62, 0.86), (1.0, 0.46, 0.6))
    for side, front in fronts.items():
        way = 1 if side == "side" else -1
        draws = []
        for done, tail, fade in steps:
            head = math.radians(front + way * (-74 + 148 * done))
            length = math.radians(148 * tail)
            draws.append(
                lambda head=head, length=length, fade=fade, way=way: fx.crescent(
                    size, (81, 81), 75, head, length, 26 * fade, "steel", fade, way > 0
                )
                if length > 0
                else fx.blank(*size)
            )
        sheet.clip(f"cut_{side}", draws, 2, loop=False)
    draws = []
    for i in range(20):
        done = min(1.0, i / 16)
        fade = 1.0 if i <= 16 else 1 - (i - 16) / 5
        head = math.radians(90 - 360 * done)
        length = math.radians(min(300.0, 24 + 360 * done) * (1.0 if i <= 16 else fade))
        draws.append(
            lambda head=head, length=length, fade=fade: fx.crescent(
                size, (81, 81), 75, head, length, 32 * fade, "gold", fade, False
            )
        )
    return sheet.clip("spin", draws, 1, loop=False)


def _light():
    """Clarão redondo e macio, branco, para o mapa de luz. É a única imagem
    fora da paleta, porque o jogo só usa a transparência dela."""
    x, y = fx.grid(96, 96)
    d = np.hypot(x - 48, y - 48) / 48
    out = np.full((96, 96, 4), 255, np.uint8)
    out[..., 3] = np.rint(np.clip(1 - d, 0, 1) ** 1.55 * 255)
    return out


def _clouds():
    """Sombra de nuvens que se repete, no tamanho do mapa de luz."""
    n = 240
    rows = ground.fbm((n, n), 40, 7, octaves=4)
    value = np.clip((rows - np.quantile(rows, 0.56)) / 0.12, 0, 1)
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = palette.rgb("#33406c")
    out[..., 3] = np.rint(value * 255)
    return out


def items():
    return [
        Still("light", _light),
        Still("clouds", _clouds),
        _flame_sheet("flame", (30, 42), (15, 36), seed=0.4),
        _flame_sheet("flame_blue", (30, 42), (15, 36), "blue_fire", seed=1.3),
        _flame_sheet("candle_flame", (18, 24), (9, 21), seed=2.1, sparks=0, wild=0.7),
        _slash(),
        Still("ground_shadow", lambda: fx.soft_shadow(60, 24)),
    ]
