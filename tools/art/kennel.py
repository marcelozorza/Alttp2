"""Tema do canil abandonado, a dungeon 4 (2026-12-04): pedra e ferrugem.

Chão de tábuas gastas, marrons, com pregos, e a variação com uma tábua
rachada e pregos enferrujados. Chão alto e mais alto nos tons quentes de
sempre, na mesma tábua, para a leitura de altura ser a das outras dungeons.
Parede de pedra cinza com a quina de ferro enferrujado, de onde a ferrugem
escorre sobre os tijolos, e o topo escuro. As paredes saem das funções de
tools/art/dungeon.py, com as cores do tema no formato de dungeon.THEMES, e
as tábuas de kit.plank: o mesmo acabamento de GBA das outras dungeons. A
face do buraco troca de paleta com "usa". Adornos: a grade de canil e a
corrente penduradas na face da parede, e a tigela de ração no chão (os ossos
pelo chão são os da pedra, bones_pile).

Uso, da raiz: python3 tools/art/kennel.py && python3 tools/pixel_svg.py
"""

from canvas import SOURCE, Canvas
from dungeon import E0, E1, E2, E3, EM0, EM1, HIGH, HIGHER, INK, M1, M2, S1, S3, S4, S5, S6, T
from dungeon import boarded_wall, cracked_wall, pit, wall_face, wall_side, wall_top, worn
from kit import crack, knot, plank

RUST, RUST_LIGHT = "#c85a1e", "#f08c2e"
THEME = "_kennel"
# No formato de dungeon.THEMES. Chão de tábua marrom gasta, topo quase preto
# de ferrugem velha, tijolo de pedra cinza e a quina de ferro enferrujado.
FLOOR = (EM0, E2, EM1, E1, EM1)


def rust_drips(c):
    """Escorridos de ferrugem da quina sobre os tijolos da face."""
    for x, n in [(5, 6), (6, 3), (13, 3), (22, 9), (23, 5), (28, 4)]:
        c.rect(x, 4, 1, n, RUST)
        c.px(x, 4 + n, EM0)
    c.px(22, 6, RUST_LIGHT)
    c.px(5, 5, RUST_LIGHT)


PARTS = {
    "floor": FLOOR,
    "top": ("#2a2329", E0),
    "face": {"base": S3, "alt": M1, "light": M2, "joint": S1, "shade": M1},
    "cap": (RUST_LIGHT, RUST_LIGHT, RUST, E0),
    "decorate": rust_drips,
}


def planks(tones, alt, rust):
    """Tábuas deitadas de 8 pixels, com as emendas desencontradas e pregos,
    no acabamento de GBA (kit.plank). São gastas: manchas escuras de pisada,
    um nó e, na variação, uma tábua rachada e, só no chão comum, dois pregos
    enferrujados."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    for row in range(4):
        plank(c, row * 8, 8, tones, 5 + row * 11 + alt * 7, 31 + alt * 9, 2)
    if alt:
        worn(c, 23, 12, 4, 2, dark, 47)
        crack(c, [(3, 26), (8, 27), (12, 29), (17, 28)], joint, light)
        pit(c, 27, 27, joint, shine)
        if rust:
            # Pregos enferrujados, com a ferrugem escorrida na tábua. Uma
            # mancha grande, repetida em toda segunda casa, virava bolinha.
            for row in (1, 2):
                x = (5 + row * 11 + 7 + 3) % T
                c.px(x, row * 8 + 3, RUST)
                c.px(x + 1, row * 8 + 3, RUST)
                c.px(x + 1, row * 8 + 4, RUST)
    else:
        worn(c, 9, 12, 4, 2, dark, 41)
        knot(c, 24, 19, tones)
        # Lasca na beira de uma tábua.
        c.rect(19, 5, 4, 1, joint)
        c.rect(20, 4, 2, 1, dark)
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
        planks(FLOOR, alt, True).save("floor" + suffix, "Chão do canil, tábuas gastas, variação %d." % (alt + 1))
        planks(HIGH, alt, False).save("high_floor" + suffix, "Chão alto do canil, variação %d. Cor quente." % (alt + 1))
        planks(HIGHER, alt, False).save("higher_floor" + suffix, "Chão mais alto do canil, variação %d." % (alt + 1))
    wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede do canil.")
    wall_face(THEME, PARTS).save("wall_face" + THEME, "Face de frente da parede do canil, pedra com ferrugem. Os 24 pixels de baixo são a face.")
    wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede do canil. Os 24 pixels da direita são a face.")
    cracked_wall(THEME, PARTS).save("cracked_wall" + THEME, "Parede rachada do canil: só a bomba abre.")
    boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua do canil: só a bomba forte abre.")
    kennel_bars().save("kennel_bars", "Portinhola de canil com grade enferrujada, pendurada na face da parede.")
    chain().save("chain", "Corrente pendurada na face da parede, com a argola.")
    bowl().save("dog_bowl", "Tigela de ração de lata, no chão junto da parede.")
    hole_face()


if __name__ == "__main__":
    main()
