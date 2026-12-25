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
# O tom do ar embaixo da torre na rampa do céu, as ilhas que passam por ele, muito longe (o meio
# de cada uma, em fração da folha, e metade da largura dela), e as cores delas, todas perto do
# azul do ar: pasto, mata e a sombra dela, duas lavouras, o rio e a rocha que segura tudo.
AIR = 2
ISLES = ((0.25, 0.30, 138), (0.44, 0.53, 30), (0.73, 0.72, 104), (0.91, 0.47, 40), (0.60, 0.13, 24))
ISLE_TONES = ("#5a93c8", "#547fbe", "#3a7bd0", "#5283b0", "#7ba7d8", "#84bdf0", "#3265ba")
PASTURE, WOOD, WOOD_SHADE, FIELD, CROP, RIVER, CLIFF = range(7)
# A clareira nas nuvens da torre (clearing): as casas da folha, a folga em volta para a orla
# e a sombra dela, em pixels, e o raio e o avanço da bola grande de cada casa da orla.
CLEARING = (6, 4)
MARGIN = 42
PUFFS = ((16.5, 6), (12.5, -3), (17.5, 9), (13.5, 1), (15.5, -5), (17.5, 4))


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
    de below: a orla, que infla e murcha devagar, a sombra dela e a distância, que escurece e
    azula o que está dentro."""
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
    out[shift(mask, 12, 7) & ~inside, 3] = 128
    out[mask] = paint(3 + np.digitize(light, (0.22, 0.42, 0.62, 0.84)), "sky")[mask]
    return out


def abyss():
    """Abismo sem fundo: um céu de estrelas lá embaixo, com névoa violeta,
    diferente do buraco comum."""
    h, w = AREA.shape
    haze = fbm(AREA.shape, AREA.cells(2.0), 73, 4)
    low, middle, high = np.quantile(haze, (0.42, 0.74, 0.93))
    out = paint(despeckle(np.where(haze > high, 2, np.where(haze > middle, 1, 0))), "purple")
    out[haze < low, :3] = palette.rgb(palette.BLACK)
    rng = Rng(74)
    stars = palette.ramp("blue")
    for i in range(AREA.amount(80)):
        y, x = rng.randint(0, h), rng.randint(0, w)
        out[y, x, :3] = stars[rng.randint(3, 6)]
        if i % 11 == 0:
            out[y, x, :3] = stars[6]
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                out[(y + dy) % h, (x + dx) % w, :3] = stars[3]
    return out
