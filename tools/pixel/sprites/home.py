"""A casa do Giorgino por dentro (world/home/home_view.gd): a sala inteira numa imagem e, à parte, o
que se mexe nela."""

import math
from functools import partial

import numpy as np

from .. import home, palette, sdf
from ..models import giorgino
from ..models import home as furniture
from ..sheet import Sheet, Still

# O prato da vitrola no desenho do aparador: esquerda, alto e tamanho. E, nele, o meio e os raios
# do disco, que é só o que gira.
RECORD = (24, 21, 30, 18)
DISC = (13.5, 9.0, 12.6, 7.0)


def _record(t):
    """O prato da vitrola, recortado do aparador, com o brilho a t de meia volta."""
    x, y, wide, high = RECORD
    _model, _at, size, foot, look = home.SIDEBOARD
    image = home.calmed(sdf.render(furniture.sideboard(t * math.pi), size, foot, **look))[y : y + high, x : x + wide]
    row, column = np.mgrid[0:high, 0:wide]
    image[np.hypot((column - DISC[0]) / DISC[2], (row - DISC[1]) / DISC[3]) > 1] = 0
    return image


# Folga em cima da cama, para os zês que sobem da cabeça dele.
HEADROOM = 36
# O alto da cabeça no travesseiro, no modelo da cama (models/home.py).
CROWN = (4.0, 46.0, 24.0)
# Os zês do sono, um pequeno e um grande, quanto sobem e quanto andam para o lado numa volta, e
# a cor, a das notinhas da vitrola, com o mesmo contorno de tinta.
ZEES = (("XXXXX", "...X.", "..X..", ".X...", "XXXXX"), ("XXXXXX", "....X.", "...X..", "..X...", ".X....", "XXXXXX"))
RISE, DRIFT, SWAY = 30.0, 18.0, 1.5
ZEE = palette.rgb("#f5edcf")
# A colcha no ar ao ele pular na cama: quanto dela ainda não assentou, quadro a quadro.
TUCK = (1.0, 0.55, 0.15, -0.15)


def _padded(image):
    """A cama no quadro dela, com a folga em cima."""
    out = np.zeros((image.shape[0] + HEADROOM, image.shape[1], 4), np.uint8)
    out[HEADROOM:] = image
    return out


def _bed(t, lift):
    _model, _at, size, foot, look = home.BED
    return _padded(home.calmed(sdf.render(furniture.asleep(t, lift), size, foot, **look)))


def _crown():
    """O pixel do alto da cabeça dele, no quadro."""
    _model, _at, _size, foot, look = home.BED
    x, y = sdf.project(np.array(CROWN) * giorgino.SCALE, foot, 0.0, look["pitch"])
    return x, y + HEADROOM


def _zees(image, t):
    """Três zês, um atrás do outro, que sobem da cabeça dele, crescem no caminho e somem."""
    x0, y0 = _crown()
    for i in range(3):
        phase = (t + i / 3) % 1.0
        if not 0.06 < phase < 0.94:
            continue
        rows = ZEES[phase > 0.45]
        mask = np.array([[c == "X" for c in row] for row in rows])
        h, w = mask.shape
        left = int(round(x0 + DRIFT * phase + SWAY * math.sin(phase * math.tau * 1.5) - w / 2))
        top = int(round(y0 - RISE * phase - h))
        ring = np.zeros((h + 2, w + 2), bool)
        for dy, dx in ((0, 1), (1, 0), (1, 2), (2, 1), (0, 0), (0, 2), (2, 0), (2, 2)):
            ring[dy : dy + h, dx : dx + w] |= mask
        for grid, color in ((ring, palette.rgb(palette.INK)), (mask, ZEE)):
            off = 1 if grid is mask else 0
            ys, xs = np.nonzero(grid)
            ys, xs = ys + top - 1 + off, xs + left - 1 + off
            keep = (ys >= 0) & (ys < image.shape[0]) & (xs >= 0) & (xs < image.shape[1])
            image[ys[keep], xs[keep], :3] = color
            image[ys[keep], xs[keep], 3] = 255
    return image


def _asleep(t):
    """A cama inteira com ele dormindo, no lugar exato da do desenho da sala, a t de uma
    respiração, com os zês subindo."""
    return _zees(_bed(t, 0.0), t)


def items():
    fire = Sheet("home_fire", (48, 42), (24, 39))
    fire.run("burn", furniture.fire, 8)
    record = Sheet("home_record", RECORD[2:], (0, 0))
    record.clip("spin", [partial(_record, i / 6) for i in range(6)], ticks=5)
    _model, _at, (wide, tall), _foot, _look = home.BED
    sleeper = Sheet("home_sleeper", (wide, tall + HEADROOM), (0, 0))
    sleeper.clip("tuck", [partial(_bed, 0.0, lift) for lift in TUCK], ticks=4, loop=False)
    sleeper.run("breathe", _asleep, 16, ticks=6)
    return [Still("home_room", home.room), fire, record, sleeper]
