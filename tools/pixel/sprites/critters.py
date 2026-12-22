"""Folhas dos inimigos comuns."""

from ..models import critters as c
from ..models.wolf import wolf
from ..sheet import Sheet

# Sequência: quadros, ticks de cada um.
MELEE = {"idle": (4, 14), "walk": (6, 5), "windup": (2, 4), "lunge": (2, 4), "recover": (2, 12), "hit": (1, 6)}
THROWER = {"throw_windup": (2, 6), "throw": (1, 6)}
CALM = {k: MELEE[k] for k in ("idle", "walk", "hit")}


def _sheet(name, model, clips, side=72.0, room=(150, 150), foot=(75, 111), front=0.0):
    sheet = Sheet(name, room, foot, drop=3, side=side, front=front, trim=True)
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: model(clip, t), count, ticks)
    return sheet


def items():
    return [
        _sheet("minion", c.cat, MELEE),
        _sheet("wolf", wolf, dict(MELEE, **THROWER), room=(222, 240), foot=(111, 180)),
        _sheet("ice_cube", c.cube, MELEE, 52.0),
        _sheet("stalactite", c.icicle, MELEE, 62.0, room=(210, 150), foot=(105, 111)),
        _sheet("snake", c.snake, MELEE),
        _sheet("bat", c.bat, MELEE, 50.0),
        _sheet("monkey", c.monkey, dict(CALM, **THROWER, recover=(2, 12))),
        _sheet("armadillo", c.armadillo, CALM),
        _sheet("lava_blob", c.lava, CALM, 56.0),
    ]
