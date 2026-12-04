"""Candelabro de parede do castelo, redesenhado a pedido de Marcelo em
2026-12-04 ("aquele castiçal tá muito feio"). Segue a folha do Magnific
castical_a.png (placa em arco atrás, três velas em braços curvos), mas
desenhado à mão no tamanho da face da parede, porque o decalque nesse
tamanho sai borrado.

Uso: python3 tools/art/candelabra.py && python3 tools/pixel_svg.py
"""

from canvas import Canvas
from thicken import MARK

INK = "#1e181e"
PLATE_DARK = "#3b2530"
PLATE = "#5c4232"
PLATE_LIGHT = "#8a5a3c"
GOLD_DARK = "#d99a1c"
GOLD = "#f7c53a"
SHINE = "#fff1a8"
WAX = "#f4f1ea"
WAX_SHADE = "#ddb277"
FLAME = "#f08c2e"
GEM = "#d83a3f"

W, H = 28, 34


def half(c):
    """Metade esquerda, de x 0 a 13. O centro fica entre 13 e 14."""
    # Placa em arco atrás do candelabro.
    for y, x0 in ((5, 11), (6, 9), (7, 8), (8, 7)):
        c.rect(x0, y, 14 - x0, 1, GOLD_DARK)
    c.rect(7, 9, 7, 17, GOLD_DARK)
    for y, x0 in ((6, 11), (7, 10), (8, 9), (9, 8)):
        c.rect(x0, y, 14 - x0, 1, PLATE)
    c.rect(8, 10, 6, 15, PLATE)
    c.rect(8, 10, 1, 15, PLATE_DARK)
    for y, x0 in ((8, 12), (9, 11), (10, 10)):
        c.rect(x0, y, 14 - x0, 1, PLATE_LIGHT)
    c.rect(10, 11, 4, 12, PLATE_LIGHT)
    # Ponta de baixo da placa, com o pingente dourado.
    c.rect(8, 26, 6, 1, GOLD_DARK)
    c.rect(10, 27, 4, 1, GOLD_DARK)
    c.rect(13, 28, 1, 2, GOLD)
    c.px(13, 30, GOLD_DARK)
    # Haste do meio, com um nó.
    c.rect(13, 14, 1, 9, GOLD_DARK)
    c.rect(12, 19, 2, 2, GOLD)
    c.px(13, 19, SHINE)
    # Prato e vela do meio.
    c.rect(11, 13, 3, 1, GOLD)
    c.rect(12, 12, 2, 1, GOLD_DARK)
    c.rect(12, 6, 2, 6, WAX)
    # Braço curvo até a vela da ponta.
    c.rect(6, 22, 6, 1, GOLD_DARK)
    c.rect(5, 21, 7, 1, GOLD)
    c.rect(4, 20, 2, 1, GOLD)
    c.rect(3, 19, 2, 1, GOLD_DARK)
    c.rect(3, 17, 2, 2, GOLD)
    c.px(4, 21, GOLD_DARK)
    # Prato e vela da ponta.
    c.rect(1, 16, 6, 1, GOLD)
    c.rect(2, 15, 4, 1, GOLD_DARK)
    c.rect(3, 9, 2, 6, WAX)


def flames(c):
    # Vela do meio (2 de largura, espelhada).
    for x in (13, 14):
        c.px(x, 1, GOLD)
        c.px(x, 2, SHINE)
        c.px(x, 3, SHINE)
        c.px(x, 4, FLAME)
    c.px(12, 3, GOLD)
    c.px(15, 3, GOLD)
    # Velas das pontas.
    for x0 in (3, 23):
        c.px(x0 + 1, 4, GOLD)
        c.px(x0, 5, GOLD)
        c.px(x0 + 1, 5, SHINE)
        c.px(x0, 6, SHINE)
        c.px(x0 + 1, 6, SHINE)
        c.px(x0, 7, FLAME)
        c.px(x0 + 1, 7, FLAME)


def build():
    c = Canvas(W, H)
    half(c)
    for y in range(H):
        for x in range(14):
            c.p[y][W - 1 - x] = c.p[y][x]
    # Luz vem da esquerda: sombra na cera da direita e no braço direito.
    for y in range(6, 12):
        c.p[y][15] = WAX_SHADE
    for y in range(9, 15):
        c.p[y][24] = WAX_SHADE
    c.px(13, 24, GEM)
    c.px(14, 24, GEM)
    c.px(13, 23, SHINE)
    c.outline(INK)
    flames(c)
    return c


if __name__ == "__main__":
    build().save(
        "candelabra",
        "Candelabro de três velas na parede do castelo.\n"
        "Gerado por tools/art/candelabra.py (redesenho de 2026-12-04).\n" + MARK.lstrip("# "),
    )
