"""Mapa do mundo de chegada e onde fica cada objeto.

São 40 por 26 casas: duas telas de largura. O planalto ao norte tem as
entradas na linha de árvores, a praça, o lago e a torre. O barranco tem a
escada, a cachoeira e a mina cavada nele. A baixada tem o rio com a ponte, o
início, a colina da dungeon de teste, o canil e o moinho.

Legenda: "#" mata, "^" barranco, "~" água, "o" objeto que barra, "." grama, ","
caminho, ponte e escada, os algarismos as entradas (duas casas cada) e "@" o
início.

Do barranco se desce em qualquer casa, e com a mola forte se sobe. Onde não há chão
para cair, na cachoeira, pedras e moitas fecham a beira de cima.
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
    "##.....~~~~~.......,,..............oo.##",
    "##....~~~~~~~oo....,,.o...o..oo..o.66.##",
    "##.....~~~~~.......,,........oooo..,,,##",
    "##^^^^^^^^^^^^^^^^^,,^^^^^^^^^^^^^^^^^##",
    "##^^^^^^^^^^^^^^^^^,,^^^^^^^^^^^^^^^^^##",
    "##.....o77o........,,........~~~~.....##",
    "##......,,,....o...,,...o..~~~~~.....###",
    "###oo...,,,........,,..~~~~~~~~....oo###",
    "##............~~~~~,,~~~~~~~~~........##",
    "##.......~~~~~~~~~~,,~~~~~..........o###",
    "##....~~~~~~~~~~~~~,,.......ooooo....###",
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
FALL = (29, 33)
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
    ("rock_b", 29.45, 10.8),
    ("bush_a", 30.45, 10.85),
    ("rock_a", 31.45, 10.8),
    ("bush_b", 32.45, 10.85),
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
# Canteiros: as flores, da que domina à mais rara, o meio e os raios em casas e
# quantas plantas.
BEDS = [
    (("lavender", "daisy"), 4.3, 9.1, 1.5, 1.0, 13),
    (("daisy", "buttercup"), 16.6, 9.0, 1.9, 0.9, 18),
    (("cornflower", "daisy"), 24.5, 10.0, 1.2, 0.6, 9),
    (("poppy", "daisy", "buttercup"), 28.2, 9.0, 1.4, 0.8, 14),
    (("lavender",), 32.2, 10.2, 1.1, 0.5, 9),
    (("tulip", "daisy"), 10.8, 5.0, 1.3, 0.7, 9),
    (("cornflower", "buttercup"), 20.0, 5.0, 1.6, 0.7, 12),
    (("buttercup",), 3.0, 4.7, 0.8, 0.7, 6),
    (("tulip",), 29.6, 5.0, 1.0, 0.5, 6),
    (("poppy", "buttercup"), 15.0, 14.1, 2.3, 1.0, 24),
    (("daisy", "cornflower"), 12.4, 15.5, 1.5, 0.7, 11),
    (("lavender", "cornflower"), 4.2, 14.4, 1.3, 0.9, 13),
    (("daisy", "tulip"), 25.6, 14.0, 1.9, 0.7, 15),
    (("tulip", "buttercup"), 35.0, 14.5, 1.3, 0.9, 13),
    (("cornflower", "daisy"), 24.2, 18.8, 1.3, 1.0, 14),
    (("poppy",), 22.6, 21.2, 1.0, 0.8, 9),
    (("daisy", "lavender"), 12.8, 21.8, 1.3, 1.0, 14),
    (("buttercup", "daisy"), 17.6, 19.8, 1.0, 0.7, 9),
    (("tulip", "daisy"), 7.4, 22.4, 1.0, 0.8, 8),
    (("poppy", "daisy"), 30.4, 22.0, 1.4, 0.5, 8),
]
# Campos de capim alto: o meio e os raios em casas e quantas moitas.
FIELDS = [
    (17.4, 14.4, 1.8, 1.2, 26),
    (12.0, 14.0, 1.3, 0.9, 14),
    (5.0, 16.6, 1.9, 0.9, 20),
    (6.0, 10.5, 2.2, 0.5, 12),
    (18.0, 10.2, 1.2, 0.6, 9),
    (30.6, 8.7, 1.7, 0.7, 14),
    (34.2, 9.0, 0.9, 1.0, 9),
    (22.8, 14.0, 1.3, 1.0, 15),
    (36.2, 16.2, 1.4, 1.0, 13),
    (11.0, 20.0, 1.6, 0.8, 14),
    (24.8, 20.8, 1.3, 1.0, 16),
    (15.0, 19.6, 1.2, 0.6, 9),
    (12.4, 4.6, 1.0, 0.7, 7),
    (22.6, 4.9, 0.9, 0.6, 6),
    (4.0, 23.4, 1.4, 0.5, 7),
    (32.4, 14.8, 0.8, 1.0, 8),
]
# Trilhas de terra pisada, da estrada até as entradas que ficam longe dela: os pontos
# por onde cada uma passa, em casas.
TRAILS = [
    [(19.6, 14.0), (17.4, 13.8), (15.2, 13.7), (13.0, 14.2), (11.2, 14.8), (9.8, 14.9)],
    [(29.6, 22.9), (31.2, 23.3), (32.9, 23.1), (35.0, 23.4)],
    [(32.6, 7.6), (32.2, 9.0), (32.9, 10.3), (34.6, 10.5), (36.0, 10.5)],
]
# Terreno de cada entrada: rampa e elipse em casas (x, y, raio x, raio y).
SNOW = [(34.0, 3.6, 5.2, 2.6), (36.6, 5.4, 2.4, 2.2), (31.4, 3.2, 2.2, 1.6)]
ASH = [(25.0, 3.6, 3.6, 2.0), (22.4, 4.4, 1.6, 0.9), (27.4, 4.6, 1.5, 0.9)]
SAND = [(15.0, 3.8, 3.4, 1.9), (12.4, 4.8, 1.8, 1.2), (17.4, 5.4, 1.6, 1.0)]
# O ar de cada terreno (world/air.gd): neve, brasas e a poeira que o vento leva,
# nas ruínas e no trigal do moinho.
WEATHER = {"ice": SNOW, "keep": ASH, "windmill": [*SAND, (32.5, 20.4, 5.4, 3.4)]}

# Bandos de passarinhos: a plumagem, a coluna e a linha do meio do bando, em
# casas, e quantos são. O chão em volta tem de estar livre.
FLOCKS = [
    ("sparrow", 25.0, 22.7, 4),
    ("robin", 15.1, 21.8, 3),
    ("sparrow", 14.4, 6.9, 4),
    ("robin", 13.2, 8.6, 3),
    ("sparrow", 9.4, 15.0, 3),
    ("bluebird", 27.6, 10.5, 3),
    ("bluebird", 31.2, 18.1, 3),
    ("snowbird", 30.5, 4.6, 3),
]
# Os bichos do chão, em casas: quem é, a porta da casa, no pé do barranco ou na água, e
# os lugares em que ele para. O caminho de cada um deles até a porta tem de ser livre.
CRITTERS = [
    ("rabbit_brown", (17.0, 13.05), [(15.9, 13.6), (17.6, 13.8), (18.3, 14.4), (17.0, 14.7), (16.6, 13.9)]),
    ("rabbit_gray", (23.4, 13.05), [(22.2, 13.7), (22.8, 14.4), (24.7, 13.6), (25.7, 13.9), (21.8, 14.5)]),
    ("rabbit_white", (35.2, 12.95), [(34.1, 13.7), (35.6, 13.8), (36.3, 13.6), (34.8, 14.5), (35.9, 14.6)]),
    ("frog_brown", (15.4, 18.78), [(14.4, 19.6), (15.5, 19.9), (16.6, 19.5), (15.9, 20.3)]),
    ("frog_brown", (11.6, 8.75), [(12.7, 8.5), (13.6, 8.3), (12.9, 7.7)]),
]
# Os peixes, em casas: quem são, de onde a onde nadam, a meia largura da água e quantos.
# O chão esconde o que passa por baixo da ponte, das folhas e da margem.
SHOALS = [
    ("koi", (6.5, 9.6), (12.4, 9.6), 1.3, 6),
    ("silver", (3.6, 20.5), (22.5, 16.9), 0.95, 9),
    ("silver", (16.0, 17.8), (31.2, 15.2), 0.9, 7),
]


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
