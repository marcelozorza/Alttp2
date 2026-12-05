"""Tema "keep" do Castelo final, a dungeon 8 (2026-12-04, acabamento de GBA
em 2026-12-05).

Fortaleza de ferro, o lugar mais sombrio do jogo e o avesso do castelo da
dungeon 1 (mármore claro e lilás): pedra quase negra, frisos de ferro com
rebites e um toque discreto de dourado, vinho nos estandartes e no veio do
chão. As cores ficam no formato de dungeon.THEMES e as paredes, a parede
rachada e a de tábua saem das funções de tools/art/dungeon.py, o mesmo
acabamento das outras dungeons. Folhas de referência do Magnific, só como
guia: /mnt/project-files/dungeons-gba/magnific/keep/.

Os três planos de luz valem como em todo tema: o chão de lajes cinza-chumbo
é o plano mais claro (e claro o bastante para o Rei de Ferro, de armadura
cinza com contorno de tinta, e o Giorgino, branco, destacarem dele), a face
de tijolo quase preto fica um degrau abaixo e o topo é o mais escuro. A
quina entre o topo e a face é uma cinta de ferro com rebites e, a cada casa,
uma presilha dourada. O chão é de lajes irregulares, várias por casa, como
um calçamento de fortaleza; na variação, uma laje tem um veio vinho. Os
chãos alto e mais alto são a pedra quente de sempre (dungeon.HIGH e
HIGHER), na mesma forma de laje, para a leitura de altura ser a das outras
dungeons. A face do buraco troca de paleta com "usa".

Adornos, no mesmo tamanho e nome de antes, com contorno de tinta de 2 pixels
dentro do quadro: o estandarte vinho com a coroa dourada e o escudo de ferro
com as espadas cruzadas na face da parede, e a armadura vazia de guarda (com
a espada de ponta no chão) e o braseiro de ferro de três pés no chão.

O chefe, o Rei de Ferro, vem de tools/art/gba_iron_king.py. Este arquivo NÃO
grava os quadros iron_king_*: a função king(), mais abaixo, fica só como
referência do desenho provisório.

Uso, da raiz: python3 tools/art/keep.py && python3 tools/pixel_svg.py
"""

import dungeon
from canvas import SOURCE, Canvas
from kit import crack
from dungeon import HIGH, HIGHER, T, boarded_wall, cracked_wall, pit, scratch, slab, wall_face, wall_side, wall_top

INK = "#1e181e"
BLACK = "#0e0b0d"
S0, S1, S2, S3, S4, S5, S6, S7 = (
    "#1b1926",
    "#262335",
    "#3a3750",
    "#55526f",
    "#7c7b99",
    "#8b8aa8",
    "#a9aac2",
    "#d6d8e6",
)
M0, M1, M2, M3, M4 = "#2f2c42", "#433f5a", "#615e7c", "#6d6a89", "#9a9ab5"
E0, E1, E2, E3 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
RM0, RM1 = "#7c1d34", "#ba2e3b"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
YM0 = "#b87a18"
O0, O1 = "#c85a1e", "#f08c2e"
SKIN, SKIN_DARK = "#f9cfd0", "#e49aa4"
FUR0, FUR1, FUR, WHITE = "#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"

THEME = "_keep"
# Chão de laje cinza-chumbo: sombra, base, luz, junta e brilho da quina.
FLOOR = (M1, S3, M2, E0, M3)


def iron_band(c):
    """Cinta de ferro na quina: rebites a cada 8 pixels e, uma vez por casa,
    a presilha dourada sobre a emenda dos blocos."""
    for x in (8, 13, 24, 29):
        c.px(x, 1, S7)
        c.px(x + 1, 1, S4)
        c.px(x, 2, S1)
        c.px(x + 1, 2, S1)
    # Presilha dourada de 4 pixels, com luz no alto e à esquerda.
    c.rect(2, 0, 4, 4, YM0)
    c.rect(2, 0, 3, 1, Y1)
    c.rect(2, 1, 1, 2, Y0)
    c.px(3, 1, Y2)
    c.rect(2, 3, 4, 1, E1)


PARTS = {
    "floor": FLOOR,
    "top": (S0, S1),
    "face": {"base": M0, "alt": S1, "light": S2, "joint": BLACK, "shade": S1},
    "cap": (S6, S4, S3, BLACK),
    "decorate": iron_band,
}


# Lajes de cada variação: por fiada, a altura e as larguras das lajes, e a
# laje (fiada, ordem) de pedra mais clara. As emendas de uma fiada não caem
# sobre as da outra, e as duas variações não repetem a mesma grade.
LAYOUTS = (
    (((32, (32,)),), None),
    (((14, (32,)), (18, (19, 13))), (1, 1)),
)


def flagstones(tones, alt):
    """Calçamento de fortaleza com o volume de almofada de dungeon.slab: uma
    laje grande na casa comum e três desiguais na alternada, uma delas de
    pedra um tom mais clara. Furinhos, riscos e uma quina lascada quebram a
    repetição. Lajes miúdas em toda casa, de quatro ou cinco por casa, liam
    como parede de tijolo no jogo, e um veio vinho repetido a cada duas casas
    virava estampa: o vinho do chão fica nas juntas, num tom só, e no
    tapete."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    rows, pale = LAYOUTS[alt]
    y = 0
    for r, (h, widths) in enumerate(rows):
        x = 0
        for i, w in enumerate(widths):
            if (r, i) == pale:
                c.rect(x, y, w, h, light)
                slab(c, x, y, w, h, (base, light, shine, joint, shine))
            else:
                slab(c, x, y, w, h, tones)
            x += w
        y += h
    if alt:
        pit(c, 4, 6, joint, shine)
        pit(c, 24, 23, dark, shine, True)
        scratch(c, 9, 27, 4, dark)
        scratch(c, 21, 7, 3, base)
    else:
        pit(c, 6, 7, dark, shine, True)
        pit(c, 26, 26, joint, shine)
        scratch(c, 15, 27, 3, dark)
        dungeon.chip(c, 30, 30, tones)
    return c


# Variações raras (sorteadas por casa em world/map_view.gd): no tile comum,
# quatro lajes desencontradas; no alternado, a laje inteira trincada.
VAR_LAYOUT = ((15, (12, 20)), (17, (22, 10)))


def flagstones_var(tones, alt):
    """Calçamento: quatro lajes desencontradas no lugar da laje inteira, ou a
    laje inteira com uma trinca e a quina de baixo à esquerda lascada no
    lugar das três lajes desiguais."""
    dark, base, light, joint, shine = tones
    c = Canvas(T, T, base)
    if alt:
        slab(c, 0, 0, T, T, tones)
        crack(c, [(5, 9), (10, 11), (13, 16), (19, 17), (22, 22), (27, 24)], joint, light)
        dungeon.chip(c, 1, 30, tones, True)
        pit(c, 23, 7, dark, shine)
        return c
    y = 0
    for h, widths in VAR_LAYOUT:
        x = 0
        for w in widths:
            slab(c, x, y, w, h, tones)
            x += w
        y += h
    pit(c, 16, 5, dark, shine)
    scratch(c, 5, 27, 3, dark)
    return c


def variants():
    """Só as variações raras do calçamento, no chão comum, alto e mais alto."""
    dungeon.save_variants(THEME, flagstones_var, FLOOR, "do castelo final")


def keep_cracked():
    """Parede rachada: a de dungeon.py, com a beira da rachadura redesenhada
    num cinza mais claro, porque a luz do tijolo quase preto não se lia."""
    c = cracked_wall(THEME, PARTS)
    edge = S4
    main = [(15, 2), (13, 8), (17, 13), (14, 19), (18, 24), (16, 29)]
    branches = [((13, 8), (7, 11)), ((17, 13), (24, 15)), ((14, 19), (8, 23)), ((18, 24), (25, 27))]
    for (xa, ya), (xb, yb) in zip(main, main[1:]):
        c.line(xa - 1, ya, xb - 1, yb, edge)
    for (xa, ya), (xb, yb) in branches:
        c.line(xa, ya - 1, xb, yb - 1, edge)
    for (xa, ya), (xb, yb) in zip(main, main[1:]):
        c.line(xa, ya, xb, yb, BLACK)
        c.line(xa + 1, ya, xb + 1, yb, BLACK)
    for (xa, ya), (xb, yb) in branches:
        c.line(xa, ya, xb, yb, BLACK)
    return c


def hole_face():
    """Face do buraco: a beira da laje e a pedra escura descendo ao fundo."""
    colors = {"g": M2, "o": INK, "c": M1, "b": M0, "a": S1, "s": S0, "k": BLACK, "d": S0}
    lines = ["# Buraco do castelo final com chão ao norte: beira da laje e a pedra escura.", "# Troca de paleta de hole_face, por tools/art/keep.py.", "paleta"]
    lines += ["%s %s" % kv for kv in colors.items()]
    lines.append("usa hole_face")
    (SOURCE / ("hole_face" + THEME + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def ink2(c):
    """Contorno de tinta de 2 pixels por fora do desenho, dentro do quadro."""
    c.outline(INK)
    c.outline(INK)
    return c


def banner():
    """Estandarte vinho, 18 por 30: a vara de ferro com as pontas douradas,
    o pano com a dobra de luz à esquerda e a sombra à direita, a barra
    dourada, a coroa e a ponta em rabo de andorinha."""
    c = Canvas(18, 30)
    # Vara.
    c.rect(2, 2, 14, 2, S3)
    c.rect(2, 2, 14, 1, S6)
    c.rect(2, 2, 2, 2, Y1)
    c.rect(14, 2, 2, 2, YM0)
    c.px(2, 2, Y2)
    # Pano.
    c.rect(4, 4, 10, 18, R1)
    c.poly([(4, 21), (8, 21), (4, 26)], R1)
    c.poly([(9, 21), (13, 21), (13, 26)], R1)
    c.rect(4, 4, 2, 18, RM1)
    c.rect(4, 22, 1, 4, RM1)
    c.rect(12, 4, 2, 18, R0)
    c.rect(12, 22, 1, 3, R0)
    c.rect(11, 6, 1, 14, RM0)
    # Debrum dourado em cima e embaixo.
    c.rect(4, 4, 10, 1, Y0)
    c.rect(4, 19, 10, 1, Y0)
    c.rect(4, 19, 2, 1, Y1)
    # Coroa: três pontas, a faixa e a pedra no meio.
    for x in (6, 8, 10):
        c.px(x, 8, Y1)
    c.px(8, 7, Y2)
    c.rect(6, 9, 5, 3, Y1)
    c.rect(6, 9, 1, 3, Y2)
    c.rect(10, 9, 1, 3, Y0)
    c.rect(6, 12, 5, 1, YM0)
    c.px(8, 10, R2)
    # Fio dourado abaixo da coroa.
    c.rect(7, 15, 3, 1, Y0)
    return ink2(c)


def shield():
    """Escudo de ferro, 26 por 25, sobre duas espadas cruzadas: o aro claro,
    o campo vinho partido pela cruz de ferro, o umbo e a luz no alto à
    esquerda. Os punhos das espadas ficam no alto, as pontas embaixo."""
    c = Canvas(26, 25)
    # Lâminas: fio claro e costas escuras.
    for i in range(16):
        c.px(5 + i, 5 + i, S6)
        c.px(6 + i, 5 + i, S4)
        c.px(20 - i, 5 + i, S6)
        c.px(19 - i, 5 + i, S4)
    # Guardas e punhos dourados.
    for gx, gy, hx in ((3, 6, 2), (19, 6, 21)):
        c.rect(gx, gy, 4, 1, Y0)
        c.px(gx, gy, Y1)
    c.rect(2, 2, 3, 3, E2)
    c.rect(2, 2, 2, 2, Y1)
    c.rect(21, 2, 3, 3, E2)
    c.rect(21, 2, 2, 2, Y1)
    c.px(2, 2, Y2)
    c.px(21, 2, Y2)
    # Escudo: aro de ferro.
    body = [(7, 4), (18, 4), (18, 13), (13, 20), (12, 20), (7, 13)]
    c.poly(body, S4)
    c.poly([(8, 5), (17, 5), (17, 13), (13, 18), (12, 18), (8, 13)], R1)
    c.rect(8, 5, 1, 8, RM1)
    c.poly([(15, 6), (17, 6), (17, 13), (14, 16)], R0)
    # Cruz de ferro.
    c.rect(12, 5, 2, 13, S3)
    c.rect(8, 9, 10, 2, S3)
    c.rect(12, 5, 1, 13, S5)
    c.rect(8, 9, 10, 1, S5)
    # Umbo.
    c.rect(11, 8, 4, 4, S5)
    c.rect(11, 8, 2, 2, S7)
    c.rect(13, 10, 2, 2, S3)
    # Luz e sombra do aro.
    c.rect(7, 4, 11, 1, S6)
    c.rect(7, 4, 1, 9, S6)
    c.line(18, 13, 13, 20, S2)
    c.rect(18, 5, 1, 8, S2)
    return ink2(c)


def armor_stand():
    """Armadura vazia de guarda, 20 por 34: elmo fechado com a fenda e o
    penacho vinho, ombreiras redondas, peitoral com a luz à esquerda, as mãos
    sobre o punho da espada de ponta no chão e o pedestal de pedra."""
    c = Canvas(20, 34)
    # Penacho.
    c.rect(9, 2, 3, 3, R1)
    c.px(9, 2, R2)
    c.px(11, 4, R0)
    # Elmo.
    c.ellipse(10, 8.5, 4.5, 4.5, S4)
    c.rect(6, 7, 3, 4, S6)
    c.px(7, 6, S7)
    c.rect(13, 7, 2, 5, S3)
    c.rect(7, 8, 7, 2, BLACK)
    c.px(7, 8, S2)
    c.rect(10, 10, 1, 3, S2)
    c.rect(7, 12, 7, 1, S3)
    # Ombreiras e peitoral.
    c.ellipse(5, 15, 3, 2.5, S4)
    c.ellipse(15, 15, 3, 2.5, S3)
    c.px(4, 14, S7)
    c.px(5, 14, S6)
    c.rect(6, 13, 9, 11, S4)
    c.rect(6, 13, 3, 11, S6)
    c.px(7, 14, S7)
    c.rect(13, 13, 2, 11, S3)
    c.rect(6, 18, 9, 1, S3)
    c.rect(6, 23, 9, 1, R1)
    # Braços para a frente e as mãos sobre o punho.
    c.rect(3, 17, 2, 6, S3)
    c.rect(16, 17, 2, 6, S2)
    # Espada de ponta no chão, na frente do corpo.
    c.rect(10, 19, 1, 11, S6)
    c.rect(11, 19, 1, 11, S4)
    c.rect(7, 18, 7, 1, Y0)
    c.px(7, 18, Y1)
    c.rect(10, 15, 2, 3, E2)
    c.rect(10, 14, 2, 1, Y1)
    c.rect(8, 19, 5, 2, S5)
    c.rect(8, 19, 2, 1, S6)
    # Saiote e pernas.
    c.poly([(5, 24), (15, 24), (16, 27), (4, 27)], S3)
    c.rect(5, 24, 3, 3, S4)
    c.rect(6, 27, 3, 3, S3)
    c.rect(12, 27, 3, 3, S2)
    c.rect(6, 27, 1, 3, S4)
    # Pedestal.
    c.rect(3, 29, 15, 3, M1)
    c.rect(3, 29, 15, 1, M2)
    c.rect(3, 29, 1, 3, M2)
    c.rect(4, 31, 14, 1, M0)
    return ink2(c)


def brazier():
    """Braseiro de ferro, 18 por 20: a bacia com o aro claro, as brasas e
    a chama baixa, a cinta e os três pés."""
    c = Canvas(18, 20)
    # Chama baixa sobre as brasas.
    c.poly([(5, 6), (8, 2), (9, 4), (11, 1), (13, 6)], O0)
    c.poly([(7, 6), (9, 4), (10, 5), (11, 3), (12, 6)], O1)
    c.px(10, 5, Y1)
    c.px(9, 5, Y1)
    # Bacia.
    c.rect(2, 6, 14, 2, S4)
    c.rect(2, 6, 14, 1, S6)
    c.rect(4, 6, 10, 1, O0)
    c.px(6, 6, Y1)
    c.px(9, 6, Y2)
    c.px(12, 6, O1)
    c.poly([(3, 8), (14, 8), (12, 12), (5, 12)], S2)
    c.rect(4, 8, 2, 2, S3)
    c.rect(3, 9, 12, 1, YM0)
    c.rect(3, 9, 3, 1, Y0)
    c.rect(5, 12, 8, 1, S1)
    # Pés.
    c.line(5, 13, 3, 16, S3)
    c.line(12, 13, 14, 16, S2)
    c.rect(8, 13, 2, 4, S3)
    c.px(8, 13, S4)
    return ink2(c)



# Desenho provisório do Rei de Ferro, só como referência (não é gravado).

def _crown(c, cx, top, width=14):
    """Coroa dourada de três pontas, com uma pedra vermelha no meio."""
    half = width // 2
    c.rect(cx - half, top + 3, width, 4, Y1)
    c.rect(cx - half, top + 6, width, 1, Y0)
    for x in (cx - half, cx - 1, cx + half - 2):
        c.rect(x, top, 2, 3, Y1)
        c.px(x, top, Y2)
    c.rect(cx - 1, top + 4, 2, 2, R2)


# O Rei de Ferro.

KW, KH = 76, 80
KX = KW // 2


def _hammer(c, hx, hy, down=False, hot=False):
    """Martelo de guerra: o cabo de madeira e a cabeça de ferro. hx, hy é a
    mão. Para cima, a cabeça fica no alto; para baixo, no chão."""
    head, light = (O1, Y1) if hot else (S3, S6)
    if down:
        c.rect(hx - 1, hy - 4, 3, 26, E2)
        c.rect(hx - 8, hy + 18, 17, 10, head)
        c.rect(hx - 8, hy + 18, 17, 2, light)
        c.rect(hx - 8, hy + 26, 17, 2, S2 if not hot else O0)
    else:
        c.rect(hx - 1, hy - 22, 3, 30, E2)
        c.rect(hx - 8, hy - 32, 17, 11, head)
        c.rect(hx - 8, hy - 32, 17, 2, light)
        c.rect(hx - 8, hy - 23, 17, 2, S2 if not hot else O0)
    c.rect(hx - 1, hy - 1, 3, 1, E1)


def _cape(c, top, bob):
    c.poly([(KX - 20, top), (KX + 20, top), (KX + 25, 72 + bob), (KX - 25, 72 + bob)], R0)
    c.poly([(KX - 20, top), (KX - 15, top), (KX - 19, 72 + bob), (KX - 25, 72 + bob)], R1)


def _armored_head(c, cy, angry=False):
    """Elmo fechado: a fenda dos olhos acesa em vermelho e a coroa por cima."""
    c.ellipse(KX, cy, 11, 11, S4)
    c.ellipse(KX - 3, cy - 3, 6, 6, S6)
    c.rect(KX - 11, cy + 4, 22, 6, S3)
    c.rect(KX - 9, cy - 1, 18, 3, BLACK)
    for ex in (KX - 6, KX + 3):
        c.rect(ex, cy - 1, 3, 2 if not angry else 3, R2)
        c.px(ex + 1, cy - 1, Y2 if angry else R3)
    c.rect(KX - 1, cy + 1, 2, 8, S2)
    for x in (KX - 7, KX - 4, KX + 3, KX + 6):
        c.px(x, cy + 6, S1)
    _crown(c, KX, cy - 17, 16)
    c.rect(KX - 1, cy - 22, 2, 5, R1)


def _bare_head(c, cy, eyes="open"):
    """Sem o elmo: o rosto velho, a barba branca e a coroa torta."""
    c.ellipse(KX, cy, 10, 10, SKIN)
    c.ellipse(KX, cy + 6, 9, 7, FUR)
    c.ellipse(KX, cy + 9, 6, 5, FUR1)
    c.rect(KX - 10, cy - 4, 3, 8, FUR1)
    c.rect(KX + 8, cy - 4, 3, 8, FUR1)
    for ex in (KX - 6, KX + 3):
        if eyes == "shut":
            c.rect(ex, cy - 1, 3, 1, INK)
        else:
            c.rect(ex, cy - 2, 3, 2, INK)
            c.px(ex + 1, cy - 2, R2)
        c.rect(ex - 1, cy - 4, 5, 1, FUR0)
    c.rect(KX - 1, cy, 2, 3, SKIN_DARK)
    c.rect(KX - 3, cy + 5, 6, 1, R0)
    _crown(c, KX + 1, cy - 16, 16)


def king(pose, armored):
    """Rei de Ferro de frente, com 76 por 80 pixels, no quadro da pose."""
    c = Canvas(KW, KH)
    bob = 1 if pose in ("step", "charge_step") else 0
    low = {"charge_windup": 8, "charge": 5, "charge_step": 5, "slam": 4, "recover": 5}.get(pose, 0)
    low += bob
    torso = 34 + low
    _cape(c, torso - 2, 0)
    plate, light, dark = (S4, S6, S3) if armored else (R1, R2, R0)
    # Pernas e botas.
    stride = 2 if pose in ("step", "charge_step") else 0
    for side, fx in ((-1, KX - 9), (1, KX + 9)):
        shift = stride * side
        c.rect(fx - 5, 58 + low // 2, 10, 16 - low // 2, S3 if armored else E1)
        c.rect(fx - 5, 58 + low // 2, 3, 16 - low // 2, S4 if armored else E2)
        c.rect(fx - 7 + shift, 73, 14, 5, S2 if armored else E0)
        c.rect(fx - 7 + shift, 73, 14, 1, S4 if armored else E1)
    # Tronco: o peitoral de ferro ou a túnica.
    c.poly([(KX - 17, torso), (KX + 17, torso), (KX + 14, 60 + low // 2), (KX - 14, 60 + low // 2)], plate)
    c.poly([(KX - 17, torso), (KX - 9, torso), (KX - 9, 58 + low // 2), (KX - 14, 60 + low // 2)], light)
    c.rect(KX - 14, 56 + low // 2, 28, 3, Y0)
    c.rect(KX - 2, 55 + low // 2, 5, 5, Y1)
    if armored:
        c.rect(KX - 1, torso + 2, 2, 20 - low // 2, dark)
        for x, y in ((KX - 12, torso + 4), (KX + 11, torso + 4), (KX - 11, torso + 16), (KX + 10, torso + 16)):
            c.px(x, y, S1)
        c.poly([(KX - 5, torso + 6), (KX + 5, torso + 6), (KX, torso + 14)], R1)
    else:
        c.rect(KX - 1, torso + 2, 2, 20 - low // 2, Y0)
        c.line(KX - 12, torso + 6, KX - 6, torso + 12, dark)
        c.line(KX + 6, torso + 16, KX + 11, torso + 10, dark)
    # Ombreiras: inteiras, ou partidas quando a armadura quebrou.
    for side in (-1, 1):
        sx = KX + side * 20
        if armored:
            c.ellipse(sx, torso + 2, 8, 6, S4)
            c.ellipse(sx - 2, torso, 4, 3, S6)
            c.rect(sx - 7, torso + 5, 14, 2, S3)
            c.px(sx, torso + 2, S1)
        else:
            c.poly([(sx - 6, torso + 5), (sx - 2, torso - 3), (sx + 1, torso + 2), (sx + 5, torso - 1), (sx + 6, torso + 5)], S3)
            c.line(sx - 2, torso - 3, sx - 1, torso + 4, S6)
    # Braços e o martelo.
    arm = S3 if armored else R0
    glove = S6 if armored else SKIN
    left, right = (KX - 26, torso + 18), (KX + 26, torso + 18)
    if pose == "slam_windup":
        left, right = (KX - 12, torso - 14), (KX + 12, torso - 14)
    elif pose == "slam":
        left, right = (KX - 8, torso + 20), (KX + 8, torso + 20)
    elif pose in ("charge_windup", "charge", "charge_step"):
        left, right = (KX - 24, torso + 12), (KX + 22, torso + 10)
    elif pose == "recover":
        left, right = (KX - 25, torso + 22), (KX + 25, torso + 22)
    for side, hand in ((-1, left), (1, right)):
        sx = KX + side * 20
        for d in (-2, -1, 0, 1, 2):
            c.line(sx + d, torso + 4, hand[0] + d, hand[1], arm)
        c.ellipse(hand[0], hand[1], 4, 4, glove)
    hot = pose in ("slam_windup", "charge_windup")
    if pose == "slam_windup":
        _hammer(c, KX, torso - 14, hot=True)
    elif pose == "slam":
        _hammer(c, KX, torso + 20, down=True)
    elif pose in ("charge", "charge_step", "charge_windup"):
        # O martelo à frente, de lado, como um aríete.
        c.rect(KX - 22, torso + 10, 44, 3, E2)
        c.rect(KX - 9, torso + 5, 18, 13, O1 if hot else S3)
        c.rect(KX - 9, torso + 5, 18, 2, Y1 if hot else S6)
        c.rect(KX - 9, torso + 16, 18, 2, O0 if hot else S2)
    else:
        _hammer(c, right[0], right[1], down=pose == "recover")
    head_y = torso - 12 + (4 if pose == "recover" else 0)
    if armored:
        _armored_head(c, head_y, angry=hot)
    else:
        _bare_head(c, head_y, "shut" if pose == "recover" else "open")
    c.outline(INK)
    return c


def main():
    for alt in (0, 1):
        suffix = ("_alt" if alt else "") + THEME
        n = alt + 1
        flagstones(FLOOR, alt).save("floor" + suffix, "Chão do castelo final, lajes cinza-chumbo, variação %d. tools/art/keep.py." % n)
        flagstones(HIGH, alt).save("high_floor" + suffix, "Chão alto do castelo final, variação %d. Pedra quente." % n)
        flagstones(HIGHER, alt).save("higher_floor" + suffix, "Chão mais alto do castelo final, variação %d." % n)
    variants()
    wall_top(THEME, PARTS["top"]).save("wall" + THEME, "Topo da parede do castelo final: quase negro.")
    wall_face(THEME, PARTS).save(
        "wall_face" + THEME,
        "Face de frente da parede do castelo final, tijolo quase preto e a cinta de ferro.\n"
        "Os 24 pixels de baixo são a face.",
    )
    wall_side(THEME, PARTS).save("wall_side" + THEME, "Face lateral da parede do castelo final. Os 24 pixels da direita são a face.")
    keep_cracked().save("cracked_wall" + THEME, "Parede rachada do castelo final: só a bomba abre.")
    boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua do castelo final: só a bomba forte abre.")
    hole_face()
    outline = "Contorno de fora engrossado por tools/art/thicken.py."
    banner().save("keep_banner", "Estandarte vinho com a coroa, na face da parede do castelo final. tools/art/keep.py.\n" + outline)
    shield().save("keep_shield", "Escudo de ferro com espadas cruzadas, na face da parede do castelo final. tools/art/keep.py.\n" + outline)
    armor_stand().save("keep_armor", "Armadura vazia de guarda, no chão do castelo final. tools/art/keep.py.\n" + outline)
    brazier().save("keep_brazier", "Braseiro de ferro com brasas, no chão do castelo final. tools/art/keep.py.\n" + outline)
    # Os quadros do Rei de Ferro (iron_king_*) NÃO saem daqui: a arte final
    # vem de tools/art/gba_iron_king.py. king() fica só como referência.


if __name__ == "__main__":
    main()
