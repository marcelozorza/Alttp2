"""Mundo de chegada pela referência de Marcelo (2026-12-04): o mapa de 80x48
casas, o chão desenhado numa imagem só e a lista dos objetos (árvores, pedras,
ruínas, caverna) com a posição de cada um. É a fonte de
tools/art/overworld_bake.py, que grava o que o jogo usa, e de
tools/art/overworld_lush_preview.py, que monta as telas de prévia.

As peças vêm das folhas do Magnific decalcadas por world_sprites.py, e os
enfeites miúdos (flores, capim, vitórias-régias) de overworld_lush.py.
"""

import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import exterior as X  # noqa: E402
import overworld_lush as A  # noqa: E402
from canvas import Canvas, load  # noqa: E402

W, H, T = 40, 26, 32
PW, PH = W * T, H * T


def hexrgb(c):
    return tuple(int(c[i : i + 2], 16) for i in (1, 3, 5))


def to_img(c):
    arr = np.zeros((c.h, c.w, 4), np.uint8)
    for y, row in enumerate(c.p):
        for x, v in enumerate(row):
            if v:
                arr[y, x] = hexrgb(v) + (255,)
    return Image.fromarray(arr, "RGBA")


# ------------------------------------------------------------------ mapa
grid = np.full((H, W), "F", dtype="<U1")


def rect(x, y, w, h, ch, only=None):
    for yy in range(max(0, y), min(H, y + h)):
        for xx in range(max(0, x), min(W, x + w)):
            if only is None or grid[yy, xx] in only:
                grid[yy, xx] = ch


def blob(cx, cy, rx, ry, ch, only=None):
    for yy in range(H):
        for xx in range(W):
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1 and (only is None or grid[yy, xx] in only):
                grid[yy, xx] = ch


# Mundo de volta ao tamanho de antes do redesenho de 2026-12-04 (pedido de
# Marcelo em 2026-12-09: no mundo grande "está tudo perdido"): 40 casas de
# largura, duas telas, e 26 de altura, sem inimigos. O planalto ao norte tem
# as entradas da linha de árvores, a pedra, o lago e a torre suspensa; o
# barranco tem a escada e a mina cavada nele; a baixada tem o rio com a ponte,
# o início, a caverna da dungeon de teste, o canil e o moinho.
grid[3:11, 2:38] = "."
grid[13:25, 2:38] = "."
blob(6, 3, 3, 1.5, ".")
blob(15, 3, 3, 1.5, ".")
blob(25, 3, 3, 1.5, ".")
blob(34, 3, 3, 1.5, ".")
# Barranco entre o planalto e a baixada, duas casas de altura.
CLIFF_ROW = 11
grid[CLIFF_ROW, 2:38] = "^"
grid[CLIFF_ROW + 1, 2:38] = "^"
# Borda orgânica da mata.
snap = grid.copy()
for y in range(1, H - 1):
    for x in range(1, W - 1):
        nb = [snap[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if snap[y, x] == "." and "F" in nb and A.rnd(x, y, 1) < 0.35:
            grid[y, x] = "F"
        elif snap[y, x] == "F" and nb.count(".") >= 2 and A.rnd(x, y, 2) < 0.35:
            grid[y, x] = "."


def hpath(x0, x1, y):
    rect(min(x0, x1), y, abs(x1 - x0) + 2, 2, ",")


def vpath(x, y0, y1):
    rect(x, min(y0, y1), 2, abs(y1 - y0) + 2, ",")


# Entradas das dungeons: (capítulo, casa x da esquerda, casa y, desenho,
# ligada). Castelo, ruínas, castelo final e gelo na linha de árvores ao
# norte; a torre suspensa no canto leste do planalto; a mina cavada no
# barranco; o canil e o moinho na baixada, um de cada lado do início.
ENTRANCES = [
    (1, 5, 3, "world_entrance_castle", True),
    (3, 14, 3, "world_entrance_ruins", True),
    (8, 24, 3, "world_entrance_keep", True),
    (2, 33, 3, "world_entrance_ice", True),
    (6, 35, 9, "world_entrance_sky_tower", True),
    (7, 8, 13, "world_entrance_mine", True),
    (4, 10, 22, "world_entrance_kennel", True),
    (5, 34, 22, "world_entrance_windmill", True),
]
NORTH_ROW = 3
STEM_X = 19

vpath(STEM_X, 6, 23)
hpath(5, 33, 6)
for chapter, x, y, name, enabled in ENTRANCES:
    if y == NORTH_ROW:
        vpath(x, 4, 5)
hpath(10, 18, 23)
rect(STEM_X, CLIFF_ROW, 2, 2, "s")

# Rio: nasce na cascata do barranco a leste e desce para o oeste, passando
# sob a ponte do caminho do meio.
FALL_X = 30
river = [(30.5, 13), (28, 15), (22, 16.5), (16, 17), (10, 18), (5, 19.5), (1, 21), (-1, 22)]
for (x0, y0), (x1, y1) in zip(river, river[1:]):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 3)
    for i in range(steps + 1):
        t = i / steps
        blob(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 1.6, 1.4, "~", only=".,F")
rect(FALL_X - 1, CLIFF_ROW, 3, 2, "W")
# Lago pequeno no planalto, a oeste.
blob(9, 9, 3.6, 1.4, "~", only=".")
# Caminho da caverna de teste, que sai do caminho do meio ao sul do rio.
CAVE_DOOR = (28, 20)
hpath(STEM_X, CAVE_DOOR[0], 22)
vpath(CAVE_DOOR[0], 21, 21)
# As entradas: as do norte abrem a linha de árvores, e cada uma tem um
# pátio de terra na frente.
for chapter, x, y, name, enabled in ENTRANCES:
    if not enabled:
        continue
    if y == NORTH_ROW:
        rect(x - 1, 0, 4, 3, "F")
    else:
        blob(x + 1, y + 1.6, 2.0, 1.0, ",", only=".")
    grid[y, x] = str(chapter)
    grid[y, x + 1] = str(chapter)

# Chão das dungeons.
blob(6, 5, 2.6, 1.4, "=", only=".,")
blob(15, 5, 2.6, 1.4, ";", only=".,")
blob(34, 5, 2.6, 1.4, "*", only=".,")
SNOW = (34, 4.6)

MAP = ["".join(r) for r in grid]

# ------------------------------------------------------------------ objetos
# (tipo, casa x, casa y): o pé do objeto fica na base da casa. Poucos, para a
# tela respirar.
OBJECTS = []
for x, y, s in [(3, 15, 1), (35, 15, 2), (23, 24, 3), (29, 9, 4), (13, 9, 5)]:
    OBJECTS.append(("tree", x, y, s))
for x, y in [(4, 23), (26, 9), (31, 24), (3, 6), (15, 14), (17, 24), (22, 9)]:
    OBJECTS.append(("bush", x, y, x * 3 + y))
for x, y, broken in [(12, 5, 0), (17, 5, 1)]:
    OBJECTS.append(("pillar", x, y, broken))
for x, y in [(36, 17), (24, 14), (33, 9)]:
    OBJECTS.append(("stone", x, y, x))
OBJECTS += [("campfire", 16, 21, 0), ("sign", 22, 24, 0), ("sign", 22, 5, 0)]
OBJECTS += [("fence", 5, 24, 3)]
# Sem inimigos no mundo (pedido de Marcelo em 2026-12-09).
ENEMIES = []

PLATES = [(19.5, 22.5), (19.5, 21.5), (19.5, 14.5), (19.5, 13.5), (28.5, 21.5), (19.5, 9.5), (19.5, 7.5)]


# ------------------------------------------------------------------ desenho
# Desde 2026-12-09 o chão e os objetos seguem a régua das dungeons
# (tools/art/exterior.py): cor chapada, poucos tons, contorno escuro.
SPR = {}


def spr(name):
    if name not in SPR:
        SPR[name] = to_img(load(name))
    return SPR[name]


def place(name, cx, base_y, layer):
    """Objeto pelo nome do desenho, com o meio em cx e o pé em base_y."""
    sprite = spr(name)
    layer.append((base_y, name, int(cx - sprite.width / 2), int(base_y - sprite.height)))


img = X.render(MAP, snow_center=SNOW, with_crowns=False)

# Ponte de pedra sobre o rio, no caminho do meio.
for y in range(H):
    if MAP[y][STEM_X] == "~" and MAP[y - 1][STEM_X] != "~":
        top = y
bottom = top
while MAP[bottom + 1][STEM_X] == "~":
    bottom += 1
img.alpha_composite(X.to_image(X.bridge((bottom - top + 1) * T + 8)), (STEM_X * T - 4, top * T - 4))


def sprite(kind, s):
    """Nome do desenho de um objeto da lista OBJECTS."""
    if kind == "tree":
        return "ext_tree"
    if kind == "bush":
        return "ext_bush"
    if kind == "pillar":
        return "ext_pillar_broken" if s else "ext_pillar"
    if kind == "stone":
        return "ext_rock"
    return "world_" + kind


# Casas que cada objeto ocupa no chão, a partir da casa dele (x, y).
FOOTPRINT = {"tree": 2}
SHADOWS = {"tree": 52, "bush": 22, "stone": 24}
OBJ = list(X.forest_crowns(MAP))
for kind, x, y, s in OBJECTS:
    if kind == "fence":
        # Cerca: mourões repetidos, com a ponta de um sobre a do seguinte.
        f = spr("world_fence")
        n = max(1, round(s * 32 / (f.width - 8)))
        for i in range(n):
            place("world_fence", x * T + i * (f.width - 8) + f.width / 2, (y + 1) * T, OBJ)
        continue
    cx = x * T + (T if kind == "tree" else T / 2)
    base = (y + 1) * T
    if kind in SHADOWS:
        sh = X.to_image(X.shadow(SHADOWS[kind]))
        img.alpha_composite(sh, (int(cx - sh.width / 2) + 3, base - sh.height // 2 - 1))
    place(sprite(kind, s), cx, base, OBJ)
CAVE = ((CAVE_DOOR[0] + 1) * T, (CAVE_DOOR[1] + 1) * T + 2)
place("ext_cave", CAVE[0], CAVE[1], OBJ)
OBJ.sort(key=lambda o: o[0])
GROUND = img
SAVE_STONE = (21, 8)
START = (STEM_X, 23)
# Letra de cada inimigo no mapa do jogo (progression/map_legend.gd).
ENEMY_LETTER = {"wolf_down": "u", "monkey_down": "s", "snake_down": "z", "armadillo_down": "x", "bat_down": "y"}


def facade_cells(x, y, name):
    """Casas que a fachada de uma entrada cobre, fora das duas da própria
    entrada: as de cima e as dos lados, com pelo menos 12 px de desenho. A
    fachada fica com o meio da base no meio da entrada e o pé 6 px abaixo dela,
    como em world/overworld/entrance.gd."""
    sprite = spr(name)
    left = (x + 1) * T - sprite.width / 2
    right = left + sprite.width
    top = (y + 1) * T + 6 - sprite.height
    cells = []
    for cy in range(int(top // T), y + 1):
        if min((cy + 1) * T, (y + 1) * T) - max(cy * T, top) < 12:
            continue
        for cx in range(int(left // T), int(right // T) + 1):
            if min((cx + 1) * T, right) - max(cx * T, left) < 12:
                continue
            if cy == y and cx in (x, x + 1):
                continue
            cells.append((cx, cy))
    return cells


def game_map():
    """Linhas do mapa do jogo: "#" mata e barranco, "~" água, "o" objeto,
    "." grama, "," caminho, ponte e escada, os algarismos as entradas, "@" o
    início, "S" a pedra e as letras dos inimigos."""
    rows = [["#" if ch in "F^W" else "~" if ch == "~" else "." if ch == "." else "," if ch in ",s=;*" else ch for ch in r] for r in MAP]
    # Pontes sobre o rio.
    for y in range(H):
        if MAP[y][STEM_X] == "~":
            rows[y][STEM_X] = rows[y][STEM_X + 1] = ","
    for kind, x, y, s in OBJECTS:
        width = s if kind == "fence" else FOOTPRINT.get(kind, 1)
        for dx in range(width):
            if rows[y][x + dx] in ".,":
                rows[y][x + dx] = "o"
    for y in range(CAVE_DOOR[1] - 2, CAVE_DOOR[1] + 1):
        for x in range(CAVE_DOOR[0] - 2, CAVE_DOOR[0] + 5):
            rows[y][x] = "o"
    # Casas sob a fachada de cada entrada fora da linha de árvores: sólidas,
    # para o personagem não andar por dentro do desenho.
    for chapter, x, y, name, enabled in ENTRANCES:
        if not enabled or y == NORTH_ROW:
            continue
        for cx, cy in facade_cells(x, y, name):
            if rows[cy][cx] in ".,":
                rows[cy][cx] = "o"
    rows[CAVE_DOOR[1]][CAVE_DOOR[0]] = rows[CAVE_DOOR[1]][CAVE_DOOR[0] + 1] = "0"
    rows[SAVE_STONE[1]][SAVE_STONE[0]] = "S"
    rows[START[1]][START[0]] = "@"
    for name, x, y in ENEMIES:
        assert rows[y][x] == ".", (name, x, y)
        rows[y][x] = ENEMY_LETTER[name]
    return ["".join(r) for r in rows]
