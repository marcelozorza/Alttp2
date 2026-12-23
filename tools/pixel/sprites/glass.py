"""Vitrais dos castelos, a luz que cada janela põe no piso e o sol das ruínas."""

from .. import glass
from ..sheet import Still

PANE = (21, 30)


def _window(name, ramp, tones, figure):
    panes, clear = glass.gothic(*PANE, tones, figure)
    return [
        Still(f"{name}_window", lambda: glass.framed(panes, 6, ramp)),
        Still(f"{name}_light", lambda: glass.cast(panes, clear, (48, 84))),
    ]


def items():
    mill, kennel = glass.round_pane(96, "gold", 5, 10), glass.barred(96, 96, "gold", 5)
    return [
        *_window("castle", "castle_wall", glass.CASTLE, "paw"),
        *_window("keep", "keep_wall", glass.KEEP, "crown"),
        Still("mill_light", lambda: glass.cast(*mill, (57, 81), alpha=84)),
        Still("sun_pool", lambda: glass.sun_pool(192, 180)),
        Still("sunbeam", lambda: glass.sunbeam(330, 360, 150, 105)),
        Still("kennel_light", lambda: glass.cast(*kennel, (54, 75), alpha=74)),
    ]
