"""Sinais do mapa da dungeon: baús, cadeado, caveira, rachadura, saída, o guizo que troca as
barreiras, na cor em que está, o número de cada escada entre andares, a argola que diz onde o
Giorgino estaria nos outros andares e a cabeça dele. São pequenos, em cima de casas de uns 6
pixels, e por isso cada um é desenhado ponto a ponto."""

from . import fx, palette

SIZE = (24, 24)

# Cada letra é uma cor. O ponto é vazio. O y é o creme da argola.
COLORS = {
    "k": palette.INK,
    "w": palette.RAMPS["bone"][5],
    "v": palette.RAMPS["bone"][3],
    "y": palette.RAMPS["gold"][5],
    "g": palette.RAMPS["gold"][3],
    "b": palette.RAMPS["gold"][2],
    "d": palette.RAMPS["gold"][1],
    "a": palette.RAMPS["gold"][0],
    "r": palette.RAMPS["red"][3],
    "o": palette.RAMPS["orange"][3],
    "p": palette.RAMPS["pink"][3],
    "c": palette.RAMPS["coat"][2],
    "m": palette.RAMPS["coat"][4],
    "n": palette.RAMPS["coat"][5],
    "f": palette.RAMPS["fur"][5],
    "e": palette.RAMPS["fur"][3],
}

MARKS = {
    "chest": [
        ".yyyyyyyyy.",
        "ygggggggggb",
        "ggggggggggb",
        "kkkkwwwkkkk",
        "gbbbwkwbbbd",
        "gbbbbwbbbbd",
        "gbbbbbbbbbd",
        ".ddddddddd.",
    ],
    "open_chest": [
        ".ddddddddd.",
        "dkkkkkkkkka",
        "dkkkkkkkkka",
        "ddddddddddd",
        "daaaakaaaaa",
        "daaaaaaaaaa",
        "daaaaaaaaaa",
        ".aaaaaaaaa.",
    ],
    "skull": [
        "....wwwwwww....",
        "..wwwwwwwwwww..",
        ".wwwwwwwwwwwwv.",
        ".wwwwwwwwwwwwv.",
        "wwwwwwwwwwwwwwv",
        "wwkkkwwwwwkkkwv",
        "wkkkkkwwwkkkkkv",
        "wkkrkkwwwkkrkkv",
        "wwkkkwwkwwkkkvv",
        ".wwwwwkkkwwwwv.",
        "..vwwwwwwwwwv..",
        "...wkwwkwwkv...",
        "...wkwwkwwkv...",
        "....vvvvvvv....",
    ],
    "exit": [
        "..ggggg..",
        ".gyyyyyg.",
        "gyywwwyyg",
        "gywwwwwyg",
        "gywwwwwyg",
        "gywwwwwyg",
        "gywwwwwyg",
        "bbbbbbbbb",
    ],
    "echo": [
        "..yyyyy..",
        ".yyyyyyy.",
        "yyy...yyy",
        "yy.....yy",
        "yy.....yy",
        "yy.....yy",
        "yyy...yyy",
        ".yyyyyyy.",
        "..yyyyy..",
    ],
    "hero": [
        "..........cc...",
        ".........cmc...",
        "..ccc....cmmc..",
        ".cmccc..ccmmc..",
        "cmmcccccffcccc.",
        "cmccccccffccccc",
        "cmc.cccfffccccc",
        ".c..cocfffcoccc",
        "....ckcfffckcc.",
        "....ccfffffccc.",
        ".....fffkfffc..",
        ".....ffkkkff...",
        "......fffff....",
        ".....ppppppp...",
    ],
}
# O guizo, o mesmo das salas (models/jingle.py): a argola e a cinta de latão, a fenda embaixo e,
# nos números, a cor dele, da luz à sombra.
BELL = [
    "...yyg...",
    "...g.g...",
    "..44443..",
    ".4554433.",
    "455544333",
    "455444333",
    "yyyyggggb",
    "333333322",
    "3kkkkkkk2",
    ".3333222.",
    "..22222..",
]
BELLS = {"blue_bell": palette.RAMPS["blue"], "orange_bell": palette.RAMPS["ember"]}
# Estes ficam dentro de um bloqueio, que já tem contorno.
INNER = {
    "lock": [
        ".www.",
        ".w.w.",
        "yyyyy",
        "ggkgg",
        "bbkbb",
    ],
    "crack": [
        "....k....",
        "k..kk....",
        ".kkk..k..",
        "...k.kk.k",
        "...kkk.k.",
        "....k....",
        "....kk...",
    ],
}

# Os algarismos das escadas entre andares, de 1 a 9.
DIGITS = [
    ["..k..", ".kk..", "..k..", "..k..", "..k..", "..k..", ".kkk."],
    [".kkk.", "k...k", "....k", "...k.", "..k..", ".k...", "kkkkk"],
    ["kkkk.", "....k", "....k", ".kkk.", "....k", "....k", "kkkk."],
    ["...k.", "..kk.", ".k.k.", "k..k.", "kkkkk", "...k.", "...k."],
    ["kkkkk", "k....", "kkkk.", "....k", "....k", "k...k", ".kkk."],
    ["..kk.", ".k...", "k....", "kkkk.", "k...k", "k...k", ".kkk."],
    ["kkkkk", "....k", "...k.", "..k..", "..k..", ".k...", ".k..."],
    [".kkk.", "k...k", "k...k", ".kkk.", "k...k", "k...k", ".kkk."],
    [".kkk.", "k...k", "k...k", ".kkkk", "....k", "...k.", ".kk.."],
]


def _plate(digit):
    """Plaquinha clara com um algarismo."""
    middle = ["ww" + row.replace(".", "w") + "wwv" for row in digit]
    return [".wwwwwwww.", *middle, ".vvvvvvvv."]


def _drawn(rows, colors=COLORS):
    return fx.dots(fx.blank(*SIZE), rows, colors, (SIZE[0] - len(rows[0])) // 2, (SIZE[1] - len(rows)) // 2)


def _bell(ramp):
    return fx.outline(_drawn(BELL, COLORS | {str(i): tone for i, tone in enumerate(ramp)}))


def draws():
    """Nome e desenho de cada sinal."""
    marks = MARKS | {f"stairs_{i + 1}": _plate(digit) for i, digit in enumerate(DIGITS)}
    outlined = {name: lambda rows=rows: fx.outline(_drawn(rows)) for name, rows in marks.items()}
    inner = {name: lambda rows=rows: _drawn(rows) for name, rows in INNER.items()}
    bells = {name: lambda ramp=ramp: _bell(ramp) for name, ramp in BELLS.items()}
    # O Giorgino é o mais claro do mapa: tem uma borda branca com um fio preto em volta.
    hero = {"hero": lambda: fx.outline(fx.outline(outlined["hero"](), palette.WHITE))}
    return outlined | inner | hero | bells
