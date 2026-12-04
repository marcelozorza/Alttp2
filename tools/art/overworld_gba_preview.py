"""Prévia do mundo de chegada no estilo GBA (proposta de 2026-12-04): monta o
mapa proposto e as telas de 640x360. Uso: python3 tools/art/overworld_gba_preview.py pasta/"""

import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

import overworld_gba as A  # noqa: E402
from canvas import load  # noqa: E402

OUT = sys.argv[1]
W, H, T = 80, 48, 32

grid = [["#"] * W for _ in range(H)]


def put(x, y, ch):
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = ch


def rect(x, y, w, h, ch, only=None):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if only is None or grid[yy][xx] in only:
                put(xx, yy, ch)


def blob(cx, cy, rx, ry, ch, only=None):
    for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                if 0 <= xx < W and 0 <= yy < H and (only is None or grid[yy][xx] in only):
                    put(xx, yy, ch)


def hpath(x0, x1, y):
    rect(min(x0, x1), y, abs(x1 - x0) + 2, 2, ",")


def vpath(x, y0, y1):
    rect(x, min(y0, y1), 2, abs(y1 - y0) + 2, ",")


# Clareiras: o vilarejo do início ao sul, o barranco da caverna de teste, o
# prado grande do meio e a faixa das três dungeons ao norte.
blob(42, 40, 22, 6.5, ".")
rect(22, 36, 40, 9, ".")
blob(40, 30, 17, 5, ".")
blob(40, 17, 34, 9.5, ".")
rect(8, 4, 64, 6, ".")
blob(14, 6, 7, 4, ".")
blob(66, 6, 7, 4, ".")
blob(40, 6, 8, 4, ".")
# Borda orgânica: casas de árvore avançam ou recuam por sorteio fixo.
snapshot = [row[:] for row in grid]
for y in range(1, H - 1):
    for x in range(1, W - 1):
        near = [snapshot[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if snapshot[y][x] == "." and "#" in near and A._hash(x, y, 3) % 3 == 0:
            grid[y][x] = "#"
        elif snapshot[y][x] == "#" and near.count(".") >= 2 and A._hash(x, y, 5) % 3 == 0:
            grid[y][x] = "."

# Barranco da caverna de teste: alto com árvores, face de pedra de duas
# casas e a boca no meio.
rect(33, 24, 15, 3, "#")
rect(32, 27, 17, 2, "^")
rect(31, 26, 1, 3, "#")
rect(49, 26, 1, 3, "#")
put(39, 28, "0")
put(40, 28, "0")

# Caminhos: do início sobe até a caverna, contorna o barranco pelo oeste,
# atravessa o riacho pela ponte e chega à encruzilhada das três dungeons.
vpath(39, 29, 42)
hpath(26, 39, 32)
vpath(26, 22, 33)
hpath(26, 39, 22)
vpath(39, 7, 22)
hpath(14, 66, 8)
vpath(14, 4, 8)
vpath(39, 4, 8)
vpath(66, 4, 8)

# Lago a leste, riacho a oeste dele cortando o caminho, ponte de tábuas.
blob(58, 15, 7, 4.5, "~")
import math

for xx in range(27, 54):
    bend = 0 if 37 <= xx <= 42 else math.sin((xx - 39) / 3.5)
    top = 15 + round(1.0 * bend)
    rect(xx, top, 1, 2, "~")
    if abs(bend) > 0.5:
        put(xx, top + (2 if bend < 0 else -1), "~")
blob(27, 16, 2.5, 2.2, "~")
rect(39, 15, 2, 2, "b")

# Pedra de salvamento junto do caminho, ao norte da ponte.
put(41, 12, "S")

# Vilarejo: duas casas, cerca do quintal, canteiros e o início.
houses = [(27, 35), (49, 35)]
for hx, hy in houses:
    rect(hx, hy, 4, 3, "h")
rect(26, 40, 1, 4, "F")
rect(26, 44, 7, 1, "f")
rect(32, 40, 1, 4, "F")
rect(27, 40, 5, 4, "p")
rect(46, 41, 8, 1, "f")
rect(46, 42, 8, 2, ":")
put(39, 43, "@")

# Bosques soltos no prado, para quebrar o campo aberto.
for cx, cy, rx, ry in [(16, 13, 2.2, 1.6), (64, 22, 2.5, 1.5), (31, 11, 1.6, 1.2), (11, 22, 2, 1.5), (55, 10.5, 1.5, 1)]:
    blob(cx, cy, rx, ry, "#", only=".")
# Capim alto no prado e na encosta, flores e pedras.
for cx, cy, rx, ry in [(50, 31, 4, 2), (20, 19, 4, 2.5), (49, 22, 5, 2), (30, 9.5, 3, 1.2), (60, 21, 3, 1.5)]:
    blob(cx, cy, rx, ry, ":", only=".")
for cx, cy, rx, ry in [(33, 20, 2, 1), (46, 11, 2, 1), (14, 13, 2, 1), (64, 11, 2, 1)]:
    blob(cx, cy, rx, ry, "p", only=".")
for x, y in [(23, 25), (54, 28), (12, 17), (68, 18), (45, 19), (35, 11), (44, 35)]:
    if grid[y][x] == ".":
        grid[y][x] = "o"

# Chão do tema em volta de cada dungeon.
rect(13, 4, 4, 2, "=", only=".,")
rect(37, 4, 7, 3, ";", only=".,")
rect(63, 4, 8, 3, "*", only=".,")
blob(67, 5, 5, 2.2, "*", only=".")
for ch, x in (("1", 14), ("3", 39), ("2", 66)):
    rect(x - 1, 0, 4, 3, "#")
    put(x, 3, ch)
    put(x + 1, 3, ch)
    put(x, 2, "#")
    put(x + 1, 2, "#")

MAP = ["".join(r) for r in grid]
WALKABLE_GROUND = ".:p@So"


def to_img(c):
    im = Image.new("RGBA", (c.w, c.h), (0, 0, 0, 0))
    px = im.load()
    for y in range(c.h):
        for x in range(c.w):
            v = c.p[y][x]
            if v:
                px[x, y] = tuple(int(v[i : i + 2], 16) for i in (1, 3, 5)) + (255,)
    return im


TILES = {
    "grass": [to_img(A.grass(i)) for i in range(3)],
    "flowers": to_img(A.flowers(0)),
    "tall": to_img(A.tall_grass(0)),
    "sand": [to_img(A.sand(i)) for i in range(2)],
    "water": [to_img(A.water(i)) for i in range(2)],
    "snow": [to_img(A.snow(i)) for i in range(2)],
    "paving": [to_img(A.paving(i)) for i in range(2)],
    "slab": [to_img(A.ruin_slab(i)) for i in range(2)],
    "bridge": to_img(A.bridge()),
    "cliff": [to_img(A.cliff("a")), to_img(A.cliff("b"))],
    "lip": to_img(A.cliff_lip()),
}
EDGE = to_img(A.sand_edge())
SHORE = to_img(A.shore())
TREES = [to_img(A.tree(i)) for i in range(2)]
HOUSE = to_img(A.house())
FENCE_H, FENCE_V = to_img(A.fence("h")), to_img(A.fence("v"))
ROCK = to_img(A.rock())
CAVE = to_img(A.cave())
FACADES = {"1": "entrance_castle", "2": "entrance_ice", "3": "entrance_moss"}


def tile(x, y):
    if 0 <= x < W and 0 <= y < H:
        return MAP[y][x]
    return "#"


def ground(ch, x, y):
    if ch in "#hfFo@S0123":
        # O que está sobre o chão fica na grama, ou na areia se encostar em
        # caminho (o início e as entradas).
        if ch in "@0123" or (ch in "S" and any(tile(x + dx, y + dy) == "," for dx, dy in ((0, 1), (0, -1)))):
            return ","
        return "."
    return ch


img = Image.new("RGBA", (W * T, H * T), (0, 0, 0, 255))
G = [[ground(MAP[y][x], x, y) for x in range(W)] for y in range(H)]


def g(x, y):
    if 0 <= x < W and 0 <= y < H:
        return G[y][x]
    return "."


for y in range(H):
    for x in range(W):
        k = G[y][x]
        o = (x * T, y * T)
        par = (x + y) % 2
        if k == ".":
            r = A._hash(x, y) % 10
            img.paste(TILES["grass"][0 if r < 6 else (1 if r < 9 else 2)], o)
        elif k == ":":
            img.paste(TILES["tall"], o)
        elif k == "p":
            img.paste(TILES["flowers"], o)
        elif k == ",":
            img.paste(TILES["sand"][A._hash(x, y, 2) % 2], o)
        elif k == "~":
            img.paste(TILES["water"][par], o)
        elif k == "b":
            img.paste(TILES["water"][par], o)
            img.alpha_composite(TILES["bridge"], o)
        elif k == "*":
            img.paste(TILES["snow"][par], o)
        elif k == "=":
            img.paste(TILES["paving"][par], o)
        elif k == ";":
            img.paste(TILES["slab"][par], o)
        elif k == "^":
            img.paste(TILES["cliff"][A._hash(x, y, 9) % 2], o)
            if g(x, y - 1) != "^":
                img.alpha_composite(TILES["lip"], o)

# Bordas: grama sobre a areia e margem sobre a água.
SIDES = [((0, -1), 0, (0, 0)), ((1, 0), -90, None), ((0, 1), 180, None), ((-1, 0), 90, (0, 0))]
GRASSY = ".:p"
for y in range(H):
    for x in range(W):
        k = G[y][x]
        if k in ",*=;":
            strip = EDGE
            test = lambda n: n in GRASSY  # noqa: E731
        elif k == "~":
            strip = SHORE
            test = lambda n: n not in "~b"  # noqa: E731
        else:
            continue
        for (dx, dy), ang, _ in SIDES:
            if test(g(x + dx, y + dy)):
                s = strip.rotate(ang, expand=True)
                ox, oy = x * T, y * T
                if dx == 1:
                    ox += T - s.width
                if dy == 1:
                    oy += T - s.height
                img.alpha_composite(s, (ox, oy))

# Cantos arredondados: onde dois lados vizinhos de um chão especial dão para
# a grama, um quarto de círculo de grama come a quina.
R = 11
grass_px = TILES["grass"][0].load()


def corner_patch(lip, wet):
    im = Image.new("RGBA", (R, R), (0, 0, 0, 0))
    px = im.load()
    for j in range(R):
        for i in range(R):
            d = ((R - i - 0.5) ** 2 + (R - j - 0.5) ** 2) ** 0.5
            if d > R:
                px[i, j] = grass_px[i, j]
            elif d > R - 1.5:
                px[i, j] = lip
            elif wet and d > R - 3.5:
                px[i, j] = (0x27, 0x40, 0x9a, 255)
            elif wet and d > R - 4.7:
                px[i, j] = (0xc6, 0xef, 0xff, 255)
    return im


PATCH = {",": corner_patch((0xb9, 0x82, 0x4e, 255), False), "~": corner_patch((0xb9, 0x82, 0x4e, 255), True)}
for k2 in "*=;":
    PATCH[k2] = PATCH[","]
for y in range(H):
    for x in range(W):
        k = G[y][x]
        if k not in PATCH:
            continue
        land = (lambda n: n in GRASSY) if k != "~" else (lambda n: n not in "~b")
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            if land(g(x + sx, y)) and land(g(x, y + sy)):
                im = PATCH[k]
                if sx > 0:
                    im = im.transpose(Image.FLIP_LEFT_RIGHT)
                if sy > 0:
                    im = im.transpose(Image.FLIP_TOP_BOTTOM)
                img.alpha_composite(im, (x * T + (T - R if sx > 0 else 0), y * T + (T - R if sy > 0 else 0)))

# Cantos para dentro: um gomo pequeno de terra onde só a diagonal é terra.
r2 = 5
for y in range(H):
    for x in range(W):
        k = G[y][x]
        if k not in PATCH:
            continue
        land = (lambda n: n in GRASSY) if k != "~" else (lambda n: n not in "~b")
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            if land(g(x + sx, y + sy)) and not land(g(x + sx, y)) and not land(g(x, y + sy)):
                im = Image.new("RGBA", (r2 + 2, r2 + 2), (0, 0, 0, 0))
                pp = im.load()
                lip = (0xb9, 0x82, 0x4e, 255)
                for j in range(r2 + 2):
                    for i in range(r2 + 2):
                        d = ((i + 0.5) ** 2 + (j + 0.5) ** 2) ** 0.5
                        if d <= r2:
                            pp[i, j] = grass_px[i, j]
                        elif d <= r2 + 1.5:
                            pp[i, j] = lip if k == "~" else lip
                if sx > 0:
                    im = im.transpose(Image.FLIP_LEFT_RIGHT)
                if sy > 0:
                    im = im.transpose(Image.FLIP_TOP_BOTTOM)
                img.alpha_composite(im, (x * T + (T - im.width if sx > 0 else 0), y * T + (T - im.height if sy > 0 else 0)))

# Placas de mensagem, no chão.
plate = to_img(load("message_plate"))
for px_, py_ in [(39.5, 35.5), (39.5, 34.5), (39.5, 33.5), (39.5, 31.0), (39.5, 30.0), (42.5, 12.5), (39.5, 9.5)]:
    img.alpha_composite(plate, (int(px_ * T + T / 2 - plate.width / 2), int(py_ * T + T / 2 - plate.height / 2)))

# Objetos em ordem de altura no mapa.
objs = []
for y in range(H):
    for x in range(W):
        ch = MAP[y][x]
        bx, by = x * T, (y + 1) * T
        if ch == "#":
            objs.append((by, TREES[A._hash(x, y, 7) % 2], bx, by - 48 + 2))
        elif ch == "f":
            objs.append((by, FENCE_H, bx, by - T))
        elif ch == "F":
            objs.append((by, FENCE_V, bx, by - T))
        elif ch == "o":
            objs.append((by, ROCK, bx, by - T))
for hx, hy in houses:
    objs.append(((hy + 3) * T, HOUSE, hx * T, (hy + 3) * T - HOUSE.height))
objs.append((29 * T - 1, CAVE, 39 * T, 29 * T - CAVE.height))
for ch, x in (("1", 14), ("3", 39), ("2", 66)):
    f = to_img(load(FACADES[ch]))
    objs.append((4 * T - 1, f, x * T, 4 * T - f.height))
stone = to_img(load("save_stone"))
objs.append((13 * T, stone, 41 * T, 13 * T - stone.height + 4))
hero = to_img(load("giorgino_down"))
HERO_AT = (39 * T + 16 - hero.width // 2, 44 * T - hero.height)
objs.append((44 * T, hero, *HERO_AT))
objs.sort(key=lambda o: o[0])
for _, im, ox, oy in objs:
    img.alpha_composite(im, (ox, oy))

img.save(OUT + "/mapa_completo.png")
img.resize((img.width // 2, img.height // 2), Image.LANCZOS).save(OUT + "/mapa_completo_metade.png")
for name, (cx, cy) in {
    "tela_vilarejo": (40, 40),
    "tela_caverna": (40, 30),
    "tela_prado": (40, 17),
    "tela_dungeons": (40, 6),
    "tela_castelo": (18, 7),
}.items():
    x0 = max(0, min(W * T - 640, cx * T - 320))
    y0 = max(0, min(H * T - 360, cy * T - 180))
    img.crop((x0, y0, x0 + 640, y0 + 360)).resize((1280, 720), Image.NEAREST).save(OUT + "/" + name + ".png")
print("\n".join(MAP))
