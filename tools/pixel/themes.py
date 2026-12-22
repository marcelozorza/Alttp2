"""Os atlas das dungeons: um por tema, com chão, paredes, quinas e sombras.

O desenho de cada casa fica numa posição fixa do atlas, na mesma ordem para
todos os temas (ver world/tile_atlas.gd). A casa tem 48 pixels de arte.
"""

import numpy as np

from . import palette
from .ground import (
    T,
    Area,
    Rng,
    bricks,
    despeckle,
    edge_distance,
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

COLUMNS, ROWS = 24, 36
# O chão comum cobre a sala inteira, de 20 por 10 casas. O padrão dele é um
# pouco maior que a sala, então nada se repete dentro dela e a sala ao lado
# mostra outro pedaço, sem emenda. O fundo dos buracos segue a mesma conta.
FLOOR, HIGH_FLOOR = Area(12, 22), Area(12, 12)
PIT = Area(12, 22)
S4 = (4 * T, 4 * T)
STRIP = (T, 4 * T)


def _bevel(labels, width=3.0):
    distance = edge_distance(labels, 5)
    return np.minimum(distance, width) / width, distance


# ---------------------------------------------------------------- chãos


def slab_floor(ramp, seed, base, area, unit=24, big=0.5, wobble=1.5, joint=0.20, rough=0.10, tilt=0.05, light=0.16):
    """Lajes de pedra gastas, com junta escura e quina clara."""
    labels = slabs(area.shape, seed, unit, big, wobble)
    bevel, distance = _bevel(labels, 2.5)
    grain = fbm(area.shape, area.cells(12), seed + 3, 3)
    height = bevel * 1.6 + grain * 1.2
    value = base + per_label(labels, seed + 1, -tilt, tilt) + even_out(wear(area, seed), labels)
    value = value + relief(height, light) + (grain - 0.5) * rough
    value = value - joint * (distance < 1)
    return quantize(value, ramp), labels, distance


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
    bevel, distance = _bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(6), seed, 3)
    value = base + ((y // 48 + x // 48) % 2) * 0.05 + relief(bevel * 1.4 + grain * 1.5, 0.15) + (grain - 0.5) * 0.10
    value += even_out(wear(area, seed, 0.16), labels) - 0.16 * (distance < 1)
    value += np.where(corner < 9, -0.12, 0.0)
    # Reflexo do polimento: faixas largas na diagonal.
    value += np.where(np.sin((x + y) * np.pi / 48 + 0.6) > 0.86, 0.05, 0.0)
    index = quantize(value, ramp)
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
    bevel, distance = _bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(10), seed, 3)
    worn = fbm(area.shape, area.cells(1.8), seed + 3, 4)
    value = base + per_label(labels, seed + 1, -0.06, 0.06) + relief(bevel * 1.3 + grain, 0.13)
    value -= 0.17 * (distance < 1) * (worn < 0.60)
    value += (worn - 0.5) * 0.18
    return paint(chips(quantize(value, ramp), seed + 9, area.amount(12), 1, 4), ramp)


def floor_wood(ramp, seed, base, area):
    """Tábuas largas com veio, pregos e emendas."""
    h, w = area.shape
    y, x = area.grid()
    plank = y // 16
    offsets = Rng(seed).randint(0, w, h // 16)
    labels = plank * (w // 96) + ((x + offsets[plank]) % w) // 96
    grain = noise(area.shape, area.cells(96, 6), seed + 2) * 0.6 + noise(area.shape, area.cells(48, 12), seed + 4) * 0.4
    value = base + per_label(labels, seed + 1, -0.07, 0.07) + (grain - 0.5) * 0.24
    value += even_out(wear(area, seed, 0.18), labels)
    inside = y % 16
    value += np.where(inside == 0, 0.10, 0.0) - np.where(inside == 15, 0.24, 0.0) - np.where(inside == 14, 0.05, 0.0)
    seam = ((x + offsets[plank]) % 96) == 0
    value -= np.where(seam, 0.2, 0.0)
    index = quantize(value, ramp)
    for p in range(h // 16):
        for s in range(w // 96):
            at = (-offsets[p] + s * 96) % w
            for dy in (4, 11):
                for dx in (4, 92):
                    index[p * 16 + dy, (at + dx) % w] = 1
                    index[p * 16 + dy + 1, (at + dx) % w] = min(6, index[p * 16 + dy + 1, (at + dx) % w] + 1)
    return paint(index, ramp)


def floor_sky(ramp, seed, base, area):
    """Mármore claro com faixa dourada fina entre as placas."""
    y, x = area.grid()
    big = (y // 48) * area.columns + x // 48
    _bevelled, distance = _bevel(big, 2.0)
    vein = np.abs(fbm(area.shape, area.cells(4), seed, 4) - 0.5)
    cloudy = fbm(area.shape, area.cells(1.8), seed + 6, 4)
    value = base + ((x // 48 + y // 48) % 2) * 0.09 + (cloudy - 0.5) * 0.18 + relief(_bevelled * 1.2, 0.14)
    value -= np.where(vein < 0.010, 0.13, 0.0)
    out = paint(quantize(value, ramp), ramp)
    line = distance < 1
    line &= np.minimum(x % 48, 47 - x % 48) + np.minimum(y % 48, 47 - y % 48) < 9
    out[line, :3] = palette.ramp("gold")[3]
    return out


def floor_mine(ramp, seed, base, area):
    """Terra batida com pedrisco e sulcos."""
    ground = fbm(area.shape, area.cells(3.4), seed, 5)
    labels, gap = voronoi(area.shape, area.cells(12), seed + 3)
    size = per_label(labels, seed + 4) + (fbm(area.shape, area.cells(1.5), seed + 6, 2) - 0.5) * 0.5
    stone = (gap > 3.2) & (even_out(size, labels) > 0.82)
    height = ground * 14 + np.where(stone, np.minimum(gap - 3.2, 4) * 1.2, 0)
    value = base + relief(height, 0.12) + (ground - 0.5) * 0.24 + np.where(stone, 0.10, 0.0)
    index = quantize(value, ramp)
    under = np.roll(stone, 1, 0) & ~stone
    index[under] = np.maximum(0, index[under] - 1)
    return paint(index, ramp)


def floor_keep(ramp, seed, base, area):
    """Ladrilho escuro do trono: placas grandes com moldura vermelha fina."""
    y, x = area.grid()
    u, v = np.abs((x % 48) - 23.5), np.abs((y % 48) - 23.5)
    ring = np.maximum(u, v)
    labels = ((y // 48) * area.columns + x // 48) * 3 + np.where(ring < 15, 1, 0)
    bevel, distance = _bevel(labels, 2.0)
    grain = fbm(area.shape, area.cells(8), seed, 3)
    value = base + relief(bevel * 1.6 + grain * 1.5, 0.15) + (grain - 0.5) * 0.10 - 0.17 * (distance < 1)
    value += np.where(ring < 15, 0.05, 0.0) + ((x // 48 + y // 48) % 2) * 0.03
    value += even_out(wear(area, seed, 0.18), labels)
    index = quantize(value, ramp)
    out = paint(cracks(index, seed + 5, area.amount(4), 26, 1), ramp)
    inlay = (ring > 16.0) & (ring < 18.0)
    red = paint(np.where((x % 48 < 24) == (y % 48 < 24), 1, 0) + (v < u), "red")
    out[inlay] = red[inlay]
    return out


# ---------------------------------------------------------------- paredes


def face_bricks(ramp, seed, height=12, length=24, wobble=1.2, rough=0.12, base=0.50):
    """Face de tijolos: rodapé escuro, luz no alto."""
    labels = bricks(STRIP, seed, height, length, 4, wobble)
    _u, labels = np.unique(labels, return_inverse=True)
    labels = labels.reshape(STRIP)
    bevel, distance = _bevel(labels, 2.4)
    grain = fbm(STRIP, (4, 16), seed + 3, 3)
    y = np.arange(T)[:, None] / (T - 1)
    value = base + per_label(labels, seed + 1, -0.07, 0.07) + relief(bevel * 2.0 + grain * 1.4, 0.17, False)
    value += (grain - 0.5) * rough - 0.17 * (distance < 1) + (0.5 - y) * 0.16
    return value


def face_rock(ramp, seed, count=49, base=0.46):
    """Rocha bruta: blocos irregulares."""
    labels, gap = voronoi(STRIP, 36, seed, 1.0)
    lumps = fbm(STRIP, (3, 12), seed + 2, 4)
    height = np.minimum(gap, 6) * 0.7 + lumps * 10
    y = np.arange(T)[:, None] / (T - 1)
    value = base + per_label(labels, seed + 1, -0.06, 0.06) + relief(height, 0.15, False)
    value += (0.5 - y) * 0.18 - np.where(gap < 1.3, 0.13, 0)
    return value


def face_planks(ramp, seed, base=0.50):
    """Paredes de tábua em pé com vigas."""
    y, x = np.mgrid[0:T, 0 : 4 * T]
    plank = x // 12
    grain = noise(STRIP, (4, 96), seed + 2) * 0.6 + noise(STRIP, (8, 48), seed + 5) * 0.4
    value = base + per_label(plank, seed + 1, -0.06, 0.06) + (grain - 0.5) * 0.22
    value += np.where(x % 12 == 0, 0.09, 0) - np.where(x % 12 == 11, 0.22, 0)
    value += (0.5 - y / (T - 1)) * 0.12
    beam = (y < 7) | (y > 41)
    band = base + 0.10 + np.where((y == 0) | (y == 42), 0.14, 0) - np.where((y == 6) | (y == 47), 0.2, 0)
    band = band + (noise(STRIP, (24, 6), seed + 8) - 0.5) * 0.16
    value = np.where(beam, band, value)
    value -= np.where((y == 7) | (y == 8), 0.14, 0)
    return value


def finish_face(value, ramp):
    index = quantize(value, ramp, 0, 6)
    index[-1] = 0
    index[-2] = np.minimum(index[-2], 1)
    index[0] = np.minimum(6, index[0] + 1)
    return paint(index, ramp)


CAP = 12


def with_cap(face, cap, ramp):
    """A casa da face: 12 pixels do topo da parede e, abaixo, a face, com a
    quina clara e a sombra que ela joga no alto da face."""
    out = np.concatenate([cap[-CAP:], face[: T - CAP - 2], face[-2:]])
    colors = palette.ramp(ramp)
    for y, tone in ((CAP - 4, 3), (CAP - 3, 4), (CAP - 2, 5), (CAP - 1, 4)):
        out[y, :, :3] = colors[tone]
    out[CAP, :, :3] = palette.rgb(palette.INK)
    index = np.arange(CAP + 1, CAP + 4)
    out[index, :, :3] = (out[index, :, :3] * np.array([0.55, 0.68, 0.82])[:, None, None]).astype(np.uint8)
    snap = np.array(colors + [palette.rgb(palette.INK)], int)
    part = out[index, :, :3].astype(int)
    nearest = ((part[..., None, :] - snap) ** 2).sum(-1).argmin(-1)
    out[index, :, :3] = snap[nearest]
    return out


def cap_texture(ramp, seed, style, deep=False):
    """O topo das paredes: escuro, para o olho ficar na sala. O miolo de uma
    parede grossa é ainda mais escuro, até sumir no breu."""
    grain = fbm(S4, 8, seed, 3)
    if style == "rock":
        labels, gap = voronoi(S4, 64, seed + 2)
        line = gap < 1.4
    elif style == "planks":
        y, x = np.mgrid[0:192, 0:192]
        line = (x % 16 == 0) | ((y + (x // 16) * 40) % 96 == 0)
    else:
        labels = slabs(S4, seed + 2, 24, 0.6, 1.2)
        line = edge_distance(labels, 2) < 1
    if deep:
        out = paint(np.zeros(S4, int), ramp)
        out[line, :3] = palette.rgb(palette.INK)
        return out
    value = 0.23 + (grain - 0.5) * 0.12 - np.where(line, 0.10, 0) + np.where(np.roll(line, 1, 0) & ~line, 0.035, 0)
    return paint(quantize(value, ramp, 0, 2), ramp)


def edge_pieces(ramp, light=4):
    """Bordas do topo da parede, uma casa por lado, e as quinas de dentro."""
    colors = palette.ramp(ramp)
    ink = palette.rgb(palette.INK)
    pieces = {}
    empty = lambda: np.zeros((T, T, 4), np.uint8)
    # (cor, posição a partir da borda)
    lines = [ink, colors[light + 1], colors[light], colors[light - 1], colors[1]]
    widths = [1, 1, 2, 1, 2]
    profile = [c for c, w in zip(lines, widths) for _ in range(w)]
    dim = [ink, colors[light - 1], colors[light - 1], colors[light - 2], colors[1], colors[1]]

    def strip(side, tones):
        image = empty()
        for i, color in enumerate(tones):
            target = {"n": (i, slice(None)), "s": (T - 1 - i, slice(None)), "w": (slice(None), i), "e": (slice(None), T - 1 - i)}[side]
            image[target] = (*color, 255)
        return image

    pieces["n"] = strip("n", dim)
    pieces["s"] = strip("s", profile)
    pieces["w"] = strip("w", dim)
    pieces["e"] = strip("e", profile[:6])
    for name in "we":
        low = pieces[name].copy()
        low[: CAP - 4] = 0
        pieces[name + "_low"] = low
    for name, (sy, sx) in {"nw": (0, 0), "ne": (0, 1)}.items():
        image = empty()
        tones = profile[:6] if sy else dim
        for i in range(6):
            for j in range(6):
                y = T - 1 - i if sy else i
                x = T - 1 - j if sx else j
                image[y, x] = (*tones[max(i, j)], 255)
        pieces[name] = image
    return pieces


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


def hole_pieces(ramp, seed, face):
    """A parede do buraco, que some no escuro."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    index = quantize(face - 0.10, ramp, 0, 6)
    y = np.arange(T)[:, None]
    fade = y / T * 6.0 + noise(STRIP, (6, 24), seed) * 1.4 - 1.0
    index = np.maximum(-1, index - np.maximum(0, fade).astype(int))
    out = np.zeros(STRIP + (4,), np.uint8)
    out[..., :3] = colors[np.maximum(index, 0)]
    out[..., 3] = np.where(index >= 0, 255, 0)
    out[0, :, :3] = colors[5]
    out[1, :, :3] = colors[3]
    return out


def pit_dark():
    """O fundo de um buraco comum: breu, com um resto de névoa."""
    out = np.zeros(PIT.shape + (4,), np.uint8)
    out[..., :3] = palette.rgb(palette.BLACK)
    out[..., 3] = 255
    mist = fbm(PIT.shape, PIT.cells(1.6), 61, 4)
    out[mist > np.quantile(mist, 0.80), :3] = palette.rgb(palette.INK)
    return out


def _puffs(seed, clouds, size, stretch):
    """Nuvens feitas de bolas, vistas de cima: cada bola nasce encostada em
    outra, e a nuvem cresce mais para os lados. Devolve a altura de cada pixel
    e a luz da bola que está por cima, mais alta perto do brilho dela."""
    rng = Rng(seed)
    h, w = PIT.shape
    top, light = np.zeros(PIT.shape), np.zeros(PIT.shape)
    for _ in range(clouds):
        balls = [(rng.randint(0, h), rng.randint(0, w), size * rng.uniform(0.75, 1.0))]
        for _more in range(rng.randint(8, 16)):
            y, x, r = balls[rng.randint(0, len(balls))]
            angle, away = rng.rand() * 2 * np.pi, r * rng.uniform(0.6, 0.95)
            small = max(size * 0.28, r * rng.uniform(0.6, 0.95))
            balls.append((y + np.sin(angle) * away * 0.7, x + np.cos(angle) * away * stretch, small))
        for y, x, r in balls:
            reach = int(r) + 1
            dy, dx = np.mgrid[-reach : reach + 1, -reach : reach + 1]
            inside = r * r - dy**2 - dx**2
            rows, cols = (int(y) + dy) % h, (int(x) + dx) % w
            tall = np.sqrt(np.maximum(inside, 0))
            over_it = (inside > 0) & (tall > top[rows, cols])
            top[rows[over_it], cols[over_it]] = tall[over_it]
            light[rows[over_it], cols[over_it]] = (1.0 - np.hypot(dy + r * 0.36, dx + r * 0.22) / r)[over_it]
    return top, light


def pit_sky():
    """O céu embaixo da torre suspensa, com as nuvens de longe, pequenas e
    apagadas. As de perto passam por cima (pit_clouds)."""
    haze = fbm(PIT.shape, PIT.cells(0.9), 137, 3)
    index = np.where(haze > np.quantile(haze, 0.62), 3, 2)
    top, light = _puffs(121, 26, 12, 1.25)
    index = np.where(top > 0, np.where(light > 0.2, 4, 3), index)
    return paint(despeckle(index), "blue")


def pit_clouds():
    """As nuvens de perto, com a sombra delas no céu de baixo."""
    top, light = _puffs(150, 12, 32, 1.2)
    cloud = top > 0
    shade = np.roll(cloud, (14, 9), (0, 1)) & ~cloud
    index = np.where(cloud, np.where(light > 0.40, 6, np.where(light > -0.10, 5, 4)), 1)
    out = paint(despeckle(index), "blue")
    out[~(cloud | shade)] = 0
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
    """Mancha macia: musgo, geada, farinha, cascalho."""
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


def carpet(ramp, _seed):
    """Tapete de 3x3 casas: quinas, bordas e meio. A do meio se repete."""
    side = 3 * T
    y, x = np.mgrid[0:side, 0:side]
    away = np.minimum(np.minimum(x, side - 1 - x), np.minimum(y, side - 1 - y))
    u, v = np.abs((x % 48) - 23.5), np.abs((y % 48) - 23.5)
    lozenge = u + v
    index = np.full((side, side), 2)
    # Trama: fios um tom abaixo, em espinha.
    index[((x + y) % 6 == 0) & (y % 2 == 0)] = 1
    index[(lozenge > 15) & (lozenge < 18)] = 3
    index[(lozenge > 18) & (lozenge < 20)] = 1
    index[lozenge < 6] = 3
    index[lozenge < 3] = 4
    index[(u > 20) & (v > 20) & (lozenge > 43)] = 1
    out = paint(index, ramp)
    # Barra: friso escuro, ouro com brilho e friso escuro.
    bar = np.full((side, side), 1)
    band = away < 15
    out[band] = paint(bar, ramp)[band]
    gold = paint(np.where(((x + y) % 48 < 5), 4, 3), "gold")
    for low, high in ((4, 6), (12, 14)):
        line = (away >= low) & (away < high)
        out[line] = gold[line]
    along = np.where(np.minimum(x, side - 1 - x) == away, y, x)
    studs = (away >= 8) & (away < 10) & ((along + 7) % 12 < 2)
    out[studs] = gold[studs]
    out[(away < 1) & ((x + y) % 3 == 0), 3] = 0
    out[away < 1, :3] = palette.rgb(palette.INK)
    return out


def wall_vines(seed, ramp="green"):
    """Trepadeira caindo do alto da parede."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp(ramp)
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


def wall_broken(ramp, seed, face):
    """Pedaço da parede com tijolos faltando."""
    index = quantize(face[:, :T] - 0.17, ramp, 1, 3)
    y, x = np.mgrid[0:T, 0:T].astype(float)
    away = np.hypot((x - 23) / 15, (y - 22) / 11)
    mask = away + (fbm((T, T), 8, seed, 2) - 0.5) * 0.9 < 0.85
    image = paint(index, ramp)
    image[~mask, 3] = 0
    rim = np.roll(mask, 1, 0) & ~mask
    image[rim] = (*palette.ramp(ramp)[5], 255)
    top = np.roll(mask, -1, 0) & ~mask
    image[top] = (*palette.ramp(ramp)[0], 255)
    return image


# ------------------------------------------- bloqueios feitos da parede


def _crack(shape, seed, center, rays, reach):
    """Rachadura em estrela. Devolve a profundidade: 2 no miolo, 1 na beira."""
    rng = Rng(seed)
    h, w = shape
    deep = np.zeros(shape, int)

    def walk(y, x, angle, steps, thick):
        for i in range(steps):
            iy, ix = int(round(y)), int(round(x))
            if not (0 <= iy < h and 0 <= ix < w):
                return
            deep[iy : iy + thick, ix : ix + thick] = 2
            angle += (rng.rand() - 0.5) * 1.2
            y += np.sin(angle)
            x += np.cos(angle)
            if thick == 2 and i > steps * 0.45:
                thick = 1
            if steps > 10 and rng.rand() < 0.07:
                walk(y, x, angle + rng.choice([-0.9, 0.9]), steps // 3, 1)

    turn = rng.rand() * 6.28
    for i in range(rays):
        angle = turn + i * 6.283 / rays + (rng.rand() - 0.5) * 0.5
        walk(center[0], center[1], angle, int(reach * (0.7 + 0.5 * rng.rand())), 2)
    cy, cx = np.mgrid[0:h, 0:w]
    hole = np.hypot((cy - center[0]) / 5.0, (cx - center[1]) / 7.0) + (fbm(shape, 12, seed, 2) - 0.5) * 1.3 < 0.8
    deep[hole] = 2
    return deep


def _cracked(image, ramp, seed, center, rays=7, reach=26):
    """Abre a rachadura no desenho: miolo de tinta e beira clara, a marca que
    ensina onde a bomba serve."""
    out = image.copy()
    deep = _crack(image.shape[:2], seed, center, rays, reach)
    core = deep == 2
    light = np.array(palette.ramp(ramp)[6], np.uint8)
    dark = np.array(palette.ramp(ramp)[1], np.uint8)
    lit = (np.roll(core, 1, 0) | np.roll(core, 1, 1)) & ~core
    dim = (np.roll(core, -1, 0) | np.roll(core, -1, 1)) & ~core & ~lit
    solid = image[..., 3] > 0
    out[lit & solid, :3] = light
    out[dim & solid, :3] = dark
    out[core & solid, :3] = palette.rgb(palette.INK)
    return out


def _board(image, a, b, thick=9):
    """Tábua pregada de a até b, em (x, y)."""
    h, w = image.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(float)
    ax, ay, bx, by = *a, *b
    long = np.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / long, (by - ay) / long
    along = (x - ax) * ux + (y - ay) * uy
    across = -(x - ax) * uy + (y - ay) * ux
    inside = (along >= 0) & (along <= long) & (np.abs(across) <= thick / 2)
    wood = palette.ramp("wood")
    shade = np.roll(inside, 3, 0) & ~inside
    image[shade & (image[..., 3] > 0), :3] = palette.rgb(palette.INK)
    tone = 4 + (across < -thick / 2 + 1.5).astype(int) - (across > thick / 2 - 2).astype(int) * 2
    vein = np.sin(along * 0.35 + np.sin(along * 0.11) * 3 + across * 1.7) > 0.86
    tone = np.where(vein, 3, tone)
    image[inside, :3] = np.array(wood, np.uint8)[tone[inside]]
    rim = (np.abs(across) > thick / 2 + 0.2) & (np.abs(across) <= thick / 2 + 1.2) & (along >= -1) & (along <= long + 1)
    rim |= (np.abs(across) <= thick / 2 + 0.2) & (((along < 0) & (along >= -1.2)) | ((along > long) & (along <= long + 1.2)))
    image[rim & ~inside, :3] = palette.rgb(palette.INK)
    image[rim & ~inside, 3] = 255
    iron = palette.ramp("iron")
    for at in (5, long - 6):
        nx, ny = int(ax + ux * at), int(ay + uy * at)
        for dy, dx, t in ((0, 0, 5), (0, 1, 4), (1, 0, 3), (1, 1, 1)):
            if 0 <= ny + dy < h and 0 <= nx + dx < w:
                image[ny + dy, nx + dx, :3] = iron[t]


def _sides(image, ramp):
    """Quina clara dos dois lados, para a parede que fica solta no corredor."""
    colors = palette.ramp(ramp)
    for i, color in enumerate((palette.rgb(palette.INK), colors[4], colors[3], colors[1])):
        image[:, i, :3] = color
        image[:, -1 - i, :3] = color
    return image


def broken_walls(ramp, seed, wall, cap):
    """Parede rachada e, na segunda fileira, com tábuas: duas casas de frente,
    a de uma casa e o topo da que fica de lado."""
    out = np.zeros((2 * T, 4 * T, 4), np.uint8)
    top = _sides(cap[:T, :T].copy(), ramp)
    single = _sides(wall[:, T : 2 * T].copy(), ramp)
    out[:T, : 2 * T] = _cracked(wall[:, : 2 * T], ramp, seed + 1, (29, 48), 8, 34)
    out[:T, 2 * T : 3 * T] = _cracked(single, ramp, seed + 2, (30, 24), 7, 21)
    out[:T, 3 * T :] = _cracked(top, ramp, seed + 3, (28, 24), 6, 24)
    out[T:] = out[:T]
    pair, one, over_top = out[T:, : 2 * T], out[T:, 2 * T : 3 * T], out[T:, 3 * T :]
    _board(pair, (5, 40), (90, 20))
    _board(pair, (6, 19), (91, 38))
    _board(one, (3, 39), (44, 20), 8)
    _board(one, (3, 20), (44, 38), 8)
    _board(over_top, (3, 14), (44, 18), 8)
    _board(over_top, (3, 36), (44, 31), 8)
    return out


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
    "castle": dict(floor=floor_castle, f="castle_floor", w="castle_wall", face="bricks", cap="slabs", seed=23, brick=(16, 32), carpet="red"),
    "ice": dict(floor=floor_ice, f="ice_floor", w="ice_wall", face="rock", cap="rock", seed=37),
    "moss": dict(floor=floor_moss, f="moss_floor", w="moss_wall", face="bricks", cap="slabs", seed=41, brick=(16, 24), wobble=2.6),
    "kennel": dict(floor=floor_kennel, f="kennel_floor", w="kennel_wall", face="bricks", cap="slabs", seed=53, brick=(8, 16)),
    "windmill": dict(floor=floor_wood, f="windmill_floor", w="windmill_wall", face="planks", cap="planks", seed=67),
    "sky": dict(floor=floor_sky, f="sky_floor", w="sky_wall", face="bricks", cap="slabs", seed=71, brick=(24, 48)),
    "mine": dict(floor=floor_mine, f="mine_floor", w="mine_wall", face="rock", cap="rock", seed=83),
    "keep": dict(floor=floor_keep, f="keep_floor", w="keep_wall", face="bricks", cap="slabs", seed=97, brick=(16, 32), carpet="red"),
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
        "windmill": [decal_patch("bone", seed + 8, 4, 5, 0.45), decal_patch("bone", seed + 9, 3, 5, 0.3)],
        "sky": [decal_patch("sky_floor", seed + 8, 5, 6, 0.35), decal_patch("blue", seed + 9, 4, 5, 0.2)],
        "mine": [decal_scatter("slate", seed + 8, 12), decal_patch("mine_floor", seed + 9, 1, 2, 0.5)],
        "keep": [decal_patch("keep_floor", seed + 8, 1, 2, 0.4), decal_patch("red", seed + 9, 0, 1, 0.25)],
    }[name]
    return cracked + rubble + soft + [decal_cracks(floor, seed + 20)]


def _wall_details(name, spec, face):
    seed, wall = spec["seed"], spec["w"]
    broken = [wall_broken(wall, seed + i, np.roll(face, i * 37, 1)) for i in range(2)]
    vines = [wall_vines(seed + i, "green") for i in range(2)]
    ice = [wall_icicles(seed + i) for i in range(4)]
    chosen = broken + broken
    if name == "ice":
        chosen = ice[:3] + broken[:1]
    elif name == "moss":
        chosen = vines + [wall_vines(seed + 7)] + broken[:1]
    out = []
    for image in chosen:
        lowered = np.zeros_like(image)
        lowered[CAP + 1 : T - 2] = image[: T - CAP - 3]
        out.append(lowered)
    return out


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
        s = seed + 31 + variant * 3
        if spec["face"] == "bricks":
            h, l = spec.get("brick", (12, 24))
            faces.append(face_bricks(wall, s, h, l, spec.get("wobble", 1.2)))
        elif spec["face"] == "rock":
            faces.append(face_rock(wall, s))
        else:
            faces.append(face_planks(wall, s))
        put(with_cap(finish_face(faces[-1], wall), cap_texture(wall, seed + 30, spec["cap"]), wall), variant * 4, 4)
    edge = edge_pieces(wall)
    dark = np.zeros((T, T, 4), np.uint8)
    dark[..., :3] = palette.rgb(palette.INK)
    dark[..., 3] = 255
    put(dark, 4, 5)
    put(cap_texture(wall, seed + 30, spec["cap"], deep=True), 8, 4)
    put(hole_pieces(wall, seed + 51, faces[0]), 12, 4)
    for i, image in enumerate(_wall_details(name, spec, faces[0]) + _wall_details(name, dict(spec, seed=seed + 100), faces[1])):
        put(image, i, 6)
    for i, image in enumerate(_decals(name, spec) + _decals(name, dict(spec, seed=seed + 100))):
        put(image, i % 4, i // 4)
    for i, side in enumerate(("n", "e", "s", "w", "ne", "e_low", "w_low", "nw")):
        put(edge[side], i, 8)
    shadows = shadow_pieces()
    for i, side in enumerate(("n", "e", "s", "w", "ne", "se", "sw", "nw")):
        put(shadows[side], 8 + i, 8)
    wall_face = with_cap(finish_face(faces[0], wall), cap_texture(wall, seed + 30, spec["cap"]), wall)
    put(broken_walls(wall, seed + 80, wall_face, cap_texture(wall, seed + 30, spec["cap"])), 11, 9)
    low, tall = ledges(floor, wall, faces[1], seed + 90)
    put(low, 0, 10)
    put(tall, 4, 10)
    for i, image in enumerate(lip_pieces(floor)):
        put(image, i, 9)
    if "carpet" in spec:
        put(carpet(spec["carpet"], seed + 60), 8, 9)
    return sheet
