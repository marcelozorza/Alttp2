"""Chão do mundo de chegada, pintado inteiro numa imagem só.

Cada casa do mapa vira uma mancha de contorno orgânico, e cada ponto guarda
uma rampa da paleta e um tom. As sombras descem o tom em vez de cobrir a cor,
e por isso toda sombra continua dentro da paleta.

Onde há água, a transparência da imagem leva a profundidade para o shader
(world/overworld/ground.gdshader), que anima a superfície: 1 a 127 são água
(um quarto da distância da margem, vezes 4, mais o quanto escurecer), e 140 a
199, a cascata e o poço dela (_waterfall).
"""

import numpy as np
from scipy import ndimage

from .. import palette
from ..ground import Rng, edge_distance, fbm, noise, slabs, voronoi
from . import layout as L
from . import scenery

T = L.T
SHAPE = (L.HEIGHT * T, L.WIDTH * T)
NAMES = list(palette.RAMPS)
WATER_DEPTHS = 31


def grown(cells, seed, soft=13.0, amount=0.26, fine=0.10):
    """Mancha orgânica a partir das casas marcadas."""
    big = np.kron(cells.astype(np.float32), np.ones((T, T), np.float32))
    big = ndimage.gaussian_filter(big, soft, mode="nearest")
    big += (fbm(SHAPE, (26, 40), seed, 3) - 0.5) * amount
    big += (noise(SHAPE, (208, 320), seed + 3) - 0.5) * fine
    return big > 0.5


def blotches(seed, size, octaves=2):
    """Ruído de manchas redondas de uns size pixels, com valores de 0 a 1
    espalhados por igual: 0,3 é a mancha que cobre 30% do chão."""
    rng = Rng(seed)
    total = np.zeros(SHAPE, np.float32)
    for i in range(octaves):
        cut = max(1, int(size / 2**i / 6))
        small = rng.rand(SHAPE[0] // cut + 2, SHAPE[1] // cut + 2).astype(np.float32)
        small = ndimage.gaussian_filter(small, size / 2**i / cut / 2.0, mode="wrap")
        small = (small - small.mean()) / small.std() / 2.0**i
        total += ndimage.zoom(small, cut, order=1)[: SHAPE[0], : SHAPE[1]]
    order = np.sort(total[::4, ::4].ravel())
    return np.searchsorted(order, total).astype(np.float32) / len(order)


# Uma mancha solta menor que isto, em pixels, é um respingo.
SPECK = 400


def ellipses(spots, seed, amount=0.5):
    """Mancha orgânica a partir de elipses em casas, sem furos nem respingos."""
    y, x = np.mgrid[0 : SHAPE[0], 0 : SHAPE[1]] / float(T)
    best = np.full(SHAPE, 9.0)
    for cx, cy, rx, ry in spots:
        best = np.minimum(best, np.hypot((x - cx) / rx, (y - cy) / ry))
    best += (fbm(SHAPE, (26, 40), seed, 3) - 0.5) * amount
    whole = ndimage.binary_fill_holes(best < 1.0)
    parts, count = ndimage.label(whole)
    sizes = ndimage.sum_labels(whole, parts, range(count + 1))
    return whole & (sizes > SPECK)[parts]


def move(mask, dy, dx=0):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(0, dy) : h + min(0, dy), max(0, dx) : w + min(0, dx)] = mask[
        max(0, -dy) : h + min(0, -dy), max(0, -dx) : w + min(0, -dx)
    ]
    return out


def ragged(seed, low, high, width=2):
    """Altura sorteada por coluna, para bordas de capim."""
    columns = Rng(seed).randint(low, high + 1, SHAPE[1] // width + 1)
    return np.repeat(columns, width)[: SHAPE[1]]


class Terrain:
    def __init__(self):
        self.ramp = np.zeros(SHAPE, np.int16)
        self.tone = np.zeros(SHAPE, np.int16)
        self.alpha = np.full(SHAPE, 255, np.uint8)

    def fill(self, mask, ramp, tone):
        self.ramp[mask] = NAMES.index(ramp)
        self.tone[mask] = tone[mask] if isinstance(tone, np.ndarray) else tone

    def shade(self, mask, by=1):
        """Escurece por tons, sem descer do primeiro."""
        self.tone[mask] = np.maximum(self.tone[mask] - by, 0)

    def light(self, mask, by=1):
        tops = np.array([len(palette.RAMPS[n]) - 1 for n in NAMES])
        self.tone[mask] = np.minimum(self.tone[mask] + by, tops[self.ramp[mask]])

    def dot(self, y, x, rows, ramps):
        """Carimbo com o pé em (y, x). ramps dá rampa e tom de cada letra."""
        top, left = y - len(rows) + 1, x - len(rows[0]) // 2
        for a, row in enumerate(rows):
            for b, char in enumerate(row):
                if char in " .":
                    continue
                py, px = top + a, left + b
                if 0 <= py < SHAPE[0] and 0 <= px < SHAPE[1]:
                    name, tone = ramps[char]
                    if name is None:
                        self.tone[py, px] = max(0, self.tone[py, px] + tone)
                    else:
                        self.ramp[py, px] = NAMES.index(name)
                        self.tone[py, px] = tone

    def stamp(self, image, top, left, ramps):
        """Carimba um desenho pronto, pintado só com as rampas dadas, e devolve
        onde ele ficou."""
        known = {rgb: (NAMES.index(name), tone) for name in ramps for tone, rgb in enumerate(palette.ramp(name))}
        known[palette.rgb(palette.INK)] = (NAMES.index(ramps[0]), 0)
        mask = np.zeros(SHAPE, bool)
        for y, x in np.argwhere(image[..., 3]):
            at = top + y, left + x
            self.ramp[at], self.tone[at] = known[tuple(int(v) for v in image[y, x, :3])]
            mask[at] = True
        self.alpha[mask] = 255
        return mask

    def image(self):
        steps = max(len(r) for r in palette.RAMPS.values())
        table = np.zeros((len(NAMES), steps, 3), np.uint8)
        for i, name in enumerate(NAMES):
            colors = palette.ramp(name)
            for j in range(steps):
                table[i, j] = colors[min(j, len(colors) - 1)]
        out = np.zeros(SHAPE + (4,), np.uint8)
        out[..., :3] = table[self.ramp, np.clip(self.tone, 0, steps - 1)]
        out[..., 3] = self.alpha
        return out


BLADES = [
    ["a..a", ".aa.", ".bb."],
    ["..a", "a.a", "aba", ".b."],
    ["a...a", ".a.a.", ".aba.", "..b.."],
    ["a.", "ab", ".b"],
    [".a.", "aab", ".b."],
]
FLOWERS = [
    [".w.", "wyw", ".w.", ".g."],
    ["w.w", ".y.", "w.w", ".g."],
    ["ww", "ww", "g."],
]
PEBBLES = [
    [".ll.", "lmmd", ".dd."],
    ["ll", "md"],
    [".lll.", "lmmmd", "mmmdd", ".ddd."],
    ["lm", "dd"],
]


def _grass(t, land):
    """Relva: manchas claras e escuras de borda recortada, tufos e flores."""
    drift = blotches(11, 74, 3)
    comb = ragged(5, 0, 7, 2)
    rows = np.clip(np.arange(SHAPE[0])[:, None] + comb[None, :], 0, SHAPE[0] - 1)
    drift = drift[rows, np.arange(SHAPE[1])[None, :]]
    tone = np.full(SHAPE, 4, np.int16)
    tone[drift < 0.34] = 3
    t.fill(land, "grass", tone)
    rng = Rng(17)
    for _ in range(L.WIDTH * L.HEIGHT * 15):
        y, x = rng.randint(4, SHAPE[0] - 2), rng.randint(4, SHAPE[1] - 4)
        if not land[y, x]:
            continue
        rows = BLADES[rng.randint(len(BLADES))]
        up = 1 if rng.rand() < 0.72 else -1
        t.dot(y, x, rows, {"a": (None, up), "b": (None, -1)})


def _flowers(t, allowed):
    rng = Rng(29)
    beds = blotches(71, 90, 2)
    kinds = [
        {"w": ("bone", 5), "y": ("gold", 3), "g": ("grass", 2)},
        {"w": ("gold", 4), "y": ("gold", 2), "g": ("grass", 2)},
        {"w": ("pink", 4), "y": ("gold", 4), "g": ("grass", 2)},
        {"w": ("blue", 5), "y": ("bone", 5), "g": ("grass", 2)},
    ]
    kind_map = noise(SHAPE, (6, 9), 91)
    for _ in range(5200):
        y, x = rng.randint(8, SHAPE[0] - 4), rng.randint(6, SHAPE[1] - 6)
        if beds[y, x] < 0.74 or not allowed[y, x] or not allowed[y, x - 4] or not allowed[y, x + 4]:
            continue
        kind = kinds[int(kind_map[y, x] * 3.99)]
        t.shade(_disc(y + 1, x, 3, 2), 1)
        t.dot(y, x, FLOWERS[rng.randint(len(FLOWERS))], kind)


def _disc(y, x, rx, ry):
    """Fatia de linhas e colunas de uma elipse, como índice."""
    top, left = max(0, int(y - ry)), max(0, int(x - rx))
    bottom, right = min(SHAPE[0], int(y + ry) + 1), min(SHAPE[1], int(x + rx) + 1)
    j, i = np.mgrid[top : max(top, bottom), left : max(left, right)]
    inside = ((i - x) / max(rx, 0.5)) ** 2 + ((j - y) / max(ry, 0.5)) ** 2 <= 1.0
    return j[inside], i[inside]


def _pebbles(t, mask, count, seed, ramp, top=5):
    rng = Rng(seed)
    ys, xs = np.nonzero(mask)
    for k in rng.randint(0, len(ys), count):
        colors = {"l": (ramp, top), "m": (ramp, top - 1), "d": (ramp, top - 3)}
        t.dot(ys[k], xs[k], PEBBLES[rng.randint(len(PEBBLES))], colors)


def _path(t, path, snow):
    """Terra batida, com a beira do capim caindo sobre ela."""
    drift = blotches(41, 40, 3)
    tone = np.full(SHAPE, 4, np.int16)
    tone[drift < 0.16] = 3
    tone[drift > 0.74] = 5
    t.fill(path, "dirt", tone)
    streak = noise(SHAPE, (312, 120), 47) > 0.80
    t.shade(path & streak & (drift > 0.16), 1)
    iced = path & snow
    t.fill(iced, "ice_floor", np.where(drift > 0.5, 5, 4))
    away = ndimage.distance_transform_edt(path)
    t.shade(path & (away < 3), 1)
    t.shade(path & (away < 1.5), 1)
    # O capim é mais alto que a terra: a beira de cima faz sombra.
    lip = ragged(43, 3, 8)
    above = np.zeros(SHAPE, bool)
    for step in range(1, 9):
        above |= ~move(path, step) & path & (step <= lip)[None, :]
    t.shade(above, 1)
    _pebbles(t, path & (away > 6) & ~iced, 430, 53, "dirt", 6)


def _tufts_on_edge(t, soft, ground, seed, ramp="grass", tone=4):
    """Folhas da relva por cima da borda de outro chão."""
    rng = Rng(seed)
    rim = soft & (ndimage.distance_transform_edt(soft) < 2.5) & ndimage.binary_dilation(ground, iterations=3)
    ys, xs = np.nonzero(rim)
    if not len(ys):
        return
    for k in rng.randint(0, len(ys), len(ys) // 9):
        rows = BLADES[rng.randint(len(BLADES))]
        t.dot(ys[k] + 2, xs[k], rows, {"a": (ramp, tone + rng.randint(0, 2)), "b": (ramp, tone - 2)})


def _snow(t, snow):
    drift = blotches(83, 46, 3)
    comb = drift + 0.10 * np.sin(np.arange(SHAPE[0])[:, None] * 0.45 + drift * 22)
    tone = np.full(SHAPE, 5, np.int16)
    tone[comb < 0.36] = 4
    t.fill(snow, "ice", tone)
    # Borda grossa: luz em cima, azul embaixo e sombra na relva.
    t.fill(snow & ~move(snow, -3), "ice", 3)
    t.fill(snow & ~move(snow, -1), "ice", 2)
    t.shade(~snow & (move(snow, 3) | move(snow, 2, 2)), 1)
    rng = Rng(89)
    ys, xs = np.nonzero(snow)
    for k in rng.randint(0, len(ys), 240):
        t.dot(ys[k], xs[k], ["aa.a"] if rng.rand() < 0.5 else ["a.", ".a"], {"a": ("ice", 3)})


def _plates(t, mask, ramp, seed, chance=0.62, unit=24, low=3):
    """Lajes gastas, com relva nas juntas e lajes faltando."""
    labels = slabs((SHAPE[0] // 96 * 96, SHAPE[1] // 96 * 96), seed, unit, 0.35)
    rng = Rng(seed + 1)
    keep = rng.rand(labels.max() + 1) < chance
    shift = rng.randint(0, 3, labels.max() + 1)
    away = edge_distance(labels, 4)
    whole = np.zeros(SHAPE, bool)
    h, w = labels.shape
    # Só a laje inteira: a que passa da mancha fica de fora.
    crossing = np.unique(labels[~mask[:h, :w]])
    keep[crossing] = False
    whole[:h, :w] = keep[labels] & (away >= 1)
    tone = np.zeros(SHAPE, np.int16)
    tone[:h, :w] = low + shift[labels]
    tone[blotches(seed + 2, 16) < 0.2] -= 1
    t.fill(whole, ramp, tone)
    t.light(whole & (~move(whole, 1) | ~move(whole, 0, 1)), 1)
    t.shade(whole & (~move(whole, -1) | ~move(whole, 0, -1)), 2)
    t.shade(~whole & mask & (move(whole, 2) | move(whole, 1, 1)), 1)


def _water(t, water):
    """Barranco de terra na margem de cima, praia na de baixo e o fundo."""
    away = ndimage.distance_transform_edt(water)
    depth = np.clip(away / 4.0, 0, WATER_DEPTHS - 1).astype(np.int16)
    base = np.select([away < 5, away < 14, away < 34], [4, 3, 3], 2)
    t.fill(water, "water", base.astype(np.int16))
    t.alpha[water] = 1 + depth[water] * 4
    wobble = ragged(61, 0, 3, 3)
    bank = np.zeros(SHAPE, np.int16)
    for step in range(1, 19):
        reach = water & ~move(water, step) & (bank == 0)
        bank[reach & (step <= 13 + wobble)[None, :]] = step
    face = bank > 0
    stone = noise(SHAPE, (156, 160), 67)
    tone = np.select([bank <= 2, bank <= 6, bank <= 10], [5, 4, 3], 2) - (stone < 0.36)
    t.fill(face, "mine_wall", tone.astype(np.int16))
    t.alpha[face] = 255
    wet = water & ~face
    # Sombra do barranco e da relva sobre a água.
    under = wet & (move(face, 5) | move(face, 3) | move(face, 1))
    t.alpha[under] += 2
    t.shade(under, 1)
    shore = ~water & (ndimage.distance_transform_edt(~water) < 4) & ~move(water, -4)
    t.shade(~water & move(water, -2) & ~shore, 1)
    beach = ~water & (ndimage.distance_transform_edt(~water) < 5) & (move(water, 5) | move(water, 3, 3) | move(water, 3, -3))
    t.fill(beach, "dirt", 3)
    t.fill(beach & (move(water, 1) | move(water, 1, 1) | move(water, 1, -1)), "dirt", 1)
    return wet


def _cliff(t):
    """Paredão do barranco: rocha em blocos e um degrau no meio."""
    top = L.CLIFF_ROW * T
    roll = noise((8, SHAPE[1]), (1, 34), 101)[0]
    bumps = noise((8, SHAPE[1]), (1, 120), 103)[0]
    head = (top - 6 + roll * 12 + bumps * 4).astype(int)
    foot = (top + 2 * T - 10 + noise((8, SHAPE[1]), (1, 26), 107)[0] * 14 + bumps * 4).astype(int)
    step = (head + 42 + noise((8, SHAPE[1]), (1, 19), 109)[0] * 16).astype(int)
    y = np.arange(SHAPE[0])[:, None]
    face = (y >= head) & (y < foot)
    labels, seam = voronoi((192, 384), 170, 113, 0.62)
    rng = Rng(127)
    tilt = rng.uniform(-1, 1, (labels.max() + 1, 2))
    jy, jx = np.nonzero(face)
    ly, lx = jy % 192, jx % 384
    piece = labels[ly, lx]
    crack = seam[ly, lx]
    drop = (jy - head[jx]) / np.maximum(1, foot[jx] - head[jx])
    level = 0.62 + 0.12 * tilt[piece, 0] - 0.24 * drop
    level += np.where(crack > 5, 0.0, 0.07) * np.sign(tilt[piece, 1])
    level = np.where(crack < 1.6, level - 0.20, level)
    ledge = jy - step[jx]
    level = np.where((ledge >= 0) & (ledge < 4), 0.80, level)
    level = np.where((ledge >= 4) & (ledge < 11), level - 0.16, level)
    level = np.where(jy >= foot[jx] - 5, level - 0.14, level)
    t.ramp[jy, jx] = NAMES.index("mine_wall")
    t.tone[jy, jx] = np.clip(level * 7, 0, 6).astype(np.int16)
    # Relva no degrau. A do alto entra depois da cascata.
    moss = ragged(137, -7, 8)
    low = (y >= step) & (y < step + moss)
    t.fill(low, "grass", 3)
    t.fill(low & (y < step + 2), "grass", 4)
    # Pé do paredão: sombra na relva e pedras soltas.
    below = (y >= foot) & (y < foot + 9 + ragged(139, 0, 5, 3))
    t.shade(below, 1)
    t.shade((y >= foot) & (y < foot + 4), 1)
    ring = (y >= foot - 2) & (y < foot + 7)
    _pebbles(t, ring & np.ones(SHAPE, bool), 150, 149, "mine_wall", 5)
    _tufts_on_edge(t, y >= foot, face, 151, tone=3)
    return face, head


def _brow(t, head):
    """A relva que cai do alto do paredão, por cima da rocha e da cascata."""
    y = np.arange(SHAPE[0])[:, None]
    fringe = ragged(131, 5, 17)
    hang = (y >= head - 5) & (y < head + fringe)
    t.fill(hang, "grass", np.where(y < head + 1, 5, 4).astype(np.int16) * np.ones(SHAPE, np.int16))
    t.shade(hang & (y >= head + fringe - 3), 2)
    t.shade((y >= head + fringe) & (y < head + fringe + 5), 2)


def _stairs(t):
    x0, x1 = L.STAIR[0] * T, L.STAIR[1] * T
    y0, y1 = L.CLIFF_ROW * T - 6, (L.CLIFF_ROW + 2) * T + 6
    count = 9
    rise = (y1 - y0) / count
    for i in range(count):
        a, b = int(y0 + i * rise), int(y0 + (i + 1) * rise)
        t.tone[a:b, x0:x1] = 5
        t.ramp[a:b, x0:x1] = NAMES.index("stone_floor")
        t.tone[a, x0:x1] = 6
        t.tone[b - 5 : b, x0:x1] = 3
        t.tone[b - 1, x0:x1] = 1
        rng = Rng(200 + i)
        for _ in range(3):
            c = rng.randint(x0 + 6, x1 - 6)
            t.tone[a : b - 1, c] = 2
            t.tone[a + 1 : b - 5, c + 1] = 6
    # Guardas de pedra dos dois lados.
    for left, inner in ((x0 - 9, 1), (x1 - 3, -1)):
        t.ramp[y0 - 6 : y1, left : left + 12] = NAMES.index("stone_wall")
        t.tone[y0 - 6 : y1, left : left + 12] = 4
        t.tone[y0 - 6 : y1, left : left + 2] = 6
        t.tone[y0 - 6 : y1, left + 9 : left + 12] = 2
        t.tone[y0 - 6 : y1, [left - 1, left + 12]] = 0
        for y in range(y0 + 8, y1, 24):
            t.tone[y, left : left + 12] = 1
            t.tone[y + 1, left : left + 10] = 6
        t.tone[y0 - 7, left : left + 12] = 0
        t.tone[y1 : y1 + 10, left : left + 12] = [[3], [3], [3], [3], [2], [2], [2], [1], [1], [0]]
        t.ramp[y1 : y1 + 10, left : left + 12] = NAMES.index("stone_wall")
    t.shade((slice(y0, y1), slice(x0 + 3, x0 + 10)), 1)


def _waterfall(t, wet):
    """A água sai de uma boca na rocha, bate num degrau e cai no poço, entre as
    pedras de scenery.spring. O shader anima cada parte pela transparência:
    140, a água dentro da boca, 141, a crista, 142, a queda, e 143, a espuma. De
    144 a 199, o poço: metade da distância da queda, vezes 2, mais 1 no fundo."""
    middle, base = (L.FALL[0] + L.FALL[1]) * T // 2, (L.CLIFF_ROW + 2) * T + 26
    mouth, lip, ledge = base - 116, base - 88, base - 44
    y, x = np.mgrid[0 : SHAPE[0], 0 : SHAPE[1]]
    side = np.abs(x - middle)
    t.fill((side < 48) & (y >= mouth) & (y < lip), "mine_wall", 0)
    upper = (side < 43) & (y >= lip - 9) & (y < ledge)
    lower = (side < 66 + 1.5 * np.sin(y * 0.2)) & (y >= ledge) & (y < base + 6)
    t.fill(upper | lower, "water", 4)
    t.alpha[upper | lower] = 142
    t.alpha[upper & (y < lip)] = 140
    t.alpha[upper & (y >= lip) & (y < lip + 3)] = 141
    t.alpha[lower & (y >= ledge + 3) & (y < ledge + 6)] = 141
    t.alpha[(upper | lower) & (np.abs(y - ledge) < 4)] = 143
    t.alpha[lower & (y >= base - 5)] = 143
    away = np.hypot(np.maximum(side - 52, 0), np.maximum(y - base - 4, 0) * 1.5)
    pool = wet & ~lower & (away < 56) & (y > base - 14)
    deep = t.tone[pool] < 3
    t.alpha[pool] = 144 + (away[pool] / 2).astype(np.uint8) * 2 + deep
    rocks = t.stamp(scenery.spring(), base - scenery.SPRING_FOOT[1], middle - scenery.SPRING_FOOT[0], ("mine_wall", "grass"))
    # A água passa por cima do pé das pedras do degrau e espuma em volta das do
    # poço.
    crest = ledge + 5 + ragged(233, 0, 3)
    over = rocks & (side < 40) & (y >= crest) & (y < base - 14)
    t.alpha[over] = np.where(y < crest + 3, 143, 142)[over]
    foot = rocks & ~move(rocks, -1) & (y > base - 12) & (side < 74)
    ring = (move(rocks, 2) | move(rocks, 1, 1) | move(rocks, 1, -1)) & ~rocks & (t.alpha < 200) & (y > base - 8)
    t.alpha[foot | ring] = 143
    t.fill(over | foot | ring, "water", 5)
    return base


def _bridge(t, water):
    """Ponte de pedra de duas casas, com parapeito, e a sombra na água."""
    x0, x1 = L.STAIR[0] * T, L.STAIR[1] * T
    y0, y1 = L.BRIDGE_ROWS[0] * T - 10, L.BRIDGE_ROWS[1] * T + 10
    y, x = np.mgrid[0 : SHAPE[0], 0 : SHAPE[1]]
    cast = (x >= x1 + 10) & (x < x1 + 24) & (y > y0 + 12) & (y < y1 + 6) & (t.alpha < 128)
    t.alpha[cast] = np.minimum(t.alpha[cast] // 4 * 4 + 3, 127)
    deck = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    h, w = y1 - y0, x1 - x0
    labels = np.zeros((h, w), int)
    rng = Rng(211)
    cut = 0
    for row, a in enumerate(range(0, h, 16)):
        joints = np.sort(rng.randint(-5, 6, 4) + np.arange(4) * 28 + (row % 2) * 14)
        labels[a : a + 16] = row * 8 + np.searchsorted(joints, np.arange(w))
        cut = max(cut, row)
    away = edge_distance(labels, 4)
    tint = rng.randint(3, 5, labels.max() + 1)
    tone = tint[labels]
    tone = np.where(away == 1, tone, tone)
    lit = np.roll(labels, 1, 0) != labels
    dark = np.roll(labels, -1, 0) != labels
    seam = (np.roll(labels, -1, 1) != labels) | dark
    tone = np.where(lit, tone + 1, tone)
    tone = np.where(seam, 1, tone)
    grain = blotches(217, 14)[y0:y1, x0:x1]
    tone = np.where((grain > 0.86) & ~seam, tone - 1, tone)
    t.ramp[deck] = NAMES.index("stone_floor")
    t.tone[deck] = tone.ravel()
    t.alpha[deck] = 255
    for left in (x0 - 12, x1 - 3):
        wall = (x >= left) & (x < left + 15) & (y >= y0 - 9) & (y < y1)
        t.fill(wall, "stone_wall", 4)
        t.alpha[wall] = 255
        t.fill(wall & (x < left + 2), "stone_wall", 6)
        t.fill(wall & (x >= left + 11), "stone_wall", 2)
        t.fill(wall & ((y - y0) % 24 == 0), "stone_wall", 1)
        t.fill(wall & ((y - y0) % 24 == 1) & (x < left + 11), "stone_wall", 6)
        t.fill((x == left - 1) & (y >= y0 - 9) & (y < y1), "stone_wall", 0)
        t.fill((x == left + 15) & (y >= y0 - 9) & (y < y1), "stone_wall", 0)
        t.alpha[((x == left - 1) | (x == left + 15)) & (y >= y0 - 9) & (y < y1)] = 255
        # Pilares das pontas, mais altos.
        for foot in (y0 + 6, y1 + 8):
            post = (x >= left - 2) & (x < left + 17) & (y >= foot - 26) & (y < foot)
            t.fill(post, "stone_wall", np.where(y < foot - 12, 5, 3).astype(np.int16))
            t.fill(post & (x < left), "stone_wall", np.where(y < foot - 12, 6, 4).astype(np.int16))
            t.fill(post & (x >= left + 13), "stone_wall", np.where(y < foot - 12, 3, 1).astype(np.int16))
            t.fill(post & ((y == foot - 13) | (y == foot - 26)), "stone_wall", np.where(y == foot - 13, 1, 6).astype(np.int16))
            frame = (x >= left - 3) & (x < left + 18) & (y >= foot - 27) & (y <= foot) & ~post
            t.fill(frame, "stone_wall", 0)
            t.alpha[post | frame] = 255
    t.shade(deck & (x >= x0 + 3) & (x < x0 + 11), 1)
    t.shade(~deck & (t.alpha == 255) & (y >= y1 + 8) & (y < y1 + 14) & (x >= x1 - 3) & (x < x1 + 18), 1)


def _lilies(t, wet, forbidden):
    pad = ["...llll...", ".llmmmmll.", "lmmmmmmmml", "lmmmmm..md", "mmmmmmm..d", ".dmmmmmmd.", "...dddd..."]
    small = [".llll.", "lmmmml", "mmm..d", ".dddd."]
    colors = {"l": ("green", 5), "m": ("green", 4), "d": ("green", 2), "p": ("pink", 4), "w": ("pink", 5)}
    away = ndimage.distance_transform_edt(wet)
    rng = Rng(307)
    ys, xs = np.nonzero(wet & (away > 7) & (away < 26) & ~forbidden)
    for k in rng.randint(0, len(ys), 46):
        y, x = ys[k], xs[k]
        rows = pad if rng.rand() < 0.6 else small
        t.dot(y, x, rows, colors)
        t.dot(y - 3, x + 9, small, colors)
        if rng.rand() < 0.4:
            t.dot(y - 2, x - 1, ["..w..", "w.w.w", "wwpww", ".ppp."], colors)
    pads = (t.ramp == NAMES.index("green")) | (t.ramp == NAMES.index("pink"))
    under = wet & move(pads, 2, 1) & ~pads
    t.alpha[under] = np.minimum(t.alpha[under] | 3, 127)
    t.alpha[wet & pads] = 255


def build():
    """O chão inteiro, sem os objetos. Devolve o Terrain e a máscara da água."""
    t = Terrain()
    everywhere = np.ones(SHAPE, bool)
    path = grown(L.cells(",0123456789@"), 7, soft=12)
    stage = L.cells("~")
    under_bridge = np.zeros_like(stage)
    under_bridge[L.BRIDGE_ROWS[0] : L.BRIDGE_ROWS[1], L.STAIR[0] : L.STAIR[1]] = True
    under_bridge[18, L.STAIR[0] : L.STAIR[1]] = False
    water = grown(stage | under_bridge, 23, soft=15, amount=0.30, fine=0.05)
    snow = ellipses(L.SNOW, 31)
    ash = ellipses(L.ASH, 37)
    sand = ellipses(L.SAND, 59)
    _grass(t, everywhere)
    _path(t, path, snow)
    _tufts_on_edge(t, ~path & ~snow, path, 73)
    ground = np.zeros(SHAPE, np.int16)
    grit = fbm(SHAPE, (40, 60), 97, 3)
    ground[:] = np.where(grit > 0.55, 3, 2)
    t.fill(ash & ~path, "keep_floor", ground)
    t.fill(ash & path, "keep_floor", ground + 1)
    t.shade(ash & ~move(ash, -2), 1)
    _plates(t, ash, "keep_floor", 163, 0.5, 24, 3)
    t.fill(sand & ~path, "tan", np.where(grit > 0.5, 4, 3).astype(np.int16))
    _plates(t, sand, "tan", 167, 0.55, 24, 3)
    _snow(t, snow & ~path)
    plaza = ellipses([(20.8, 8.5, 3.6, 2.4)], 173, 0.15)
    _plates(t, plaza, "stone_floor", 179, 0.92, 24, 3)
    door = ellipses([(6.0, 4.6, 2.7, 2.0)], 181, 0.2)
    _plates(t, door, "castle_floor", 191, 0.9, 24, 3)
    marble = ellipses([(36.0, 10.3, 2.6, 1.6)], 193, 0.15)
    _plates(t, marble, "sky_floor", 197, 0.85, 24, 4)
    wet = _water(t, water)
    clear = ~(path | water | snow | ash | sand | plaza | door | marble)
    inner = ndimage.distance_transform_edt(clear) > 7
    face, head = _cliff(t)
    _flowers(t, inner & ~ndimage.binary_dilation(face, iterations=12))
    base = _waterfall(t, wet)
    _brow(t, head)
    _bridge(t, water)
    _stairs(t)
    lane = np.zeros(SHAPE, bool)
    lane[:, L.STAIR[0] * T - 40 : L.STAIR[1] * T + 40] = True
    lane[: base + 60, L.FALL[0] * T - 30 : L.FALL[1] * T + 60] = True
    _lilies(t, wet & (t.alpha < 128), lane)
    return t


if __name__ == "__main__":
    import sys

    from PIL import Image

    image = build().image()
    image[..., 3] = 255
    Image.fromarray(image).convert("RGB").save(sys.argv[1])
