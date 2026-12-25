"""Mundo de chegada: o chão, os objetos, as plantas, as fachadas e as pás do
moinho."""

from .. import water
from ..models import entrances
from ..sheet import Ramp, Sheet, Still
from ..world import meadow, place, scenery

# As pás do moinho são vistas quase de frente.
BLADES_PITCH = 0.1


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
        # A luz de dentro acende em passos, quando a dungeon é vencida.
        lamps = [lambda c=chapter, g=grown: place.facade(c, "lit", g) for grown in (0.34, 0.67, 1.0)]
        sheets.append(sheet.clip("lit", lamps, ticks=5, loop=False))
    blades = Sheet("mill_blades", (180, 180), (90, 90), pitch=BLADES_PITCH)
    turns = [lambda i=i: entrances.mill_blades(-i * 90 / 21, BLADES_PITCH) for i in range(21)]
    sheets.append(blades.clip("spin", turns, ticks=4))
    # O brilho começa e acaba com o ouro parado, que é o quadro que fica à vista.
    sweeps = [None, *((i + 0.5) / 9 for i in range(9)), None]
    medal = Sheet("medal", (entrances.MEDAL_SIZE, entrances.MEDAL_SIZE))
    sheets.append(medal.clip("gleam", [lambda at=at: entrances.gold_medal(at) for at in sweeps], ticks=2, loop=False))
    drift = Sheet("cascade_mist", water.MIST_SIZE, water.MIST_FOOT, loose=True)
    sheets.append(drift.run("rise", water.mist, 16, 4))
    return sheets
