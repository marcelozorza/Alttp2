"""O que cresce na relva e na água do mundo: capim alto, flores, juncos, plantas
de folha larga e cogumelos. Nada disso barra o caminho. As plantas balançam com o
vento e se abrem para o Giorgino (world/overworld/sway.gdshader).
"""

import math

import numpy as np

from .. import palette, sdf
from ..foliage import outline
from ..ground import Rng
from ..sdf import Material, Model
from . import layout as L

T = L.T
SIZE = (78, 84)
FOOT = (39, 72)


def _put(image, y, x, color):
    y, x = int(y), int(x)
    if 0 <= y < image.shape[0] and 0 <= x < image.shape[1]:
        image[y, x] = (*color, 255)


def _blade(image, x, y, tall, lean, colors, wide=2):
    """Folha que nasce em (x, y), deita para o lado e afina na ponta. colors
    vai do pé à ponta. A luz vem da esquerda, então o lado direito é um tom
    mais escuro."""
    for j in range(int(tall)):
        u = j / tall
        at = round(x + lean * u**1.8)
        tone = min(len(colors) - 1, int(u * len(colors)))
        for side in range(math.ceil(wide * (1 - u) ** 0.6)):
            _put(image, y - j, at + side, colors[max(0, tone - side)])


def _tones(ramp, *steps):
    colors = palette.ramp(ramp)
    return [colors[step] for step in steps]


def _edged(image, ramp="grass", tone=1):
    """Contorno no verde escuro da planta, que a separa da relva sem o peso do
    contorno preto dos objetos."""
    return outline(image, palette.RAMPS[ramp][tone])


def _tuft(image, rng, count, tall, spread, ramp="grass", lift=0, fan=0.5):
    """Moita de capim: as folhas de trás mais altas e escuras, e as da frente
    mais curtas e acesas."""
    x0, y0 = FOOT
    top = len(palette.RAMPS[ramp]) - 1
    step = lambda *tones: _tones(ramp, *(min(top, tone + lift) for tone in tones))
    rows = (
        (0.40, 1.0, -3, step(1, 2, 3, 4)),
        (0.35, 0.80, -1, step(2, 3, 4, 5)),
        (0.35, 0.58, 1, step(3, 4, 5, 6)),
    )
    for share, height, down, colors in rows:
        many = max(2, round(count * share))
        for i in range(many):
            u = (i + 0.5) / many * 2 - 1 + rng.uniform(-0.2, 0.2)
            high = tall * height * rng.uniform(0.78, 1.1) * (1 - 0.35 * abs(u))
            _blade(image, x0 + u * spread, y0 + down, high, u * high * fan + rng.uniform(-2, 2), colors, 3)


def grass(seed, count=13, tall=20, spread=10, ramp="grass", lift=0):
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    _tuft(image, Rng(seed), count, tall, spread, ramp, lift)
    return _edged(image, ramp)


def seeded(seed, ramp="grass", tips=("gold", 2, 4)):
    """Capim de espiga: poucas hastes altas com o grão na ponta."""
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    rng = Rng(seed)
    dark, light = _tones(*tips)
    x0, y0 = FOOT
    for i in range(5):
        u = (i - 2) / 2 + rng.uniform(-0.15, 0.15)
        tall, lean = rng.uniform(24, 34), u * 9 + 2
        _blade(image, x0 + u * 7, y0 - 2, tall, lean, _tones(ramp, 2, 4, 5), 1)
        for k in range(8):
            v = (tall - 2 + k * 0.8) / tall
            at = round(x0 + u * 7 + lean * v**1.8)
            _put(image, y0 - 2 - tall + 5 - k, at, light)
            _put(image, y0 - 2 - tall + 5 - k, at + 1 - 2 * (k % 2), light if k % 2 else dark)
    _tuft(image, rng, 9, 15, 8, ramp)
    return _edged(image, ramp)


HEADS = {
    "daisy": (
        [".w.w.", "wwwww", ".wyw.", "wwwww", ".v.v."],
        ["ww.ww", ".wyw.", "wwyww", ".vwv."],
        [".www.", "wwyww", ".v.v."],
    ),
    "poppy": (
        [".wwww.", "wwvwww", "wvkkvw", ".vkkv.", "..vv.."],
        [".www.", "wwvww", "vkkkv", ".vvv."],
        ["ww.ww", "wwwww", ".vkv."],
    ),
    "cornflower": (
        ["w.w.w", ".www.", "wwyww", ".vwv.", "v.v.v"],
        [".w.w.", "wwyww", ".vvv.", "v...v"],
        ["w.w", "wyw", ".v."],
    ),
    "buttercup": (
        [".ww.", "wwww", "wyyw", ".vv."],
        [".w.", "wyw", ".v."],
        ["ww", "wv"],
    ),
    "tulip": (
        ["w.w.w", "wwwww", "wvwvw", ".vvv."],
        ["w.w", "www", "vwv", ".v."],
        [".w.", "www", "vvv"],
    ),
}
# Pétala acesa, pétala na sombra e miolo.
PETALS = {
    "daisy": (("fur", 5), ("fur", 3), ("gold", 3)),
    "poppy": (("red", 4), ("red", 3), ("gold", 4)),
    "cornflower": (("blue", 5), ("blue", 3), ("fur", 5)),
    "buttercup": (("gold", 4), ("gold", 3), ("orange", 3)),
    "tulip": (("pink", 4), ("pink", 3), ("gold", 4)),
}


def _bloom(image, y, x, rows, colors):
    """Flor centrada em (y, x)."""
    for a, row in enumerate(rows):
        for b, letter in enumerate(row):
            if letter != ".":
                _put(image, y - len(rows) // 2 + a, x - len(row) // 2 + b, colors[letter])


def flowers(kind, seed, stems=6, tall=17, spread=11):
    """Touceira de uma flor só, com as mais altas atrás."""
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    rng = Rng(seed)
    x0, y0 = FOOT
    _tuft(image, rng, 9, 10, spread * 0.8, fan=0.7)
    light, shade, core = (_tones(*tone)[0] for tone in PETALS[kind])
    colors = {"w": light, "v": shade, "y": core, "k": _tones("coat", 1)[0]}
    spots = []
    for i in range(stems):
        u = (i + 0.5) / stems * 2 - 1 + rng.uniform(-0.12, 0.12)
        spots.append((rng.uniform(0.62, 1.1) * tall, u))
    for high, u in sorted(spots, reverse=True):
        lean = u * high * 0.35 + rng.uniform(-1, 1)
        _blade(image, x0 + u * spread, y0 - 1, high, lean, _tones("grass", 1, 2, 3), 1)
        rows = HEADS[kind][min(2, int((1.1 - high / tall) * 4.5))]
        _bloom(image, y0 - 1 - round(high), round(x0 + u * spread + lean), rows, colors)
    return _edged(image)


def lavender(seed, stems=7, tall=21, spread=11):
    """Lavanda: espigas roxas, uma flor de cada lado da haste."""
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    rng = Rng(seed)
    x0, y0 = FOOT
    dark, mid, light = _tones("purple", 2, 3, 4)
    _tuft(image, rng, 10, 10, spread * 0.8, "teal", fan=0.7)
    spots = sorted(((rng.uniform(0.7, 1.1) * tall, (i + 0.5) / stems * 2 - 1) for i in range(stems)), reverse=True)
    for high, u in spots:
        lean = u * high * 0.38
        _blade(image, x0 + u * spread, y0 - 1, high, lean, _tones("teal", 1, 2, 3), 1)
        long = round(high * 0.5)
        for k in range(long):
            v = (high - long + k) / high
            at = round(x0 + u * spread + lean * v**1.8)
            row = y0 - 1 - round(high - long + k)
            half = 0 if k == long - 1 else 1
            for side in range(-half, half + 1):
                if k % 3 == 2 and side:
                    continue
                _put(image, row, at + side, light if side < 0 or k > long - 3 else mid if side == 0 else dark)
    return _edged(image)


def reeds(seed, blades=8, tails=2, tall=38):
    """Juncos na beira da água, com taboas marrons e o reflexo no pé."""
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    rng = Rng(seed)
    x0, y0 = FOOT
    for i in range(blades):
        u = (i + 0.5) / blades * 2 - 1
        high = tall * rng.uniform(0.62, 1.0) * (1 - 0.25 * abs(u))
        colors = _tones("green", 1, 2, 3, 4) if i % 2 else _tones("green", 1, 2, 3, 4, 5)
        _blade(image, x0 + u * 9, y0, high, u * high * 0.30 + rng.uniform(-2, 3), colors)
    dark, mid, light = _tones("brown", 2, 3, 5)
    for i in range(tails):
        u = (i + 0.5) / tails * 2 - 1 + rng.uniform(-0.2, 0.2)
        high = tall * rng.uniform(0.92, 1.12)
        lean = u * 5
        _blade(image, x0 + u * 5, y0, high, lean, _tones("green", 2, 3, 4), 1)
        at, top = round(x0 + u * 5 + lean), y0 - round(high)
        for k in range(10):
            for side, color in ((-1, light if 1 < k < 7 else mid), (0, mid), (1, dark)):
                if k in (0, 9) and side:
                    continue
                _put(image, top + k, at + side, color)
        for k in range(1, 4):
            _put(image, top - k, at, mid)
    foam = _tones("water", 5)[0]
    for side in (-1, 1):
        for k in range(7):
            if k != 3:
                _put(image, y0 + 1, x0 + side * (4 + k), foam)
    return image


def broadleaf(seed, leaves=7, long=22):
    """Planta de folhas largas que abrem em leque, cada uma com a nervura
    clara, um lado aceso e o outro na sombra."""
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    rng = Rng(seed)
    x0, y0 = FOOT
    edge = _tones("grass", 1)[0]
    # As de trás primeiro: as do meio nascem atrás, e as de lado, na frente.
    for i in sorted(range(leaves), key=lambda i: abs(i - (leaves - 1) / 2)):
        u = (i / (leaves - 1)) * 2 - 1
        turn = math.radians(90 - u * 60 + rng.uniform(-6, 6))
        reach = int(long * rng.uniform(0.88, 1.08) * (1 - 0.18 * abs(u)))
        dark, mid, light, rib = _tones("green", *((2, 3, 4, 5) if abs(u) < 0.5 else (3, 4, 5, 6)))
        at = lambda v: (x0 + math.cos(turn) * v * reach * 1.1, y0 - 1 - math.sin(turn) * v * reach * 1.15 + 6 * v * v)
        for k in range(reach * 2):
            v = k / (reach * 2)
            (x, y), (ax, ay) = at(v), at(v + 0.05)
            size = math.hypot(ax - x, ay - y)
            nx, ny = (ay - y) / size, -(ax - x) / size
            half = 3.4 * math.sin(math.pi * v**0.8) ** 0.75
            for side in np.arange(-half - 1, half + 1.01, 0.5):
                up = side * (ny if abs(ny) > 0.3 else nx) < 0
                color = edge if abs(side) > half else rib if abs(side) < 0.4 and v < 0.9 else light if up else mid if abs(side) < half - 1 else dark
                _put(image, round(y + ny * side), round(x + nx * side), color)
    return image


def mushrooms(seed, ramp="red"):
    """Dois ou três cogumelos de chapéu pintado."""
    m = Model()
    rng = Rng(seed)
    stem = Material("bone", shift=0.12)
    dots = Material("fur", shift=0.2)
    cap = Material(ramp, gloss=0.5, shift=0.08)
    for x, z, size in ((-3, 0, 1.0), (6, 4, 0.72), (-9, 6, 0.55))[: 2 + seed % 2]:
        tall = 7.5 * size
        m.limb((x, 0, z), (x, tall, z), 2.2 * size, 1.7 * size, stem)
        m.ball((x, tall + 1.4 * size, z), (5.6 * size, 3.7 * size, 5.2 * size), cap)
        for _ in range(3):
            a = rng.uniform(-1.2, 1.2)
            m.ball((x + math.sin(a) * 3.8 * size, tall + 3.0 * size, z + math.cos(a) * 3.8 * size), 0.95 * size, dots)
    return sdf.render(m, SIZE, FOOT)


PLANTS = {
    "grass_a": lambda: grass(1),
    "grass_b": lambda: grass(2, 18, 24, 12),
    "grass_c": lambda: grass(3, 11, 14, 8),
    "grass_d": lambda: grass(4, 20, 17, 15, lift=1),
    "grass_dry": lambda: grass(5, 16, 20, 11, "leaf_dry"),
    "seeded_a": lambda: seeded(6),
    "seeded_b": lambda: seeded(7),
    "seeded_dry": lambda: seeded(8, "leaf_dry", ("gold", 2, 5)),
    "daisy_a": lambda: flowers("daisy", 11),
    "daisy_b": lambda: flowers("daisy", 12, 4, 13, 8),
    "poppy_a": lambda: flowers("poppy", 13, 5, 20, 11),
    "poppy_b": lambda: flowers("poppy", 14, 3, 16, 7),
    "cornflower_a": lambda: flowers("cornflower", 15, 6, 18, 11),
    "cornflower_b": lambda: flowers("cornflower", 16, 4, 14, 7),
    "buttercup_a": lambda: flowers("buttercup", 17, 7, 14, 12),
    "buttercup_b": lambda: flowers("buttercup", 18, 4, 11, 8),
    "tulip_a": lambda: flowers("tulip", 19, 5, 16, 11),
    "tulip_b": lambda: flowers("tulip", 20, 3, 14, 7),
    "lavender_a": lambda: lavender(21),
    "lavender_b": lambda: lavender(22, 5, 17, 8),
    "reeds_a": lambda: reeds(31),
    "reeds_b": lambda: reeds(32, 6, 1, 31),
    "reeds_c": lambda: reeds(33, 10, 3, 42),
    "broadleaf_a": lambda: broadleaf(41, 6, 24),
    "broadleaf_b": lambda: broadleaf(42, 5, 18),
    "mushroom_a": lambda: mushrooms(51),
    "mushroom_b": lambda: mushrooms(52),
}


def _species(kind, size):
    """A moita grande no miolo do canteiro e a pequena na beira."""
    return f"{kind}_{'a' if size else 'b'}"


class Garden:
    """As plantas já postas, para uma não nascer em cima da outra."""

    def __init__(self, free, seed):
        self.free = free
        self.rng = Rng(seed)
        self.found = []

    def _fits(self, x, y, gap):
        y0, x0 = int(y), int(x)
        if not (0 <= y0 < self.free.shape[0] and 0 <= x0 < self.free.shape[1]) or not self.free[y0, x0]:
            return False
        return all(((x - px) / gap) ** 2 + ((y - py) * 1.7 / gap) ** 2 >= 1.0 for _name, px, py in self.found)

    def add(self, name, x, y, gap):
        x, y = round(x / 3) * 3, round(y / 3) * 3
        if not self._fits(x, y, gap):
            return False
        self.found.append((name, x, y))
        return True

    def bed(self, pick, cx, cy, rx, ry, count, gap):
        """Uma mancha oval, mais cheia no meio. pick recebe o quão perto da
        beira a planta caiu, de 0 a 1, e diz qual ela é."""
        left = count
        for _ in range(count * 30):
            far, turn = self.rng.rand() ** 0.62, self.rng.uniform(0, math.tau)
            x, y = cx + math.cos(turn) * far * rx, cy + math.sin(turn) * far * ry
            left -= self.add(pick(far), x * T, y * T, gap)
            if not left:
                return

    def scatter(self, mask, pick, count, gap):
        """Plantas soltas pelos pontos de uma máscara."""
        ys, xs = np.nonzero(mask & self.free)
        left = count
        for k in self.rng.randint(0, max(1, len(ys)), count * 20 if len(ys) else 0):
            left -= self.add(pick(), xs[k], ys[k], gap)
            if not left:
                return


# O capim do canto do outono, em volta do moinho.
DRY = {
    "grass_a": "grass_dry",
    "grass_b": "grass_dry",
    "grass_d": "grass_dry",
    "seeded_a": "seeded_dry",
    "seeded_b": "seeded_dry",
}


def garden(free, shore, edge, woods, dry):
    """Todas as plantas, de trás para a frente: nome e pé, em pixels de arte.
    As máscaras são a relva livre, a água rasa, a beira da relva, a vizinhança
    da mata e o canto do outono."""
    plot = Garden(free, 401)
    rng = plot.rng

    def tuft():
        return ("grass_a", "grass_b", "grass_c", "grass_d", "grass_b", "seeded_a", "seeded_b")[rng.randint(7)]

    for kinds, cx, cy, rx, ry, count in L.BEDS:
        weights = np.array([0.62**i for i in range(len(kinds))])
        chance = np.cumsum(weights / weights.sum())
        plot.bed(lambda far: _species(kinds[int((rng.rand() > chance).sum())], far < 0.7), cx, cy, rx, ry, count, 20)
    for cx, cy, rx, ry, count in L.FIELDS:
        plot.bed(lambda far: tuft() if far < 0.75 else ("grass_c", "grass_a")[rng.randint(2)], cx, cy, rx, ry, count, 19)
    plot.scatter(woods, lambda: ("broadleaf_a", "broadleaf_b", "mushroom_a", "broadleaf_a", "mushroom_b")[rng.randint(5)], 34, 54)
    plot.scatter(edge, lambda: ("grass_a", "grass_c", "grass_c", "grass_d")[rng.randint(4)], 90, 38)
    found = [(DRY.get(name, name) if dry[y, x] else name, x, y) for name, x, y in plot.found]
    water = Garden(shore, 409)
    water.scatter(shore, lambda: ("reeds_a", "reeds_b", "reeds_c", "reeds_b")[water.rng.randint(4)], 78, 17)
    return sorted(found + water.found, key=lambda o: (o[2], o[1]))
