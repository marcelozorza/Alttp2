"""Folhas dos inimigos comuns."""

from ..models import critters as c
from ..sheet import Sheet

# Sequência: quadros, ticks de cada um.
MELEE = {"idle": (4, 14), "walk": (6, 5), "windup": (2, 4), "lunge": (2, 4), "recover": (2, 12), "hit": (1, 6)}
THROWER = {"throw_windup": (2, 6), "throw": (1, 6)}


def _sheet(name, model, size, foot, clips, side=72.0):
    sheet = Sheet(name, size, foot, drop=3, side=side)
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: model(clip, t), count, ticks)
    return sheet


def items():
    walk_only = {k: MELEE[k] for k in ("idle", "walk", "hit")}
    return [
        _sheet("minion", c.cat, (72, 72), (36, 57), MELEE),
        _sheet("wolf", c.wolf, (120, 129), (60, 105), dict(MELEE, **THROWER)),
        _sheet("ice_cube", c.cube, (72, 66), (36, 51), MELEE, 52.0),
        _sheet("stalactite", c.icicle, (108, 78), (54, 57), MELEE, 62.0),
        _sheet("snake", c.snake, (84, 78), (42, 54), MELEE),
        _sheet("bat", c.bat, (78, 60), (39, 42), MELEE),
        _sheet("monkey", c.monkey, (72, 81), (36, 66), dict(walk_only, **THROWER, recover=(2, 12))),
        _sheet("armadillo", c.armadillo, (72, 66), (36, 45), dict(walk_only)),
        _sheet("lava_blob", c.lava, (66, 78), (33, 60), dict(walk_only), 56.0),
    ]
