"""Vitrais dos castelos, a luz que cada janela põe no piso, a do teto e a dos faróis da mina."""

import functools

from .. import glass
from ..sheet import Sheet, Still
from . import WINDOW, behind

PANE = (21, 30)
FRAMED = (33, 39)


def _window(name, ramp, tones, figure):
    panes, clear = glass.gothic(*PANE, tones, figure)
    return [
        *behind(name, Still(f"{name}_window", lambda: glass.framed(panes, 6, ramp)), share=WINDOW),
        Still(f"{name}_light", lambda: glass.cast(panes, clear, (48, 84))),
    ]


def _open_arch(t):
    return glass.framed(glass.opening(*PANE, t), 6, "sky_wall")


def items():
    # A nuvem anda um pixel por quadro.
    steps = PANE[0] + 2 * glass.OFFSTAGE
    mill, kennel = glass.round_pane(96, "gold", 5, 10), glass.barred(96, 96, "gold", 5)
    return [
        *_window("castle", "castle_wall", glass.CASTLE, "paw"),
        *_window("keep", "keep_wall", glass.KEEP, "crown"),
        *behind(
            "sky",
            Still("sky_arch", lambda: _open_arch(0.0)),
            Sheet("sky_arch_loop", FRAMED, (0, 0), loose=True).run("loop", _open_arch, steps, 14),
            share=WINDOW,
        ),
        Still("mill_light", lambda: glass.cast(*mill, (57, 81), alpha=84)),
        Still("sun_pool", lambda: glass.sun_pool(192, 180)),
        Still("sunbeam", lambda: glass.sunbeam(330, 360, 150, 105)),
        Still("kennel_light", lambda: glass.cast(*kennel, (54, 75), alpha=74)),
        Still("mill_skylight", lambda: glass.skylight(150, 108, 2, 2, 8)),
        Still("kennel_skylight", lambda: glass.skylight(150, 108, 6, 1, 8)),
        Still("keep_skylight", lambda: glass.skylight(150, 120, 3, 3, 6, "purple")),
        Sheet("mill_sail", (150, 108), (75, 54), loose=True).run("pass", functools.partial(glass.sail_shadow, glass.skylight(150, 108, 2, 2, 8)), 18, 3, loop=False),
        Still("day_shaft", lambda: glass.sunbeam(300, 360, 150, 75)),
        Still("wall_shaft", lambda: glass.sunbeam(300, 360, 150, 75, from_wall=True)),
        Still("night_shaft", lambda: glass.sunbeam(300, 360, 150, 75, "purple")),
        *behind(
            "keep",
            Still("keep_window_west", lambda: glass.side_window((33, 33), -1, "keep_wall")),
            Still("keep_window_east", lambda: glass.side_window((33, 33), 1, "keep_wall")),
            share=WINDOW,
        ),
        Still("keep_moonlight", lambda: glass.moonlight(291, 123, 60)),
        Still("stone_skylight", lambda: glass.oculus(240, 195)),
        Still("lair_stone_light", lambda: glass.oculus(300, 243)),
        Still("lair_kennel_light", lambda: glass.skylight(210, 150, 6, 1, 11)),
        Still("moon_shaft", lambda: glass.sunbeam(330, 360, 150, 105, "sky_wall")),
        Still("moon_wall_shaft", lambda: glass.sunbeam(330, 360, 150, 105, "sky_wall", from_wall=True)),
        Still("headlight_beams", lambda: glass.beams(360, 252, (151, 209), 170, tone=4, alpha=52)),
    ]
