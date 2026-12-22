"""Enfeites das dungeons. Os de parede se apoiam na base do desenho."""

from .. import sdf
from ..models import props as p
from ..sheet import Still


def _still(name, model, size, foot=None, **options):
    foot = foot or (size[0] / 2, size[1] - 3)
    return Still(name, lambda: sdf.render(model(), size, foot, **options))


def _crown(x, y):
    """Coroa de três pontas do estandarte do castelo final."""
    out = (abs(x) < 7.6) & (y > -3.6) & (y < 0.4)
    for at, tall in ((-6.4, 7.0), (0, 9.0), (6.4, 7.0)):
        out |= (y >= 0.4) & (abs(x - at) < (tall - y) * 0.42)
    return out


def items():
    wall = dict(pitch=0.20)
    return [
        _still("torch", p.torch, (24, 36), (12, 33), **wall),
        _still("candelabra", p.candelabra, (42, 45), (21, 43), **wall),
        _still("banner", p.banner, (36, 51), (18, 48), **wall),
        _still("keep_banner", lambda: p.banner(_crown, True), (36, 51), (18, 48), **wall),
        _still("keep_shield", p.shield, (36, 36), (18, 37), **wall),
        _still("chain", p.chain, (18, 45), (9, 43), **wall),
        _still("kennel_bars", p.kennel_bars, (36, 36), (18, 35), **wall),
        _still("gear", p.gear, (36, 36), (18, 35), **wall),
        _still("sky_window", p.window, (36, 36), (18, 35), **wall),
        _still("pennants", p.pennants, (48, 30), (24, 33), **wall),
        _still("mine_lantern", p.lantern, (24, 36), (12, 45), **wall),
        _still("mine_beam", p.beam, (48, 48), (24, 48), **wall),
        _still("bones_pile", p.bones_pile, (36, 24), (18, 15)),
        _still("rubble", p.rubble, (36, 24), (18, 15)),
        _still("snow_pile", p.snow_pile, (42, 30), (21, 22)),
        _still("grass_tuft", p.grass_tuft, (36, 27), (18, 20)),
        _still("dog_bowl", p.dog_bowl, (30, 18), (15, 12)),
        _still("flour_sack", p.flour_sack, (36, 36), (15, 30)),
        _still("sky_column", p.column, (33, 78), (16, 69)),
        _still("mine_ore", p.ore, (36, 30), (18, 21)),
        _still("mine_cart", p.cart, (42, 36), (21, 30)),
        _still("keep_armor", p.armor, (30, 60), (15, 51)),
    ]
