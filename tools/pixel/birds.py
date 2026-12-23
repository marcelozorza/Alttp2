"""Os passarinhos (world/wildlife/bird.gd), pixel a pixel, porque são
pequenos demais para o traçado em volume.

Todos olham para a direita. Cada letra é uma parte do corpo, e a plumagem diz a
cor de cada uma.
"""

from . import fx, palette
from .ground import over

SIZE = (30, 30)
# Onde os pés tocam o chão.
FOOT = (15, 24)

# Costas, asa, ponta da asa, cabeça, rosto, peito, barriga, bico e perna, pelo
# nome da rampa e o tom.
PLUMAGES = {
    "sparrow": dict(b="tan 2", a="tan 1", p="brown 1", c="brown 3", r="bone 3", v="bone 3", l="bone 4", o="orange 2", g="brown 2"),
    "robin": dict(b="slate 3", a="slate 2", p="slate 1", c="slate 3", r="orange 3", v="orange 3", l="bone 4", o="gold 3", g="brown 2"),
    "snowbird": dict(b="slate 4", a="slate 3", p="slate 1", c="bone 5", r="bone 5", v="bone 5", l="bone 4", o="orange 3", g="slate 2"),
    "dove": dict(b="bone 5", a="slate 5", p="slate 4", c="bone 5", r="bone 5", v="bone 5", l="bone 4", o="pink 3", g="pink 3"),
    "raven": dict(b="slate 3", a="slate 1", p="coat 0", c="slate 3", r="slate 4", v="slate 2", l="slate 1", o="gold 3", g="gold 2"),
    "bluebird": dict(b="blue 3", a="blue 2", p="blue 1", c="blue 3", r="bone 4", v="orange 4", l="bone 5", o="slate 1", g="slate 2"),
}
EYE = dict(e="coat 0")

STAND = [
    "......cccc...",
    ".....cccccc..",
    ".....cccecr..",
    ".....ccrrrooo",
    "....bbrvvvr..",
    "...bbbvvvvv..",
    "..baaabvvvvl.",
    ".baaaaabvvll.",
    "ppaaaaabvlll.",
    "pppaaaablll..",
    "pp..aabbll...",
    ".....g..g....",
    ".....g..g....",
]
LOOK = [
    ".....cccc....",
    "....cccccc...",
    "....rcecccc..",
    "..ooorrrccb..",
    "....rrrvvbb..",
    "...bbbvvvvv..",
    "..baaabvvvvl.",
    ".baaaaabvvll.",
    "ppaaaaabvlll.",
    "pppaaaablll..",
    "pp..aabbll...",
    ".....g..g....",
    ".....g..g....",
]
STOOP = [
    ".............",
    ".............",
    "pp...........",
    "pppp.bbb.....",
    ".pppaaabbb...",
    "..paaaaabbcc.",
    "...aaaaabcccc",
    "...baaabccccer",
    "....bbbvvccrrr",
    "....llvvvvrr.o",
    ".....lllvv...o",
    ".....g..g....",
    ".....g..g....",
]
PECK = [
    ".............",
    "pp...........",
    "pppp.........",
    ".ppppbbb.....",
    "..paaaabbb...",
    "...aaaaabbb..",
    "...aaaaabbcc.",
    "...baaabbcccc",
    "....bbbvvccccc",
    "....llvvvvrcec",
    ".....lllvvrrr.",
    ".....g..g..oo.",
    ".....g..g..o..",
]
HOP = [
    "......cccc...",
    ".....cccccc..",
    ".....cccecr..",
    ".....ccrrrooo",
    "....bbrvvvr..",
    "p..bbbvvvvv..",
    "ppbaaabvvvvl.",
    "ppaaaaabvvll.",
    ".paaaaabvlll.",
    "..paaaablll..",
    "....aabbll...",
    "....gg.gg....",
    ".............",
]
UP = [
    "....pp............",
    "....pppa..........",
    ".....ppaa.........",
    ".....ppaaa........",
    "......paaaa.......",
    "......paaaab.ccc..",
    "pp.....aaabbccccc.",
    "pppp..bbbbbbccecr.",
    ".pppbbbbbbbbcrrrooo",
    "...pbbbbbbvvvvr...",
    "......lllvvvvv....",
    "........llll......",
    "..................",
    "..................",
    "..................",
]
LEVEL = [
    "..................",
    "..................",
    "..................",
    "..................",
    "..................",
    ".............ccc..",
    "pp.pppppaaabccccc.",
    "pppppaaaaaabccecr.",
    ".pppbpaaaabbcrrrooo",
    "...pbbbbbbvvvvr...",
    "......lllvvvvv....",
    "........llll......",
    "..................",
    "..................",
    "..................",
]
DOWN = [
    "..................",
    "..................",
    "..................",
    "..................",
    "..................",
    ".............ccc..",
    "pp......bbbbccccc.",
    "pppp..bbbbbbccecr.",
    ".pppbbbaaaabcrrrooo",
    "...pbbpaaaavvvr...",
    "......paaavvvv....",
    ".....ppaaallll....",
    ".....ppaa.........",
    "....ppp...........",
    "....pp............",
]


def _drawn(rows, plumage):
    colors = {}
    for letter, name in (plumage | EYE).items():
        ramp, tone = name.split()
        colors[letter] = palette.RAMPS[ramp][int(tone)]
    at = (FOOT[0] - len(rows[0]) // 2, FOOT[1] - len(rows))
    body = fx.dots(fx.blank(*SIZE), [row.replace("g", ".") for row in rows], colors, *at)
    # As pernas são finas demais para levar contorno.
    legs = fx.dots(fx.blank(*SIZE), ["".join(c if c == "g" else "." for c in row) for row in rows], colors, *at)
    return over(fx.outline(body), legs)


def frames(kind, poses):
    return [lambda rows=rows: _drawn(rows, PLUMAGES[kind]) for rows in poses]


# As sequências: as poses, os ticks de cada uma e se repete.
CLIPS = {
    "stand": ([STAND], 6, True),
    "look": ([LOOK], 6, True),
    "peck": ([STOOP, PECK, STOOP, STAND], 5, True),
    "hop": ([HOP], 6, True),
    "fly": ([UP, LEVEL, DOWN, LEVEL], 3, True),
}
