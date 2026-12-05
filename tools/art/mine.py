"""Tema da Mina Funda, a dungeon 7, no acabamento de GBA das outras dungeons
(2026-12-05). Guia: as folhas do Magnific em
/mnt/project-files/dungeons-gba/magnific/mina/ (mina_a.png e mina_b.png),
só como referência: tudo é desenhado aqui, na grade de 32 pixels.

Chão de terra batida, um degrau mais claro que a parede, com manchas largas
de tons vizinhos, grãos e pedrinhas cinza de sombra embaixo. O chão alto e o
mais alto são a mesma terra nos tons quentes de sempre, para a leitura de
altura ser a das outras dungeons. A parede é rocha escavada: a face tem
blocos de pedra marrom em lascas (cada bloco com a faceta de cima à esquerda
na luz e a fenda funda embaixo à direita), sob a quina de uma viga de
madeira com pregos, e o topo é quase preto. As cores ficam no formato de
dungeon.THEMES e a parede sai das funções de tools/art/dungeon.py, com a
chave "decorate" trocando os tijolos pela rocha. A face do buraco troca de
paleta com "usa".

Adornos: a lanterna de mineiro acesa na face da parede, o escoramento de
madeira (dois esteios, a travessa e as mãos-francesas), o monte de minério
com pepitas de ouro e duas pontas de ametista, o vagonete cheio, o trecho
de trilho e o cascalho espalhado pelo chão. A toupeira, chefe da mina, é de
tools/art/gba_drill_mole.py e não sai daqui.

Uso, da raiz: python3 tools/art/mine.py && python3 tools/pixel_svg.py
"""

from canvas import SOURCE, Canvas, noise
from dungeon import E0, E1, E2, E3, E4, EM0, EM1, HIGH, HIGHER, INK, S2, S3, S4, S5, S6, T, Y0, Y1, Y2
from dungeon import P2, P3, P4, WHITE, wall_face, wall_side, wall_top
from kit import dither, speckle

THEME = "_mine"
NIGHT = "#2a2329"
BLACK = "#0e0b0d"
S1 = "#262335"
# No formato de dungeon.THEMES. Terra batida clara, topo quase preto, rocha
# marrom na face e a quina de viga de madeira.
FLOOR = (E2, EM1, E3, EM0, E4)
ROCK = {"crevice": NIGHT, "shade": E0, "base": E1, "lit": EM0, "edge": E2}

# Centros dos blocos de rocha da face, em x de 0 a 31 (o desenho se repete de
# 32 em 32) e y de 4 a 21. Blocos largos e baixos, como rocha cortada.
ROCK_SEEDS = [(3, 6), (13, 5), (24, 7), (30, 4), (8, 12), (19, 13), (28, 14), (2, 18), (13, 19), (23, 20), (31, 19)]


def rock_owner(x, y):
    best, owner = 1e9, 0
    for i, (sx, sy) in enumerate(ROCK_SEEDS):
        dx = min(abs(x - sx), T - abs(x - sx))
        d = dx * dx + 2.2 * (y - sy) ** 2 + (noise(x, y, 29 + i) % 3)
        if d < best:
            best, owner = d, i
    return owner


def rock_face(c):
    """Troca os tijolos da face (linhas 4 a 21) pelos blocos de rocha, e
    escurece a quina da viga com os veios e os pregos da madeira."""
    owner = {(x, y): rock_owner(x, y) for x in range(-2, T + 2) for y in range(2, 24)}

    def own(x, y):
        return owner[(x % T, y)]

    for y in range(4, 22):
        for x in range(T):
            me = own(x, y)
            sx, sy = ROCK_SEEDS[me]
            dx = (x - sx + T // 2) % T - T // 2
            if own(x + 1, y) != me or own(x, y + 1) != me:
                color = ROCK["crevice"]
            elif own(x - 1, y) != me or own(x, y - 1) != me:
                color = ROCK["edge"]
            elif own(x + 2, y) != me or own(x, y + 2) != me:
                color = ROCK["shade"]
            elif dx + 1.6 * (y - sy) < -2:
                color = ROCK["lit"]
            else:
                color = ROCK["base"]
            c.px(x, y, color)
    # Grãos de terra na rocha.
    speckle(c, 0, 5, T, 16, E0, 37, 4, only=ROCK["base"])
    speckle(c, 0, 5, T, 16, E1, 41, 6, only=ROCK["lit"])
    # Sombra da viga sobre a rocha.
    c.rect(0, 4, T, 1, ROCK["crevice"])
    dither(c, 0, 5, T, 1, ROCK["shade"])
    # Viga: veios de sombra e um prego de ferro em cada peça.
    for x, n in [(6, 5), (22, 4), (12, 3), (27, 3)]:
        c.rect(x, 2, n, 1, E2)
    for x in (9, 25):
        c.px(x, 1, S5)
        c.px(x + 1, 1, S3)
        c.px(x, 2, S2)


PARTS = {
    "floor": FLOOR,
    "top": (NIGHT, E0),
    "face": {"base": E1, "alt": EM0, "light": E2, "joint": NIGHT, "shade": E0},
    "cap": (E4, E3, EM1, E0),
    "decorate": rock_face,
}


def pebble(c, x, y, big, tones):
    """Pedrinha cinza com a luz no alto à esquerda e a sombra na terra."""
    dark = tones[0]
    if big:
        c.rect(x, y, 3, 2, S4)
        c.px(x, y, S5)
        c.px(x + 1, y, S5)
        c.px(x + 2, y + 1, S3)
        c.rect(x + 1, y + 2, 3, 1, dark)
        c.px(x + 3, y + 1, dark)
    else:
        c.px(x, y, S5)
        c.px(x + 1, y, S4)
        c.px(x + 1, y + 1, dark)


def earth(tones, alt):
    """Terra batida, calma como as lajes das outras dungeons: a base lisa,
    poucas manchas largas de sombra com a beira em xadrez, grãos soltos e
    três ou quatro pedrinhas, em lugares diferentes nas duas variações. A
    junta da casa é só um pontilhado de sombra à direita e embaixo, para a
    grade se ler de leve. Sulco e pegada em toda casa viravam estampa e
    saíram."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    # Uma mancha de terra pisada: só o xadrez de sombra, sem miolo cheio.
    for cx, cy, rx, ry in [(10, 19, 6, 3)] if alt else [(21, 9, 5, 2)]:
        for y in range(cy - ry - 1, cy + ry + 2):
            for x in range(cx - rx - 1, cx + rx + 2):
                d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 + (noise(x, y, 5 + alt) - 50) / 200.0
                if d < 1.0 and (x + y) % 2 == 0:
                    c.px(x % T, y % T, dark)
    speckle(c, 0, 0, T, T, dark, 21 + alt, 2, only=base)
    speckle(c, 0, 0, T, T, light, 27 + alt, 1, only=base)
    dither(c, 0, T - 1, T, 1, dark)
    dither(c, T - 1, 0, 1, T, dark)
    if alt:
        for x, y, big in [(22, 5, False), (25, 21, True), (8, 25, False)]:
            pebble(c, x, y, big, tones)
    else:
        for x, y, big in [(6, 8, True), (24, 12, False), (14, 25, False)]:
            pebble(c, x, y, big, tones)
    return c


def lantern():
    """Lanterna de mineiro acesa: argola, tampa de ferro em cone, o vidro
    amarelo com as barras e a chama branca, e a base de ferro. 14 por 22."""
    c = Canvas(14, 22)
    c.rows(
        1,
        1,
        [
            "....ddd.....",
            "...d...d....",
            "....dld.....",
            "...dlld.....",
            "..dlmmmdd...",
            ".dlmmmmmmd..",
            ".dddddddddd.",
            ".dyyyyyyyd..",
            ".dyhhyyyyd..",
            ".dyhwhyyod..",
            ".dhwwwhyod..",
            ".dhwwwhyod..",
            ".dyhwhyyod..",
            ".dyyhyyyod..",
            ".dyyyyyood..",
            ".dddddddddd.",
            "..mllmmmmd..",
            "...dmmmdd...",
            "....ddd.....",
        ],
        {"d": S2, "m": S3, "l": S4, "y": Y1, "h": Y2, "w": WHITE, "o": Y0},
    )
    # Barra do meio da grade, na frente do vidro.
    c.rect(6, 9, 1, 2, S3)
    c.rect(6, 15, 1, 2, S3)
    c.outline(INK)
    return c


def beam():
    """Escoramento de madeira: dois esteios, a travessa no alto com os
    parafusos e as mãos-francesas nos cantos. Luz à esquerda e em cima, a
    madeira com veios. 30 por 40, a base na base da face da parede."""
    c = Canvas(30, 40)
    wood = {"s": E4, "l": E3, "b": E2, "d": EM0, "k": E1}
    # Esteios.
    for x in (2, 22):
        c.rect(x, 7, 6, 32, E2)
        c.rect(x, 7, 1, 32, E3)
        c.rect(x + 1, 7, 1, 32, EM1)
        c.rect(x + 4, 7, 1, 32, EM0)
        c.rect(x + 5, 7, 1, 32, E1)
        for y, n in [(12, 5), (21, 7), (31, 4)]:
            c.rect(x + 2 + (y % 2), y, 1, n, EM0)
        # Pé enterrado: a terra na base.
        c.rect(x, 36, 6, 3, E1)
        c.rect(x, 36, 6, 1, EM0)
    # Mãos-francesas: cunhas de madeira nos cantos de dentro, com a beira
    # de baixo na luz da tábua e a sombra junto da travessa.
    for i in range(4):
        c.rect(8, 8 + i, 4 - i, 1, E2)
        c.px(8 + 3 - i, 8 + i, E3)
        c.rect(18 + i, 8 + i, 4 - i, 1, EM0)
        c.px(18 + i, 8 + i, E3)
    c.rect(8, 8, 4, 1, E1)
    c.rect(18, 8, 4, 1, E1)
    # Travessa.
    c.rows(
        1,
        1,
        [
            "ssssssssssssssssssssssssssss",
            "llllllllllllllllllllllllllll",
            "lbbbbbbddbbbbbbbbbbbbbbbbbbd",
            "lbbbbbbbbbbbbbbbddddbbbbbbbd",
            "lbbbbbbbbbbbbbbbbbbbbbbbbbbd",
            "dddddddddddddddddddddddddddd",
            "kkkkkkkkkkkkkkkkkkkkkkkkkkkk",
        ],
        wood,
    )
    for x in (4, 25):
        c.px(x, 3, S6)
        c.px(x + 1, 3, S4)
        c.px(x, 4, S3)
        c.px(x + 1, 4, S2)
    c.outline(INK)
    return c


def ore():
    """Monte de minério: um bloco de pedra cinza com as facetas lascadas (a
    de cima à esquerda na luz), veios de ouro brilhando e duas pontas de
    ametista saindo do alto. 24 por 18."""
    c = Canvas(24, 18)
    c.rows(
        1,
        1,
        [
            "...........w............",
            "..........pPq...........",
            "......w...pPq...........",
            ".....pPq..pPPq..........",
            ".....pPq.lpPPqm.........",
            "....lpPPqllmmmmmd.......",
            "...lllPqlllmmmmmmd......",
            "..llllmmmllmmmmmmdd.....",
            "..lllmmmmmdmmmmmmmdd....",
            ".lllmmmmmmdmmmmmmmmdd...",
            ".llmmmmmmdddmmmmmmmmdd..",
            ".lmmmmmmdddddmmmmmmmdd..",
            ".mmmmmmddmmmmddmmmmmddd.",
            ".dmmmmmdmmmmmmmdmmmmddd.",
            "..ddmmmmmmmmmmmmmmdddd..",
            "....ddddddddddddddddd...",
        ],
        {"l": S5, "m": S4, "d": S3, "p": P4, "P": P3, "q": P2, "w": WHITE},
    )
    # Veios de ouro: miolo amarelo, brilho e sombra.
    for x, y in [(5, 11), (16, 9), (10, 14), (19, 13)]:
        c.px(x, y, Y1)
        c.px(x + 1, y, Y1)
        c.px(x, y - 1, Y2)
        c.px(x + 1, y + 1, Y0)
        c.px(x + 2, y + 1, Y0)
    c.outline(INK)
    return c


def cart():
    """Vagonete cheio, de frente: o monte de minério acima do aro (pedra
    cinza, pepitas de ouro e uma ametista), o aro de ferro, a caixa de
    tábuas com as cantoneiras e os rebites, e as duas rodas. 26 por 20."""
    c = Canvas(26, 20)
    c.rows(
        1,
        1,
        [
            "......lmm....pq.........",
            "....lmmmdgG.lpPq.lmm....",
            "..lmmgGmmdmmmPPqmmmdd...",
            ".lmmmmddmmmlmmmdgGmmdd..",
            "ssssssssssssssssssssssss",
            "irrrrrrrrrrrrrrrrrrrrrrk",
            "IcwwwwwwwwwwwwwwwwwwwwcI",
            "Iwbbbbbbbbbbbbbbbbbbbbwk",
            "Iwwwwwwwwwwwwwwwwwwwwwwk",
            "IcwwwwwwwwwwwwwwwwwwwwcI",
            "Iwbbbbbbbbbbbbbbbbbbbbwk",
            "Iwwwwwwwwwwwwwwwwwwwwwwk",
            "IcwwwwwwwwwwwwwwwwwwwwcI",
            "kkkkkkkkkkkkkkkkkkkkkkkk",
            "..oOOOo..........oOOOo..",
            "..OhHhO..........OhHhO..",
            "..OHhHO..........OHhHO..",
            "...ooo............ooo...",
        ],
        {
            "s": S5,
            "r": S3,
            "i": S4,
            "I": S3,
            "l": S5,
            "m": S4,
            "d": S3,
            "g": Y1,
            "G": Y2,
            "p": P4,
            "P": P3,
            "q": P2,
            "w": E2,
            "b": EM0,
            "k": E1,
            "c": S5,
            "o": BLACK,
            "O": S1,
            "h": S3,
            "H": S2,
        },
    )
    # Luz das tábuas no alto de cada uma.
    for y in (7, 10, 13):
        c.rect(3, y, 20, 1, EM1)
    c.outline(INK)
    return c


def rails():
    """Trecho de trilho largado: dois trilhos de ferro com a luz no alto,
    sobre quatro dormentes de madeira. 28 por 12."""
    c = Canvas(28, 12)
    for x in (2, 9, 16, 23):
        c.rect(x, 1, 4, 10, E2)
        c.rect(x, 1, 4, 1, E3)
        c.rect(x, 1, 1, 9, E3)
        c.rect(x + 3, 2, 1, 9, EM0)
        c.rect(x, 10, 4, 1, E1)
    for y in (3, 7):
        c.rect(1, y, 26, 1, S6)
        c.rect(1, y + 1, 26, 1, S4)
        c.rect(1, y + 2, 26, 1, S2)
        for x in (4, 11, 18, 25):
            c.px(x, y + 1, S3)
    c.outline(INK)
    return c


def gravel():
    """Cascalho espalhado sobre o chão, num quadro de casa transparente: dois
    punhados de pedrinhas cinza e marrons, cada uma com a luz no alto e a
    sombra na terra."""
    c = Canvas(32, 32)
    for x, y, big, color in [
        (5, 7, True, S4), (9, 5, False, S5), (9, 9, False, E3), (12, 7, False, S4), (3, 11, False, S3),
        (20, 20, True, S4), (25, 19, False, S5), (23, 23, True, E3), (18, 24, False, S3),
        (27, 23, False, S4), (14, 28, False, S3), (28, 4, False, E3), (4, 25, False, S4),
    ]:
        light = S5 if color in (S4, S3) else E4
        if big:
            c.rect(x, y, 3, 2, color)
            c.px(x, y, light)
            c.rect(x + 1, y + 2, 3, 1, E1)
            c.px(x + 3, y + 1, E1)
        else:
            c.rect(x, y, 2, 1, color)
            c.px(x, y, light)
            c.rect(x, y + 1, 2, 1, E1)
    return c


def hole_face():
    colors = {"g": E3, "o": INK, "c": EM1, "b": E2, "a": E1, "s": E0, "k": BLACK, "d": "#1b1926"}
    lines = ["# Buraco com chão ao norte, na mina: beira de terra e a face de barro. Gerado por tools/art/mine.py.", "paleta"]
    lines += ["%s %s" % kv for kv in colors.items()]
    lines.append("usa hole_face")
    (SOURCE / "hole_face_mine.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    for alt in (0, 1):
        suffix = ("_alt" if alt else "") + THEME
        earth(FLOOR, alt).save("floor" + suffix, "Chão da mina, terra batida com pedrinhas, variação %d." % (alt + 1))
        earth(HIGH, alt).save("high_floor" + suffix, "Chão alto da mina, variação %d. Cor quente." % (alt + 1))
        earth(HIGHER, alt).save("higher_floor" + suffix, "Chão mais alto da mina, variação %d." % (alt + 1))
    wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede da mina.")
    face = "Face de frente da parede da mina, rocha sob a viga. Os 24 pixels de baixo são a face."
    wall_face(THEME, PARTS).save("wall_face" + THEME, face)
    wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede da mina. Os 24 pixels da direita são a face.")
    hole_face()
    lantern().save("mine_lantern", "Lanterna de mineiro acesa na face da parede da mina. tools/art/mine.py.")
    beam().save("mine_beam", "Escoramento de madeira na face da parede da mina. tools/art/mine.py.")
    ore().save("mine_ore", "Monte de minério com ouro e ametista no chão da mina. tools/art/mine.py.")
    cart().save("mine_cart", "Vagonete cheio de minério no chão da mina. tools/art/mine.py.")
    rails().save("mine_rails", "Trecho de trilho largado no chão da mina. tools/art/mine.py.")
    gravel().save("mine_gravel", "Cascalho espalhado no chão da mina. tools/art/mine.py.")


if __name__ == "__main__":
    main()
