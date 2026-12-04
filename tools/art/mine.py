"""Desenhos da Mina Funda, a dungeon 7 (2026-12-04).

Tema "mine": os tiles de pedra com a paleta da mina, por linhas "usa" (chão
de terra escura, chão alto de pedra, parede de rocha com veios de terra e a
face de terra do buraco). Adornos: a lanterna de mineiro na face da parede,
o escoramento de vigas de madeira, o monte de cristais de minério, o
vagonete e o trecho de trilho largado no chão, e o cascalho espalhado.

O chefe, a toupeira gigante de broca (enemies/drill_mole.gd), de frente: o
capacete amarelo de mineiro com a lanterna, a broca de aço no focinho e as
garras brancas. Quadros: em pé e o passo, o aviso (garras para cima, broca
em brasa), agarrada na parede (braços abertos), tonta (olhos em xis), meio
enterrada e o monte de terra que anda quando ela está debaixo do chão.

Uso, da raiz: python3 tools/art/mine.py && python3 tools/pixel_svg.py
"""

import pathlib

from canvas import Canvas
from retheme import remap

SOURCE = pathlib.Path(__file__).resolve().parent.parent.parent / "art" / "source"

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
E0, E1, E2, E3, E4, E5 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
O0, O1 = "#c85a1e", "#f08c2e"
P1, P2, P3, P4 = "#2e1a4f", "#55308f", "#8a59d0", "#c3a0f0"
T0, T1, T2 = "#1b5e63", "#2aa198", "#7fe0c8"
PINK, PINK2 = "#e49aa4", "#d9578a"
RED, RED2 = "#d83a3f", "#f0705c"
FUR, WHITE = "#f4f1ea", "#ffffff"
DARK = "#2a2329"

# Troca de paleta dos tiles de pedra: as mesmas letras de cada tile de pedra
# (art/source/floor.txt etc.), com as cores da mina.
TILES = {
    "floor": ("Chão da mina, variação 1: terra batida escura.", {"a": E2, "b": E0, "c": E1}),
    "floor_alt": ("Chão da mina, variação 2.", {"a": E2, "b": E0, "c": E1}),
    "high_floor": ("Chão alto da mina, variação 1: laje de pedra.", {"a": S6, "b": S3, "c": S4}),
    "high_floor_alt": ("Chão alto da mina, variação 2.", {"a": S6, "b": S3, "c": S4}),
    "higher_floor": ("Chão mais alto da mina, variação 1.", {"a": S7, "b": S4, "c": S6}),
    "higher_floor_alt": ("Chão mais alto da mina, variação 2.", {"a": S7, "b": S4, "c": S6}),
    "wall": ("Topo da parede da mina: rocha com veios de terra.", {"a": S0, "b": E0}),
    "wall_face": (
        "Face de frente da parede da mina. Os 24 pixels de baixo são a face.",
        {"a": S0, "b": DARK, "c": E2, "d": E1, "e": E0, "f": INK},
    ),
    "wall_side": (
        "Face lateral da parede da mina. Os 24 pixels da direita são a face.",
        {"a": S0, "b": E2, "c": E1, "d": E0, "e": INK, "f": DARK},
    ),
    "hole_face": (
        "Buraco da mina com chão ao norte: beira de terra e a face de barro.",
        {"g": E2, "o": INK, "c": E3, "b": E2, "a": E1, "s": E0, "k": BLACK, "d": S0},
    ),
}


def write_tiles():
    for name, (comment, palette) in TILES.items():
        if name != "hole_face":
            # As cores do tema viram uma rampa pela claridade (tools/art/retheme.py),
            # porque as letras dos tiles de pedra mudam quando eles são redesenhados.
            palette = remap(name, list(palette.values()))
        lines = ["# " + comment, "# Troca de paleta de %s, por tools/art/mine.py." % name]
        lines.append("paleta")
        lines += ["%s %s" % (key, color) for key, color in palette.items()]
        lines.append("usa " + name)
        (SOURCE / (name + "_mine.txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def lantern():
    """Lanterna de mineiro pendurada num gancho: alça, tampa de ferro, vidro
    amarelo aceso e a base."""
    c = Canvas(14, 22)
    c.rect(6, 0, 2, 3, S3)
    c.rect(4, 2, 6, 1, S3)
    c.rect(3, 3, 8, 2, S2)
    c.rect(4, 5, 6, 10, Y1)
    c.rect(5, 6, 4, 8, Y2)
    c.rect(4, 5, 1, 10, S2)
    c.rect(9, 5, 1, 10, S2)
    c.rect(6, 9, 2, 3, WHITE)
    c.rect(3, 15, 8, 2, S2)
    c.rect(5, 17, 4, 1, S3)
    c.outline(INK)
    return c


def beam():
    """Escoramento: dois esteios de madeira e a travessa no alto, encostados
    na face da parede."""
    c = Canvas(30, 40)
    for x in (2, 22):
        c.rect(x, 4, 6, 36, E2)
        c.rect(x, 4, 2, 36, E3)
        c.rect(x + 5, 4, 1, 36, E1)
        for y in (12, 25, 33):
            c.rect(x + 2, y, 3, 1, E1)
    c.rect(0, 0, 30, 6, E2)
    c.rect(0, 0, 30, 2, E3)
    c.rect(0, 5, 30, 1, E1)
    for x in (4, 25):
        c.rect(x, 2, 1, 2, S4)
    c.outline(INK)
    return c.crop()


def ore():
    """Monte de cristais de minério, lilás e verde-água, numa base de pedra."""
    c = Canvas(24, 18)
    c.ellipse(12, 14, 11, 4, S3)
    c.ellipse(12, 13, 9, 3, S4)
    c.poly([(5, 13), (7, 4), (10, 13)], P3)
    c.poly([(7, 4), (8, 5), (8, 13), (7, 13)], P4)
    c.poly([(10, 13), (13, 1), (16, 13)], T1)
    c.poly([(13, 1), (14, 3), (14, 13), (13, 13)], T2)
    c.poly([(15, 13), (19, 6), (21, 13)], P2)
    c.poly([(19, 6), (20, 8), (20, 13)], P3)
    c.outline(INK)
    return c.crop()


def cart():
    """Vagonete de minério, de frente, com pedras no alto."""
    c = Canvas(26, 20)
    c.ellipse(9, 4, 5, 3, S4)
    c.ellipse(16, 4, 5, 3, P3)
    c.ellipse(12, 3, 3, 2, S6)
    c.poly([(1, 5), (24, 5), (21, 15), (4, 15)], E2)
    c.rect(1, 5, 24, 2, S3)
    c.rect(4, 9, 18, 1, E1)
    c.rect(4, 12, 18, 1, E1)
    c.rect(3, 15, 6, 4, S2)
    c.rect(17, 15, 6, 4, S2)
    c.rect(5, 16, 2, 2, S4)
    c.rect(19, 16, 2, 2, S4)
    c.outline(INK)
    return c.crop()


def rails():
    """Trecho de trilho largado: dois trilhos de ferro sobre três dormentes."""
    c = Canvas(28, 12)
    for x in (3, 12, 21):
        c.rect(x, 1, 4, 10, E1)
        c.rect(x, 1, 4, 1, E2)
    c.rect(0, 3, 28, 2, S5)
    c.rect(0, 3, 28, 1, S7)
    c.rect(0, 8, 28, 2, S5)
    c.rect(0, 8, 28, 1, S7)
    c.outline(INK)
    return c.crop()


def gravel():
    """Cascalho espalhado sobre o chão, num quadro de casa transparente."""
    c = Canvas(32, 32)
    for x, y, color in (
        (5, 7, S3), (6, 7, S4), (21, 4, E2), (14, 15, S3), (15, 15, S4),
        (26, 20, E2), (8, 24, S3), (9, 24, S4), (19, 27, E0), (28, 10, S3),
        (2, 17, E2), (12, 29, S4), (23, 14, E0),
    ):
        c.px(x, y, color)
        c.px(x, y + 1, E0)
    return c


# A toupeira.

FUR0, FUR1, FUR2, FUR3 = S1, S2, S3, S4


def _drill(c, cx, top, bottom, width, hot=False):
    """Broca de aço em cone, da base (top) até a ponta (bottom), com a rosca
    em faixas diagonais."""
    half = width // 2
    c.poly([(cx - half, top), (cx + half, top), (cx, bottom)], S6 if not hot else O1)
    for y in range(top + 1, bottom, 3):
        span = int(half * (bottom - y) / (bottom - top))
        c.line(cx - span, y, cx + span, y + 2, S4 if not hot else O0)
    c.line(cx - 1, top, cx - 1, bottom - 2, S7 if not hot else Y2)
    c.rect(cx - half - 1, top - 2, width + 3, 3, S3)


def _helmet(c, cx, top, lamp=True):
    c.ellipse(cx, top + 7, 13, 8, Y1)
    c.rect(cx - 16, top + 9, 32, 3, Y0)
    c.rect(cx - 16, top + 9, 32, 1, Y1)
    c.ellipse(cx - 4, top + 4, 3, 2, Y2)
    if lamp:
        c.ellipse(cx, top + 4, 4, 4, S3)
        c.ellipse(cx, top + 4, 3, 3, Y2)
        c.px(cx - 1, top + 3, WHITE)


def _head(c, cx, cy, eyes="open"):
    c.ellipse(cx, cy, 15, 11, FUR2)
    c.ellipse(cx, cy + 3, 11, 7, FUR3)
    if eyes in ("open", "angry"):
        # Olhinhos de toupeira, vermelhos de raiva, sob a sobrancelha franzida.
        for ex, d in ((cx - 8, 1), (cx + 6, -1)):
            c.rect(ex, cy - 1, 3, 2, RED if eyes == "open" else RED2)
            c.px(ex + 1, cy - 1, Y2)
            c.line(ex - 1, cy - 3 - d, ex + 3, cy - 3 + d, BLACK)
            c.line(ex - 1, cy - 2 - d, ex + 3, cy - 2 + d, FUR0)
    else:
        for ex in (cx - 8, cx + 5):
            c.line(ex, cy - 2, ex + 3, cy + 1, BLACK)
            c.line(ex + 3, cy - 2, ex, cy + 1, BLACK)
    c.ellipse(cx, cy + 5, 5, 3, PINK)
    c.px(cx - 2, cy + 4, FUR)
    c.rect(cx - 1, cy + 3, 2, 1, PINK2)


def _claw(c, cx, cy, up=False):
    c.ellipse(cx, cy, 6, 5, FUR2)
    c.ellipse(cx, cy, 4, 3, PINK)
    for i in (-4, -1, 2, 5):
        if up:
            c.line(cx + i - 1, cy - 4, cx + i, cy - 9, FUR)
        else:
            c.line(cx + i - 1, cy + 3, cx + i, cy + 8, FUR)


def mole(pose):
    """Toupeira de frente, com 72 por 68 pixels, no quadro da pose."""
    c = Canvas(72, 68)
    cx = 36
    bob = 1 if pose == "step" else 0
    # Corpo e barriga.
    c.ellipse(cx, 46 + bob, 27, 20, FUR0)
    c.ellipse(cx, 44 + bob, 24, 17, FUR1)
    c.ellipse(cx, 50 + bob, 15, 13, FUR2)
    for x, y in ((cx - 20, 38), (cx + 18, 40), (cx - 14, 56), (cx + 12, 57)):
        c.line(x, y + bob, x + 3, y + 3 + bob, FUR0)
    # Pés.
    for fx in (cx - 13, cx + 13):
        c.ellipse(fx + (bob if fx < cx else -bob), 64, 7, 3, FUR0)
        for i in (-4, 0, 4):
            c.px(fx + i, 66, FUR)
    if pose in ("cling", "windup"):
        _claw(c, cx - 26, 18, up=True)
        _claw(c, cx + 26, 18, up=True)
        c.line(cx - 22, 24, cx - 16, 38, FUR1)
        c.line(cx + 22, 24, cx + 16, 38, FUR1)
        c.ellipse(cx - 20, 30, 4, 8, FUR1)
        c.ellipse(cx + 20, 30, 4, 8, FUR1)
    else:
        side = 2 if pose == "step" else 0
        _claw(c, cx - 25, 50 - side)
        _claw(c, cx + 25, 50 + side)
    eyes = {"dizzy": "dizzy", "windup": "angry", "cling": "angry"}.get(pose, "open")
    _head(c, cx, 24 + bob, eyes)
    _helmet(c, cx, 6 + bob)
    if pose == "dizzy":
        _drill(c, cx, 34, 46, 10)
    else:
        _drill(c, cx, 34 + bob, 60 + bob, 16, hot=pose == "windup")
    c.outline(INK)
    return c


def mole_dig():
    """Meio enterrada: o capacete, os olhos e as garras saindo da terra."""
    c = Canvas(72, 68)
    cx = 36
    _head(c, cx, 44, "angry")
    _helmet(c, cx, 26)
    _claw(c, cx - 20, 50, up=True)
    _claw(c, cx + 20, 50, up=True)
    c.rect(0, 54, 72, 14, None)
    c.ellipse(cx, 60, 32, 8, E1)
    c.ellipse(cx, 58, 28, 5, E2)
    for x, y in ((14, 56), (26, 54), (44, 55), (57, 57), (35, 53)):
        c.rect(x, y, 3, 2, E3)
    c.outline(INK)
    return c


def mound():
    """Monte de terra que anda quando a toupeira está debaixo do chão."""
    c = Canvas(40, 18)
    c.ellipse(20, 12, 18, 6, E1)
    c.ellipse(20, 10, 14, 5, E2)
    c.ellipse(17, 8, 6, 3, E3)
    for x, y in ((8, 11), (30, 12), (22, 6)):
        c.rect(x, y, 2, 2, E0)
    c.outline(INK)
    return c.crop()


def main():
    write_tiles()
    lantern().save("mine_lantern", "Lanterna de mineiro na face da parede da mina. tools/art/mine.py.")
    beam().save("mine_beam", "Escoramento de vigas de madeira na face da parede da mina. tools/art/mine.py.")
    ore().save("mine_ore", "Monte de cristais de minério no chão da mina. tools/art/mine.py.")
    cart().save("mine_cart", "Vagonete de minério no chão da mina. tools/art/mine.py.")
    rails().save("mine_rails", "Trecho de trilho largado no chão da mina. tools/art/mine.py.")
    gravel().save("mine_gravel", "Cascalho espalhado no chão da mina. tools/art/mine.py.")
    poses = {
        "walk": "em pé",
        "step": "o passo",
        "windup": "o aviso, garras para cima e a broca em brasa",
        "cling": "agarrada à parede, de braços abertos",
        "dizzy": "tonta, de olhos em xis",
    }
    for pose, what in poses.items():
        mole(pose).save(
            "drill_mole_" + pose,
            "Toupeira gigante de broca, chefe da Mina Funda: %s. tools/art/mine.py." % what,
        )
    mole_dig().save("drill_mole_dig", "Toupeira meio enterrada. tools/art/mine.py.")
    mound().save("drill_mole_mound", "Monte de terra da toupeira debaixo do chão. tools/art/mine.py.")


if __name__ == "__main__":
    main()
