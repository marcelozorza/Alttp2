"""Tema "sky" da Torre suspensa, a dungeon 6 (2026-12-04).

Pedra clara, quase branca, com frisos azul-céu, e o fundo dos buracos com o
céu e nuvens, porque a torre flutua. Gera os tiles do tema com o sufixo
"_sky" (chão em duas variações, chão alto e mais alto, topo e faces da
parede, parede rachada e com tábua, a face do buraco e o fundo do buraco) e
os adornos: a coluna, encostada nas paredes, e as bandeirolas penduradas na
face da parede. As paredes e a laje saem das funções de tools/art/dungeon.py,
com as cores do tema no formato de dungeon.THEMES: o mesmo acabamento de GBA
das outras dungeons, com lajota própria.

Uso, da raiz: python3 tools/art/sky.py && python3 tools/pixel_svg.py
"""

import dungeon
import hole
from canvas import Canvas
from kit import crack

INK = dungeon.INK
S2, S3, S4, S5, S6 = dungeon.S2, dungeon.S3, dungeon.S4, dungeon.S5, dungeon.S6
M4, M5, S45 = dungeon.M4, dungeon.M5, dungeon.S45
B1, B2, B3, B4, B5 = dungeon.B1, dungeon.B2, dungeon.B3, dungeon.B4, dungeon.B5
BM0, BM2 = dungeon.BM0, dungeon.BM2
FUR, WHITE = dungeon.FUR, dungeon.WHITE
R1, R2, Y1 = dungeon.R1, dungeon.R2, dungeon.Y1
T = 32
THEME = "_sky"
# No formato de dungeon.THEMES. Chão de pedra clara, topo da parede azul
# profundo, tijolo um degrau abaixo do chão e a quina, o friso, azul-céu.
# Revisão de 2026-12-05: o chão era quase branco (S6, com luz FUR) e o
# Giorgino, branco, e as nuvenzinhas inimigas sumiam nele; a face tinha o
# mesmo tom do chão. Agora o chão desce um tom (M5) e a face mais um (M4),
# para os três planos de luz serem os das outras dungeons.
FLOOR = (S5, M5, S6, S45, FUR)
PARTS = {
    "floor": FLOOR,
    "top": (B1, BM0),
    "face": {"base": M4, "alt": S45, "light": S5, "joint": S4, "shade": S45},
    "cap": (WHITE, B5, B4, B2),
}


def floor(tones, alt):
    """Lajota clara, a laje com volume das outras dungeons (dungeon.slab). A
    variação 2 tem um losango pequeno incrustado no meio, como o mármore do
    castelo, só que celeste no chão comum. A variação 1 tem um reflexo de
    polimento e dois furinhos. O losango era grande e de azul vivo, e no
    tabuleiro das variações virava uma estampa de losangos que dominava a
    sala (revisão de 2026-12-05): agora é menor e de azul claro."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    dungeon.slab(c, 0, 0, T, T, tones)
    if alt:
        blue = tones is FLOOR
        # Losango: moldura funda, a pedra azul e o miolo, com a luz no alto.
        c.poly([(16, 11), (21, 16), (16, 21), (11, 16)], joint)
        c.poly([(16, 12), (20, 16), (16, 20), (12, 16)], B5 if blue else dark)
        c.poly([(16, 14), (18, 16), (16, 18), (14, 16)], B4 if blue else light)
        c.line(16, 12, 12, 16, WHITE if blue else shine)
        dungeon.pit(c, 6, 25, dark, shine)
    else:
        # Reflexo de polimento: um risco só, curto. Dois riscos em toda
        # segunda casa liam como uma estampa de barras (revisão de 2026-12-05).
        for i in range(5):
            c.px(6 + (4 - i), 5 + i, shine if tones is FLOOR else light)
        dungeon.pit(c, 23, 22, joint, shine)
        dungeon.pit(c, 9, 25, dark, shine)
        dungeon.scratch(c, 19, 11, 3, dark)
    return c


def floor_var(tones, alt):
    """Variações raras da lajota (sorteadas por casa em world/map_view.gd),
    as duas sem losango, para quebrar o tabuleiro de losangos: no tile comum,
    a lajota partida em duas meias lajes desiguais; no alternado, a lajota
    inteira com uma trinca fina e a quina de baixo à esquerda lascada."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        dungeon.slab(c, 0, 0, T, T, tones)
        crack(c, [(18, 3), (21, 8), (19, 12), (24, 16), (23, 20)], dark, shine)
        dungeon.chip(c, 1, 30, tones, True)
        dungeon.pit(c, 9, 9, dark, shine)
    else:
        dungeon.slab(c, 0, 0, T, 13, tones)
        dungeon.slab(c, 0, 13, T, 19, tones)
        for i in range(4):
            c.px(22 + (3 - i), 16 + i, shine if tones is FLOOR else light)
        dungeon.pit(c, 7, 25, dark, shine)
        dungeon.scratch(c, 10, 8, 3, dark)
    return c


def variants():
    """Só as variações raras da lajota, no chão comum, alto e mais alto."""
    dungeon.save_variants(THEME, floor_var, FLOOR, "da torre suspensa")


def sky_rows():
    """Fundo do buraco: céu azul com nuvens que emendam nas quatro bordas,
    para várias casas juntas formarem um céu só."""
    c = Canvas(T, T, B3)
    for y in range(T):
        if y % 9 == 4:
            for x in range(0, T, 5):
                c.px((x + y) % T, y, B4)
    puffs = [(6, 8, 5, 3), (11, 7, 4, 3), (24, 22, 6, 3), (29, 21, 4, 3), (1, 23, 3, 2)]
    for cx, cy, rx, ry in puffs:
        for dx in range(-rx - 1, rx + 2):
            for dy in range(-ry - 1, ry + 2):
                if (dx / (rx + 0.5)) ** 2 + (dy / (ry + 0.5)) ** 2 <= 1.0:
                    c.px((cx + dx) % T, (cy + dy) % T, WHITE if dy < 0 else B5)
    return c


def hole_face(sky):
    """Face do buraco com chão ao norte: a beira clara, a face da pedra da
    torre, que desce até o céu, e o céu embaixo."""
    rows = hole.face_rows()
    colors = {"g": S6, "o": INK, "c": S5, "b": S4, "a": S3, "s": S2}
    c = Canvas(T, T)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if y >= 15:
                c.px(x, y, sky.get(x, y))
            else:
                c.px(x, y, colors[ch])
    return c


def column():
    """Coluna branca de fuste canelado, com capitel e base azuis, encostada
    na parede. 20 de largura e 48 de altura: sobe pela face da parede."""
    c = Canvas(20, 48)
    c.rect(1, 0, 18, 5, B3)
    c.rect(1, 0, 18, 1, B4)
    c.rect(3, 5, 14, 2, S5)
    c.rect(4, 7, 12, 34, S6)
    for x in (6, 9, 12):
        c.rect(x, 8, 1, 32, S5)
    c.rect(4, 7, 1, 34, FUR)
    c.rect(15, 7, 1, 34, S4)
    c.rect(3, 41, 14, 2, S5)
    c.rect(1, 43, 18, 5, B3)
    c.rect(1, 43, 18, 1, B4)
    c.outline(INK)
    return c.crop()


def pennants():
    """Bandeirolas: um cordão com cinco flâmulas triangulares, azul, branca e
    vermelha, que pende em arco da face da parede."""
    c = Canvas(32, 18)
    for x in range(1, 31):
        y = 2 + int(3 * (1 - ((x - 16) / 15.0) ** 2))
        c.px(x, y, S3)
    colors = [B3, WHITE, R2, B4, WHITE]
    for i, x0 in enumerate(range(3, 28, 5)):
        y0 = 2 + int(3 * (1 - ((x0 + 2 - 16) / 15.0) ** 2)) + 1
        c.poly([(x0, y0), (x0 + 4, y0), (x0 + 2, y0 + 7)], colors[i])
    c.outline(INK)
    return c


def main():
    names = "da torre suspensa"
    for alt in (0, 1):
        suffix = ("_alt" if alt else "") + THEME
        floor(FLOOR, alt).save("floor" + suffix, "Chão %s, variação %d. Gerado por tools/art/sky.py." % (names, alt + 1))
        floor(dungeon.HIGH, alt).save("high_floor" + suffix, "Chão alto %s, variação %d. Cor quente." % (names, alt + 1))
        floor(dungeon.HIGHER, alt).save("higher_floor" + suffix, "Chão mais alto %s, variação %d." % (names, alt + 1))
    variants()
    dungeon.wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede %s." % names)
    dungeon.wall_face(THEME, PARTS).save("wall_face" + THEME, "Face de frente da parede %s. Os 24 pixels de baixo são a face." % names)
    dungeon.wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede %s. Os 24 pixels da direita são a face." % names)
    dungeon.cracked_wall(THEME, PARTS).save("cracked_wall" + THEME, "Parede rachada %s: só a bomba abre." % names)
    dungeon.boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua %s: só a bomba forte abre." % names)
    sky = sky_rows()
    sky.save("hole_sky", "Fundo do buraco %s: o céu com nuvens. Gerado por tools/art/sky.py." % names)
    hole_face(sky).save("hole_face" + THEME, "Buraco %s com chão ao norte: beira, face de pedra e o céu." % names)
    column().save("sky_column", "Coluna branca da torre suspensa, encostada na parede.")
    pennants().save("pennants", "Bandeirolas da torre suspensa, penduradas na face da parede.")


if __name__ == "__main__":
    main()
