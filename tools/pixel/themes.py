"""Os atlas das dungeons: um por tema, com chão, paredes, quinas e sombras.

O desenho de cada casa fica numa posição fixa do atlas, na mesma ordem para
todos os temas (ver world/tile_atlas.gd). A casa tem 48 pixels de arte.
"""

import math

import numpy as np

from . import emblems, fx, palette, piers, trim
from .ground import (
    T,
    Area,
    Rng,
    bevel,
    despeckle,
    even_out,
    fbm,
    noise,
    over,
    paint,
    per_label,
    quantize,
    relief,
    slabs,
    voronoi,
)
from .masonry import CAP, cap_texture, edge_pieces, finish_face, front, hole_pieces, masonry, niche

COLUMNS, ROWS = 24, 36
# O chão comum cobre a sala inteira, de 20 por 10 casas. O padrão dele é um
# pouco maior que a sala, então nada se repete dentro dela e a sala ao lado
# mostra outro pedaço, sem emenda. O fundo dos buracos segue a mesma conta.
FLOOR, HIGH_FLOOR = Area(12, 22), Area(12, 12)
PIT = Area(12, 22)
# Altura e comprimento de uma tábua do moinho.
PLANK = (16, 96)


# ---------------------------------------------------------------- chãos


def slab_floor(ramp, seed, base, area, unit=24, big=0.5, wobble=1.5, joint=0.20, rough=0.10, tilt=0.05, light=0.16):
    """Lajes de pedra gastas, com junta escura e quina clara."""
    labels = slabs(area.shape, seed, unit, big, wobble)
    slope, distance = bevel(labels, 2.5)
    grain = fbm(area.shape, area.cells(12), seed + 3, 3)
    height = slope * 1.6 + grain * 1.2
    value = level(base + per_label(labels, seed + 1, -tilt, tilt) + wear(area, seed), labels, ramp)
    value = value + relief(height, light) + (grain - 0.5) * rough
    value = value - joint * (distance < 1)
    return quantize(value, ramp), labels, distance


def level(value, labels, ramp):
    """O tom de cada peça, bem no meio de um degrau da rampa: a peça fica lisa,
    e só o relevo e o desgaste a mudam."""
    steps = len(palette.RAMPS[ramp])
    return (np.floor(even_out(value, labels) * steps) + 0.5) / steps


def two_tones(score, labels, base, ramp, share):
    """O tom de base em quase todas as peças e o seguinte numa parte delas, as
    de nota mais alta. O piso fica calmo, e o olho acha quem anda nele."""
    steps = len(palette.RAMPS[ramp])
    score = even_out(score, labels)
    return (np.floor(base * steps) + (score > np.quantile(score, 1.0 - share)) + 0.5) / steps


def wear(area, seed, strength=0.22):
    """Manchas largas, de várias casas: trechos mais claros e mais escuros,
    para a sala não ter o mesmo tom de ponta a ponta."""
    return (fbm(area.shape, area.cells(0.9), seed + 21, 2) - 0.5) * strength


def _spots(index, seed, amount, size, reach):
    """Lugares sorteados, com a janela em volta de cada um já com emenda."""
    rng = Rng(seed)
    h, w = index.shape
    for _ in range(amount):
        y, x = rng.randint(0, h), rng.randint(0, w)
        ry, rx = rng.randint(1, size), rng.randint(2, size + 2)
        dy, dx = np.mgrid[-reach : reach + 1, -reach : reach + 1]
        yield (y + dy) % h, (x + dx) % w, dy / ry, dx / rx


def chips(index, seed, amount=10, drop=1, size=5):
    """Lascas: manchas pequenas um tom abaixo, com borda clara embaixo."""
    out = index.copy()
    rough = noise(index.shape, tuple(max(1, s // 8) for s in index.shape), seed + 40)
    for y, x, dy, dx in _spots(index, seed, amount, size, size + 5):
        mask = dy**2 + dx**2 + rough[y, x] * 0.7 < 1.1
        near = index[y, x]
        out[y[mask], x[mask]] = np.maximum(0, near[mask] - drop)
        rim = np.roll(mask, 1, 0) & ~mask
        out[y[rim], x[rim]] = np.minimum(6, near[rim] + 1)
    return out


def cracks(index, seed, amount=3, length=26, drop=2):
    rng = Rng(seed)
    h, w = index.shape
    out = index.copy()
    for _ in range(amount):
        y, x = rng.rand() * h, rng.rand() * w
        angle = rng.rand() * 6.28
        for _step in range(rng.randint(length // 2, length)):
            iy, ix = int(y) % h, int(x) % w
            out[iy, ix] = max(0, index[iy, ix] - drop)
            below = (iy + 1) % h
            if out[below, ix] == index[below, ix]:
                out[below, ix] = min(6, index[below, ix] + 1)
            angle += (rng.rand() - 0.5) * 1.1
            y += np.sin(angle)
            x += np.cos(angle)
    return out


def floor_stone(ramp, seed, base, area):
    index, _l, _d = slab_floor(ramp, seed, base, area)
    return paint(cracks(chips(index, seed + 60, area.amount(12)), seed + 70, area.amount(3)), ramp)


def floor_castle(ramp, seed, base, area):
    """Piso nobre: lajes quadradas polidas com losango incrustado."""
    y, x = area.grid()
    labels = (y // 48) * area.columns + x // 48
    u, v = (x % 48) - 23.5, (y % 48) - 23.5
    corner = 47 - np.abs(u) - np.abs(v)
    labels = labels * 3 + np.where(corner < 10, 1, 0)
    slope, distance = bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(10), seed, 3)
    tone = base + ((y // 48 + x // 48) % 2) * 0.10 + per_label(labels, seed + 1, -0.03, 0.03)
    value = level(tone + wear(area, seed, 0.20), labels, ramp) + relief(slope * 1.4 + grain * 1.3, 0.15)
    value -= 0.16 * (distance < 1) + 0.14 * (corner < 9)
    # Reflexo do polimento: um par de faixas na diagonal, em algumas lajes.
    across = (x + y) % 96
    shiny = even_out(fbm(area.shape, area.cells(3), seed + 31, 2), labels)
    value += 0.10 * ((across < 13) | (across > 17) & (across < 21)) * (shiny > np.quantile(shiny, 0.62))
    index = chips(quantize(value, ramp), seed + 60, area.amount(5), 1, 4)
    return paint(cracks(index, seed + 7, area.amount(2), 22, 1), ramp)


def floor_ice(ramp, seed, base, area):
    """Neve batida com placas de gelo liso aparecendo."""
    drift = fbm(area.shape, area.cells(2.2), seed, 4)
    grain = fbm(area.shape, area.cells(20), seed + 2, 2)
    waves = fbm(area.shape, area.cells(10, 4), seed + 9, 3)
    snow = drift > np.quantile(drift, 0.24)
    labels, gap = voronoi(area.shape, area.cells(6), seed + 4)
    value = base + 0.10 + relief(waves * 16 + grain * 1.6, 0.11) + (drift - 0.5) * 0.10
    ice = base - 0.04 + per_label(labels, seed + 5, -0.05, 0.05)
    ice = ice + np.where(gap < 1.1, 0.13, 0.0)
    y, x = area.grid()
    ice += np.where(((x + y) % 48 < 5) & (grain > 0.42), 0.12, 0.0)
    value = np.where(snow, value, ice)
    index = quantize(value, ramp)
    border = snow & ~np.roll(snow, -1, 0)
    index[np.roll(border, 1, 0)] = np.maximum(0, index[np.roll(border, 1, 0)] - 1)
    top = snow & ~np.roll(snow, 1, 0)
    index[top] = np.minimum(6, index[top] + 1)
    return paint(index, ramp)


def floor_moss(ramp, seed, base, area):
    """Lajes partidas com capim nas juntas, em moitas espalhadas."""
    index, labels, distance = slab_floor(ramp, seed, base, area, 24, 0.55, 2.6, 0.18, 0.14, 0.06)
    out = paint(cracks(chips(index, seed + 60, area.amount(14)), seed + 70, area.amount(5)), ramp)
    growth = fbm(area.shape, area.cells(6), seed + 8, 3) * 0.6 + fbm(area.shape, area.cells(1.6), seed + 28, 2) * 0.4
    low, high = np.quantile(growth, (0.68, 0.955))
    moss = (distance < 2.0) & (growth > low) | (growth > high)
    height = fbm(area.shape, area.cells(24), seed + 11, 2)
    tone = np.clip(1.0 + base * 1.8 + (height - 0.5) * 3 + relief(height * 6, 0.7), 1, 3).astype(int)
    green = paint(despeckle(tone), "green")
    out[moss] = green[moss]
    shade = np.roll(moss, 1, 0) & ~moss
    out[shade] = paint(np.maximum(0, index - 1), ramp)[shade]
    return out


def floor_kennel(ramp, seed, base, area):
    """Ladrilho de barro em espinha, gasto pelas patas."""
    y, x = area.grid()
    a = (x // 12 + y // 12) % 4
    row, col = y // 12, x // 12
    lying = row * 1000 + (col - a % 2) % (4 * area.columns) + 1000000
    standing = col * 1000 + (row - (a - 2)) % (4 * area.rows)
    _u, labels = np.unique(np.where(a < 2, lying, standing), return_inverse=True)
    labels = labels.reshape(area.shape)
    slope, distance = bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(10), seed, 3)
    worn = fbm(area.shape, area.cells(2.0), seed + 3, 2) + per_label(labels, seed + 1, 0.0, 0.12)
    value = two_tones(worn, labels, base, ramp, 0.16)
    value += relief(slope * 1.3 + grain, 0.13) - 0.15 * (distance < 1)
    return paint(chips(quantize(value, ramp), seed + 9, area.amount(12), 1, 4), ramp)


def floor_wood(ramp, seed, base, area):
    """Tábuas largas, de um tom só cada uma, com riscos de veio, pregos e
    emendas."""
    h, w = area.shape
    y, x = area.grid()
    plank = y // PLANK[0]
    offsets = Rng(seed).randint(0, w, h // PLANK[0])
    labels = plank * (w // PLANK[1]) + ((x + offsets[plank]) % w) // PLANK[1]
    worn = wear(area, seed, 1.0) + per_label(labels, seed + 1, 0.0, 0.5)
    index = quantize(two_tones(worn, labels, base, ramp, 0.28), ramp)
    rng = Rng(seed + 2)
    for top in range(0, h, PLANK[0]):
        for start in range(0, w, PLANK[1]):
            at = start - offsets[top // PLANK[0]]
            _grain(index, rng, top, at)
            for down in (4, 11):
                for along in (4, 92):
                    index[top + down, (at + along) % w] = 1
    inside = y % PLANK[0]
    index += np.where(inside == 0, 1, 0) - np.where(inside == PLANK[0] - 1, 2, 0)
    index -= np.where((x + offsets[plank]) % PLANK[1] == 0, 2, 0)
    return paint(np.clip(index, 0, 6), ramp)


def _grain(index, rng, top, left):
    """Os veios de uma tábua: riscos finos ao comprido, um tom abaixo, que às
    vezes descem uma linha."""
    tone = index[top + 1, left % index.shape[1]]
    for row in rng.choice(np.arange(2, PLANK[0] - 2), rng.randint(2, 5), replace=False):
        start = rng.randint(6, PLANK[1] - 30)
        for along in range(start, min(start + rng.randint(12, 46), PLANK[1] - 6)):
            index[top + row, (left + along) % index.shape[1]] = tone - 1
            if rng.rand() < 0.04 and row < PLANK[0] - 3:
                row += 1


def _veins(index, seed, side=48):
    """Veios de mármore: riscos finos na diagonal, um ou dois por placa, que
    acabam na junta."""
    rng = Rng(seed)
    out = index.copy()
    for top in range(0, index.shape[0], side):
        for left in range(0, index.shape[1], side):
            for _ in range(rng.choice([0, 0, 1, 1, 2])):
                y, x, way = rng.uniform(-10, side), 1.0, rng.uniform(0.3, 0.9)
                while x < side - 2:
                    if 2 <= y < side - 2:
                        spot = top + int(y), left + int(x)
                        out[spot] = max(0, index[spot] - 1)
                    way = min(1.3, max(-0.1, way + rng.uniform(-0.24, 0.24)))
                    x += 1 / max(1, abs(way))
                    y += way / max(1, abs(way))
    return out


def floor_sky(ramp, seed, base, area):
    """Mármore claro em xadrez, com uma cruz de ouro onde as placas se
    encontram."""
    y, x = area.grid()
    big = (y // 48) * area.columns + x // 48
    slope, distance = bevel(big, 2.0)
    tone = base - 0.06 + ((x // 48 + y // 48) % 2) * 0.15 + wear(area, seed, 0.10)
    value = level(tone, big, ramp) + relief(slope * 1.4, 0.15) - 0.10 * (distance < 1)
    out = paint(_veins(quantize(value, ramp), seed + 6), ramp)
    line = distance < 1
    line &= np.minimum(x % 48, 47 - x % 48) + np.minimum(y % 48, 47 - y % 48) < 9
    out[line, :3] = palette.ramp("gold")[3]
    return out


def floor_mine(ramp, seed, base, area):
    """Terra batida, com covas rasas e pedrisco."""
    ground = fbm(area.shape, area.cells(3.0), seed, 4)
    labels, gap = voronoi(area.shape, area.cells(12), seed + 3)
    size = per_label(labels, seed + 4) + (fbm(area.shape, area.cells(1.5), seed + 6, 2) - 0.5) * 0.5
    stone = (gap > 3.2) & (even_out(size, labels) > 0.94)
    height = ground * 14 + np.where(stone, np.minimum(gap - 3.2, 4) * 1.2, 0)
    value = base + relief(height, 0.12) + (ground - 0.5) * 0.24 + np.where(stone, 0.10, 0.0)
    index = np.where(stone, quantize(value, ramp), chips(quantize(value, ramp), seed + 9, area.amount(14), 1, 4))
    under = np.roll(stone, 1, 0) & ~stone
    index[under] = np.maximum(0, index[under] - 1)
    return paint(index, ramp)


def floor_keep(ramp, seed, base, area):
    """Placas escuras e lisas, assentadas em mata-junta, com um cravo vermelho
    apagado onde quatro delas se encontram."""
    y, x = area.grid()
    row = y // 48
    across = (x + (row % 2) * 24) % area.shape[1]
    labels = row * area.columns + across // 48
    slope, distance = bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(12), seed, 3)
    value = level(base - 0.02 + per_label(labels, seed + 1, -0.04, 0.10) + wear(area, seed, 0.16), labels, ramp)
    value += relief(slope * 1.6 + grain * 1.3, 0.14) - 0.16 * (distance < 1)
    index = quantize(value, ramp)
    out = paint(cracks(chips(index, seed + 60, area.amount(5), 1, 4), seed + 5, area.amount(3), 26, 1), ramp)
    stud = np.abs((across + 24) % 48 - 23.5) + np.abs((y + 24) % 48 - 23.5)
    red = palette.ramp("red")
    out[stud < 5, :3] = red[0]
    out[stud < 3, :3] = red[1]
    return out


def shadow_pieces():
    """Sombras suaves no chão, em degraus, da cor da tinta."""
    ink = palette.rgb(palette.INK)
    levels = lambda a: np.round(np.clip(a, 0, 1) * 6) / 6

    def make(alpha):
        image = np.zeros((T, T, 4), np.uint8)
        image[..., :3] = ink
        image[..., 3] = (levels(alpha) * 150).astype(np.uint8)
        return image

    y, x = np.mgrid[0:T, 0:T].astype(float)
    fall = lambda d, reach: np.clip(1 - d / reach, 0, 1) ** 1.3
    return {
        "n": make(fall(y, 26)),
        "w": make(fall(x, 20) * 0.85),
        "e": make(fall(T - 1 - x, 9) * 0.55),
        "s": make(fall(T - 1 - y, 8) * 0.5),
        "nw": make(fall(np.hypot(x, y), 22) * 0.8),
        "ne": make(fall(np.hypot(T - 1 - x, y), 12) * 0.5),
        "sw": make(fall(np.hypot(x, T - 1 - y), 14) * 0.5),
        "se": make(fall(np.hypot(T - 1 - x, T - 1 - y), 8) * 0.4),
    }


def lip_pieces(ramp):
    """Borda do chão alto sobre o chão baixo, vista da casa mais alta."""
    colors = palette.ramp(ramp)
    out = []
    for side in "nesw":
        image = np.zeros((T, T, 4), np.uint8)
        tones = {"n": [5, 4], "w": [6, 5], "e": [1, 3], "s": [6, 4, 2, 1, 1, 1]}[side]
        for i, tone in enumerate(tones):
            i2 = len(tones) - 1 - i if side == "s" else i
            target = {"n": (i, slice(None)), "s": (T - 1 - i2, slice(None)), "w": (slice(None), i), "e": (slice(None), T - 1 - i)}[side]
            image[target] = (*colors[tone], 255)
        out.append(image)
    return out


def pit_dark():
    """O fundo de um buraco comum: breu, com um resto de névoa."""
    out = np.zeros(PIT.shape + (4,), np.uint8)
    out[..., :3] = palette.rgb(palette.BLACK)
    out[..., 3] = 255
    mist = fbm(PIT.shape, PIT.cells(1.6), 61, 4)
    out[mist > np.quantile(mist, 0.80), :3] = palette.rgb(palette.INK)
    return out


def _clouds(seed, rows, columns, size, stretch, lumps):
    """Nuvens vistas de cima, uma em cada pedaço de uma grade de rows por
    columns, para nenhum canto ficar vazio. Cada bola delas nasce encostada em
    outra, e a nuvem cresce mais para os lados. Devolve a máscara e a luz, que se
    repetem nas bordas."""
    rng = Rng(seed)
    h, w = PIT.shape
    mask, light = np.zeros(PIT.shape, bool), np.zeros(PIT.shape)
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


def pit_sky():
    """O céu embaixo da torre suspensa, com as nuvens de longe, pequenas e
    apagadas. As de perto passam por cima (pit_clouds)."""
    haze = fbm(PIT.shape, PIT.cells(0.9), 137, 5)
    index = np.digitize(haze, np.quantile(haze, (0.50, 0.86)))
    mask, light = _clouds(121, 5, 8, 16, 1.7, (8, 20))
    return paint(despeckle(np.where(mask, 1 + np.digitize(light, (0.45, 0.80)), index)), "sky")


def pit_clouds():
    """As nuvens de perto, com a sombra delas no céu de baixo."""
    mask, light = _clouds(151, 3, 4, 30, 1.45, (14, 34))
    shade = np.roll(mask, (18, 11), (0, 1)) & ~mask
    out = paint(despeckle(np.where(mask, 3 + np.digitize(light, (0.22, 0.42, 0.62, 0.84)), 0)), "sky")
    out[~mask] = 0
    out[shade] = (*palette.ramp("blue")[0], 128)
    return out


def pit_abyss():
    """Abismo sem fundo: um céu de estrelas lá embaixo, com névoa violeta,
    diferente do buraco comum."""
    h, w = PIT.shape
    mist = fbm(PIT.shape, PIT.cells(2.0), 73, 4)
    low, middle, high = np.quantile(mist, (0.42, 0.74, 0.93))
    out = paint(despeckle(np.where(mist > high, 2, np.where(mist > middle, 1, 0))), "purple")
    out[mist < low, :3] = palette.rgb(palette.BLACK)
    rng = Rng(74)
    stars = palette.ramp("blue")
    for i in range(PIT.amount(80)):
        y, x = rng.randint(0, h), rng.randint(0, w)
        out[y, x, :3] = stars[rng.randint(3, 6)]
        if i % 11 == 0:
            out[y, x, :3] = stars[6]
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                out[(y + dy) % h, (x + dx) % w, :3] = stars[3]
    return out


# ---------------------------------------------------------------- detalhes


def decal_cracks(ramp, seed):
    base = np.full((T, T), 3)
    out = cracks(base, seed, 2, 34, 2)
    image = paint(out, ramp)
    image[out == base, 3] = 0
    image[:3, :, 3] = image[-3:, :, 3] = image[:, :3, 3] = image[:, -3:, 3] = 0
    return image


def decal_patch(ramp, seed, low, high, cover=0.5, blades=False):
    """Mancha macia: musgo, geada, cascalho."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    away = np.hypot(x - 23.5, y - 23.5) / 24
    lump = fbm((T, T), 5, seed, 3)
    mask = lump - away * 0.55 > 0.5 - cover * 0.45
    grain = fbm((T, T), 16, seed + 3, 2)
    index = np.clip(low + (high - low + 0.99) * (grain * 0.7 + (relief(grain * 8, 0.5) + 0.3) * 0.5), low, high).astype(int)
    image = paint(despeckle(index), ramp)
    image[~mask, 3] = 0
    edge = mask & ~np.roll(mask, -1, 0)
    image[edge, :3] = palette.ramp(ramp)[max(0, low - 1)]
    return image


def decal_dust(ramp, seed):
    """Farinha derramada: um véu que deixa ver o chão, mais cheio no meio, com
    grãos soltos em volta."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    away = np.hypot(x - 23.5, (y - 23.5) * 1.25) / 21
    lump = fbm((T, T), 6, seed, 3) - away * 0.62
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp(ramp)
    for floor, tone, alpha in ((0.10, 3, 70), (0.22, 4, 125), (0.34, 4, 190)):
        image[lump > floor] = (*colors[tone], alpha)
    rng = Rng(seed)
    for _ in range(16):
        turn, far = rng.uniform(0, math.tau), rng.uniform(9, 20)
        gx, gy = int(23.5 + math.cos(turn) * far), int(23.5 + math.sin(turn) * far * 0.8)
        image[gy, gx : gx + rng.randint(1, 3)] = (*colors[4], 190)
    return image


def decal_straw(seed):
    """Fios de palha caídos, cada um com a sombra embaixo."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp("wood")
    for _ in range(8):
        turn, long = rng.uniform(-0.7, 0.7) + rng.choice([0.4, 2.2]), rng.randint(9, 17)
        x0, y0 = rng.uniform(14, 34), rng.uniform(14, 34)
        tone = rng.choice([3, 4, 4, 5])
        for shade in (True, False):
            for i in range(long * 2):
                along = i / 2 - long / 2
                x, y = int(x0 + math.cos(turn) * along), int(y0 + math.sin(turn) * along)
                if shade and image[y + 1, x, 3] < 255:
                    image[y + 1, x] = (*palette.rgb(palette.INK), 90)
                elif not shade:
                    image[y, x] = (*colors[tone + (along > long * 0.3)], 255)
    return image


def decal_scatter(ramp, seed, count, size=3):
    """Pedrinhas soltas com sombra."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp(ramp)
    for _ in range(count):
        r = rng.randint(1, size + 1)
        y, x = rng.randint(6, T - 8), rng.randint(6, T - 8)
        for dy in range(-r, r + 1):
            for dx in range(-r - 1, r + 2):
                if (dy / r) ** 2 + (dx / (r + 1)) ** 2 > 1.05:
                    continue
                tone = 5 if dy < 0 and dx < 1 else 4 if dy <= 0 else 2
                image[y + dy, x + dx] = (*colors[tone], 255)
        for dx in range(-r, r + 2):
            if image[y + r + 1, x + dx, 3] == 0:
                image[y + r + 1, x + dx] = (*palette.rgb(palette.INK), 90)
    return image


def wall_vines(seed):
    """Trepadeira caindo do alto da parede."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp("green")
    for _ in range(4):
        x = rng.randint(6, T - 6)
        long = rng.randint(16, 42)
        for y in range(long):
            x = int(np.clip(x + rng.choice([-1, 0, 0, 1]), 3, T - 5))
            image[y, x] = (*colors[1], 255)
            if y % 3 == 0:
                for dy, dx, tone in ((0, -1, 3), (0, -2, 4), (1, -1, 2), (0, 1, 3), (1, 1, 2), (1, 2, 3)):
                    if 0 <= y + dy < T and 0 <= x + dx < T:
                        image[y + dy, x + dx] = (*colors[tone], 255)
    return image


def wall_icicles(seed):
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp("ice")
    x = 2
    while x < T - 6:
        width = rng.randint(3, 8)
        long = rng.randint(8, 30)
        for y in range(long):
            half = width * (1 - y / long)
            for dx in range(int(np.ceil(half))):
                tone = 5 if dx < half * 0.35 else 4 if dx < half * 0.7 else 2
                image[y, x + dx + int((width - half) / 2)] = (*colors[tone], 255)
        x += width + rng.randint(0, 5)
    image[0:3, :, :3] = colors[5]
    image[0:3, :, 3] = 255
    image[3, ::2] = (*colors[4], 255)
    return image


# ---------------------------------------------------------------- degraus


def ledges(floor, wall, face, seed):
    """Faces dos degraus: a comum, de uma casa, e a dupla, mais escura, com uma
    fiada saliente no meio. O alto leva a quina do chão de cima."""
    top = palette.ramp(floor)
    ink = palette.rgb(palette.INK)

    def crown(image, at=0):
        for i, color in enumerate((top[6], top[5], top[4], ink)):
            image[at + i, :, :3] = color
        part = image[at + 4 : at + 7, :, :3]
        colors = np.array(palette.ramp(wall) + [ink], int)
        dim = (part * 0.62).astype(int)
        part[:] = colors[((dim[..., None, :] - colors) ** 2).sum(-1).argmin(-1)]
        return image

    y = np.arange(T)[:, None] / (T - 1)
    low = finish_face(face + (0.4 - y) * 0.10, wall)
    double = np.concatenate([np.roll(face, 31, 1) - 0.10, face - 0.17 - y * 0.05])
    index = quantize(double, wall, 0, 4)
    index[-1] = 0
    index[-2] = np.minimum(index[-2], 1)
    tall = paint(index, wall)
    colors = palette.ramp(wall)
    for i, color in enumerate((colors[5], colors[4], colors[3], colors[3], colors[2], ink)):
        tall[T - 3 + i, :, :3] = color
    return crown(low), crown(tall)


THEMES = {
    "stone": dict(floor=floor_stone, f="stone_floor", w="stone_wall", face="bricks", cap="slabs", seed=11),
    "castle": dict(floor=floor_castle, f="castle_floor", w="castle_wall", face="bricks", cap="slabs", seed=23, brick=(16, 32)),
    "ice": dict(floor=floor_ice, f="ice_floor", w="ice_wall", face="rock", cap="rock", seed=37),
    "moss": dict(floor=floor_moss, f="moss_floor", w="moss_wall", face="bricks", cap="slabs", seed=41, brick=(16, 24), wobble=2.6),
    "kennel": dict(floor=floor_kennel, f="kennel_floor", w="kennel_wall", face="bricks", cap="slabs", seed=53, brick=(8, 16)),
    "windmill": dict(floor=floor_wood, f="windmill_floor", w="windmill_wall", face="planks", cap="planks", seed=67),
    "sky": dict(floor=floor_sky, f="sky_floor", w="sky_wall", face="bricks", cap="slabs", seed=71, brick=(24, 48)),
    "mine": dict(floor=floor_mine, f="mine_floor", w="mine_wall", face="rock", cap="rock", seed=83),
    "keep": dict(floor=floor_keep, f="keep_floor", w="keep_wall", face="bricks", cap="slabs", seed=97, brick=(16, 32)),
}


def _decals(name, spec):
    seed, floor, wall = spec["seed"], spec["f"], spec["w"]
    cracked = [decal_cracks(floor, seed + i) for i in range(3)]
    rubble = [decal_scatter(wall, seed + 5, 7), decal_scatter(wall, seed + 6, 4, 4)]
    soft = {
        "stone": [decal_patch("stone_floor", seed + 8, 1, 2, 0.35), decal_patch("green", seed + 9, 1, 2, 0.2)],
        "castle": [decal_patch(floor, seed + 8, 2, 3, 0.3), decal_patch(floor, seed + 9, 4, 5, 0.25)],
        "ice": [decal_patch("ice_floor", seed + 8, 5, 6, 0.5), decal_patch("ice_floor", seed + 9, 5, 6, 0.4)],
        "moss": [decal_patch("green", seed + 8, 2, 4, 0.55), decal_patch("green", seed + 9, 2, 5, 0.4)],
        "kennel": [decal_patch("kennel_floor", seed + 8, 1, 2, 0.4), decal_patch("leaf_dry", seed + 9, 2, 4, 0.35)],
        "windmill": [decal_dust("bone", seed + 8), decal_straw(seed + 9)],
        "sky": [decal_patch("sky_floor", seed + 8, 5, 6, 0.35), decal_patch("blue", seed + 9, 4, 5, 0.2)],
        "mine": [decal_scatter("slate", seed + 8, 12), decal_patch("mine_floor", seed + 9, 1, 2, 0.5)],
        "keep": [decal_patch("keep_floor", seed + 8, 1, 2, 0.4), decal_patch("red", seed + 9, 0, 1, 0.25)],
    }[name]
    return cracked + rubble + soft + [decal_cracks(floor, seed + 20)]


def _wall_details(name, spec, variant):
    """O enfeite de cada uma das quatro casas de uma face: um nicho na medida
    do tijolo dela. No gelo e no mato, as três primeiras levam pingentes ou
    trepadeiras."""
    hanging = {"ice": wall_icicles, "moss": wall_vines}.get(name)
    out = []
    for column in range(4):
        if hanging and column < 3:
            image = np.zeros((T, T, 4), np.uint8)
            image[CAP + 1 : T - 2] = hanging(spec["seed"] + variant * 100 + column)[: T - CAP - 3]
        else:
            image = niche(spec, _face_seed(spec, variant), column)
        out.append(image)
    return out


def _face_seed(spec, variant):
    return spec["seed"] + 31 + variant * 3


def atlas(name):
    spec = THEMES[name]
    seed, floor, wall = spec["seed"], spec["f"], spec["w"]
    sheet = np.zeros((ROWS * T, COLUMNS * T, 4), np.uint8)
    put = lambda image, column, row: over(sheet, image, (row * T, column * T))
    put(spec["floor"](floor, seed, 0.42, FLOOR), 0, 12)
    for level, base in enumerate((0.55, 0.68)):
        put(spec["floor"](floor, seed + 5 + level * 5, base, HIGH_FLOOR), 12 * level, 24)
    put(cap_texture(wall, seed + 30, spec["cap"]), 12, 0)
    faces = []
    for variant in range(2):
        faces.append(masonry(spec, _face_seed(spec, variant))[0])
        put(front(spec, faces[-1]), variant * 4, 4)
        for i, image in enumerate(_wall_details(name, spec, variant)):
            put(image, variant * 4 + i, 6)
    edge = edge_pieces(wall)
    dark = np.zeros((T, T, 4), np.uint8)
    dark[..., :3] = palette.rgb(palette.INK)
    dark[..., 3] = 255
    put(dark, 4, 5)
    put(cap_texture(wall, seed + 30, spec["cap"], deep=True), 8, 4)
    put(hole_pieces(wall, seed + 51, faces[0]), 12, 4)
    for i, image in enumerate(_decals(name, spec) + _decals(name, dict(spec, seed=seed + 100))):
        put(image, i % 4, i // 4)
    for i, side in enumerate(("n", "e", "s", "w", "ne", "e_low", "w_low", "nw")):
        put(edge[side], i, 8)
    shadows = shadow_pieces()
    for i, side in enumerate(("n", "e", "s", "w", "ne", "se", "sw", "nw")):
        put(shadows[side], 8 + i, 8)
    low, tall = ledges(floor, wall, faces[1], seed + 90)
    put(low, 0, 10)
    put(tall, 4, 10)
    for i, image in enumerate(lip_pieces(floor)):
        put(image, i, 9)
    put(piers.pier(name, spec), 4, 0)
    put(piers.post(name, spec), 5, 0)
    put(emblems.emblem(name, spec), 16, 0)
    for image, column, row in zip(trim.frame(name, spec), (16, 16, 20, 20), (8, 9, 8, 9)):
        put(image, column, row)
    return sheet
