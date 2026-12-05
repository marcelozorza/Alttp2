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
from dungeon import boarded_wall, cracked_wall, darker, pit, save_variants, wall_face, wall_side, wall_top
from kit import crack, knot, plank

RUST, RUST_LIGHT = "#c85a1e", "#f08c2e"
THEME = "_kennel"
# No formato de dungeon.THEMES. Chão de tábua marrom gasta, topo quase preto
# de ferrugem velha, tijolo de pedra cinza e a quina de ferro enferrujado.
FLOOR = (EM0, E2, EM1, E1, EM1)


def rust_drips(c):
    """Escorridos de ferrugem da quina sobre os tijolos da face: só dois, de
    comprimentos diferentes, no marrom da ferrugem velha, com a ponta laranja
    junto da quina. Seis riscos laranja por casa, iguais em toda casa, viravam
    um pente aceso ao longo da parede (revisão de 2026-12-05)."""
    for x, n in [(6, 5), (23, 8)]:
        c.rect(x, 4, 1, n, E2)
        c.px(x, 4, RUST)
        c.px(x, 4 + n, EM0)
    c.px(24, 5, E1)


PARTS = {
    "floor": FLOOR,
    "top": ("#2a2329", E0),
    "face": {"base": S3, "alt": M1, "light": M2, "joint": S1, "shade": M1},
    # Quina de ferro velho: a beira de cima laranja, o corpo marrom da
    # ferrugem e o brilho só nos rebites. Com o laranja vivo na quina inteira,
    # a moldura acesa era a coisa mais forte da sala (revisão de 2026-12-05).
    "cap": (RUST_LIGHT, RUST, E2, E0),
    "decorate": rust_drips,
}


def planks(tones, alt, rust):
    """Tábuas deitadas de 8 pixels, com as emendas desencontradas e pregos,
    no acabamento de GBA (kit.plank). São gastas: um nó, uma lasca e, na
    variação, uma tábua rachada e, só no chão comum, um prego enferrujado.
    As manchas escuras de pisada, no mesmo lugar a cada duas casas, viravam
    fileiras de borrões em diagonal e saíram (revisão de 2026-12-05)."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    for row in range(4):
        plank(c, row * 8, 8, tones, 5 + row * 11 + alt * 7, 31 + alt * 9, 2)
    if alt:
        crack(c, [(3, 26), (8, 27), (12, 29), (17, 28)], joint, light)
        pit(c, 27, 27, joint, shine)
        if rust:
            # Pregos enferrujados, com a ferrugem escorrida na tábua. Uma
            # mancha grande, repetida em toda segunda casa, virava bolinha.
            # Só um prego, no marrom da ferrugem: dois pregos laranja vivos
            # em toda segunda casa liam como pontos acesos em diagonal.
            x = (5 + 11 + 7 + 3) % T
            c.px(x, 8 + 3, RUST)
            c.px(x + 1, 8 + 4, E2)
    else:
        knot(c, 24, 19, tones)
        # Lasca na beira de uma tábua.
        c.rect(19, 5, 4, 1, joint)
        c.rect(20, 4, 2, 1, dark)
    return c


def planks_var(tones, alt, rust):
    """Variações raras do assoalho (sorteadas por casa em world/map_view.gd):
    no tile comum, uma tábua velha, um degrau mais escura, com a emenda em
    outro lugar e um prego a mais; no alternado, as tábuas com três riscos de
    unha em diagonal, a marca de um cachorro grande."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    for row in range(4):
        old = row == 2 and not alt
        plank(c, row * 8, 8, darker(tones) if old else tones, 13 + row * 9 + alt * 5, 47 + alt * 3, 2)
    if alt:
        for k in range(3):
            x, y = 9 + k * 4, 21 + k
            for i in range(7):
                c.px(x + i, y - i, joint)
                c.px(x + i + 1, y - i, shine)
    else:
        knot(c, 6, 3, tones)
        if rust:
            c.px(27, 19, RUST)
            c.px(28, 20, E2)
    return c


def variants():
    """Só as variações raras do assoalho, no chão comum, alto e mais alto."""
    save_variants(THEME, lambda tones, alt: planks_var(tones, alt, tones is FLOOR), FLOOR, "do canil")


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
    variants()
    wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede do canil.")
    wall_face(THEME, PARTS).save("wall_face" + THEME, "Face de frente da parede do canil, pedra com ferrugem. Os 24 pixels de baixo são a face.")
    wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede do canil. Os 24 pixels da direita são a face.")
    cracked_wall(THEME, PARTS).save("cracked_wall" + THEME, "Parede rachada do canil: só a bomba abre.")
    boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua do canil: só a bomba forte abre.")
    kennel_bars().save("kennel_bars", "Portinhola de canil com grade enferrujada, pendurada na face da parede.")
    # A corrente (chain) vem de tools/art/gba_itens.py: chain() fica só como
    # referência do desenho simples e não é gravada aqui.
    bowl().save("dog_bowl", "Tigela de ração de lata, no chão junto da parede.")
    hole_face()


if __name__ == "__main__":
    main()
