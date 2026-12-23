"""Mundo de chegada: o chão, os objetos, as plantas, as fachadas e as pás do
moinho."""

from .. import birds, water
from ..models import entrances
from ..sheet import Ramp, Sheet, Still
from ..world import meadow, place, scenery


def _singles(name, size, foot, table):
    sheet = Sheet(name, size, foot)
    for clip, draw in table.items():
        sheet.clip(clip, [draw], loop=False)
    return sheet


def items():
    sheets = [
        Still("world_ground", place.ground),
        Still("world_shade", place.shade_map),
        Still("world_soil", place.soil_map),
        Ramp("water_ramp", "water"),
        _singles("world_trees", scenery.TREE, scenery.TREE_FOOT, scenery.TREES),
        _singles("world_props", scenery.PROP, scenery.PROP_FOOT, scenery.PROPS | meadow.PLANTS),
    ]
    for chapter, (name, _draw, size) in entrances.FACADES.items():
        sheet = Sheet(f"entrance_{name}", size, place.facade_foot(size))
        for part in ("open", "gate"):
            sheet.clip(part, [lambda c=chapter, p=part: place.facade(c, p)], loop=False)
        sheets.append(sheet)
    blades = Sheet("mill_blades", (180, 180), (90, 90), pitch=0.1)
    turns = [lambda i=i: entrances.mill_blades(-i * 90 / 21) for i in range(21)]
    sheets.append(blades.clip("spin", turns, ticks=4))
    drift = Sheet("cascade_mist", water.MIST_SIZE, water.MIST_FOOT, loose=True)
    sheets.append(drift.run("rise", water.mist, 16, 4))
    flock = Sheet("birds", birds.SIZE, birds.FOOT)
    for kind in birds.PLUMAGES:
        for clip, (poses, ticks, loop) in birds.CLIPS.items():
            flock.clip(f"{kind}_{clip}", birds.frames(kind, poses), ticks, loop)
    sheets.append(flock)
    return sheets
