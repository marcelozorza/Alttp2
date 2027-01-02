"""Mapa do mundo de chegada e onde fica cada objeto.

São 40 por 26 casas: duas telas de largura. O planalto ao norte tem as
entradas na linha de árvores, a praça, o lago e a torre. O barranco tem a
escada, a cachoeira e a mina cavada nele. A baixada tem o rio com a ponte, o
início, a casa do Giorgino, o moinho e, à beira do lago, a casa de campo do canil.

Legenda: "#" mata, "-" a mata sem troncos, por onde se passa atrás de um prédio, "^"
barranco, "~" água, "o" objeto, "." grama, "," caminho, ponte e escada, os algarismos as
entradas (duas casas cada), "h" a porta da casa do Giorgino (duas casas) e "@" o início.

De um prédio, só a fileira da porta barra. Por trás dele se passa, encoberto pela fachada
(Marcelo, 2026-12-27: "A parte intransponível tem que ser só a base do prédio").

Na água do rio e do lago o Giorgino entra e anda (Marcelo, 2026-12-27), e sai por qualquer
margem. Quem barra é a mureta da ponte e, ao pé da cachoeira, as pedras.

Objeto e mata barram, menos a casa com moita, que o Giorgino atravessa (pedido de Marcelo em
2026-12-26). Por isso o que fecha um caminho nunca é moita.

Do barranco se desce em qualquer casa, e com a mola forte se sobe. Onde não há chão
para cair, na cachoeira, pedras fecham a beira de cima.
"""

T = 48

MAP = [
    "########################################",
    "########################################",
    "########################################",
    "##..----..##-----.##..------..#.----..##",
    "##..#11#....-#33#.....##88##....#22#..##",
    "##..,,,,,...o,,,,o....o.,,......,,,,,.##",
    "###o.,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,..###",
    "###..,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,...##",
    "##.....~~~~~.......,,.................##",
    "##....~~~~~~~oo....,,.o...o..oo....66.##",
    "##.....~~~~~.......,,........oooo..,,,##",
    "##^^^^^^^^^^^^^^^^^,,^^^^^^^^^^^^^^^^^##",
    "##^^^^^^^^^^^^^^^^^,,^^^^^^^^^^^^^^^^^##",
    "##.....o77o........,,........oooo.....##",
    "##......,,,....o...,,...o..~~~~~.....###",
    "###oo...,,,........,,..~~~~~~~~......###",
    "##............~~~~~,,~~~~~~~~~..o44o..##",
    "##.......~~~~~~~~~~,,~~~~~.......,,..###",
    "##....~~~~~~~~~~~~~,,................###",
    "###~~~~~~~~~~......,,....oo.....ooooo###",
    "~~~~~~~~~..........,,...........ooooo###",
    "~~~~~~..........o..,,............oooo###",
    "~~~.......hh.......,,,,,,,,,,,...o55o.##",
    "~#..o.....,,,,,,,,,@,,,,,,,,,,....,,,.##",
    "##...oo###,,,,,,,o,,,.o##....#.o#.#,####",
    "########################################",
]
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
# Casas de relva que barram sem mudar o mapa nem o desenho: as da beira da mata em que as copas
# cobriam o Giorgino inteiro (pedido de Marcelo em 2027-01-01). Ficam fora de MAP porque a
# partida salva no mundo só guarda o ponto enquanto o mapa é o mesmo (progression/save_game.gd).
SHUT = [
    (2, 3),
    (2, 5),
    (37, 5),
    (37, 9),
    (2, 10),
    (37, 10),
    (37, 13),
    (3, 14),
    (4, 14),
    (37, 16),
    (2, 17),
    (2, 18),
    (37, 22),
    (37, 23),
]
CLIFF_ROW = 11
STAIR = (19, 21)
# A porta da casa do Giorgino no mapa.
HOME = "h"
FALL = (29, 33)
BRIDGE_ROWS = (16, 19)

# Enfeites: desenho, coluna e linha do pé, em casas. Os que barram e as moitas ficam sobre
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
    ("rock_b", 29.45, 10.8),
    ("rock_a", 30.45, 10.85),
    ("rock_b", 31.45, 10.8),
    ("rock_a", 32.45, 10.85),
    ("bush_b", 15.5, 14.8),
    ("rock_a", 24.5, 14.8),
    ("oak_a", 4.0, 15.9),
    ("oak_c", 26.0, 19.9),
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
    (("tulip", "buttercup"), 31.3, 18.0, 1.2, 0.5, 12),
    (("lavender", "daisy"), 35.9, 18.2, 1.0, 0.5, 10),
    (("cornflower", "buttercup"), 28.0, 17.7, 1.5, 0.6, 14),
    (("daisy", "poppy"), 28.0, 20.6, 1.4, 0.8, 13),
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
    (36.8, 15.8, 0.6, 1.3, 8),
    (11.0, 20.0, 1.6, 0.8, 14),
    (24.8, 20.8, 1.3, 1.0, 16),
    (15.0, 19.6, 1.2, 0.6, 9),
    (12.4, 4.6, 1.0, 0.7, 7),
    (22.6, 4.9, 0.9, 0.6, 6),
    (4.0, 23.4, 1.4, 0.5, 7),
    (30.8, 16.5, 0.7, 0.5, 6),
    (25.4, 18.4, 1.5, 0.6, 12),
    (30.9, 20.9, 0.8, 0.9, 10),
]
# Trilhas de terra pisada, da estrada até as entradas que ficam longe dela: os pontos
# por onde cada uma passa, em casas.
TRAILS = [
    [(19.6, 14.0), (17.4, 13.8), (15.2, 13.7), (13.0, 14.2), (11.2, 14.8), (9.8, 14.9)],
    [(29.6, 22.9), (31.2, 23.3), (32.9, 23.1), (35.0, 23.4)],
    [(34.0, 17.4), (33.2, 18.2), (31.4, 18.9), (30.0, 19.8), (29.3, 21.1), (28.8, 22.4)],
    [(32.8, 7.6), (32.8, 8.8), (33.5, 9.9), (34.6, 10.5), (36.0, 10.5)],
]
# Terreno de cada entrada: rampa e elipse em casas (x, y, raio x, raio y).
SNOW = [(34.0, 4.5, 5.2, 2.6), (36.6, 6.0, 2.4, 2.2), (31.4, 4.0, 2.2, 1.6)]
ASH = [(25.0, 4.5, 3.6, 2.0), (22.4, 5.3, 1.6, 0.9), (27.4, 5.5, 1.5, 0.9)]
SAND = [(15.0, 4.7, 3.4, 1.9), (12.4, 5.5, 1.8, 1.2), (17.4, 5.9, 1.6, 1.0)]
# O ar de cada terreno (world/air.gd): neve, brasas e a poeira que o vento leva,
# nas ruínas e no trigal do moinho.
WEATHER = {"ice": SNOW, "keep": ASH, "windmill": [*SAND, (34.4, 20.6, 3.8, 2.4)]}

# Bandos de passarinhos: a plumagem, a coluna e a linha do meio do bando, em
# casas, e quantos são. O chão em volta tem de estar livre.
FLOCKS = [
    ("sparrow", 25.0, 22.7, 4),
    ("robin", 15.1, 21.8, 3),
    ("sparrow", 14.4, 6.9, 4),
    ("robin", 13.2, 8.6, 3),
    ("sparrow", 9.4, 15.0, 3),
    ("bluebird", 27.6, 10.5, 3),
    ("bluebird", 27.4, 21.3, 3),
    ("snowbird", 30.2, 5.4, 3),
]
# Os bichos do chão, em casas: quem é, a porta da casa, no pé do barranco ou na água, e
# os lugares em que ele para. O caminho de cada um deles até a porta tem de ser livre.
CRITTERS = [
    ("rabbit_brown", (17.0, 13.05), [(15.9, 13.6), (17.6, 13.8), (18.3, 14.4), (17.0, 14.7), (16.6, 13.9)]),
    ("rabbit_gray", (23.4, 13.05), [(22.2, 13.7), (22.8, 14.4), (24.7, 13.6), (25.7, 13.9), (21.8, 14.5)]),
    ("rabbit_white", (35.2, 12.95), [(34.1, 13.6), (35.6, 13.8), (36.6, 13.6), (36.5, 14.5), (33.5, 13.7)]),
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
    """Casa da esquerda de cada porta, pelo número do capítulo ou por HOME."""
    found = {}
    for y, row in enumerate(MAP):
        for x, c in enumerate(row):
            if (c.isdigit() or c == HOME) and c not in found:
                found[c] = (x, y)
    return {int(c) if c.isdigit() else c: at for c, at in sorted(found.items())}
