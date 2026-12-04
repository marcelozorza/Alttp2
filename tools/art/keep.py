"""Desenhos do Castelo final, a dungeon 8 (2026-12-04).

Tema "keep": pedra cinza-chumbo e vermelho-escuro. Os tiles são os de pedra
com a paleta do castelo, por linhas "usa" (chão de laje chumbo escura, chão
alto e mais alto em chumbo claro, parede de tijolo chumbo com as juntas e o
topo cor de vinho e o friso vermelho, e a face do buraco). A parede rachada e
a de tábua saem do mesmo tijolo. Adornos: o estandarte vinho com a coroa
dourada e o escudo com as espadas cruzadas na face da parede, e a armadura
vazia de pé e o braseiro de ferro no chão.

O chefe, o Rei de Ferro (enemies/iron_king.gd), de frente, em dois
conjuntos de quadros, como o chefe comum (enemies/boss_frames.gd): com a
armadura de ferro, de elmo fechado com a coroa e o martelo de guerra, e sem
ela, de túnica vinho, barba branca e as placas partidas nos ombros. Quadros
de cada conjunto: em pé e o passo, o aviso da pancada (martelo no alto), a
pancada (martelo no chão), o aviso da investida (agachado), a investida e o
passo dela, e a recuperação (cabeça baixa).

Uso, da raiz: python3 tools/art/keep.py && python3 tools/pixel_svg.py
"""

from canvas import SOURCE, Canvas
from retheme import remap
from dungeon import boarded_wall, cracked_wall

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
E0, E1, E2, E3 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
O0, O1 = "#c85a1e", "#f08c2e"
SKIN, SKIN_DARK = "#f9cfd0", "#e49aa4"
FUR0, FUR1, FUR, WHITE = "#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"

THEME = "_keep"
# Tons da parede no formato de tools/art/dungeon.py (acabamento de GBA):
# tijolo (base, alternado, luz, junta, sombra) e a pedra da quina.
PARTS = {
    "face": {"base": S3, "alt": S2, "light": S4, "joint": R0, "shade": S2},
    "cap": (S5, S4, S3, R0),
}

# Troca de paleta dos tiles de pedra: as mesmas letras de cada tile de pedra
# (art/source/floor.txt etc.), com as cores do castelo.
TILES = {
    "floor": ("Chão do castelo, variação 1: laje chumbo escura.", {"a": S3, "b": S1, "c": S2}),
    "floor_alt": ("Chão do castelo, variação 2.", {"a": S3, "b": S1, "c": S2}),
    "high_floor": ("Chão alto do castelo, variação 1: chumbo claro.", {"a": S6, "b": S3, "c": S4}),
    "high_floor_alt": ("Chão alto do castelo, variação 2.", {"a": S6, "b": S3, "c": S4}),
    "higher_floor": ("Chão mais alto do castelo, variação 1.", {"a": S7, "b": S4, "c": S6}),
    "higher_floor_alt": ("Chão mais alto do castelo, variação 2.", {"a": S7, "b": S4, "c": S6}),
    "wall": ("Topo da parede do castelo: vinho escuro.", {"a": R0, "b": E0}),
    "wall_face": (
        "Face de frente da parede do castelo. Os 24 pixels de baixo são a face.",
        {"a": R0, "b": E0, "c": R1, "d": S4, "e": S3, "f": INK},
    ),
    "wall_side": (
        "Face lateral da parede do castelo. Os 24 pixels da direita são a face.",
        {"a": R0, "b": R1, "c": S4, "d": S3, "e": INK, "f": E0},
    ),
    "hole_face": (
        "Buraco do castelo com chão ao norte: beira e a face de pedra chumbo.",
        {"g": S4, "o": INK, "c": S3, "b": S2, "a": S1, "s": S0, "k": BLACK, "d": S0},
    ),
}


def write_tiles():
    for name, (comment, palette) in TILES.items():
        if name != "hole_face":
            # As cores do tema viram uma rampa pela claridade (tools/art/retheme.py),
            # porque as letras dos tiles de pedra mudam quando eles são redesenhados.
            palette = remap(name, list(palette.values()))
        lines = ["# " + comment, "# Troca de paleta de %s, por tools/art/keep.py." % name]
        lines.append("paleta")
        lines += ["%s %s" % (key, color) for key, color in palette.items()]
        lines.append("usa " + name)
        (SOURCE / (name + THEME + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _crown(c, cx, top, width=14):
    """Coroa dourada de três pontas, com uma pedra vermelha no meio."""
    half = width // 2
    c.rect(cx - half, top + 3, width, 4, Y1)
    c.rect(cx - half, top + 6, width, 1, Y0)
    for x in (cx - half, cx - 1, cx + half - 2):
        c.rect(x, top, 2, 3, Y1)
        c.px(x, top, Y2)
    c.rect(cx - 1, top + 4, 2, 2, R2)


def banner():
    """Estandarte vinho de duas pontas, com a borda dourada e a coroa."""
    c = Canvas(18, 30)
    c.rect(0, 0, 18, 2, E2)
    c.rect(0, 0, 18, 1, E3)
    c.rect(2, 2, 14, 22, R1)
    c.rect(2, 2, 2, 22, R0)
    c.rect(14, 2, 2, 22, R0)
    c.poly([(2, 24), (8, 24), (2, 29)], R1)
    c.poly([(9, 24), (15, 24), (15, 29)], R1)
    c.rect(4, 3, 10, 1, Y0)
    _crown(c, 9, 8, 8)
    c.rect(6, 18, 6, 1, Y0)
    c.outline(INK)
    return c.crop()


def shield():
    """Escudo de ferro com a faixa vermelha, sobre duas espadas cruzadas."""
    c = Canvas(26, 26)
    c.line(2, 2, 23, 23, S6)
    c.line(3, 2, 24, 23, S4)
    c.line(23, 2, 2, 23, S6)
    c.line(22, 2, 1, 23, S4)
    for x, y in ((2, 2), (23, 2)):
        c.rect(x - 1, y - 1, 3, 3, Y0)
    c.poly([(6, 5), (19, 5), (19, 14), (13, 21), (12, 21), (6, 14)], S3)
    c.poly([(8, 7), (17, 7), (17, 13), (13, 18), (12, 18), (8, 13)], S4)
    c.rect(11, 6, 3, 14, R1)
    c.rect(7, 10, 12, 3, R1)
    c.px(12, 11, Y1)
    c.px(13, 11, Y1)
    c.outline(INK)
    return c.crop()


def armor_stand():
    """Armadura vazia de pé, de guarda junto da parede: elmo com penacho,
    peitoral, saiote e a lança."""
    c = Canvas(22, 34)
    c.rect(18, 2, 1, 30, E2)
    c.poly([(18, 0), (20, 4), (16, 4)], S6)
    c.rect(9, 0, 2, 3, R1)
    c.ellipse(10, 7, 5, 5, S4)
    c.rect(6, 7, 9, 1, S1)
    c.rect(9, 7, 2, 4, S1)
    c.rect(4, 12, 13, 3, S3)
    c.rect(5, 15, 11, 8, S4)
    c.rect(6, 15, 2, 8, S6)
    c.rect(5, 22, 11, 1, R1)
    c.poly([(5, 23), (15, 23), (17, 28), (3, 28)], S3)
    c.rect(6, 28, 3, 4, S2)
    c.rect(12, 28, 3, 4, S2)
    c.rect(4, 32, 13, 2, E1)
    c.outline(INK)
    return c.crop()


def brazier():
    """Braseiro de ferro de três pés, com brasas acesas."""
    c = Canvas(20, 20)
    c.ellipse(10, 4, 5, 3, O0)
    c.ellipse(10, 4, 3, 2, O1)
    c.px(9, 3, Y1)
    c.px(11, 4, Y2)
    c.poly([(2, 5), (17, 5), (14, 11), (5, 11)], S2)
    c.rect(2, 5, 16, 2, S3)
    c.rect(3, 5, 14, 1, S4)
    c.line(6, 11, 3, 18, S2)
    c.line(13, 11, 16, 18, S2)
    c.rect(9, 11, 2, 7, S2)
    c.outline(INK)
    return c.crop()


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
    write_tiles()
    cracked_wall(THEME, PARTS).save("cracked_wall" + THEME, "Parede rachada do castelo final: só a bomba abre.")
    boarded_wall(THEME).save("boarded_wall" + THEME, "Parede rachada com tábua do castelo final: só a bomba forte abre.")
    banner().save("keep_banner", "Estandarte vinho com a coroa, na face da parede do castelo. tools/art/keep.py.")
    shield().save("keep_shield", "Escudo com espadas cruzadas, na face da parede do castelo. tools/art/keep.py.")
    armor_stand().save("keep_armor", "Armadura vazia de guarda, no chão do castelo. tools/art/keep.py.")
    brazier().save("keep_brazier", "Braseiro de ferro com brasas, no chão do castelo. tools/art/keep.py.")
    poses = {
        "walk": "em pé",
        "step": "o passo",
        "slam_windup": "o aviso da pancada, martelo em brasa no alto",
        "slam": "a pancada, martelo no chão",
        "charge_windup": "o aviso da investida, agachado",
        "charge": "a investida",
        "charge_step": "o passo da investida",
        "recover": "a recuperação, de cabeça baixa",
    }
    for armored, prefix, what in ((True, "armor", "de armadura"), (False, "bare", "sem a armadura")):
        for pose, text in poses.items():
            king(pose, armored).save(
                "iron_king_%s_%s" % (prefix, pose),
                "Rei de Ferro, chefe do Castelo final, %s: %s. tools/art/keep.py." % (what, text),
            )


if __name__ == "__main__":
    main()
