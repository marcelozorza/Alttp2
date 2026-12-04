"""Portas das dungeons, redesenhadas em 2026-12-04 no acabamento de GBA
(Zelda Minish Cap) do resto do interior: porta trancada de madeira, porta do
chefe vermelha com caveira dourada e grade de ferro que o interruptor abre.

Cada porta é um tile cheio de 32x32, sem transparência, que o jogo repete
pelas casas da porta (em geral 2, lado a lado ou empilhadas) e afunda no chão
de cima para baixo ao abrir (obstacles/door_art.gd). Por isso o desenho emenda
nos quatro lados: tábuas e barras correm de ponta a ponta na vertical, e as
cintas e travessas correm de ponta a ponta na horizontal, de 16 em 16 pixels.
O traço de tinta de 2 px na borda de fora do conjunto é o jogo que desenha.

Referências: folhas do Magnific pedra_a.png (porta de madeira com cintas e
fechadura) e castelo_a/b.png (porta do chefe e grade).

Uso: cd tools/art && python3 doors.py && python3 ../pixel_svg.py
"""

from canvas import Canvas, noise

T = 32

INK = "#1e181e"
BLACK = "#0e0b0d"

# Madeira, do mais escuro ao mais claro.
WOOD_GAP = "#3b2530"
WOOD_SHADE = "#5c4232"
WOOD_GRAIN = "#744c38"
WOOD = "#8a5a3c"
WOOD_ALT = "#a26e45"
WOOD_LIGHT = "#b9824e"

# Ferro frio.
IRON_DEEP = "#1b1926"
IRON_DARK = "#262335"
IRON_SHADE = "#3a3750"
IRON = "#55526f"
IRON_MID = "#7c7b99"
IRON_LIGHT = "#a9aac2"
IRON_SHINE = "#d6d8e6"

# Ouro.
GOLD_EDGE = "#744c38"
GOLD_DARK = "#b87a18"
GOLD_SHADE = "#d99a1c"
GOLD = "#f7c53a"
GOLD_SHINE = "#fff1a8"

# Vermelho da porta do chefe.
RED_GAP = "#5e1830"
RED_SHADE = "#7c1d34"
RED = "#9c2338"
RED_ALT = "#ba2e3b"
RED_LIGHT = "#d83a3f"


def planks(c, tones, salt):
    """Tábuas em pé de 8 px que emendam nos quatro lados: fresta escura,
    luz na beira esquerda, corpo com veios longos e sombra na beira direita."""
    gap, shade, grain, body, alt, light = tones
    for x in range(T):
        i, k = divmod(x, 8)
        tone = alt if i % 2 else body
        for y in range(T):
            if k == 0:
                color = gap
            elif k == 1:
                color = light
            elif k == 7:
                color = shade
            else:
                color = tone
            c.px(x, y, color)
    # Veios: riscos de 5 a 10 px, dois por tábua, que dão a volta no tile.
    for i in range(4):
        for n in range(2):
            x = i * 8 + 2 + noise(i, n, salt) % 5
            y0 = noise(i, n, salt + 1) % T
            length = 5 + noise(i, n, salt + 2) % 6
            for y in range(y0, y0 + length):
                c.px(x, y % T, grain)
            c.px(x + 1, (y0 + length) % T, grain)
        # Nó da madeira numa das tábuas.
        if noise(i, 9, salt) < 50:
            x = i * 8 + 3 + noise(i, 3, salt) % 3
            y = noise(i, 4, salt) % T
            c.px(x, y, grain)
            c.px(x + 1, y, shade)
            c.px(x, (y + 1) % T, shade)
            c.px(x + 1, (y + 1) % T, grain)


def iron_band(c, y, rivets, shadow):
    """Cinta de ferro de ponta a ponta, 5 linhas, com rebites e a sombra que
    cai na madeira de baixo."""
    for x in range(T):
        c.px(x, y, IRON_DARK)
        c.px(x, y + 1, IRON_MID)
        c.px(x, y + 2, IRON)
        c.px(x, y + 3, IRON_SHADE)
        c.px(x, y + 4, IRON_DARK)
        c.px(x, y + 5, shadow)
    for x in rivets:
        c.px(x, y + 1, IRON_SHINE)
        c.px(x + 1, y + 1, IRON_LIGHT)
        c.px(x, y + 2, IRON_LIGHT)
        c.px(x + 1, y + 2, IRON_SHADE)
        c.px(x + 1, y + 3, IRON_DARK)


LOCK = [
    ".oooooooooooo.",
    "ohhhhhhhhhhhlo",
    "ohwllllllllwmo",
    "ohdlllddllldmo",
    "ohllldkkdlllmo",
    "ohlllkkkkhllmo",
    "ohlllkkkkhllmo",
    "ohllllkkhlllmo",
    "ohllllkkhlllmo",
    "ohlllkkkkhllmo",
    "ohlllhhhhlllmo",
    "ohwllllllllwmo",
    "olmmmmmmmmmmdo",
    ".oooooooooooo.",
]


def locked_door():
    c = Canvas(T, T)
    planks(c, (WOOD_GAP, WOOD_SHADE, WOOD_GRAIN, WOOD, WOOD_ALT, WOOD_LIGHT), 7)
    # Cintas de 16 em 16 pixels, para a porta empilhada repetir certo.
    iron_band(c, 2, (3, 11, 19, 27), WOOD_SHADE)
    iron_band(c, 18, (3, 27), WOOD_SHADE)
    # Espelho da fechadura sobre a cinta de baixo, com sombra própria.
    c.rows(
        9,
        8,
        LOCK,
        {
            "o": WOOD_GAP,
            "h": GOLD_SHINE,
            "l": GOLD,
            "m": GOLD_SHADE,
            "d": GOLD_DARK,
            "w": "#ffffff",
            "k": BLACK,
        },
    )
    # Sombra do espelho na madeira, à direita e embaixo.
    for y in range(9, 23):
        if c.get(23, y) not in (IRON_DARK, IRON_MID, IRON, IRON_SHADE):
            c.px(23, y, WOOD_GAP)
    for x in range(10, 24):
        c.px(x, 22, WOOD_GAP)
    return c


SKULL = [
    ".....oooooooo.....",
    "...oohhhhhllloo...",
    "..ohhhhhhllllmmo..",
    ".ohhhhlllllllmmdo.",
    "ohhhllllllllllmmdo",
    "ohhlllllllllllmmdo",
    "ohllkkkllllkkklmdo",
    "ohlkkkkkllkkkkkmdo",
    "ohlkkrkkllkkrkkmdo",
    "ohlkkkkkllkkkkkmdo",
    "ohllkkkllllkkklmdo",
    ".ollhhhlkklhhhmdo.",
    "..ollllldkklllmdo.",
    "...omllllllllmo...",
    "...odkkkkkkkkdo...",
    "...ohlkhlkhlkmo...",
    "....oddddddddo....",
    ".....oooooooo.....",
]


def boss_door():
    c = Canvas(T, T)
    planks(c, (RED_GAP, RED_SHADE, RED_SHADE, RED, RED_ALT, RED_LIGHT), 11)
    # Cinta dourada atravessada atrás da caveira, de ponta a ponta.
    for x in range(T):
        c.px(x, 12, GOLD_EDGE)
        c.px(x, 13, GOLD_SHINE)
        c.px(x, 14, GOLD)
        c.px(x, 15, GOLD)
        c.px(x, 16, GOLD_SHADE)
        c.px(x, 17, GOLD_DARK)
        c.px(x, 18, GOLD_EDGE)
        c.px(x, 19, RED_SHADE)
    for x in (2, 29):
        c.px(x, 14, GOLD_SHINE)
        c.px(x + 1, 15, GOLD_DARK)
    # Rebites dourados no alto e no pé, um por tábua.
    for y in (3, 26):
        for x in (3, 11, 19, 27):
            c.px(x, y, GOLD_SHINE)
            c.px(x + 1, y, GOLD)
            c.px(x, y + 1, GOLD)
            c.px(x + 1, y + 1, GOLD_DARK)
            c.px(x + 2, y + 1, RED_GAP)
            c.px(x + 1, y + 2, RED_GAP)
            c.px(x + 2, y + 2, RED_SHADE)
    c.rows(
        7,
        6,
        SKULL,
        {
            "o": INK,
            "h": GOLD_SHINE,
            "l": GOLD,
            "m": GOLD_SHADE,
            "d": GOLD_DARK,
            "k": BLACK,
            "r": RED_LIGHT,
        },
    )
    # Sombra da caveira na porta.
    for y in range(9, 24):
        if c.get(25, y) not in (GOLD_EDGE, GOLD_SHINE, GOLD, GOLD_SHADE, GOLD_DARK):
            c.px(25, y, RED_GAP)
    for x in range(13, 25):
        c.px(x, 24, RED_GAP)
    return c


def gate_door():
    c = Canvas(T, T)
    # Vão escuro com a parede do corredor de trás mal se vendo.
    for y in range(T):
        for x in range(T):
            row = y // 6
            joint = y % 6 == 5 or (x + (row % 2) * 4) % 8 == 0
            c.px(x, y, IRON_DEEP if joint else IRON_DARK)
    # Barras redondas de 3 px, de 8 em 8, com a sombra no vão à direita.
    ramp = (IRON_SHINE, IRON_MID, IRON)
    for x0 in (2, 10, 18, 26):
        for y in range(T):
            for k, color in enumerate(ramp):
                c.px(x0 + k, y, color)
            c.px(x0 + 3, y, BLACK)
    # Travessas de 16 em 16 pixels, na frente das barras, com rebites.
    for y0 in (5, 21):
        for x in range(T):
            c.px(x, y0, IRON_DARK)
            c.px(x, y0 + 1, IRON_LIGHT)
            c.px(x, y0 + 2, IRON_MID)
            c.px(x, y0 + 3, IRON)
            c.px(x, y0 + 4, IRON_SHADE)
            c.px(x, y0 + 5, IRON_DEEP)
        for x0 in (2, 10, 18, 26):
            c.px(x0, y0 + 2, IRON_SHINE)
            c.px(x0 + 1, y0 + 2, IRON_LIGHT)
            c.px(x0, y0 + 3, IRON_LIGHT)
            c.px(x0 + 1, y0 + 3, IRON_SHADE)
            # Sombra da travessa na barra de baixo.
            for k, color in enumerate((IRON_MID, IRON, IRON_SHADE)):
                c.px(x0 + k, y0 + 5, color)
    return c


HEADER = """Desenho de tools/art/doors.py (acabamento de GBA de 2026-12-04). Tile
cheio de 32x32 que o jogo repete pelas casas da porta e afunda no chão ao
abrir; emenda nos quatro lados. O traço de 2 px de fora é do jogo."""


def main():
    locked_door().save(
        "locked_door",
        "Porta trancada, uma casa: tábuas com cintas de ferro e fechadura dourada.\n" + HEADER,
    )
    boss_door().save(
        "boss_door",
        "Porta do chefe, uma casa: vermelha, rebites e caveira dourada de fechadura.\n" + HEADER,
    )
    gate_door().save(
        "gate_door",
        "Grade que o interruptor abre, uma casa: barras de ferro sobre vão escuro.\n" + HEADER,
    )


if __name__ == "__main__":
    main()
