"""O que fica deitado no chão: placas, interruptores, trilho, encaixes das
grades, chão de gelo e a soleira da saída. Pintado de cima, em camadas com
bisel, com a mesma luz do resto."""

import math

import numpy as np

from . import fx, palette
from .ground import T, Rng, despeckle, fbm, paint, relief, voronoi

S = 48


def grid(w=S, h=S):
    """Coordenadas a partir do centro."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return x - (w - 1) / 2, y - (h - 1) / 2


def box(x, y, hw, hh, r=3.0):
    """Quanto o ponto está para dentro de um retângulo de cantos redondos."""
    qx, qy = np.abs(x) - hw + r, np.abs(y) - hh + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def disc(x, y, r, flat=0.86):
    return r - np.hypot(x, y / flat)


def diamond(x, y, r, flat=0.86):
    return (r - np.abs(x) - np.abs(y / flat)) * 0.72


def layer(image, d, ramp, base, bevel=2.0, lift=1.6, line=True, glow=None, grain=0.0):
    """Uma camada: contorno, bisel e tom. glow ignora a luz."""
    inside = d > 0
    if line:
        rim = (d <= 0) & (d > -1.05)
        image[rim, :3] = palette.rgb(palette.INK)
        image[rim, 3] = 255
    height = np.clip(d / bevel, 0, 1) * lift
    value = np.full(d.shape, base) + relief(height, 0.20) + grain * 0.12
    if glow is not None:
        value = np.full(d.shape, glow) + np.clip(d / 9.0, 0, 1) * 0.25
    steps = len(palette.RAMPS[ramp])
    colors = np.array(palette.ramp(ramp), np.uint8)
    image[inside, :3] = colors[np.clip((value * steps).astype(int), 0, steps - 1)][inside]
    image[inside, 3] = 255
    return image


def _grain(seed, shape=(S, S)):
    return fbm(shape, 8, seed, 2) - 0.5


def switch(pressed):
    """Interruptor quadrado com a gema em losango, a mesma do bloco pesado."""
    x, y = grid()
    image = fx.blank(S, S)
    grain = _grain(3)
    layer(image, box(x, y, 21, 20, 4), "iron", 0.46, 2.0, 1.6, grain=grain)
    layer(image, box(x, y, 17, 16, 3), "iron", 0.08, 2.0, -1.4, line=False)
    drop = 1 if pressed else -2
    if not pressed:
        layer(image, box(x, y - 2.5, 15.5, 13.5, 3), "slate", 0.22, 2.0, 0.6)
    layer(image, box(x, y - drop, 15.5, 13.5, 3), "slate", 0.40 if pressed else 0.62, 2.4, 1.8, grain=grain)
    gem = diamond(x, y - drop, 10.5)
    layer(image, gem, "gold", 0.62, 1.5, 1.6)
    layer(image, gem - 2.4, "fire" if pressed else "red", 0.5, 3.0, 2.4, glow=0.66 if pressed else None)
    return image


def dial(left=0.0):
    """Placa de tempo: disco com doze marcas no sulco. left é a fração do tempo
    que resta, e zero é a placa solta."""
    x, y = grid()
    image = fx.blank(S, S)
    lit = left > 0
    grain = _grain(5)
    layer(image, disc(x, y, 22.5), "iron", 0.46, 2.0, 1.6, grain=grain)
    layer(image, disc(x, y, 19), "iron", 0.10, 1.5, -1.2, line=False)
    turn = (np.arctan2(x, -y / 0.86) / math.tau) % 1.0
    radius = np.hypot(x, y / 0.86)
    marks = 12
    near = np.abs((turn * marks) % 1.0 - 0.5) < 0.36
    groove = (radius > 14.0) & (radius < 18.4) & near
    on = np.floor(turn * marks) < math.ceil(left * marks - 1e-6)
    dark, bright = palette.ramp("green")[2], palette.ramp("green")[6]
    image[groove, :3] = dark
    image[groove & on & lit, :3] = bright
    image[groove & on & lit & (radius < 15.2), :3] = palette.ramp("green")[5]
    drop = 1 if lit else -2
    if not lit:
        layer(image, disc(x, y - 2.0, 12.4), "slate", 0.22, 2.0, 0.6)
    layer(image, disc(x, y - drop, 12.4), "slate", 0.42 if lit else 0.62, 2.2, 1.8, grain=grain)
    layer(image, disc(x, y - drop, 7.2), "gold", 0.60, 1.4, 1.5)
    layer(image, disc(x, y - drop, 5.4), "green", 0.52, 3.0, 2.2, glow=0.72 if lit else None)
    if not lit:
        shine = np.hypot(x + 1.8, y - drop + 2.2) < 1.3
        image[shine, :3] = palette.ramp("green")[6]
    return image


def message(t, lit=False):
    """Placa de aviso: disco de ouro num aro de pedra, com a exclamação e um
    brilho que passa. Acesa, o disco inteiro clareia."""
    x, y = grid()
    image = fx.blank(S, S)
    layer(image, disc(x, y + 2, 22.4, 0.90), "slate", 0.20, 2.0, 0.6)
    layer(image, disc(x, y, 22.4, 0.90), "slate", 0.58, 2.4, 1.7, grain=_grain(8))
    coin = disc(x, y, 17.4, 0.90)
    layer(image, coin, "gold", 0.62 if not lit else 0.86, 2.2, 1.6)
    layer(image, coin - 3.4, "gold", 0.54 if not lit else 0.80, 1.4, -1.0, line=False)
    ink = palette.rgb("#9e2439")
    stem = (np.abs(x) < 3.4 - (y + 9.5) * 0.10) & (y > -10) & (y < 2.6)
    for at, color in ((1, palette.ramp("gold")[5]), (0, ink)):
        mark = np.roll(stem, at, 0) | (np.hypot(x, y - 7.2 - at) < 2.9)
        image[mark, :3] = color
    if not lit:
        sweep = np.abs((x + y * 0.6) - (t * 120 - 60)) < 3.0
        image[sweep & (coin > 0) & (coin <= 3.4), :3] = palette.rgb(palette.WHITE)
    return image


def slot(w, h, ramp):
    """Encaixe da grade no chão: o que se vê dela aberta."""
    wide, tall = w * T, h * T
    x, y = grid(wide, tall)
    image = fx.blank(wide, tall)
    if h == 1:
        d = box(x, y - tall / 2 + 11, wide / 2 - 2, 6.5, 3)
    else:
        d = box(x, y - 2, 20, tall / 2 - 5, 4)
    layer(image, d, "iron", 0.40, 1.6, 1.4)
    if ramp:
        layer(image, d - 2.6, ramp, 0.40, 1.2, 1.0, line=False)
    layer(image, d - 4.2, "iron", 0.02, 1.0, -0.6, line=False)
    if h > 1:
        hollow = d > 9.5
        image[hollow] = 0
        rim = (d <= 9.5) & (d > 8.4)
        image[rim, :3] = palette.rgb(palette.INK)
    # Pontas recolhidas, alinhadas com as barras.
    colors = palette.ramp(ramp or "steel")
    spots = []
    if h == 1:
        count = max(4, round(wide / 13))
        half = wide / 2 - 5
        spots = [(-half + i * 2 * half / (count - 1), tall / 2 - 11) for i in range(count)]
    else:
        for py in (-tall / 2 + 14, 2, tall / 2 - 10):
            spots += [(-13, py), (13, py)]
    for px, py in spots:
        d = np.hypot(x - px, (y - py) * 1.2)
        image[d < 2.6, :3] = colors[2]
        image[np.hypot(x - px + 0.5, (y - py + 0.6) * 1.2) < 1.6, :3] = colors[4]
    return image


def rail(mask):
    """Trilho do bloco pesado: canal rebaixado, com borda de ferro nos lados
    sem trilho vizinho. mask soma 1 cima, 2 direita, 4 baixo, 8 esquerda."""
    y, x = np.mgrid[0:T, 0:T]
    image = fx.blank(T, T)
    image[..., :3] = palette.ramp("iron")[0]
    image[..., 3] = 118
    iron = palette.ramp("iron")
    ink = palette.rgb(palette.INK)
    # Sulcos do piso, por onde o bloco tomba.
    seam = ((x - 23) % 48 == 0) | ((y - 23) % 48 == 0)
    del seam
    sides = {
        1: (y, x),
        2: (T - 1 - x, y),
        4: (T - 1 - y, x),
        8: (x, y),
    }
    for bit, (away, along) in sides.items():
        if mask & bit:
            continue
        for i, color in enumerate((ink, iron[5] if bit in (1, 8) else iron[3], iron[4] if bit in (1, 8) else iron[2], iron[2], ink)):
            line = away == i
            image[line, :3] = color
            image[line, 3] = 255
        if bit in (1, 8):
            deep = (away > 4) & (away < (11 if bit == 1 else 8))
            image[deep, 3] = np.maximum(image[deep, 3], 176)
        bolt = (away >= 1) & (away <= 3) & (np.abs(along - 24) <= 1)
        image[bolt, :3] = iron[5]
        image[bolt & (away == 3), :3] = iron[1]
    return image


def _fissures(shape, seed, count, length):
    """Rachaduras que andam tortas, afinam e soltam ramos. Devolve a força do
    traço em cada pixel, de 0 a 1."""
    rng = Rng(seed)
    h, w = shape
    mark = np.zeros(shape)
    todo = [(rng.rand() * h, rng.rand() * w, rng.rand() * math.tau, length * (0.6 + 0.6 * rng.rand())) for _ in range(count)]
    while todo:
        y, x, angle, left = todo.pop()
        total = left
        while left > 0:
            at = int(y) % h, int(x) % w
            mark[at] = max(mark[at], 0.35 + 0.65 * left / total)
            if rng.rand() < 0.10:
                angle += (rng.rand() - 0.5) * 1.5
            if left > 12 and rng.rand() < 0.045:
                side = 1 if rng.rand() < 0.5 else -1
                todo.append((y, x, angle + (0.6 + 0.5 * rng.rand()) * side, left * 0.55))
            y += math.sin(angle) * 0.86
            x += math.cos(angle)
            left -= 1
    return mark


# Feixes de reflexo do gelo: onde passam, meia largura e força.
ICE_SHEEN = ((22, 15, 1.3), (47, 3, 1.4), (118, 9, 1.0), (176, 22, 1.5), (208, 4, 1.4), (218, 1, 1.4), (292, 12, 1.2), (314, 2, 1.2), (352, 5, 1.0))


def _ice_sheet(side, seed):
    """Lago congelado que se repete sem emenda: placas um pouco inclinadas, que
    quebram os reflexos onde duas se encontram, e a água funda por baixo."""
    shape = (side, side)
    y, x = np.mgrid[0:side, 0:side]
    rng = Rng(seed + 60)
    warp = fbm(shape, 14, seed + 2, 2) - 0.5
    labels, gap = voronoi(shape, (5, 4), seed + 5, 1.15)
    bend = lambda a: np.round(a * 14).astype(int)
    bent = (y + bend(warp)) % side, (x + bend(np.roll(warp, 97, 0))) % side
    labels, gap = labels[bent], gap[bent]
    count = labels.max() + 1
    tilt, slip = rng.rand(count) - 0.5, rng.rand(count) * 90
    value = 3.25 + tilt[labels] * 0.7 + (fbm(shape, 40, seed + 3, 2) - 0.5) * 0.8
    value -= fx.ease(fbm(shape, 4, seed, 4) + warp * 0.10, 0.46, 0.68) * 1.5
    run = (x + y + warp * 16 + slip[labels]) % side
    along = fbm(shape, 5, seed + 21, 2)
    for k, (at, half, power) in enumerate(ICE_SHEEN):
        away = np.abs((run - at + side / 2) % side - side / 2)
        reach = fx.ease(np.roll(along, k * 61, 1), 0.36, 0.62)
        value += power * fx.ease(half * (0.5 + 0.5 * reach) - away, -0.5, 2.5) * reach
    index = despeckle(np.clip(np.floor(value), 0, 5).astype(int))
    lift = lambda at, up: index.__setitem__(at, np.clip(index[at] + up, 0, 6))
    # Emendas das placas e rachaduras: fio claro com a sombra logo abaixo.
    seam = (gap < 0.8) & (fbm(shape, 9, seed + 31, 2) > 0.42)
    mark = _fissures(shape, seed + 40, 7, 60)
    line = seam | (mark > 0)
    lift(np.roll(line, 1, 0) & ~line, -1)
    lift(line, np.where(seam, 2, np.where(mark > 0.55, 3, 1))[line])
    for _ in range(80):  # Riscos finos na diagonal.
        step = np.arange(rng.randint(4, 16))
        top, left = rng.randint(0, side, 2)
        lift(((top - step) % side, (left + step) % side), 1)
    for _ in range(60):  # Bolhas presas.
        top, left = rng.randint(0, side, 2)
        lift((top, left), 2)
        lift(((top + 1) % side, left), -1)
    return paint(index, "frost")


def ice_floor():
    """Chão de gelo liso: 8 por 8 casas que se repetem e, na nona coluna, as
    beiradas de neve de cima, da direita, de baixo e da esquerda."""
    side = 8 * T
    out = np.zeros((side, side + T, 4), np.uint8)
    out[:, :side] = _ice_sheet(side, 7)
    dark, light, white = (palette.ramp("frost")[i] for i in (1, 4, 6))
    rough = np.round((fbm((T, T), (1, 6), 21, 2)[0] - 0.5) * 6).astype(int)
    away = np.arange(T)[:, None] - (4 + rough)
    for row in range(4):
        piece = np.zeros((T, T, 4), np.uint8)
        for where, color in ((away < 0, (*white, 255)), (away == 0, (*light, 255)), (away == 1, (*dark, 150))):
            piece[where] = color
        out[row * T : (row + 1) * T, side:] = np.rot90(piece, -row)
    return out


def exit_door():
    """Vão da saída, com a luz de fora: 108 por 48."""
    w, h = 108, 48
    y, x = np.mgrid[0:h, 0:w].astype(float)
    image = fx.blank(w, h)
    gold, stone = palette.ramp("gold"), palette.ramp("slate")
    inside = (x >= 12) & (x < w - 12)
    dither = ((x.astype(int) + y.astype(int)) % 2) * 0.5
    # Mais claro embaixo, de onde vem o dia, com dois degraus.
    tone = 3.2 + y / h * 2.6 - np.abs(x - w / 2) / w * 1.6 + dither * 0.7
    image[inside, :3] = np.array(gold, np.uint8)[np.clip(tone.astype(int), 2, 5)][inside]
    image[inside, 3] = 255
    white = inside & (tone > 5.4)
    image[white, :3] = palette.rgb(palette.WHITE)
    for at in (14, 30):
        image[inside & (y == at), :3] = gold[2]
        image[inside & (y == at + 1), :3] = palette.rgb(palette.WHITE)
    for left in (2, w - 12):
        for i in range(10):
            color = [palette.rgb(palette.INK), stone[4], stone[5], stone[4], stone[3], stone[3], stone[2], stone[2], stone[1], palette.rgb(palette.INK)]
            tone_index = i if left == 2 else i
            image[:, left + i, :3] = color[tone_index]
            image[:, left + i, 3] = 255
        for at in (0, 15, 31, 47):
            image[at, left : left + 10, :3] = palette.rgb(palette.INK)
            if at + 1 < h:
                image[at + 1, left + 1 : left + 9, :3] = stone[5]
    return image


def exit_beam():
    """O facho da saída no chão da sala, em três faixas pontilhadas."""
    w, h = 144, 60
    y, x = np.mgrid[0:h, 0:w].astype(float)
    up = (h - 1 - y) / h
    half = 40 + up * 26
    away = np.abs(x - (w - 1) / 2)
    image = fx.blank(w, h)
    color = palette.ramp("gold")[5]
    strength = (1 - up) * np.clip((half - away) / 14, 0, 1)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    threshold = bayer[y.astype(int) % 4, x.astype(int) % 4]
    steps = np.floor(strength * 3 + threshold).clip(0, 3)
    image[..., :3] = color
    image[..., 3] = (steps * 34).astype(np.uint8)
    return image
