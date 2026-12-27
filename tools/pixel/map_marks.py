"""Sinais do mapa da dungeon: baús, cadeado, caveira, rachadura, saída, o número de
cada escada entre andares, a patinha da sala limpa, a argola que diz onde o Giorgino estaria
nos outros andares e a cabeça dele. São pequenos, em cima de casas de
uns 6 pixels, e por isso cada um é desenhado ponto a ponto."""

from . import fx, palette

SIZE = (24, 24)

# Cada letra é uma cor. O ponto é vazio. O y é o creme da patinha.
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
    "paw": [
        "...y...y...",
        "..yyy.yyy..",
        "..yyy.yyy..",
        "y..y...y..y",
        "yy..yyy..yy",
        "yy.yyyyy.yy",
        "..yyyyyyy..",
        "..yyyyyyy..",
        "..yyy.yyy..",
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
# A patinha do minimapa, em que não cabe o contorno: a sombra dela é só a de baixo. A segunda é
# a da sala atual quando acende, que tem o papel do creme.
TOES = ["..#.#..", "#.#.#.#", "#.....#", "..###..", ".#####.", ".##.##."]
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


def _small_paw(tone, shade=None):
    """A patinha do minimapa num tom, com a sombra um pixel abaixo."""
    image = fx.blank(*SIZE)
    corner = ((SIZE[0] - len(TOES[0])) // 2, (SIZE[1] - len(TOES)) // 2)
    for color, drop in ((shade, 1), (tone, 0)):
        if color:
            image = fx.dots(image, TOES, {"#": color}, corner[0], corner[1] + drop)
    return image


def _drawn(rows):
    return fx.dots(fx.blank(*SIZE), rows, COLORS, (SIZE[0] - len(rows[0])) // 2, (SIZE[1] - len(rows)) // 2)


def draws():
    """Nome e desenho de cada sinal."""
    marks = MARKS | {f"stairs_{i + 1}": _plate(digit) for i, digit in enumerate(DIGITS)}
    outlined = {name: lambda rows=rows: fx.outline(_drawn(rows)) for name, rows in marks.items()}
    inner = {name: lambda rows=rows: _drawn(rows) for name, rows in INNER.items()}
    # O Giorgino é o mais claro do mapa: tem uma borda branca com um fio preto em volta.
    hero = {"hero": lambda: fx.outline(fx.outline(outlined["hero"](), palette.WHITE))}
    paws = {
        "small_paw": lambda: _small_paw(COLORS["y"], palette.RAMPS["gold"][0]),
        "small_paw_lit": lambda: _small_paw(COLORS["a"]),
    }
    return outlined | inner | paws | hero
