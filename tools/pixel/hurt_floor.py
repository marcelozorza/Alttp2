"""O chão que machuca (mechanics/hurt_floor.gd): o espinheiro rasteiro, nas ruínas, e a cama de
pregos, nos outros temas. Pedido de Marcelo em 2026-12-26, os dois desenhos aprovados por ele no
mesmo dia: "bem baixo, quase na altura do piso".

Cada trecho do mapa é um retângulo de casas "ж" e leva um desenho inteiro, do tamanho dele, com uma
margem em volta para a beira roída do espinheiro e a sombra da cama. O nome do desenho diz o tipo e
o tamanho (hurt_nails_4x3), e a semente sai do tamanho: dois trechos iguais têm o mesmo desenho.
patches() lê nos dados de cada dungeon os trechos que existem, e é por ela que tools/pixel/build
sabe o que desenhar.

Recusados por ele, não voltar: carrapicho ("não dá leitura"), prego de haste grossa e reta (parecia
vela ou garrafa), prego fino e junto (parecia textura), moldura clara em volta da tábua (parecia
quadro) e espinheiro todo vermelho e sem folha (parecia arame).
"""

import pathlib
import re

import numpy as np
from scipy import ndimage

from . import fx, ground, palette

T = 48
# A margem de cada desenho, em pixels de arte, em volta das casas. O jogo a lê em
# mechanics/hurt_floor.gd (MARGINS): mudou aqui, mudar lá.
MARGINS = {"nails": 9, "briar": 24}
HURT = "ж"
REPO = pathlib.Path(__file__).resolve().parents[2]
# O tema de cada dungeon, na ordem de progression/chapter_data.gd (SOURCES) e de
# world/dungeon_theme.gd (BY_CHAPTER). O que não está aqui é de pedra.
CHAPTER_THEMES = {
    "world/chapter_one/chapter_one_data.gd": "castle",
    "world/chapter_two/chapter_two_data.gd": "ice",
    "world/chapter_three/chapter_three_data.gd": "moss",
    "world/kennel/kennel_data.gd": "kennel",
    "world/windmill/windmill_data.gd": "windmill",
    "world/sky_tower/sky_tower_data.gd": "sky",
    "world/mine/mine_data.gd": "mine",
    "world/keep/keep_data.gd": "keep",
}
# Temas de floresta, com o espinheiro. Nos outros, a cama de pregos.
BRIAR_THEMES = ("moss",)
INK = np.array(palette.rgb(palette.INK), np.uint8)


def kind_of(theme):
    return "briar" if theme in BRIAR_THEMES else "nails"


def name_of(kind, cols, rows):
    return f"hurt_{kind}_{cols}x{rows}"


def _rects(cells):
    """Os grupos de casas vizinhas, cada um com o retângulo dele. Grupo que não enche o retângulo
    é erro: o conferidor (tools/check_chapter.py) também o acusa."""
    left = set(cells)
    found = []
    while left:
        first = min(left, key=lambda c: (c[1], c[0]))
        group, queue = {first}, [first]
        while queue:
            x, y = queue.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) in left and (nx, ny) not in group:
                    group.add((nx, ny))
                    queue.append((nx, ny))
        left -= group
        xs, ys = [c[0] for c in group], [c[1] for c in group]
        rect = (min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
        assert len(group) == rect[2] * rect[3], f"chão que machuca fora de retângulo em {first}"
        found.append(rect)
    return found


def _data_files():
    files = [REPO / path for path in CHAPTER_THEMES]
    files += sorted((REPO / "world").glob("*/*_data.gd")) + sorted((REPO / "tools" / "bench").glob("*_data.gd"))
    seen, out = set(), []
    for path in files:
        if path.exists() and path not in seen:
            seen.add(path)
            out.append(path)
    return out


def patches():
    """Os trechos de todos os mapas: (tipo, colunas, linhas), sem repetir."""
    found = set()
    for path in _data_files():
        text = path.read_text(encoding="utf-8")
        if HURT not in text:
            continue
        rows = re.findall(r'^\t"(.*)",$', re.search(r"const MAP := \[(.*?)\n\]", text, re.S).group(1), re.M)
        cells = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == HURT]
        rooms = [tuple(map(int, r)) for r in re.findall(r"Rect2i\((\d+), (\d+), (\d+), (\d+)\)", _const(text, "ROOMS"))]
        themes = {(int(x), int(y)): v for x, y, v in re.findall(r'Vector2i\((\d+), (\d+)\): "(\w+)"', _const(text, "ROOM_THEMES"))}
        default = CHAPTER_THEMES.get(str(path.relative_to(REPO)), "stone")
        for x, y, w, h in _rects(cells):
            # Sem ROOMS, cada sala é uma tela de 20 por 10 casas.
            theme = themes.get((x // 20 * 20, y // 10 * 10), default) if not rooms else default
            for rx, ry, rw, rh in rooms:
                if rx <= x < rx + rw and ry <= y < ry + rh:
                    theme = themes.get((rx, ry), default)
            found.add((kind_of(theme), w, h))
    return sorted(found)


def _const(text, name):
    match = re.search(r"const %s := [\[{](.*?)\n[\]}]" % name, text, re.S)
    return match.group(1) if match else ""


def draw(kind, cols, rows):
    seed = 3 + cols * 7 + rows * 13
    return (draw_briar if kind == "briar" else draw_nails)(cols, rows, seed)


def _tone(ramp, index, alpha=255):
    return (*palette.rgb(palette.RAMPS[ramp][index]), alpha)


# A cama de pregos. w a ponta, l o lado aceso, m o meio, d o lado da sombra, k o contorno, r a
# ferrugem do pé.
STRAIGHT = [
    "...w...",
    "...w...",
    "...w...",
    "..kwk..",
    "..kwmk.",
    "..kwmk.",
    ".kwlmk.",
    ".kwlmk.",
    ".kwlmk.",
    ".kllmdk",
    ".kllmdk",
    ".kllmdk",
    ".krrrrk",
    "..kkkk.",
]
BENT = ["..w....", "..w....", *STRAIGHT[2:]]


def draw_nails(cols, rows, seed=3, wood="brown", steel="steel", gap=(16, 12)):
    """Pranchas deitadas, com o topo claro e a fresta escura, e os pregos em fileiras
    desencontradas, uns poucos tortos."""
    rng = np.random.RandomState(seed)
    margin = MARGINS["nails"]
    w, h = cols * T, rows * T
    image = np.zeros((h + 2 * margin, w + 2 * margin, 4), np.uint8)
    for k, alpha in ((5, 40), (3, 80), (1, 130)):
        layer = np.zeros_like(image)
        layer[margin + 4 : margin + h + k, margin + 2 : margin + w + k] = (*INK, alpha)
        image = fx.over(image, layer)
    top, left = margin + 1, margin + 1
    board_h, board_w = h - 6, w - 2
    image[top - 1 : top + board_h + 5, left - 1 : left + board_w + 1] = (*INK, 255)
    image[top + board_h : top + board_h + 4, left : left + board_w] = _tone(wood, 1)
    light = _tone(wood, 3)
    y, row = 0, 0
    while y < board_h:
        n = min(24, board_h - y)
        x = 0 if row % 2 == 0 else -rng.randint(30, 90)
        while x < board_w:
            length = rng.randint(90, 170)
            a, b = max(x, 0), min(x + length, board_w)
            tone = 2 if rng.rand() < 0.55 else 1
            if b > a:
                plank = image[top + y : top + y + n, left + a : left + b]
                plank[:] = _tone(wood, tone)
                plank[0] = _tone(wood, 2)
                if y + n < board_h:
                    plank[-1] = (*INK, 255)
                plank[:, -1] = _tone(wood, 0)
                for _ in range((b - a) // 12):
                    yy, xx, grain = rng.randint(2, max(n - 2, 3)), rng.randint(0, b - a), rng.randint(5, 16)
                    plank[yy, xx : xx + grain] = _tone(wood, tone - 1 if rng.rand() < 0.7 else tone + 1)
            x += length
        y += n
        row += 1
    # A frente das pranchas, com o fim de cada uma.
    image[top + board_h, left : left + board_w] = _tone(wood, 3)
    image[top : top + board_h, left] = light
    image[top, left : left + board_w] = light
    for x in range(0, board_w, 48):
        image[top + board_h : top + board_h + 4, left + x] = _tone(wood, 0)
    colors = {"w": _tone(steel, 5), "l": _tone(steel, 4), "m": _tone(steel, 3), "d": _tone(steel, 2), "k": (*INK, 255), "r": _tone("orange", 2)}
    for j, y in enumerate(range(top + 16, top + board_h, gap[1])):
        for x in range(left + (7 if j % 2 == 0 else 7 + gap[0] // 2), left + board_w - 4, gap[0]):
            for s in range(0, 7):
                for t in (0, 1):
                    px, py = x + 3 + s, y - 1 + s // 3 + t
                    if px < left + board_w and py < top + board_h:
                        image[py, px] = _tone(wood, 0)
            shape, flip = (STRAIGHT, False) if rng.rand() > 0.16 else (BENT, rng.rand() < 0.5)
            for r, line in enumerate(shape):
                for q, ch in enumerate(line):
                    if ch != ".":
                        image[y - len(shape) + 1 + r, x + (1 if flip and r < 2 else q - 3)] = colors[ch]
    return image


# O espinheiro. Cada ramo é um tubo que sai do chão, faz um arco baixo e volta. Uma esfera corre
# por ele e guarda, em cada ponto, a mais perto de quem olha, e com isso os ramos se cruzam por cima
# e por baixo uns dos outros sozinhos.
RISE = 0.80
LIGHT = np.array([-0.52, -0.66, 0.54])
LIGHT /= np.linalg.norm(LIGHT)


def _ramp(names):
    return np.array([palette.rgb(palette.RAMPS[n][i]) for n, i in names], np.uint8)


# O que está no chão fica perto do tom do chão. Marcelo, jogando em 2027-01-02, viu o espinheiro
# "saltando muito", como se fosse alto: na linguagem do jogo, o mais claro parece mais perto da
# câmera, que olha de cima. Por isso o ramo mais aceso tem o tom do piso das ruínas, o espinho só
# passa dele o que basta para se ler, o folhiço é o piso na sombra, e nem o contorno nem a linha do
# cruzamento levam a tinta, que é de quem se levanta do chão.
STEM = _ramp([("wine", 0), ("wine", 0), ("wine", 1), ("wine", 2), ("keep_wall", 3), ("clay", 2)])
OLD = _ramp([("brown", 0), ("brown", 1), ("clay", 1), ("clay", 1), ("clay", 2), ("clay", 3)])
THORN = _ramp([("bone", 0), ("moss_slab", 2), ("moss_slab", 3), ("moss_slab", 4), ("moss_slab", 5)])
LEAF = _ramp([("sump", 0), ("moss_wall", 0), ("moss_wall", 1), ("moss_wall", 2), ("moss_wall", 3)])
SOIL = _ramp([("moss_wall", 0), ("moss_slab", 0), ("moss_floor", 0), ("moss_wall", 1), ("moss_slab", 1)])
CROSSING, OUTLINE = _ramp([("sump", 0), ("moss_floor", 0)])
STEM_, THORN_, LEAF_ = 1, 2, 3


class _Canvas:
    def __init__(self, h, w):
        self.near = np.full((h, w), -1e9)
        self.height = np.zeros((h, w))
        self.light = np.zeros((h, w))
        self.what = np.zeros((h, w), np.uint8)
        self.owner = np.zeros((h, w), np.int32)

    def ball(self, x, y, z, r, what, owner, bright=0.0):
        """Uma esfera de raio r com o meio em (x, y) no chão e z de altura."""
        sy = y - z * RISE
        h, w = self.what.shape
        x0, x1 = max(int(np.floor(x - r)), 0), min(int(np.ceil(x + r)) + 1, w)
        y0, y1 = max(int(np.floor(sy - r)), 0), min(int(np.ceil(sy + r)) + 1, h)
        if x0 >= x1 or y0 >= y1:
            return
        gy, gx = np.mgrid[y0:y1, x0:x1]
        dx, dy = (gx + 0.5 - x) / r, (gy + 0.5 - sy) / r
        d2 = dx * dx + dy * dy
        dz = np.sqrt(np.clip(1.0 - d2, 0, 1))
        near = y * 0.45 + z * 0.9 + dz * r
        s = np.s_[y0:y1, x0:x1]
        wins = (d2 <= 1.0) & (near > self.near[s])
        shade = dx * LIGHT[0] + dy * LIGHT[1] + dz * LIGHT[2]
        self.near[s] = np.where(wins, near, self.near[s])
        self.height[s] = np.where(wins, z, self.height[s])
        self.light[s] = np.where(wins, shade + bright, self.light[s])
        self.what[s] = np.where(wins, what, self.what[s])
        self.owner[s] = np.where(wins, owner, self.owner[s])


def _curve(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t**3 * p3


def _stem(canvas, rng, points, height, radius, owner, tip=False, step=8.5, size=5.5, bright=0.0):
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    total = along[-1]
    n = int(total * 3)
    s = np.linspace(0, total, n)
    x, y = np.interp(s, along, points[:, 0]), np.interp(s, along, points[:, 1])
    u = s / total
    z = height * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8
    r = np.full(n, radius)
    if tip:
        z = height * np.clip(u * 2.2, 0, 1) ** 0.7 * (1 - 0.35 * u)
        r = radius * np.clip(1.15 - u, 0.25, 1)
    for i in range(n):
        canvas.ball(x[i], y[i], z[i] + 0.6, r[i], STEM_, owner, bright)
    side, at = rng.choice([-1, 1]), step * rng.uniform(0.4, 0.9)
    while at < total - 3:
        i = int(at / total * (n - 1))
        j, k = min(i + 3, n - 1), max(i - 3, 0)
        tangent = np.array([x[j] - x[k], y[j] - y[k]])
        tangent /= max(np.hypot(*tangent), 1e-6)
        out = np.array([-tangent[1], tangent[0]]) * side
        up = rng.uniform(0.2, 0.6)
        d = np.array([*(out * (1 - up * 0.5) + tangent * 0.35), up])
        d /= np.linalg.norm(d)
        length = size * rng.uniform(0.85, 1.15)
        for q in np.linspace(0, 1, 16):
            reach = radius * 0.6 + length * q
            canvas.ball(x[i] + d[0] * reach, y[i] + d[1] * reach, z[i] + 0.6 + d[2] * reach, max(1.55 * (1 - q) ** 0.8, 0.56), THORN_, owner * 100 + int(at), 0.15 * q)
        at += step * rng.uniform(0.8, 1.2)
        side = -side


def _leaf(canvas, x, y, z, angle, size, width, owner, bright):
    """Uma folha pontuda, com nervura e um lado aceso, a partir do cabo em (x, y)."""
    d = np.array([np.cos(angle), np.sin(angle) * 0.9])
    d /= np.hypot(*d)
    n = np.array([-d[1], d[0]])
    sy = y - z * RISE
    reach = int(size) + 2
    h, w = canvas.what.shape
    for py in range(max(int(sy) - reach, 0), min(int(sy) + reach + 1, h)):
        for px in range(max(int(x) - reach, 0), min(int(x) + reach + 1, w)):
            q = np.array([px + 0.5 - x, py + 0.5 - sy])
            u, v = q @ d / size, q @ n
            if not 0 <= u <= 1:
                continue
            half = width * np.sin(np.pi * u**0.72) + 0.25
            if abs(v) > half + 0.9:
                continue
            near = (y + q[1]) * 0.45 + (z + 3) * 0.9
            if near <= canvas.near[py, px]:
                continue
            canvas.near[py, px], canvas.height[py, px], canvas.owner[py, px] = near, z, owner
            canvas.what[py, px] = LEAF_
            if abs(v) > half:
                shade = -9.0
            elif abs(v) < 0.55 and 0.06 < u < 0.86:
                shade = 0.9
            else:
                shade = 0.5 if (v * n) @ LIGHT[:2] > 0 else 0.15
            canvas.light[py, px] = shade + (bright if shade > -1 else 0)


def _three_leaves(canvas, rng, x, y, z, owner, bright):
    angle = rng.uniform(0, 2 * np.pi)
    for turn, size, width in ((-0.95, 8.5, 2.5), (0.95, 8.5, 2.5), (0, 11, 3.1)):
        _leaf(canvas, x, y, z, angle + turn, size, width, owner, bright)


def draw_briar(cols, rows, seed=1, leaves=0.5, old=0.3):
    rng = np.random.RandomState(seed)
    margin = MARGINS["briar"]
    w, h = cols * T, rows * T
    big_w, big_h = w + 2 * margin, h + 2 * margin
    inside = np.zeros((big_h, big_w), bool)
    inside[margin : margin + h, margin : margin + w] = True
    # A forma da moita: as casas, com a beira roída.
    inside = ndimage.gaussian_filter(inside.astype(float), 9) > 0.46
    dist = ndimage.distance_transform_edt(inside) - ndimage.distance_transform_edt(~inside)
    noise = ndimage.gaussian_filter(rng.rand(big_h, big_w), 5)
    noise = (noise - noise.mean()) / noise.std()
    bush = dist + noise * 2.6 > 3.0
    canvas = _Canvas(big_h, big_w)
    owner = 1
    leaf_spots = []

    def spread(spacing, edge):
        """Pontos espalhados por igual para o meio de cada ramo."""
        out = []
        for _ in range(6000):
            p = np.array([rng.uniform(margin, margin + w), rng.uniform(margin, margin + h)])
            if dist[int(p[1]), int(p[0])] < edge:
                continue
            if all(np.hypot(*(p - q)) > spacing for q in out):
                out.append(p)
        return out

    # Duas camadas, de baixo para cima.
    for spacing, height, radius, length, bright in ((21, 2.4, 1.9, 58, -0.34), (25, 6.0, 2.3, 66, -0.02)):
        for p in spread(spacing, 9):
            for _ in range(12):
                a = rng.uniform(0, np.pi)
                size = length * rng.uniform(0.75, 1.2)
                d = np.array([np.cos(a), np.sin(a) * 0.8])
                bend = np.array([-d[1], d[0]]) * rng.uniform(0.25, 0.75) * rng.choice([-1, 1]) * size
                p0, p3 = p - d * size / 2, p + d * size / 2
                points = _curve(p0, p0 + d * size * 0.2 + bend, p3 - d * size * 0.2 + bend, p3, 60) - bend * 0.55
                fits = all(dist[int(np.clip(b, 0, big_h - 1)), int(np.clip(a_, 0, big_w - 1))] > 4.0 for a_, b in points[::6])
                if fits:
                    break
            else:
                continue
            _stem(canvas, rng, points, height * rng.uniform(0.8, 1.2), radius, owner, bright=bright)
            if height < 5 and rng.rand() < leaves:
                i = rng.randint(14, 46)
                leaf_spots.append((points[i][0], points[i][1], height * rng.uniform(1.6, 2.6), 90000 + owner))
            owner += 1
    for x, y, z, whose in leaf_spots:
        _three_leaves(canvas, rng, x, y, z, whose, rng.uniform(-0.1, 0.15))
    # Brotos que saem da beira.
    rim = np.argwhere(np.abs(dist - 7) < 1)
    rng.shuffle(rim)
    used = []
    gy, gx = np.gradient(ndimage.gaussian_filter(dist, 3))
    for by, bx in rim:
        p = np.array([bx, by], float)
        if any(np.hypot(*(p - q)) < 40 for q in used):
            continue
        g = -np.array([gx[by, bx], gy[by, bx]])
        g /= max(np.hypot(*g), 1e-6)
        n = np.array([-g[1], g[0]]) * rng.choice([-1, 1])
        size = rng.uniform(13, 20)
        points = _curve(p, p + g * size * 0.5, p + g * size * 0.8 + n * size * 0.3, p + g * size * 0.75 + n * size * 0.95, 30)
        _stem(canvas, rng, points, 3.6, 1.9, owner, tip=True, step=6.5, size=4.5)
        used.append(p)
        owner += 1
    # A sombra de cada ramo no que está embaixo dele.
    shadow = np.zeros((big_h, big_w), bool)
    top = np.where(canvas.what > 0, canvas.height, 0.0)
    for k in range(1, 9):
        dx, dy = int(round(k * 0.55)), int(round(k * 0.75))
        below = np.zeros_like(top)
        below[dy:, dx:] = top[: big_h - dy, : big_w - dx]
        shadow |= below > top + k * 0.8 + 1.0
    image = np.zeros((big_h, big_w, 4), np.uint8)
    # O chão da moita: folhiço escuro.
    grain = ndimage.gaussian_filter(rng.rand(big_h, big_w), 1.4)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    index = ground.despeckle(np.clip((grain * 5.4 - 0.7).astype(int), 0, 4))
    index = np.where(shadow, np.maximum(index - 2, 0), index)
    image[bush, :3] = SOIL[index][bush]
    image[bush, 3] = 255
    # O contato com o piso em volta.
    for k, alpha in ((3, 60), (1, 110)):
        around = ndimage.binary_dilation(bush, iterations=k) & ~bush & (image[..., 3] == 0)
        image[around] = (*INK, alpha)
    image[shadow & ~bush & (canvas.what == 0)] = (*INK, 120)
    aged = np.isin(canvas.owner, [k for k in range(1, owner) if rng.rand() < old])
    stems, leafs, thorns = canvas.what == STEM_, canvas.what == LEAF_, canvas.what == THORN_
    for mask, what, colors, cuts in (
        (stems & ~aged, STEM_, STEM, (-0.32, 0.02, 0.34, 0.66, 0.9)),
        (stems & aged, STEM_, OLD, (-0.32, 0.02, 0.34, 0.66, 0.9)),
        (leafs, LEAF_, LEAF, (-2, 0.05, 0.42, 0.7)),
        (thorns, THORN_, THORN, (-0.25, 0.05, 0.35, 0.65)),
    ):
        i = np.digitize(canvas.light, cuts)
        i = np.where(shadow, np.maximum(i - (2 if what != THORN_ else 1), 0), i)
        image[mask, :3] = colors[np.clip(i, 0, len(colors) - 1)][mask]
        image[mask, 3] = 255
    # Uma linha escura onde um ramo passa por cima de outro, e a beira dos que saem da moita.
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        near = np.roll(canvas.near, (dy, dx), (0, 1))
        what = np.roll(canvas.what, (dy, dx), (0, 1))
        whose = np.roll(canvas.owner, (dy, dx), (0, 1))
        over_leaf = (what == STEM_) & (near > canvas.near + 2.6) & (canvas.what != STEM_) & (canvas.what != THORN_)
        over_stem = (what == STEM_) & (canvas.what == STEM_) & (whose != canvas.owner) & (near > canvas.near + 1.2)
        image[(over_leaf | over_stem) & (image[..., 3] > 0), :3] = CROSSING
        image[(what > 0) & (image[..., 3] < 255)] = (*OUTLINE, 255)
    return image
