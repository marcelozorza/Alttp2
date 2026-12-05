"""Rei de Ferro, o chefe final (dungeon 8), decalcado de folhas do Magnific.

Pedido de Marcelo em 2026-12-04: a arte provisória, desenhada por programa
(tools/art/keep.py), passa a sair de folhas de pixel art de GBA geradas no
Magnific e decalcadas para a paleta mestra, como o mundo de fora. As folhas
ficam fora do repositório, em /mnt/project-files/dungeons-gba/magnific/.

De armadura, em iron_king/: armor_a3.png (1024 px: em pé, pancada no alto e
pancada no chão) e armor_b2.png (2048 px: o passo e a recuperação). Em
iron_king2/ (2026-12-05), a investida virada para a direita, com o martelo à
frente como aríete: run_b1.png (o aviso, agachado, e o passo com o joelho de
trás no alto) e run_c1.png (a passada aberta). Sem a armadura, todas em
iron_king2/: o rei mais magro, de ombros estreitos e ossudos, só um caco de
ferro num ombro e a túnica rasgada; thin_c1.png (em pé, o passo e a
recuperação), thin_a2.png (pancada no alto e no chão), thin_b1.png (o aviso
da investida) e thin_e1.png (as duas passadas da investida). Cada folha nova
foi pedida passando a anterior como referência ("same character, same
style, new poses"), e as de 2048 px têm o mesmo tamanho de personagem que as
de 1024, com o dobro de pixels. As demais folhas das pastas são tentativas
que não entraram.

Os quadros guardam as pistas do provisório: de armadura, elmo fechado com a
fenda vermelha, coroa, ombreiras redondas, capa vinho e o martelo de guerra;
sem ela, o mesmo rei, magro, de túnica vinho rasgada, barba branca, coroa
torta e só um caco da armadura no ombro. Em pé com o martelo de pé ao lado,
o passo, o martelo no alto (aviso da pancada), o martelo no chão (a
pancada), agachado com o martelo à frente (aviso da investida), as duas
passadas da corrida com o martelo à frente (a investida, com as pernas
abertas, e o passo dela, com o joelho de trás no alto) e curvado, apoiado no
martelo (a recuperação). O aviso da pancada e o da investida põem a cabeça
do martelo em brasa, como no provisório.

A investida e o aviso dela olham para a direita; o jogo espelha o desenho
quando o rei corre para a esquerda (enemies/iron_king.gd). Por isso o eixo
do corpo (o meio entre a coroa e os pés) fica na coluna 38 nesses três
quadros, e o martelo sobra para a direita: espelhado, o rei não pula de lado.

Cada quadro tem 76 por 80 pixels, como o provisório: a sola na linha 77 e o
contorno de fora de 2 pixels em tinta dentro do quadro. O ferro decalcado
sobe um tom (LIFT) para não sumir no chão escuro do castelo, e a cabeça do
rei sem armadura é desenhada à mão (bare_head), de frente ou em três quartos
como o corpo do quadro, porque o rosto decalcado virava borrão.

Uso, de tools/art: python3 gba_iron_king.py && python3 ../pixel_svg.py
(precisa das folhas, de Pillow e de numpy; o texto em art/source é a fonte).
"""

import sys
from pathlib import Path

from PIL import Image

import trace
import world_trace
from canvas import Canvas

SHEETS = Path("/mnt/project-files/dungeons-gba/magnific")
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

# Quadro: folha, peça, onde fica no quadro, e o texto. A peça é o índice na
# ordem de world_trace.pieces ou o quarto da folha 2x2 (TL, TR, BL, BR, a
# maior peça dele). O lugar é ("shift", n), o desenho n pixels além do meio
# do quadro, ou ("axis", n): o eixo do corpo (o meio entre a coroa e os pés,
# sem contar o martelo e a capa) na coluna MID + n. O eixo põe o rei no mesmo
# lugar em todos os quadros da investida, que o jogo espelha quando ele corre
# para a esquerda: com o eixo no meio, ele não pula de lado ao virar.
ARMOR = {
    "walk": ("iron_king/armor_a3.png", 0, ("shift", 3), "em pé, o martelo de pé ao lado"),
    "step": ("iron_king/armor_b2.png", 0, ("shift", 3), "o passo"),
    "slam_windup": ("iron_king/armor_a3.png", 1, ("shift", -8), "o aviso da pancada, martelo em brasa no alto"),
    "slam": ("iron_king/armor_a3.png", 2, ("shift", 0), "a pancada, martelo no chão"),
    "charge_windup": (
        "iron_king2/run_b1.png",
        "TL",
        ("axis", -2),
        "o aviso da investida, agachado e virado para a direita, o martelo em brasa à frente",
    ),
    "charge": (
        "iron_king2/run_c1.png",
        "TL",
        ("axis", 0),
        "a investida, correndo para a direita com o martelo à frente, as pernas abertas",
    ),
    "charge_step": (
        "iron_king2/run_b1.png",
        "TR",
        ("axis", 0),
        "o passo da investida, o joelho de trás no alto e o pé da frente no chão",
    ),
    "recover": ("iron_king/armor_b2.png", 1, ("shift", -4), "a recuperação, curvado e apoiado no martelo"),
}
BARE = {
    "walk": ("iron_king2/thin_c1.png", "TL", ("axis", 0), "em pé, o martelo de pé ao lado"),
    "step": ("iron_king2/thin_c1.png", "TR", ("axis", 0), "o passo"),
    "slam_windup": ("iron_king2/thin_a2.png", "TR", ("axis", 0), "o aviso da pancada, martelo em brasa no alto"),
    "slam": ("iron_king2/thin_a2.png", "BL", ("axis", 0), "a pancada, martelo no chão"),
    "charge_windup": (
        "iron_king2/thin_b1.png",
        "TL",
        ("axis", -2),
        "o aviso da investida, agachado e virado para a direita, o martelo em brasa à frente",
    ),
    "charge": (
        "iron_king2/thin_e1.png",
        "TL",
        ("axis", 0),
        "a investida, correndo para a direita com o martelo à frente, as pernas abertas",
    ),
    "charge_step": (
        "iron_king2/thin_e1.png",
        "TR",
        ("axis", 0),
        "o passo da investida, o joelho de trás no alto e o pé da frente no chão",
    ),
    "recover": ("iron_king2/thin_c1.png", "BR", ("axis", 0), "a recuperação, curvado e de olhos fechados"),
}


def pieces(path):
    return world_trace.pieces(path, 8000)


def piece(path, which):
    """A caixa da peça: pelo índice, ou a maior peça do quarto da folha."""
    boxes = pieces(path)
    if isinstance(which, int):
        return boxes[which]
    half = Image.open(path).width / 2
    inside = [
        b
        for b in boxes
        if ("T" if (b[1] + b[3]) / 2 < half else "B") + ("L" if (b[0] + b[2]) / 2 < half else "R") == which
    ]
    return max(inside, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))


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
    "slam_windup": ((1, 4, 21, 31), (1, 4, 19, 31)),
    "charge_windup": ((59, 31, 76, 58), (59, 29, 76, 56)),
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
    box = piece(path, index)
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
# pixels virava borrão. Coroa torta (sobe para a direita), cabelo branco dos
# lados, sobrancelhas brancas e bravas caídas para o meio, olhos de tinta,
# nariz, bigode e a barba branca. Duas vistas: de frente, e em três quartos
# virado para a direita, como o corpo na investida e na recuperação (o
# rosto vai para a direita, o nariz sai do perfil e o cabelo da nuca aparece
# à esquerda). Letras: W, w, g o branco, o cinza claro e o cinza do pelo; l,
# s, d a pele clara, a pele e a sombra; K tinta; r a boca; ponto, vazio.
HEAD_INK = {
    "W": FUR,
    "w": FUR1,
    "g": FUR0,
    "l": SKIN_LIGHT,
    "s": SKIN_MID,
    "d": E3,
    "K": INK,
    "r": R0,
}
FACE = {
    "front": [
        "gwwwwwwwwwg",
        "gWWlllssWWg",
        "gsWWlssWWdg",
        "gsKKsdsKKdg",
        "gsssdldssdg",
        "wWWWwrwWWwg",
    ],
    "right": [
        "ggwwwwwwww.",
        "ggwWWllsWW.",
        "ggwsWWsWWds",
        "ggwsKKdsKds",
        "ggwsssdsssdl",
        "ggwWWWWwrWw.",
    ],
}
SHUT = {
    "front": [
        "gwwwwwwwwwg",
        "gWWWlssWWWg",
        "gssssssssdg",
        "gsddsdsdddg",
        "gsssdldssdg",
        "wWWWwrwWWwg",
    ],
    "right": [
        "ggwwwwwwww.",
        "ggwWWWsWWW.",
        "ggwssssssds",
        "ggwsdddsdds",
        "ggwsssdsssdl",
        "ggwWWWWwrWw.",
    ],
}
# Barba: por linha, a primeira e a última coluna. Na vista de três quartos
# ela cai um pouco para a direita, para onde o rosto aponta.
BEARD = {
    "front": [(1, 10), (1, 10), (2, 9), (2, 9), (3, 8), (3, 8), (4, 7)],
    "right": [(2, 11), (3, 11), (3, 11), (4, 10), (4, 10), (5, 9), (6, 9)],
}


def crown():
    """Coroa de 9 colunas, torta: sobe 2 pixels da esquerda para a direita."""
    flat = Canvas(9, 5)
    for x0, x1 in ((0, 2), (3, 6), (7, 9)):
        flat.rect(x0, 0, x1 - x0, 2, Y1)
    for x in (0, 4, 8):
        flat.px(x, 0, Y2)
    flat.rect(0, 2, 9, 2, Y1)
    flat.rect(0, 2, 3, 1, Y2)
    flat.rect(0, 4, 9, 1, Y0)
    flat.px(4, 2, R2)
    flat.px(4, 3, R2)
    flat.px(1, 3, R1)
    flat.px(7, 3, R1)
    c = Canvas(9, 7)
    for col in range(9):
        lift = round(col * 2 / 8)
        for y in range(5):
            if flat.get(col, y):
                c.px(col, 2 + y - lift, flat.get(col, y))
    return c


def bare_head(view, shut, beard):
    """A cabeça inteira: coroa, rosto e as primeiras linhas da barba."""
    # A primeira linha (o cabelo) se repete: a coroa torta cobre a primeira
    # à esquerda e deixa o cabelo aparecer embaixo dela à direita.
    face = (SHUT if shut else FACE)[view]
    face = face[:1] + face
    top = 5 + len(face)
    c = Canvas(12, top + beard)
    for y, row in enumerate(face):
        for x, ch in enumerate(row):
            if ch != ".":
                c.px(x, 5 + y, HEAD_INK[ch])
    for i, (x0, x1) in enumerate(BEARD[view][:beard]):
        y = top + i
        c.rect(x0, y, x1 - x0, 1, FUR1)
        c.px(x0, y, FUR)
        if x1 - x0 > 2:
            c.px(x0 + 1, y, FUR)
        c.px(x1 - 1, y, FUR0)
    # Fios brancos e cinza no meio da barba.
    for i in range(1, beard, 2):
        x0, x1 = BEARD[view][i]
        c.px((x0 + x1) // 2, top + i, FUR)
        c.px((x0 + x1) // 2 + 1, top + i, FUR0)
    c.blit(crown(), 1 if view == "front" else 2, 0)
    return c


# Por pose: a vista, os olhos fechados, as linhas de barba e o canto da
# cabeça em relação ao canto da coroa decalcada (que ela substitui).
BARE_HEADS = {
    "walk": ("front", False, 6, -1, -1),
    "step": ("front", False, 6, -1, -1),
    "slam_windup": ("front", False, 6, -2, -1),
    "slam": ("front", False, 6, 0, -1),
    "charge_windup": ("right", False, 7, -1, -1),
    "charge": ("right", False, 7, -1, -1),
    "charge_step": ("right", False, 7, -1, -1),
    "recover": ("right", True, 6, -1, -1),
}


def head_corner(out, pose):
    """Canto da cabeça desenhada: o da coroa decalcada (o ouro mais alto),
    mais o ajuste da pose."""
    gold = [(x, y) for y in range(H) for x in range(W) if out.p[y][x] in GOLD]
    top = min(y for x, y in gold)
    left = min(x for x, y in gold if y < top + 6)
    dx, dy = BARE_HEADS[pose][3:]
    return left + dx, top + dy


def clear_head(out, x0, y0):
    """Tira a coroa e o rosto decalcados no lugar da cabeça desenhada."""
    for y in range(y0 - 2, y0 + 12):
        for x in range(x0 - 1, x0 + 12):
            if out.get(x, y) in GOLD + [INK, BLACK, SKIN, SKIN_DARK, SKIN_MID, E2, E3]:
                out.p[y][x] = None


def put_head(out, pose, x0, y0):
    """Põe a cabeça depois da tinta da borda, para a coroa e o cabelo não
    virarem contorno, e fecha em volta dela o primeiro anel de tinta (o
    segundo é o contorno de fora do quadro inteiro)."""
    view, shut, beard = BARE_HEADS[pose][:3]
    head = bare_head(view, shut, beard)
    out.blit(head, x0, y0)
    ring = []
    for y in range(head.h):
        for x in range(head.w):
            if not head.p[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x0 + x + dx, y0 + y + dy
                if 0 <= nx < W and 0 <= ny < H and out.p[ny][nx] is None:
                    ring.append((nx, ny))
    for x, y in ring:
        out.p[y][x] = INK


def axis(c, skip=()):
    """Coluna do eixo do corpo: o meio entre a coroa (o ouro mais alto) e os
    pés (as últimas linhas do desenho, sem as cores de skip: sem a armadura,
    o ferro é só o martelo, que pode estar no chão ao lado dos pés)."""
    gold = [(x, y) for y in range(c.h) for x in range(c.w) if c.p[y][x] in GOLD]
    top = min(y for x, y in gold)
    crown = [x for x, y in gold if y < top + 6]
    feet = [x for y in range(c.h - 8, c.h) for x in range(c.w) if c.p[y][x] and c.p[y][x] not in skip + (INK, BLACK)]
    return (sum(crown) / len(crown) + sum(feet) / len(feet)) / 2


def frame(c, place, skip=()):
    """Põe o desenho no quadro, com a sola na linha SOLE e o contorno de
    baixo logo abaixo dela. Com o eixo no lugar, o que passa da borda (a
    ponta da capa, o fim do cabo) é cortado, e o contorno se refaz."""
    out = Canvas(W, H)
    how, n = place
    if how == "shift":
        # O desenho e o anel de tinta não podem passar da borda do quadro.
        x0 = min(max(MID - c.w // 2 + n, 1), W - 1 - c.w)
    else:
        x0 = MID + n - round(axis(c, skip))
    y0 = SOLE + 2 - c.h
    for y in range(c.h):
        # A capa cortada na borda esquerda fica com a ponta esfarrapada, e
        # não reta: nas linhas cortadas, a borda entra de 0 a 3 pixels.
        cut = any(c.p[y][x] for x in range(c.w) if x0 + x < 1)
        rag = 1 + (0, 2, 3, 1)[(y // 2) % 4] if cut else 1
        for x in range(c.w):
            color = c.p[y][x]
            if not color or x0 + x > W - 2:
                continue
            if x0 + x < rag and (x0 + x < 1 or color in CAPE + [INK, BLACK]):
                continue
            out.p[y0 + y][x0 + x] = color
    return out


def build(armored):
    table = ARMOR if armored else BARE
    colors = ARMOR_COLORS if armored else BARE_COLORS
    done = {}
    for pose, (sheet, index, place, text) in table.items():
        c = raw(sheet, index, colors)
        out = frame(c, place, () if armored else tuple(IRON))
        box = HEAT.get(pose)
        if box:
            heat(out, box[0] if armored else box[1])
        if not armored:
            corner = head_corner(out, pose)
            clear_head(out, *corner)
        for y in range(H):
            for x in range(W):
                out.p[y][x] = LIFT.get(out.p[y][x], out.p[y][x])
        ink_edges(out)
        if not armored:
            put_head(out, pose, *corner)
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
