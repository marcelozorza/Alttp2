"""Fachadas definitivas das entradas das dungeons 4 a 8 no mundo de chegada
(2026-12-04, pedido de Marcelo: "usa o Magnific para gerar assets").

Substituem as provisórias desenhadas por programa em world_entrances.py. As
folhas foram geradas no Magnific com a folha aprovada das entradas antigas
(entradas_b.png: castelo, gelo e ruínas) como referência de imagem, para
manter traço e escala, e ficam em
/mnt/project-files/dungeons-gba/magnific/entradas/. O decalque é o mesmo de
world_sprites.py: trace leva cada casa à cor mais próxima de um grupo curto
da paleta mestra, e o contorno é o que a folha já traz, como nas fachadas
antigas.

Cada fachada mantém o tamanho do quadro e o vão da porta no ponto que
world/overworld/entrance.gd guarda em DOORWAYS (meio da base da abertura,
onde a grade da entrada fechada fica). O vão é achado na folha (a mancha
preta que contém um ponto dado à mão), o passo do decalque é o menor que
deixa o desenho caber no quadro com o vão no lugar, e o que a folha traz
abaixo da soleira além do quadro (chão, trilho, pontas) fica de fora.

Uso (de dentro de tools/art): python3 gba_entradas.py && python3 ../pixel_svg.py
"""

import pathlib
from collections import deque
from multiprocessing import Pool

import numpy as np
from PIL import Image

import palette
import trace
import world_trace as W
from canvas import Canvas
from world_sprites import drop_white_border

FOLHAS = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/entradas")
VOID = "#0e0b0d"
INK = "#1e181e"
WHITE = ["#f4f1ea", "#ffffff"]
PAD = 400
# Cinzas neutros da paleta para a pedra da mina (os cinzas de STONE puxam
# para o roxo e levavam a rocha para o marrom).
ROCK = ["#2a2329", "#59625e", "#7d8680", "#a3aaa2"]
# Gama aplicada à folha antes do decalque: o castelo final veio quase todo
# preto, e sem clarear as pedras caem todas na mesma cor.
GAMMA = {"world_entrance_keep": 0.7}

# (nome, folha, ponto dentro do vão na folha (ou o meio da soleira, sem
#  limiar), limiar de preto do vão, cores,
#  largura, altura, vão da porta no quadro, descrição)
FACHADAS = [
    (
        "world_entrance_kennel",
        "r2_a.png",
        (250, 540),
        22,
        W.RED + W.EARTH + W.STONE[2:] + WHITE,
        84,
        96,
        (42, 92),
        "Casinha de cachorro de tábuas, telhado vermelho e placa do osso, entrada do canil, a dungeon 4.",
    ),
    (
        "world_entrance_windmill",
        "r2_a.png",
        (720, 550),
        22,
        W.EARTH + ROCK + W.GREEN[1:3],
        96,
        120,
        (48, 116),
        "Moinho de pedra com telhado de palha e quatro pás de lona, entrada do moinho dos ventos, a dungeon 5.",
    ),
    (
        "world_entrance_sky_tower",
        "r3_a.png",
        (260, 600),
        22,
        W.STONE[:3] + W.STONE[6:] + W.BLUE + ["#5a7fb5", "#86a9d6", "#b4cdec", "#f4f1ea"],
        76,
        124,
        (38, 110),
        "Torre branca de telhado azul sobre as nuvens, entrada da torre suspensa, a dungeon 6.",
    ),
    (
        "world_entrance_mine",
        "r2_d.png",
        (358, 585),
        None,
        ROCK + W.EARTH[:4] + W.GREEN[1:3] + ["#d99a1c", "#f7c53a", "#fff1a8"],
        88,
        88,
        (44, 86),
        "Boca de mina num morro de pedra, com escoras de madeira, lanterna e trilhos, entrada da Mina Funda, a dungeon 7.",
    ),
    (
        "world_entrance_keep",
        "r2_d.png",
        (1024, 532),
        10,
        W.STONE[1:] + W.RED[:2] + W.PURPLE[:2],
        96,
        104,
        (48, 104),
        "Portão do castelo final, de pedra negra e placas de ferro com rebites e espetos, estandartes rasgados, a dungeon 8.",
    ),
]


def sheet_door(gray, seed, limit):
    """Meio da base do vão na folha: a mancha preta ligada ao ponto dado."""
    dark = gray < limit
    h, w = dark.shape
    sx, sy = seed
    # O ponto dado pode cair num respingo claro: procura o preto mais perto.
    if not dark[sy, sx]:
        ys, xs = np.nonzero(dark[sy - 30 : sy + 30, sx - 30 : sx + 30])
        k = np.argmin((ys - 30) ** 2 + (xs - 30) ** 2)
        sx, sy = sx - 30 + xs[k], sy - 30 + ys[k]
    seen = np.zeros_like(dark)
    seen[sy, sx] = True
    todo, pts = deque([(sy, sx)]), []
    while todo:
        y, x = todo.popleft()
        pts.append((y, x))
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and dark[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                todo.append((ny, nx))
    bottom = max(y for y, _ in pts)
    band = [x for y, x in pts if bottom - 60 < y < bottom - 15]
    return (min(band) + max(band) + 1) / 2.0, bottom + 1, max(band) - min(band) + 1


def piece_box(path, seed):
    """Caixa da peça da folha que contém o vão."""
    for box in W.pieces(path):
        if box[0] <= seed[0] < box[2] and box[1] <= seed[1] < box[3]:
            return box
    raise ValueError("vão fora das peças")


def keep_largest(c):
    """Fica só com a maior peça ligada, sem recortar o quadro."""
    seen, best = set(), []
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] and (x, y) not in seen:
                piece, todo = [], [(x, y)]
                seen.add((x, y))
                while todo:
                    px, py = todo.pop()
                    piece.append((px, py))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            near = (px + dx, py + dy)
                            if near not in seen and c.get(*near):
                                seen.add(near)
                                todo.append(near)
                if len(piece) > len(best):
                    best = piece
    out = Canvas(c.w, c.h)
    for x, y in best:
        out.p[y][x] = c.p[y][x]
    return out


def canvas_door(c, near):
    """Meio da base do vão no decalque: a mancha de VOID mais perto de near."""
    cells = [(x, y) for y in range(c.h) for x in range(c.w) if c.p[y][x] == VOID]
    start = min(cells, key=lambda p: (p[0] - near[0]) ** 2 + (p[1] - near[1]) ** 2)
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and c.get(*n) == VOID:
                seen.add(n)
                todo.append(n)
    bottom = max(y for _, y in seen)
    band = [x for x, y in seen if bottom - 8 <= y <= bottom - 3] or [x for x, _ in seen]
    return (min(band) + max(band) + 1) / 2.0, bottom + 1, max(band) - min(band) + 1


def ink_edge(c):
    """Contorno de fora escuro, como o das fachadas antigas: a casa da borda
    que o decalque deixou clara (o passo maior que o da folha come a linha
    de contorno) vira tinta."""
    edge = [
        (x, y)
        for y in range(c.h)
        for x in range(c.w)
        if c.p[y][x] and trace.is_edge(c, x, y) and palette._lab(c.p[y][x])[0] > 22
    ]
    for x, y in edge:
        c.p[y][x] = INK


def drop_bowl(c):
    """A tigela da folha fica abaixo da soleira e o quadro corta quase toda:
    sobra só a borda, que parece entulho. A parede da casinha desce no lugar
    dela, copiando as tábuas de cima."""
    for y in range(c.h - 4, c.h - 1):
        for x in range(56, c.w):
            c.p[y][x] = c.p[y - 3][x] if c.p[c.h - 5][x] else None
    # Os pés da casinha, espelhados do lado esquerdo.
    for x in range(56, c.w):
        c.p[c.h - 1][x] = c.p[c.h - 1][c.w - 1 - x]


def build(entry):
    name, sheet, seed, limit, colors, w, h, door, text = entry
    path = FOLHAS / sheet
    image = Image.open(path).convert("RGB")
    gray = np.asarray(image.convert("L")).astype(int)
    # Sem limiar, o ponto dado já é o meio da soleira (a mina, cujo túnel
    # tem chão claro com trilhos até a soleira).
    dx, dy = sheet_door(gray, seed, limit)[:2] if limit else seed
    box = piece_box(path, seed)
    # Passo: o natural das folhas (5.6) ou o menor que faz caber dos lados e
    # em cima, com o vão no ponto do quadro.
    size = max(5.6, (dx - box[0]) / door[0], (box[2] - dx) / (w - door[0]), (dy - box[1]) / door[1])
    size = round(size + 0.05, 2)
    # Folha com margem branca, para a caixa do quadro nunca sair da imagem.
    padded = Image.new("RGB", (image.width + 2 * PAD, image.height + 2 * PAD), "white")
    padded.paste(image, (PAD, PAD))
    # Só a peça: o resto da folha vira branco.
    mask = Image.new("RGB", padded.size, "white")
    mask.paste(padded.crop((box[0] + PAD, box[1] + PAD, box[2] + PAD, box[3] + PAD)), (box[0] + PAD, box[1] + PAD))
    work = pathlib.Path("/tmp/gba_entradas_%s.png" % name)
    left = dx + PAD - door[0] * size
    top = dy + PAD - door[1] * size
    frame = (int(left - size), int(top - size), int(left + (w + 1) * size), int(top + (h + 1) * size))
    # Marcas pretas nos cantos da caixa, para o decalque não recortar as
    # margens e o quadro manter a posição; somem com keep_largest.
    mark = int(size * 2) + 1
    for mx, my in ((frame[0], frame[1]), (frame[2] - mark, frame[3] - mark)):
        mask.paste((0, 0, 0), (mx, my, mx + mark, my + mark))
    if name in GAMMA:
        mask = Image.fromarray((255 * (np.asarray(mask) / 255.0) ** GAMMA[name]).astype(np.uint8))
    mask.save(work)
    c = trace.trace(work, frame, size, colors + W.INKS)
    c = keep_largest(drop_white_border(c))
    # O começo da grade do decalque anda até um pixel: o vão decide o encaixe.
    if limit:
        gx, gy, gw = canvas_door(c, (door[0] + 1, door[1] - 2))
        ox, oy = round(door[0] - gx), door[1] - gy
    else:
        gx, gy, gw, ox, oy = door[0] + 1, door[1] + 1, 0, -1, -1
    out = Canvas(w, h)
    out.blit(c, ox, oy)
    if name == "world_entrance_kennel":
        drop_bowl(out)
    ink_edge(out)
    lost = sum(1 for y in range(c.h) for x in range(c.w) if c.p[y][x] and not (0 <= x + ox < w and 0 <= y + oy < h))
    return name, out, size, (gx + ox, gy + oy, gw), lost, text


if __name__ == "__main__":
    with Pool(5) as pool:
        for name, canvas, size, door, lost, text in pool.imap_unordered(build, FACHADAS):
            canvas.save(
                name,
                text + "\nDecalcada de uma folha do Magnific por tools/art/gba_entradas.py.",
            )
            print(name, canvas.w, canvas.h, "pixel", size, "vão", door, "fora do quadro", lost)
