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
    """Copa: silhueta de gomos em volta de uma elipse, luz global do alto à
    esquerda em quatro tons e, por cima, uma trama de tufos de folha, cada
    um com a sombra embaixo à direita e o brilho em cima à esquerda."""
    # Silhueta: gomos em volta da borda e o miolo cheio.
    mask = set()
    n = max(8, int((rx + ry) / size * 1.6))
    lobes = [(cx, cy, rx * 0.78, ry * 0.78)]
    for i in range(n):
        a = (i + rnd(seed, i) * 0.5) * 2 * math.pi / n
        r = size * (0.85 + 0.4 * rnd(seed, i, 1))
        lobes.append((cx + math.cos(a) * (rx - r * 0.8), cy + math.sin(a) * (ry - r * 0.8), r, r * 0.92))
    for lx, ly, lrx, lry in lobes:
        for y in range(int(ly - lry) - 1, int(ly + lry) + 2):
            for x in range(int(lx - lrx) - 1, int(lx + lrx) + 2):
                if ((x + 0.5 - lx) / lrx) ** 2 + ((y + 0.5 - ly) / lry) ** 2 <= 1 and 0 <= x < c.w and 0 <= y < c.h:
                    mask.add((x, y))
    ramp = [G0, G1, G2, G3, G4]

    def light(x, y):
        u, v = (x - cx) / rx, (y - cy) / ry
        return -0.55 * u - 0.85 * v - 0.35 * (u * u + v * v)

    def tone(x, y):
        s = light(x, y)
        if s < -0.75:
            return 1
        if s < -0.05:
            return 2
        if s < 0.45:
            return 3
        return 4 if rnd(seed, x, y) < 0.0 else 3

    for x, y in mask:
        c.p[y][x] = ramp[tone(x, y) if tone(x, y) < 4 else 3]
    # Trama de tufos: cada tufo é um leque de folhas com a borda de baixo
    # escura e o alto claro.
    step = max(5, int(size * 0.75))
    pts = []
    for gy in range(int(cy - ry), int(cy + ry) + 1, step):
        for gx in range(int(cx - rx), int(cx + rx) + 1, step):
            jx = gx + (rnd(seed, gx, gy) - 0.5) * step * 0.9 + (step / 2 if (gy // step) % 2 else 0)
            jy = gy + (rnd(seed, gy, gx, 3) - 0.5) * step * 0.7
            if (int(jx), int(jy)) in mask:
                pts.append((jy, jx))
    pts.sort()
    r = step * 0.62
    for jy, jx in pts:
        t = tone(int(jx), int(jy))
        dark_c = ramp[max(0, t - 1)]
        lit_c = ramp[min(4, t + 1)]
        for y in range(int(jy - r) - 1, int(jy + r) + 2):
            for x in range(int(jx - r) - 1, int(jx + r) + 2):
                if (x, y) not in mask:
                    continue
                dx, dy = x + 0.5 - jx, y + 0.5 - jy
                d = math.hypot(dx, dy)
                if r - 1.3 < d <= r and dy > -0.2 * r and dx + dy > -0.3 * r:
                    c.p[y][x] = dark_c
                elif d <= r * 0.42 and dx + dy < -0.25 * r and t >= 2:
                    c.p[y][x] = lit_c
    # Borda de baixo mais escura, para a copa pesar.
    for x, y in mask:
        if (x, y + 2) not in mask and light(x, y) < 0.2:
            c.p[y][x] = G1


def big_tree(seed=0):
    """Árvore grande, 112 por 128: copa fofa de quase quatro casas, tronco
    grosso com casca e raízes abertas no chão. O pé fica no meio da base."""
    c = Canvas(112, 128)
    # Raízes: quatro grossas que se abrem no chão, afinando para fora.
    for side in (-1, 1):
        for drop, length in [(5, 30), (11, 20)]:
            for i in range(length):
                t = i / length
                x = 56 + side * (9 + i)
                y = 113 + drop * t * t + (2 if drop > 6 else 0) * t
                r = 5.5 * (1 - t) + 1.2
                c.ellipse(x, y, r, r * 0.7, E2)
                c.ellipse(x - 0.8, y - r * 0.3, r * 0.6, r * 0.3, E3)
    # Tronco com casca.
    c.rect(43, 78, 26, 40, E2)
    c.poly([(40, 118), (43, 100), (43, 118)], E2)
    c.poly([(72, 118), (69, 100), (69, 118)], E1)
    c.rect(43, 78, 8, 40, E3)
    c.rect(45, 80, 2, 36, E4)
    c.rect(63, 78, 6, 40, E1)
    for x, y0, h in [(53, 86, 14), (58, 96, 16), (49, 104, 10), (61, 84, 9)]:
        c.rect(x, y0, 1, h, E1)
        c.px(x - 1, y0, E3)
    c.ellipse(56, 82, 13, 4, E1)
    # Copa.
    canopy(c, 56, 46, 52, 42, seed, 11)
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
    canopy(c, 12, 30, 10, 25, seed, 4.5)
    base = c.copy()
    c.outline(G0)
    return c, base


def bush(seed=0):
    """Moita redonda de uma casa."""
    c = Canvas(36, 30)
    canopy(c, 18, 15, 16, 13, seed, 6)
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


EARTH = (E1, E2, E2, E3, E3, E4)


def cliff_face(variant, height=64):
    """Paredão de terra de uma casa de largura e duas de altura: blocos de
    terra lascados em fiadas, com frestas escuras, o pé na sombra e a
    beirada de grama caindo por cima. Os blocos passam da borda e o desenho
    corta, então casas vizinhas emendam sem costura visível."""
    c = Canvas(32, height, E0)
    rows = [(14, 9), (30, 9), (46, 9), (60, 8)]
    for r, (y, ry) in enumerate(rows):
        if y > height:
            break
        x = -8 + ((variant * 7 + r * 11) % 14)
        k = 0
        while x < 44:
            rx = 9 + rnd(variant, r, k) * 5
            boulder(c, x + rx * 0.5, y, rx, ry, seed=variant * 97 + r * 13 + k, tones=EARTH)
            x += rx * 1.55
            k += 1
    c.rect(0, height - 3, 32, 3, E0)
    for xx in range(32):
        d = 4 + int(2.5 * (1 + math.sin(xx * 0.8 + variant * 1.7))) + (3 if rnd(xx, variant, 9) > 0.85 else 0)
        c.rect(xx, 0, 1, d, G3)
        c.px(xx, d - 1, G2)
        c.px(xx, d, G1)
        c.px(xx, d + 1, E0)
    for xx in (3, 10, 18, 26):
        c.px(xx, 1, G4)
        c.px(xx + 1, 2, G4)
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


def boulder(c, cx, cy, rx, ry, moss=False, seed=0, tones=None):
    """Pedra lascada: polígono irregular com faces de luz (alto à esquerda),
    meio-tom e sombra, fresta escura e contorno de pedra funda."""
    d0, d1, m, l1, l2, top = tones or (S2, S3, S4, S5, S6, S7)
    n = 8
    pts = []
    for i in range(n):
        a = (i + 0.5 + (rnd(seed, i) - 0.5) * 0.5) * 2 * math.pi / n
        k = 0.82 + 0.25 * rnd(seed, i, 2)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    inside = []
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            px_, py_ = x + 0.5, y + 0.5
            hit = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > py_) != (yj > py_) and px_ < (xj - xi) * (py_ - yi) / (yj - yi) + xi:
                    hit = not hit
                j = i
            if hit:
                inside.append((x, y))
    cells = set(inside)
    for x, y in inside:
        u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        light = -0.6 * u - 0.9 * v
        color = d1 if light < -0.45 else (m if light < 0.25 else (l1 if light < 0.7 else l2))
        if v < -0.45 and abs(u) < 0.6:
            color = l2 if light > 0 else l1
        c.px(x, y, color)
    # Aresta clara no topo e fresta.
    for x, y in inside:
        if (x, y - 1) not in cells and (x + 0.5 - cx) < rx * 0.3:
            c.px(x, y, top)
    fx = int(cx + (rnd(seed, 9) - 0.3) * rx * 0.6)
    for i in range(int(ry * 0.9)):
        y = int(cy - ry * 0.1) + i
        x = fx + (1 if rnd(seed, i, 4) > 0.6 else 0)
        if (x, y) in cells and (x, y + 2) in cells:
            c.px(x, y, d0)
    for x, y in inside:
        if (x, y + 1) not in cells or (x + 1, y) not in cells:
            c.px(x, y, d0)
    if moss:
        for x, y in inside:
            if (x, y - 2) not in cells and rnd(seed, x, y) < 0.85:
                c.px(x, y, G3 if (x, y - 1) not in cells else G2)
                if rnd(seed, x) < 0.3:
                    c.px(x, y + 1, G2)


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
        boulder(c, x, y, r * 1.05, r * 0.78, moss=y < top + 22, seed=int(x * 13 + y))
    # Boca da caverna: arco de pedras escuras, interior sem fundo.
    mx = w // 2
    c.ellipse(mx, h - 30, 28, 32, S1)
    c.rect(mx - 28, h - 30, 57, 30, S1)
    for i in range(7):
        a = math.pi * (1.0 + i / 6)
        boulder(c, mx + math.cos(a) * 30, h - 26 + math.sin(a) * 34, 9, 7, seed=200 + i)
    c.ellipse(mx, h - 26, 20, 26, S0)
    c.rect(mx - 20, h - 26, 41, 26, S0)
    c.ellipse(mx, h - 22, 15, 20, "#0e0b0d")
    c.rect(mx - 15, h - 22, 31, 22, "#0e0b0d")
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
    boulder(c, 15, 12, 13, 10, moss=seed % 2 == 0, seed=seed + 5)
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
        boulder(c, 22 + math.cos(a) * 16, 22 + math.sin(a) * 9, 5, 4, seed=i)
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
