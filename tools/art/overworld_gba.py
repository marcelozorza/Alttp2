"""Desenhos do mundo de chegada no estilo dos RPGs de Game Boy Advance
(pedido de Marcelo em 2026-12-04): grama clara com tufos em padrão regular,
capim alto, árvores de copa redonda que se sobrepõem em fileiras, caminho de
areia com borda macia, lago com margem e espuma, barranco de pedra, casas de
telhado vermelho, cerca branca, flores, pedras e ponte de madeira.

Arte original, só com as cores da paleta mestra. Luz do alto à esquerda,
sombreado limpo de um ou dois tons, contorno escuro nos objetos e nenhum
contorno no chão.
"""

from canvas import Canvas

INK = "#1e181e"
G0, G1, G2, G3, G4, G5 = "#12332f", "#1f5a3a", "#2f8a45", "#59b84c", "#a4dc5a", "#dff29a"
E0, E1, E2, E3, E4, E5 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"
S1, S2, S3, S4, S5, S6, S7 = "#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6"
B1, B2, B3, B4, B5 = "#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
F0, F1, F2, F3 = "#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"
PK0, PK1, PK2 = "#d9578a", "#e49aa4", "#f9cfd0"
T = 32


def _hash(x, y, salt=0):
    h = (x * 374761393 + y * 668265263 + salt * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


# ---------------------------------------------------------------- chão


def blade(c, x, y, dark=G2, light=G4):
    """Tufo em V, a marca da grama dos RPGs portáteis: duas folhas escuras
    abertas e a ponta clara."""
    for dx, dy in [(0, -2), (0, -1), (1, 0), (2, -1), (3, 0), (4, -1), (4, -2)]:
        c.px(x + dx, y + dy, dark)
    c.px(x, y - 3, light)
    c.px(x + 4, y - 3, light)
    c.px(x + 2, y - 2, light)


def grass(variant):
    """Grama: tom claro e tufos em V de dois tons numa grade desencontrada,
    densa o bastante para ler como padrão, como nos RPGs portáteis."""
    c = Canvas(T, T, G3)
    spots = [(2, 4), (18, 3), (10, 11), (26, 11), (2, 19), (18, 19), (10, 27), (26, 27)]
    if variant == 1:
        spots = [(x + 4 if y % 16 < 8 else x - 2, y) for x, y in spots]
    for i, (x, y) in enumerate(spots):
        blade(c, x, y)
        if (i + variant) % 3 == 0:
            c.px(x + 2, y - 2, G5)
    for x, y in [(14, 7), (30, 15), (6, 15), (22, 23), (14, 31), (30, 31)]:
        c.px(x, y, G4)
    if variant == 2:
        c = grass(0)
        for x, y, petal in [(9, 8, F3), (24, 23, Y1)]:
            flower(c, x, y, petal)
    return c


def flower(c, x, y, petal, center=Y0):
    for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
        c.px(x + dx, y + dy, petal)
    c.px(x, y, center)
    c.px(x + 1, y + 2, G2)


def flowers(frame):
    """Canteiro: quatro flores por casa, vermelhas e brancas alternadas, com
    folhas e miolo amarelo. Dois quadros de balanço."""
    c = Canvas(T, T, G3)
    for qy in (0, 16):
        for qx in (0, 16):
            petal = R2 if (qx + qy) % 32 == 0 else F3
            shade = R1 if petal == R2 else F1
            x, y = qx + 7 + (1 if frame and qx else 0), qy + 6
            c.rect(x - 4, y + 5, 3, 2, G2)
            c.rect(x + 2, y + 5, 3, 2, G2)
            c.px(x - 4, y + 4, G4)
            c.px(x + 4, y + 4, G4)
            c.rect(x - 2, y - 3, 5, 7, petal)
            c.rect(x - 3, y - 2, 7, 5, petal)
            c.rect(x - 1, y - 4, 3, 1, petal)
            c.rect(x - 1, y + 4, 3, 1, petal)
            c.rect(x + 2, y + 1, 2, 2, shade)
            c.px(x + 1, y + 3, shade)
            c.rect(x - 1, y - 1, 3, 3, Y1)
            c.px(x - 1, y - 1, Y2)
            c.px(x + 1, y + 1, Y0)
            c.px(x - 2, y - 2, F3 if petal == R2 else F2)
            c.rect(x, y + 5, 1, 3, G1)
    return c


def tall_grass(frame):
    """Capim alto: quatro touceiras por casa, cada uma um leque de folhas
    curvas com a ponta clara e o pé sombreado. Dois quadros de balanço."""
    c = Canvas(T, T, G2)
    for qy in (0, 16):
        for qx in (0, 16):
            bx, by = qx + 8, qy + 15
            c.ellipse(bx, by - 1, 7, 2.5, G1)
            sway = 1 if frame and (qx + qy) % 32 == 0 else 0
            for tip_x, tip_y in [(-7, -9), (-3, -13), (2, -14), (6, -10)]:
                tx, ty = bx + tip_x + sway, by + tip_y
                mx = bx + tip_x // 2
                c.line(bx + tip_x // 3, by - 2, mx, by - 7, G3)
                c.line(mx, by - 7, tx, ty, G3)
                c.line(bx + tip_x // 3 + 1, by - 2, mx + 1, by - 7, G1)
                c.line(mx + 1, by - 7, tx + 1, ty + 1, G1)
                c.px(tx, ty, G4)
                c.px(tx, ty + 1, G4)
            c.px(bx - 1, by - 3, G4)
    return c


def sand(variant):
    """Caminho de areia: claro, com grãos espaçados."""
    c = Canvas(T, T, E4)
    grains = [(5, 4), (20, 7), (12, 14), (27, 18), (3, 24), (17, 27)]
    if variant:
        grains = [(9, 3), (25, 10), (3, 13), (16, 20), (28, 28), (8, 29)]
    for x, y in grains:
        c.px(x, y, E3)
        c.px(x + 1, y, E3)
        c.px(x, y - 1, E5)
    return c


def sand_edge():
    """Borda do caminho sobre a grama, 32 por 6: a grama avança com a beira
    ondulada e uma linha de sombra na areia logo abaixo. O MapView gira para
    os quatro lados."""
    c = Canvas(T, 6)
    heights = [2, 3, 3, 2, 2, 3, 4, 3, 2, 2, 3, 3, 2, 2, 3, 4, 4, 3, 2, 2, 3, 3, 2, 3, 4, 3, 2, 2, 3, 3, 2, 2]
    for x, h in enumerate(heights):
        c.rect(x, 0, 1, h, G3)
        c.px(x, h - 1, G4 if x % 7 == 3 else G3)
        c.px(x, h, E3)
    return c


def water(frame):
    """Água funda: azul firme com cristas claras em fileiras desencontradas."""
    c = Canvas(T, T, B3)
    for x, y in [(3, 5), (19, 9), (9, 18), (24, 23), (2, 28)]:
        x = (x + frame * 3) % T
        for i in range(6):
            c.px((x + i) % T, y + (0 if 0 < i < 5 else 1), B4)
        c.px((x + 2) % T, y - 1, B5)
    return c


def shore():
    """Margem do lago, 32 por 9, com a terra em cima: beirada de terra com a
    sombra dela na água e a espuma clara logo depois."""
    c = Canvas(T, 9)
    for x in range(T):
        lip = 3 + (1 if x % 11 in (4, 5, 6) else 0)
        c.rect(x, 0, 1, lip, E3)
        c.px(x, 0, G3)
        c.px(x, lip, E2)
        c.rect(x, lip + 1, 1, 2, B2)
        if x % 5 != 0:
            c.px(x, lip + 3, B5)
        c.px(x, lip + 4, B4 if x % 3 else B3)
    return c


def bridge():
    """Ponte de tábuas no sentido norte-sul."""
    c = Canvas(T, T)
    c.rect(2, 0, 28, T, E3)
    for y in range(0, T, 8):
        c.rect(2, y, 28, 1, E1)
        c.rect(2, y + 1, 28, 1, E4)
        c.px(6, y + 4, E2)
        c.px(25, y + 4, E2)
    c.rect(0, 0, 3, T, E1)
    c.rect(29, 0, 3, T, E1)
    c.rect(0, 0, 1, T, E2)
    c.rect(31, 0, 1, T, INK)
    return c


def snow(variant):
    c = Canvas(T, T, F2)
    marks = [(4, 7, 6), (19, 14, 7), (8, 25, 6)] if not variant else [(15, 5, 6), (3, 19, 7), (22, 26, 5)]
    for x, y, w in marks:
        c.rect(x, y, w, 1, B5)
        c.rect(x + 1, y + 1, w - 2, 1, F1)
    for x, y in [(25, 4), (12, 13), (28, 28)]:
        c.px(x, y, F3)
    return c


def paving(variant):
    """Calçada do castelo: lajes de pedra roxa, junta escura, quina clara."""
    c = Canvas(T, T, "#55308f")
    dark, light = "#2e1a4f", "#8a59d0"
    for y0, offset in ((0, 0), (16, 8 if not variant else 0)):
        c.rect(0, y0, T, 1, light)
        c.rect(0, y0 + 15, T, 1, dark)
        for x in range(offset, T + 16, 16):
            c.rect(x % T, y0, 1, 15, light)
            c.rect((x - 1) % T, y0 + 1, 1, 15, dark)
    return c


def ruin_slab(variant):
    c = Canvas(T, T, S5)
    c.rect(0, 0, T, 1, S6)
    c.rect(0, 0, 1, T, S6)
    c.rect(0, T - 1, T, 1, S3)
    c.rect(T - 1, 0, 1, T, S3)
    pts = [(9, 0), (11, 8), (8, 14), (14, 22), (12, 31)] if not variant else [(0, 11), (9, 14), (17, 10), (31, 16)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        c.line(x0, y0, x1, y1, S3)
    for x, y in [(21, 21), (4, 25)]:
        blade(c, x, y, G2, G4)
    return c


# ---------------------------------------------------------------- objetos


def tree(variant):
    """Árvore de 32 por 48 com o pé na casa dela e a copa subindo meia casa
    sobre a de cima, para as fileiras se sobreporem como nos RPGs portáteis.
    Copa simétrica em gomos, três tons de verde e contorno escuro."""
    c = Canvas(T, 48)
    # Tronco curto com raiz.
    c.rect(12, 34, 8, 11, E2)
    c.rect(12, 34, 3, 11, E3)
    c.rect(19, 34, 1, 11, E1)
    c.rect(10, 43, 12, 2, E2)
    c.rect(10, 43, 3, 1, E3)
    # Silhueta da copa: gomos redondos.
    lobes = [(16, 9, 9.5, 8), (8, 17, 7.5, 7.5), (24, 17, 7.5, 7.5), (10, 27, 8, 7), (22, 27, 8, 7), (16, 22, 11, 11)]
    for cx, cy, rx, ry in lobes:
        c.ellipse(cx, cy, rx, ry, G1)
    # Meio-tom: os mesmos gomos encolhidos para cima e para a esquerda.
    for cx, cy, rx, ry in lobes:
        c.ellipse(cx - 1, cy - 1.5, rx - 2, ry - 2.5, G2)
    # Luz: um gomo claro no alto de cada gomo grande.
    for cx, cy, r in [(13, 6, 4.5), (6, 14, 3.5), (21, 13, 3.5), (8, 24, 3), (18, 20, 3.5)]:
        c.ellipse(cx, cy, r, r * 0.8, G3)
    for x, y in [(11, 4), (12, 4), (5, 12), (20, 11), (7, 22), (17, 18)]:
        c.px(x, y, G4)
    # Dobras escuras entre os gomos.
    for x, y in [(16, 16), (15, 17), (9, 24), (23, 24), (16, 30), (17, 31), (26, 21)]:
        c.px(x, y, G0)
    if variant:
        for x, y in [(23, 8), (12, 29), (25, 26)]:
            c.px(x, y, G3)
            c.px(x + 1, y, G3)
    base = c.copy()
    c.outline(INK)
    # Sombra do pé, sem contorno.
    for x in range(6, 27):
        if base.get(x, 45) is None:
            c.px(x, 45, G2)
            c.px(x, 46, G2 if 8 < x < 24 else None)
    return c


def forest_top():
    """Copa contínua para o miolo da mata: só gomos, sem tronco."""
    c = Canvas(T, T, G1)
    for cx, cy in [(8, 8), (24, 8), (16, 20), (0, 20), (32, 20), (8, 32), (24, 32)]:
        c.ellipse(cx, cy, 7, 6.5, G2)
        c.ellipse(cx - 1.5, cy - 2, 3.5, 2.5, G3)
        c.px(cx - 3, cy - 3, G4)
        c.px(cx + 4, cy + 4, G0)
    return c


def house():
    """Casa de 4 por 3 casas e meia (128 por 112): telhado vermelho em telhas,
    paredes claras, duas janelas e a porta. Só cenário."""
    c = Canvas(128, 112)
    # Paredes.
    c.rect(8, 56, 112, 52, F2)
    c.rect(8, 56, 112, 3, F1)
    c.rect(114, 56, 6, 52, F1)
    c.rect(8, 104, 112, 4, F0)
    # Base de pedra.
    c.rect(8, 100, 112, 4, S5)
    # Janelas com moldura de madeira.
    for x in (20, 84):
        c.rect(x, 68, 24, 18, E2)
        c.rect(x + 2, 70, 20, 14, B3)
        c.rect(x + 2, 70, 20, 4, B4)
        c.rect(x + 11, 70, 2, 14, E2)
        c.px(x + 4, 72, B5)
        c.px(x + 5, 72, B5)
        c.rect(x - 1, 86, 26, 2, E3)
    # Porta.
    c.rect(54, 72, 20, 32, E2)
    c.rect(56, 74, 16, 30, E3)
    c.rect(63, 74, 2, 30, E2)
    c.px(68, 89, Y1)
    c.rect(52, 104, 24, 4, S6)
    # Telhado: telhas em fileiras, beiral escuro.
    c.poly([(0, 58), (12, 4), (116, 4), (127, 58)], R2)
    for y in range(10, 56, 8):
        c.rect(4, y, 120, 1, R1)
        for x in range(8 + (y // 8 % 2) * 6, 124, 12):
            c.rect(x, y - 7, 1, 7, R1)
    c.rect(12, 4, 104, 3, R3)
    c.rect(0, 56, 128, 3, R0)
    # Chaminé.
    c.rect(92, 0, 12, 14, S4)
    c.rect(92, 0, 12, 2, S6)
    c.rect(100, 2, 4, 12, S3)
    # Limpa o que o polígono pôs fora do contorno do telhado.
    for y in range(4, 58):
        for x in range(128):
            left = 12 - (y - 4) * 12 / 54
            right = 116 + (y - 4) * 11 / 54
            if (x < left or x > right) and c.get(x, y) in (R1, R2, R3):
                c.p[y][x] = None
    c.outline(INK)
    return c


def fence(kind):
    """Cerca branca de madeira. kind: "h" horizontal, "v" vertical."""
    c = Canvas(T, T)
    if kind == "h":
        c.rect(0, 12, T, 4, F2)
        c.rect(0, 12, T, 1, F3)
        c.rect(0, 15, T, 1, F1)
        c.rect(0, 20, T, 3, F2)
        c.rect(0, 22, T, 1, F1)
        for x in (4, 20):
            c.rect(x, 6, 6, 22, F2)
            c.rect(x, 6, 2, 22, F3)
            c.rect(x + 5, 6, 1, 22, F1)
            c.rect(x + 1, 5, 4, 1, F2)
    else:
        c.rect(13, 0, 6, T, F2)
        c.rect(13, 0, 2, T, F3)
        c.rect(18, 0, 1, T, F1)
        c.rect(12, 6, 8, 6, F2)
        c.rect(12, 22, 8, 6, F2)
    base = c.copy()
    c.outline(INK)
    for x in range(T):
        if base.get(x, 27) is not None and c.get(x, 28) == INK:
            c.px(x, 29, G2)
    return c


def rock():
    """Pedra redonda que bloqueia a passagem."""
    c = Canvas(T, T)
    c.ellipse(16, 29, 13, 3, G2)
    c.ellipse(16, 18, 13, 11, S4)
    c.ellipse(13, 15, 9, 7.5, S5)
    c.ellipse(11, 12, 4, 3, S6)
    c.px(9, 11, S7)
    c.ellipse(21, 24, 7, 3, S3)
    c.line(18, 9, 20, 15, S3)
    base = c.copy()
    c.outline(INK)
    for y in range(27, T):
        for x in range(T):
            if base.get(x, y) == G2 and c.get(x, y) == INK:
                c.p[y][x] = G2
    return c


def cliff(kind):
    """Barranco de rocha marrom visto de frente: lascas de pedra irregulares
    com luz no alto à esquerda, frestas escuras e o pé sombreado. kind "a" e
    "b" alternam as lascas para a parede não repetir."""
    c = Canvas(T, T, E1)
    slabs = [(0, 0, 13, 9), (13, 0, 19, 7), (2, 9, 11, 10), (13, 7, 11, 12), (24, 7, 8, 11), (0, 19, 9, 11), (9, 19, 14, 11), (23, 18, 9, 12)]
    if kind == "b":
        slabs = [(0, 0, 9, 8), (9, 0, 16, 10), (25, 0, 7, 9), (0, 8, 15, 11), (15, 10, 17, 9), (0, 19, 12, 11), (12, 19, 11, 11), (23, 19, 9, 11)]
    for x, y, w, h in slabs:
        c.rect(x + 1, y + 1, w - 2, h - 2, E2)
        c.rect(x + 1, y + 1, w - 3, 1, E3)
        c.rect(x + 1, y + 1, 1, h - 3, E3)
        c.px(x + 2, y + 2, E4)
        c.rect(x + 2, y + h - 2, w - 3, 1, E1)
        c.px(x + 1, y + 1, E1)
        c.px(x + w - 2, y + 1, E1)
    c.rect(0, 29, T, 3, E0)
    for x in range(0, T, 3):
        c.px(x, 28, E0)
    return c


def cliff_lip():
    """Beirada de grama no alto do barranco, 32 por 8, com a grama caindo
    em pontas sobre a rocha."""
    c = Canvas(T, 8)
    drops = [4, 5, 6, 5, 4, 4, 5, 7, 6, 5, 4, 4, 5, 6, 5, 4, 4, 5, 6, 7, 6, 5, 4, 5, 5, 4, 4, 5, 6, 5, 4, 4]
    for x, h in enumerate(drops):
        c.rect(x, 0, 1, h, G3)
        c.px(x, h - 1, G2)
        c.px(x, h, G1)
    for x in (3, 11, 19, 27):
        c.px(x, 1, G4)
    return c


def cave():
    """Boca da caverna no barranco, 64 por 64: arco de pedra e escuro."""
    c = Canvas(64, 64)
    c.ellipse(32, 40, 26, 26, E2)
    c.rect(6, 40, 52, 24, E2)
    c.ellipse(30, 36, 22, 22, E3)
    c.ellipse(32, 42, 18, 18, E1)
    c.rect(14, 42, 36, 22, E1)
    c.ellipse(32, 44, 15, 15, INK)
    c.rect(17, 44, 30, 20, INK)
    for x, y in [(12, 24), (48, 22), (22, 16), (40, 14)]:
        c.rect(x, y, 4, 2, E4)
    c.outline(INK)
    return c


def sign():
    """Placa de madeira fincada, para os avisos do mundo."""
    c = Canvas(T, T)
    c.rect(14, 18, 4, 11, E2)
    c.rect(14, 18, 1, 11, E3)
    c.rect(5, 6, 22, 14, E3)
    c.rect(5, 6, 22, 2, E4)
    c.rect(5, 18, 22, 2, E2)
    for y in (10, 14):
        c.rect(9, y, 14, 1, E1)
    c.outline(INK)
    c.rect(11, 29, 10, 1, G2)
    return c
