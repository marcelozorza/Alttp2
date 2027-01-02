"""Mundo de chegada: o chão, os objetos, as plantas, as fachadas, as placas delas e as pás
do moinho."""

from functools import partial

from .. import numerals, wading, water
from ..models import entrances
from ..sheet import Ramp, Sheet, Still
from ..world import layout, meadow, place, scenery

# As pás do moinho são vistas quase de frente.
BLADES_PITCH = 0.1


def _singles(name, size, foot, table):
    sheet = Sheet(name, size, foot)
    for clip, draw in table.items():
        sheet.clip(clip, [draw], loop=False)
    return sheet


def _plates():
    """A placa de cada dungeon: a de pedra e, na vencida, a de ouro. O brilho começa e acaba
    com o ouro parado, que é o quadro que fica à vista."""
    sheet = Sheet("dungeon_plate", numerals.SIZE, numerals.FOOT)
    numbers = range(1, len(numerals.NUMERALS) + 1)
    sheet.clip("stone", [partial(numerals.plate, number) for number in numbers], ticks=1, loop=False)
    sweeps = [None, *((i + 0.5) / 9 for i in range(9)), None]
    for number in numbers:
        sheet.clip(f"gold_{number}", [partial(numerals.plate, number, True, at) for at in sweeps], ticks=2, loop=False)
    return sheet


def _wading():
    """A água em volta de quem anda dentro dela. A do respingo vem em duas partes: os anéis,
    embaixo do corpo, e a coroa, por cima."""
    sheet = Sheet("wading", wading.SIZE, wading.FOOT)
    sheet.run("rest", wading.rest, wading.RESTING, ticks=8)
    sheet.run("tread", wading.tread, wading.STEPPING, ticks=4, loop=False)
    for clip, draw in (("swell", wading.swell), ("plunge", wading.plunge), ("leave", wading.leave)):
        sheet.run(clip, draw, wading.SPLASHING, ticks=3, loop=False)
    return sheet.run("drip", wading.drip, wading.FALLING, ticks=3, loop=False)


def items():
    sheets = [
        Still("world_ground", place.ground),
        Still("world_shade", place.shade_map),
        Still("world_soil", place.soil_map),
        Ramp("water_ramp", "water"),
        _singles("world_trees", scenery.TREE, scenery.TREE_FOOT, scenery.TREES),
        _singles("world_props", scenery.PROP, scenery.PROP_FOOT, scenery.PROPS | meadow.PLANTS),
    ]
    for door, (name, _draw, size) in entrances.FACADES.items():
        sheet = Sheet(f"entrance_{name}", size, place.facade_foot(size))
        sheets.append(sheet)
        if door == layout.HOME:
            sheet.clip("front", [place.home])
            continue
        for part in ("open", "gate"):
            sheet.clip(part, [partial(place.facade, door, part)], loop=False)
        # A luz de dentro acende em passos, quando a dungeon é vencida.
        sheet.clip("lit", [partial(place.facade, door, "lit", grown) for grown in (0.34, 0.67, 1.0)], ticks=5, loop=False)
    blades = Sheet("mill_blades", (180, 180), (90, 90), pitch=BLADES_PITCH)
    turns = [lambda i=i: entrances.mill_blades(-i * 90 / 21, BLADES_PITCH) for i in range(21)]
    sheets.append(blades.clip("spin", turns, ticks=4))
    sheets.append(_plates())
    sheets.append(_wading())
    drift = Sheet("cascade_mist", water.MIST_SIZE, water.MIST_FOOT, loose=True)
    sheets.append(drift.run("rise", water.mist, 16, 4))
    return sheets
