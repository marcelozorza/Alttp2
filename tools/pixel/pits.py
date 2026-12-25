"""O fundo dos buracos, visto de muito alto: cada tema mostra o que há embaixo
dele, sempre escuro, para o vão continuar com cara de vão. O desenho se repete
sem emenda e corre devagar dentro do jogo (world/pit_canvas.gd), com nuvens ou
com a névoa por cima. O do buraco que leva ao andar de baixo é o chão desse
andar, parado.
"""

import math

import numpy as np
from scipy import ndimage

from . import fx, palette
from .emblems import bone
from .ground import Area, Rng, T, despeckle, fbm, paint, per_label, voronoi
from .masonry import shift
from .themes import FLOOR, THEMES

# Um pouco maior que a sala, como o chão (themes.py).
AREA = Area(12, 22)


# O chão do andar de baixo: quantas vezes menor que o de cima ele aparece e, em cada tema que
# se vê por um buraco desses, quantos tons ele sobe ou desce. A pedra é a da adega do castelo.
FAR = 2
BELOW = {"stone": 0, "sky": -1, "mine": 0}
# O tom do ar embaixo da torre na rampa do céu, mais escuro que o piso para o vão ir para o fundo,
# as ilhas que passam por ele, muito longe (o meio de cada uma, em fração da folha, e metade da
# largura dela), e as cores delas, todas perto do azul do ar: pasto, mata e a sombra dela, duas
# lavouras, o rio e a rocha que segura tudo.
AIR = 1
ISLES = ((0.25, 0.30, 138), (0.44, 0.53, 30), (0.73, 0.72, 104), (0.91, 0.47, 40), (0.60, 0.13, 24))
ISLE_TONES = ("#547fbe", "#33629f", "#2a53a8", "#5283b0", "#5a93c8", "#7ba7d8", "#2a53a8")
PASTURE, WOOD, WOOD_SHADE, FIELD, CROP, RIVER, CLIFF = range(7)
# A clareira nas nuvens da torre (clearing): as casas da folha, a folga em volta para a orla
# e a sombra dela, em pixels, e o raio e o avanço da bola grande de cada casa da orla.
CLEARING = (6, 4)
MARGIN = 42
PUFFS = ((16.5, 6), (12.5, -3), (17.5, 9), (13.5, 1), (15.5, -5), (17.5, 4))
# O abismo: quantas vezes menor o gás é calculado, a largura do pontilhado entre um tom e outro,
# em pixels, a matriz dele, de 0 a 1, e em quantos degraus o shader divide a transparência da
# poeira (VEIL_STEPS em world/pit.gdshader).
GAS, STIPPLE = 3, 11
BAYER = (np.array(((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))) + 0.5) / 16
VEIL_STEPS = 5
# As naves do templo alagado: o alto de cada uma na folha e onde ela começa, em pixels, e o que
# restou das colunas, da esquerda para a direita, na fileira de trás e na da frente. O número é
# quanto a coluna sai da água, 0 é o toco à flor dela, x, a que tombou, e -, a que sumiu. gato é
# a estátua, entre as duas fileiras. BAY e AISLE são os vãos entre as colunas e entre as fileiras.
NAVES = (
    (30, 62, "17 13 x 16 5 -", "15 0 9 17 - 12", 2),
    (38, 514, "12 17 6 - 16 14 x 3", "16 - 14 0 17 8 15 -", None),
    (226, 262, "- 15 17 4 x 11 16", "13 17 - 12 0 15 6", None),
    (236, 748, "16 7 - 14 17", "0 15 12 x 16", 3),
    (420, 26, "15 - 11 17 6", "17 4 15 - 13", None),
    (428, 436, "5 16 13 x 17 9", "14 17 - 6 15 0", 4),
    (414, 856, "17 12 -", "9 16 14", None),
)
BAY, AISLE = 50, 72
CAT = (
    ".2.....2...",
    ".32...32...",
    ".3222222...",
    ".3222211...",
    ".2222211...",
    "..22111....",
    "..322211...",
    ".32222111..",
    ".32222111..",
    ".32222111.1",
    ".22222111.1",
    ".222211111.",
    "11111111110",
    "32222222211",
    "11111111100",
    "11111111100",
)


def _tint(index, colors):
    """Os índices nas cores dadas, da mais funda à mais clara."""
    out = np.full(index.shape + (4,), 255, np.uint8)
    out[..., :3] = np.array([palette.rgb(color) for color in colors], np.uint8)[index]
    return out


def below(theme):
    """O andar de baixo, por um buraco que leva a ele: o chão do tema, longe, com a luz em
    poças. O escuro em volta vem do atlas (themes.well_pieces)."""
    spec = THEMES[theme]
    ramp = np.array(palette.ramp(spec["f"]), int)
    floor = spec["floor"](spec["f"], spec["seed"], 0.42, FLOOR)[..., :3].astype(int)
    h, w = floor.shape[0] // FAR, floor.shape[1] // FAR
    small = floor.reshape(h, FAR, w, FAR, 3).mean((1, 3))
    nearest = ((small[:, :, None] - ramp) ** 2).sum(-1).argmin(-1)
    lamps = fbm((h, w), (3, 5), spec["seed"] + 7, 2)
    lit = np.digitize(lamps, np.quantile(lamps, (0.55, 0.86)))
    return paint(np.clip(nearest + BELOW[theme] + lit, 0, len(ramp) - 1), spec["f"])


def dark():
    """O fundo de um buraco comum: breu, com um resto de névoa."""
    haze = fbm(AREA.shape, AREA.cells(1.6), 61, 4)
    return _tint((haze > np.quantile(haze, 0.80)).astype(int), (palette.BLACK, palette.INK))


def mist():
    """A névoa que passa por cima do fundo e ora o mostra, ora o esconde."""
    haze = fbm(AREA.shape, AREA.cells(2.2, 1.3), 271, 4)
    index = despeckle(np.digitize(haze, np.quantile(haze, (0.30, 0.50, 0.70))))
    out = _tint(np.zeros(AREA.shape, int), (palette.BLACK,))
    out[..., 3] = np.array((0, 80, 150, 205), np.uint8)[index]
    return out


def lava():
    """Embaixo do castelo final: placas de crosta, com o fogo nas frestas e
    aberto nos trechos mais quentes."""
    plates, gap = voronoi(AREA.shape, (34, 44), 211, 1.5)
    heat = fbm(AREA.shape, AREA.cells(2.2), 213, 3)
    heat = (heat - np.quantile(heat, 0.62)) / (heat.max() - np.quantile(heat, 0.62))
    seam = np.where(gap < 1.5, 0.42, np.where(gap < 2.6, 0.20, 0.0))
    index = np.digitize(seam + heat * 0.9 + per_label(plates, 215, -0.08, 0.08), (0.02, 0.24, 0.44, 0.62, 0.80, 0.98))
    red, fire = palette.RAMPS["red"], palette.RAMPS["fire"]
    return _tint(index, (palette.BLACK, palette.INK, *red[:2], *fire[1:4]))


def lake():
    """Embaixo da mina: um lago sem luz, com as ondas deitadas."""
    deep = fbm(AREA.shape, AREA.cells(1.8, 0.9), 234, 3)
    waves = fbm(AREA.shape, AREA.cells(16, 2.4), 238, 2)
    swell = fbm(AREA.shape, AREA.cells(7, 1.8), 240, 2)
    light = (deep - deep.min()) / (deep.max() - deep.min()) * 0.62 + waves * 0.55 + swell * 0.25
    index = despeckle(np.digitize(light, np.quantile(light, (0.34, 0.66, 0.90, 0.985))))
    return _tint(index, (palette.BLACK, palette.INK, palette.RAMPS["slate"][0], *palette.RAMPS["water"][:2]))


def tarn():
    """Embaixo da pedra: um lago de ardósia, mais parado que o da mina, com os anéis das gotas que
    caem do teto."""
    deep = fbm(AREA.shape, AREA.cells(1.6, 0.8), 281, 3)
    waves = fbm(AREA.shape, AREA.cells(20, 2.2), 283, 2)
    swell = fbm(AREA.shape, AREA.cells(8, 1.4), 285, 2)
    light = (deep - deep.min()) / (deep.max() - deep.min()) * 0.7 + waves * 0.5 + swell * 0.3
    index = despeckle(np.digitize(light, np.quantile(light, (0.14, 0.38, 0.66, 0.92))))
    rng = Rng(287)
    _glints(index, 26, 5, rng)
    for _ in range(AREA.amount(2)):
        y, x, wide = rng.randint(0, AREA.shape[0]), rng.randint(0, AREA.shape[1]), rng.uniform(9, 17)
        for scale, tone in ((1.0, 5), (0.45, 4)):
            _ring(index, y, x, wide * scale, rng, tone)
    slate, brick, wall = (palette.RAMPS[name] for name in ("slate", "stone_brick", "stone_wall"))
    return _tint(index, (palette.BLACK, slate[0], brick[1], slate[1], wall[2], slate[2]))


def _stamp(out, spots, y, x, value):
    """Pinta os pontos de spots, com o meio dele em (y, x) e a emenda da folha."""
    down, across = np.nonzero(spots)
    h, w = spots.shape
    out[(down + int(y) - h // 2) % out.shape[0], (across + int(x) - w // 2) % out.shape[1]] = value


def _glints(index, many, top, rng):
    """Os fios de luz deitados na água, um tom acima do que há embaixo deles, até o tom top."""
    for _ in range(AREA.amount(many)):
        row, start, long = rng.randint(0, AREA.shape[0]), rng.randint(0, AREA.shape[1]), rng.randint(6, 23)
        along = (start + np.arange(long)) % AREA.shape[1]
        index[row, along] = np.minimum(index[row, along] + 1, top)


def _ring(out, y, x, wide, rng, value):
    """Um anel na água, deitado e quebrado em pedaços, com wide pixels do meio à beira."""
    reach = math.ceil(wide) + 1
    dy, dx = np.mgrid[-reach : reach + 1, -reach : reach + 1].astype(float)
    away, turn = np.hypot(dx, dy * 2) - wide, np.arctan2(dy * 2, dx)
    _stamp(out, (np.abs(away) < 0.8) & (np.sin(turn * 3 + rng.uniform(0, 6)) > -0.5), y, x, value)


def temple():
    """Embaixo das ruínas: um templo alagado, muito abaixo, com as colunas da sala do tamanho de
    um dedo. As naves é que dizem que aquilo foi construído: colunas soltas pareciam estacas."""
    sea, stone = palette.RAMPS["sump"], palette.RAMPS["moss_slab"]
    y, x = AREA.grid()
    deep = fbm(AREA.shape, AREA.cells(1.7, 1.1), 263, 3)
    tone = _steps(ndimage.gaussian_filter(deep, 1.0, mode="wrap"), np.quantile(deep, (0.18, 0.46, 0.82)))
    index = np.clip((tone + BAYER[y % 4, x % 4]).astype(int), 0, 3)
    rng = Rng(265)
    for top, left, back, front, _cat in NAVES:
        _paving(index, top - 16, left - 24, (len(back.split()) - 1) * BAY + 48)
    _glints(index, 36, 4, rng)
    out = _tint(index, sea)[..., :3]
    for _ in range(AREA.amount(3.4)):
        row, column = rng.randint(0, AREA.shape[0]), rng.randint(0, AREA.shape[1])
        for _leaf in range(rng.randint(2, 5)):
            _lily(out, row + rng.randint(-7, 8), column + rng.randint(-14, 15), rng.randint(3, 6))
    for top, left, *rows, cat in NAVES:
        for line, row in enumerate(rows):
            for i, rest in enumerate(row.split()):
                at = top + line * AISLE + rng.randint(-2, 3), left + i * BAY + rng.randint(-2, 3)
                if rest == "x":
                    _drums(out, *at, rng)
                elif rest != "-":
                    _column(out, *at, int(rest), rng)
            if cat and not line:
                pose = np.array([list(cells) for cells in CAT])
                at = top + AISLE // 2 + 6, left + cat * BAY - BAY // 2
                _ring(out, at[0] + 8, at[1], 15, rng, palette.rgb(sea[4]))
                for tone in range(4):
                    _stamp(out, pose == str(tone), *at, palette.rgb(stone[tone]))
    return np.dstack([out, np.full(AREA.shape, 255, np.uint8)])


def _paving(index, top, left, long):
    """O piso de uma nave, embaixo da água: as juntas das lajes e os dois degraus da frente, que
    aparecem aqui e somem ali."""
    tall = AISLE + 40
    y, x = np.mgrid[0:tall, 0:long]
    spot = (y + top) % index.shape[0], (x + left) % index.shape[1]
    seen = fbm(AREA.shape, AREA.cells(8), 267, 3)[spot]
    joint = (y % 24 == 0) | ((x + y // 24 % 2 * 12) % 24 == 0)
    index[spot] = np.where((seen > 0.52) & joint & (y < tall - 14), np.maximum(index[spot] - 1, 0), index[spot])
    edge = (y == 0) | (x == 0) | (x == long - 1) | (y == tall - 14) | (y == tall - 7) | (y == tall - 1)
    index[spot] = np.where((seen > 0.44) & edge, np.minimum(index[spot] + 1, 4), index[spot])


def _column(out, y, x, tall, rng):
    """Uma coluna que sai da água, a mesma da sala: o capitel quadrado, se ela está inteira, ou a
    ponta quebrada. (y, x) é o meio do alto dela."""
    sea = [palette.rgb(color) for color in palette.RAMPS["sump"]]
    stone = [palette.rgb(color) for color in palette.RAMPS["moss_slab"]]
    foot = y + tall + 2
    _ring(out, foot, x, 19, rng, sea[3])
    _ring(out, foot, x, 12.5, rng, sea[4])
    dy, dx = np.mgrid[-28:29, -12:13].astype(float)
    is_whole = tall > 13
    slope = 0 if is_whole else rng.uniform(-0.3, 0.3)
    teeth = 0 if is_whole else np.round(np.repeat(rng.uniform(-1.6, 1.6, 9), 3)[:25])
    down = dy - slope * dx - teeth
    shaft = (np.abs(dx) < 6) & (down > -1) & (dy < tall + 3.2 * np.sqrt(np.clip(1 - (dx / 6.4) ** 2, 0, 1)))
    layers = [(shaft, sea[1]), (shaft & (dx < 3), stone[0]), (shaft & (dx < -1), stone[1])]
    layers += [(shaft & (dx == -4), stone[2]), (shaft & ((dy - tall) % 7 == 0) & (np.abs(dx) < 5), sea[1])]
    layers += [(shaft & ~shift(shaft, -1, 0) & (dy > tall - 2), sea[4])]
    if is_whole:
        flat = lambda wide, first, last: (np.abs(dx) <= wide) & (dy >= first) & (dy <= last)
        layers += [(flat(6, 4, 5), sea[1]), (flat(8, -4, 3), stone[0]), (flat(8, -4, 1), stone[2]), (flat(6, -3, 0), stone[1])]
        layers += [(flat(8, 1, 1) & (dx < 3), stone[3]), (flat(8, -4, -4) & (dx < 0), stone[3])]
    else:
        core = (np.abs(dx) < 6) & (np.hypot(dx / 6, down / 3) <= 1)
        layers += [(core, stone[2]), (core & shift(core, 1, 0) & shift(core, 0, 1), stone[0])]
    for spots, color in layers:
        _stamp(out, spots, y, x, color)


def _drums(out, y, x, rng):
    """Uma coluna tombada: três tambores em fila, meio dentro da água."""
    sea = [palette.rgb(color) for color in palette.RAMPS["sump"]]
    stone = [palette.rgb(color) for color in palette.RAMPS["moss_slab"]]
    turn = rng.uniform(-0.35, 0.35)
    dy, dx = np.mgrid[-24:25, -36:37].astype(float)
    along, aside = dx * math.cos(turn) + dy * math.sin(turn) * 1.6, dy * 1.25 - dx * math.sin(turn)
    for start, long in ((-31, 17), (-11, 15), (7, 19)):
        run = along - start
        drum = (run >= 0) & (run < long) & (np.abs(aside) < 5.6)
        for spots, color in (
            (shift(drum, 2, 0), sea[4]),
            (drum, sea[1]),
            (drum & (aside < 3), stone[0]),
            (drum & (aside < 0), stone[1]),
            (drum & (aside < -3.2), stone[2]),
            (drum & (run < 2), stone[1]),
        ):
            _stamp(out, spots, y + 8, x, color)


def _lily(out, y, x, wide):
    """Uma folha que boia, com o corte dela."""
    moss = palette.RAMPS["moss_wall"]
    dy, dx = np.mgrid[-4:5, -8:9].astype(float)
    leaf = (np.hypot(dx / (wide + 0.4), dy / (wide * 0.52 + 0.3)) <= 1) & ~((dx > 0) & (np.abs(dy - dx * 0.2) < 0.7))
    for spots, color in ((shift(leaf, 1, 0), palette.BLACK), (leaf, moss[1]), (leaf & ~shift(leaf, 1, 0) & (dx < 1), moss[2])):
        _stamp(out, spots, y, x, palette.rgb(color))


def bones():
    """Embaixo do canil: montes de ossos roídos."""
    h, w = AREA.shape
    heap = fbm(AREA.shape, AREA.cells(2.0), 252, 3)
    earth, bone_tones = palette.RAMPS["kennel_wall"], palette.RAMPS["bone"]
    out = _tint(despeckle(np.digitize(heap, np.quantile(heap, (0.45, 0.80)))), (palette.BLACK, palette.INK, earth[0]))
    tones = [palette.rgb(color) for color in (earth[1], *bone_tones[:2])]
    low = np.quantile(heap, 0.52)
    dy, dx = np.mgrid[-14:15, -14:15]
    rng = Rng(253)
    for _ in range(AREA.amount(315)):
        y, x = rng.randint(0, h), rng.randint(0, w)
        near = (heap[y, x] - low) / (heap.max() - low)
        size, turn = rng.uniform(8, 12), rng.rand() * math.pi
        if near < 0 or rng.rand() > near * 1.5 + 0.05:
            continue
        # O chão está longe e deitado: o osso encurta na altura.
        across, down = math.cos(turn), math.sin(turn)
        shape = bone(dx * across + dy * 1.35 * down, dy * 1.35 * across - dx * down, size)
        rows, columns = (y + dy) % h, (x + dx) % w
        tone = min(1, int(near * 1.6 + rng.rand() * 0.6))
        lit = shape & ~np.roll(shape, 1, 0)
        for mask, color in (
            (np.roll(shape, (2, 1), (0, 1)) & ~shape, palette.rgb(palette.BLACK)),
            (shape, tones[tone]),
            (lit, tones[tone + 1]),
        ):
            out[rows[mask], columns[mask], :3] = color
    return out


def beams():
    """Embaixo do moinho: andaimes de madeira, um sob o outro, cada vez mais
    apagados."""
    h, w = AREA.shape
    y, x = AREA.grid()
    brown = palette.RAMPS["brown"]
    out = _tint(np.zeros(AREA.shape, int), (palette.BLACK,))
    for tones, thick, (down, across), start in (
        ((palette.BLACK, palette.INK, palette.INK), 9, (72, 96), 13),
        ((palette.INK, brown[0], brown[0]), 12, (144, 132), 58),
        ((brown[0], brown[1], brown[1]), 15, (192, 176), 101),
    ):
        slope = (y * across // down + x + start) % across
        for place, wide in ((slope, thick), ((x + start) % across, thick), ((y + start) % down, thick)):
            out[(place >= wide) & (place < wide + 6), :3] = palette.rgb(palette.BLACK)
            for mask, tone in ((place < wide, 1), (place < 2, 2), ((place >= wide - 3) & (place < wide), 0)):
                out[mask, :3] = palette.rgb(tones[tone])
    return out


def _cloud_field(seed, rows, columns, size, stretch, lumps):
    """Nuvens vistas de cima, uma em cada pedaço de uma grade de rows por
    columns, para nenhum canto ficar vazio. Cada bola delas nasce encostada em
    outra, e a nuvem cresce mais para os lados. Devolve a máscara e a luz, que se
    repetem nas bordas."""
    rng = Rng(seed)
    h, w = AREA.shape
    mask, light = np.zeros(AREA.shape, bool), np.zeros(AREA.shape)
    for i in range(rows * columns):
        balls = [(0.0, 0.0, size * rng.uniform(0.75, 1.0))]
        for _ in range(rng.randint(*lumps)):
            x, y, r = balls[rng.randint(0, len(balls))]
            angle, away = rng.rand() * math.tau, r * rng.uniform(0.6, 0.95)
            small = max(size * 0.2, r * rng.uniform(0.55, 0.92))
            balls.append((x + math.cos(angle) * away * stretch, y + math.sin(angle) * away * 0.5, small))
        reach = math.ceil(max(max(abs(x), abs(y)) + r for x, y, r in balls)) + 3
        centered = [(x + reach, y + reach, r) for x, y, r in balls]
        shape, glow, _ = fx.cloud(reach * 2, reach * 2, centered, seed + i, rough=0.06, merge=size / 5.5)
        down, across = np.nonzero(shape)
        down = (down + int((i // columns + rng.rand()) * h / rows)) % h
        across = (across + int((i % columns + rng.rand()) * w / columns)) % w
        mask[down, across], light[down, across] = True, glow[shape]
    # Do lado da sombra, embaixo e à direita, a beira nunca é mais clara que o vizinho de dentro:
    # uma bola que mal aparecia atrás de outra deixava ali um fiapo branco.
    for axis, width in ((0, 2), (0, 1), (1, 2), (1, 1)):
        hem = mask & ~np.roll(mask, -width, axis)
        light[hem] = np.minimum(light, np.roll(light, 1, axis))[hem]
    return mask, light


def _largest(mask, share=1.0):
    """Só as manchas que têm pelo menos esta parte do tamanho da maior."""
    parts, _count = ndimage.label(mask)
    sizes = np.bincount(parts.ravel())
    sizes[0] = 0
    return (sizes >= share * sizes.max())[parts] & mask


def _isle(half, seed):
    """Uma ilha solta no ar, vista do alto e de muito longe: em cima, pasto com mata, e embaixo a
    rocha que a segura, que se desfaz na névoa. As grandes têm lavouras e um rio, que cai pela
    beira. Devolve o número de cada ponto em ISLE_TONES, ou -1 onde só há ar."""
    flat, is_big = 0.46 * half, half > 60
    shape, middle = (round(2.7 * flat + half), round(2.8 * half)), 1.35 * flat
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(float)
    across, down = (x - shape[1] / 2) / half, (y - middle) / flat
    cells = max(6, half // 12)
    blur = lambda number, *grid: fbm(shape, grid, seed + number, 2) - 0.5
    coast = np.hypot(across, down) + blur(0, cells // 2, cells) * 0.9 < 0.86
    top = _largest(ndimage.binary_opening(coast, np.ones((3, 5))))
    out = np.where(top, PASTURE, -1)
    if is_big:
        # Faixas de lavoura, num bairro só.
        along, aside = x + y * 0.6 + blur(7, 9, 9) * 10, y - x * 0.22 + blur(8, 9, 9) * 7
        tone = Rng(seed + 1).rand(97)[(np.floor(along / 30).astype(int) * 7 + np.floor(aside / 9).astype(int)) % 97]
        farmed = top & (blur(2, 2, 2) - 0.25 * across > 0.02)
        out[farmed & (tone < 0.38)], out[farmed & (tone > 0.76)] = FIELD, CROP
    grove = blur(3, max(2, cells // 2), cells) + blur(4, shape[0] // 6, shape[1] // 7) * 0.45
    wood = _largest(ndimage.binary_opening(top & (grove > np.quantile(grove[top], 0.74)), np.ones((3, 4))), 0.02)
    out[wood] = WOOD
    out[wood & ~shift(wood, -1, 0)] = WOOD_SHADE
    # A rocha pende da beira de baixo, mais funda no meio, e as pontas dela somem em xadrez.
    edge = np.where(top.any(0), shape[0] - 1 - top[::-1].argmax(0), -shape[0])
    teeth = fbm((8, shape[1]), (1, max(4, half // 9)), seed + 5, 2)[0]
    deep = 0.95 * half * np.clip(1 - (across[0] / 1.1) ** 2, 0, 1) ** 0.9 * (0.95 * teeth + 0.18)
    below = y - edge
    solid = (below < deep * 0.55) | ((x + y) % 2 == 0)
    out[(below > 0) & (below < deep) & solid] = CLIFF
    if is_big:
        # O rio sai de uma lagoa, dá duas voltas e cai em linha reta.
        run = shape[1] / 2 + half * (0.12 * np.sin(y / half * 6.0 + seed) - 0.10)
        fall = next(column for row, column in enumerate(run[:, 0].astype(int)) if row >= edge[column])
        stream = np.where(y < edge[fall], run, fall + 0.5)
        spring = middle - 0.2 * flat
        wet = (np.abs(x - stream) < 1.6) & (y > spring) | (np.hypot((x - stream) * 0.4, y - spring) < 3)
        out[wet & (out >= 0) & solid] = RIVER
    return out


def sky():
    """O que se vê embaixo da torre suspensa: o ar, poucas ilhas muito longe e as nuvens de baixo,
    pequenas e pálidas. As de perto passam por cima, mais depressa (clouds)."""
    h, w = AREA.shape
    out = _tint(np.zeros(AREA.shape, int), (palette.RAMPS["sky"][AIR],))
    for number, (across, down, half) in enumerate(ISLES):
        isle = _isle(half, 307 + number * 11)
        y, x = np.nonzero(isle >= 0)
        spot = (y + int(down * h) - isle.shape[0] // 2) % h, (x + int(across * w) - isle.shape[1] // 2) % w
        out[spot] = _tint(isle[y, x], ISLE_TONES)
    mask, light = _cloud_field(121, 5, 8, 15, 1.7, (8, 20))
    out[mask] = paint(despeckle(AIR + 1 + np.digitize(light, (0.40, 0.74))), "sky")[mask]
    return out.astype(np.uint8)


def clouds():
    """As nuvens de perto. Elas não fazem sombra: o céu embaixo delas não é um chão."""
    mask, light = _cloud_field(151, 3, 4, 30, 1.45, (14, 34))
    out = paint(despeckle(np.where(mask, 3 + np.digitize(light, (0.22, 0.42, 0.62, 0.84)), 0)), "sky")
    out[~mask] = 0
    return out


def _wreath(t):
    """As bolas de nuvem em volta da clareira, em pixels a partir do canto dela. Cada casa tem
    uma bola na emenda, uma que muda de casa para casa e uma pequena, sempre no mesmo lugar:
    assim qualquer casa emenda com qualquer outra, e a clareira pode ter vários tamanhos."""
    width, height = (side * T for side in CLEARING)
    beat = lambda phase: math.sin(math.tau * (t + phase))
    balls = []
    for turn, (length, put) in enumerate(
        (
            (width, lambda along, out: (along, -out)),
            (height, lambda along, out: (-out, along)),
            (width, lambda along, out: (along, height + out)),
            (height, lambda along, out: (width + out, along)),
        )
    ):
        for k in range(length // T):
            size, out = PUFFS[(k + turn * 5) % len(PUFFS)]
            if k:
                balls.append((*put(k * T, 0.5 + 0.8 * beat(0.1)), 13.5 + 0.6 * beat(0.35)))
                balls.append((*put(k * T + 18, out + 0.9 * beat(0.5 + k * 0.17)), size + 0.5 * beat(k * 0.23)))
            if (k + 1) * T < length:
                balls.append((*put(k * T + 36, 2.0 + 0.8 * beat(0.8)), 11.4 + 0.6 * beat(0.6)))
    corner = ((4, 4, 21, 0), (22, -3, 15, 0.4), (-3, 23, 14, 0.65), (15, 14, 13, 0.2), (-12, -8, 10, 0.85), (33, 1, 12, 0.1))
    for x, y, phase in ((0, 0, 0.0), (width, 0, 0.3), (0, height, 0.55), (width, height, 0.8)):
        across, down = 1 if x == 0 else -1, 1 if y == 0 else -1
        for dx, dy, size, late in corner:
            sway = 0.8 * beat(phase + late)
            balls.append((x + across * (dx + sway), y + down * dy, size + 0.6 * beat(phase + late + 0.25)))
    return balls


def clearing(t):
    """A abertura nas nuvens por onde se vê o andar de baixo da torre, sem o chão dele, que é o
    de below: a orla, que infla e murcha devagar, a sombra dela no chão de lá e a distância, que
    escurece e azula o que está dentro. Do lado de fora é céu, e ela não faz sombra nele."""
    width, height = (side * T + 2 * MARGIN for side in CLEARING)
    balls = [(x + MARGIN, y + MARGIN, size) for x, y, size in _wreath(t)]
    mask, light, _ = fx.cloud(width, height, balls, 5, rough=0.0, merge=4.2)
    inside = np.zeros((height, width), bool)
    inside[MARGIN:-MARGIN, MARGIN:-MARGIN] = True
    out = np.zeros((height, width, 4), np.uint8)
    out[..., :3] = palette.ramp("blue")[0]
    out[inside, 3] = 96
    near = np.any([shift(mask, step, step * 2 // 3) for step in range(1, 10)], 0)
    out[near & inside, 3] = 176
    out[mask] = paint(3 + np.digitize(light, (0.22, 0.42, 0.62, 0.84)), "sky")[mask]
    return out


def _combed(grain, turn, reach):
    """Penteia um ruído: cada ponto fica com a média dos que vêm antes e depois dele no caminho
    que turn aponta, e as manchas viram fios de gás."""
    rows, columns = grain.shape
    look = lambda field, y, x: ndimage.map_coordinates(field, (y % rows, x % columns), order=1, mode="grid-wrap")
    out = grain.copy()
    for way in (-1, 1):
        y, x = np.mgrid[0:rows, 0:columns].astype(float)
        for step in range(1, reach + 1):
            angle = look(turn, y, x)
            y, x = y + way * np.sin(angle), x + way * np.cos(angle)
            out += (1 - step / (reach + 1)) * look(grain, y, x)
    return out


def _gas(seed, half, spots, threads):
    """Gás de nebulosa: a força de cada ponto e o quanto ele está dentro da faixa, que tem half
    pixels do meio à beira. Ela vai de um canto ao outro da folha, e por isso se repete sem
    emenda. Os fios correm no sentido dela. Sai pequeno e cresce, porque pentear é lento."""
    shape = tuple(side // GAS for side in AREA.shape)

    def level(cells, extra, octaves=3):
        field = fbm(shape, AREA.cells(cells), seed + extra, octaves)
        return (field - field.mean()) / field.std()

    h, w = AREA.shape
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    long = math.hypot(1 / w, 1 / h)
    along = (x / shape[1] + y / shape[0] + 26 * long * level(1.2, 1) + 0.22) % 1.0
    band = np.clip(1 - np.abs(along - 0.5) / long / half, -1.2, 1)
    combed = _combed(level(13, 5, 2), math.atan2(-h, w) + 0.42 * level(1.6, 3, 2), 26)
    fine = (combed - combed.mean()) / combed.std()
    force = 1.15 * band + spots * level(2.0, 0) + (threads + 0.16 * np.clip(band, 0, 1)) * fine
    return [ndimage.zoom(field, GAS, order=1, mode="grid-wrap", grid_mode=True) for field in (force, band)]


def _steps(value, cuts):
    """O tom de cada ponto. De um ao outro há uma ladeira de STIPPLE pixels, para pontilhar, da
    mesma largura onde o valor muda devagar e onde ele muda depressa."""
    out = np.zeros(value.shape)
    for cut in cuts:
        # Com uma folga em volta, para a distância valer também do outro lado da emenda.
        inside = np.pad(value > cut, STIPPLE, mode="wrap")
        away = ndimage.distance_transform_edt(inside) - ndimage.distance_transform_edt(~inside)
        out += np.clip(away[STIPPLE:-STIPPLE, STIPPLE:-STIPPLE] / STIPPLE + 0.5, 0, 1)
    return out


def _stars(out, count, chance, seed):
    """Estrelas: a maioria é um ponto apagado, algumas são um ponto claro, poucas são uma cruz e
    raras têm a ponta comprida. chance é o quanto cada lugar as aceita, de 0 a 1."""
    h, w = AREA.shape
    rng, blue = Rng(seed), palette.ramp("blue")
    while count:
        y, x, luck = rng.randint(0, h), rng.randint(0, w), rng.rand()
        if luck > chance[y, x]:
            continue
        count -= 1
        size = luck / chance[y, x]
        rays = (4, 2) if size > 0.99 else (3,) if size > 0.91 else ()
        out[y, x] = (*blue[6 if rays else 5 if size > 0.60 else 2], 255)
        for far, tone in enumerate(rays, 1):
            for dy, dx in ((0, far), (0, -far), (far, 0), (-far, 0)):
                out[(y + dy) % h, (x + dx) % w] = (*blue[tone], 255)
    return out


def abyss():
    """Abismo sem fundo, diferente do buraco comum: um céu lá embaixo, com uma nebulosa violeta
    que o atravessa e a maior parte das estrelas em cima dela. O que passa mais perto é veil."""
    force, band = _gas(173, 118, 0.36, 0.18)
    y, x = AREA.grid()
    tone = _steps(ndimage.gaussian_filter(force, 1.0, mode="wrap"), np.quantile(force, (0.44, 0.68, 0.89, 0.992)))
    out = _tint((tone + BAYER[y % 4, x % 4]).astype(int), (palette.INK, *palette.RAMPS["purple"][:4]))
    return _stars(out, AREA.amount(74), 0.12 + 0.88 * np.clip(band + 0.3, 0, 1), 74)


def veil():
    """A poeira que passa por cima do abismo, mais perto e por isso mais depressa, com umas poucas
    estrelas. A transparência vem lisa, e é o shader que a pontilha, preso ao fundo
    (world/pit.gdshader): dois pontilhados que andam um sobre o outro ferveriam."""
    force, _band = _gas(473, 90, 0.8, 0.30)
    out = _tint(np.zeros(AREA.shape, int), (palette.RAMPS["purple"][2],))
    out[..., 3] = np.round(_steps(ndimage.gaussian_filter(force, 1.0, mode="wrap"), np.quantile(force, (0.66, 0.88))) * 255 / VEIL_STEPS)
    return _stars(out, AREA.amount(6), np.ones(AREA.shape), 77)
