"""Cenários das dungeons, no acabamento de 2026-12-04: pixel art de RPG de
GBA, como o mundo de chegada do mesmo dia. Marcelo aprovou o mundo novo e a
ideia aqui é levar o mesmo nível ao interior das quatro dungeons, a partir de
folhas de referência do Magnific (/mnt/project-files/dungeons-gba/magnific/).
As folhas são só guia: tudo é desenhado aqui, na grade de 32 pixels.

Para cada tema (pedra, castelo, gelo e ruínas): chão em duas variações, chão
alto e mais alto, topo de parede, face de frente, face lateral e parede
rachada. Para todos: degrau, degrau duplo, portas, grade, gelo e gelo grosso.

Como o jogo monta a parede (world/map_view.gd): a casa de parede mostra o
topo e, do lado em que há chão, uma face de 24 pixels (16 quando há chão dos
dois lados). A face de frente ocupa as linhas 8 a 31 de wall_face e a lateral
as colunas 8 a 31 de wall_side. O jogo espelha as duas para os outros lados
e cobre os 2 pixels junto do chão com o traço de tinta.

Planos de luz, iguais em todo tema, para a sala ser lida de relance: o chão é
o plano mais claro, a face da parede fica um degrau abaixo e o topo é o mais
escuro, com um friso claro na quina entre o topo e a face.

Uso: python3 tools/art/dungeon.py && python3 tools/pixel_svg.py
"""

from canvas import Canvas, load, noise
from kit import bricks, crack, dither, pillow, transpose

INK = "#1e181e"
S0, S1, S2, S3, S4, S5, S6 = (
    "#1b1926",
    "#262335",
    "#3a3750",
    "#55526f",
    "#7c7b99",
    "#a9aac2",
    "#d6d8e6",
)
# Meios-tons da pedra.
M0, M1, M2, M3, M4, M5 = "#2f2c42", "#433f5a", "#615e7c", "#6d6a89", "#9a9ab5", "#bfc0d4"
S45 = "#8b8aa8"
E0, E1, E2, E3, E4, E5 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"
EM0, EM1, EM2, EM3, EM4 = "#744c38", "#a26e45", "#cfa268", "#e8c98e", "#f9ecc4"
G0, G1, G2, G3, G4 = "#12332f", "#1f5a3a", "#2f8a45", "#59b84c", "#a4dc5a"
GM0, GM1, GM2 = "#183f33", "#27703f", "#44a148"
B0, B1, B2, B3, B4, B5 = "#141a3c", "#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff"
BM0, BM1, BM2 = "#203070", "#305cba", "#52a0e8"
P0, P1, P2, P3, P4 = "#1f1238", "#2e1a4f", "#55308f", "#8a59d0", "#c3a0f0"
PM0, PM1 = "#3f2468", "#6e44b0"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
YM0 = "#b87a18"
FUR, WHITE = "#f4f1ea", "#ffffff"
F0, F1, F2 = "#5a7fb5", "#86a9d6", "#b4cdec"
FM0, FM1, FM2 = "#7094c6", "#9dbbe1", "#cfe0f4"
T = 32

SL0, SL1, SL2, SL3, SL4, SL5 = "#3a4259", "#465068", "#566079", "#66718b", "#77839c", "#8a95ad"
L0, L1, L2, L3, L4, L5, L6 = "#211a33", "#2d2440", "#40335c", "#574779", "#6f5d96", "#8b79b3", "#a999cc"
O0, O1, O2, O3, O4, O5, O6 = "#1c2619", "#27331f", "#36472c", "#4a5f3a", "#63794b", "#7f9560", "#a0b47c"

# Por tema. floor: sombra, base, luz, junta e brilho da quina. top: base e
# grão do topo da parede. face: tons do tijolo. cap: luz, base e sombra da
# pedra da quina entre o topo e a face.
THEMES = {
    "": {
        "floor": (SL2, SL3, SL4, SL1, SL4),
        "top": (S1, M0),
        "face": {"base": S3, "alt": M1, "light": M2, "joint": S1, "shade": M1},
        "cap": (S45, S4, M2, S1),
    },
    "_castle": {
        "floor": (S45, M4, S5, S4, M5),
        "top": (L0, L1),
        "face": {"base": L4, "alt": L3, "light": L5, "joint": L1, "shade": L3},
        "cap": (Y2, Y1, Y0, L0),
    },
    "_ice": {
        "floor": (F1, FM1, F2, FM0, FM2),
        "top": (B0, B1),
        "face": {"base": BM1, "alt": B2, "light": B3, "joint": B1, "shade": B2},
        "cap": (WHITE, FM2, F2, B1),
    },
    "_moss": {
        "floor": ("#6a736e", "#7d8680", "#909891", "#59625e", "#909891"),
        "top": (O0, O1),
        "face": {"base": O3, "alt": O2, "light": O4, "joint": O1, "shade": O2},
        "cap": (O6, O5, O4, O0),
    },
}
# Chão alto e mais alto: pedra quente, um degrau mais clara a cada nível.
HIGH = (EM2, E4, EM3, E3, EM3)
HIGHER = (EM3, E5, EM4, E4, EM4)
LEVEL_NAMES = ("floor", "high_floor", "higher_floor")


def slab(c, x, y, w, h, tones):
    """Laje com volume: quina de luz em cima e à esquerda, junta embaixo e à
    direita e a almofada de meia luz e meia sombra por dentro."""
    dark, _base, light, joint, shine = tones
    pillow(c, x, y, w, h, light, dark)
    c.rect(x, y, w - 1, 1, shine)
    c.rect(x, y, 1, h - 1, shine)
    c.rect(x, y + h - 1, w, 1, joint)
    c.rect(x + w - 1, y, 1, h, joint)


def worn(c, cx, cy, rx, ry, color, salt):
    """Mancha gasta de borda pontilhada: o miolo cheio e a beira em xadrez."""
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            d += (noise(x, y, salt) - 50) / 250.0
            if d < 0.55 or (d < 1.0 and (x + y) % 2 == 0):
                c.px(x, y, color)


def pit(c, x, y, dark, light, big=False):
    """Furinho na pedra: sombra em cima, luz embaixo."""
    c.px(x, y, dark)
    c.px(x + 1, y, dark)
    if big:
        c.px(x, y + 1, dark)
        c.px(x + 1, y + 2, light)
    c.px(x + 1, y + 1, light)


def scratch(c, x, y, n, color, step=1):
    """Risco curto em diagonal."""
    for i in range(n):
        c.px(x + i, y - i * step, color)


def chip(c, x, y, tones, flip=False):
    """Quina de baixo à direita lascada: um triângulo fundo com a beira de
    luz. Com flip, a quina de baixo à esquerda."""
    dark, _base, light, joint, _shine = tones
    for i in range(4):
        for j in range(4 - i):
            c.px(x - j if not flip else x + j, y - i, joint if i + j < 2 else dark)
    for i in range(5):
        c.px(x - 4 + i if not flip else x + 4 - i, y - i, light)


def stone_floor(tones, alt):
    """Pedra crua: uma laje grande por casa, com volume de almofada. Sem
    mancha no meio (repetida em toda casa, ela virava bolinha): a riqueza
    vem de furinhos, riscos e de uma quina lascada, em lugares diferentes
    nas duas variações. As rachaduras grandes são uma mancha à parte."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    slab(c, 0, 0, T, T, tones)
    if alt:
        for x, y, big in [(7, 8, True), (22, 21, False), (12, 25, False)]:
            pit(c, x, y, dark, shine, big)
        scratch(c, 19, 10, 4, dark)
        scratch(c, 5, 19, 3, light)
    else:
        for x, y, big in [(21, 24, True), (24, 7, False), (8, 14, False)]:
            pit(c, x, y, dark, shine, big)
        scratch(c, 11, 23, 3, dark)
        scratch(c, 15, 9, 4, light)
        chip(c, 30, 30, tones)
    return c


def castle_floor(tones, alt):
    """Mármore polido em xadrez: a casa alternada é um tom mais escura e
    leva um losango embutido. Na casa clara, um reflexo de polimento e um
    veio fino."""
    dark, base, light, joint, shine = tones
    if alt:
        c = Canvas(T, T, dark)
        c.rect(0, 0, T - 1, 1, base)
        c.rect(0, 0, 1, T - 1, base)
        c.rect(0, T - 1, T, 1, joint)
        c.rect(T - 1, 0, 1, T, joint)
        # Losango: moldura funda, pedra clara e o miolo, com a luz no alto.
        c.poly([(16, 7), (25, 16), (16, 25), (7, 16)], joint)
        c.poly([(16, 8), (24, 16), (16, 24), (8, 16)], light)
        c.poly([(16, 10), (22, 16), (16, 22), (10, 16)], base)
        c.poly([(16, 13), (19, 16), (16, 19), (13, 16)], dark)
        c.line(16, 8, 8, 16, shine)
        c.line(16, 13, 13, 16, joint)
    else:
        c = Canvas(T, T, base)
        # Reflexo de polimento: duas faixas claras em diagonal, no alto.
        for start, width in [(5, 3), (10, 1)]:
            for i in range(9):
                for k in range(width):
                    c.px(start + k + (8 - i), 3 + i, light)
        # Veio fino do mármore.
        crack(c, [(15, 28), (19, 26), (22, 22), (27, 20)], dark)
        c.px(23, 19, dark)
        c.px(24, 18, dark)
        c.rect(0, 0, T - 1, 1, shine)
        c.rect(0, 0, 1, T - 1, shine)
        c.rect(0, T - 1, T, 1, joint)
        c.rect(T - 1, 0, 1, T, joint)
        c.rect(1, T - 2, T - 2, 1, dark)
        c.rect(T - 2, 1, 1, T - 2, dark)
    return c


def ice_floor(tones, alt):
    """Gelo liso: sem lajes. O reflexo corre em diagonal de uma quina à outra
    da casa, e as casas de mesma cor do tabuleiro se tocam pelas quinas, então
    ele atravessa a sala inteira como um risco de luz no vidro. A outra casa
    tem só um reflexo curto e um risco fundo, sem trinca: trinca em toda
    segunda casa virava estampa."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        for i in range(9):
            c.px(20 - i, 8 + i, light)
            c.px(21 - i, 8 + i, light)
        for i in range(5):
            c.px(11 - i, 22 + i, dark)
        c.px(24, 24, shine)
        c.px(25, 23, shine)
    else:
        for y in range(T):
            x = T - 1 - y
            gap = y in (9, 10, 11, 22, 23)
            for k in range(-2, 2):
                if not gap or k == 0:
                    c.px((x + k) % T, y, light)
            if y % 9 == 4:
                c.px(x, y, shine)
        for i in range(8):
            c.px(27 - i, 22 + i, light)
        c.px(7, 7, shine)
        c.px(8, 7, shine)
        c.px(7, 8, shine)
    return c


def moss_tuft(c, x, y, w):
    """Musgo miúdo deitado numa junta horizontal."""
    c.rect(x, y, w, 2, O4)
    c.rect(x + 1, y - 1, w - 3, 1, O4)
    c.px(x + 2, y - 1, O5)
    c.px(x + w - 2, y, O5)
    c.px(x, y + 1, O3)
    c.px(x + w - 1, y + 1, O3)


def moss_floor(tones, alt):
    """Ruínas: calçamento antigo. Uma casa é uma laje grande com a quina
    lascada, e a outra são duas meias lajes desniveladas, o que quebra a
    grade em tabuleiro. Musgo miúdo nas juntas. As moitas grandes de musgo
    vêm da mancha moss_patch, que o jogo espalha."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        slab(c, 0, 0, T, 17, tones)
        slab(c, 0, 17, T, 15, tones)
        pit(c, 23, 6, dark, shine, True)
        pit(c, 9, 24, dark, shine)
        scratch(c, 6, 11, 4, dark)
        chip(c, 0, 15, tones, True)
        moss_tuft(c, 17, 16, 7)
    else:
        slab(c, 0, 0, T, T, tones)
        pit(c, 9, 21, dark, shine)
        pit(c, 24, 11, dark, shine, True)
        scratch(c, 14, 8, 3, light)
        scratch(c, 19, 25, 4, dark)
        chip(c, 30, 30, tones)
        moss_tuft(c, 5, 30, 6)
    return c


FLOORS = {"": stone_floor, "_castle": castle_floor, "_ice": ice_floor, "_moss": moss_floor}


# Variações raras do chão (2026-12-05). O tabuleiro das duas variações de
# sempre repete todo detalhe a cada 64 pixels e desenha uma grade diagonal na
# sala. world/map_view.gd sorteia por casa, pela posição, uma minoria de casas
# (perto de 1 em 8, nunca duas lado a lado) que troca o tile comum por
# floor_var e o alternado por floor_var_alt. Cada uma é o tile do tema com uma
# mudança discreta de forma (laje partida, trinca, tábua remendada), sem cor
# nova, para emendar com as vizinhas e quebrar a repetição sem virar bagunça.


def darker(tones):
    """A rampa do chão um degrau mais escura: a tábua velha ou a laje funda."""
    dark, base, light, joint, _shine = tones
    return (joint, dark, base, joint, light)


def stone_floor_var(tones, alt):
    """Pedra: a laje partida em duas, de larguras desiguais, no lugar do
    tile comum, e a laje inteira com uma trinca de ponta a ponta e a quina de
    baixo à esquerda lascada, no lugar do alternado."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        slab(c, 0, 0, T, T, tones)
        crack(c, [(4, 3), (9, 8), (8, 13), (14, 17), (19, 16), (24, 22), (28, 23)], joint, light)
        pit(c, 22, 8, dark, shine)
        chip(c, 1, 30, tones, True)
    else:
        slab(c, 0, 0, 19, T, tones)
        slab(c, 19, 0, 13, T, tones)
        pit(c, 8, 22, dark, shine, True)
        pit(c, 24, 9, dark, shine)
        scratch(c, 6, 10, 3, light)
    return c


def castle_floor_var(tones, alt):
    """Castelo: na casa clara, o mármore com um veio comprido que se ramifica,
    sem o reflexo; na escura, o losango trincado de quina a quina."""
    dark, base, light, joint, shine = tones
    if alt:
        c = castle_floor(tones, True)
        crack(c, [(9, 6), (13, 11), (12, 15), (17, 18), (20, 24), (24, 27)], joint)
        c.px(18, 18, light)
        c.px(21, 24, light)
        return c
    c = Canvas(T, T, base)
    crack(c, [(3, 6), (8, 9), (11, 14), (17, 16), (21, 21), (28, 24)], dark)
    crack(c, [(11, 14), (9, 20), (12, 25)], dark)
    crack(c, [(17, 16), (22, 11), (25, 9)], dark)
    c.px(9, 9, light)
    c.px(18, 17, light)
    c.rect(0, 0, T - 1, 1, shine)
    c.rect(0, 0, 1, T - 1, shine)
    c.rect(0, T - 1, T, 1, joint)
    c.rect(T - 1, 0, 1, T, joint)
    c.rect(1, T - 2, T - 2, 1, dark)
    c.rect(T - 2, 1, 1, T - 2, dark)
    return c


def ice_floor_var(tones, alt):
    """Gelo: no tile comum, o mesmo risco de luz em diagonal (que atravessa a
    sala e não pode se partir) com uma trinca fina ao lado dele; no
    alternado, um cacho de bolhas de ar presas no gelo."""
    dark, base, light, joint, shine = tones
    if alt:
        c = Canvas(T, T, base)
        # Bolhas: a luz no alto à esquerda e a sombra embaixo à direita.
        for x, y, big in [(19, 11, True), (23, 14, False), (17, 16, False), (22, 8, False), (11, 23, False)]:
            if big:
                c.rect(x, y, 2, 2, light)
                c.px(x, y, shine)
                c.px(x + 2, y + 1, dark)
                c.px(x + 1, y + 2, dark)
            else:
                c.px(x, y, shine)
                c.px(x + 1, y + 1, dark)
        return c
    c = ice_floor(tones, False)
    crack(c, [(4, 13), (7, 16), (6, 19), (10, 22), (13, 22)], dark, shine)
    return c


def moss_floor_var(tones, alt):
    """Ruínas: no tile comum, a laje inteira com uma trinca de onde brota um
    tufo de capim; no alternado, duas meias lajes lado a lado (a variação de
    sempre é partida na horizontal), com musgo na junta."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        slab(c, 0, 0, 14, T, tones)
        slab(c, 14, 0, 18, T, tones)
        pit(c, 22, 9, dark, shine, True)
        scratch(c, 4, 24, 4, dark)
        chip(c, 13, 30, tones)
        moss_tuft(c, 10, 30, 7)
    else:
        slab(c, 0, 0, T, T, tones)
        crack(c, [(5, 25), (10, 21), (15, 22), (20, 17), (26, 15)], joint, light)
        pit(c, 21, 6, dark, shine)
        # Capim que brota da trinca: folhas finas, a luz na ponta.
        c.rows(13, 17, ["..h.l", ".hmlm", "dmmmd"], {"d": O2, "m": GM1, "l": G2, "h": G3})
    return c


FLOOR_VARS = {"": stone_floor_var, "_castle": castle_floor_var, "_ice": ice_floor_var, "_moss": moss_floor_var}


def save_variants(theme, draw, floor, text, high_draw=None):
    """Grava as seis variações raras de um tema: floor_var e
    floor_var_alt no chão comum, no alto e no mais alto (o chão alto usa
    high_draw, se o tema desenha o alto de outro jeito)."""
    for alt in (0, 1):
        suffix = "_var" + ("_alt" if alt else "") + theme
        place = "no lugar do tile alternado" if alt else "no lugar do tile comum"
        for level, tones in enumerate((floor, HIGH, HIGHER)):
            label = ("Chão", "Chão alto", "Chão mais alto")[level]
            paint = high_draw if level and high_draw else draw
            comment = "%s %s, variação rara %s (sorteada por casa em world/map_view.gd)." % (label, text, place)
            paint(tones, alt).save(LEVEL_NAMES[level] + suffix, comment)


def wall_top(theme, tones):
    """Topo da parede: o plano mais escuro, quase liso, com um grão largo."""
    base, grain = tones
    c = Canvas(T, T, base)
    for x, y, w in [(5, 6, 3), (22, 10, 2), (12, 19, 2), (26, 25, 3), (4, 27, 2), (17, 2, 2)]:
        c.rect(x, y, w, 1, grain)
    return c


def moss_clump(c, x, y, rows):
    """Moita de musgo escrita à mão: d escuro, m meio, l luz."""
    c.rows(x, y, rows, {"d": O2, "m": GM1, "l": G2, "h": G3, "o": O1})


def face_band(theme, parts):
    """Os 24 pixels da face: a pedra da quina do topo (4 linhas, em blocos
    com luz em cima e sombra embaixo), duas fiadas de tijolo alto e o traço
    de tinta junto do chão. Com parts["decorate"], uma função que recebe a
    faixa pronta e desenha por cima o detalhe próprio do tema (os temas de
    kennel.py, windmill.py e sky.py)."""
    tones = parts["face"]
    cap_shine, cap_light, cap_base, cap_shadow = parts["cap"]
    c = Canvas(T, 24)
    bricks(c, 0, 4, T, 18, 9, 16, tones, 61)
    # Sombra da quina sobre a primeira fiada.
    c.rect(0, 4, T, 1, tones["joint"])
    dither(c, 0, 5, T, 1, tones["shade"])
    # Pedra da quina: blocos de 16, desencontrados dos tijolos.
    c.rect(0, 0, T, 1, cap_light)
    c.rect(0, 1, T, 2, cap_base)
    c.rect(0, 3, T, 1, cap_shadow)
    for x in (3, 19):
        c.rect(x, 0, 1, 3, cap_shadow)
        c.px(x + 1, 0, cap_shine)
        c.px(x + 2, 0, cap_shine)
        c.px(x + 1, 1, cap_light)
    c.rect(0, 22, T, 2, INK)
    if theme == "_moss":
        # Musgo escorrendo da quina e crescendo numa junta.
        moss_clump(c, 5, 2, ["mllmmlmmlm.", "dmlmmmlmmd.", ".dmmlmmmd..", "..dmmmdd...", "...dmd.....", "....d......"])
        moss_clump(c, 21, 13, [".lm..", "mhmml", "dmmmd"])
    if theme == "_ice":
        # Geada escorrendo da quina.
        for x in range(T):
            drop = noise(x // 2, 0, 71) % 4
            for y in range(3, 3 + drop):
                c.px(x, y, FM2 if y == 3 else F2)
        # Brilho de gelo nos tijolos.
        for x, y in [(6, 8), (22, 17)]:
            c.px(x, y, B4)
            c.px(x + 1, y - 1, B4)
            c.px(x + 2, y - 2, B5)
    if "decorate" in parts:
        parts["decorate"](c)
    return c


def wall_face(theme, parts):
    c = wall_top(theme, parts["top"])
    c.blit(face_band(theme, parts), 0, 8)
    return c


def wall_side(theme, parts):
    c = wall_top(theme, parts["top"])
    c.blit(transpose(face_band(theme, parts)), 8, 0)
    return c


def cracked_wall(theme, parts):
    """Parede rachada: a face de tijolos na casa inteira, com uma rachadura
    grande de borda clara e lascas, a pista da bomba."""
    tones = parts["face"]
    c = Canvas(T, T)
    bricks(c, 0, 2, T, 28, 9, 16, tones, 61)
    c.rect(0, 0, T, 1, parts["cap"][0])
    c.rect(0, 1, T, 1, parts["cap"][1])
    c.rect(0, 30, T, 2, INK)
    edge = tones["light"] if theme != "_ice" else B4
    main = [(15, 2), (13, 8), (17, 13), (14, 19), (18, 24), (16, 29)]
    for (xa, ya), (xb, yb) in zip(main, main[1:]):
        c.line(xa - 1, ya, xb - 1, yb, edge)
        c.line(xa + 2, ya, xb + 2, yb, edge)
    for (xa, ya), (xb, yb) in zip(main, main[1:]):
        c.line(xa, ya, xb, yb, INK)
        c.line(xa + 1, ya, xb + 1, yb, INK)
    for (xa, ya), (xb, yb) in [((13, 8), (7, 11)), ((17, 13), (24, 15)), ((14, 19), (8, 23)), ((18, 24), (25, 27))]:
        c.line(xa, ya - 1, xb, yb - 1, edge)
        c.line(xa, ya, xb, yb, INK)
    return c


def boarded_wall(theme):
    """Parede rachada com uma tábua pregada por cima da rachadura: a pista de
    que a bomba comum não basta, só a bomba forte abre. Parte do desenho da
    parede rachada do tema. A tábua tem veios, pontas lascadas e dois pregos
    de ferro de cada lado."""
    c = load("cracked_wall" + theme)
    c.rect(3, 11, 26, 10, INK)
    c.rect(5, 13, 22, 6, E3)
    c.rect(5, 13, 22, 1, E4)
    c.rect(5, 14, 1, 4, E4)
    c.rect(5, 18, 22, 1, E2)
    c.rect(26, 14, 1, 4, E2)
    # Veios da madeira e um nó.
    for x, y, n in [(8, 15, 6), (17, 16, 7), (10, 17, 4)]:
        c.rect(x, y, n, 1, EM1)
    c.px(15, 15, E2)
    c.px(16, 15, E2)
    c.px(15, 14, EM1)
    # Pontas lascadas.
    c.px(5, 13, INK)
    c.px(26, 18, INK)
    # Pregos: cabeça clara com sombra.
    for x in (7, 23):
        for y in (14, 16):
            c.px(x, y, S6)
            c.px(x + 1, y, S4)
            c.px(x, y + 1, S2)
            c.px(x + 1, y + 1, S2)
    return c


def ledge(tall):
    """Face do degrau: a pedra quente do chão alto, na sombra, com os mesmos
    tijolos altos das paredes. O degrau duplo é um tom mais escuro."""
    h = 64 if tall else 32
    if tall:
        tones = {"base": E2, "alt": EM0, "light": EM1, "joint": E0, "shade": EM0}
        lip = (E4, EM2, E1)
    else:
        tones = {"base": EM1, "alt": E2, "light": E3, "joint": E1, "shade": E2}
        lip = (E5, E4, EM0)
    c = Canvas(T, h)
    bricks(c, 0, 3, T, h - 5, 9 if not tall else 10, 16, tones, 83)
    # Quina de cima: a beira clara do chão alto e a sombra dela na face.
    c.rect(0, 0, T, 1, lip[0])
    c.rect(0, 1, T, 1, lip[1])
    c.rect(0, 2, T, 1, lip[2])
    c.rect(0, 3, T, 1, tones["joint"])
    dither(c, 0, 4, T, 1, tones["shade"])
    c.rect(0, h - 2, T, 2, INK)
    return c


def ice(thick, top_only):
    """Bloco de gelo translúcido: o topo claro, com a quina de luz, e na
    frente a face mais funda, com reflexos em diagonal e o pé escuro, como
    os cubos da folha gelo_b. O gelo grosso é o mesmo desenho, dois tons
    mais escuro, para mostrar que a chama comum não basta. Ele tinha cristais
    brancos e o topo da cor da face do gelo comum, e Marcelo não entendeu do
    que se tratava (2026-11-11): "tem que ser como o primeiro, mas mais
    escuro"."""
    if thick:
        shine, top, face, deep, foot = B4, B3, BM1, B2, B1
    else:
        shine, top, face, deep, foot = WHITE, B5, B4, BM2, B3
    c = Canvas(T, T, top)
    # Topo: quina de luz em cima e à esquerda, beira funda à direita.
    c.rect(1, 1, T - 3, 1, shine)
    c.rect(1, 1, 1, T - 2, shine)
    c.rect(T - 2, 1, 1, T - 1, face)
    c.rect(T - 1, 0, 1, T, deep)
    c.rect(0, 0, T, 1, face)
    c.rect(0, 0, 1, T, face)
    for x, y, n in [(6, 8, 5), (9, 8, 3), (21, 6, 3)]:
        for i in range(n):
            c.px(x + i, y - i, shine)
    if top_only:
        for x, y, n in [(12, 24, 5), (22, 20, 2)]:
            for i in range(n):
                c.px(x + i, y - i, shine)
        c.rect(1, T - 1, T - 2, 1, top)
        return c
    # Face: a quina de luz da frente, o corpo e o pé escuro em pontilhado.
    c.rect(0, 11, T, 21, face)
    c.rect(0, 10, T, 1, top)
    c.rect(1, 11, T - 2, 1, shine)
    c.rect(1, 12, 1, 17, top)
    c.rect(T - 2, 12, 1, 18, deep)
    c.rect(T - 1, 10, 1, 21, foot)
    c.rect(0, 10, 1, 21, deep)
    c.rect(2, 26, T - 4, 4, deep)
    dither(c, 2, 25, T - 4, 1, deep)
    dither(c, 2, 29, T - 4, 1, foot, 1)
    # Reflexos: uma faixa larga e uma fina, em diagonal, e um brilho.
    for x, y, n, w in [(5, 24, 10, 3), (11, 24, 10, 1), (21, 22, 6, 2)]:
        for i in range(n):
            for k in range(w):
                if 13 <= y - i <= 24:
                    c.px(x + i + k, y - i, top)
    c.px(8, 14, shine)
    c.px(9, 14, shine)
    c.px(8, 15, shine)
    c.rect(1, 30, T - 2, 1, foot)
    c.rect(0, 31, T, 1, INK)
    return c


NAMES = {"": "da pedra", "_castle": "do castelo", "_ice": "da geleira", "_moss": "das ruínas"}


def variants():
    """Só as variações raras do chão dos quatro temas daqui."""
    for theme, parts in THEMES.items():
        high = stone_floor_var if theme == "_ice" else None
        save_variants(theme, FLOOR_VARS[theme], parts["floor"], NAMES[theme], high)


def main():
    for theme, parts in THEMES.items():
        text = NAMES[theme]
        draw = FLOORS[theme]
        for alt in (0, 1):
            suffix = ("_alt" if alt else "") + theme
            for level, tones in enumerate((parts["floor"], HIGH, HIGHER)):
                label = ("Chão", "Chão alto", "Chão mais alto")[level]
                # O chão alto da geleira é pedra, não gelo: reflexo e trinca
                # de gelo sobre a cor de areia não se liam.
                paint = stone_floor if theme == "_ice" and level else draw
                paint(tones, alt).save(LEVEL_NAMES[level] + suffix, "%s %s, variação %d." % (label, text, alt + 1))
        wall_top(theme, parts["top"]).save("wall" + theme, "Topo da parede %s." % text)
        wall_face(theme, parts).save("wall_face" + theme, "Face de frente da parede %s. Os 24 pixels de baixo são a face." % text)
        wall_side(theme, parts).save("wall_side" + theme, "Face lateral da parede %s. Os 24 pixels da direita são a face." % text)
        cracked_wall(theme, parts).save("cracked_wall" + theme, "Parede rachada %s: só a bomba abre." % text)
        boarded_wall(theme).save("boarded_wall" + theme, "Parede rachada com tábua %s: só a bomba forte abre." % text)
    variants()
    ledge(False).save("ledge", "Face do degrau, 32 de altura.")
    ledge(True).save("tall_ledge", "Face do degrau duplo, 64 de altura, mais escura.")
    ice(False, False).save("ice", "Gelo: topo e face.")
    ice(False, True).save("ice_top", "Gelo: só o topo, para a casa com outro bloco ao sul.")
    ice(True, False).save("thick_ice", "Gelo grosso: topo e face.")
    ice(True, True).save("thick_ice_top", "Gelo grosso: só o topo.")


if __name__ == "__main__":
    main()
