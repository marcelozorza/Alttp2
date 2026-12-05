"""Cenário do moinho dos ventos, a dungeon 5: madeira clara e pedra.

O chão é de tábuas de assoalho, com as juntas desencontradas e os pregos, no
lugar das lajes: a madeira média no chão comum e as mais claras nos chãos
alto e mais alto, a mesma regra de cor quente dos outros temas. As paredes
são de pedra clara com a quina de viga de madeira, no acabamento de GBA das
outras dungeons: as cores do tema ficam no formato de dungeon.THEMES e as
tábuas saem de kit.plank. Os adornos são a engrenagem e a janela de céu na
face da parede, o saco de farinha no chão e a farinha espalhada pelo
assoalho. Reaproveita as funções de tools/art/dungeon.py para a parede, a
parede rachada e a de tábua.

Uso: python3 tools/art/windmill.py && python3 tools/pixel_svg.py
"""

import math

from canvas import Canvas

import dungeon
from dungeon import E1, E2, E3, E4, E5, EM1, EM2, FUR, INK, M1, M3, S2, S4, S45, S5, S6, T
from dungeon import darker
from kit import knot, plank

THEME = "_windmill"
B3, B4, B5 = "#3b7bdc", "#6cc3f2", "#c6efff"
WHITE = "#ffffff"
# No formato de dungeon.THEMES. Assoalho de madeira média, topo de pedra
# escura, tijolo de pedra clara e a quina de viga de madeira.
FLOOR = (EM1, E3, EM2, E2, EM2)
PARTS = {
    "floor": FLOOR,
    "top": (S2, M1),
    "face": {"base": S4, "alt": M3, "light": S45, "joint": S2, "shade": M3},
    "cap": (E5, E4, E3, E1),
}
# Tábuas largas de assoalho: três por casa.
BOARDS = ((0, 11), (11, 10), (21, 11))


def planks(tones, alt):
    """Tábuas largas de assoalho, três por casa, no acabamento de GBA
    (kit.plank): a emenda das pontas desencontrada, um prego de cada lado
    dela, veios e um nó, em lugares diferentes nas duas variações."""
    c = Canvas(T, T, tones[1])
    for row, (y, h) in enumerate(BOARDS):
        plank(c, y, h, tones, 5 + row * 11 + alt * 16, 17 + alt * 5)
    if alt:
        knot(c, 20, 5, tones)
    else:
        knot(c, 9, 26, tones)
    return c


def planks_var(tones, alt):
    """Variações raras do assoalho (sorteadas por casa em world/map_view.gd):
    no tile comum, um remendo, um pedaço curto de tábua mais escura pregado
    no meio da tábua de cima; no alternado, a tábua do meio com um nó grande
    e uma fenda comprida ao longo do veio."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    for row, (y, h) in enumerate(BOARDS):
        plank(c, y, h, tones, 9 + row * 13 + alt * 6, 61 + alt * 4)
    if alt:
        y = BOARDS[1][0]
        c.rect(4, y + 5, 12, 1, joint)
        c.rect(5, y + 6, 9, 1, light)
        knot(c, 21, y + 3, tones)
        c.px(20, y + 4, dark)
        c.px(25, y + 2, dark)
    else:
        # Remendo: um pedaço de tábua mais escura entre duas juntas, com um
        # prego em cada ponta, sem a quina de luz das tábuas inteiras.
        y, h = BOARDS[2]
        patch = darker(tones)
        c.rect(6, y + 1, 15, h - 3, patch[1])
        c.rect(6, y + 1, 15, 1, patch[2])
        c.rect(5, y, 1, h - 1, joint)
        c.rect(21, y, 1, h - 1, joint)
        for x in (8, 18):
            c.px(x, y + h // 2 - 1, joint)
            c.px(x, y + h // 2, shine)
    return c


def variants():
    """Só as variações raras do assoalho, no chão comum, alto e mais alto."""
    dungeon.save_variants(THEME, planks_var, FLOOR, "do moinho")


def gear():
    """Engrenagem de madeira pregada na face da parede, 24 por 24."""
    c = Canvas(24, 24)
    for k in range(8):
        a = k * math.pi / 4
        x, y = 12 + 9.5 * math.cos(a), 12 + 9.5 * math.sin(a)
        c.ellipse(x, y, 2.5, 2.5, E2)
    c.ellipse(12, 12, 9, 9, E3)
    c.ellipse(11, 11, 7, 7, E4)
    c.ellipse(12, 12, 4, 4, E2)
    c.ellipse(12, 12, 2, 2, S2)
    for x, y in [(12, 5), (5, 12), (19, 12), (12, 19)]:
        c.px(x, y, E1)
    c.outline(INK)
    return c


def window():
    """Janela de céu na parede, com uma nuvem, 22 por 20."""
    c = Canvas(22, 20, E2)
    c.rect(2, 2, 18, 16, B4)
    c.rect(2, 2, 18, 5, B3)
    c.ellipse(8, 12, 4, 2.5, B5)
    c.ellipse(12, 11, 4, 3, WHITE)
    c.ellipse(15, 13, 3, 2, B5)
    c.rect(10, 2, 2, 16, E3)
    c.rect(2, 9, 18, 2, E3)
    c.rect(0, 0, 22, 1, E4)
    c.rect(0, 19, 22, 1, E1)
    c.frame(0, 0, 22, 20, INK)
    return c


def flour_sack():
    """Saco de farinha amarrado na boca, encostado na parede, 18 por 22."""
    c = Canvas(18, 22)
    c.ellipse(9, 14, 8, 7.5, S5)
    c.ellipse(8, 12, 6, 5, S6)
    c.rect(5, 6, 8, 4, S5)
    c.rect(6, 4, 6, 2, E3)
    c.rect(5, 2, 3, 3, S6)
    c.rect(10, 2, 3, 3, S5)
    c.ellipse(9, 20, 7, 1.5, S4)
    # Estampa de espiga na frente.
    c.rect(9, 11, 1, 7, E3)
    for y in (12, 14, 16):
        c.px(8, y, E4)
        c.px(10, y - 1, E4)
    c.outline(INK)
    return c


def flour_dust():
    """Farinha espalhada pelo assoalho, uma mancha clara de pontos."""
    c = Canvas(T, T)
    spots = [(9, 12), (11, 13), (13, 12), (10, 15), (14, 16), (17, 14), (20, 18), (8, 18),
             (12, 19), (16, 20), (22, 15), (6, 14), (15, 10)]
    for i, (x, y) in enumerate(spots):
        c.px(x, y, FUR if i % 3 else S6)
    c.rect(11, 15, 3, 2, FUR)
    c.rect(15, 17, 2, 1, S6)
    return c


def hole_face():
    """Buraco com chão ao norte, no tema: a beira de tábua e a terra."""
    lines = [
        "# Buraco com chão ao norte: beira, face de terra e fundo. Gerado por tools/art/windmill.py.",
        "paleta",
        "g " + E4,
        "o " + INK,
        "c #8a5a3c",
        "b #5c4232",
        "a #3b2530",
        "s #2a2329",
        "k #0e0b0d",
        "d #1b1926",
        "usa hole_face",
    ]
    (dungeon.load.__globals__["SOURCE"] / ("hole_face" + THEME + ".txt")).write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main():
    text = "do moinho"
    for alt in (0, 1):
        suffix = ("_alt" if alt else "") + THEME
        planks(FLOOR, alt).save("floor" + suffix, "Chão %s, tábuas, variação %d." % (text, alt + 1))
        planks(dungeon.HIGH, alt).save("high_floor" + suffix, "Chão alto %s, variação %d. Tábua clara." % (text, alt + 1))
        planks(dungeon.HIGHER, alt).save("higher_floor" + suffix, "Chão mais alto %s, variação %d." % (text, alt + 1))
    variants()
    dungeon.wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede %s." % text)
    dungeon.wall_face(THEME, PARTS).save("wall_face" + THEME, "Face de frente da parede %s. Os 24 pixels de baixo são a face." % text)
    dungeon.wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede %s. Os 24 pixels da direita são a face." % text)
    dungeon.cracked_wall(THEME, PARTS).save("cracked_wall" + THEME, "Parede rachada %s: só a bomba abre." % text)
    dungeon.boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua %s: só a bomba forte abre." % text)
    hole_face()
    gear().save("gear", "Engrenagem de madeira na face da parede do moinho.")
    window().save("sky_window", "Janela de céu na face da parede do moinho.")
    flour_sack().save("flour_sack", "Saco de farinha encostado na parede do moinho.")
    flour_dust().save("flour_dust", "Farinha espalhada pelo assoalho do moinho.")


if __name__ == "__main__":
    main()
