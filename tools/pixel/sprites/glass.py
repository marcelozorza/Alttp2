"""Vitrais dos castelos, a luz que cada janela põe no piso e o sol das ruínas."""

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
        Still("day_shaft", lambda: glass.sunbeam(300, 360, 150, 75)),
        Still("night_shaft", lambda: glass.sunbeam(300, 360, 150, 75, "purple")),
    ]
