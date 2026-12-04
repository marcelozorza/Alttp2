"""Adornos de chão das dungeons, redesenhados em 2026-12-04 com acabamento
de GBA (folhas do Magnific pedra_a, gelo_b, ruinas_a e ruinas_b).

Nenhum tem colisão: o jogador anda por cima, então são peças baixas.

- Peças junto de parede (contorno de fora de 2 px na tinta, dentro do
  quadro): bones_pile, snow_pile, rubble, grass_tuft e ice_shards. O jogo
  as centra na casa, com a base 4 px acima da base da casa.
- Manchas de 32 por 32 sobre a casa de chão inteira, sem contorno e com
  transparência: frost, moss_patch e floor_crack. Cada uma se
  repete igual em várias casas, então tudo é discreto. As juntas das lajes
  ficam na linha de baixo e na coluna da direita do tile.

Uso, de dentro de tools/art: python3 floor_decor.py
Depois, da raiz: python3 tools/pixel_svg.py
"""

from canvas import Canvas, noise
from thicken import MARK

INK = "#1e181e"

# Osso: rampa creme quente, com a sombra puxando para o marrom.
BONE = {
    "w": "#f9ecc4",
    "m": "#e8c98e",
    "s": "#cfa268",
    "d": "#a26e45",
    "e": "#3b2530",
    "k": INK,
}

# Neve: branco no alto, azul do gelo na sombra.
SNOW = {
    "W": "#ffffff",
    "c": "#cfe0f4",
    "b": "#b4cdec",
    "m": "#9dbbe1",
    "s": "#86a9d6",
    "d": "#7094c6",
    "k": INK,
}

# Pedra solta: rampa fria da pedra, com brilho quase branco.
ROCK = {
    "h": "#bfc0d4",
    "l": "#9a9ab5",
    "m": "#7c7b99",
    "s": "#615e7c",
    "d": "#433f5a",
    "k": INK,
}

# Capim: verdes vivos com a sombra oliva, como as moitas das ruínas.
GRASS = {
    "t": "#dff29a",
    "h": "#a4dc5a",
    "l": "#59b84c",
    "m": "#44a148",
    "g": "#27703f",
    "d": "#1f5a3a",
    "k": INK,
}

# Gelo: lascas claras com a sombra no azul da geleira.
ICE = {
    "W": "#ffffff",
    "c": "#cfe0f4",
    "b": "#9dbbe1",
    "m": "#7094c6",
    "s": "#5a7fb5",
    "d": "#305cba",
    "k": INK,
}


def thick_outline(c):
    """Contorno de fora de 2 px, cantos arredondados."""
    c.outline(INK, diagonal=False)
    c.outline(INK, diagonal=True)


def save(c, name, text):
    c.save(name, text + "\nGerado por tools/art/floor_decor.py.\n" + MARK.lstrip("# "))


def save_overlay(c, name, text):
    c.save(name, text + "\nGerado por tools/art/floor_decor.py.")


# --- Peças junto de parede ---------------------------------------------------


def bones_pile():
    """24 por 12: caveira pequena de frente e um osso comprido deitado ao
    lado, com uma lasca de osso atrás, como os ossos de pedra_a."""
    c = Canvas(24, 12)
    # Lasca de osso atrás do osso comprido.
    c.rows(15, 2, ["wwm", ".ms"], BONE)
    # Osso comprido, deitado, com as cabeças em dois gomos.
    c.rows(
        12,
        4,
        [
            "ww......ww",
            "wwmmmmmwwm",
            "mwwwwwwmms",
            "msssssssss",
            "ss......sd",
        ],
        BONE,
    )
    c.rows(
        2,
        2,
        [
            "..wwwwm..",
            ".wwwwwwmm",
            "wwwwwwwmm",
            "weewweems",
            "weewweems",
            "mwwmemmss",
            ".smmmmss.",
            "..dsdsd..",
        ],
        BONE,
    )
    # Fio de tinta entre a caveira e o osso.
    for y in range(4, 9):
        c.px(11, y, INK)
    thick_outline(c)
    return c


def snow_pile():
    """26 por 18: monte de neve fofo, um calombo grande atrás, um à direita e
    um pequeno na frente, como as pilhas de gelo_b. Branco no alto à
    esquerda, azul na sombra, pé reto e escuro onde assenta no chão."""
    c = Canvas(26, 18)
    c.rows(
        2,
        2,
        [
            ".....WWcc.............",
            "...WWWWWccb...........",
            "..WWWWWWcccb..........",
            ".WWWWWWcccbbm.........",
            ".WWWWWccccbbms..WWc...",
            ".cWWccccbbbbmsWWWWccb.",
            "WWWcccbbbbbmsWWWWcccbm",
            "WWWWWcbbmmmsWWWccccbbm",
            "WWWWWccbbmsscWcccbbbbm",
            "cWWWcccbbmsscccccbbbms",
            "ccccccbbmssbbbbbbbmmms",
            "bbbbbbbmmsmbbbbbmmmmss",
            "mmmmmmmssssmmmmmsssss.",
            ".dddddddddddddddddddd.",
        ],
        SNOW,
    )
    thick_outline(c)
    return c


def rubble():
    """24 por 14: entulho junto da parede, uma pedra lascada maior, uma média
    e pedrinhas. Face de cima clara, face da frente média, sombra à direita."""
    c = Canvas(24, 14)
    c.rows(
        12,
        4,
        [
            "..hhl..",
            ".hhhllm",
            "hhllmms",
            "mmmmssd",
            "msssddd",
            ".sddd..",
        ],
        ROCK,
    )
    c.rows(
        2,
        2,
        [
            "...hhh...",
            ".hhhhhll.",
            "hhhhllllm",
            "hhllllmms",
            "lllmmmmsd",
            "mmmmmmssd",
            "mmmmssssd",
            "msssdddd.",
            ".sddd....",
        ],
        ROCK,
    )
    for y in range(4, 10):
        c.px(11, y, INK)
    # Pedrinhas soltas na frente.
    c.rows(8, 10, ["hlm", "sdd"], ROCK)
    for x in range(7, 12):
        c.px(x, 9, INK)
    c.rows(19, 9, ["hl.", "lms", "sdd"], ROCK)
    thick_outline(c)
    return c


def grass_tuft():
    """20 por 16: tufo de capim nascendo entre as lajes. Folhas em leque, as
    de trás mais escuras, pontas claras de luz e frestas escuras entre elas."""
    c = Canvas(20, 16)
    c.rows(
        2,
        2,
        [
            ".......t........",
            ".t.....h....t...",
            ".h.....hd..th...",
            ".hd...lhd..hd.t.",
            "..ld..lhd.hld.h.",
            "..lhd.lmd.hgdlh.",
            "t.dlhdlmdhlgdhg.",
            "hd.lmdlmghmgdhg.",
            ".hdmlglmglmgglg.",
            "..lgmglgglgggg..",
            "..dgggggggggdd..",
            "...dddgdgdddd...",
        ],
        GRASS,
    )
    thick_outline(c)
    return c


def ice_shards():
    """24 por 16: cacos de gelo quebrado caídos junto da parede: uma lasca
    inclinada, uma placa deitada e um caquinho, com o reflexo branco em
    diagonal dos blocos de gelo de gelo_b. Baixos, para fugir dos cristais
    altos que Marcelo tirou do cenário em 2026-11-13."""
    c = Canvas(24, 16)
    # Placa deitada à direita.
    c.rows(
        10,
        7,
        [
            "...cccccb..",
            "..cWbbWbbm.",
            ".cWbbWbbbmm",
            "cWbbWbbbmms",
            "mmmmsssssdd",
            ".sssddddd..",
        ],
        ICE,
    )
    # Lasca inclinada à esquerda.
    c.rows(
        2,
        5,
        [
            ".....cW",
            "....cWb",
            "...cWbb",
            "..cWbbm",
            ".cWbbms",
            "cWbbmms",
            "bbmmmss",
            ".mssdd.",
        ],
        ICE,
    )
    c.rows(7, 11, ["Wc", "sd"], ICE)
    for y in range(7, 13):
        c.px(9, y, INK)
    thick_outline(c)
    return c


# --- Manchas sobre a casa inteira ------------------------------------------


MOSS = {
    "D": "#27331f",
    "g": "#36472c",
    "o": "#4a5f3a",
    "l": "#63794b",
    "L": "#7f9560",
    "h": "#a0b47c",
    "G": "#27703f",
    "b": "#44a148",
}


def _cushion(c, blobs, ramp, salt):
    """Almofadas de musgo: cada uma clara no alto à esquerda e escura embaixo
    à direita, com a borda roída por sorteio fixo. Desenhadas de trás (alto)
    para a frente (baixo)."""
    mask = set()
    for cx, cy, r in sorted(blobs, key=lambda b: b[1]):
        own = set()
        for y in range(int(cy - r) - 2, int(cy + r) + 3):
            for x in range(int(cx - r) - 2, int(cx + r) + 3):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                d = (dx * dx + dy * dy) ** 0.5
                edge = r + (noise(x, y, salt) - 50) / 70.0
                if d <= edge and 0 <= x < c.w and 0 <= y < c.h:
                    own.add((x, y))
        for x, y in own:
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            light = -(dx * 0.7 + dy) / r
            if light > 0.7:
                col = ramp["h"]
            elif light > 0.3:
                col = ramp["L"]
            elif light > -0.35:
                col = ramp["l"]
            else:
                col = ramp["o"]
            if (x + 1, y + 1) not in own and (x, y + 1) not in own:
                col = ramp["g"]
            c.px(x, y, col)
        mask |= own
    return mask


def moss_patch():
    """Musgo rasteiro que nasce do cruzamento das juntas, no canto de baixo à
    direita, e corre pelas juntas de baixo e da direita em almofadas cada vez
    menores. Borda esfiapada e alguns brotos verdes mais vivos."""
    c = Canvas(32, 32)
    blobs = [
        (31.5, 1.0, 2.0),
        (31.0, 14.5, 1.6),
        (30.8, 20.0, 2.8),
        (30.0, 25.5, 3.8),
        (29.0, 30.0, 5.2),
        (22.0, 30.8, 3.6),
        (15.0, 31.3, 2.3),
        (9.5, 31.0, 2.7),
        (3.5, 31.6, 1.4),
    ]
    mask = _cushion(c, blobs, MOSS, 3)
    # Fiapos soltos em volta: musgo ralo que avança pela pedra.
    for y in range(32):
        for x in range(32):
            if (x, y) in mask:
                continue
            near = sum((x + dx, y + dy) in mask for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if near and noise(x, y, 11) < 10 + near * 4 and (x + y) % 2 == 0:
                c.px(x, y, MOSS["l"] if noise(x, y, 12) < 50 else MOSS["o"])
    # Juntas: o musgo que entra na fresta fica escuro.
    for i in range(32):
        for x, y in ((31, i), (i, 31)):
            if c.get(x, y) in (MOSS["l"], MOSS["L"], MOSS["o"]):
                c.px(x, y, MOSS["g"])
    # Brotos verdes vivos no alto das almofadas.
    for x, y in ((25, 26), (28, 22), (20, 28), (8, 29), (29, 17)):
        c.px(x, y, MOSS["b"])
    return c


FROST = {
    "W": "#ffffff",
    "c": "#cfe0f4",
    "b": "#b4cdec",
}


def frost():
    """Geada fina sobre o gelo: um pó de cristais ralo, mais cheio no meio,
    e dois brilhos de quatro pontas. Pouca coisa, porque se repete."""
    c = Canvas(32, 32)
    cx, cy, rx, ry = 11.0, 22.0, 9.0, 6.0
    for y in range(32):
        for x in range(32):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = (dx * dx + dy * dy) ** 0.5
            if d > 1.0:
                continue
            n = noise(x, y, 21)
            if d < 0.35 and n < 55:
                c.px(x, y, FROST["c"])
            elif (x + y) % 2 == 0 and n < 70 - d * 55:
                c.px(x, y, FROST["c"] if n < 30 else FROST["b"])
    for x, y in ((9, 21), (12, 23), (10, 24)):
        c.px(x, y, FROST["W"])
    # Brilhos.
    c.rows(22, 6, [".c.", "cWc", ".c."], FROST)
    c.rows(26, 25, ["W"], FROST)
    return c


SLATE = {
    "k": "#3a4259",
    "d": "#465068",
    "s": "#566079",
    "h": "#77839c",
    "H": "#8a95ad",
}


def floor_crack():
    """Rachadura na laje de pedra: nasce na junta da direita, corre torta até
    o meio da laje e se divide em dois fios. Sulco escuro com a borda de
    baixo pegando luz."""
    c = Canvas(32, 32)
    rows = [
        "................................",  # 0
        "................................",  # 1
        "................................",  # 2
        "................................",  # 3
        "................................",  # 4
        "................................",  # 5
        "................................",  # 6
        "................................",  # 7
        "................................",  # 8
        "................................",  # 9
        "................................",  # 10
        "..............................sd",  # 11
        ".............................dkd",  # 12
        "...........................ddkh.",  # 13
        "...................s......dkhh..",  # 14
        "...................ds....dkh....",  # 15
        "....................dd.ddkh.....",  # 16
        "....................hkdkkh......",  # 17
        "..................sdkhhhh.......",  # 18
        "................sdkh..dh........",  # 19
        "..............ddkh.....dh.......",  # 20
        ".............dkh........s.......",  # 21
        "...........sdh..........sh......",  # 22
        "..........dsh....................",  # 23
        ".........dh.....................",  # 24
        "........sh......................",  # 25
        "................................",  # 26
        "................................",  # 27
        "................................",  # 28
        "................................",  # 29
        "................................",  # 30
        "................................",  # 31
    ]
    c.rows(0, 0, rows, SLATE)
    return c


def main():
    save(bones_pile(), "bones_pile", "Ossos no chão: caveira pequena, osso comprido e lasca de costela.")
    save(snow_pile(), "snow_pile", "Monte de neve acumulada no chão da geleira.")
    save(rubble(), "rubble", "Entulho de pedra junto da parede, na dungeon de pedra.")
    save(grass_tuft(), "grass_tuft", "Tufo de capim nascendo junto da parede, nas ruínas.")
    save(ice_shards(), "ice_shards", "Cacos de gelo caídos junto da parede, na geleira.")
    save_overlay(moss_patch(), "moss_patch", "Musgo rasteiro nascendo das juntas do chão das ruínas, com transparência.")
    save_overlay(frost(), "frost", "Geada fina sobre o chão de gelo, com transparência.")
    save_overlay(floor_crack(), "floor_crack", "Rachadura na laje do chão de pedra, com transparência.")


if __name__ == "__main__":
    main()
