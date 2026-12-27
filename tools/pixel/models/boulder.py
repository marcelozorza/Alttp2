"""A pedra enorme do teto da sala da toupeira, que a manivela solta na cabeça dela. Ela pendia da
corrente da própria manivela, que vem arrebentada atrás."""

import math

import numpy as np

from ..sdf import Material, Model

STONE = Material("mine_wall", shift=0.02, contrast=1.15)
SHADE = Material("mine_wall", shift=-0.10, contrast=1.1)


def _links(local, _model, _part):
    """Os elos, um claro e um de quina, ao longo da corrente que a abraça."""
    turn = np.arctan2(local[:, 0], local[:, 2]) / math.tau * 26.0 % 1.0
    return {}, np.where(turn < 0.5, 0.0, np.where((turn < 0.58) | (turn > 0.92), -0.5, -0.22)).astype(np.float32)


CHAIN = Material("steel", gloss=0.6, shift=-0.06)
BAND = Material("steel", gloss=0.5, shift=-0.04, paint=_links)
IRON = Material("iron", gloss=0.5, shift=-0.08)
FACING = (90, 0, 0)
# O tamanho dela, duas casas de largura, o meio, acima do chão, e as pedras que lhe dão o contorno.
SIZE = 1.12
MIDDLE = 41.0
LUMPS = (
    ((0, 0, 0), (46, 40, 38), (0, 0, 0), STONE),
    ((-18, -14, 10), (31, 26, 29), (20, 60, 10), SHADE),
    ((20, -11, 8), (30, 28, 29), (-10, 130, 24), STONE),
    ((6, 18, -4), (33, 22, 28), (30, 200, -8), STONE),
)
# Os cacos em que ela se parte: de onde sai cada um, a partir do meio, e o tamanho.
SHARDS = (
    ((-24, 16, 6), 21), ((4, 22, -6), 22), ((26, 14, 4), 20), ((-30, -8, 8), 22), ((0, 0, 20), 25),
    ((30, -10, 10), 22), ((-12, -20, 20), 20), ((16, -22, 20), 19), ((-6, 8, -22), 20), ((20, 2, -20), 19),
)
FLIGHT, WEIGHT = 1.9, 170.0


def boulder(t):
    """Caindo: ela balança, e a corrente chicoteia no alto."""
    m = Model()
    sway = math.sin(t * math.tau)
    with m.push(scale=SIZE), m.push((0, MIDDLE, 0), (0, 0, sway * 3.0)):
        for at, half, turn, material in LUMPS:
            m.stone(at, half, material, rot=turn)
        for turn in (-38, 38):
            with m.push(rot=(0, turn, 0)):
                m.ring((0, -1.0, 1.0), 44.5, 3.0, BAND, rot=(0, 0, 90))
        m.cylinder((0, 41.0, 0), 7.0, 3.0, IRON, round=1.0)
        m.ring((0, 48.0, 0), 5.4, 2.0, IRON, rot=FACING)
        for i in range(6):
            high = 54.0 + i * 7.0
            side = math.sin(t * math.tau + i * 0.9) * (1.0 + i * 1.5)
            if i % 2:
                m.ring((side, high, 0), 4.0, 1.6, CHAIN, rot=FACING)
            else:
                m.box((side, high, 0), (1.6, 5.4, 1.6), CHAIN, round=1.2)
    return m


def shattered(t, seed=4):
    """Partida: ela racha na batida, se abre em cacos, e eles voam, caem e encolhem."""
    rng = np.random.default_rng(seed)
    m = Model()
    size = 1.0 if t < 0.6 else (1.0 - (t - 0.6) / 0.44) ** 0.6
    for i, (start, wide) in enumerate(SHARDS):
        half = np.array([wide, wide * rng.uniform(0.74, 0.92), wide * rng.uniform(0.80, 0.98)]) * size
        way = np.array([start[0] * FLIGHT, 46.0 + start[1] * 1.4, start[2] * FLIGHT * 0.8 + 6.0])
        spin = rng.uniform(-150, 150, 3) * min(t, 0.6) + i * 47.0
        at = np.array(start) + way * t
        high = max(MIDDLE + at[1] - WEIGHT * t * t, half[1] * 0.8)
        with m.push(scale=SIZE):
            m.stone((at[0], high, at[2]), tuple(half), SHADE if i % 3 == 1 else STONE, rot=tuple(spin))
    return m
