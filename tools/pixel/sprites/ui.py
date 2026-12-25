"""Ícones e peças da interface."""

from functools import partial

from .. import case, fx, hearts, hud, interface, map_marks, palette, paper, sdf
from ..models import icons
from ..models import items as item_models
from ..plates import grid
from ..sheet import Sheet, Still

ICONS = {
    "sword": icons.sword,
    "sword_locked": partial(icons.sword, icons.CURSED),
    "bomb": icons.bomb,
    "strong_bomb": partial(icons.bomb, item_models.STRONG_IRON),
    "spring": icons.spring,
    "fan": icons.fan,
    "key": icons.key,
    "boss_key": icons.boss_key,
    "boomerang": icons.boomerang,
    "ears": icons.ears,
    "leash": icons.leash,
    "fusion": icons.fusion,
    "chest": icons.chest,
    "clock": icons.clock,
    "hourglass": icons.hourglass,
}


# Filete claro por fora do contorno escuro. Sem ele, a bomba some no botão.
RIM = palette.RAMPS["steel"][4]


def _icon(model, cell, scale):
    image = sdf.render(icons.resized(model(), scale), (cell, cell), (cell // 2, cell // 2), pitch=0.12)
    return fx.rim(image, RIM)


def _flame(cell, scale):
    w, h = round(29 * scale), round(35 * scale)
    image = fx.blank(cell, cell)
    top, left = (cell - h) // 2, (cell - w) // 2
    image[top : top + h, left : left + w] = fx.flame(w, h, 0.30, base=0.80, fat=0.40, sparks=0)
    return fx.rim(fx.outline(image), RIM)


def _icons(name, cell, scale):
    """Os ícones num tamanho: o grande, do menu e do baú, e o dos botões e dos
    resultados."""
    sheet = Sheet(name, (cell, cell), (cell // 2 // 3 * 3, cell // 2 // 3 * 3), loose=True)
    for clip, model in ICONS.items():
        sheet.clip(clip, [partial(_icon, model, cell, scale)])
    sheet.clip("heart", [lambda: fx.rim(hearts.shape(grid(cell, cell), 6.9 * scale), RIM)])
    sheet.clip("fire", [lambda: _flame(cell, scale)])
    return sheet.clip("x2", [partial(interface.badge, cell, 2 if scale > 1 else 1)])


def _hearts():
    """Os corações da barra. crack e fill passam por cima do coração que mudou."""
    sheet = Sheet("hearts", hearts.CELL, hearts.CORNER, loose=True)
    for clip, points in (("empty", 0), ("half", 1), ("full", 2)):
        sheet.clip(clip, [partial(hearts.heart, points)])
    for clip, points in (("half_beat", 1), ("full_beat", 2)):
        sheet.clip(clip, [partial(hearts.heart, points, r) for r in hearts.BEATS], 4, loop=False)
    return sheet.run("crack", hearts.crack, 6, 3, loop=False).run("fill", hearts.fill, 8, 3, loop=False)


def items():
    frames = {
        "ui_panel": interface.panel,
        "ui_well": interface.well,
        "ui_focus": interface.focus,
        "ui_choice": interface.choice,
        "ui_cell_lit": partial(interface.lit_cell, True),
        "ui_cell_lit_empty": partial(interface.lit_cell, False),
        "ui_tab": hud.tab,
        "ui_bar": hud.bar,
        "ui_slot": hud.slot,
        "ui_pointer": interface.pointer,
        "ui_paw": partial(interface.pointer, interface.PAW),
        "ui_paw_big": interface.big_paw,
        "ui_case": partial(case.case, True),
        "ui_case_empty": partial(case.case, False),
        "ui_tag": case.tag,
        "map_paper": paper.parchment,
        "minimap_paper": hud.paper,
        "minimap_paper_dark": partial(hud.paper, "clay"),
    }
    for kind in ("normal", "pressed", "off"):
        frames[f"ui_button_{kind}"] = partial(interface.button, kind)
    pads = Sheet("pads", interface.PAD_CELL, loose=True)
    for kind in ("ready", "held", "spent"):
        pads.clip(kind, [partial(interface.pad, kind)])
    pads.clip("empty", [hud.empty_pad])
    charges = Sheet("charges", (hud.CHARGE, hud.CHARGE), (0, 0), loose=True)
    for kind in ("full", "fresh", "spent"):
        charges.clip(kind, [partial(hud.charge, kind)])
    hint = Sheet("select_tab", hud.HINT, (0, 0), loose=True)
    hint.clip("pulse", [partial(hud.hint, glow) for glow in (0.0, 0.0, 0.4, 0.75, 1.0, 0.75, 0.4)], 9)
    marks = Sheet("map_marks", map_marks.SIZE, (12, 12), loose=True)
    for clip, draw in map_marks.draws().items():
        marks.clip(clip, [draw])
    sheets = [_icons("icons", 60, 1.14), _icons("icons_small", 48, 0.92), _hearts(), pads, charges, hint, marks]
    return sheets + [Still(name, draw) for name, draw in frames.items()]
