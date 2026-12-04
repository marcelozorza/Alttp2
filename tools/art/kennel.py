"""Tema do canil abandonado, a dungeon 4 (2026-12-04): pedra e ferrugem.

Chão de tábuas gastas, marrons, com pregos, e a variação com uma tábua
rachada e uma mancha de ferrugem. Chão alto e mais alto nos tons quentes de
sempre, na mesma tábua, para a leitura de altura ser a das outras dungeons.
Parede de pedra cinza com escorridos de ferrugem embaixo do friso e o topo
escuro de ferrugem. A face do buraco troca de paleta com "usa". Adornos:
a grade de canil e a corrente penduradas na face da parede, e a tigela de
ração no chão (os ossos pelo chão são os da pedra, bones_pile).

Uso, da raiz: python3 tools/art/kennel.py && python3 tools/pixel_svg.py
"""

from canvas import SOURCE, Canvas
from dungeon import E0, E1, E2, E3, HIGH, HIGHER, INK, S2, S3, S4, S5, S6, T
from dungeon import boarded_wall, bricks, cracked_wall, wall_top

RUST, RUST_LIGHT = "#c85a1e", "#f08c2e"
THEME = "_kennel"
FLOOR = (E2, E3, E1)
TOP = ("#2a2329", E0)
FACE = (S3, S4, S2, RUST)


def planks(tones, alt):
    """Tábuas deitadas de 8 pixels, com as emendas desencontradas, pregos e,
    na variação, uma tábua rachada e uma mancha de ferrugem."""
    base, light, dark = tones
    c = Canvas(T, T, base)
    for row in range(4):
        y = row * 8
        c.rect(0, y, T, 1, light)
        c.rect(0, y + 7, T, 1, dark)
        seam = (5 + row * 11 + alt * 7) % T
        c.rect(seam, y, 1, 8, dark)
        c.px(seam + 2, y + 3, INK)
        c.px(seam - 3, y + 3, INK)
        # Veio da madeira.
        c.rect((seam + 9) % 26, y + 4, 5, 1, dark)
    if alt:
        c.line(18, 9, 24, 14, dark)
        c.rect(6, 19, 4, 3, RUST)
        c.rect(7, 20, 2, 1, RUST_LIGHT)
    return c


def wall_face():
    c = wall_top(TOP)
    bricks(c, "", FACE, 0, 10, T, 21, 7, 16)
    c.rect(0, 8, T, 2, RUST)
    c.rect(0, 9, T, 1, RUST_LIGHT)
    # Escorridos de ferrugem do friso.
    for x, n in [(5, 6), (13, 3), (22, 9), (27, 4)]:
        c.rect(x, 10, 1, n, RUST)
        c.px(x, 10 + n, E1)
    c.rect(0, 31, T, 1, INK)
    return c


def wall_side():
    brick, light, joint, trim = FACE
    c = wall_top(TOP)
    c.rect(10, 0, 21, T, brick)
    col = 0
    for x in range(10, 31, 7):
        c.rect(x, 0, 1, T, light)
        c.rect(x + 6, 0, 1, T, joint)
        for y in range((col % 2) * 8, T, 16):
            c.rect(x, y, 7, 1, joint)
        col += 1
    c.rect(8, 0, 2, T, trim)
    c.rect(9, 0, 1, T, RUST_LIGHT)
    for y, n in [(4, 5), (19, 7)]:
        c.rect(10, y, n, 1, RUST)
    c.rect(31, 0, 1, T, INK)
    return c


def kennel_bars():
    """Portinhola de canil com grade de ferro enferrujada, presa na face."""
    w, h = 20, 22
    c = Canvas(w, h)
    c.rect(0, 0, w, h, INK)
    c.rect(1, 1, w - 2, h - 2, "#0e0b0d")
    for x in range(3, w - 2, 4):
        c.rect(x, 1, 2, h - 2, S4)
        c.rect(x, 1, 1, h - 2, S5)
    for y in (4, h - 6):
        c.rect(1, y, w - 2, 2, S3)
        c.rect(1, y, w - 2, 1, S5)
    for x, y in [(7, 6), (11, 13), (3, 15), (15, 3)]:
        c.rect(x, y, 2, 2, RUST)
    c.rect(w - 4, 9, 3, 4, RUST)
    c.px(w - 3, 10, RUST_LIGHT)
    return c


def chain():
    """Corrente pendurada num gancho, com a argola aberta na ponta."""
    w, h = 10, 28
    c = Canvas(w, h)
    c.rect(3, 0, 4, 2, S3)
    c.rect(3, 0, 4, 1, S5)
    for i, y in enumerate(range(2, 22, 4)):
        if i % 2 == 0:
            c.frame(3, y, 4, 5, S4)
            c.px(3, y, S6)
        else:
            c.rect(4, y, 2, 5, S3)
            c.px(4, y, S5)
    c.frame(1, 21, 8, 7, S4)
    c.rect(1, 21, 8, 1, S5)
    c.px(7, 25, RUST)
    c.outline(INK)
    return c


def bowl():
    """Tigela de ração de lata, vazia e amassada."""
    w, h = 20, 10
    c = Canvas(w, h)
    c.ellipse(10, 4, 9, 3.5, S5)
    c.ellipse(10, 4, 7, 2.5, S3)
    c.poly([(2, 5), (18, 5), (16, 9), (4, 9)], S4)
    c.rect(4, 6, 12, 1, S5)
    c.rect(12, 7, 3, 2, RUST)
    c.px(6, 3, E3)
    c.px(9, 4, E2)
    c.outline(INK)
    return c


def hole_face():
    colors = {"g": E3, "o": INK, "c": E2, "b": E1, "a": E0, "s": "#2a2329", "k": "#0e0b0d", "d": "#1b1926"}
    lines = ["# Buraco com chão ao norte, no canil: beira de tábua e terra. Gerado por tools/art/kennel.py.", "paleta"]
    lines += ["%s %s" % kv for kv in colors.items()]
    lines.append("usa hole_face")
    (SOURCE / "hole_face_kennel.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    for alt in (0, 1):
        suffix = ("_alt" if alt else "") + THEME
        planks(FLOOR, alt).save("floor" + suffix, "Chão do canil, tábuas gastas, variação %d." % (alt + 1))
        planks(HIGH, alt).save("high_floor" + suffix, "Chão alto do canil, variação %d. Cor quente." % (alt + 1))
        planks(HIGHER, alt).save("higher_floor" + suffix, "Chão mais alto do canil, variação %d." % (alt + 1))
    wall_top(TOP).save("wall" + THEME, "Topo da parede do canil.")
    wall_face().save("wall_face" + THEME, "Face de frente da parede do canil, pedra com ferrugem. Os 24 pixels de baixo são a face.")
    wall_side().save("wall_side" + THEME, "Face lateral da parede do canil. Os 24 pixels da direita são a face.")
    cracked_wall(THEME, TOP, FACE).save("cracked_wall" + THEME, "Parede rachada do canil: só a bomba abre.")
    boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua do canil: só a bomba forte abre.")
    kennel_bars().save("kennel_bars", "Portinhola de canil com grade enferrujada, pendurada na face da parede.")
    chain().save("chain", "Corrente pendurada na face da parede, com a argola.")
    bowl().save("dog_bowl", "Tigela de ração de lata, no chão junto da parede.")
    hole_face()


if __name__ == "__main__":
    main()
