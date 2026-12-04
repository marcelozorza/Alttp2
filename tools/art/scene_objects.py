"""Objetos de cena das dungeons no acabamento de GBA de 2026-12-04: baú
fechado e aberto, caixa leve, bloco pesado, interruptor de chão solto e
apertado e o disco dos botões do HUD.

Cada desenho mantém o tamanho e a base dos anteriores, porque o código
posiciona pelo tamanho (items/chest.gd, objects/light_crate.tscn,
objects/heavy_block.tscn, objects/floor_switch.gd, ui/hud.gd). O contorno de
fora, de 2 pixels na tinta, é desenhado aqui dentro do quadro.

Uso: cd tools/art && python3 scene_objects.py && python3 ../pixel_svg.py
"""

from canvas import Canvas, noise
from kit import vnoise
from thicken import MARK

INK = "#1e181e"
INK_SOFT = "#2a2329"
BLACK = "#0e0b0d"

# Vermelho do baú, do escuro ao brilho.
RED_0 = "#5e1830"
RED_1 = "#7c1d34"
RED_2 = "#9c2338"
RED_3 = "#ba2e3b"
RED_4 = "#d83a3f"
RED_5 = "#f0705c"
# Dourado das cantoneiras e da fechadura.
GOLD_0 = "#b87a18"
GOLD_1 = "#d99a1c"
GOLD_2 = "#f7c53a"
GOLD_3 = "#fff1a8"
# Madeira da caixa.
WOOD_0 = "#3b2530"
WOOD_1 = "#5c4232"
WOOD_2 = "#744c38"
WOOD_3 = "#8a5a3c"
WOOD_4 = "#a26e45"
WOOD_5 = "#b9824e"
WOOD_6 = "#cfa268"
WOOD_7 = "#ddb277"
WOOD_8 = "#e8c98e"
WOOD_9 = "#f3dfa6"
# Pedra fria do bloco e do interruptor.
ST_0 = "#1b1926"
ST_1 = "#262335"
ST_2 = "#2f2c42"
ST_3 = "#3a3750"
ST_4 = "#433f5a"
ST_5 = "#55526f"
ST_6 = "#615e7c"
ST_7 = "#6d6a89"
ST_8 = "#7c7b99"
ST_9 = "#8b8aa8"
ST_10 = "#9a9ab5"
ST_11 = "#a9aac2"
ST_12 = "#bfc0d4"
ST_13 = "#d6d8e6"

HEADER_END = "Gerado por tools/art/scene_objects.py (redesenho de 2026-12-04).\n" + MARK.lstrip("# ")


def ink2(c):
    """Contorno de fora de 2 pixels: um quadrado e um redondo por fora."""
    c.outline(INK, diagonal=True)
    c.outline(INK)


def hline(c, x0, x1, y, color):
    c.rect(x0, y, x1 - x0 + 1, 1, color)


def vline(c, x, y0, y1, color):
    c.rect(x, y0, 1, y1 - y0 + 1, color)


# ---------------------------------------------------------------- baú


def chest_body(c, top):
    """Corpo do baú, de `top` até a linha 28: tábuas vermelhas entre
    cantoneiras douradas, com o pé escuro."""
    for y in range(top, 28):
        hline(c, 7, 24, y, RED_3)
    # Sombra da tampa ou da borda logo abaixo dela.
    hline(c, 7, 24, top, RED_1)
    hline(c, 7, 24, top + 1, RED_2)
    # Uma junta de tábua no meio e a luz acima dela.
    seam = top + (28 - top) // 2 + 1
    hline(c, 7, 24, seam, RED_1)
    hline(c, 7, 24, seam + 1, RED_4)
    hline(c, 8, 12, seam + 1, RED_5)
    # Luz na esquerda das tábuas, sombra na direita.
    for y in range(top + 2, 28):
        if y not in (seam,):
            c.px(7, y, RED_4)
            c.px(24, y, RED_2)
    hline(c, 7, 24, 27, RED_1)
    # Cantoneiras: a da esquerda pega luz, a da direita fica na sombra.
    for y in range(top, 28):
        c.px(3, y, GOLD_2)
        c.px(4, y, GOLD_3 if y == top + 1 else GOLD_2)
        c.px(5, y, GOLD_1)
        c.px(6, y, GOLD_0)
        c.px(25, y, GOLD_2)
        c.px(26, y, GOLD_1)
        c.px(27, y, GOLD_1)
        c.px(28, y, GOLD_0)
    # Rebites nas cantoneiras.
    for y in (top + 3, 25):
        c.px(4, y, GOLD_0)
        c.px(26, y, GOLD_0)
    # Pé do baú.
    hline(c, 3, 28, 28, WOOD_1)
    hline(c, 3, 6, 28, GOLD_0)
    hline(c, 25, 28, 28, GOLD_0)


def chest_lock(c, y0, open_=False):
    """Placa da fechadura, de x 13 a 18. Aberta, fica sem o ferrolho."""
    rows = [
        ".gGGGg",
        "gGSGGgb" [:6],
        "gGGGgb",
        "gGkkgb",
        "gGkkgb",
        "gGGkgb",
        "bggggb",
    ]
    if open_:
        rows = [
            "gGGGgb",
            "gGkkgb",
            "gGGkgb",
            "bggggb",
        ]
    colors = {"g": GOLD_1, "G": GOLD_2, "S": GOLD_3, "b": GOLD_0, "k": INK}
    c.rows(13, y0, rows, colors)


def chest():
    c = Canvas(32, 32)
    # Tampa abaulada: um meio cilindro deitado, do topo à linha 17.
    lid_rows = {6: (7, 24), 7: (5, 26), 8: (4, 27)}
    for y in range(6, 18):
        x0, x1 = lid_rows.get(y, (3, 28))
        hline(c, x0, x1, y, RED_4)
    # Volume do cilindro: claro no alto, escurece para a frente.
    shade = {6: RED_4, 7: RED_4, 8: RED_4, 9: RED_4, 10: RED_4, 11: RED_4,
             12: RED_3, 13: RED_3, 14: RED_3, 15: RED_2, 16: RED_2}
    for y, color in shade.items():
        x0, x1 = lid_rows.get(y, (3, 28))
        hline(c, max(x0, 7), min(x1, 24), y, color)
    # Brilho comprido da tampa, mais forte à esquerda.
    hline(c, 8, 21, 8, RED_5)
    hline(c, 9, 13, 9, RED_5)
    c.px(23, 8, RED_5)
    hline(c, 7, 24, 7, RED_4)
    # Faixas douradas que abraçam a tampa nas pontas.
    for y in range(6, 17):
        x0, x1 = lid_rows.get(y, (3, 28))
        lo = max(x0, 3)
        hline(c, lo, 6, y, GOLD_2)
        hline(c, 25, min(x1, 28), y, GOLD_1)
        if x0 <= 3:
            c.px(3, y, GOLD_1 if y > 12 else GOLD_2)
        c.px(6, y, GOLD_0)
        c.px(25, y, GOLD_2)
        if x1 >= 28:
            c.px(28, y, GOLD_0)
    for y in range(8, 13):
        c.px(4, y, GOLD_3)
    c.px(5, 7, GOLD_3)
    c.px(26, 9, GOLD_2)
    c.px(26, 10, GOLD_2)
    # Borda dourada da tampa, por cima do corpo.
    hline(c, 3, 28, 16, GOLD_2)
    hline(c, 3, 28, 17, GOLD_1)
    hline(c, 4, 10, 16, GOLD_3)
    hline(c, 21, 28, 17, GOLD_0)
    chest_body(c, 18)
    chest_lock(c, 15)
    ink2(c)
    # Sombra no chão, um pouco mais larga que o baú.
    hline(c, 1, 30, 31, INK_SOFT)
    return c


def chest_open():
    c = Canvas(32, 32)
    # Tampa erguida atrás, um pouco tombada para trás: o forro aparece
    # como um trapézio mais estreito no alto, dentro da moldura dourada.
    for y in range(1, 11):
        inset = 2 if y < 4 else 1 if y < 7 else 0
        x0, x1 = 3 + inset, 28 - inset
        hline(c, x0, x1, y, GOLD_1)
        c.px(x0, y, GOLD_2)
        c.px(x0 + 1, y, GOLD_2)
        c.px(x1, y, GOLD_0)
        if 2 < y < 10:
            lining = RED_3 if y == 3 else RED_2 if y < 6 else RED_1 if y < 9 else RED_0
            hline(c, x0 + 2, x1 - 2, y, lining)
            c.px(x1 - 2, y, RED_0 if y > 3 else RED_1)
    hline(c, 5, 26, 1, GOLD_2)
    hline(c, 6, 13, 1, GOLD_3)
    hline(c, 8, 12, 3, RED_4)
    # Ferrolho da fechadura, pendurado na borda da tampa.
    c.rows(14, 2, ["bGGb", "bGGb", ".bb."], {"b": GOLD_0, "G": GOLD_2})
    hline(c, 3, 28, 10, GOLD_0)
    # Boca do baú: borda de trás, fundo escuro e parede da frente por dentro.
    hline(c, 3, 28, 11, GOLD_1)
    hline(c, 3, 10, 11, GOLD_2)
    for y in range(12, 17):
        hline(c, 3, 28, y, BLACK)
    hline(c, 5, 26, 15, INK_SOFT)
    hline(c, 5, 26, 16, WOOD_0)
    hline(c, 6, 25, 16, RED_0)
    for y in range(12, 17):
        c.px(3, y, GOLD_2)
        c.px(4, y, GOLD_0)
        c.px(27, y, GOLD_0)
        c.px(28, y, GOLD_1)
    # Borda da frente, que pega a luz de cima.
    hline(c, 3, 28, 17, GOLD_2)
    hline(c, 4, 12, 17, GOLD_3)
    hline(c, 22, 28, 17, GOLD_1)
    chest_body(c, 18)
    chest_lock(c, 18, open_=True)
    ink2(c)
    hline(c, 1, 30, 31, INK_SOFT)
    return c


# ---------------------------------------------------------------- caixa


def crate():
    c = Canvas(32, 28)
    # Tampa vista de cima: moldura clara e três tábuas deitadas.
    for y in range(2, 12):
        hline(c, 2, 29, y, WOOD_7)
    hline(c, 2, 29, 2, WOOD_9)
    vline(c, 2, 2, 11, WOOD_8)
    vline(c, 29, 2, 11, WOOD_5)
    hline(c, 2, 29, 11, WOOD_5)
    for y in range(4, 10):
        hline(c, 4, 27, y, WOOD_6)
    hline(c, 4, 27, 4, WOOD_4)
    vline(c, 4, 4, 9, WOOD_4)
    # Juntas entre as tábuas, com a luz no alto de cada uma.
    for y in (5, 7):
        hline(c, 5, 27, y, WOOD_7 if y == 5 else WOOD_6)
    hline(c, 5, 27, 6, WOOD_4)
    hline(c, 5, 27, 8, WOOD_4)
    hline(c, 5, 27, 9, WOOD_6)
    hline(c, 7, 14, 5, WOOD_8)
    hline(c, 9, 12, 7, WOOD_7)
    # Veios soltos.
    for x, y in ((18, 7), (19, 7), (23, 5), (11, 9), (12, 9)):
        c.px(x, y, WOOD_5)
    # Pregos nos cantos da tampa.
    for x, y in ((3, 3), (28, 3), (3, 10), (28, 10)):
        c.px(x, y, WOOD_2)
    # Quina entre a tampa e a frente.
    hline(c, 2, 29, 12, WOOD_2)
    # Frente: tábuas em pé dentro de uma moldura, com uma travessa em X.
    for y in range(13, 26):
        hline(c, 2, 29, y, WOOD_3)
    for x in range(6, 27, 5):
        vline(c, x, 15, 23, WOOD_1)
        vline(c, x + 1, 15, 23, WOOD_4)
    # Moldura da frente.
    hline(c, 2, 29, 13, WOOD_5)
    hline(c, 2, 29, 14, WOOD_4)
    hline(c, 2, 29, 24, WOOD_4)
    hline(c, 2, 29, 25, WOOD_2)
    for y in range(13, 26):
        c.px(2, y, WOOD_5)
        c.px(3, y, WOOD_4)
        c.px(4, y, WOOD_3)
        c.px(27, y, WOOD_3)
        c.px(28, y, WOOD_2)
        c.px(29, y, WOOD_1)
    hline(c, 3, 28, 13, WOOD_6)
    # Travessa de canto a canto: tábua larga, clara no alto, com sombra embaixo.
    for i in range(23):
        x = 4 + i
        y = 23 - (i * 8) // 22
        c.px(x, y - 2, WOOD_7)
        c.px(x, y - 1, WOOD_6)
        c.px(x, y, WOOD_5)
        if y + 1 < 24:
            c.px(x, y + 1, WOOD_1)
    c.px(6, 21, WOOD_2)
    c.px(24, 16, WOOD_2)
    hline(c, 2, 29, 25, WOOD_1)
    for x, y in ((3, 14), (28, 14), (3, 24), (28, 24)):
        c.px(x, y, WOOD_1)
    ink2(c)
    # Cantos de cima arredondados, como no desenho antigo.
    c.px(0, 0, None)
    c.px(31, 0, None)
    c.px(0, 27, None)
    c.px(31, 27, None)
    return c


# ---------------------------------------------------------------- bloco


def heavy_block():
    c = Canvas(32, 36)
    # Topo da pedra, iluminado, com chanfro claro em cima e à esquerda.
    for y in range(2, 16):
        for x in range(2, 30):
            n = noise(x, y, 7)
            c.px(x, y, ST_10 if n < 22 else ST_11)
    hline(c, 2, 29, 2, ST_13)
    hline(c, 3, 28, 3, ST_12)
    vline(c, 2, 2, 15, ST_12)
    vline(c, 3, 3, 14, ST_12)
    vline(c, 29, 3, 15, ST_9)
    vline(c, 28, 4, 14, ST_10)
    hline(c, 3, 29, 15, ST_9)
    hline(c, 4, 28, 14, ST_10)
    # Losango gravado no topo, só o contorno, o mesmo do interruptor.
    top_mark = [
        "....dd....",
        "...dlld...",
        "..dl..ld..",
        ".dl....ld.",
        "dl......ld",
        "dl......ld",
        ".dl....ld.",
        "..dl..ld..",
        "...dlld...",
        "....dd....",
    ]
    c.rows(11, 4, top_mark, {"d": ST_8, "l": ST_12})
    # Quina viva entre o topo e a frente.
    hline(c, 2, 29, 16, ST_13)
    hline(c, 2, 29, 17, ST_9)
    # Frente na sombra, com manchas largas de dois tons e grão raro.
    for y in range(18, 34):
        for x in range(2, 30):
            v = vnoise(x, y, 11, 8, 32)
            tone = ST_6 if v < 0.38 else ST_7
            if noise(x, y, 12) < 4:
                tone = ST_8
            c.px(x, y, tone)
    for y in range(18, 34):
        c.px(2, y, ST_8)
        c.px(29, y, ST_5)
        c.px(28, y, ST_6)
    hline(c, 2, 29, 32, ST_5)
    hline(c, 2, 29, 33, ST_4)
    # Losango gravado: sulco escuro, luz na borda de baixo à direita.
    diamond = [
        "......kk......",
        ".....kmmk.....",
        "....kmmmmk....",
        "...kmmmmmmk...",
        "..kmmmmmmmmk..",
        ".kmmmmmmmmmmh.",
        ".kmmmmmmmmmmh.",
        "..kmmmmmmmmh..",
        "...hmmmmmmh...",
        "....hmmmmh....",
        ".....hmmh.....",
        "......hh......",
    ]
    c.rows(9, 19, diamond, {"k": ST_3, "m": ST_4, "h": ST_9})
    # Lascas e uma trinca pequena.
    for x, y in ((5, 21), (6, 22), (6, 23), (25, 27), (24, 28)):
        c.px(x, y, ST_4)
    for x, y in ((7, 22), (7, 23), (26, 27)):
        c.px(x, y, ST_9)
    c.px(23, 19, ST_5)
    ink2(c)
    return c


# ---------------------------------------------------------------- interruptor


def switch_socket(c):
    """Moldura de pedra no nível do chão, de x 3 a 28 e y 5 a 28."""
    for y in range(5, 29):
        hline(c, 3, 28, y, ST_6)
    hline(c, 4, 27, 5, ST_8)
    vline(c, 3, 6, 27, ST_8)
    hline(c, 4, 27, 28, ST_4)
    vline(c, 28, 6, 27, ST_4)
    c.px(3, 5, None)
    c.px(28, 5, None)
    c.px(3, 28, None)
    c.px(28, 28, None)


def switch_plate(c, y0, h, top, light, mid, dark):
    """Placa quadrada de x 6 a 25, com o topo de `y0` a `y0 + h - 1`."""
    for y in range(y0, y0 + h):
        hline(c, 6, 25, y, top)
    hline(c, 7, 24, y0, light)
    vline(c, 6, y0 + 1, y0 + h - 2, light)
    hline(c, 7, 25, y0 + h - 1, mid)
    vline(c, 25, y0 + 1, y0 + h - 1, mid)
    c.px(6, y0, mid)
    c.px(25, y0, mid)
    c.px(6, y0 + h - 1, dark)


def switch_diamond(c, cx, cy, fill, edge, center=None, light=None):
    rows = [
        "....ee....",
        "...eFfe...",
        "..eFfffe..",
        ".eFfffffe.",
        "eFfffffffe",
        "efffffffle",
        ".efffffle.",
        "..efffle..",
        "...elle...",
        "....ee....",
    ]
    colors = {"e": edge, "f": fill, "F": center or fill, "l": light or fill}
    c.rows(cx - 5, cy - 5, rows, colors)


def floor_switch():
    c = Canvas(32, 32)
    switch_socket(c)
    # Sombra da placa levantada no fundo da moldura.
    for y in range(22, 27):
        hline(c, 7, 27, y, ST_4)
    # Placa solta: topo claro bem acima, lateral grossa na frente.
    for y in range(3, 25):
        hline(c, 5, 26, y, INK)
    switch_plate(c, 4, 15, ST_10, ST_12, ST_8, ST_7)
    for y in range(19, 23):
        hline(c, 6, 25, y, ST_6 if y < 21 else ST_5)
    hline(c, 6, 25, 19, ST_7)
    vline(c, 25, 19, 22, ST_4)
    for x in range(8, 25, 4):
        c.px(x, 21, ST_4)
    c.px(7, 5, ST_13)
    c.px(8, 5, ST_13)
    c.px(7, 6, ST_13)
    switch_diamond(c, 16, 11, ST_3, ST_2, ST_2)
    ink2(c)
    return c


def floor_switch_pressed():
    c = Canvas(32, 32)
    switch_socket(c)
    # Placa afundada dentro da moldura: a parede de cima fica na sombra.
    for y in range(7, 27):
        hline(c, 5, 26, y, INK)
    hline(c, 6, 25, 8, ST_1)
    hline(c, 6, 25, 9, ST_2)
    switch_plate(c, 10, 16, ST_8, ST_9, ST_6, ST_5)
    hline(c, 6, 25, 10, ST_6)
    # Losango aceso, com um halo dourado na pedra.
    switch_diamond(c, 16, 18, GOLD_2, GOLD_0, GOLD_3, GOLD_1)
    ink2(c)
    return c


# ---------------------------------------------------------------- botão do HUD


def disc(c, cx, cy, r, color):
    c.ellipse(cx, cy, r, r, color)


def button_pad(empty=False):
    c = Canvas(32, 32)
    if empty:
        rim_light, rim, rim_dark, face, face_dark, shine = ST_3, ST_2, ST_1, ST_0, BLACK, ST_4
    else:
        rim_light, rim, rim_dark, face, face_dark, shine = ST_7, ST_5, ST_3, ST_1, ST_0, ST_10
    # Aro em relevo: luz no alto à esquerda, sombra embaixo à direita.
    disc(c, 16, 16, 14, rim_dark)
    disc(c, 15.5, 15.5, 13.5, rim)
    disc(c, 15, 15, 12, rim_light)
    disc(c, 16, 16, 12, rim)
    # Miolo côncavo: sombra no alto, onde o aro faz parede.
    disc(c, 16, 16, 11, face_dark)
    disc(c, 16, 16.8, 10.2, face)
    for x, y in ((6, 10), (6, 9), (7, 8), (7, 7), (8, 6), (9, 6), (9, 5), (10, 5), (11, 4)):
        c.px(x, y, shine)
    ink2(c)
    return c


def main():
    chest().save(
        "chest",
        "Baú fechado, inspirado no baú vermelho e dourado que Marcelo mandou em\n"
        "2026-11-07: tampa abaulada, corpo de tábuas vermelhas, cantoneiras e\n"
        "fechadura douradas. Redesenhado em 32 por 32 quando a resolução dobrou,\n"
        "no mesmo dia. A base fica na penúltima linha, com a sombra na última.\n"
        "Abre com a espada. Em 2026-12-04 ganhou volume de GBA: brilho comprido\n"
        "na tampa, vermelho e dourado em 4 tons, cantoneira da direita na sombra.\n"
        + HEADER_END,
    )
    chest_open().save(
        "chest_open",
        "Baú aberto, bem diferente do fechado (pedido de Marcelo em 2026-11-07): a\n"
        "tampa fica erguida atrás, mostrando o forro escuro com a moldura dourada,\n"
        "e a boca do baú é escura. O corpo é mais baixo que o do baú fechado.\n"
        "A base fica na penúltima linha, com a sombra na última.\n" + HEADER_END,
    )
    crate().save(
        "crate",
        "Caixa leve de madeira: tampa clara em cima e frente mais escura.\n"
        "Tábuas deitadas na tampa e em pé na frente, com travessa e moldura.\n" + HEADER_END,
    )
    heavy_block().save(
        "heavy_block",
        "Bloco pesado: um cubo de pedra com o topo claro, a face na frente e um\n"
        "losango gravado, para o jogador ligar o bloco ao interruptor. A origem fica\n"
        "no centro da base, e o desenho sobe duas casas menos alguns pixels.\n"
        "O topo tem chanfro e um losango em relevo, a frente fica na sombra.\n" + HEADER_END,
    )
    floor_switch().save(
        "floor_switch",
        "Interruptor no chão, solto: uma placa de pedra levantada dentro de uma\n"
        "moldura, com a borda clara, a lateral à mostra e um losango no meio, o\n"
        "mesmo do bloco pesado.\n" + HEADER_END,
    )
    floor_switch_pressed().save(
        "floor_switch_pressed",
        "Interruptor pressionado: a placa afundou na moldura, sem lateral à\n"
        "mostra, com a parede de cima na sombra, e o losango acende em dourado.\n"
        + HEADER_END,
    )
    button_pad().save(
        "button_pad",
        "Botão do HUD: disco escuro com aro em relevo, onde fica o ícone do item.\n"
        + HEADER_END,
    )
    button_pad(empty=True).save(
        "button_pad_empty",
        "Botão apagado do HUD: a ferramenta ainda não foi encontrada. Mesmo\n"
        "disco do button_pad, em tons mais escuros.\n" + HEADER_END,
    )


if __name__ == "__main__":
    main()
