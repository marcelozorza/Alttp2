"""Ícones e peças da interface."""

from functools import partial

from .. import fx, interface, sdf
from ..models import icons
from ..sheet import Sheet, Still

ICONS = {
    "sword": icons.sword,
    "sword_locked": partial(icons.sword, icons.CURSED),
    "bomb": icons.bomb,
    "spring": icons.spring,
    "fan": icons.fan,
    "key": icons.key,
    "boss_key": icons.boss_key,
    "boomerang": icons.boomerang,
    "ears": icons.ears,
    "leash": icons.leash,
    "fusion": icons.fusion,
}


def _icon(model, cell, scale):
    return sdf.render(icons.resized(model(), scale), (cell, cell), (cell // 2, cell // 2), pitch=0.12)


def _flame(cell, scale):
    w, h = round(32 * scale), round(38 * scale)
    image = fx.blank(cell, cell)
    top, left = (cell - h) // 2, (cell - w) // 2
    image[top : top + h, left : left + w] = fx.flame(w, h, 0.30, base=0.80, fat=0.40, sparks=0)
    return fx.outline(image)


def _icons(name, cell, scale):
    """Os ícones num tamanho: o grande, do menu e do baú, e o dos botões."""
    sheet = Sheet(name, (cell, cell), (cell // 2 // 3 * 3, cell // 2 // 3 * 3), loose=True)
    for clip, model in ICONS.items():
        sheet.clip(clip, [partial(_icon, model, cell, scale)])
    sheet.clip("heart", [lambda: interface.heart_shape((cell, cell), 10.0 * scale)])
    sheet.clip("fire", [lambda: _flame(cell, scale)])
    return sheet.clip("x2", [partial(interface.badge, cell, 2 if scale > 1 else 1)])


def items():
    frames = {
        "ui_panel": interface.panel,
        "ui_well": interface.well,
        "ui_well_empty": partial(interface.well, "empty"),
        "ui_focus": interface.focus,
        "ui_tab": interface.tab,
        "ui_bar": interface.bar,
    }
    for kind in ("normal", "hover", "pressed", "off"):
        frames[f"ui_button_{kind}"] = partial(interface.button, kind)
    hearts = Sheet("hearts", interface.HEART_CELL, (0, 0), loose=True)
    for clip, points in (("empty", 0), ("half", 1), ("full", 2)):
        hearts.clip(clip, [partial(interface.heart, points)])
    pads = Sheet("pads", interface.PAD_CELL, loose=True)
    for kind in ("ready", "empty", "spent"):
        pads.clip(kind, [partial(interface.pad, kind)])
    return [_icons("icons", 66, 1.30), _icons("icons_small", 48, 0.92), hearts, pads] + [Still(n, d) for n, d in frames.items()]
