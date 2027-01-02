"""Os atlas das dungeons: um por tema, com chão, paredes, quinas e sombras.

O desenho de cada casa fica numa posição fixa do atlas, na mesma ordem para
todos os temas (ver world/tile_atlas.gd). A casa tem 48 pixels de arte.
"""

import math

import numpy as np

from . import brinks, emblems, palette, piers, sides, stairs, trim
from .foliage import moss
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
    stipple,
    voronoi,
)
from .masonry import (
    CAP,
    cap_texture,
    finish_face,
    foot_pieces,
    front,
    gloom_pieces,
    hole_pieces,
    lid_rims,
    lid_texture,
    masonry,
    niche,
)

COLUMNS, ROWS = 24, 38
# O chão comum cobre a sala inteira, de 20 por 10 casas. O padrão dele é um
# pouco maior que a sala, então nada se repete dentro dela e a sala ao lado
# mostra outro pedaço, sem emenda. O fundo dos buracos (pits.py) segue a mesma
# conta.
FLOOR, HIGH_FLOOR = Area(12, 22), Area(12, 12)
# As três tábuas de cada casa do moinho, de cima para baixo. Com todas de 16 pixels, três passos do
# Giorgino (5,4 pixels cada um) davam uma tábua quase certa: as juntas deitadas pareciam paradas, e as
# emendas piscavam na tela. Nestas alturas, seja qual for o passo, no máximo uma junta em cada sete cai
# no lugar de outra. Cada trio soma uma casa, para parede, escada e buraco acabarem sempre numa junta.
PLANKS = ((12, 15, 21), (13, 17, 18), (20, 15, 13), (19, 12, 17), (20, 13, 15), (21, 13, 14), (14, 16, 18), (16, 15, 17), (15, 12, 21), (12, 14, 22), (13, 21, 14), (12, 19, 17))
# O comprimento delas, e quanto a emenda de uma fiada se afasta das da fiada de cima.
PLANK_LONG, STAGGER = 150, 18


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
    """Neve pisada, clara e fosca, com a neve nova por cima, covinhas de quem passou e, em poucos
    lugares, as lajes do piso aparecendo. Nada nela brilha nem corre deitado: o que reflete é o
    lago (frozen.py)."""
    drift = fbm(area.shape, area.cells(1.7), seed, 4)
    rank = np.argsort(np.argsort(drift, axis=None), axis=None).reshape(area.shape) / drift.size
    # Quanto mais alto o chão, mais neve nova.
    tone = 4.22 + (base - 0.42) * 3.8
    index = np.floor(tone + rank).astype(int)
    for y, x, dy, dx in _spots(index, seed + 3, area.amount(9), 5, 8):
        away = dy**2 + dx**2
        near, mask = index[y, x], away < 1.0
        out = near.copy()
        out[(away >= 1.0) & (away < 2.0) & (dy + dx > 0.2)] += 1
        out[mask & (dy * 0.8 + dx * 0.5 < 0.1)] -= 1
        index[y, x] = out
    index = np.clip(index, 3, 6)
    fresh = rank >= 1 - (tone % 1)
    index[fresh & ~np.roll(fresh, 1, 0)] = np.minimum(6, int(tone) + 2)
    worn = fresh.mean() > 0.5
    if not worn:
        index[np.roll(fresh, 1, 0) & ~fresh] -= 1
    # As lajes que o vento varreu saem inteiras da neve, e por isso o contorno delas é reto.
    # Redondo é só o do lago.
    labels, _gap = voronoi(area.shape, area.cells(7), seed + 4)
    swept = even_out(fbm(area.shape, area.cells(1.7), seed + 31, 3), labels) + per_label(labels, seed + 33, 0.0, 0.08)
    swept[np.bincount(labels.ravel())[labels] < 420] = 0
    bare = swept > np.quantile(swept, 0.92)
    # A neve em volta é mais alta que elas, e a beira de baixo pega a luz.
    index[~bare & (np.roll(bare, 1, 0) | np.roll(bare, 1, 1))] = int(tone) + 1
    index = despeckle(np.clip(index, 0, 6))
    rng = Rng(seed + 9)
    for _ in range(area.amount(7)):  # Um cristal de neve que brilha.
        y, x = rng.randint(0, area.shape[0]), rng.randint(0, area.shape[1])
        index[y, x] = 6
    out = paint(index, ramp)
    if worn:
        # No chão alto a neve velha é a menor parte. Um tom inteiro abaixo da nova, as manchas
        # redondas dela pareciam poças.
        out[index == 4, :3] = palette.ramp("ice")[4]
    out[bare] = bare_slabs(labels, seed + 35, round(tone))[bare]
    return out


def bare_slabs(labels, seed, snow=4):
    """As lajes do piso da geleira, com junta de um pixel. São quase da cor da neve, só mais
    cinzas, e ela ainda cobre uma ou outra, no tom snow. Escuras e azuis, elas pareciam poça, no
    tema em que o gelo muda o andar."""
    joint = (labels != np.roll(labels, 1, 0)) | (labels != np.roll(labels, 1, 1))
    grain = fbm(labels.shape, tuple(side // 16 for side in labels.shape), seed, 2)
    tone = np.where(per_label(labels, seed + 1) + (grain - 0.5) * 0.5 < 0.2, 1, 2)
    tone[(np.roll(joint, 1, 0) | np.roll(joint, 1, 1)) & ~joint] = 3
    tone[joint] = 0
    stone, white = palette.ramp("sky_floor"), palette.ramp("ice_floor")
    out = np.full(labels.shape + (4,), 255, np.uint8)
    out[..., :3] = np.array([stone[3], white[snow], stone[4], white[5]], np.uint8)[tone]
    return out


def floor_moss(ramp, seed, base, area):
    """Lajes partidas, quase todas de um tom só. O musgo mora em poucas touceiras, que nascem de
    uma junta e somem nela, e o resto do piso fica limpo."""
    labels = slabs(area.shape, seed, 24, 0.55, 2.6)
    slope, distance = bevel(labels, 2.5)
    grain = fbm(area.shape, area.cells(12), seed + 3, 3)
    worn = wear(area, seed, 0.6) + per_label(labels, seed + 1, 0.0, 0.4)
    value = two_tones(worn, labels, 0.35 + (base - 0.42) * 0.9, ramp, 0.16)
    value += relief(slope * 1.6 + grain * 1.2, 0.16) + (grain - 0.5) * 0.12 - 0.17 * (distance < 1)
    index = cracks(chips(quantize(value, ramp), seed + 60, area.amount(12)), seed + 70, area.amount(4))
    # O quanto cada ponto está dentro de uma touceira: 1 no pé dela e 0 na beirada.
    rough = fbm(area.shape, area.cells(14), seed + 8, 3)
    lush = np.full(area.shape, -9.0)
    joints = np.argwhere(distance < 1)
    rng = Rng(seed + 12)
    y, x = area.grid()
    for size, count in ((46, area.amount(0.36)), (20, area.amount(0.36))):
        for row, column in joints[rng.randint(0, len(joints), count)]:
            down = (y - row + area.shape[0] // 2) % area.shape[0] - area.shape[0] // 2
            across = (x - column + area.shape[1] // 2) % area.shape[1] - area.shape[1] // 2
            far = np.hypot(across * rng.uniform(0.6, 0.9), down) / (size * rng.uniform(0.75, 1.15))
            lush = np.maximum(lush, 1 - far)
    # Ele sobe da junta para a quina da laje, e o meio das lajes é o último a sumir.
    lush = lush + (rough - 0.5) * 1.7 - np.minimum(distance, 5) * 0.11
    thread = (distance < 1) & (lush > -0.35) & (fbm(area.shape, area.cells(30), seed + 28, 2) > 0.5)
    out = paint(np.where(thread, 0, index), ramp)
    out[thread, :3] = palette.ramp("moss_wall")[2]
    return grown(out, moss(lush > 0.06, 1.3 + np.clip(lush, 0, 1) * 1.7, seed + 11), index, ramp)


def grown(image, leaves, index, ramp):
    """Assenta o mato no piso: a sombra dele nas pedras e as folhas nos tons de oliva da parede."""
    mask = leaves >= 0
    shade = (np.roll(mask, 1, 0) | np.roll(mask, (1, 1), (0, 1))) & ~mask
    image[shade] = paint(np.maximum(0, index - 1), ramp)[shade]
    image[mask] = paint(np.clip(leaves, 0, 4), "moss_wall")[mask]
    return image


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
    # Um tom só. O que muda de um trecho para o outro é a quina do ladrilho, que some onde as
    # patas mais passam. Manchas de ladrilho claro faziam uma escada no meio da sala.
    worn = even_out(fbm(area.shape, area.cells(1.6), seed + 3, 2), labels)
    edge = np.where(worn > np.quantile(worn, 0.55), 0.35, 1.0)
    value = level(np.full(area.shape, base), labels, ramp) + relief(slope * 1.3 * edge + grain, 0.13) - 0.15 * (distance < 1)
    return paint(chips(quantize(value, ramp), seed + 9, area.amount(12), 1, 4), ramp)


def floor_wood(ramp, seed, base, area):
    """Tábuas largas, de um tom só cada uma, com pregos e emendas. O veio aparece em uma de cada
    três: em todas, o piso inteiro vibrava. A emenda é um tom mais clara que a junta deitada, porque
    andando para cima e para baixo ela aparece e some."""
    w = area.shape[1]
    rows = [high for cell in range(area.rows) for high in PLANKS[cell % len(PLANKS)]]
    tops = np.cumsum([0] + rows[:-1])
    boards = _boards(w, len(rows), Rng(seed))
    labels = np.zeros(area.shape, int)
    for row, (top, high, starts) in enumerate(zip(tops, rows, boards)):
        labels[top : top + high] = row * w + np.searchsorted(starts, np.arange(w), side="right") % len(starts)
    labels = np.unique(labels, return_inverse=True)[1].reshape(area.shape)
    worn = wear(area, seed, 1.0) + per_label(labels, seed + 1, 0.0, 0.5)
    index = quantize(two_tones(worn, labels, base, ramp, 0.16), ramp)
    rng = Rng(seed + 2)
    for top, high, starts in zip(tops, rows, boards):
        for start, end in zip(starts, [*starts[1:], starts[0] + w]):
            if rng.rand() < 1 / 3:
                _grain(index, rng, (top, high), (start, end - start))
            for down in (4, high - 5):
                for along in (start + 4, end - 4):
                    index[top + down, along % w] = 1
        index[top] += 1
        index[top + high - 1] -= 2
        index[top : top + high - 1, starts] -= 1
    return paint(np.clip(index, 0, 6), ramp)


def _boards(wide, rows, rng):
    """Onde começa cada tábua de cada fiada. Os comprimentos variam, e a emenda nunca fica junto da
    emenda da fiada de cima."""
    out = []
    for _ in range(rows):
        above = out[-1] if out else []
        while True:
            long = rng.uniform(0.7, 1.35, round(wide / PLANK_LONG))
            starts = np.sort((np.cumsum(long / long.sum() * wide) + rng.randint(0, wide)).astype(int) % wide)
            far = [min(abs(a - b), wide - abs(a - b)) for a in starts for b in above]
            if not far or min(far) >= STAGGER:
                break
        out.append(starts)
    return out


def _grain(index, rng, across, along):
    """Os veios de uma tábua: riscos finos ao comprido, um tom abaixo, que às
    vezes descem uma linha."""
    (top, high), (left, long) = across, along
    tone = index[top + 1, (left + 1) % index.shape[1]]
    for row in rng.choice(np.arange(2, high - 2), rng.randint(2, 5), replace=False):
        start = rng.randint(6, long - 30)
        for at in range(start, min(start + rng.randint(12, 46), long - 6)):
            index[top + row, (left + at) % index.shape[1]] = tone - 1
            if rng.rand() < 0.04 and row < high - 3:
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


def floor_sky(ramp, seed, base, area, crosses=True):
    """Mármore em placas de dois azuis quase iguais, para o olho achar primeiro quem anda nele. O
    ouro é contado: uma cruz em cada quatro encontros de placas."""
    y, x = area.grid()
    big = (y // 48) * area.columns + x // 48
    slope, distance = bevel(big, 2.0)
    tone = base - 0.06 + ((x // 48 + y // 48) % 2) * 0.15 + wear(area, seed, 0.10)
    value = level(tone, big, ramp) + relief(slope * 1.4, 0.15) - 0.10 * (distance < 1)
    out = paint(_veins(quantize(value, ramp), seed + 6), ramp)
    line = distance < 1
    line &= np.minimum(x % 48, 47 - x % 48) + np.minimum(y % 48, 47 - y % 48) < 9
    line &= ((x + 24) // 48 % 2 == 0) & ((y + 24) // 48 % 2 == 0)
    out[line & crosses, :3] = palette.ramp("gold")[3]
    return out


def floor_mine(ramp, seed, base, area):
    """Terra socada pelos carrinhos, de um tom só. O que a marca são os torrões soltos, que se
    juntam aqui e ali, e os golpes de picareta de quem a abriu."""
    clods, gap = voronoi(area.shape, area.cells(24), seed + 3)
    score = even_out(fbm(area.shape, area.cells(2.2), seed, 3), clods) + per_label(clods, seed + 4, 0.0, 0.34)
    raised, pale = (score > np.quantile(score, 1 - share) for share in (0.08, 0.02))
    lumps = fbm(area.shape, area.cells(7), seed + 6, 3)
    height = lumps * 9 + np.where(raised, np.minimum(gap, 2.4) * 1.5, 0)
    value = (np.floor((base - 0.06) * 7) + 0.5 + pale) / 7 + relief(height, 0.10)
    index = picks(chips(quantize(value, ramp), seed + 5, area.amount(5), 1, 4), seed + 9, area.amount(6))
    return paint(pebbles(index, seed + 40, area.amount(3)), ramp)


def picks(index, seed, amount):
    """Golpes de picareta: riscos curtos na diagonal, dois ou três juntos, com a beira de baixo
    na luz."""
    rng = Rng(seed)
    out = index.copy()
    h, w = index.shape
    for _ in range(amount):
        y, x, turn = rng.randint(0, h), rng.randint(0, w), rng.uniform(-0.75, -0.35) + rng.choice([0, 0, 1.1])
        for stroke in range(rng.randint(1, 4)):
            long = rng.randint(5, 11)
            left, top = x + stroke * rng.randint(5, 8), y + stroke * rng.randint(2, 5)
            for step in range(long):
                spot = int(top + math.sin(turn) * step) % h, int(left + math.cos(turn) * step) % w
                out[spot] = max(0, index[spot] - 1)
                below = (spot[0] + 1) % h, spot[1]
                if 0 < step < long - 1 and out[below] == index[below]:
                    out[below] = min(6, index[below] + 1)
    return out


def pebbles(index, seed, amount):
    """Pedrisco da cor da terra, em punhados de tamanhos diferentes."""
    rng = Rng(seed)
    out = index.copy()
    h, w = index.shape
    for _ in range(amount):
        y, x = rng.randint(0, h), rng.randint(0, w)
        for _stone in range(rng.randint(1, 5)):
            rows = CHIPS[0][rng.randint(3)] if rng.rand() < 0.8 else CHIPS[1][rng.randint(3)]
            top, left = y + int(rng.normal(0, 7)), x + int(rng.normal(0, 11))
            for a, line in enumerate(rows):
                for b, char in enumerate(line):
                    if char != ".":
                        spot = (top + a) % h, (left + b) % w
                        out[spot] = np.clip(index[y, x] + (-1 if char == "-" else int(char) - 3), 0, 6)
    return out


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


def _shade(alpha, strength=150):
    """Sombra em degraus, da cor da tinta."""
    image = np.zeros((T, T, 4), np.uint8)
    image[..., :3] = palette.rgb(palette.INK)
    image[..., 3] = (np.round(np.clip(alpha, 0, 1) * 6) / 6 * strength).astype(np.uint8)
    return image


def _fall(away, reach):
    """A força de uma sombra que acaba a reach pixels de onde nasce."""
    return np.clip(1 - away / reach, 0, 1) ** 1.3


def shadow_pieces():
    """Sombras suaves no chão."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    return {
        "n": _shade(_fall(y, 26)),
        "w": _shade(_fall(x, 20) * 0.85),
        "e": _shade(_fall(T - 1 - x, 9) * 0.55),
        "s": _shade(_fall(T - 1 - y, 8) * 0.5),
        "nw": _shade(_fall(np.hypot(x, y), 22) * 0.8),
        "ne": _shade(_fall(np.hypot(T - 1 - x, y), 12) * 0.5),
        "sw": _shade(_fall(np.hypot(x, T - 1 - y), 14) * 0.5),
        "se": _shade(_fall(np.hypot(T - 1 - x, T - 1 - y), 8) * 0.4),
    }


# A sombra das paredes na neve: a cor, na rampa do piso, e a força de cada um dos três tons.
SNOW_SHADE = 1
SNOW_FORCES = (0, 62, 118, 182)


def _snow_shade(force):
    """Sombra azul, com o pontilhado das luzes entre um tom e o outro."""
    image = np.zeros((T, T, 4), np.uint8)
    image[..., :3] = palette.ramp("ice_floor")[SNOW_SHADE]
    level = np.clip(force, 0, 1) * 3
    step = np.floor(level)
    blend = np.clip((level - step - 0.5) * 1.5 + 0.5, 0, 1)
    step += blend > stipple((T, T))
    image[..., 3] = np.array(SNOW_FORCES, np.uint8)[step.astype(int)]
    return image


def snow_shadows():
    """As sombras das paredes na neve, com o alcance das outras (shadow_pieces). A luz vem do alto
    e da esquerda, então a da face do norte começa na ponta do muro e se afasta dela na diagonal,
    e a do lado do leste também. Nas quinas, uma vira a outra."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    right, down = T - 1 - x, T - 1 - y
    north, west = _fall(y, 26), _fall(x, 20) * 0.85
    turn = np.hypot(x / 20, y / 26)
    slant = lambda ahead, away: np.clip((ahead - away * 0.8) / 6 + 0.5, 0, 1)
    return {
        "n": _snow_shade(north),
        "e": _snow_shade(_fall(right, 9) * 0.55),
        "s": _snow_shade(_fall(down, 8) * 0.5),
        "w": _snow_shade(west),
        "ne": _snow_shade(_fall(np.hypot(right, y), 9) * 0.55),
        "se": _snow_shade(_fall(np.hypot(right, down), 8) * 0.4),
        "sw": _snow_shade(_fall(np.hypot(x, down), 8) * 0.5),
        "nw": _snow_shade(_fall(turn, 1) * (0.85 + 0.15 * y / np.maximum(x + y, 1))),
        "n_start": _snow_shade(north * slant(x, y)),
        "w_start": _snow_shade(west * slant(y, x)),
    }


def well_pieces():
    """O escuro que cerca o andar de baixo, visto pelo buraco que leva a ele: a norte, a leste,
    a sul e a oeste, e nas quinas onde o buraco dobra, de nordeste a noroeste. O do norte começa
    atrás da face, onde ela se desfaz."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    north, east, south, west = (y - 20) / 24, (T - 1 - x) / 18, (T - 1 - y) / 10, x / 18
    bends = [
        np.hypot(np.maximum(ahead, 0), beside)
        for ahead, beside in ((north, east), (south, east), (south, west), (north, west))
    ]
    return [_shade(_fall(away, 1), 200) for away in (north, east, south, west, *bends)]


def lip_pieces(ramp, dim):
    """Borda do chão alto sobre o chão baixo, vista da casa mais alta. dim está em THEMES."""
    colors = palette.ramp(ramp)
    out = []
    for side in "nesw":
        image = np.zeros((T, T, 4), np.uint8)
        tones = {"n": [6, 5, 4], "w": [6, 5], "e": [1, 3], "s": [6, 4, 2, 1, 1, 1]}[side]
        for i, tone in enumerate(tones):
            tone -= dim if tone > 2 else 0
            i2 = len(tones) - 1 - i if side == "s" else i
            target = {"n": (i, slice(None)), "s": (T - 1 - i2, slice(None)), "w": (slice(None), i), "e": (slice(None), T - 1 - i)}[side]
            image[target] = (*colors[tone], 255)
        out.append(image)
    return out


# ---------------------------------------------------------------- detalhes


def decal_cracks(ramp, seed, tone=3, drop=2):
    base = np.full((T, T), tone)
    out = cracks(base, seed, 2, 34, drop)
    image = paint(out, ramp)
    image[out == base, 3] = 0
    image[:3, :, 3] = image[-3:, :, 3] = image[:, :3, 3] = image[:, -3:, 3] = 0
    return image


def decal_patch(ramp, seed, low, high, cover=0.5):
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


def decal_damp(ramp, seed):
    """Umidade, lama ou fuligem: um véu escuro, mais fundo no meio, que deixa ver as juntas do
    piso. A mancha cheia parecia um buraco."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    depth = fbm((T, T), 5, seed, 3) - np.hypot(x - 23.5, y - 23.5) / 44 - 0.3
    image = np.zeros((T, T, 4), np.uint8)
    for floor, alpha in ((0.0, 70), (0.10, 120)):
        image[depth > floor] = (*palette.ramp(ramp)[0], alpha)
    return image


def decal_moss(seed, size):
    """Uma touceira de musgo, de beira recortada."""
    y, x = np.mgrid[0:T, 0:T].astype(float)
    away = np.hypot((x - 23.5) * 0.85, y - 23.5) / size - (fbm((T, T), 6, seed, 2) - 0.5) * 1.5
    leaves = moss(away < 0.9, 2.6 - np.clip(away, 0, 1) * 1.6, seed + 1)
    image = np.zeros((T, T, 4), np.uint8)
    shade = (np.roll(leaves, 1, 0) >= 0) & (leaves < 0)
    image[shade] = (*palette.rgb(palette.INK), 90)
    image[leaves >= 0] = paint(np.clip(leaves, 0, 4), "moss_wall")[leaves >= 0]
    return image


def decal_picks(ramp, seed):
    """Um lugar em que a picareta bateu várias vezes."""
    base = np.full((T, T), 3)
    out = picks(base, seed, 1)
    rng = Rng(seed)
    for i in range(4):
        out = np.where(out != base, out, np.roll(picks(base, seed + i, 1), rng.randint(6, 40, 2), (0, 1)))
    image = paint(np.where(out < 3, 1, 3), ramp)
    image[out == base, 3] = 0
    image[:3, :, 3] = image[-3:, :, 3] = image[:, :3, 3] = image[:, -3:, 3] = 0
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


def _strand(image, colors, start, turn, long, tone):
    """Um fio de palha, com a ponta mais clara e a sombra embaixo."""
    for shade in (True, False):
        for i in range(long * 2):
            along = i / 2 - long / 2
            x, y = int(start[0] + math.cos(turn) * along), int(start[1] + math.sin(turn) * along)
            if shade and image[y + 1, x, 3] < 255:
                image[y + 1, x] = (*palette.rgb(palette.INK), 90)
            elif not shade:
                image[y, x] = (*colors[tone + (along > long * 0.3)], 255)


def decal_straw(seed):
    """Fios de palha caídos."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    for _ in range(8):
        turn, long = rng.uniform(-0.7, 0.7) + rng.choice([0.4, 2.2]), rng.randint(9, 17)
        start = rng.uniform(14, 34), rng.uniform(14, 34)
        _strand(image, palette.ramp("wood"), start, turn, long, rng.choice([3, 4, 4, 5]))
    return image


def decal_hay(seed):
    """Um punhado de palha, com os fios quase todos deitados e os escuros por baixo dos claros."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    for tone in [1] * 6 + [2] * 13 + [3] * 7:
        turn, long = rng.choice([-0.35, 0.1, 0.45, 1.1]) + rng.uniform(-0.2, 0.2), rng.randint(6, 14)
        start = np.clip(rng.normal(24, 6), 12, 36), np.clip(rng.normal(25, 3.5), 16, 34)
        _strand(image, palette.ramp("leaf_dry"), start, turn, long, tone)
    return image


# As lascas soltas, das miúdas às graúdas. Cada algarismo é um tom da rampa, com o topo na luz
# e a face na sombra, e o traço é a sombra no chão.
CHIPS = (
    (("54.", "433", ".--"), (".54", "443", "332", ".--"), ("554.", "3332", ".---")),
    (
        (".554..", "54443.", "443332", ".32222", "..----"),
        ("..5554.", ".554443", "5444332", "3332222", ".------"),
        ("..5..", ".554.", "55443", "44332", "33222", ".----"),
    ),
    (
        ("...555...", "..55544..", ".5554443.", "555444433", "444433332", "433332222", ".32222222", "..-------"),
        ("....5555..", "..55554444", ".555444443", "4444333332", "3333322222", ".222222222", "..--------"),
        (".5555...", "5555544.", "44444443", "34443332", "33333322", "23332222", ".2222222", ".-------"),
    ),
)


def decal_scatter(ramp, seed, counts, dim=0):
    """Lascas caídas, com as miúdas em volta das graúdas. counts é quantas há de cada tamanho,
    na ordem de CHIPS, e dim, quantos tons elas perdem."""
    rng = Rng(seed)
    image = np.zeros((T, T, 4), np.uint8)
    colors = palette.ramp(ramp)
    for size in (2, 1, 0):
        for _ in range(counts[size]):
            rows = CHIPS[size][rng.randint(len(CHIPS[size]))]
            tones = np.array([list(row) for row in rows])
            h, w = tones.shape
            for _try in range(12):
                y, x = (int(np.clip(rng.normal(T / 2, 9) - span / 2, 3, T - 3 - span)) for span in (h, w))
                if image[y - 1 : y + h + 1, x - 1 : x + w + 1, 3].any():
                    continue
                spot = image[y : y + h, x : x + w]
                spot[tones == "-"] = (*palette.rgb(palette.INK), 90)
                for tone in "2345":
                    spot[tones == tone] = (*colors[int(tone) - dim], 255)
                break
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


def ledges(floor, wall, face, dim):
    """Faces dos degraus: a comum, de uma casa, e a dupla, mais escura, com uma
    fiada saliente no meio. O alto leva a quina do chão de cima."""
    top = palette.ramp(floor)
    ink = palette.rgb(palette.INK)

    def crown(image, at=0):
        for i, color in enumerate((top[6 - dim], top[5 - dim], top[4 - dim], ink)):
            image[at + i, :, :3] = color
        part = image[at + 4 : at + 7, :, :3]
        colors = np.array(palette.ramp(wall) + [ink], int)
        shaded = (part * 0.62).astype(int)
        part[:] = colors[((shaded[..., None, :] - colors) ** 2).sum(-1).argmin(-1)]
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


# plaster cobre de cal as paredes das salas. lid é o tom do tampo dos blocos soltos, mais claro
# que o piso ao lado: escuro, com as quatro faces à vista, o bloco parecia um buraco. dim é
# quantos tons descem as quinas claras do chão: num piso escuro, a cor mais clara da rampa dele
# vira um fio branco. black é a rampa da luz que sobe do buraco negro, no tema que tem um.
THEMES = {
    "stone": dict(floor=floor_stone, f="stone_floor", w="stone_brick", face="bricks", cap="slabs", seed=11, lid=0.58),
    "castle": dict(floor=floor_castle, f="castle_floor", w="castle_wall", face="bricks", cap="slabs", seed=23, brick=(16, 32), lid=0.58),
    "ice": dict(floor=floor_ice, f="ice_floor", w="ice_wall", face="rock", cap="rock", seed=37, dark="blue", lid=0.80),
    "moss": dict(floor=floor_moss, f="moss_slab", w="moss_wall", face="bricks", cap="slabs", seed=41, brick=(16, 24), wobble=2.6, far=0.11, lid=0.50),
    "kennel": dict(floor=floor_kennel, f="kennel_floor", w="kennel_wall", face="bricks", cap="slabs", seed=53, brick=(8, 16), dim=2, lid=0.54),
    "windmill": dict(floor=floor_wood, f="windmill_floor", w="windmill_wall", face="planks", cap="planks", seed=67, plaster=True, lid=0.50),
    "sky": dict(floor=floor_sky, f="sky_marble", w="sky_stone", face="bricks", cap="slabs", seed=71, brick=(24, 48), dark="blue", lid=0.62),
    "mine": dict(floor=floor_mine, f="mine_earth", w="mine_rock", face="rock", cap="rock", seed=83, timber=0.05, lid=0.50),
    "keep": dict(floor=floor_keep, f="keep_floor", w="keep_wall", face="bricks", cap="slabs", seed=97, brick=(16, 32), hole=dict(glow="red"), black="purple", dim=1, lid=0.60, top=0.36),
}


def _decals(name, spec):
    seed, floor, wall = spec["seed"], spec["f"], spec["w"]
    # Na neve clara da geleira, a rachadura funda das lajes pareceria um risco de tinta.
    tones = (4, 1) if name == "ice" else (3, 2)
    cracked = [decal_cracks(floor, seed + i, *tones) for i in range(3)]
    # A rocha da mina é bem mais clara que o chão dela: a lasca caída perde um tom.
    dim = int(name == "mine")
    rubble = [decal_scatter(wall, seed + 5, (4, 2, 0), dim), decal_scatter(wall, seed + 6, (3, 1, 1), dim)]
    # As sementes das manchas escuras são escolhidas a dedo: com as do sorteio, duas delas
    # pareciam um 3 e um Z pintados no chão, e a redonda, a sombra de alguém no ar.
    soft = {
        "stone": [decal_damp("stone_floor", seed + 57), decal_moss(seed + 9, 9)],
        "castle": [decal_patch(floor, seed + 8, 2, 3, 0.3), decal_patch(floor, seed + 9, 4, 5, 0.25)],
        "ice": [decal_patch("ice_floor", seed + 8, 5, 6, 0.5), decal_patch("ice_floor", seed + 9, 5, 6, 0.4)],
        "moss": [decal_moss(seed + 8, 12), decal_scatter(floor, seed + 9, (4, 2, 1))],
        "kennel": [decal_damp("kennel_floor", seed + 81), decal_hay(seed + 9)],
        "windmill": [decal_dust("bone", seed + 8), decal_straw(seed + 9)],
        "sky": [decal_patch(floor, seed + 8, 4, 5, 0.35), decal_patch("blue", seed + 9, 4, 5, 0.2)],
        "mine": [decal_scatter(floor, seed + 8, (5, 3, 1)), decal_picks(floor, seed + 9)],
        "keep": [decal_damp("keep_floor", seed + 86), decal_patch("keep_floor", seed + 10, 3, 4, 0.35)],
    }[name]
    return cracked + rubble + soft + [decal_cracks(floor, seed + 20, *tones)]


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
    # A cal cobre só as paredes das salas. O degrau e as paredes do buraco são do que segura o
    # piso, que no moinho é tábua.
    walls = THEMES[name]
    spec = dict(walls, plaster=False)
    seed, floor, wall = spec["seed"], spec["f"], spec["w"]
    sheet = np.zeros((ROWS * T, COLUMNS * T, 4), np.uint8)
    put = lambda image, column, row: over(sheet, image, (row * T, column * T))
    put(spec["floor"](floor, seed, 0.42, FLOOR), 0, 12)
    for level, base in enumerate((0.55, 0.68)):
        put(spec["floor"](floor, seed + 5 + level * 5, base, HIGH_FLOOR), 12 * level, 24)
    put(cap_texture(wall, seed + 30, spec["cap"], spec.get("top", 0.23)), 12, 0)
    put(lid_texture(wall, seed + 300, spec["cap"], spec["lid"]), 5, 0)
    for i, image in enumerate(lid_rims(wall)):
        put(image, 9 + i, 0)
    faces = [masonry(spec, _face_seed(spec, variant))[0] for variant in range(2)]
    for variant in range(2):
        put(front(walls, masonry(walls, _face_seed(walls, variant))[0]), variant * 4, 4)
        for i, image in enumerate(_wall_details(name, walls, variant)):
            put(image, variant * 4 + i, 6)
    put(gloom_pieces(palette.ramp(spec["dark"])[0] if "dark" in spec else palette.rgb(palette.INK)), 8, 4)
    put(hole_pieces(wall, seed + 51, faces[0], 1), 12, 4)
    if name == "sky":
        # O pé das ilhas tem doze casas, guardadas de duas em duas nos lugares de TileAtlas.FEET, e
        # as das pontas ficam onde os outros temas têm as beiras do buraco.
        middle, ends = foot_pieces(spec, seed + 51, np.hstack([faces[0], faces[1], faces[0]]))
        for i, (column, row) in enumerate(((12, 5), (14, 5), (20, 5), (22, 5), (20, 0), (22, 0))):
            piece = np.s_[:, i * 2 * T : (i + 1) * 2 * T]
            put(middle[piece], column, row)
            put(ends[piece], 22, 12 + i * 2)
        for image, column in zip(foot_pieces(spec, seed + 57, faces[0], 40), (12, 20)):
            put(image[:T], column, 7)
        # O piso das ilhas estreitas, sem a cruz, que a beira cortaria ao meio.
        put(floor_sky(floor, seed + 9, 0.42, Area(2, 2), crosses=False), 20, 2)
    else:
        put(hole_pieces(wall, seed + 51, faces[0], **spec.get("hole", {})), 12, 5)
    for i, image in enumerate(_decals(name, spec) + _decals(name, dict(spec, seed=seed + 100))):
        put(image, i % 4, i // 4)
    put(sides.low_backs(walls, seed + 131), 0, 8)
    put(sides.back_ends(), 0, 5)
    for i, image in enumerate(sides.narrow_walls(walls, seed + 121)):
        put(image, *((4 + i * 4, 9) if i < 3 else (i * 4 - 4, 10)))
    for i, side in enumerate("we"):
        put(sides.wide_walls(walls, seed + 141 + i, side), 0, 36 + i)
    for i in range(2):
        put(sides.back(walls, seed + 131 + i), 8 + i * 4, 11)
    shadows = snow_shadows() if name == "ice" else shadow_pieces()
    for i, side in enumerate(("n", "e", "s", "w", "ne", "se", "sw", "nw")):
        put(shadows[side], 8 + i, 8)
    if name == "ice":
        for i, side in enumerate(("n_start", "w_start")):
            put(shadows[side], 21 + i, 8)
    dim = spec.get("dim", 0)
    low, tall = ledges(floor, wall, faces[1], dim)
    put(low, 0, 10)
    put(tall, 4, 10)
    put(stairs.flight(spec, 2), 16, 10)
    put(stairs.flight(spec, 1), 20, 10)
    for i, image in enumerate(well_pieces()):
        put(image, *((20 + i, 11) if i < 4 else (i - 4, 11)))
    for i, image in enumerate(lip_pieces(floor, dim)):
        put(image, i, 9)
    # Em volta do céu da torre não há buraco, e sim ilhas.
    if name != "sky":
        for i, image in enumerate(brinks.pieces(spec, seed + 61, **spec.get("hole", {}))):
            put(image, 22 + i % 2, 12 + i // 2)
    if "black" in spec:
        put(hole_pieces(wall, seed + 51, faces[0], glow=spec["black"]), 20, 4)
        around = brinks.pieces(spec, seed + 61, spec["black"])
        for i, piece in enumerate(brinks.BLACK):
            if piece is not None:
                put(around[piece], 20 + i % 4, 6 + i // 4)
    put(piers.pier(name, spec), 4, 0)
    for i, image in enumerate(emblems.pieces(name, spec)):
        put(image, 16, i * 4)
    for image, column, row in zip(trim.frame(name, spec), (16, 16, 20, 20), (8, 9, 8, 9)):
        put(image, column, row)
    return sheet
