"""Mundo de chegada: o chão, os objetos, as fachadas e as pás do moinho."""

import numpy as np

from .. import palette, sdf
from ..models import entrances
from ..sheet import Sheet, Still
from ..world import place, scenery


def _ramp():
    """Rampa da água em blocos de 3 pixels, para o shader ler."""
    colors = np.array(palette.ramp("water"), np.uint8)
    out = np.full((3, len(colors) * 3, 4), 255, np.uint8)
    out[..., :3] = np.repeat(colors, 3, axis=0)[None]
    return out


def _singles(name, size, foot, table):
    sheet = Sheet(name, size, foot)
    for clip, draw in table.items():
        sheet.clip(clip, [draw], loop=False)
    return sheet


def items():
    sheets = [
        Still("world_ground", place.ground),
        Still("water_ramp", _ramp),
        _singles("world_trees", scenery.TREE, scenery.TREE_FOOT, scenery.TREES),
        _singles("world_props", scenery.PROP, scenery.PROP_FOOT, scenery.PROPS),
    ]
    for chapter, (name, _draw, size) in entrances.FACADES.items():
        sheet = Sheet(f"entrance_{name}", size, place.facade_foot(size))
        for part in ("open", "gate"):
            sheet.clip(part, [lambda c=chapter, p=part: place.facade(c, p)], loop=False)
        sheets.append(sheet)
    blades = Sheet("mill_blades", (180, 180), (90, 90), pitch=0.1)
    turns = [lambda i=i: entrances.mill_blades(-i * 90 / 12) for i in range(12)]
    sheets.append(blades.clip("spin", turns, ticks=7))
    return sheets
