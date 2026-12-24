"""Bloqueios que se desfazem. As paredes que uma explosão abre têm, por tema, a
rachada, o que sobra dela, os pedaços que voam e a poeira. Os pedaços e a poeira
do piso, que os chefes arrancam e as portas levantam, também são de cada tema. As
tábuas, o ferro e o gelo derretido servem a todos."""

from functools import partial

from .. import blocks, breach, themes, water
from ..sheet import Sheet

# Tamanhos em casas, e se a passagem corre de leste a oeste.
SIZES = [(1, 1, False), (2, 1, False), (1, 1, True), (1, 2, True)]
TURNS = 8
PUFFS = 9
LOW_PUFFS = 8
# Quadros da poça, de cheia a quase seca, e do respingo.
FILLS = 12
SPLASHES = 5
# Tamanho dos pedaços de cada sequência, uma volta inteira para cada um.
PIECES = {"big": (9.5, 8.6, 9.0), "mid": (6.4, 5.4, 5.8), "small": (3.6, 3.0, 3.3, 2.6)}


def _name(w, h, sideways):
    """Como o jogo pede o tamanho: side_ na passagem lateral."""
    return f"{'side_' if sideways else ''}{w}x{h}"


def _pieces(sheet, shapes, ramp, scale=1.0, seed=1, clips=tuple(PIECES)):
    """Pedaços que giram: em cada sequência, os formatos um depois do outro.
    shapes se repete para dar conta de todos."""
    for clip in clips:
        sizes = PIECES[clip]
        draws = []
        for i, size in enumerate(sizes):
            shape = shapes[i % len(shapes)]
            draws += [partial(breach.piece, shape, ramp, size * scale, seed + i, turn / TURNS) for turn in range(TURNS)]
        sheet.clip(clip, draws, ticks=1)
    return sheet


def _dust(sheet, ramp, name="dust"):
    for i in range(2):
        draws = [partial(breach.dust, ramp, 5 + i * 8, step / (PUFFS - 1)) for step in range(PUFFS)]
        sheet.clip(f"{name}_{i}", draws, ticks=5, loop=False)
    return sheet


def _broken(sheet, name, ramp, **options):
    """Os pedaços e a poeira de um tema, na rampa da parede ou do piso."""
    face = themes.THEMES[name]["face"]
    shapes = {"bricks": ("bricks", "rock"), "rock": ("rock",), "planks": ("planks",)}[face]
    return _dust(_pieces(sheet, shapes, ramp, 1.25 if face == "planks" else 1.0, **options), ramp)


def _theme(name):
    sheet = Sheet(f"breach_{name}", breach.CELL, breach.FOOT, loose=True)
    for size in SIZES:
        sheet.clip(_name(*size), [partial(breach.cracked, name, *size)])
        sheet.clip("rest_" + _name(*size), [partial(breach.rest, name, *size)])
    return _broken(sheet, name, themes.THEMES[name]["w"])


def _rubble(name):
    ramp = themes.THEMES[name]["f"]
    sheet = Sheet(f"rubble_{name}", breach.CELL, breach.FOOT, loose=True)
    _broken(sheet, name, ramp, seed=11, clips=("mid", "small"))
    draws = [partial(breach.low_dust, ramp, step / (LOW_PUFFS - 1)) for step in range(LOW_PUFFS)]
    return sheet.clip("low", draws, ticks=3, loop=False)


def _boards():
    sheet = Sheet("boards", breach.CELL, breach.FOOT, loose=True)
    for w, h, sideways in SIZES:
        sheet.clip(_name(w, h, sideways), [partial(breach.boards, w, h, sideways)])
    return _pieces(sheet, ("board", "planks"), "wood", 1.3, 21)


def _iron():
    sheet = Sheet("iron_wall", breach.CELL, breach.FOOT, loose=True)
    for w, h, sideways in SIZES:
        sheet.clip(_name(w, h, sideways), [lambda w=w, h=h: breach.seated(blocks.iron(w, h))])
        sheet.clip("rest_" + _name(w, h, sideways), [partial(breach.scrap, w, h, sideways)])
    _pieces(sheet, ("plate",), "iron", 1.15, 31)
    return _dust(sheet, "iron")


def _melt():
    """Gelo derretido: a poça que seca, as gotas, o respingo e o vapor."""
    sheet = Sheet("melt", breach.CELL, breach.FOOT, loose=True)
    for w, h in ((1, 1), (2, 1), (1, 2), (2, 2)):
        fills = [1 - i / FILLS for i in range(FILLS)]
        sheet.clip(f"{w}x{h}", [lambda w=w, h=h, fill=fill: breach.seated(water.puddle(w, h, fill)) for fill in fills])
    sheet.clip("drop", [lambda size=size: breach.centered(water.drop(size)) for size in (3.0, 2.2, 1.6)])
    sheet.clip("splash", [lambda t=i / (SPLASHES - 1): breach.centered(water.splash(t)) for i in range(SPLASHES)], ticks=3, loop=False)
    return _dust(sheet, "ice", "steam")


def items():
    broken = [make(name) for make in (_theme, _rubble) for name in themes.THEMES]
    return [*broken, _boards(), _iron(), _melt()]
