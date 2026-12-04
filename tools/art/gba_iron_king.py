"""Rei de Ferro, o chefe final (dungeon 8), decalcado de folhas do Magnific.

Pedido de Marcelo em 2026-12-04: a arte provisória, desenhada por programa
(tools/art/keep.py), passa a sair de folhas de pixel art de GBA geradas no
Magnific e decalcadas para a paleta mestra, como o mundo de fora. As folhas
ficam fora do repositório, em /mnt/project-files/dungeons-gba/magnific/iron_king/:
armor_a3.png (1024 px: em pé, pancada no alto, pancada no chão, aviso da
investida), armor_b2.png (2048 px: o passo e a recuperação) e armor_c1.png
(a corrida da investida); bare_a2.png, bare_b1.png e bare_b2.png, o rei sem a
armadura nas mesmas poses. Cada folha nova foi pedida passando a anterior
como referência ("same character, new poses"), e as de 2048 px têm o mesmo
tamanho de personagem que as de 1024, com o dobro de pixels. As demais folhas
da pasta são tentativas que não entraram.

Os quadros guardam as pistas do provisório: de armadura, elmo fechado com a
fenda vermelha, coroa, ombreiras redondas, capa vinho e o martelo de guerra;
sem ela, o mesmo rei de túnica vinho rasgada, barba branca, coroa torta e só os
cacos da armadura nos ombros. Em pé com o martelo de pé ao lado, o passo, o
martelo no alto (aviso da pancada), o martelo no chão (a pancada), agachado
com o martelo atravessado (aviso da investida), a corrida com o martelo à
frente como aríete (a investida e o passo dela) e curvado, apoiado no martelo
(a recuperação). O aviso da pancada e o da investida põem a cabeça do martelo
em brasa, como no provisório.

Cada quadro tem 76 por 80 pixels, como o provisório: o tronco perto da
coluna 38 (a investida fica um pouco à direita, porque o martelo atravessado
ocupa a esquerda), a sola na linha 77 e o contorno de fora de 2 pixels em
tinta dentro do quadro. O ferro decalcado sobe um tom (LIFT) para não sumir
no chão escuro do castelo, e a cabeça do rei sem armadura é desenhada à mão
(bare_head), porque o rosto decalcado virava borrão.

Uso, de tools/art: python3 gba_iron_king.py && python3 ../pixel_svg.py
(precisa das folhas, de Pillow e de numpy; o texto em art/source é a fonte).
"""

import sys
from pathlib import Path

from PIL import Image

import trace
import world_trace
from canvas import Canvas

SHEETS = Path("/mnt/project-files/dungeons-gba/magnific/iron_king")
W, H = 76, 80
MID = 38
SOLE = 77
# Escala: pixels da folha de 1024 px por pixel do jogo. As folhas de 2048 px
# têm o dobro de pixels para o mesmo tamanho de personagem.
STEP_1K = 6.25
# Pixel das folhas de 1024 px, medido por world_trace.pixel_size (de 4,75 a
# 5,25 nas peças; todas saem do mesmo modelo, com a mesma grade).
PIXEL_1K = 5.125
# Parte da área de um pixel reduzido que a tinta tem de cobrir para ele ficar
# tinta.
INK_SHARE = 0.45

INK = "#1e181e"
BLACK = "#0e0b0d"
INK2 = "#2a2329"
S0, S1, S2, S3, S4, S5, S6, S7 = (
    "#1b1926", "#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6",
)
SM = ["#2f2c42", "#433f5a", "#615e7c"]
Y0, Y1, Y2, YD = "#d99a1c", "#f7c53a", "#fff1a8", "#b87a18"
R0, R1, R2, RD, RM = "#5e1830", "#9c2338", "#d83a3f", "#7c1d34", "#ba2e3b"
E0, E1, E2, E3 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e"
EM = ["#744c38", "#a26e45"]
O0, O1 = "#c85a1e", "#f08c2e"
SKIN, SKIN_DARK, SKIN_MID = "#f9cfd0", "#e49aa4", "#cfa268"
SKIN_LIGHT, SKIN_DARK2 = "#e8c98e", "#a26e45"
FUR0, FUR1, FUR, WHITE = "#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"

IRON = [S0, S1, S2, S3, S4, S6, S7] + SM[:2]
GOLD = [Y0, Y1, Y2, YD]
CAPE = [R0, RD, R1, RM, R2]
WOOD = [E0, E1, E2, E3] + EM
ARMOR_COLORS = IRON + GOLD + CAPE + WOOD + [INK, BLACK]
BARE_COLORS = IRON + GOLD + CAPE + WOOD + [INK, BLACK, INK2, SKIN, SKIN_DARK, SKIN_MID, FUR0, FUR1, FUR]
SOFT = [INK, BLACK, S0, INK2]

# Quadro: folha, peça (na ordem de world_trace.pieces), deslocamento do
# desenho em relação ao meio do quadro (pixels do jogo), e o texto. O
# deslocamento põe o tronco e a cabeça perto do meio, e não o meio da peça,
# que o martelo puxa para o lado; o quadro limita o deslocamento.
ARMOR = {
    "walk": ("armor_a3.png", 0, 3, "em pé, o martelo de pé ao lado"),
    "step": ("armor_b2.png", 0, 3, "o passo"),
    "slam_windup": ("armor_a3.png", 1, -8, "o aviso da pancada, martelo em brasa no alto"),
    "slam": ("armor_a3.png", 2, 0, "a pancada, martelo no chão"),
    "charge_windup": ("armor_a3.png", 3, -2, "o aviso da investida, agachado com o martelo em brasa atravessado"),
    "charge": ("armor_c1.png", 0, -5, "a investida, correndo com o martelo à frente"),
    "charge_step": ("armor_c1.png", 3, -3, "o passo da investida, as pernas juntas embaixo do corpo"),
    "recover": ("armor_b2.png", 1, -4, "a recuperação, curvado e apoiado no martelo"),
}
BARE = {
    "walk": ("bare_a2.png", 0, 3, "em pé, o martelo de pé ao lado"),
    "step": ("bare_b1.png", 0, 3, "o passo"),
    "slam_windup": ("bare_a2.png", 1, -8, "o aviso da pancada, martelo em brasa no alto"),
    "slam": ("bare_a2.png", 2, 0, "a pancada, martelo no chão"),
    "charge_windup": ("bare_a2.png", 3, -2, "o aviso da investida, agachado com o martelo em brasa atravessado"),
    "charge": ("bare_b2.png", 2, -5, "a investida, correndo com o martelo à frente"),
    "charge_step": ("bare_b2.png", 3, -3, "o passo da investida, as pernas juntas embaixo do corpo"),
    "recover": ("bare_b1.png", 1, -4, "a recuperação, curvado e de olhos fechados"),
}


def pieces(path):
    return world_trace.pieces(path, 8000)


def despeckle(c):
    """Um ponto de cor sozinho no meio de outra cor vira a cor em volta."""
    for y in range(c.h):
        for x in range(c.w):
            color = c.p[y][x]
            if color is None or color == INK:
                continue
            near = [c.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if color in near:
                continue
            for other in set(near):
                if other not in (None, INK) and near.count(other) >= 3:
                    c.p[y][x] = other


def smooth(c):
    """Apara a silhueta serrilhada que o passo fracionário do decalque deixa:
    pixel com um vizinho só sai, vão com três vizinhos se fecha com a cor
    que mais aparece em volta."""
    side = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for _ in range(3):
        cut, fill = [], []
        for y in range(c.h):
            for x in range(c.w):
                near = [c.get(x + dx, y + dy) for dx, dy in side]
                solid = [n for n in near if n is not None]
                if c.p[y][x] is not None and len(solid) <= 1:
                    cut.append((x, y))
                elif c.p[y][x] is None and len(solid) >= 3:
                    fill.append((x, y, max(set(solid), key=solid.count)))
        for x, y in cut:
            c.p[y][x] = None
        for x, y, color in fill:
            c.p[y][x] = color
        if not cut and not fill:
            break


# Rampa do ferro levada à rampa da brasa, para a cabeça do martelo nos avisos.
HOT = {
    S0: R1, S1: R2, SM[0]: R2, S2: O0, SM[1]: O1, S3: O1, S4: Y1, S6: Y2, S7: Y2,
    BLACK: R0,
}


# Cabeça do martelo em brasa nos dois avisos, como no provisório: a caixa
# dela no quadro, de armadura e sem.
HEAT = {
    "slam_windup": ((1, 4, 21, 30), (1, 5, 20, 31)),
    "charge_windup": ((1, 44, 20, 72), (1, 44, 20, 72)),
}


# O ferro decalcado fica quase da cor do chão do castelo: um tom acima em
# todo o ferro (armadura, cacos nos ombros e martelo).
LIFT = {
    S0: SM[0], S1: S2, SM[0]: SM[1], S2: S3, SM[1]: SM[2], S3: S4, S4: S6, S6: S7,
}


def heat(c, box):
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            color = c.get(x, y)
            if color in HOT:
                c.p[y][x] = HOT[color]


def downscale(c, ratio):
    """Reduz o decalque, feito no pixel da folha, para a escala do quadro.
    Ler a folha com um passo maior que o pixel dela serrilha o traço (casas
    que pegam metade de um pixel e metade de outro). Aqui cada pixel novo
    soma a área de cada cor da folha que ele cobre: fica a cor de maior área,
    e a tinta só quando cobre boa parte dele, para as linhas de dentro não
    engrossarem. A borda é refeita em tinta."""
    inks = (INK, BLACK)
    w, h = int(round(c.w * ratio)), int(round(c.h * ratio))
    out = Canvas(w, h)
    for ty in range(h):
        for tx in range(w):
            x0, x1, y0, y1 = tx / ratio, (tx + 1) / ratio, ty / ratio, (ty + 1) / ratio
            votes, cover = {}, 0.0
            for sy in range(int(y0), min(c.h, int(y1) + 1)):
                oy = min(y1, sy + 1) - max(y0, sy)
                for sx in range(int(x0), min(c.w, int(x1) + 1)):
                    ox = min(x1, sx + 1) - max(x0, sx)
                    color = c.p[sy][sx]
                    if color is None or ox <= 0 or oy <= 0:
                        continue
                    cover += ox * oy
                    votes[color] = votes.get(color, 0) + ox * oy
            if cover < (x1 - x0) * (y1 - y0) * 0.5:
                continue
            ink = [k for k in votes if k in inks]
            paint = [k for k in votes if k not in inks]
            if not paint or sum(votes[k] for k in ink) >= cover * INK_SHARE:
                out.p[ty][tx] = max(ink, key=votes.get)
            else:
                out.p[ty][tx] = max(paint, key=votes.get)
    ink_edges(out)
    return out


def ink_edges(c):
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] and trace.is_edge(c, x, y):
                c.p[y][x] = INK


def raw(sheet, index, colors):
    """Decalca a peça no pixel da própria folha e reduz para a escala do
    jogo, a mesma em todos os quadros: STEP pixels da folha por pixel."""
    path = SHEETS / sheet
    box = pieces(path)[index]
    scale = Image.open(path).width / 1024
    size, step = PIXEL_1K * scale, STEP_1K * scale
    # O branco do fundo preso entre o braço e o cabo vira vão: o decalque
    # leva essas casas ao branco, que nenhum quadro usa, e elas saem.
    c = trace.trace(str(path), box, size, colors + [WHITE])
    c.replace(WHITE, None)
    c = trace.clean(c, SOFT)
    c = downscale(c, size / step)
    smooth(c)
    ink_edges(c)
    despeckle(c)
    return c.crop()


# Cabeça do rei sem a armadura, desenhada à mão: no decalque, o rosto de 9
# pixels virava borrão. Coroa torta (sobe para a direita), o cabelo branco
# aparecendo embaixo dela, sobrancelhas brancas e bravas, olhos de tinta,
# nariz, bigode e a barba branca comprida. Por pose: o meio e o alto da coroa
# no quadro, como o decalque deixou, e se os olhos estão fechados.
BARE_HEADS = {
    "walk": (39, 8, False),
    "step": (39, 8, False),
    "slam_windup": (44, 15, False),
    "slam": (46, 18, True),
    "charge_windup": (53, 17, False),
    "charge": (52, 16, False),
    "charge_step": (53, 17, False),
    "recover": (42, 14, True),
}
HEAD_MID = 6


def bare_head(shut):
    c = Canvas(13, 21)
    # Coroa reta de 9 colunas, depois inclinada: 3 pixels mais alta à direita.
    crown = Canvas(9, 5)
    for x0, x1 in ((0, 2), (3, 6), (7, 9)):
        crown.rect(x0, 0, x1 - x0, 2, Y1)
    for x in (0, 4, 8):
        crown.px(x, 0, Y2)
    crown.rect(0, 2, 9, 2, Y1)
    crown.rect(0, 2, 3, 1, Y2)
    crown.rect(0, 4, 9, 1, Y0)
    crown.px(4, 3, R2)
    crown.px(4, 2, R2)
    crown.px(1, 3, R1)
    crown.px(7, 3, R1)
    # Cabelo branco dos lados e o rosto, com a sombra à direita.
    c.rect(2, 6, 9, 6, FUR1)
    c.rect(2, 6, 3, 3, FUR)
    c.rect(3, 7, 7, 4, SKIN_LIGHT)
    c.rect(9, 7, 1, 4, SKIN_MID)
    # Sobrancelhas brancas, caídas para o meio (bravo).
    for x, y in ((3, 7), (4, 8), (5, 8), (9, 7), (8, 8), (7, 8)):
        c.px(x, y, FUR)
    if shut:
        for x in (4, 5, 7, 8):
            c.px(x, 9, INK)
    else:
        for x in (4, 8):
            c.px(x, 9, INK)
            c.px(x, 10, INK)
        c.px(5, 9, SKIN_MID)
    c.px(6, 10, SKIN_MID)
    # Bigode e barba: branco em cima à esquerda, cinza embaixo à direita.
    beard = [(2, 11), (2, 11), (2, 11), (3, 10), (3, 10), (4, 9), (5, 8), (5, 7)]
    for i, (x0, x1) in enumerate(beard):
        c.rect(x0, 11 + i, x1 - x0, 1, FUR1)
        c.px(x0, 11 + i, FUR)
        c.px(x1 - 1, 11 + i, FUR0)
    c.rect(3, 11, 7, 1, FUR)
    c.px(9, 11, FUR1)
    c.rect(5, 12, 3, 1, R0)
    for x, y in ((3, 12), (3, 13), (4, 14), (4, 15), (6, 14), (6, 16), (5, 13)):
        c.px(x, y, FUR)
    for x, y in ((9, 13), (8, 15), (7, 17), (6, 18)):
        c.px(x, y, FUR0)
    for col in range(9):
        lift = round(col * 3 / 8)
        for y in range(5):
            color = crown.get(col, y)
            if color:
                c.px(2 + col, 4 + y - lift, color)
    c.outline(INK)
    return c


def frame(c, shift):
    """Põe o desenho no quadro: perto do meio, com a sola na linha SOLE e o
    contorno de baixo logo abaixo dela."""
    out = Canvas(W, H)
    # O desenho e o anel de tinta não podem passar da borda do quadro.
    x0 = min(max(MID - c.w // 2 + shift, 1), W - 1 - c.w)
    y0 = SOLE + 2 - c.h
    out.blit(c, x0, y0)
    return out


def build(armored):
    table = ARMOR if armored else BARE
    colors = ARMOR_COLORS if armored else BARE_COLORS
    done = {}
    for pose, (sheet, index, shift, text) in table.items():
        c = raw(sheet, index, colors)
        out = frame(c, shift)
        box = HEAT.get(pose)
        if box:
            heat(out, box[0] if armored else box[1])
        if not armored:
            cx, top, shut = BARE_HEADS[pose]
            # Tira a coroa decalcada antes de pôr a cabeça desenhada.
            for y in range(top - 1, top + 7):
                for x in range(cx - 6, cx + 7):
                    if out.get(x, y) in GOLD + [INK, BLACK]:
                        out.p[y][x] = None
            out.blit(bare_head(shut), cx - HEAD_MID, top - 2)
        for y in range(H):
            for x in range(W):
                out.p[y][x] = LIFT.get(out.p[y][x], out.p[y][x])
        ink_edges(out)
        # O segundo pixel do contorno de fora.
        out.outline(INK)
        done[pose] = (out, text, c.w, c.h)
    return done


def main():
    which = sys.argv[1:] or ["armor", "bare"]
    for prefix in which:
        for pose, (c, text, w, h) in build(prefix == "armor").items():
            print(prefix, pose, w, h)
            what = "de armadura" if prefix == "armor" else "sem a armadura"
            c.save(
                "iron_king_%s_%s" % (prefix, pose),
                "Rei de Ferro, chefe do Castelo final, %s: %s.\n"
                "Decalcado de uma folha do Magnific por tools/art/gba_iron_king.py.\n"
                "Contorno de fora engrossado por tools/art/thicken.py." % (what, text),
            )


if __name__ == "__main__":
    main()
