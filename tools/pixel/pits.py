"""O fundo dos buracos, visto de muito alto: cada tema mostra o que há embaixo
dele, sempre escuro, para o vão continuar com cara de vão. O desenho se repete
sem emenda e corre devagar dentro do jogo (world/pit_canvas.gd), com nuvens ou
com a névoa por cima. O do buraco que leva ao andar de baixo é o chão desse
andar, parado.
"""

import math

import numpy as np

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
# O tom do ar embaixo da torre na rampa do céu e o mundo que se vê por ele (_country): pasto,
# mata, duas lavouras, estrada e rio. Cada linha é um passo da névoa, do ar fechado ao limpo.
AIR = 2
VEILS = (
    (palette.RAMPS["sky"][AIR],) * 6,
    ("#547fbe", "#3a7bd0", "#547fbe", "#547fbe", "#547fbe", "#5a93c8"),
    ("#547fbe", "#3265ba", "#5283b0", "#547fbe", "#5a93c8", "#7ba7d8"),
    ("#547fbe", "#3265ba", "#5283b0", "#5a93c8", "#7ba7d8", "#84bdf0"),
)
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


def _country():
    """O mundo visto do alto da torre, sem sair do azul do ar: campos lavrados, mata, um rio e
    uma estrada. Cada lugar é uma coluna de VEILS. Devolve também a distância ao rio ou à
    estrada, o que estiver mais perto.

    Longe assim, a divisa entre duas lavouras não é uma linha: ela ondula um pouco, e cada
    ponto olha para um lado dela ou para o outro, em xadrez."""
    h, w = AREA.shape
    y, x = AREA.grid()
    out = np.zeros(AREA.shape, int)
    stipple = (x + y) % 2 - 0.5
    waver = [3.2 * (fbm(AREA.shape, AREA.cells(50), seed, 2) - 0.5) + 2 * stipple for seed in (331, 337)]
    # Os campos são faixas de lavoura, cada bairro virado para um lado.
    town, _gap = voronoi(AREA.shape, (5, 9), 307, 1.2)
    town = town[np.rint(y + waver[1]).astype(int) % h, np.rint(x + waver[0]).astype(int) % w]
    turn = Rng(309).rand(town.max() + 1)[town] * math.pi
    east, south = x + waver[0], y + waver[1]
    along, across = east * np.cos(turn) + south * np.sin(turn), south * np.cos(turn) - east * np.sin(turn)
    plot = town * 977 + np.floor(along / 24).astype(int) * 31 + np.floor(across / 14).astype(int)
    tone = Rng(311).rand(997)[plot % 997]
    farmed = fbm(AREA.shape, AREA.cells(4.0), 313, 2) + 0.05 * stipple > 0.36
    out[farmed] = np.where(tone < 0.40, 0, np.where(tone < 0.74, 2, 3))[farmed]
    # A mata é feita de copas, mais juntas no meio dela.
    wood = fbm(AREA.shape, AREA.cells(4.5), 317, 4)
    crowns = fbm(AREA.shape, AREA.cells(34, 26), 319, 2)
    out[wood + (crowns - 0.5) * 0.34 + 0.03 * stipple > np.quantile(wood, 0.80)] = 1
    around, down = math.tau * x / w, math.tau * y / h
    road = np.abs(x - w * 0.36 - 60 * np.sin(down + 1.0) - 22 * np.sin(2 * down + 0.4)) % w
    out[road < 1.6] = 4
    river = np.abs(y - h * 0.52 - 74 * np.sin(around + 0.6) - 30 * np.sin(3 * around + 2.0) - 9 * np.sin(7 * around)) % h
    out[river < 5.5] = 5
    return out, np.minimum(river, road)


def sky():
    """O que se vê embaixo da torre suspensa: o ar, o mundo muito longe nos vãos da névoa e as
    nuvens de baixo, pequenas e pálidas. As de perto passam por cima, mais depressa (clouds)."""
    land, away = _country()
    # A névoa se abre em poucos lugares, quase sempre em cima do rio ou da estrada, e aos
    # poucos: entre um passo de VEILS e o seguinte há uma faixa de xadrez.
    haze = fbm(AREA.shape, AREA.cells(1.3), 137, 2) + 0.12 * (fbm(AREA.shape, AREA.cells(14), 139, 2) - 0.5)
    haze -= 0.10 * np.minimum(away, 80) / 80
    shut, clear = np.quantile(haze, (0.64, 0.90))
    y, x = AREA.grid()
    seen = np.clip((haze - shut) / (clear - shut), 0, 1) * (len(VEILS) - 1) + (x + y) % 2 * 0.5
    seen = np.clip(seen.astype(int), 0, len(VEILS) - 1)
    out = _tint(seen * len(VEILS[0]) + land, sum(VEILS, ()))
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
