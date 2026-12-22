"""Mapa do mundo de chegada e onde fica cada objeto.

São 40 por 26 casas: duas telas de largura. O planalto ao norte tem as
entradas na linha de árvores, a pedra, o lago e a torre. O barranco tem a
escada, a cachoeira e a mina cavada nele. A baixada tem o rio com a ponte, o
início, a colina da dungeon de teste, o canil e o moinho.

Legenda: "#" mata e barranco, "~" água, "o" objeto que barra, "." grama, ","
caminho, ponte e escada, os algarismos as entradas (duas casas cada), "@" o
início e "S" a pedra.
"""

T = 48

MAP = [
    "########################################",
    "########################################",
    "########################################",
    "##..#11#..####33#.##..##88##..#.#22#..##",
    "##...,,,......,,,.......,,.......,,,.###",
    "##..,,,,,...o,,,,o....o.,,......,,,,,.##",
    "###o.,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,oo###",
    "###..,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,oo.##",
    "##.....~~~~~.......,,S.............oo.##",
    "##....~~~~~~~oo....,,.o...o..oo..o.66.##",
    "##.....~~~~~.......,,..............,,,##",
    "###################,,###################",
    "###################,,###################",
    "##.....o77o........,,........~~~~.....##",
    "##......,,,....o...,,...o..~~~~~.....###",
    "###oo...,,,........,,..~~~~~~~~....oo###",
    "##............~~~~~,,~~~~~~~~~........##",
    "##.......~~~~~~~~~~,,~~~~~..........o###",
    "##....~~~~~~~~~~~~~,,.....ooooooo....###",
    "###~~~~~~~~~~......,,.....ooooooooooo###",
    "~~~~~~~~~.oo.......,,.....oo00ooooooo###",
    "~~~~~~....oo....o..,,.......,,...oooo###",
    "~~~.......44.......,,,,,,,,,,,...o55o.##",
    "~#..o.....,,,,,,,,,@,,,,,,,,,,....,,,.##",
    "##...oo###,,,,,,,o,,,.o##....#.o#.#,####",
    "########################################",
]
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
CLIFF_ROW = 11
STAIR = (19, 21)
FALL = (29, 32)
BRIDGE_ROWS = (16, 19)

# Enfeites: desenho, coluna e linha do pé, em casas. Os que barram ficam sobre
# as casas "o" do mapa, e o resto é rasteiro ou fica no meio da mata.
PROPS = [
    ("column", 12.5, 5.85),
    ("column_broken", 17.5, 5.85),
    ("sign", 22.5, 5.8),
    ("bush_a", 3.5, 6.8),
    ("rock_a", 13.45, 9.8),
    ("bush_b", 14.45, 9.85),
    ("bush_flower", 22.5, 9.8),
    ("bush_a", 26.5, 9.8),
    ("oak_b", 30.0, 9.9),
    ("rock_b", 33.5, 9.8),
    ("bush_b", 15.5, 14.8),
    ("rock_a", 24.5, 14.8),
    ("oak_a", 4.0, 15.9),
    ("oak_c", 36.0, 15.9),
    ("rock_b", 36.5, 17.8),
    ("campfire", 16.5, 21.75),
    ("bush_flower", 4.5, 23.8),
    ("fence", 6.0, 24.7),
    ("bush_a", 17.5, 24.8),
    ("sign", 22.5, 24.75),
    ("bush_b", 31.5, 24.8),
    ("lantern_post", 7.5, 13.8),
    ("ore_pile", 10.5, 13.8),
]
# Bosques fora da mata fechada: tipo, área em casas (x, y, largura, altura).
WHEAT = [(32, 19, 1, 1), (33, 19, 4, 3), (36, 22, 1, 1), (33, 22, 1, 1), (32, 20, 1, 1)]
# Terreno de cada entrada: rampa e elipse em casas (x, y, raio x, raio y).
SNOW = [(34.0, 3.6, 5.2, 2.6), (36.6, 5.4, 2.4, 2.2), (31.4, 3.2, 2.2, 1.6)]
ASH = [(25.0, 3.6, 3.6, 2.0), (22.4, 4.4, 1.6, 0.9), (27.4, 4.6, 1.5, 0.9)]
SAND = [(15.0, 3.8, 3.4, 1.9), (12.4, 4.8, 1.8, 1.2), (17.4, 5.4, 1.6, 1.0)]


def cells(characters):
    """Casas do mapa que têm um dos caracteres."""
    import numpy as np

    return np.array([[c in characters for c in row] for row in MAP])


def entrances():
    """Número do capítulo e casa da esquerda de cada entrada."""
    found = {}
    for y, row in enumerate(MAP):
        for x, c in enumerate(row):
            if c.isdigit() and c not in found:
                found[c] = (x, y)
    return {int(c): at for c, at in sorted(found.items())}
