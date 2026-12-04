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
from kit import bricks, crack, dither, mottle, speckle, transpose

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
        "face": {"base": S3, "alt": M1, "light": M2, "joint": S2},
        "cap": (S4, M3, S1),
    },
    "_castle": {
        "floor": (S45, M4, S5, S4, M5),
        "top": (L0, L1),
        "face": {"base": L3, "alt": L2, "light": L4, "joint": L1},
        "cap": (Y1, Y0, L0),
    },
    "_ice": {
        "floor": (F1, FM1, F2, FM0, FM2),
        "top": (B0, B1),
        "face": {"base": BM1, "alt": B2, "light": B3, "joint": BM0},
        "cap": (B5, B4, B1),
    },
    "_moss": {
        "floor": (M3, S4, S45, M2, M4),
        "top": (O0, O1),
        "face": {"base": O3, "alt": O2, "light": O4, "joint": O1},
        "cap": (O5, O4, O0),
    },
}
# Chão alto e mais alto: pedra quente, um degrau mais clara a cada nível.
HIGH = (EM2, E4, EM3, E3, EM3)
HIGHER = (EM3, E5, EM4, E4, EM4)
LEVEL_NAMES = ("floor", "high_floor", "higher_floor")


def slab_edges(c, x, y, w, h, light, joint):
    """Quina de luz em cima e à esquerda e junta embaixo e à direita."""
    c.rect(x, y, w - 1, 1, light)
    c.rect(x, y, 1, h - 1, light)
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


def stone_floor(tones, alt):
    """Pedra crua: uma laje grande por casa, gasta no meio, com furinhos e
    uma lasca na quina."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        for x, y, big in [(6, 7, True), (23, 22, False), (13, 18, False)]:
            pit(c, x, y, dark, shine, big)
        c.rect(1, 29, 30, 2, dark)
        dither(c, 1, 28, 30, 1, dark)
    else:
        worn(c, 13, 14, 9, 7, light, 1)
        for x, y, big in [(22, 25, True), (25, 6, False)]:
            pit(c, x, y, dark, shine, big)
        c.rect(29, 1, 2, 30, dark)
        dither(c, 28, 1, 1, 30, dark)
    slab_edges(c, 0, 0, T, T, shine, joint)
    # Quina de baixo à direita roída.
    c.px(30, 30, joint)
    c.px(29, 30, dark)
    c.px(30, 29, dark)
    return c


def castle_floor(tones, alt):
    """Mármore polido em xadrez: a casa alternada é um tom mais escura e
    leva um losango embutido. Veios finos em diagonal na casa clara."""
    dark, base, light, joint, shine = tones
    if alt:
        c = Canvas(T, T, dark)
        c.poly([(16, 9), (23, 16), (16, 23), (9, 16)], joint)
        c.poly([(16, 10), (22, 16), (16, 22), (10, 16)], light)
        c.poly([(16, 12), (20, 16), (16, 20), (12, 16)], base)
        c.line(16, 10, 10, 16, shine)
        slab_edges(c, 0, 0, T, T, base, joint)
    else:
        c = Canvas(T, T, base)
        worn(c, 21, 10, 8, 6, light, 7)
        for points in [[(4, 13), (8, 9), (11, 8), (15, 3)], [(18, 27), (22, 24), (23, 21), (27, 18)]]:
            crack(c, points, dark)
        slab_edges(c, 0, 0, T, T, shine, joint)
    return c


def ice_floor(tones, alt):
    """Gelo liso: sem lajes. O reflexo corre em diagonal de uma quina à outra
    da casa, e as casas de mesma cor do tabuleiro se tocam pelas quinas, então
    ele atravessa a sala inteira como um risco de luz no vidro. A outra casa
    tem só um reflexo curto e uma trinca."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        for i in range(9):
            c.px(20 - i, 8 + i, light)
            c.px(21 - i, 8 + i, light)
        crack(c, [(8, 20), (11, 23), (10, 26), (13, 28)], joint)
        c.px(12, 23, joint)
        c.px(13, 22, joint)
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
        worn(c, 8, 8, 5, 3, dark, 12)
    return c


def moss_floor(tones, alt):
    """Ruínas: lajes gastas com musgo miúdo nas juntas. As moitas de musgo
    grandes vêm da mancha moss_patch, que o jogo espalha."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        worn(c, 11, 22, 7, 5, dark, 13)
        crack(c, [(22, 2), (24, 6), (21, 9), (23, 13)], joint, shine)
        pit(c, 7, 24, joint, shine, True)
    else:
        worn(c, 18, 13, 9, 7, light, 15)
        pit(c, 9, 22, joint, shine)
        pit(c, 25, 26, joint, shine, True)
    slab_edges(c, 0, 0, T, T, shine, joint)
    # Musgo miúdo na junta de baixo ou da direita.
    if alt:
        c.rect(30, 17, 2, 5, O4)
        c.px(30, 18, O5)
        c.px(29, 19, O4)
        c.px(31, 21, O3)
    else:
        c.rect(12, 30, 6, 2, O4)
        c.rect(13, 29, 3, 1, O4)
        c.px(14, 29, O5)
        c.px(16, 30, O5)
        c.px(12, 31, O3)
    return c


FLOORS = {"": stone_floor, "_castle": castle_floor, "_ice": ice_floor, "_moss": moss_floor}


def wall_top(theme, tones):
    """Topo da parede: o plano mais escuro, quase liso, com um grão largo."""
    base, grain = tones
    c = Canvas(T, T, base)
    for x, y, w in [(5, 6, 3), (22, 10, 2), (12, 19, 2), (26, 25, 3), (4, 27, 2), (17, 2, 2)]:
        c.rect(x, y, w, 1, grain)
    return c


def face_band(theme, parts):
    """Os 24 pixels da face: a pedra da quina do topo (4 linhas, em blocos),
    três fiadas de tijolo e o traço de tinta junto do chão."""
    tones = parts["face"]
    cap_light, cap_base, cap_shadow = parts["cap"]
    c = Canvas(T, 24)
    bricks(c, 0, 4, T, 18, 9, 16, tones, 61)
    # Sombra da quina sobre a primeira fiada.
    c.rect(0, 4, T, 1, tones["joint"])
    dither(c, 0, 5, T, 1, tones["joint"])
    c.rect(0, 0, T, 1, cap_light)
    c.rect(0, 1, T, 2, cap_base)
    c.rect(0, 3, T, 1, cap_shadow)
    for x in (15, 31):
        c.rect(x, 1, 1, 2, cap_shadow if theme != "_castle" else YM0)
    c.rect(0, 22, T, 2, INK)
    if theme == "_moss":
        for x, y, w in [(3, 9, 5), (20, 15, 6), (11, 19, 4)]:
            c.rect(x, y, w, 2, G2)
            c.px(x + 1, y, G3)
            c.px(x + w - 1, y + 2, G2)
            c.px(x + 2, y + 2, G2)
            c.px(x + 2, y + 3, G1)
    if theme == "_ice":
        # Geada escorrendo da quina.
        for x in range(T):
            drop = noise(x // 2, 0, 71) % 4
            for y in range(3, 3 + drop):
                c.px(x, y, B5 if y == 3 else B4)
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
    bricks(c, 0, 2, T, 30, 6, 16, tones, 67)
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
    parede rachada em art/source, que foi retocado à mão."""
    c = load("cracked_wall" + theme)
    c.rect(4, 12, 24, 8, INK)
    c.rect(5, 13, 22, 6, E3)
    c.rect(5, 13, 22, 1, E4)
    c.rect(5, 18, 22, 1, E2)
    for x in (11, 19):
        c.px(x, 15, E2)
        c.px(x + 1, 16, E2)
    for x in (7, 24):
        for y in (14, 17):
            c.px(x, y, S5)
    return c


def ledge(tall):
    """Face do degrau: a pedra quente do chão alto, na sombra. O degrau duplo
    é um tom mais escuro e tem fiadas mais altas."""
    h = 64 if tall else 32
    if tall:
        tones = {"base": E2, "alt": EM0, "light": EM1, "joint": E1, "dark": EM0}
    else:
        tones = {"base": EM1, "alt": E2, "light": E3, "joint": EM0, "dark": E2}
    c = Canvas(T, h)
    bricks(c, 0, 3, T, h - 5, 6 if not tall else 8, 16, tones, 83)
    # Quina de cima: a beira clara do chão alto e a sombra dela.
    c.rect(0, 0, T, 1, E5 if not tall else E4)
    c.rect(0, 1, T, 1, E4 if not tall else EM2)
    c.rect(0, 2, T, 1, tones["joint"])
    dither(c, 0, 3, T, 1, tones["joint"])
    c.rect(0, h - 2, T, 2, INK)
    return c


def locked_door():
    """Porta trancada: tábuas com cintas de ferro e a fechadura dourada."""
    c = Canvas(T, T, E3)
    for x in (0, 8, 16, 24):
        c.rect(x, 0, 1, T, E4)
        c.rect(x + 7, 0, 1, T, E2)
    for y in (4, 24):
        c.rect(0, y, T, 4, S3)
        c.rect(0, y, T, 1, S5)
        c.rect(0, y + 3, T, 1, S2)
        for x in (4, 12, 20, 28):
            c.px(x, y + 1, S6)
    c.rect(11, 10, 10, 12, Y1)
    c.rect(11, 10, 10, 1, Y2)
    c.rect(11, 21, 10, 1, Y0)
    c.frame(10, 9, 12, 14, INK)
    c.rect(15, 13, 2, 2, INK)
    c.rect(14, 12, 4, 3, INK)
    c.rect(15, 15, 2, 4, INK)
    c.frame(0, 0, T, T, INK)
    return c


def boss_door():
    """Porta do chefe: vermelha, com rebites dourados e a fechadura grande."""
    c = Canvas(T, T, R1)
    c.rect(2, 2, 28, 28, R2)
    c.rect(2, 2, 28, 1, R3)
    c.rect(2, 2, 1, 28, R3)
    c.rect(4, 28, 26, 2, R1)
    c.rect(28, 4, 2, 26, R1)
    for x, y in [(4, 4), (26, 4), (4, 26), (26, 26)]:
        c.rect(x, y, 2, 2, Y1)
        c.px(x, y, Y2)
    # Caveira dourada de fechadura.
    c.ellipse(16, 14, 7, 6.5, Y1)
    c.rect(12, 18, 8, 5, Y1)
    c.ellipse(14, 10, 3, 1.5, Y2)
    c.rect(12, 13, 3, 3, INK)
    c.rect(17, 13, 3, 3, INK)
    c.rect(15, 17, 2, 2, INK)
    for x in (13, 16, 19):
        c.rect(x, 21, 1, 2, INK)
    c.frame(0, 0, T, T, INK)
    return c


def gate_door():
    """Grade de ferro: barras em pé sobre o vão escuro."""
    c = Canvas(T, T, S0)
    for x in (2, 8, 14, 20, 26):
        c.rect(x, 0, 4, T, S4)
        c.rect(x, 0, 1, T, S5)
        c.rect(x + 3, 0, 1, T, S3)
    for y in (4, 24):
        c.rect(0, y, T, 4, S4)
        c.rect(0, y, T, 1, S6)
        c.rect(0, y + 3, T, 1, S2)
    c.rect(0, 0, T, 1, INK)
    c.rect(0, 31, T, 1, INK)
    return c


def ice(thick, top_only):
    """Bloco de gelo: o topo claro e, na frente, a face com brilhos. O gelo
    grosso é o mesmo desenho, dois tons mais escuro, para mostrar que a chama
    comum não basta. Ele tinha cristais brancos e o topo da cor da face do
    gelo comum, e Marcelo não entendeu do que se tratava (2026-11-11): "tem
    que ser como o primeiro, mas mais escuro"."""
    top, face, deep, shine = (B5, B4, B3, WHITE) if not thick else (B3, B2, B1, B5)
    c = Canvas(T, T, top)
    for x, y, n in [(4, 6, 4), (20, 4, 3)]:
        for i in range(n):
            c.px(x + i, y - (i // 2), shine)
    if top_only:
        return c
    c.rect(0, 11, T, 21, face)
    c.rect(0, 10, T, 1, shine)
    for x, y, n in [(4, 26, 9), (7, 27, 9), (20, 22, 5)]:
        for i in range(n):
            c.px(x + i, y - i, top)
    for x in (13, 25):
        c.rect(x, 13, 1, 17, deep)
    c.rect(0, 30, T, 1, deep)
    c.rect(0, 31, T, 1, INK)
    return c


def main():
    names = {"": "da pedra", "_castle": "do castelo", "_ice": "da geleira", "_moss": "das ruínas"}
    for theme, parts in THEMES.items():
        text = names[theme]
        draw = FLOORS[theme]
        for alt in (0, 1):
            suffix = ("_alt" if alt else "") + theme
            for level, tones in enumerate((parts["floor"], HIGH, HIGHER)):
                label = ("Chão", "Chão alto", "Chão mais alto")[level]
                draw(tones, alt).save(LEVEL_NAMES[level] + suffix, "%s %s, variação %d." % (label, text, alt + 1))
        wall_top(theme, parts["top"]).save("wall" + theme, "Topo da parede %s." % text)
        wall_face(theme, parts).save("wall_face" + theme, "Face de frente da parede %s. Os 24 pixels de baixo são a face." % text)
        wall_side(theme, parts).save("wall_side" + theme, "Face lateral da parede %s. Os 24 pixels da direita são a face." % text)
        cracked_wall(theme, parts).save("cracked_wall" + theme, "Parede rachada %s: só a bomba abre." % text)
        boarded_wall(theme).save("boarded_wall" + theme, "Parede rachada com tábua %s: só a bomba forte abre." % text)
    ledge(False).save("ledge", "Face do degrau, 32 de altura.")
    ledge(True).save("tall_ledge", "Face do degrau duplo, 64 de altura, mais escura.")
    locked_door().save("locked_door", "Porta trancada, uma casa.")
    boss_door().save("boss_door", "Porta do chefe, uma casa.")
    gate_door().save("gate_door", "Grade que o interruptor abre, uma casa.")
    ice(False, False).save("ice", "Gelo: topo e face.")
    ice(False, True).save("ice_top", "Gelo: só o topo, para a casa com outro bloco ao sul.")
    ice(True, False).save("thick_ice", "Gelo grosso: topo e face.")
    ice(True, True).save("thick_ice_top", "Gelo grosso: só o topo.")


if __name__ == "__main__":
    main()
