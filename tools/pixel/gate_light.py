"""A luz que sai da sala do chefe quando o portão dela se abre: a do vão, atrás das folhas, e a
cunha que ela põe no piso de quem abriu. O jogo a soma ao que está embaixo, na cor de cada
dungeon (obstacles/gate_burst.gd). Por isso o desenho é branco e só guarda a força.

A folha tapa a luz do vão, e o fio cresce com ela. As medidas são as do portão (models/doors.py),
em pixels da imagem.
"""

import numpy as np

from . import palette
from .models import doors

CELL, FOOT = (270, 216), (135, 120)
# A força em cada quadro, a do piso perto do portão e até onde ela chega.
FORCE = (1.0, 1.0, 1.0, 0.96, 0.88, 0.76, 0.62, 0.48, 0.34, 0.22, 0.13, 0.06)
FLOOR, REACH = 0.74, 96
# Metade da largura do primeiro fio, quanto a cunha abre por pixel e a beira pontilhada dela.
THREAD, SPREAD, EDGE = 2, 0.30, 9
# Degraus de força, e a do mais claro.
STEPS, ALPHA = 6, 216
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def _drawn(force):
    """A força de 0 a 1 em degraus, com o pontilhado do jogo entre um e outro."""
    h, w = force.shape
    dots = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    out = np.full((h, w, 4), 255, np.uint8)
    out[..., :3] = palette.ramp("frost")[-1]
    out[..., 3] = np.rint(np.clip(np.floor(force * STEPS + dots) / STEPS, 0, 1) * ALPHA)
    return out


def _open(step):
    """Metade do vão entre as folhas."""
    return max(THREAD, doors.GONE[step] if step < len(doors.GONE) else doors.T)


def _around(side):
    """De cada ponto: a coluna a partir do meio do portão, a linha a partir do pé e quanto o
    portão anda para o lado a cada pixel para o norte."""
    y, x = np.mgrid[0 : CELL[1], 0 : CELL[0]] + 0.5
    turn = {"front": 0, "west": 1, "east": -1}[side]
    aside = doors._middle(side, 2) - doors.FOOT[0]
    return x - FOOT[0] - aside, y - FOOT[1], turn * doors.SLANT / (2 * doors.T)


def gap(side, step):
    """A luz no vão: forte na emenda das folhas e no pé, e fraca nos batentes e no alto."""
    x, y, lean = _around(side)
    along = x / lean if lean else x
    high = -y - (along if lean else 0)
    rise = np.vectorize(doors.Gate(side, 2).rise)(np.minimum(np.abs(along), doors.T))
    inside = (np.abs(along) < doors.T) & (high >= 0) & (high < rise + 2)
    away = np.abs(along) / (_open(step) + 6)
    force = (1.06 - 0.5 * np.clip(away, 0, 1) ** 1.6) * (1 - 0.34 * np.clip(high / rise, 0, 1) ** 1.4)
    return _drawn(np.where(inside, force * FORCE[step], 0))


def floor(side, way, step):
    """A cunha no piso, a partir da linha do pé das folhas. De frente ela desce, e de lado vai
    para o lado de way."""
    x, y, lean = _around(side)
    away, across = (y, x) if side == "front" else ((x + y * lean) * way, y)
    reach = REACH * min(1.0, 0.5 + 0.25 * step)
    edge = (_open(step) + SPREAD * away - np.abs(across)) / (EDGE * (0.4 + away / REACH))
    force = FLOOR * np.clip(edge, 0, 1) * (1 - np.clip(away / reach, 0, 1) ** 1.2)
    return _drawn(np.where(away >= 0, force * FORCE[step], 0))
