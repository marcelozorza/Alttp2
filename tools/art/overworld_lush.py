"""Desenhos do mundo de chegada pela referência de Marcelo de 2026-12-04:
mata exuberante vista do alto, árvores grandes de copa fofa com raízes e
sombra no chão, barrancos de terra com trepadeiras e escada de pedra, rio
com cascata e vitórias-régias, ruínas com colunas e musgo, caverna num
paredão de pedras cinzentas, cerca de madeira, vasos, placas e fogueira.

Arte original, desenhada por programa, só com cores da paleta mestra. Luz
do alto à esquerda. Os objetos têm contorno verde-escuro ou de tinta, o chão
não tem contorno.
"""

import math

from canvas import Canvas

INK = "#1e181e"
G0, G1, G2, G3, G4, G5 = "#12332f", "#1f5a3a", "#2f8a45", "#59b84c", "#a4dc5a", "#dff29a"
E0, E1, E2, E3, E4, E5 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"
S0, S1, S2, S3, S4, S5, S6, S7 = "#1b1926", "#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6"
B1, B2, B3, B4, B5 = "#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff"
TE0, TE1, TE2 = "#1b5e63", "#2aa198", "#7fe0c8"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
O0, O1 = "#c85a1e", "#f08c2e"
F0, F1, F2, F3 = "#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"
PK0, PK1, PK2 = "#d9578a", "#e49aa4", "#f9cfd0"
PU2, PU3, PU4 = "#55308f", "#8a59d0", "#c3a0f0"


def rnd(*args):
    """Sorteio fixo de 0 a 1 a partir de inteiros."""
    h = 2166136261
    for a in args:
        h = ((h ^ (a & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 2246822519) & 0xFFFFFFFF
    h ^= h >> 13
    return h / 0xFFFFFFFF


def _shadow_free(c, base, color):
    """Devolve à sombra os pixels que o contorno cobriu."""
    for y in range(c.h):
        for x in range(c.w):
            if base.get(x, y) == color:
                c.p[y][x] = color


# ---------------------------------------------------------------- folhagem


def clump(c, cx, cy, r, light=True):
    """Tufo de folhas: corpo médio, meia-lua escura embaixo à direita, luz em
    cima à esquerda e pontinhos de brilho."""
    c.ellipse(cx, cy, r, r * 0.92, G1)
    c.ellipse(cx - r * 0.18, cy - r * 0.22, r * 0.86, r * 0.76, G2)
    if light:
        c.ellipse(cx - r * 0.36, cy - r * 0.42, r * 0.5, r * 0.42, G3)
        c.px(int(cx - r * 0.45), int(cy - r * 0.6), G4)
        c.px(int(cx - r * 0.2), int(cy - r * 0.5), G4)
    # Recortes de folha na borda de baixo.
    for i in range(3):
        a = math.pi * (0.2 + 0.3 * i)
        c.px(int(cx + math.cos(a) * r * 0.7), int(cy + math.sin(a) * r * 0.7), G1)


def canopy(c, cx, cy, rx, ry, seed, size=7.5):
    """Copa: tufos espalhados num disco, desenhados de trás para a frente
    (de cima para baixo), cada um cobrindo a base do anterior."""
    spots = []
    for ring in range(4):
        n = 1 if ring == 0 else 6 * ring
        for i in range(n):
            a = (i + rnd(seed, ring, i) * 0.6) * 2 * math.pi / n
            d = ring / 3.2
            x = cx + math.cos(a) * rx * d * 0.82
            y = cy + math.sin(a) * ry * d * 0.82
            spots.append((y, x, size * (0.85 + 0.35 * rnd(seed, i, ring, 7))))
    spots.sort()
    for y, x, r in spots:
        clump(c, x, y, r, light=y < cy + ry * 0.55)


def big_tree(seed=0):
    """Árvore grande, 112 por 128: copa fofa de quase quatro casas, tronco
    grosso e raízes abertas no chão. O pé fica no meio da borda de baixo."""
    c = Canvas(112, 128)
    # Raízes e tronco.
    for dx, spread in [(-16, -1), (-7, 0), (7, 0), (16, 1)]:
        x0 = 56 + dx // 2
        for i in range(14):
            x = x0 + int(spread * i * 0.9) + (dx // 3 if i > 8 else 0)
            c.rect(x - 2, 112 + i // 2, 5, 2, E2)
            c.px(x - 2, 112 + i // 2, E3)
    c.rect(44, 84, 24, 32, E2)
    c.rect(44, 84, 7, 32, E3)
    c.rect(46, 84, 2, 32, E4)
    c.rect(62, 84, 6, 32, E1)
    for y in (92, 101, 108):
        c.rect(52, y, 6, 1, E1)
    c.ellipse(56, 119, 22, 5, E2)
    c.ellipse(52, 118, 12, 3, E3)
    # Copa.
    canopy(c, 56, 48, 46, 40, seed, 10)
    base = c.copy()
    c.outline(G0)
    return c, base


def tree_shadow(w=120, h=44):
    """Sombra que a árvore grande deixa na grama, deslocada para baixo e para
    a direita. Só a forma: a cor é a grama escura."""
    c = Canvas(w, h)
    c.ellipse(w / 2, h / 2, w / 2 - 1, h / 2 - 1, G1)
    return c


def cypress(seed=0):
    """Cipreste fino de 24 por 64."""
    c = Canvas(24, 64)
    c.rect(10, 54, 4, 8, E2)
    c.rect(10, 54, 1, 8, E3)
    for i, y in enumerate(range(8, 56, 6)):
        w = 5 + min(i, 5) * 0.7 - max(0, i - 6) * 0.8
        clump(c, 12 + (1 if i % 2 else -1) * 1.5, y, w, light=True)
    base = c.copy()
    c.outline(G0)
    return c, base


def bush(seed=0):
    """Moita redonda de uma casa."""
    c = Canvas(36, 30)
    for x, y, r in [(10, 14, 8), (24, 12, 8), (17, 9, 7), (12, 20, 7.5), (24, 20, 7.5)]:
        clump(c, x + (rnd(seed, x) - 0.5) * 2, y, r)
    base = c.copy()
    c.outline(G0)
    return c, base


def forest_mass(w, h, seed):
    """Mata fechada da borda: copas grandes encavaladas, sem tronco à mostra."""
    c = Canvas(w, h)
    for y in range(-10, h + 20, 22):
        for x in range(-20 + (y // 22 % 2) * 26, w + 30, 52):
            jx = (rnd(seed, x, y) - 0.5) * 12
            jy = (rnd(seed, y, x) - 0.5) * 8
            canopy(c, x + jx, y + jy, 26, 22, seed + x * 7 + y, 9)
    return c


# ---------------------------------------------------------------- chão


def grass_tuft(variant=0):
    """Touceira de capim alto, 16 por 16, para espalhar sobre a grama."""
    c = Canvas(18, 18)
    tips = [(-7, -12), (-3, -15), (2, -16), (6, -12)] if not variant else [(-6, -14), (-1, -16), (4, -14), (7, -9)]
    bx, by = 9, 16
    for tx, ty in tips:
        mx = bx + tx // 2
        c.line(bx + tx // 3, by, mx, by - 7, G2)
        c.line(mx, by - 7, bx + tx, by + ty, G2)
        c.line(bx + tx // 3 + 1, by, mx + 1, by - 7, G3)
        c.line(mx + 1, by - 7, bx + tx + 1, by + ty + 1, G3)
        c.px(bx + tx, by + ty, G4)
    c.rect(bx - 4, by, 9, 1, G1)
    return c


def flower(petal, center=Y1):
    c = Canvas(7, 8)
    c.rect(1, 1, 5, 3, petal)
    c.rect(2, 0, 3, 5, petal)
    c.px(3, 2, center)
    c.px(2, 1, F3 if petal != F3 else F2)
    c.rect(3, 5, 1, 2, G1)
    c.px(2, 6, G2)
    c.px(4, 6, G2)
    return c


def leaf_speck(variant):
    c = Canvas(4, 3)
    if variant % 2:
        c.rows(0, 0, ["..g.", ".dg.", "d..."], {"g": G4, "d": G2})
    else:
        c.rows(0, 0, [".d..", "dgd.", "...d"], {"g": G3, "d": G1})
    return c


def lily(variant):
    c = Canvas(16, 12)
    c.ellipse(8, 6, 7, 5, G2)
    c.ellipse(7, 5, 5, 3.5, G3)
    c.poly([(8, 6), (14, 3), (15, 6)], None)
    for y in range(12):
        for x in range(8, 16):
            if (y - 6) < -(x - 8) * 0.4 and (y - 6) > -(x - 8) * 0.9:
                c.p[y][x] = None
    if variant:
        c.ellipse(6, 5, 2.5, 2, PK1)
        c.px(5, 4, PK2)
        c.px(6, 5, Y1)
    c.outline(G1)
    return c


def cattail():
    c = Canvas(12, 30)
    for x, top in [(3, 4), (7, 0), (10, 7)]:
        c.rect(x, top + 8, 1, 30 - top - 8, G2)
        c.rect(x - 1, top, 3, 9, E2)
        c.px(x - 1, top + 1, E3)
        c.px(x, top - 1, G3)
    c.line(1, 29, 0, 18, G3)
    c.line(9, 29, 11, 20, G3)
    return c


# ---------------------------------------------------------------- barrancos


def cliff_face(variant, height=64):
    """Paredão de terra de uma casa de largura e duas de altura: camadas de
    terra com luz no alto, fendas e o pé escuro. Grama cai por cima."""
    c = Canvas(32, height, E2)
    y = 4
    while y < height - 6:
        h = 9 + int(rnd(variant, y) * 6)
        off = int(rnd(y, variant, 3) * 10)
        c.rect(0, y, 32, 1, E3)
        c.rect(0, y + 1, 32, 1, E3 if rnd(y, 4) > 0.5 else E2)
        c.rect(0, y + h - 1, 32, 1, E1)
        for x in range(off, 32, 13 + off % 4):
            c.rect(x, y + 2, 1, h - 3, E1)
            c.rect(x + 1, y + 2, 1, h - 4, E3)
        y += h
    c.rect(0, height - 6, 32, 6, E1)
    c.rect(0, height - 2, 32, 2, E0)
    # Beirada de grama caindo em pontas.
    for x in range(32):
        d = 4 + int(2.5 * (1 + math.sin(x * 0.9 + variant))) + (2 if rnd(x, variant, 9) > 0.8 else 0)
        c.rect(x, 0, 1, d, G3)
        c.px(x, d - 1, G2)
        c.px(x, d, G1)
    for x in (4, 13, 22, 29):
        c.px(x, 1, G4)
    return c


def vine(length, seed):
    c = Canvas(10, length)
    x = 5
    for y in range(length):
        x += 1 if rnd(seed, y) > 0.7 and x < 7 else (-1 if rnd(seed, y, 2) > 0.7 and x > 2 else 0)
        c.px(x, y, G1)
        if y % 5 == 2:
            c.rect(x - 2, y, 2, 2, G3)
            c.px(x - 2, y, G4)
        if y % 5 == 4:
            c.rect(x + 1, y, 2, 2, G2)
    return c


def stairs(width_tiles=2, height=64):
    """Escada de pedra que sobe o barranco."""
    w = width_tiles * 32
    c = Canvas(w, height)
    for i, y in enumerate(range(0, height, 8)):
        c.rect(0, y, w, 8, S4)
        c.rect(0, y, w, 2, S6)
        c.rect(0, y + 7, w, 1, S2)
        for x in range(4 + (i % 2) * 9, w, 18):
            c.rect(x, y + 2, 1, 5, S3)
    c.rect(0, 0, 3, height, S3)
    c.rect(w - 3, 0, 3, height, S2)
    return c


# ---------------------------------------------------------------- pedra


def boulder(c, cx, cy, rx, ry, moss=False):
    c.ellipse(cx, cy, rx, ry, S3)
    c.ellipse(cx - rx * 0.15, cy - ry * 0.2, rx * 0.82, ry * 0.72, S4)
    c.ellipse(cx - rx * 0.35, cy - ry * 0.4, rx * 0.4, ry * 0.3, S6)
    c.px(int(cx - rx * 0.45), int(cy - ry * 0.5), S7)
    if moss:
        c.ellipse(cx - rx * 0.1, cy - ry * 0.75, rx * 0.55, ry * 0.25, G2)
        c.ellipse(cx - rx * 0.2, cy - ry * 0.82, rx * 0.3, ry * 0.12, G3)


def rock_wall_cave(w=224, h=192, seed=3):
    """Paredão de pedras cinzentas com a boca da caverna no meio da base,
    trepadeiras e musgo. A boca tem 48 de largura."""
    c = Canvas(w, h)
    rows = []
    for row, y in enumerate(range(18, h, 22)):
        for x in range(-6 + (row % 2) * 14, w + 10, 28):
            rows.append((y + (rnd(seed, x, row) - 0.5) * 6, x + (rnd(seed, row, x) - 0.5) * 8, row))
    rows.sort()
    for y, x, row in rows:
        r = 15 + rnd(seed, int(x), int(y)) * 4
        # Silhueta de morro: as pedras ficam dentro de uma curva que abre
        # para baixo, sem tocar as bordas do desenho.
        u = abs(x - w / 2) / (w / 2 - 16)
        top = 18 + (h - 60) * u**2
        if y < top or u > 1.0 or x < r or x > w - r:
            continue
        boulder(c, x, y, r, r * 0.8, moss=y < top + 22)
    # Boca da caverna.
    mx = w // 2
    c.ellipse(mx, h - 34, 30, 30, S2)
    c.rect(mx - 30, h - 34, 61, 34, S2)
    c.ellipse(mx, h - 30, 24, 26, S0)
    c.rect(mx - 24, h - 30, 49, 30, S0)
    c.ellipse(mx, h - 26, 18, 20, "#0e0b0d")
    c.rect(mx - 18, h - 26, 37, 26, "#0e0b0d")
    base = c.copy()
    c.outline(INK)
    for x0, length in [(34, 46), (68, 30), (128, 40), (158, 54)]:
        c.blit(vine(length, x0), x0, 30)
    return c


def pillar(broken=False, seed=0):
    """Coluna de ruína com musgo, 28 por 72 (quebrada fica mais baixa)."""
    h = 52 if broken else 72
    c = Canvas(28, h)
    top = 10 if not broken else 4
    c.rect(4, top, 20, h - top - 8, S5)
    c.rect(4, top, 6, h - top - 8, S6)
    c.rect(19, top, 5, h - top - 8, S3)
    for x in (9, 14):
        c.rect(x, top + 4, 1, h - top - 14, S4)
    c.rect(1, h - 10, 26, 10, S4)
    c.rect(1, h - 10, 26, 2, S6)
    c.rect(1, h - 2, 26, 2, S2)
    if not broken:
        c.rect(1, 2, 26, 9, S4)
        c.rect(1, 2, 26, 2, S6)
        c.rect(1, 10, 26, 1, S2)
    else:
        c.poly([(4, top), (10, top - 4), (15, top + 2), (24, top - 2), (24, top + 3), (4, top + 3)], S5)
    for y, x in [(top + 6, 5), (top + 20, 17), (h - 14, 6)]:
        c.ellipse(x + 3, y, 5, 3, G2)
        c.ellipse(x + 2, y - 1, 3, 1.5, G3)
    c.blit(vine(h - 20, seed), 13, top + 2)
    c.outline(INK)
    return c


def ruin_wall(seed=0):
    """Pedaço de muro caído, 72 por 48, com blocos e musgo."""
    c = Canvas(72, 48)
    heights = [30, 34, 36, 33, 26, 22, 28, 18]
    for i, hh in enumerate(heights):
        x = i * 9
        for row, y in enumerate(range(48 - hh, 46, 8)):
            c.rect(x, y, 9, 8, S4)
            c.rect(x, y, 9, 1, S6)
            c.rect(x, y, 1, 8, S5)
            c.rect(x + 8, y, 1, 8, S2)
            c.rect(x, y + 7, 9, 1, S3)
        c.rect(x, 48 - hh - 2, 9, 4, G2)
        c.rect(x + 1, 48 - hh - 3, 5, 2, G3)
    c.blit(vine(30, seed), 18, 16)
    c.blit(vine(24, seed + 1), 50, 22)
    c.outline(INK)
    return c


def stone(seed=0):
    c = Canvas(30, 24)
    boulder(c, 15, 12, 13, 10, moss=seed % 2 == 0)
    c.outline(INK)
    return c


def pebbles(seed):
    c = Canvas(12, 6)
    for i in range(3):
        x, y = int(rnd(seed, i) * 9), int(rnd(seed, i, 1) * 3) + 1
        c.rect(x, y, 3, 2, E4)
        c.px(x, y, E5)
        c.px(x + 2, y + 1, E2)
    return c


# ---------------------------------------------------------------- água


def waterfall(w=64, h=72, frame=0):
    c = Canvas(w, h, B3)
    for x in range(0, w, 4):
        o = (x * 7 + frame * 6) % 16
        for y in range(-16 + o, h, 16):
            c.rect(x + 1, y, 2, 9, B4)
            c.rect(x + 1, y, 1, 4, B5)
    c.rect(0, 0, w, 3, B5)
    c.rect(0, 0, 3, h, B2)
    c.rect(w - 3, 0, 3, h, B2)
    for x in range(0, w, 3):
        r = 4 + int(rnd(x, frame) * 5)
        c.ellipse(x + 1, h - 4, r * 0.6, r * 0.6, F3 if x % 2 else B5)
    return c


# ---------------------------------------------------------------- objetos


def fence_post_run(n):
    """Cerca de madeira com n vãos de 32."""
    w = n * 32 + 8
    c = Canvas(w, 36)
    for y in (12, 22):
        c.rect(0, y, w, 4, E3)
        c.rect(0, y, w, 1, E4)
        c.rect(0, y + 3, w, 1, E1)
    for x in range(0, w, 32):
        c.rect(x, 4, 8, 30, E2)
        c.rect(x, 4, 3, 30, E3)
        c.rect(x + 7, 4, 1, 30, E1)
        c.rect(x + 1, 2, 6, 2, E3)
        c.px(x + 2, 2, E4)
    c.outline(INK)
    return c


def pot(variant=0):
    c = Canvas(22, 24)
    main, light, dark = (E2, E3, E1) if variant == 0 else (B3, B4, B2)
    c.ellipse(11, 14, 9.5, 8.5, main)
    c.ellipse(9, 12, 5, 4, light)
    c.rect(6, 3, 10, 4, main)
    c.rect(5, 2, 12, 2, dark)
    c.rect(7, 4, 8, 1, E0 if variant == 0 else B1)
    c.ellipse(15, 18, 4, 3, dark)
    c.px(7, 10, F2)
    c.outline(INK)
    return c


def sign_post():
    c = Canvas(30, 34)
    c.rect(13, 16, 5, 17, E2)
    c.rect(13, 16, 2, 17, E3)
    c.rect(3, 4, 24, 14, E3)
    c.rect(3, 4, 24, 2, E4)
    c.rect(3, 16, 24, 2, E1)
    for y in (8, 12):
        c.rect(7, y, 16, 1, E1)
    c.outline(INK)
    return c


def campfire(frame=0):
    c = Canvas(44, 36)
    for i in range(10):
        a = i * 2 * math.pi / 10
        boulder(c, 22 + math.cos(a) * 16, 22 + math.sin(a) * 9, 5, 4)
    c.ellipse(22, 22, 10, 5, E1)
    for dx in (-4, 0, 4):
        c.rect(22 + dx - 1, 18, 3, 8, E2)
    flick = 1 if frame else 0
    c.poly([(14, 24), (22, 4 + flick * 2), (30, 24)], O0)
    c.poly([(16, 24), (21 - flick, 9), (26, 24)], O1)
    c.poly([(18, 24), (22, 13), (25, 24)], Y1)
    c.rect(20, 20, 4, 4, Y2)
    c.outline(INK)
    return c


def stone_bridge(length=96, width=64):
    """Ponte de pedra no sentido norte-sul, com mureta dos dois lados."""
    c = Canvas(width, length)
    c.rect(6, 0, width - 12, length, S5)
    for y in range(0, length, 12):
        c.rect(6, y, width - 12, 1, S3)
        for x in range(10 + (y // 12 % 2) * 10, width - 6, 20):
            c.rect(x, y + 1, 1, 11, S3)
    c.rect(6, 0, width - 12, 2, S6)
    for x in (0, width - 8):
        c.rect(x, 0, 8, length, S4)
        c.rect(x, 0, 3, length, S6)
        c.rect(x + 7, 0, 1, length, S2)
    c.outline(INK)
    return c


def wood_bridge(length=64, width=96):
    """Ponte de tábuas no sentido leste-oeste."""
    c = Canvas(width, length)
    for x in range(0, width, 8):
        c.rect(x, 6, 8, length - 12, E3)
        c.rect(x, 6, 1, length - 12, E4)
        c.rect(x + 7, 6, 1, length - 12, E1)
    for y in (2, length - 8):
        c.rect(0, y, width, 6, E2)
        c.rect(0, y, width, 2, E3)
    for x in range(0, width, 24):
        c.rect(x, 0, 6, length, E1)
        c.rect(x, 0, 2, length, E2)
    c.outline(INK)
    return c
