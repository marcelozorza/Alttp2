"""Os enfeites dos cantos de dentro das salas (world/room_corners.gd), uma folha por tema.
O pé de cada quadro é a quina do chão em que as duas paredes se encontram."""

from .. import corners
from ..sheet import Sheet
from . import behind


def _theme(name):
    sheet = Sheet(f"corners_{name}", (corners.SIZE, corners.SIZE), (corners.FOOT, corners.FOOT), loose=True)
    for clip, draw in corners.clips(name):
        sheet.clip(clip, [draw])
    return behind(name, sheet)[0]


def items():
    return [_theme(name) for name in corners.PIECES]
