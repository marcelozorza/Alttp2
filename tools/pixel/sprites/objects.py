"""Portas, bloqueios, objetos das salas e mecanismos."""

from functools import partial

from .. import frozen, fx, gate_light, plates, runner, sdf, stairs, track
from ..models import doors, fence, ice
from ..models import objects as o
from ..sheet import Sheet, Still
from ..themes import THEMES

# A origem de um bloqueio é o meio da base da área que ele fecha.
BLOCK_CELL, BLOCK_FOOT = (96, 108), (48, 105)
# Uma barreira comprida é uma pilha só: em pedaços iguais, ela vira um carimbo repetido.
THICK_SIZES = ((1, 1), (2, 1), (1, 2), (2, 2), (3, 2), (4, 2), (10, 2), (14, 2), (16, 2))


def _gate_clips():
    """Os portões que há: o tipo, se é o do chefe, o lado e o comprimento em casas."""
    for kind, boss in (("locked", False), ("boss", True)):
        for side in doors.SIDES:
            for tiles in (1, 2):
                yield f"{kind}_{side}_{tiles}", boss, side, tiles


def _doorway(theme):
    """O arco dos portões de um tema, em que o de lado tem a metade do norte e a do sul, a
    soleira que fica do de lado aberto e o arco das escadas entre andares."""
    sheet = Sheet(f"doorway_{theme}", doors.CELL, doors.FOOT, loose=True)
    for name, boss, side, tiles in _gate_clips():
        draw = partial(doors.frame, theme, boss, side, tiles)
        halves = [partial(doors.half_of, draw, side, tiles, north) for north in (True, False)]
        sheet.clip(name, [draw] if side == "front" else halves)
    for tiles in (1, 2):
        sheet.clip(f"sill_{tiles}", [partial(doors.sill, theme, tiles)])
    sheet.clip("stairs_up", [partial(_well, theme, True)])
    sheet.clip("stairs_down", [partial(_well, theme, False)])
    return sheet


def _well(theme, up):
    return stairs.well(THEMES[theme], doors.frame(theme, False, "front", 2), doors.FOOT, up)


def _door_leaves():
    """As folhas dos portões, de fechadas a quase dentro da parede, e a sombra deles no chão. A do
    da frente aberto é a do arco, e o de lado aberto não tem nenhuma."""
    sheet = Sheet("door_leaves", doors.CELL, doors.FOOT, loose=True)
    for name, boss, side, tiles in _gate_clips():
        ticks = 3 if boss else 2
        draws = [partial(doors.leaves, boss, side, tiles, step) for step in range(len(doors.GONE))]
        if side == "front":
            sheet.clip(name, draws, ticks, loop=False)
            continue
        for end, north in (("north", True), ("south", False)):
            sheet.clip(f"{name}_{end}", [partial(doors.half_of, draw, side, tiles, north) for draw in draws], ticks, loop=False)
        if not boss:
            sheet.clip(f"shadow_{side}_{tiles}", [partial(doors.shadow, side, tiles)])
    for tiles in (1, 2):
        sheet.clip(f"shadow_front_{tiles}", [partial(doors.portal_shadow, tiles, shut) for shut in (True, False)])
    return sheet


def _gate_light():
    """A luz que sai do portão do chefe que se abre, nos quadros das folhas dele e mais alguns: a
    do vão e a do piso. A do portão do leste é a do oeste, espelhada."""
    sheet = Sheet("gate_light", gate_light.CELL, gate_light.FOOT, loose=True)
    steps = range(len(gate_light.FORCE))
    for side in ("front", "west"):
        sheet.clip(side, [partial(gate_light.gap, side, step) for step in steps], ticks=3, loop=False)
    for name, side, way in (("front_floor", "front", 1), ("west_floor_left", "west", -1), ("west_floor_right", "west", 1)):
        sheet.clip(name, [partial(gate_light.floor, side, way, step) for step in steps], ticks=3, loop=False)
    return sheet


def _fence():
    """As estacas da grade, de cada tipo: subindo e descendo."""
    sheet = Sheet("fence", (36, 84), (18, 69))
    for kind in fence.ENAMEL:
        sheet.clip(f"{kind}_up", [partial(fence.post, kind, out) for out in fence.RISE], ticks=1, loop=False)
        sheet.clip(f"{kind}_down", [partial(fence.post, kind, out, True) for out in fence.SINK], ticks=1, loop=False)
    return sheet


def _fence_sill():
    """O que a grade deixa no chão: a chapa de ferro, numa casa só, no começo, no meio e
    no fim, e o buraco de cada tipo, vazio e com a ponta da estaca recolhida: em repouso, morno
    e ardendo, com a grade que acaba de se mover."""
    sheet = Sheet("fence_sill", (48, 48), (24, 24), loose=True)
    for name, lying in (("front", True), ("side", False)):
        ends = ((True, True), (True, False), (False, False), (False, True))
        sheet.clip(name, [partial(plates.sill, lying, first, last) for first, last in ends])
    for kind, ramp in fence.ENAMEL.items():
        looks = ((ramp,), (fence.LIGHT[kind], 0.62), (fence.LIGHT[kind], 0.84))
        sheet.clip(kind, [draw for look in looks for draw in (partial(plates.socket, *look), partial(_plugged, kind, *look))])
    return sheet


def _fence_spark():
    """As centelhas que correm do mecanismo até a grade que ele moveu, da maior à que se apaga."""
    sheet = Sheet("fence_spark", (27, 27), (12, 12), loose=True)
    for kind, ramp in fence.LIGHT.items():
        steps = ((6, 11), (5, 0), (4, 0), (3, 0), (2, 0), (1, 0))
        sheet.clip(kind, [partial(fx.shard, 27, ramp, *step) for step in steps], ticks=4, loop=False)
    return sheet


def _plugged(kind, *look):
    tip = sdf.render(fence.post(kind, fence.REST, True), (48, 48), (24, 24), outline=False)
    return fx.over(plates.socket(*look), tip)


def _ice(name, kind, sizes, cell=BLOCK_CELL, foot=BLOCK_FOOT):
    sheet = Sheet(name, cell, foot, loose=True)
    for w, h in sizes:
        sheet.clip(f"{w}x{h}", [partial(ice.barrier, kind, w, h, cell, foot)])
    return sheet


def _heavy_block():
    sheet = Sheet("heavy_block", (84, 93), (42, 78))
    sheet.clip("still", [o.heavy_block]).clip("locked", [partial(o.heavy_block, lit=True)])
    for axis in ("side", "down", "up"):
        sheet.clip(axis, [partial(o.heavy_block, (i + 0.5) / 10, axis) for i in range(10)], ticks=1, loop=False)
    return sheet


def _flames():
    sheet = Sheet("brazier_flame", (36, 48), (18, 42), loose=True)
    for name, fat, base, seed in (("big", 0.36, 0.86, 1.0), ("mid", 0.27, 0.86, 2.0), ("small", 0.19, 0.86, 3.0)):
        tall = {"big": 48, "mid": 36, "small": 24}[name]
        draws = [
            lambda i=i, tall=tall, fat=fat, base=base, seed=seed: fx.placed(
                fx.flame(36, tall, i / 8, seed=seed, base=base, fat=fat), (36, 48)
            )
            for i in range(8)
        ]
        sheet.clip(name, draws, ticks=4)
    return sheet


def _still(name, model, size, foot):
    return Still(name, lambda: sdf.render(model(), size, foot))


def items():
    crystal = Sheet("crystal", (45, 84), (21, 72))
    for name, lit in (("blue", False), ("orange", True)):
        crystal.clip(name, [partial(fence.crystal, i / 8, lit) for i in range(8)], ticks=6)
    chest = Sheet("chest", (51, 69), (24, 60))
    # Fechado, um risco de luz corre pelo ouro, e o último quadro é o do repouso.
    chest.clip("closed", [partial(o.chest, 0, gleam=gleam) for gleam in (*range(-18, 31, 6), None)], ticks=2, loop=False)
    # A tampa passa um pouco do ponto, bate atrás e volta.
    chest.clip("open", [partial(o.chest, t) for t in (0.25, 0.6, 0.94, 1.05, 1.0)], ticks=3, loop=False)
    chest.clip("empty", [partial(o.chest, 1.0, False)])
    eye = Sheet("eye_switch", (48, 69), (24, 60))
    # Fechado, a pálpebra treme duas vezes e sossega.
    eye.clip("closed", [partial(o.eye_switch, 0, stir) for stir in (1.0, 2.4, 0.8, 1.8, 0.6, 0)], ticks=4, loop=False)
    eye.clip("open", [partial(o.eye_switch, t) for t in (0.4, 0.75, 1.0)], ticks=4, loop=False)
    brazier = Sheet("brazier", (36, 45), (18, 36))
    brazier.clip("cold", [partial(o.brazier, False)]).clip("lit", [partial(o.brazier, True)])
    stone = Sheet("save_stone", (45, 78), (21, 66))
    stone.clip("idle", [partial(o.save_stone, gleam=gleam) for gleam in (*range(1, 32, 5), None)], ticks=2, loop=False)
    stone.clip("lit", [partial(o.save_stone, 1.0)])
    wheel = Sheet("pinwheel", (57, 69), (27, 60))
    wheel.clip("spin", [partial(o.pinwheel, i / 16) for i in range(16)], ticks=2)
    fan = Sheet("fan", (54, 69), (27, 57))
    fan.turn("spin", lambda t, _yaw: o.fan(t), 6, 2)
    switch = Sheet("floor_switch", (48, 48), (24, 24), loose=True)
    switch.clip("up", [partial(plates.switch, 0.0)])
    # A pedra afunda em dois tempos, a gema acende em branco e assenta no ouro. Solta, ela volta.
    switch.clip("press", [partial(plates.switch, *step) for step in ((0.6,), (1.0, 0.94), (1.0, 0.80))], ticks=3, loop=False)
    switch.clip("pressed", [partial(plates.switch, 1.0)])
    switch.clip("release", [partial(plates.switch, down) for down in (0.7, 0.3)], ticks=3, loop=False)
    dial = Sheet("timed_plate", (48, 48), (24, 24), loose=True)
    dial.clip("off", [partial(plates.dial, 0.0)])
    dial.clip("time", [partial(plates.dial, (12 - i) / 12) for i in range(12)], ticks=1, loop=False)
    dial.clip("press", [partial(plates.dial, 1.0, *step) for step in ((0.6,), (1.0, 0.94), (1.0, 0.84))], ticks=3, loop=False)
    dial.clip("release", [partial(plates.dial, 0.0, down) for down in (0.7, 0.3)], ticks=3, loop=False)
    message = Sheet("message_plate", (48, 48), (24, 24), loose=True)
    message.clip("idle", [partial(plates.message, i / 12) for i in range(12)], ticks=5)
    message.clip("sink", [partial(plates.message, 0.0, sunk) for sunk in range(1, plates.MESSAGE_SINK)], ticks=2, loop=False)
    message.clip("lit", [partial(plates.message, 0.0, plates.MESSAGE_SINK)])
    rail = Sheet("rail", (48, 48), (0, 0), loose=True)
    rail.clip("rail", [partial(plates.rail, mask) for mask in range(16)])
    return [
        _door_leaves(),
        *(_doorway(theme) for theme in THEMES),
        _gate_light(),
        _fence(),
        _fence_sill(),
        _fence_spark(),
        _ice("ice_block", "common", ((1, 1), (2, 1), (1, 2), (2, 2))),
        _ice("ice_thick", "thick", THICK_SIZES, (768, 111), (384, 108)),
        _ice("ice_eternal", "eternal", ((1, 1), (2, 1), (1, 2), (2, 2), (2, 4)), (96, 204), (48, 201)),
        chest,
        _still("crate", o.crate, (48, 54), (24, 45)),
        _still("stake", o.stake, (36, 57), (18, 48)),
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
        Still("ice_floor", frozen.ice_floor),
        Still("ice_boards", frozen.ice_boards),
        Still("mine_track", track.track_sheet),
        Still("runner", lambda: runner.runner_sheet(seed=310)),
        Still("exit_door", plates.exit_door),
        Still("exit_beam", plates.exit_beam),
    ]
