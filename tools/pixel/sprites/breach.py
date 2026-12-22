"""Paredes que uma explosão abre: por tema, a rachada, o que sobra dela, os
pedaços que voam e a poeira. As tábuas e o ferro servem a todos os temas."""

from functools import partial

from .. import blocks, breach, themes
from ..sheet import Sheet

# Tamanhos em casas, e se a passagem corre de leste a oeste.
SIZES = [(1, 1, False), (2, 1, False), (1, 1, True), (1, 2, True)]
TURNS = 8
PUFFS = 9
# Tamanho dos pedaços de cada sequência, uma volta inteira para cada um.
PIECES = {"big": (9.5, 8.6, 9.0), "mid": (6.4, 5.4, 5.8), "small": (3.6, 3.0, 3.3, 2.6)}


def _name(w, h, sideways):
    """Como o jogo pede o tamanho: side_ na passagem lateral."""
    return f"{'side_' if sideways else ''}{w}x{h}"


def _pieces(sheet, shapes, ramp, scale=1.0, seed=1):
    """Pedaços que giram: em cada sequência, os formatos um depois do outro.
    shapes se repete para dar conta de todos."""
    for clip, sizes in PIECES.items():
        draws = []
        for i, size in enumerate(sizes):
            shape = shapes[i % len(shapes)]
            draws += [partial(breach.piece, shape, ramp, size * scale, seed + i, turn / TURNS) for turn in range(TURNS)]
        sheet.clip(clip, draws, ticks=1)
    return sheet


def _dust(sheet, ramp):
    for i in range(2):
        draws = [partial(breach.dust, ramp, 5 + i * 8, step / (PUFFS - 1)) for step in range(PUFFS)]
        sheet.clip(f"dust_{i}", draws, ticks=5, loop=False)
    return sheet


def _theme(name):
    spec = themes.THEMES[name]
    sheet = Sheet(f"breach_{name}", breach.CELL, breach.FOOT, loose=True)
    for size in SIZES:
        sheet.clip(_name(*size), [partial(breach.cracked, name, *size)])
        sheet.clip("rest_" + _name(*size), [partial(breach.rest, name, *size)])
    shapes = {"bricks": ("bricks", "rock"), "rock": ("rock",), "planks": ("planks",)}[spec["face"]]
    _pieces(sheet, shapes, spec["w"], 1.25 if shapes == ("planks",) else 1.0)
    return _dust(sheet, spec["w"])


def _boards():
    sheet = Sheet("boards", breach.CELL, breach.FOOT, loose=True)
    for w, h, sideways in SIZES:
        sheet.clip(_name(w, h, sideways), [partial(breach.boards, w, h)])
    return _pieces(sheet, ("board", "planks"), "wood", 1.3, 21)


def _iron():
    sheet = Sheet("iron_wall", breach.CELL, breach.FOOT, loose=True)
    for w, h, sideways in SIZES:
        sheet.clip(_name(w, h, sideways), [lambda w=w, h=h: breach.seated(blocks.iron(w, h))])
        sheet.clip("rest_" + _name(w, h, sideways), [partial(breach.scrap, w, h, sideways)])
    _pieces(sheet, ("plate",), "iron", 1.15, 31)
    return _dust(sheet, "iron")


def items():
    return [*(_theme(name) for name in themes.THEMES), _boards(), _iron()]
