"""Portas, bloqueios, objetos das salas e mecanismos."""

from functools import partial

import numpy as np

from .. import frozen, fx, gate_light, lamp, plates, runner, sdf, spiral, track
from ..models import brazier, crate, doors, fence, ice, jingle, pinwheel, timed_plate
from ..models import objects as o
from ..models.items import collar_tip
from ..sheet import Sheet, Still
from ..themes import THEMES

# A origem de um bloqueio é o meio da base da área que ele fecha.
BLOCK_CELL, BLOCK_FOOT = (96, 108), (48, 105)
# O gancho da guia e, nele, o canto do alto da argola encaixada na haste.
STAKE_CELL, STAKE_FOOT, HELD_AT = (54, 111), (27, 102), (9, 33)
# A argola na ponta da guia: a folha e o meio dela.
TIP = (30, 30), (15, 15)
# Uma barreira comprida é uma pilha só: em pedaços iguais, ela vira um carimbo repetido.
THICK_SIZES = ((1, 1), (2, 1), (1, 2), (2, 2), (3, 2), (4, 2), (10, 2), (14, 2), (16, 2))


def _gate_clips():
    """Os portões que há: o tipo, se é o do chefe, o lado e o comprimento em casas."""
    for kind, boss in (("locked", False), ("boss", True)):
        for side in doors.SIDES:
            for tiles in (1, 2):
                yield f"{kind}_{side}_{tiles}", boss, side, tiles


def _doorway(theme):
    """O arco dos portões de um tema, em que o de lado tem a metade do norte e a do sul, e a
    soleira que fica do de lado aberto."""
    sheet = Sheet(f"doorway_{theme}", doors.CELL, doors.FOOT, loose=True)
    for name, boss, side, tiles in _gate_clips():
        draw = partial(doors.frame, theme, boss, side, tiles)
        halves = [partial(doors.half_of, draw, side, tiles, north) for north in (True, False)]
        sheet.clip(name, [draw] if side == "front" else halves)
    for tiles in (1, 2):
        sheet.clip(f"sill_{tiles}", [partial(doors.sill, theme, tiles)])
    return sheet


def _stairwell(theme):
    """As duas pontas de uma escada entre andares, na pedra e no piso de um tema."""
    sheet = Sheet(f"stairwell_{theme}", spiral.CELL, spiral.FOOT, trim=True)
    sheet.clip("down", [partial(spiral.draw, spiral.HOLE, THEMES[theme])])
    sheet.clip("up", [partial(spiral.draw, spiral.CLIMB, THEMES[theme])])
    return sheet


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


# Quantos quadros de três ticks o caixote leva para quebrar, em quantos deles há poeira e
# quanto das tábuas já se desfez em cada um dos últimos.
CRATE_FRAMES, CRATE_DUST, CRATE_FADE = 11, 5, (0.4, 0.75)


def _bone_crate():
    """O caixote que quebra com um golpe, com um osso dentro."""
    width, height = crate.CELL
    dots = np.tile(gate_light.BAYER, (height // 4, width // 4))

    def broken(i):
        image = sdf.render(crate.burst(i * 3 + 1.5), crate.CELL, crate.FOOT)
        if i < CRATE_DUST:
            under = fx.blank(width, height)
            dust = fx.puff((width, 48), (i + 0.7) / (CRATE_DUST + 0.5), 21, "tan", count=8, spread=0.80, big=0.30, low=0.30, high=0.95, flat=0.45, rise=0.25)
            under[30:78] = dust
            image = fx.over(under, image)
        fading = i - CRATE_FRAMES + len(CRATE_FADE)
        if fading >= 0:
            image[dots < CRATE_FADE[fading]] = 0
        return image

    sheet = Sheet("bone_crate", crate.CELL, crate.FOOT)
    sheet.clip("idle", [crate.crate])
    return sheet.clip("break", [partial(broken, i) for i in range(CRATE_FRAMES)], ticks=3, loop=False)


def _jingle_bell():
    """O guizo no gancho, de cada cor, em cada ângulo do balanço."""
    sheet = Sheet("jingle_bell", jingle.CELL, jingle.FOOT)
    for look in jingle.LOOKS:
        sheet.clip(look, [partial(jingle.hook, look, swing) for swing in jingle.SWING], ticks=1, loop=False)
    return sheet


def _jingle_peal():
    """Os arcos do toque do guizo, na cor em que ele fica."""
    sheet = Sheet("jingle_peal", jingle.PEAL_CELL, jingle.PEAL_FOOT, loose=True)
    for look, ramp in (("blue", "blue"), ("orange", "ember"), ("purple", "purple")):
        sheet.clip(look, [partial(jingle.peal, ramp, step) for step in range(5)], ticks=2, loop=False)
    return sheet


def _campfire():
    """A chama da fogueira do mundo de chegada."""
    sheet = Sheet("campfire_flame", (36, 48), (18, 42), loose=True)
    return sheet.run("burn", lambda t: fx.flame(36, 48, t, seed=1.0, base=0.86), 8, ticks=4)


def _door_marks():
    """A lâmpada da grade que pede vários acionadores, uma para cada um, na cor dela."""
    sheet = Sheet("door_marks", (lamp.CELL, lamp.CELL), (lamp.MIDDLE, lamp.MIDDLE))
    for door, ramp in (("pinwheel", "teal"), ("eye", "purple")):
        sheet.clip(f"off_{door}", [partial(lamp.shown, ramp)])
        sheet.clip(f"on_{door}", [partial(lamp.lighting, ramp, step) for step in range(len(lamp.STEPS))], ticks=2, loop=False)
    return sheet


def _still(name, model, size, foot):
    return Still(name, lambda: sdf.render(model(), size, foot))


def _held_ring():
    """A argola da guia presa no gancho: a metade de trás dela some atrás da haste."""
    ring = sdf.render(collar_tip(), *TIP)
    left, top = HELD_AT
    hook = sdf.render(o.stake(), STAKE_CELL, STAKE_FOOT)[top : top + ring.shape[0], left : left + ring.shape[1]]
    back = np.arange(ring.shape[0])[:, None] < TIP[1][1]
    ring[(hook[..., 3] > 0) & back] = 0
    return ring


def items():
    chest = Sheet("chest", (51, 69), (24, 60))
    # Fechado, um risco de luz corre pelo ouro, e o último quadro é o do repouso.
    chest.clip("closed", [partial(o.chest, 0, gleam=gleam) for gleam in (*range(-18, 31, 6), None)], ticks=2, loop=False)
    # A tampa passa um pouco do ponto, bate atrás e volta.
    chest.clip("open", [partial(o.chest, t) for t in (0.25, 0.6, 0.94, 1.05, 1.0)], ticks=3, loop=False)
    chest.clip("empty", [partial(o.chest, 1.0, False)])
    pyre = Sheet("brazier", (54, 108), (27, 96))
    pyre.clip("cold", [brazier.brazier])
    for fire in brazier.FIRES:
        pyre.run(fire, partial(brazier.brazier, fire), 8, ticks=4)
    wheel = Sheet("pinwheel", pinwheel.CELL, pinwheel.FOOT)
    wheel.clip("spin", [partial(pinwheel.pinwheel, i / 16) for i in range(16)], ticks=2)
    # Acionado, ele freia, o ferro o trava, e o último quadro fica para sempre.
    wheel.clip("locked", [partial(pinwheel.locked, step) for step in range(len(pinwheel.LOCK))], ticks=2, loop=False)
    fan = Sheet("fan", (54, 69), (27, 57), side=o.FAN_SIDE)
    fan.turn("spin", o.fan, 6, 2)
    switch = Sheet("floor_switch", (48, 48), (24, 24), loose=True)
    switch.clip("up", [partial(plates.switch, 0.0)])
    # A pedra afunda em dois tempos, a gema acende em branco e assenta no ouro. Solta, ela volta.
    switch.clip("press", [partial(plates.switch, *step) for step in ((0.6,), (1.0, 0.94), (1.0, 0.80))], ticks=3, loop=False)
    switch.clip("pressed", [partial(plates.switch, 1.0)])
    switch.clip("release", [partial(plates.switch, down) for down in (0.7, 0.3)], ticks=3, loop=False)
    dial = Sheet("timed_plate", timed_plate.CELL, timed_plate.FOOT, trim=True)
    dial.clip("off", [timed_plate.button])
    dial.clip("time", [partial(timed_plate.button, 1.0, (12 - i) / 12) for i in range(12)], ticks=1, loop=False)
    # O disco afunda, passa um pouco do ponto e assenta.
    dial.clip("press", [partial(timed_plate.button, down, 1.0) for down in (0.45, 1.1, 1.0)], ticks=3, loop=False)
    dial.clip("release", [partial(timed_plate.button, down) for down in (0.7, 0.3)], ticks=3, loop=False)
    message = Sheet("message_plate", (48, 48), (24, 24), loose=True)
    message.clip("idle", [partial(plates.message, i / 12) for i in range(12)], ticks=5)
    message.clip("sink", [partial(plates.message, 0.0, sunk) for sunk in range(1, plates.MESSAGE_SINK)], ticks=2, loop=False)
    message.clip("lit", [partial(plates.message, 0.0, plates.MESSAGE_SINK)])
    rail = Sheet("rail", (48, 48), (0, 0), loose=True)
    rail.clip("rail", [partial(plates.rail, mask) for mask in range(16)])
    return [
        _door_leaves(),
        *(_doorway(theme) for theme in THEMES),
        *(_stairwell(theme) for theme in THEMES),
        _gate_light(),
        _fence(),
        _fence_sill(),
        _fence_spark(),
        _ice("ice_block", "common", ((1, 1), (2, 1), (1, 2), (2, 2))),
        _ice("ice_thick", "thick", THICK_SIZES, (768, 111), (384, 108)),
        _ice("ice_eternal", "eternal", ((1, 1), (2, 1), (1, 2), (2, 2), (2, 4)), (96, 204), (48, 201)),
        chest,
        _still("stake", o.stake, STAKE_CELL, STAKE_FOOT),
        Still("leash_tip", lambda: sdf.render(collar_tip(), *TIP)),
        Still("leash_held", _held_ring),
        _heavy_block(),
        _bone_crate(),
        _jingle_bell(),
        _jingle_peal(),
        _door_marks(),
        pyre,
        _campfire(),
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
