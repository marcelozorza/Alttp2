"""Portas, bloqueios, objetos das salas e mecanismos."""

from functools import partial

from .. import blocks, fx, palette, plates, sdf
from ..models import doors
from ..models import objects as o
from ..sheet import Sheet, Still

# A origem de porta e bloqueio é o meio da base da área que ele fecha.
DOOR_CELL, DOOR_FOOT = (96, 114), (48, 111)
WIDE_CELL, WIDE_FOOT = (144, 114), (72, 111)
BLOCK_CELL, BLOCK_FOOT = (96, 108), (48, 105)
KINDS = {
    "shutter": "red",
    "barrier": "blue",
    "barrier_alt": "orange",
    "torch": "gold",
    "timed": "green",
    "eye": "purple",
    "pinwheel": "teal",
}


def _colors(ramp):
    tones = palette.RAMPS[ramp]
    return {"n": tones[5], "m": tones[3], "k": tones[0], "w": palette.WHITE}


def _door(name, boss):
    sheet = Sheet(name, DOOR_CELL, DOOR_FOOT, loose=True)
    sheet.clip("1x1", [partial(doors.timber, 44, False, boss)])
    sheet.clip("2x1", [partial(doors.timber, 92, False, boss)])
    sheet.clip("1x2", [partial(doors.timber, 42, True, boss)])
    return sheet


def _gate(name, kind=None, wide=False):
    """Grade fechada em cada tamanho e o encaixe que sobra no chão, aberta."""
    ramp = KINDS.get(kind)
    marks = (doors.EMBLEMS[kind], _colors(ramp)) if kind else (None, None)
    cell, foot = (WIDE_CELL, WIDE_FOOT) if wide else (DOOR_CELL, DOOR_FOOT)
    sheet = Sheet(name, cell, foot, loose=True)
    sizes = [(1, 1), (2, 1), (1, 2)] + ([(3, 1)] if wide else [])
    for w, h in sizes:
        across = 44 if h > 1 else w * 48 - 2
        sheet.clip(f"{w}x{h}", [partial(doors.grate, across, h > 1, ramp, *marks)])
    for w, h in sizes:
        sheet.clip(f"slot_{w}x{h}", [lambda w=w, h=h: blocks.placed(plates.slot(w, h, ramp), cell, 3)])
    return sheet


def _block(name, draw, sizes, cell=BLOCK_CELL, foot=BLOCK_FOOT):
    sheet = Sheet(name, cell, foot, loose=True)
    for w, h in sizes:
        sheet.clip(f"{w}x{h}", [lambda w=w, h=h: blocks.placed(draw(w, h), cell, 3)])
    return sheet


def _puddle():
    sheet = Sheet("puddle", (96, 96), (48, 96), loose=True)
    for w, h in ((1, 1), (2, 1), (1, 2), (2, 2)):
        stages = [lambda w=w, h=h, s=s: blocks.placed(blocks.puddle(w, h, s), (96, 96)) for s in range(3)]
        sheet.clip(f"{w}x{h}", stages)
    return sheet


def _heavy_block():
    sheet = Sheet("heavy_block", (84, 93), (42, 78))
    sheet.clip("still", [o.heavy_block])
    for axis in ("side", "down", "up"):
        sheet.clip(axis, [partial(o.heavy_block, (i + 0.5) / 10, axis) for i in range(10)], ticks=1, loop=False)
    return sheet


def _flames():
    sheet = Sheet("brazier_flame", (36, 48), (18, 42), loose=True)
    for name, fat, base, seed in (("big", 0.36, 0.86, 1.0), ("mid", 0.27, 0.86, 2.0), ("small", 0.19, 0.86, 3.0)):
        tall = {"big": 48, "mid": 36, "small": 24}[name]
        draws = [
            lambda i=i, tall=tall, fat=fat, base=base, seed=seed: blocks.placed(
                fx.flame(36, tall, i / 8, seed=seed, base=base, fat=fat), (36, 48)
            )
            for i in range(8)
        ]
        sheet.clip(name, draws, ticks=4)
    return sheet


def _still(name, model, size, foot):
    return Still(name, lambda: sdf.render(model(), size, foot))


def items():
    ice = partial(blocks.ice, kind="ice")
    thick = partial(blocks.ice, kind="thick")
    eternal = partial(blocks.ice, kind="eternal")
    crystal = Sheet("crystal", (36, 66), (18, 57))
    for name, lit in (("blue", False), ("orange", True)):
        crystal.clip(name, [partial(o.crystal, i / 8, lit) for i in range(8)], ticks=6)
    chest = Sheet("chest", (51, 69), (24, 60))
    chest.clip("closed", [partial(o.chest, 0)])
    chest.clip("open", [partial(o.chest, t) for t in (0.25, 0.6, 0.9, 1.0)], ticks=3, loop=False)
    eye = Sheet("eye_switch", (36, 57), (18, 48))
    eye.clip("closed", [partial(o.eye_switch, 0)])
    eye.clip("open", [partial(o.eye_switch, t) for t in (0.4, 0.75, 1.0)], ticks=4, loop=False)
    brazier = Sheet("brazier", (36, 45), (18, 36))
    brazier.clip("cold", [partial(o.brazier, False)]).clip("lit", [partial(o.brazier, True)])
    stone = Sheet("save_stone", (45, 78), (21, 66))
    stone.clip("idle", [o.save_stone]).clip("lit", [partial(o.save_stone, 1.0)])
    wheel = Sheet("pinwheel", (57, 69), (27, 60))
    wheel.clip("spin", [partial(o.pinwheel, i / 16) for i in range(16)], ticks=2)
    fan = Sheet("fan", (54, 69), (27, 57))
    fan.turn("spin", lambda t, _yaw: o.fan(t), 6, 2)
    switch = Sheet("floor_switch", (48, 48), (24, 24), loose=True)
    switch.clip("up", [partial(plates.switch, False)]).clip("pressed", [partial(plates.switch, True)])
    dial = Sheet("timed_plate", (48, 48), (24, 24), loose=True)
    dial.clip("off", [partial(plates.dial, 0.0)])
    dial.clip("time", [partial(plates.dial, (12 - i) / 12) for i in range(12)], ticks=1, loop=False)
    message = Sheet("message_plate", (48, 48), (24, 24), loose=True)
    message.clip("idle", [partial(plates.message, i / 12) for i in range(12)], ticks=5)
    message.clip("lit", [partial(plates.message, 0.0, True)])
    rail = Sheet("rail", (48, 48), (0, 0), loose=True)
    rail.clip("rail", [partial(plates.rail, mask) for mask in range(16)])
    return [
        _door("door_locked", False),
        _door("door_boss", True),
        _gate("gate", wide=True),
        *(_gate(f"gate_{kind}", kind, wide=kind == "pinwheel") for kind in KINDS),
        _block("ice_block", ice, ((1, 1), (2, 1), (1, 2), (2, 2))),
        _block("ice_thick", thick, ((1, 1), (2, 1), (1, 2), (2, 2), (4, 2)), (192, 108), (96, 105)),
        _block("ice_eternal", eternal, ((1, 1), (2, 1), (1, 2), (2, 2))),
        _block("iron_wall", blocks.iron, ((1, 1), (2, 1), (1, 2), (2, 2))),
        _puddle(),
        chest,
        _still("crate", o.crate, (45, 48), (21, 42)),
        _still("stake", o.stake, (30, 54), (15, 45)),
        _heavy_block(),
        stone,
        crystal,
        eye,
        brazier,
        _flames(),
        wheel,
        fan,
        switch,
        dial,
        message,
        rail,
        Still("ice_floor", plates.ice_floor),
        Still("exit_door", plates.exit_door),
        Still("exit_beam", plates.exit_beam),
    ]
