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
for x, y in [(17, 24), (22, 9)]:
    OBJECTS.append(("cypress", x, y, x))
for x, y in [(4, 23), (26, 9), (31, 24), (3, 6), (15, 14)]:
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


# ------------------------------------------------------------------ ruído
def value_noise(scale, seed):
    gw, gh = PW // scale + 2, PH // scale + 2
    rng = np.random.default_rng(seed)
    g = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((gw * scale, gh * scale), Image.BICUBIC)
    return np.asarray(im, np.float32)[:PH, :PW] / 255.0


def smooth_mask(chars, noise, amp=0.22):
    m = np.isin(grid, list(chars)).astype(np.uint8) * 255
    up = Image.fromarray(m).resize((PW, PH), Image.BILINEAR)
    v = np.asarray(up, np.float32) / 255.0 + (noise - 0.5) * amp
    return v > 0.5


n_big = value_noise(56, 1)
n_mid = value_noise(14, 2)
n_fine = value_noise(5, 3)

canvas = np.zeros((PH, PW, 3), np.uint8)
C = {k: np.array(hexrgb(v), np.uint8) for k, v in dict(
    G0=A.G0, G1=A.G1, G2=A.G2, G3=A.G3, G4=A.G4, E0=A.E0, E1=A.E1, E2=A.E2, E3=A.E3, E4=A.E4, E5=A.E5,
    B2=A.B2, B3=A.B3, B4=A.B4, B5=A.B5, F3=A.F3, F1=A.F1, S5=A.S5, P2="#55308f", P3="#8a59d0", S4=A.S4, S6=A.S6, F2=A.F2,
).items()}

# Grama: tom base, manchas mais escuras e mais claras em ruído grosso.
canvas[:] = C["G3"]
dark = (n_big * 0.75 + n_mid * 0.25) < 0.3
canvas[dark] = C["G2"]
light = (n_big * 0.75 + n_mid * 0.25) > 0.74
canvas[light] = C["G4"]

# Caminho de terra com borda orgânica, beira escura e pedrinhas claras.
path = smooth_mask(",s0123=;*", n_mid)
canvas[path] = C["E3"]
canvas[path & (n_fine > 0.86) & (n_mid > 0.5)] = C["E4"]
canvas[path & (n_fine < 0.07)] = C["E2"]
edge = path & ~np.roll(path, 2, 0) | path & ~np.roll(path, -2, 0) | path & ~np.roll(path, 2, 1) | path & ~np.roll(path, -2, 1)
canvas[edge] = C["E2"]
lip = ~path & (np.roll(path, 1, 0) | np.roll(path, -1, 0) | np.roll(path, 1, 1) | np.roll(path, -1, 1))
canvas[lip] = C["G2"]

# Diante do gelo, neve sobre a terra.
yy, xx = np.mgrid[0:PH, 0:PW]
d = ((xx - SNOW[0] * T) / (4.2 * T)) ** 2 + ((yy - SNOW[1] * T) / (2.2 * T)) ** 2
snow = (d + (n_mid - 0.5) * 0.9 + (n_fine - 0.5) * 0.15) < 1
canvas[snow] = C["F2"]
canvas[snow & path] = C["F1"]
canvas[snow & (n_fine > 0.8) & (n_mid > 0.45)] = C["F3"]
rim = snow & ~(np.roll(snow, 2, 0) & np.roll(snow, -2, 0) & np.roll(snow, 2, 1) & np.roll(snow, -2, 1))
canvas[rim] = C["F1"]

# Água: azul com ondinhas, espuma na beira e barranco de terra ao norte.
water = smooth_mask("~W", n_mid, 0.3)
canvas[water] = C["B3"]
ripple = water & (np.sin(np.arange(PH)[:, None] * 0.55 + n_mid * 9.0) > 0.96) & (n_fine > 0.5)
canvas[ripple] = C["B4"]
sparkle = water & (n_fine > 0.93) & (n_mid > 0.6)
canvas[sparkle] = C["B5"]
near = np.zeros_like(water)
for d in range(1, 4):
    near |= np.roll(water, -d, 0) & ~water
bank = near
canvas[bank] = C["E2"]
for d in (1, 2):
    canvas[np.roll(water, -d, 0) & ~water & ~np.roll(water, -d + 1, 0)] = C["E1"]
foam = water & ~(np.roll(water, 2, 0) & np.roll(water, -2, 0) & np.roll(water, 2, 1) & np.roll(water, -2, 1))
canvas[foam] = C["B5"]
side_lip = ~water & ~bank & (np.roll(water, 1, 1) | np.roll(water, -1, 1) | np.roll(water, 1, 0))
canvas[side_lip] = C["G1"]

img = Image.fromarray(canvas, "RGB").convert("RGBA")

# Barranco: faces de terra com trepadeiras e a escada de pedra.
SPR = {}


def spr(name):
    if name not in SPR:
        SPR[name] = to_img(load(name))
    return SPR[name]


CLIFF = spr("world_cliff")
x = 0
while x < W:
    if MAP[CLIFF_ROW][x] != "^":
        x += 1
        continue
    end = x
    while end < W and MAP[CLIFF_ROW][end] == "^":
        end += 1
    run = Image.new("RGBA", ((end - x) * T, CLIFF.height))
    for ox in range(0, run.width, CLIFF.width):
        run.alpha_composite(CLIFF, (ox, 0))
    img.alpha_composite(run, (x * T, (CLIFF_ROW + 2) * T - CLIFF.height))
    x = end
# Escada: corrimãos nas pontas e os degraus esticados até duas casas.
st = spr("world_stairs")
wide = Image.new("RGBA", (64, st.height))
wide.alpha_composite(st.crop((0, 0, 7, st.height)), (0, 0))
mid = st.crop((7, 0, st.width - 7, st.height)).resize((50, st.height), Image.NEAREST)
wide.alpha_composite(mid, (7, 0))
wide.alpha_composite(st.crop((st.width - 7, 0, st.width, st.height)), (57, 0))
img.alpha_composite(wide, (STEM_X * T, (CLIFF_ROW + 2) * T - wide.height))


def place(name, cx, base_y, layer):
    """Objeto pelo nome do desenho, com o meio em cx e o pé em base_y."""
    sprite = spr(name)
    layer.append((base_y, name, int(cx - sprite.width / 2), int(base_y - sprite.height)))


# Enfeites no chão: flores, capim, folhinhas, pedrinhas, vitórias-régias.
FLOWERS = [to_img(A.flower(p)) for p in (A.R2, A.F3, A.B4, A.Y1, A.PK1)]
TUFTS = [to_img(A.grass_tuft(i)) for i in range(2)]
SPECKS = [to_img(A.leaf_speck(i)) for i in range(2)]
PEBBLES = [to_img(A.pebbles(i)) for i in range(4)]
LILIES = [to_img(A.lily(i)) for i in range(2)]
CATTAIL = to_img(A.cattail())
solid_floor = path | water
for y in range(H):
    for x in range(W):
        ch = MAP[y][x]
        if ch != ".":
            continue
        for k in range(4):
            px_ = x * T + int(A.rnd(x, y, k, 11) * 26)
            py_ = y * T + int(A.rnd(x, y, k, 12) * 26)
            if solid_floor[min(py_ + 4, PH - 1), min(px_ + 4, PW - 1)]:
                continue
            r = A.rnd(x, y, k, 13)
            cluster = n_big[py_, px_] > 0.55
            if r < (0.16 if cluster else 0.04):
                img.alpha_composite(FLOWERS[int(A.rnd(x, y, k) * 5)], (px_, py_))
            elif r < (0.26 if cluster else 0.1):
                img.alpha_composite(TUFTS[k % 2], (px_, py_ - 6))
            elif r < 0.2:
                img.alpha_composite(SPECKS[k % 2], (px_, py_))
for y in range(PH // 8):
    for x in range(PW // 8):
        X, Y = x * 8, y * 8
        if path[Y, X] and A.rnd(x, y, 21) < 0.05:
            img.alpha_composite(PEBBLES[int(A.rnd(x, y) * 4)], (X, Y))
        if water[Y, X] and Y > (CLIFF_ROW + 3) * T and water[min(Y + 12, PH - 1), min(X + 16, PW - 1)] and A.rnd(x, y, 22) < 0.025:
            img.alpha_composite(LILIES[int(A.rnd(x, y, 3) * 2)], (X, Y))
        if not water[Y, X] and water[min(Y + 10, PH - 1), X] and A.rnd(x, y, 23) < 0.12:
            img.alpha_composite(CATTAIL, (X - 6, Y - 18))

# Cascata.
wf = spr("world_waterfall")
img.alpha_composite(wf, (int((FALL_X + 0.5) * T - wf.width / 2), (CLIFF_ROW + 2) * T + 6 - wf.height))

# Ponte de pedra no caminho do meio.
for y in range(H):
    if MAP[y][STEM_X] == "~" and MAP[y - 1][STEM_X] != "~":
        top = y
bottom = top
while MAP[bottom + 1][STEM_X] == "~":
    bottom += 1
sb = spr("world_bridge_stone")
img.alpha_composite(sb, ((STEM_X + 1) * T - sb.width // 2, int((top + bottom + 1) / 2 * T - sb.height / 2)))

# Sombras das árvores grandes, antes dos objetos.
SHADOW = to_img(A.tree_shadow(80, 30))
for kind, x, y, s in OBJECTS:
    if kind == "tree":
        sh = np.asarray(SHADOW)
        ox, oy = x * T + T - 40 + 12, (y + 1) * T - 22
        region = img.crop((ox, oy, ox + SHADOW.width, oy + SHADOW.height))
        arr = np.asarray(region).copy()
        mask = sh[:, :, 3] > 0
        g3, g4 = np.array(hexrgb(A.G3)), np.array(hexrgb(A.G4))
        is_green = np.all(arr[:, :, :3] == g3, axis=2) | np.all(arr[:, :, :3] == g4, axis=2)
        arr[mask & is_green, :3] = hexrgb(A.G2)
        arr[mask & np.all(arr[:, :, :3] == hexrgb(A.G2), axis=2) & ~is_green, :3] = hexrgb(A.G1)
        img.paste(Image.fromarray(arr), (ox, oy))

# Mata fechada: chão escuro e árvores decalcadas em fileiras desencontradas,
# desenhadas junto com os objetos para as de baixo cobrirem as de cima.
forest = smooth_mask("F", n_mid, 0.25)
arr = np.asarray(img).copy()
arr[forest] = hexrgb(A.G1) + (255,)
img = Image.fromarray(arr)
OBJ = []
FOREST_TREES = ["world_tree_1", "world_tree_2", "world_tree_3", "world_tree_4", "world_tree_1", "world_tree_2"]
for row, py in enumerate(range(-T, PH + 2 * T, 40)):
    for px in range(-T + (row % 2) * 30, PW + T, 58):
        jx = px + int((A.rnd(px, py) - 0.5) * 16)
        jy = py + int((A.rnd(py, px, 1) - 0.5) * 10)
        cx_, cy_ = min(max(jx // T, 0), W - 1), min(max((jy - 16) // T, 0), H - 1)
        if MAP[cy_][cx_] != "F":
            continue
        place(FOREST_TREES[int(A.rnd(jx, jy, 2) * 6)], jx, jy, OBJ)

# Objetos.
def sprite(kind, s):
    """Nome do desenho de um objeto da lista OBJECTS."""
    if kind == "tree":
        return "world_tree_%d" % (s % 4 + 1)
    if kind == "cypress":
        return "world_cypress_%d" % (s % 2 + 1)
    if kind == "bush":
        return "world_bush_%d" % (s % 3 + 1)
    if kind == "pillar":
        return "world_pillar_broken" if s else "world_pillar"
    if kind == "stone":
        return "world_rock_%d" % (s % 3 + 1)
    if kind == "pot":
        return "world_pot_%d" % (s % 2 + 1)
    return "world_" + kind


# Casas que cada objeto ocupa no chão, a partir da casa dele (x, y).
FOOTPRINT = {"tree": 2, "ruin_wall": 3}
for kind, x, y, s in OBJECTS:
    if kind == "fence":
        # Cerca: mourões repetidos, com a ponta de um sobre a do seguinte.
        f = spr("world_fence")
        n = max(1, round(s * 32 / (f.width - 8)))
        for i in range(n):
            place("world_fence", x * T + i * (f.width - 8) + f.width / 2, (y + 1) * T, OBJ)
        continue
    cx = x * T + (T if kind == "tree" else T / 2)
    if kind == "ruin_wall":
        cx = (x + 1.5) * T
    place(sprite(kind, s), cx, (y + 1) * T, OBJ)
CAVE = ((CAVE_DOOR[0] + 1) * T, (CAVE_DOOR[1] + 1) * T + 8)
place("world_cave", CAVE[0], CAVE[1], OBJ)
OBJ.sort(key=lambda o: o[0])
GROUND = img
SAVE_STONE = (21, 8)
START = (STEM_X, 24)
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
