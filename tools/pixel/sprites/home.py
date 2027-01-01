"""A casa do Giorgino por dentro (world/home/home_view.gd): a sala inteira numa imagem e, à parte, o
que se mexe nela."""

import math
from functools import partial

import numpy as np

from .. import home, sdf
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


def _asleep(t):
    """A cama inteira com ele dormindo, no lugar exato da do desenho da sala, a t de uma respiração."""
    _model, _at, size, foot, look = home.BED
    return home.calmed(sdf.render(furniture.asleep(t), size, foot, **look))


def items():
    fire = Sheet("home_fire", (48, 42), (24, 39))
    fire.run("burn", furniture.fire, 8)
    record = Sheet("home_record", RECORD[2:], (0, 0))
    record.clip("spin", [partial(_record, i / 6) for i in range(6)], ticks=5)
    _model, _at, size, _foot, _look = home.BED
    sleeper = Sheet("home_sleeper", size, (0, 0))
    sleeper.run("breathe", _asleep, 4, ticks=24)
    return [Still("home_room", home.room), fire, record, sleeper]
