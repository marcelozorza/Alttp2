"""Ícones e peças da interface."""

from functools import partial

from .. import case, fx, hearts, hud, interface, map_marks, palette, paper, sdf, shoulders
from ..models import icons
from ..models import items as item_models
from ..plates import grid
from ..sheet import Sheet, Still

ICONS = {
    "sword": icons.sword,
    "sword_locked": partial(icons.sword, icons.CURSED),
    "strong_sword": partial(icons.sword, icons.BLUED),
    "fierce_sword": partial(icons.sword, icons.GILDED),
    "bomb": icons.bomb,
    "strong_bomb": partial(icons.bomb, item_models.STRONG_IRON),
    "spring": icons.spring,
    "fan": icons.fan,
    "key": icons.key,
    "boss_key": icons.boss_key,
    "frisbee": icons.frisbee,
    "ears": icons.ears,
    "strong_ears": icons.strong_ears,
    "bazooka": icons.bazooka,
    "leash": icons.leash,
    "chest": icons.chest,
    "clock": icons.clock,
    "hourglass": icons.hourglass,
}


# Os que o L e o R podem levar, além da chama.
CARRIED = ("bomb", "strong_bomb", "bazooka", "spring", "fan", "frisbee", "ears", "strong_ears", "leash")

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


# O fogo do x3 é mais quente que o das outras chamas: tem o miolo branco.
FIERCE = ((0.0, 0.17, 0.35, 0.53, 0.70, 0.90), (1, 2, 3, 4, 5, palette.WHITE))


def _fierce_flame(cell, scale):
    """O Fogo x3: três línguas, a do meio na frente e uma mais baixa de cada lado, que se abrem
    para fora."""
    image, floor = fx.blank(cell, cell), round(cell / 2 + 15.4 * scale)
    for size, away, t, seed in ((0.66, -1, 0.55, 0.6), (0.66, 1, 0.05, 1.7), (1.0, 0, 0.30, 0.0)):
        w, h = round(24.6 * scale * size), round(40.6 * scale * size)
        tongue = fx.flame(w, h, t, seed=seed, fat=0.42, lean=0.24 * away, sparks=0, heat=FIERCE)
        left, top = round(cell / 2 + 10.4 * scale * away - tongue.shape[1] / 2), floor - h
        spot = image[top:floor, max(0, left) : left + tongue.shape[1]]
        spot[:] = fx.over(spot, tongue[:, max(0, -left) :][:, : spot.shape[1]])
    return fx.rim(fx.outline(image), RIM)


def _icons(name, cell, scale, only=ICONS):
    """Os ícones num tamanho: o grande, do menu e do baú, o dos botões do losango e dos
    resultados, e o do L e do R, que só tem os itens que vão nos botões (only)."""
    sheet = Sheet(name, (cell, cell), (cell // 2 // 3 * 3, cell // 2 // 3 * 3), loose=True)
    for clip in only:
        sheet.clip(clip, [partial(_icon, ICONS[clip], cell, scale)])
    if only is ICONS:
        sheet.clip("heart", [lambda: fx.rim(hearts.shape(grid(cell, cell), 6.9 * scale), RIM)])
    sheet.clip("fire", [lambda: _flame(cell, scale)]).clip("fierce_fire", [lambda: _fierce_flame(cell, scale)])
    for seal in ("x2", "x3"):
        sheet.clip(seal, [partial(interface.badge, seal, cell, 2 if scale > 1 else 1)])
    return sheet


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
        "ui_bar": hud.bar,
        "ui_slot": hud.slot,
        "ui_pointer": interface.pointer,
        "ui_paw": partial(interface.pointer, interface.PAW),
        "ui_paw_big": interface.big_paw,
        "ui_case": partial(case.case, True),
        "ui_case_empty": partial(case.case, False),
        "ui_tag": case.tag,
        "ui_tag_l": partial(shoulders.tag, "l"),
        "ui_tag_r": partial(shoulders.tag, "r"),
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
    upper = Sheet("shoulders", shoulders.CELL, loose=True)
    for side in shoulders.SIDES:
        for kind in ("ready", "held", "spent", "empty"):
            upper.clip(f"{side}_{kind}", [partial(shoulders.shoulder, side, kind)])
    charges = Sheet("charges", (hud.CHARGE, hud.CHARGE), (0, 0), loose=True)
    for kind in ("full", "fresh", "spent"):
        charges.clip(kind, [partial(hud.charge, kind)])
    hint = Sheet("select_tab", hud.HINT, (0, 0), loose=True)
    hint.clip("pulse", [partial(hud.hint, glow) for glow in (0.0, 0.0, 0.4, 0.75, 1.0, 0.75, 0.4)], 9)
    marks = Sheet("map_marks", map_marks.SIZE, (12, 12), loose=True)
    for clip, draw in map_marks.draws().items():
        marks.clip(clip, [draw])
    icon_sheets = [_icons("icons", 60, 1.14), _icons("icons_small", 48, 0.92), _icons("icons_tiny", 36, 0.66, CARRIED)]
    sheets = [_hearts(), pads, upper, charges, hint, marks]
    return icon_sheets + sheets + [Still(name, draw) for name, draw in frames.items()]
