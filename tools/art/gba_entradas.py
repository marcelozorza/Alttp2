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

Segunda rodada (2026-12-05): a torre, a mina e o castelo final saem de
folhas novas, em /mnt/project-files/dungeons-gba/magnific/entradas2/, feitas
com a mesma referência: torre mais baixa e larga, com o portão em arco do
tamanho da grade da entrada (uns 22 px), mina de boca mais alta e estreita,
no passo das outras, e castelo final em ardósia legível, decalcado no passo
da própria folha (fora dele a pedra granula). Retoques à mão: limpeza do
pontilhado (despeckle), cubo das pás do moinho redesenhado e as nuvens dos
lados da torre redesenhadas em bolos, já que o quadro corta as da folha.

Uso (de dentro de tools/art): python3 gba_entradas.py && python3 ../pixel_svg.py
"""

import pathlib
from collections import deque
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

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
# Azuis do telhado e das bandeiras da torre: o azul ardósia da folha cai
# nos cinzas da pedra sem os meios-tons.
SKY_ROOF = ["#1a2452", "#203070", "#27409a", "#305cba", "#5a7fb5", "#7094c6"]
# Cinzas neutros da paleta para a pedra da mina (os cinzas de STONE puxam
# para o roxo e levavam a rocha para o marrom).
ROCK = ["#2a2329", "#59625e", "#7d8680", "#a3aaa2"]

FOLHAS2 = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/entradas2")

# Cada fachada: folha, ponto dentro do vão na folha (ou o meio da soleira,
# sem limiar), limiar de preto do vão, cores, tamanho do quadro, vão da porta
# no quadro e descrição. "step" fixa o passo do decalque (senão é o menor que
# faz caber), "clip" corta na folha o que passa dos lados do quadro (as nuvens
# da torre) e "post" são os retoques à mão, na ordem.
FACHADAS = [
    dict(
        name="world_entrance_kennel",
        sheet=FOLHAS / "r2_a.png",
        seed=(250, 540),
        limit=22,
        colors=W.RED + W.EARTH + W.STONE[2:] + WHITE,
        size=(84, 96),
        door=(42, 92),
        post=("drop_bowl",),
        text="Casinha de cachorro de tábuas, telhado vermelho e placa do osso, entrada do canil, a dungeon 4.",
    ),
    dict(
        name="world_entrance_windmill",
        sheet=FOLHAS / "r2_a.png",
        seed=(720, 550),
        limit=22,
        colors=W.EARTH + ROCK + W.GREEN[1:3],
        size=(96, 120),
        door=(48, 116),
        post=("despeckle", "windmill_hub"),
        text="Moinho de pedra com telhado de palha e quatro pás de lona, entrada do moinho dos ventos, a dungeon 5.",
    ),
    dict(
        name="world_entrance_sky_tower",
        sheet=FOLHAS2 / "t2_a.png",
        seed=(264, 620),
        limit=22,
        colors=W.STONE[1:] + ["#c7c1cf"] + SKY_ROOF + ["#86a9d6", "#b4cdec", "#cfe0f4", "#ffffff"],
        size=(76, 124),
        door=(38, 110),
        step=4.9,
        clip=True,
        saturate=1.5,
        post=("despeckle", "despeckle_roof", "cloud_puffs"),
        text="Torre branca de telhado azul sobre as nuvens, entrada da torre suspensa, a dungeon 6.",
    ),
    dict(
        name="world_entrance_mine",
        sheet=FOLHAS2 / "m1_a.png",
        seed=(1144, 566),
        limit=None,
        step=5.6,
        post=("despeckle",),
        colors=ROCK + W.EARTH[:4] + W.GREEN[1:3] + ["#d99a1c", "#f7c53a", "#fff1a8"],
        size=(88, 88),
        door=(44, 86),
        text="Boca de mina num morro de pedra, com escoras de madeira, lanterna e trilhos, entrada da Mina Funda, a dungeon 7.",
    ),
    dict(
        name="world_entrance_keep",
        sheet=FOLHAS2 / "k1_b.png",
        seed=(268, 582),
        limit=None,
        step=5.25,
        post=("despeckle",),
        colors=W.STONE[:5] + ["#3a4259", "#566079", "#77839c", "#8a95ad"] + W.RED[:2],
        size=(96, 104),
        door=(48, 104),
        text="Portão do castelo final, de pedra negra e placas de ferro com rebites e espetos, estandartes rasgados, a dungeon 8.",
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


def despeckle_roof(c):
    """O telhado da torre, decalcado num passo menor que o da folha, fica
    pintado de pontos: limpeza mais forte só nele (acima do beiral)."""
    roof = Canvas(c.w, 34)
    roof.p = [row[:] for row in c.p[:34]]
    despeckle(roof, rounds=3, alone=2)
    c.p[:34] = roof.p


def despeckle(c, keep=(VOID, INK), rounds=2, alone=1):
    """Limpa o pontilhado do decalque: a casa cuja cor quase não aparece em
    volta e cujos vizinhos são quase todos de uma cor só vira essa cor."""
    for _ in range(rounds):
        changes = []
        for y in range(c.h):
            for x in range(c.w):
                color = c.p[y][x]
                if color is None or color in keep:
                    continue
                near = [c.get(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
                if None in near or near.count(color) > alone:
                    continue
                best = max(set(near), key=near.count)
                if best not in keep and near.count(best) >= 5:
                    changes.append((x, y, best))
        for x, y, color in changes:
            c.p[y][x] = color


def build(e):
    name, w, h, door = e["name"], e["size"][0], e["size"][1], e["door"]
    path, seed, limit = e["sheet"], e["seed"], e["limit"]
    image = Image.open(path).convert("RGB")
    gray = np.asarray(image.convert("L")).astype(int)
    # Sem limiar, o ponto dado já é o meio da soleira.
    dx, dy = sheet_door(gray, seed, limit)[:2] if limit else seed
    box = piece_box(path, seed)
    # Passo: o dado, ou o natural das folhas (5.6), ou o menor que faz caber
    # dos lados e em cima, com o vão no ponto do quadro.
    if "step" in e:
        size = e["step"]
    else:
        size = max(5.6, (dx - box[0]) / door[0], (box[2] - dx) / (w - door[0]), (dy - box[1]) / door[1])
        size = round(size + 0.05, 2)
    left = dx - door[0] * size
    top = dy - door[1] * size
    # Folha com margem branca, para a caixa do quadro nunca sair da imagem.
    padded = Image.new("RGB", (image.width + 2 * PAD, image.height + 2 * PAD), "white")
    padded.paste(image, (PAD, PAD))
    # Só a peça: o resto da folha vira branco. Com clip, só a parte da peça
    # que cabe no quadro, com os cantos de baixo arredondados (as nuvens).
    cut = box
    if e.get("clip"):
        cut = (max(box[0], int(left + size)), box[1], min(box[2], int(left + (w - 1) * size)), box[3])
    mask = Image.new("RGB", padded.size, "white")
    mask.paste(padded.crop((cut[0] + PAD, cut[1] + PAD, cut[2] + PAD, cut[3] + PAD)), (cut[0] + PAD, cut[1] + PAD))
    work = pathlib.Path("/tmp/gba_entradas_%s.png" % name)
    left += PAD
    top += PAD
    frame = (int(left - size), int(top - size), int(left + (w + 1) * size), int(top + (h + 1) * size))
    # Marcas pretas nos cantos da caixa, para o decalque não recortar as
    # margens e o quadro manter a posição; somem com keep_largest.
    mark = int(size * 2) + 1
    for mx, my in ((frame[0], frame[1]), (frame[2] - mark, frame[3] - mark)):
        mask.paste((0, 0, 0), (mx, my, mx + mark, my + mark))
    # Mediana na folha: tira o granulado da textura da pedra, menor que o
    # pixel da folha, antes de ler a cor de cada casa.
    if "median" in e:
        mask = mask.filter(ImageFilter.MedianFilter(e["median"]))
    if "saturate" in e:
        mask = ImageEnhance.Color(mask).enhance(e["saturate"])
    mask.save(work)
    c = trace.trace(work, frame, size, e["colors"] + W.INKS)
    c = keep_largest(drop_white_border(c))
    # O começo da grade do decalque anda até um pixel: o vão decide o encaixe.
    if limit:
        gx, gy, gw = canvas_door(c, (door[0] + 1, door[1] - 2))
        ox, oy = round(door[0] - gx), door[1] - gy
    else:
        gx, gy, gw, ox, oy = door[0] + 1, door[1] + 1, 0, -1, -1
    out = Canvas(w, h)
    out.blit(c, ox, oy)
    for step in e.get("post", ()):
        globals()[step](out)
    ink_edge(out)
    lost = sum(1 for y in range(c.h) for x in range(c.w) if c.p[y][x] and not (0 <= x + ox < w and 0 <= y + oy < h))
    return name, out, size, (gx + ox, gy + oy, gw), lost, e["text"]


# Cores das nuvens da torre, da luz à sombra.
CLOUD = ["#ffffff", "#cfe0f4", "#b4cdec", "#86a9d6"]
# Bolos das nuvens do lado esquerdo da base da torre (centro x, centro y,
# raio x, raio y), de trás para a frente; o lado direito é o espelho.
PUFFS = [(20, 92, 6, 5), (12, 97, 7, 6), (5, 104, 5, 5), (15, 106, 8, 6), (25, 108, 6, 5)]
# Faixa de colunas da base da torre, que fica na frente das nuvens.
TOWER_BASE = (13, 62)


def cloud_puffs(c):
    """O quadro corta as nuvens da folha num canto reto: as nuvens dos lados
    da base são redesenhadas à mão, em bolos com luz no alto à esquerda, e a
    torre fica na frente."""
    layer = Canvas(c.w, c.h)
    for cx, cy, rx, ry in PUFFS:
        for mirror in (False, True):
            x0 = c.w - 1 - cx if mirror else cx
            for y in range(cy - ry, cy + ry + 1):
                for x in range(x0 - rx, x0 + rx + 1):
                    nx, ny = (x - x0) / (rx + 0.5), (y - cy) / (ry + 0.5)
                    if nx * nx + ny * ny > 1 or not (0 <= x < c.w and 0 <= y < c.h):
                        continue
                    shade = ny + 0.35 * nx
                    tone = 0 if shade < -0.45 else 1 if shade < 0.2 else 2 if shade < 0.6 else 3
                    layer.p[y][x] = CLOUD[tone]
    layer.outline(INK)
    top = 80
    for y in range(top, c.h):
        for x in range(c.w):
            tower = TOWER_BASE[0] <= x <= TOWER_BASE[1] and c.p[y][x] not in CLOUD + [None, "#c7c1cf", "#d6d8e6"]
            if not tower and (x < TOWER_BASE[0] + 8 or x > TOWER_BASE[1] - 8 or c.p[y][x] is None):
                if layer.p[y][x] or c.p[y][x] in CLOUD + [INK, None] or x < TOWER_BASE[0] or x > TOWER_BASE[1]:
                    c.p[y][x] = layer.p[y][x]


# Meio do cubo do moinho, onde as quatro pás se cruzam, no quadro.
HUB = (48, 48)


def windmill_hub(c):
    """O cubo das pás sai do decalque como uma mancha marrom: é redesenhado à
    mão, com os quatro braços de madeira saindo em diagonal até as lonas e o
    cubo redondo com luz no alto à esquerda e o eixo no meio."""
    hx, hy = HUB
    # Fundo: a sombra do beiral do telhado atrás do cubo.
    for y in range(hy - 7, hy + 8):
        for x in range(hx - 7, hx + 8):
            if (x - hx) ** 2 + (y - hy) ** 2 <= 42:
                c.p[y][x] = "#3b2530" if y > hy + 1 else "#5c4232"
    # Braços: as varas de madeira em cada diagonal, do cubo até as lonas,
    # com o fio claro em cima e a tinta embaixo.
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4, 13):
                x, y = hx + sx * k, hy + sy * k
                c.p[y - 1][x] = INK
                c.p[y][x] = "#b9824e"
                c.p[y + 1][x] = "#8a5a3c"
                c.p[y + 2][x] = INK
    # Cubo: disco de nove casas com contorno, luz e sombra, eixo no meio.
    hub = [
        "...aaa...",
        ".aabbbaa.",
        ".abbccda.",
        "abbccddda",
        "abcceedda",
        "abcdeedfa",
        ".addddfa.",
        ".aafffaa.",
        "...aaa...",
    ]
    colors = {"a": INK, "b": "#ddb277", "c": "#b9824e", "d": "#8a5a3c", "e": "#3b2530", "f": "#5c4232"}
    for j, row in enumerate(hub):
        for i, ch in enumerate(row):
            if ch in colors:
                c.p[hy - 4 + j][hx - 4 + i] = colors[ch]


if __name__ == "__main__":
    with Pool(5) as pool:
        for name, canvas, size, door, lost, text in pool.imap_unordered(build, FACHADAS):
            canvas.save(
                name,
                text + "\nDecalcada de uma folha do Magnific por tools/art/gba_entradas.py.",
            )
            print(name, canvas.w, canvas.h, "pixel", size, "vão", door, "fora do quadro", lost)
