"""Exterior na régua das dungeons (passada de unificação de 2026-12-09).

O mundo de chegada de 2026-12-04 era pintado com ruído, manchas e peças
decalcadas, e destoava das dungeons, que são casas de 32 pixels de cor
chapada, poucos tons por material e contorno escuro. Aqui o chão de fora segue
a mesma gramática das dungeons:

- cada material tem 3 ou 4 tons vizinhos da paleta mestra e nenhum ruído;
- o detalhe é pouco, em posições fixas por casa (como o grão do chão das
  dungeons), com uma variação rara sorteada pela posição;
- o barranco é a face de parede das dungeons, com a quina de grama e duas
  fiadas de pedra, e o traço de tinta junto do chão;
- a mata fechada faz o papel do topo escuro da parede: copas redondas com
  contorno, encaixadas em fileiras;
- beiras retas, com o canto convexo cortado em 2 pixels.

`render(rows)` desenha o chão de um mapa de casas (a legenda de
overworld_world.py) e devolve uma imagem RGBA. Os objetos (árvores soltas,
moitas, pedras) vêm de `tree`, `bush` e `rock`, que devolvem Canvas.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

from canvas import Canvas, noise  # noqa: E402
from palette import rgb  # noqa: E402

T = 32
INK = "#1e181e"

# Grama: o verde médio da paleta, um degrau abaixo do mais vivo, para o chão
# não brigar com os personagens (o mesmo cuidado das rampas foscas das
# paredes das dungeons).
GRASS = {"dark": "#27703f", "shade": "#2f8a45", "base": "#44a148", "light": "#59b84c", "shine": "#a4dc5a"}
# Terra do caminho: os meios-tons de terra, os mesmos do chão alto das dungeons.
DIRT = {"edge": "#744c38", "shade": "#a26e45", "base": "#cfa268", "light": "#e8c98e"}
WATER = {"deep": "#27409a", "base": "#305cba", "light": "#52a0e8", "foam": "#c6efff"}
# Barranco: tijolo de terra, como a face de parede das dungeons.
CLIFF = {"base": "#a26e45", "alt": "#8a5a3c", "light": "#cfa268", "joint": "#5c4232", "shade": "#744c38"}
# Mata: o topo escuro da "parede" do mundo.
FOREST = {"floor": "#12332f", "ink": "#12332f", "dark": "#183f33", "base": "#1f5a3a", "light": "#2f8a45", "shine": "#44a148"}
SNOW = {"shade": "#9dbbe1", "base": "#cfe0f4", "light": "#ffffff"}
STONE = {"ink": "#262335", "shade": "#55526f", "base": "#7c7b99", "light": "#a9aac2", "shine": "#d6d8e6"}

PATHLIKE = set(",s=;*0123456789")


def _put(img, x, y, color):
    h, w = img.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        img[y, x] = rgb(color)


def _rect(img, x, y, w, h, color):
    hh, ww = img.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(ww, x + w), min(hh, y + h)
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] = rgb(color)


# ------------------------------------------------------------------ grama
def grass_tile(img, cx, cy):
    """Uma casa de grama: chão liso e três tufos em V em posições fixas que
    alternam em xadrez. Uma casa em cada 9, sorteada pela posição, ganha uma
    flor no lugar de um tufo."""
    x0, y0 = cx * T, cy * T
    _rect(img, x0, y0, T, T, GRASS["base"])
    spots = [(6, 8), (20, 4), (13, 22), (26, 20)] if (cx + cy) % 2 else [(4, 18), (17, 12), (25, 27), (10, 2)]
    roll = noise(cx, cy, 401)
    for i, (x, y) in enumerate(spots[:3]):
        if i == 0 and roll < 11:
            flower(img, x0 + x, y0 + y, ("#f0705c", "#f7c53a", "#ffffff")[noise(cx, cy, 402) % 3])
            continue
        tuft(img, x0 + x, y0 + y)


def tuft(img, x, y):
    """Tufo de capim: dois riscos em V, sombra embaixo e luz na ponta."""
    for dx, dy in ((0, 0), (1, 1), (3, 1), (4, 0)):
        _put(img, x + dx, y + dy, GRASS["shade"])
    _put(img, x + 2, y + 2, GRASS["shade"])
    _put(img, x, y - 1, GRASS["light"])
    _put(img, x + 4, y - 1, GRASS["light"])


def flower(img, x, y, color):
    for dx, dy in ((1, 0), (0, 1), (2, 1), (1, 2)):
        _put(img, x + dx, y + dy, color)
    _put(img, x + 1, y + 1, "#f7c53a" if color != "#f7c53a" else "#ffffff")
    _put(img, x + 1, y + 3, GRASS["dark"])


# ------------------------------------------------------------------ terra
def dirt_tile(img, cx, cy):
    """Uma casa de caminho: terra lisa, duas pedrinhas em posições fixas."""
    x0, y0 = cx * T, cy * T
    _rect(img, x0, y0, T, T, DIRT["base"])
    spots = [(7, 9), (22, 21)] if (cx + cy) % 2 else [(18, 6), (5, 24)]
    for x, y in spots:
        _put(img, x0 + x, y0 + y, DIRT["shade"])
        _put(img, x0 + x + 1, y0 + y, DIRT["shade"])
        _put(img, x0 + x, y0 + y - 1, DIRT["light"])
    if noise(cx, cy, 411) < 14:
        x, y = x0 + 13, y0 + 15
        _rect(img, x, y, 4, 2, DIRT["shade"])
        _rect(img, x, y - 1, 3, 1, DIRT["light"])


# ------------------------------------------------------------------ água
def water_tile(img, cx, cy):
    x0, y0 = cx * T, cy * T
    _rect(img, x0, y0, T, T, WATER["base"])
    # Ondas: traços de luz curtos em posições fixas, desencontrados.
    spots = [(4, 7, 6), (19, 15, 5), (9, 25, 4)] if (cx + cy) % 2 else [(14, 4, 5), (3, 18, 6), (22, 26, 4)]
    for x, y, w in spots:
        _rect(img, x0 + x, y0 + y, w, 1, WATER["light"])
        _rect(img, x0 + x + 1, y0 + y + 1, w - 2, 1, WATER["deep"])
    if noise(cx, cy, 421) < 18:
        _put(img, x0 + 26, y0 + 9, WATER["foam"])


# ------------------------------------------------------------------ montagem
def _mask(rows, chars):
    return np.array([[ch in chars for ch in r] for r in rows])


def _up(mask):
    """Máscara de casas levada a pixels."""
    return np.repeat(np.repeat(mask, T, 0), T, 1)


def _edges(m):
    """Pixels da máscara com vizinho de fora, nas 4 direções."""
    pad = np.pad(m, 1, constant_values=False)
    n = pad[:-2, 1:-1]
    s = pad[2:, 1:-1]
    w = pad[1:-1, :-2]
    e = pad[1:-1, 2:]
    return m & ~n, m & ~s, m & ~w, m & ~e


def _cut_corners(m, r=2):
    """Corta os cantos convexos da máscara em diagonal de `r` pixels."""
    m = m.copy()
    h, w = m.shape
    ys, xs = np.nonzero(m)
    out = m.copy()
    for d in range(r):
        pad = np.pad(m, 1, constant_values=False)
        n, s, wv, e = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
        corner = m & ((~n & ~wv) | (~n & ~e) | (~s & ~wv) | (~s & ~e))
        out &= ~corner
        m = out.copy()
    del ys, xs, h, w
    return out


def _round(m, r):
    """Arredonda as quinas da máscara de pixels, as de fora e as de dentro,
    com raio de cerca de `r` pixels: borra e corta no meio. Lados retos não
    saem do lugar."""
    big = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(big) > 127


def _smooth(mask):
    """Máscara de casas levada a pixels com as quinas arredondadas: a forma
    da água acompanha as casas, mas sem degrau de escada."""
    h, w = mask.shape
    small = Image.fromarray(mask.astype(np.uint8) * 255)
    big = small.resize((w * T, h * T), Image.BILINEAR)
    return np.asarray(big) > 127


def render(rows, snow_center=None, with_crowns=True):
    """Chão inteiro de um mapa de casas. `rows` usa a legenda de
    overworld_world.py: F mata, ^ barranco, W cascata, ~ água, . grama e os
    caracteres de caminho (PATHLIKE)."""
    H, W = len(rows), len(rows[0])
    img = np.zeros((H * T, W * T, 3), np.uint8)
    for cy in range(H):
        for cx in range(W):
            grass_tile(img, cx, cy)
    # Caminho: casas de terra com beira de dois tons e quinas redondas.
    path = _round(_up(_mask(rows, PATHLIKE)), 5)
    for cy in range(H):
        for cx in range(W):
            if rows[cy][cx] in PATHLIKE:
                tile = np.zeros((T, T, 3), np.uint8)
                dirt_tile(tile, 0, 0)
                if (cx + cy) % 2:
                    tile2 = np.zeros((T * 2, T * 2, 3), np.uint8)
                    dirt_tile(tile2, 1, 0)
                    tile = tile2[:T, T:]
                region = img[cy * T : (cy + 1) * T, cx * T : (cx + 1) * T]
                sel = path[cy * T : (cy + 1) * T, cx * T : (cx + 1) * T]
                region[sel] = tile[sel]
    n, s, w, e = _edges(path)
    img[n | w] = rgb(DIRT["shade"])
    img[s | e] = rgb(DIRT["shade"])
    # Traço escuro da grama em volta do caminho.
    outside = ~path & (np.roll(path, 1, 0) | np.roll(path, -1, 0) | np.roll(path, 1, 1) | np.roll(path, -1, 1))
    img[outside] = rgb(GRASS["shade"])

    # Neve na frente do gelo.
    if snow_center:
        yy, xx = np.mgrid[0 : H * T, 0 : W * T]
        sx, sy = snow_center
        # Elipse com a borda ondulada, para não ficar um oval perfeito.
        qx, qy = xx + 0.5 - sx * T, yy + 0.5 - sy * T
        ang = np.arctan2(qy * 2.0, qx)
        wob = 1.0 + 0.1 * np.sin(3 * ang + 0.5) + 0.07 * np.sin(7 * ang + 2.0)
        snow = ((qx / (4.0 * T)) ** 2 + (qy / (2.0 * T)) ** 2) < wob * wob
        snow = _cut_corners(snow & ~_up(_mask(rows, "F^~W")), 2)
        img[snow] = rgb(SNOW["base"])
        for cy in range(H):
            for cx in range(W):
                for x, y in ((6, 9), (21, 22)):
                    px, py = cx * T + x, cy * T + y
                    if snow[py, px]:
                        img[py, px : px + 3] = rgb(SNOW["shade"])
                        img[py - 1, px + 1] = rgb(SNOW["light"])
        sn, ss, sw, se = _edges(snow)
        img[sn | ss | sw | se] = rgb(SNOW["shade"])

    # Água, com barranco de terra na beira de cima (a perspectiva das paredes).
    water = _round(_smooth(_mask(rows, "~")), 6)
    for cy in range(H):
        for cx in range(W):
            if rows[cy][cx] == "~":
                tile = np.zeros((T * 2, T * 2, 3), np.uint8)
                water_tile(tile, (cx + cy) % 2, 0)
                tile = tile[:T, ((cx + cy) % 2) * T :][:, :T]
                region = img[cy * T : (cy + 1) * T, cx * T : (cx + 1) * T]
                sel = water[cy * T : (cy + 1) * T, cx * T : (cx + 1) * T]
                region[sel] = tile[sel]
    wn, ws, ww, we = _edges(water)
    # Face de terra de 6 pixels sob a beira de cima, e espuma nas outras.
    face = np.zeros_like(water)
    for d in range(6):
        face |= np.roll(wn, d, 0) & water
    img[face] = rgb(DIRT["shade"])
    img[np.roll(wn, 5, 0) & water] = rgb(DIRT["edge"])
    img[wn] = rgb(GRASS["dark"])
    img[(ws | ww | we) & ~face] = rgb(WATER["foam"])
    ring = ~water & (np.roll(water, 1, 0) | np.roll(water, -1, 0) | np.roll(water, 1, 1) | np.roll(water, -1, 1))
    img[ring & ~path] = rgb(GRASS["dark"])

    # Barranco: duas casas de altura. A de cima termina na quina de grama, e a
    # face de pedra ocupa o resto, com o traço de tinta no pé.
    cliff = _mask(rows, "^W")
    for cy in range(H):
        for cx in range(W):
            if not cliff[cy, cx] or (cy > 0 and cliff[cy - 1, cx]):
                continue
            cliff_column(img, cx, cy, rows[cy][cx] == "W")
            left = cx == 0 or rows[cy][cx - 1] not in "^W"
            right = cx == W - 1 or rows[cy][cx + 1] not in "^W"
            cliff_ends(img, cx, cy, left, right, rows[cy][cx - 1] == "s" if cx else False, rows[cy][cx + 1] == "s" if cx < W - 1 else False)
    for cy in range(H):
        for cx in range(W):
            if rows[cy][cx] == "s" and (cy == 0 or rows[cy - 1][cx] != "s"):
                stairs_column(img, cx, cy)

    # Mata fechada: chão escuro. As copas vêm de forest_crowns, desenhadas
    # por cima (no jogo, como objetos, para passarem na frente do personagem).
    forest = _up(_mask(rows, "F"))
    img[forest] = rgb(FOREST["floor"])
    out = Image.fromarray(img, "RGB").convert("RGBA")
    if with_crowns:
        for _, name, left, top in forest_crowns(rows):
            out.alpha_composite(to_image(SPRITES[name][0]()), (left, top))
    return out


def forest_crowns(rows):
    """Copas da mata fechada em fileiras desencontradas de 16 pixels, uma a
    cada meia casa: (pé, desenho, esquerda, alto), na ordem de desenho."""
    H, W = len(rows), len(rows[0])
    sizes = {"ext_crown_a": 28, "ext_crown_b": 30, "ext_crown_c": 32}
    out = []
    for cy in range(-1, H + 1):
        for cx in range(-1, W + 1):
            for sub in range(2):
                px = cx * T + (16 if (cy + sub) % 2 else 0)
                py = cy * T + sub * 16
                gx, gy = min(max((px + 8) // T, 0), W - 1), min(max((py + 8) // T, 0), H - 1)
                if rows[gy][gx] != "F":
                    continue
                name = "ext_crown_" + "abc"[noise(cx, cy * 2 + sub, 431) % 3]
                size = sizes[name]
                left, top = px + 8 - size // 2, py + 6 - size // 2
                out.append((top + size, name, left, top))
    out.sort(key=lambda o: o[0])
    return out


def cliff_column(img, cx, cy, waterfall):
    """Uma coluna de barranco de 64 pixels a partir da casa (cx, cy)."""
    x0, y0 = cx * T, cy * T
    # Quina de grama sobre a face, com luz em cima e sombra embaixo.
    _rect(img, x0, y0 + 8, T, 1, GRASS["shine"])
    _rect(img, x0, y0 + 9, T, 2, GRASS["light"])
    _rect(img, x0, y0 + 11, T, 1, GRASS["dark"])
    for x in (5, 21):
        _rect(img, x0 + x, y0 + 8, 1, 3, GRASS["shade"])
    if waterfall:
        _rect(img, x0, y0 + 12, T, 52, WATER["base"])
        for x in range(0, T, 4):
            off = noise(cx, x, 441) % 9
            _rect(img, x0 + x + 1, y0 + 12 + off, 1, 52 - off, WATER["light"])
        _rect(img, x0, y0 + 12, T, 1, WATER["foam"])
        _rect(img, x0, y0 + 60, T, 4, WATER["foam"])
        return
    # Duas fiadas largas de pedra de terra, desencontradas.
    course = 12
    for row, y in enumerate(range(y0 + 12, y0 + 62, course)):
        end = min(y + course, y0 + 62)
        off = (row * 8) % 16
        for x in range(x0 - off, x0 + T, 16):
            roll = noise((x - x0) % T + cx * 3, row, 451)
            body = CLIFF["alt"] if roll < 40 else CLIFF["base"]
            for yy in range(y, end - 1):
                for xx in range(max(x, x0), min(x + 15, x0 + T)):
                    _put(img, xx, yy, body)
            for xx in range(max(x, x0), min(x + 13, x0 + T)):
                _put(img, xx, y, CLIFF["light"])
            if x >= x0:
                for yy in range(y, end - 1):
                    _put(img, x, yy, CLIFF["light"])
            for xx in range(max(x + 1, x0), min(x + 15, x0 + T)):
                _put(img, xx, end - 2, CLIFF["shade"])
            if x + 14 < x0 + T:
                for yy in range(y + 1, end - 1):
                    _put(img, x + 14, yy, CLIFF["shade"])
            for xx in range(max(x, x0), min(x + 16, x0 + T)):
                _put(img, xx, end - 1, CLIFF["joint"])
            if x + 15 < x0 + T and x + 15 >= x0:
                for yy in range(y, end):
                    _put(img, x + 15, yy, CLIFF["joint"])
    _rect(img, x0, y0 + 12, T, 1, CLIFF["joint"])
    _rect(img, x0, y0 + 62, T, 2, INK)


def cliff_ends(img, cx, cy, left, right, stair_left, stair_right):
    """Ponta do barranco: a face dobra para dentro com sombra e tinta. Ao
    lado de uma escada, a ponta vira o corrimão de pedra."""
    x0, y0 = cx * T, cy * T
    if left:
        _rect(img, x0, y0 + 8, 3, 56, INK if not stair_left else STONE["ink"])
        _rect(img, x0 + 3, y0 + 12, 2, 50, CLIFF["shade"])
    if right:
        _rect(img, x0 + T - 3, y0 + 8, 3, 56, INK if not stair_right else STONE["ink"])
        _rect(img, x0 + T - 5, y0 + 12, 2, 50, CLIFF["joint"])


def stairs_column(img, cx, cy):
    """Escada de pedra de 64 pixels de altura: degraus de 8 pixels com o
    piso claro, o espelho médio e a sombra embaixo."""
    x0, y0 = cx * T, cy * T
    for i, y in enumerate(range(y0 + 8, y0 + 64, 8)):
        _rect(img, x0, y, T, 8, STONE["base"])
        _rect(img, x0, y, T, 2, STONE["light"])
        _rect(img, x0, y + 7, T, 1, STONE["shade"])
        for x in (9 + (i % 2) * 6, 23 - (i % 2) * 4):
            _rect(img, x0 + x, y + 2, 1, 5, STONE["shade"])
    _rect(img, x0, y0 + 8, T, 1, STONE["ink"])


def shadow(width):
    """Sombra chapada no chão, em elipse, para objetos sobre a grama."""
    c = Canvas(width, max(4, width // 3))
    _disc(c, width / 2, c.h / 2, width / 2, GRASS["shade"], 1 / 3)
    return c


# ------------------------------------------------------------------ objetos
def to_image(c):
    arr = np.zeros((c.h, c.w, 4), np.uint8)
    for y in range(c.h):
        for x in range(c.w):
            v = c.get(x, y)
            if v:
                arr[y, x] = rgb(v) + (255,)
    return Image.fromarray(arr, "RGBA")


def _disc(c, cx, cy, r, color, squash=1.0):
    for y in range(c.h):
        for x in range(c.w):
            if ((x + 0.5 - cx) ** 2 + ((y + 0.5 - cy) / squash) ** 2) <= r * r:
                c.px(x, y, color)


def _outline(c, color):
    pts = []
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y) is None and any(
                0 <= x + i < c.w and 0 <= y + j < c.h and c.get(x + i, y + j) not in (None, color)
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ):
                pts.append((x, y))
    for x, y in pts:
        c.px(x, y, color)


def crown(d, tones=FOREST):
    """Copa redonda de diâmetro `d`: base, sombra embaixo à direita, luz em
    cima à esquerda em meia-lua, três folhas claras e contorno escuro."""
    c = Canvas(d + 2, d + 2)
    r = d / 2
    m = r + 1
    _disc(c, m, m, r, tones["base"])
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y) is None:
                continue
            dx, dy = x + 0.5 - m, y + 0.5 - m
            if (dx - r * 0.35) ** 2 + (dy - r * 0.4) ** 2 > (r * 0.95) ** 2:
                c.px(x, y, tones["dark"])
            elif (dx + r * 0.3) ** 2 + (dy + r * 0.35) ** 2 < (r * 0.5) ** 2:
                c.px(x, y, tones["light"])
    for fx, fy in ((-0.45, -0.3), (-0.15, -0.55), (0.1, -0.2)):
        x, y = int(m + fx * r), int(m + fy * r)
        c.px(x, y, tones["shine"])
        c.px(x + 1, y, tones["shine"])
    _outline(c, tones["ink"])
    return c


TREE_TONES = {"ink": INK, "dark": "#1f5a3a", "base": "#2f8a45", "light": "#44a148", "shine": "#a4dc5a"}


def tree():
    """Árvore solta de 2 casas de largura: copa grande e tronco curto."""
    top = crown(52, TREE_TONES)
    c = Canvas(64, 80)
    for y in range(56, 76):
        for x in range(27, 37):
            c.px(x, y, "#8a5a3c" if x < 31 else "#5c4232")
    for x in range(25, 39):
        c.px(x, 76, INK)
        c.px(x, 75, "#5c4232")
    for y in range(56, 76):
        c.px(26, y, INK)
        c.px(37, y, INK)
    for y in range(top.h):
        for x in range(top.w):
            v = top.get(x, y)
            if v:
                c.px(x + 5, y + 2, v)
    return c


def bush():
    c = crown(22, TREE_TONES)
    return c


def rock():
    c = Canvas(26, 20)
    _disc(c, 13, 11, 11, STONE["base"], 0.75)
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y) is None:
                continue
            if y > 13 or x > 19:
                c.px(x, y, STONE["shade"])
            elif y < 7 and x < 14:
                c.px(x, y, STONE["light"])
    c.px(8, 5, STONE["shine"])
    c.px(9, 5, STONE["shine"])
    _outline(c, STONE["ink"])
    return c


def pillar(broken):
    """Coluna de pedra das ruínas do planalto, inteira ou quebrada."""
    h = 30 if broken else 44
    c = Canvas(16, h + 2)
    top = 6 if not broken else 0
    for y in range(top, h - 4):
        for x in range(3, 13):
            c.px(x, y, STONE["light"] if x < 6 else STONE["shade"] if x > 10 else STONE["base"])
    if not broken:
        c.rect(1, 2, 14, 4, STONE["base"])
        c.rect(1, 2, 14, 1, STONE["shine"])
        c.rect(1, 5, 14, 1, STONE["shade"])
    else:
        for x, d in zip(range(3, 13), (0, 2, 1, 3, 2, 0, 1, 3, 2, 1)):
            for y in range(d):
                c.px(x, y, None)
    c.rect(0, h - 4, 16, 4, STONE["base"])
    c.rect(0, h - 4, 16, 1, STONE["light"])
    c.rect(0, h - 1, 16, 1, STONE["shade"])
    for x, y in ((7, 14), (8, 15), (9, 22)):
        if y < h - 4:
            c.px(x, y, STONE["shade"])
    c.outline(STONE["ink"])
    return c


def cave():
    """Paredão da caverna da dungeon de teste: um bloco de barranco de 7
    casas de largura, com a quina de grama, fiadas de pedra e a boca escura
    em arco no meio, onde ficam as duas casas da entrada."""
    w, h = 224, 104
    arr = np.zeros((h, w, 3), np.uint8)
    for cx in range(7):
        cliff_column(arr, cx, 0, False)
    # O barranco tem 64 pixels; o paredão estica a face para 104.
    block = np.zeros((h, w, 3), np.uint8)
    block[:20] = arr[:20]
    for y in range(20, h - 2):
        block[y] = arr[12 + (y - 20) % 48]
    block[h - 2 :] = rgb(INK)
    c = Canvas(w, h)
    for y in range(8, h):
        for x in range(w):
            c.px(x, y, "#%02x%02x%02x" % tuple(block[y, x]))
    # Ponta arredondada nos lados e no alto.
    for y in range(8, 14):
        for x in range(w):
            if min(x, w - 1 - x) < 14 - y:
                c.px(x, y, None)
    for y in range(8, h):
        c.px(0, y, INK)
        c.px(1, y, INK)
        c.px(w - 1, y, INK)
        c.px(w - 2, y, INK)
    # Boca: arco escuro de 44 pixels, com a pedra da volta clara.
    mx, top = w // 2, h - 46
    for y in range(top - 4, h - 2):
        for x in range(mx - 26, mx + 26):
            dy = max(0, top + 22 - y)
            if (x + 0.5 - mx) ** 2 + (dy * 1.0) ** 2 <= 26 ** 2:
                inner = (x + 0.5 - mx) ** 2 + (dy * 1.0) ** 2 <= 21 ** 2 and y >= top + 1
                c.px(x, y, "#0e0b0d" if inner else STONE["base"] if y < top + 8 or abs(x + 0.5 - mx) > 21 else STONE["shade"])
    for x in range(mx - 21, mx + 21):
        c.px(x, h - 3, "#1b1926")
    return c


def bridge(length):
    """Ponte de pedra de 2 casas de largura sobre o rio: lajes do caminho
    com as muretas dos lados."""
    c = Canvas(T * 2 + 8, length)
    for y in range(length):
        for x in range(4, T * 2 + 4):
            row = y // 12
            c.px(x, y, STONE["base"] if (x + (row % 2) * 8) % 16 else STONE["shade"])
            if y % 12 == 0:
                c.px(x, y, STONE["light"])
            if y % 12 == 11:
                c.px(x, y, STONE["shade"])
    for x0 in (0, T * 2 + 2):
        c.rect(x0, 0, 6, length, STONE["base"])
        c.rect(x0 + 1, 0, 4, length, STONE["light"])
        c.rect(x0 + 1, 0, 1, length, STONE["shine"])
        c.rect(x0, 0, 1, length, STONE["ink"])
        c.rect(x0 + 5, 0, 1, length, STONE["ink"])
    c.rect(0, length - 3, T * 2 + 8, 3, STONE["ink"])
    c.rect(0, 0, T * 2 + 8, 1, STONE["ink"])
    return c


# Desenhos de objeto gravados em art/source com o nome ext_*.
SPRITES = {
    "ext_tree": (tree, "Árvore solta do mundo de chegada, na régua das dungeons."),
    "ext_bush": (bush, "Moita do mundo de chegada."),
    "ext_rock": (rock, "Pedra do mundo de chegada."),
    "ext_crown_a": (lambda: crown(26), "Copa da mata fechada, pequena."),
    "ext_crown_b": (lambda: crown(28), "Copa da mata fechada, média."),
    "ext_crown_c": (lambda: crown(30), "Copa da mata fechada, grande."),
    "ext_pillar": (lambda: pillar(False), "Coluna de pedra das ruínas."),
    "ext_pillar_broken": (lambda: pillar(True), "Coluna de pedra quebrada."),
    "ext_cave": (cave, "Paredão com a boca da caverna da dungeon de teste."),
}


def save_sprites():
    note = "\nGerado por tools/art/exterior.py (unificação estética de 2026-12-09)."
    for name, (make, text) in SPRITES.items():
        make().save(name, text + note)



def mine_entrance():
    """Fachada da mina (capítulo 7): um bloco do barranco de 88 por 88
    pixels, com a boca escorada por vigas de madeira e um lampião. Substitui
    o desenho decalcado de gba_entradas.py (rodar este script depois dele)."""
    w, h = 88, 88
    arr = np.zeros((64, T * 3, 3), np.uint8)
    for cx in range(3):
        cliff_column(arr, cx, 0, False)
    c = Canvas(w, h)
    for y in range(h):
        sy = y if y < 20 else 12 + (y - 20) % 48
        if y >= h - 2:
            continue
        for x in range(w):
            c.px(x, y, "#%02x%02x%02x" % tuple(arr[sy, x + 4]) if y >= 8 else None)
    for y in range(8, 16):
        for x in range(w):
            if min(x, w - 1 - x) < 16 - y:
                c.px(x, y, None)
    for y in range(8, h):
        for x in (0, 1, w - 2, w - 1):
            c.px(x, y, INK)
    c.rect(0, h - 2, w, 2, INK)
    # Boca escura com as escoras: dois pés e a viga de cima.
    wood, wood_l, wood_d = "#8a5a3c", "#b9824e", "#5c4232"
    mx, top = w // 2, h - 46
    c.rect(mx - 18, top + 6, 36, h - 2 - top - 6, "#0e0b0d")
    for x0 in (mx - 24, mx + 18):
        c.rect(x0, top + 4, 6, h - 2 - top - 4, wood)
        c.rect(x0, top + 4, 2, h - 2 - top - 4, wood_l)
        c.rect(x0 + 5, top + 4, 1, h - 2 - top - 4, wood_d)
        c.frame(x0 - 1, top + 3, 8, h - top - 4, INK)
    c.rect(mx - 27, top, 54, 7, wood)
    c.rect(mx - 27, top, 54, 2, wood_l)
    c.rect(mx - 27, top + 6, 54, 1, wood_d)
    c.frame(mx - 28, top - 1, 56, 9, INK)
    for x in (mx - 22, mx + 21):
        c.px(x, top + 3, "#3b2530")
    # Lampião pendurado na viga.
    lx = mx + 12
    c.rect(lx, top + 8, 1, 3, INK)
    c.rect(lx - 2, top + 11, 5, 6, "#f7c53a")
    c.rect(lx - 1, top + 12, 3, 4, "#fff1a8")
    c.frame(lx - 3, top + 10, 7, 8, INK)
    return c


SPRITES["world_entrance_mine"] = (mine_entrance, "Fachada da mina, na régua das dungeons.")


def ice_entrance():
    """Fachada da geleira (capítulo 2): um morro de pedra fria com capa de
    neve e a boca escura com pingentes curtos, 71 por 100 pixels, com a porta
    em (36, 73) como a anterior. Mesmo sombreado da pedra do mundo: base,
    sombra embaixo à direita, luz em cima à esquerda. Substitui o desenho
    decalcado de world_sprites.py (rodar este script depois dele)."""
    w, h = 71, 100
    c = Canvas(w, h)
    for cx, cy, r, sq in ((35, 49, 31, 1.05), (13, 66, 13, 0.9), (58, 66, 13, 0.9)):
        _disc(c, cx, cy, r, STONE["base"], sq)
    for y in range(78, h):
        for x in range(w):
            c.px(x, y, None)
    for y in range(h):
        for x in range(w):
            if c.get(x, y) is None:
                continue
            u, v = (x - 35) / 34.0, (y - 48) / 32.0
            if u * 0.8 + v > 0.62:
                c.px(x, y, STONE["shade"])
            elif u * 0.7 + v < -0.55:
                c.px(x, y, STONE["light"])
    # Fendas da pedra, poucas e retas.
    for x0, y0, x1, y1 in ((14, 46, 18, 52), (18, 52, 18, 58), (56, 50, 52, 56), (8, 68, 12, 72), (61, 69, 58, 74)):
        c.line(x0, y0, x1, y1, STONE["ink"])
    for x, y in ((12, 44), (13, 44), (50, 46)):
        c.px(x, y, STONE["shine"])
    # Capa de neve com a borda em gotas.
    for y in range(h):
        for x in range(w):
            if c.get(x, y) is None:
                continue
            edge = 29 + (0, 1, 3, 4, 2, 0, 0, 1, 3, 2, 0, 1, 4, 3, 1, 0, 2, 1)[x // 4]
            if y < edge:
                c.px(x, y, SNOW["base"] if y > 22 or x > 26 or x < 12 else SNOW["light"])
            elif y == edge:
                c.px(x, y, SNOW["shade"])
    # Boca escura em arco, com pingentes curtos.
    mx = 36
    for y in range(41, 77):
        dy = max(0, 50 - y)
        half = int((144 - dy * dy * 1.4) ** 0.5) if dy * dy * 1.4 < 144 else 0
        if half:
            c.rect(mx - half, y, 2 * half, 1, "#0e0b0d")
    for x, n in ((29, 3), (32, 5), (36, 3), (39, 4), (43, 2)):
        for k in range(n):
            c.px(x, 42 + k, SNOW["light"] if k < n - 1 else SNOW["shade"])
    _outline(c, STONE["ink"])
    return c


SPRITES["world_entrance_ice"] = (ice_entrance, "Fachada da geleira, na régua das dungeons.")


def title_ground():
    """Faixa de chão da tela de título (640 por 64): a grama do mundo com um
    trecho de caminho, a beira de cima clara e o contorno escuro contra o
    céu. Gravada em ui/title_ground.png."""
    rows = ["." * 20, "....." + "," * 10 + "....."]
    img = np.array(render(rows, with_crowns=False).convert("RGB"))
    img[0, :] = rgb(INK)
    img[1, :] = rgb(GRASS["light"])
    return Image.fromarray(img, "RGB")


if __name__ == "__main__":
    save_sprites()
    title_ground().save(
        pathlib.Path(__file__).resolve().parents[2] / "ui" / "title_ground.png", optimize=True
    )
