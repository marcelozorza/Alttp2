"""Cenário e logotipo da tela de título.

A cena é um anoitecer com a lua cheia atrás do Giorgino: céu pontilhado,
nuvens, os castelos do jogo no horizonte, a mata ao longe e, na frente, um
morro de relva com árvores dos dois lados."""

import math

import numpy as np

from . import foliage, fx, palette
from .ground import Rng, fbm, over, relief

from .world import scenery
from .world.terrain import blotches

W, H = 960, 540
SKY = ["#141a42", "#1b1036", "#321d5b", "#52338c", "#8f2f5f", "#c94d7d", "#f27057", "#f7b159", "#ffdf9b"]
MOON = (480, 268, 172)
HORIZON = 432
FRONT = 180

BAYER = np.array(
    [
        [0, 32, 8, 40, 2, 34, 10, 42],
        [48, 16, 56, 24, 50, 18, 58, 26],
        [12, 44, 4, 36, 14, 46, 6, 38],
        [60, 28, 52, 20, 62, 30, 54, 22],
        [3, 35, 11, 43, 1, 33, 9, 41],
        [51, 19, 59, 27, 49, 17, 57, 25],
        [15, 47, 7, 39, 13, 45, 5, 37],
        [63, 31, 55, 23, 61, 29, 53, 21],
    ]
) / 64.0


def _dither(value, colors, tight=0.55):
    """Índice de cor com passagem pontilhada, só perto da troca de tom."""
    h, w = value.shape
    grid = np.tile(BAYER, (h // 8 + 1, w // 8 + 1))[:h, :w]
    index = np.floor(value + 0.5 + (grid - 0.5) * tight).astype(int)
    return np.array([palette.rgb(c) for c in colors], np.uint8)[np.clip(index, 0, len(colors) - 1)]


def _put(image, mask, color):
    image[mask, :3] = palette.rgb(color)
    image[mask, 3] = 255


def _sky():
    y, x = np.mgrid[0:H, 0:W].astype(float)
    cx, cy, r = MOON
    d = np.hypot(x - cx, y - cy)
    t = y / HORIZON
    value = 0.15 + 3.3 * t**1.5 + 2.2 * np.clip((t - 0.72) / 0.28, 0, 1) ** 1.4
    value += 1.35 * np.clip(1 - (d - r) / 190.0, 0, 1) ** 2.0
    image = np.dstack([_dither(value, SKY, 1.0), np.full((H, W), 255, np.uint8)])
    # Estrelas pequenas, mais ralas perto da lua.
    rng = Rng(5)
    for _ in range(190):
        sx, sy = rng.randint(W), rng.randint(300)
        if math.hypot(sx - cx, sy - cy) < r + 60 or rng.rand() < sy / 330.0:
            continue
        image[sy, sx, :3] = palette.rgb(["#7d7596", "#aca4c0", "#d5cedd"][rng.randint(3)])
    # Lua cheia dourada, com mares e crateras.
    moon = d < r
    mare = blotches(11, 58)[:H, :W]
    face = 4.0 - 1.0 * np.clip((x - cx + y - cy) / (r * 1.5), -1, 1) - 0.75 * np.clip((mare - 0.62) / 0.05, 0, 1)
    tones = ["#b5522d", "#de8037", "#f7b159", "#fbd45e", "#ffdf9b", "#fff4b8"]
    image[moon, :3] = _dither(face, tones, 0.9)[moon]
    for px, py, pr in ((-104, -46, 17), (-128, 6, 8), (128, -30, 13), (-78, -84, 7), (120, 26, 7)):
        e = np.hypot(x - cx - px, (y - cy - py) * 1.12)
        _put(image, (e < pr) & moon, tones[4])
        _put(image, (np.hypot(x - cx - px + 1.5, (y - cy - py + 2) * 1.12) < pr - 1.5) & moon, tones[2])
    _put(image, (d >= r) & (d < r + 1.6), tones[2])
    return image


def _clouds(image):
    """Faixas de nuvem de base reta, acesas por cima pela lua."""
    rng = Rng(23)
    for cx, cy, r in ((180, 336, 40), (850, 300, 46), (270, 404, 30), (690, 396, 34), (330, 176, 20), (640, 214, 18)):
        balls = []
        for i in range(26):
            u = rng.uniform(-1, 1)
            size = r * (1 - 0.80 * abs(u) ** 1.3) * rng.uniform(0.42, 1.0) + 4
            balls.append((cx + u * r * 3.9, cy - rng.uniform(0.0, 0.55) * r * (1 - abs(u)), rng.uniform(-9, 9), size))
        top, light = foliage._volume((W, H), balls)
        solid = (top > -1e8) & (np.mgrid[0:H, 0:W][0] < cy + 3)
        y = np.mgrid[0:H, 0:W][0].astype(float)
        toward = np.clip(1 - np.abs(np.mgrid[0:H, 0:W][1] - MOON[0]) / 460.0, 0, 1)
        value = 0.7 + 1.9 * light + 1.5 * toward - 1.6 * np.clip((y - cy + r * 0.8) / (r * 0.9), 0, 1)
        colors = _dither(value, ["#321d5b", "#52338c", "#8f2f5f", "#c94d7d", "#f27057", "#f7b159"], 0.8)
        image[solid, :3] = colors[solid]


def _ridge(seed, base, height, cells):
    """Linha de serra: altura de cada coluna."""
    line = fbm((8, W), cells, seed, 4)[3]
    return base - (line - line.min()) / (np.ptp(line) + 1e-6) * height


def _towers(image, x, ground, shape, color, window):
    """Silhueta de um castelo, bloco a bloco, com janelas acesas."""
    for left, width, tall, top in shape:
        a, b = x + left, x + left + width
        rows = slice(max(0, ground - tall), ground + 40)
        image[rows, a:b, :3] = palette.rgb(color)
        if top == "teeth":
            for i in range(a, b, 6):
                image[ground - tall - 4 : ground - tall, i : i + 3, :3] = palette.rgb(color)
        elif top == "cone":
            half = width / 2 + 2
            for j in range(int(half * 2.2)):
                k = int(j / 2.2)
                image[ground - tall - int(half * 2.2) + j, int(a + width / 2 - k) : int(a + width / 2 + k) + 1, :3] = palette.rgb(color)
        for j in range(ground - tall + 8, ground - 4, 13):
            if width >= 9 and (j * 7 + left) % 3:
                image[j : j + 4, a + width // 2 - 1 : a + width // 2 + 1, :3] = palette.rgb(window)


def _far(image):
    """Serras, os castelos e a mata ao longe."""
    y = np.mgrid[0:H, 0:W][0]
    back = _ridge(31, 440, 104, 7)
    _put(image, y > back, "#52338c")
    lit = (y > back) & (y < back + 2.5)
    _put(image, lit, "#7c53bd")
    snow = (y > back) & (y < back + 13 + 7 * np.sin(np.arange(W) * 0.31) + 4 * np.sin(np.arange(W) * 0.83)) & (back < 384)
    _put(image, snow, "#aa83e2")
    keep = [(0, 16, 62, "teeth"), (16, 34, 40, "teeth"), (26, 12, 84, "cone"), (50, 16, 58, "teeth"), (-16, 16, 30, "teeth"), (66, 14, 28, "teeth")]
    spire = [(0, 12, 104, "cone"), (-9, 9, 52, "cone"), (12, 9, 66, "cone"), (-18, 9, 26, "teeth"), (21, 10, 34, "teeth")]
    _towers(image, 196, 384, keep, "#321d5b", "#ffcf52")
    _towers(image, 724, 372, spire, "#321d5b", "#ffcf52")
    front = _ridge(8, 446, 58, 9)
    _put(image, y > front, "#321d5b")
    _put(image, (y > front) & (y < front + 2), "#52338c")
    # Mata: fileiras de pinheiros, cada uma mais escura que a de trás.
    rng = Rng(3)
    for base, tall, color, edge in ((436, 34, "#1d2f70", "#2a53a8"), (452, 46, "#143c3b", "#1f5c40"), (478, 58, "#0e2632", "#143c3b")):
        _put(image, y > base, color)
        x = -10
        while x < W + 10:
            height = tall * rng.uniform(0.62, 1.1)
            for j in range(int(height)):
                k = j / height
                wide = 1 + (k * 0.62 + 0.38 * ((k * 4.0) % 1.0) * k) * height * 0.42
                row = int(base - height + j)
                a, b = int(x - wide), int(x + wide)
                image[row, max(0, a) : max(0, b), :3] = palette.rgb(color)
                if 0 <= a < W - 1:
                    image[row, a, :3] = palette.rgb(edge)
            x += tall * rng.uniform(0.22, 0.42)


def back():
    image = _sky()
    _clouds(image)
    _far(image)
    return image


def front():
    """O morro da frente, com as árvores. É transparente para cima dele."""
    height = 330
    image = fx.blank(W, height)
    y, x = np.mgrid[0:height, 0:W].astype(float)
    top = height - 74 - 16 * np.cos((x[0] - 480) / 960 * math.pi * 1.5) + 5 * np.sin(x[0] / 47.0) + 3 * np.sin(x[0] / 19.0 + 1)
    rng = Rng(12)
    ground = y > top
    a, b = blotches(41, 46)[:height, :W], blotches(17, 15)[:height, :W]
    glow = np.clip(1 - np.abs(x - 480) / 520.0, 0, 1)
    depth = np.clip((y - top) / 110.0, 0, 1)
    tone = 3.0 + (a > 0.62) * 0.7 - (a < 0.24) * 0.7 + (b > 0.86) * 0.6 + glow * 0.8 - depth * 1.7
    colors = np.array(palette.ramp("grass"), np.uint8)
    image[ground, :3] = colors[np.clip(tone.astype(int), 0, 5)][ground]
    image[ground, 3] = 255
    # Folhas de capim na crista, acesas pela lua, e tufos espalhados.
    for i in range(0, W, 2):
        tall = rng.uniform(4, 13) + 4 * math.sin(i / 23.0) ** 2
        lean = rng.uniform(-0.25, 0.45)
        shade = int(np.clip(3 + glow[0, i] * 1.7 + rng.uniform(-0.8, 0.9), 2, 5))
        for j in range(int(tall)):
            px, py = int(i + lean * j), int(top[min(W - 1, i)] - j + 3)
            if 0 <= px < W and 0 <= py < height:
                image[py, px] = (*palette.rgb(palette.RAMPS["grass"][min(6, shade + (j > tall - 4))]), 255)
    for _ in range(520):
        i, j = rng.randint(W), rng.randint(height)
        if j < top[i] + 8:
            continue
        near = (j - top[i]) / 100.0
        for blade in range(3):
            for k in range(int(4 + 5 * near)):
                px, py = int(i + blade * 2 + (blade - 1) * k * 0.4), j - k
                if 0 <= px < W and 0 <= py < height:
                    shade = int(np.clip(tone[j, i] + (1 if k > 2 else -1), 0, 6))
                    image[py, px] = (*palette.rgb(palette.RAMPS["grass"][shade]), 255)
    petals = [("#fffdf6", "#fbd45e"), ("#fbb4bd", "#fff4b8"), ("#aa83e2", "#fbd45e")]
    for _ in range(54):
        i, j = rng.randint(W - 8) + 4, rng.randint(height - 8)
        if j < top[i] + 14:
            continue
        petal, core = petals[rng.randint(3)]
        for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (0, -1), (0, 1), (-1, 0), (1, 0)):
            if j + dy < height:
                image[j + dy, i + dx] = (*palette.rgb(petal), 255)
        image[j, i] = (*palette.rgb(core), 255)
    _trees(image, top)
    return image


def _trees(image, top):
    """Carvalho grande à esquerda, moitas e pinheiros nas pontas."""

    def put(drawn, foot, x, down=0):
        at = (int(top[int(np.clip(x, 0, W - 1))]) + down - foot[1], int(x - foot[0]))
        _paste(image, drawn, *at)

    put(scenery.fir(21, height=134, width=88), scenery.TREE_FOOT, 214, 14)
    put(_big_oak(), (150, 300), 84, 46)
    put(scenery.fir(9, height=128, width=84), scenery.TREE_FOOT, 742, 12)
    put(scenery.oak(14, radius=50), scenery.TREE_FOOT, 838, 20)
    put(scenery.fir(33, height=136, width=90), scenery.TREE_FOOT, 928, 34)
    for x, seed, down in ((262, 4, 30), (690, 8, 26), (780, 5, 52), (30, 3, 66), (900, 6, 70)):
        bush = foliage.outline(foliage.crown((90, 60), foliage.cluster((45, 34), 30, 7, seed, 0.62), "grass", seed))
        put(bush, (45, 56), x, down)


def _big_oak():
    size, foot = (300, 324), (150, 300)
    from . import sdf

    trunk = sdf.render(scenery._trunk(lean=6, tall=120, thick=19), size, foot)
    leaves = foliage.crown(size, foliage.cluster((156, 112), 112, 13, 6, 0.86), "grass", 6, step=5.4)
    foliage.outline(leaves)
    return over(scenery._under(trunk, leaves, 16), leaves)


def _paste(image, drawn, top, left):
    h, w = drawn.shape[:2]
    y0, x0 = max(0, top), max(0, left)
    y1, x1 = min(image.shape[0], top + h), min(image.shape[1], left + w)
    part = drawn[y0 - top : y1 - top, x0 - left : x1 - left]
    solid = part[..., 3] > 0
    image[y0:y1, x0:x1][solid] = part[solid]


# Logotipo: cada letra é um traço grosso em volta de um esqueleto, numa grade
# de 0 a 1 na altura. As duas letras I são ossos.
LETTER = 90
STROKE = 25


def _segment(x, y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy)


def _arc(x, y, cx, cy, rx, ry, start, end, steps=26):
    best = np.full(x.shape, 1e9)
    points = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    for a, b in zip(points, points[1:]):
        here = (cx + rx * math.cos(a), cy + ry * math.sin(a), cx + rx * math.cos(b), cy + ry * math.sin(b))
        best = np.minimum(best, _segment(x, y, *here))
    return best


def _letter(char, x, y):
    """Quanto o ponto está para dentro da letra, com o canto em (0, 0)."""
    s, t = STROKE / 2, LETTER
    if char == "O":
        return s - _arc(x, y, 41, t / 2, 28, t / 2 - s, 0, 360, 40)
    if char == "G":
        d = _arc(x, y, 40, t / 2, 27, t / 2 - s, -42, -322)
        d = np.minimum(d, _segment(x, y, 44, 50, 66, 50))
        return s - np.minimum(d, _segment(x, y, 66, 50, 66, 66))
    if char == "R":
        d = _segment(x, y, s, s, s, t - s)
        d = np.minimum(d, _arc(x, y, 40, 30, 20, 30 - s, -90, 90))
        d = np.minimum(d, np.minimum(_segment(x, y, s, s, 40, s), _segment(x, y, s, 47.5, 40, 47.5)))
        return s - np.minimum(d, _segment(x, y, 40, 50, 61, t - s))
    if char == "N":
        d = np.minimum(_segment(x, y, s, s, s, t - s), _segment(x, y, 64, s, 64, t - s))
        return s - np.minimum(d, _segment(x, y, s, s + 2, 64, t - s - 2))
    # O osso: haste fina e duas bolas em cada ponta.
    d = 9.5 - _segment(x, y, 22, 14, 22, t - 14)
    for bx, by in ((11.5, 10), (32.5, 10), (11.5, t - 10), (32.5, t - 10)):
        d = np.maximum(d, 12.5 - np.hypot(x - bx, y - by))
    return d


WIDTHS = {"G": 81, "I": 46, "O": 84, "R": 76, "N": 79}


def logo():
    word = "GIORGINO"
    width, height = 660, 153
    y, x = np.mgrid[0:height, 0:width].astype(float)
    image = fx.blank(width, height)
    left = (width - sum(WIDTHS[c] + 3 for c in word)) / 2 + 1
    letters = []
    for i, char in enumerate(word):
        middle = left + WIDTHS[char] / 2
        u = (middle - width / 2) / (width / 2)
        # A palavra faz um arco leve, e cada letra acompanha a curva.
        rise, tilt = 16 * u * u, math.radians(7.0 * u)
        px, py = x - middle, y - (22 + rise + LETTER / 2)
        lx = px * math.cos(tilt) + py * math.sin(tilt) + WIDTHS[char] / 2 - 1
        ly = -px * math.sin(tilt) + py * math.cos(tilt) + LETTER / 2
        letters.append((char, _letter(char, lx, ly), ly))
        left += WIDTHS[char] + 3
    every = np.max([d for _, d, _ in letters], axis=0)
    # Corpo grosso para baixo, contorno, friso dourado e a face.
    body = every + 7
    for step in range(1, 13):
        body[step:] = np.maximum(body[step:], (every + 7)[:-step])
    _put(image, body > -2.5, palette.INK)
    deep = np.array(palette.ramp("purple"), np.uint8)
    side = np.clip(((y - 100) / 26).astype(int), 0, 2)
    image[body > 0, :3] = deep[2 - np.clip(side, 0, 1)][body > 0]
    rim = every + 5.2
    _put(image, every + 7 > 0, palette.INK)
    gold = np.array(palette.ramp("gold"), np.uint8)
    light = 0.62 + relief(np.clip(rim / 4.0, 0, 1) * 3.2, 0.20)
    image[rim > 0, :3] = gold[np.clip((light * 6).astype(int), 1, 5)][rim > 0]
    _put(image, every + 1.4 > 0, palette.INK)
    for char, d, ly in letters:
        inside = d > 0
        ramp = "bone" if char == "I" else "pink"
        tones = palette.RAMPS[ramp]
        lift = relief(np.clip(d / 6.0, 0, 1) * 5.0, 0.10)
        shine = 4.75 - 2.4 * ly / LETTER if char != "I" else 4.6 - 1.2 * ly / LETTER
        value = shine + lift * 3.2
        colors = _dither(value, tones, 0.75)
        image[inside, :3] = colors[inside]
        if char != "I":
            gloss = inside & (d > 4.0) & (d < 8.0) & (lift > -0.02) & (ly < LETTER * 0.36)
            _put(image, gloss, "#fffdf6")
    return image
