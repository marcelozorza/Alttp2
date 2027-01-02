"""As peças dos trechos largos de chão, quatro por tema, de 2 por 2 a 4 por 3 casas, para os
salões não ficarem vazios: um selo gasto, uma grelha antiga, uma rachadura com capim. São só
desenho, rente ao piso, nas cores dele e mais quietas que as do centro (emblems.py), para
ninguém as tomar por um mecanismo.

Em cada tema vêm primeiro as que alguém assentou ali, que o jogo põe aos pares, em espelho, e
depois as que o tempo fez, que ficam sozinhas (world/floor_patches.gd).
"""

import math

import numpy as np

from . import palette
from .arenas import straw
from .emblems import Canvas, bone, crown, hew, paw, stones
from .ground import T, even_out, fbm, per_label, quantize, relief, voronoi
from .themes import bare_slabs
from .track import shift, tone


def _sized(columns, rows):
    return Canvas((rows * T, columns * T))


def _box(c, inset=0):
    """Distância de cada ponto à beira de um retângulo, para dentro, com inset de folga."""
    return np.minimum(c.shape[1] / 2 - inset - np.abs(c.x), c.shape[0] / 2 - inset - np.abs(c.y))


def _segment(c, a, b):
    """Distância de cada ponto ao trecho de a a b, e quanto dele já passou, de 0 a 1."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    along = np.clip(((c.x - a[0]) * dx + (c.y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(c.x - a[0] - along * dx, c.y - a[1] - along * dy), along


def _wander(draw, a, b, stride, sway):
    """Um caminho tremido de a a b, em passos de uns stride pixels que saem até sway da reta."""
    far = math.hypot(b[0] - a[0], b[1] - a[1])
    count = max(2, round(far / stride))
    side = -(b[1] - a[1]) / far, (b[0] - a[0]) / far
    points, off = [a], 0.0
    for i in range(1, count):
        off = np.clip(off * 0.55 + draw.uniform(-1, 1) * sway, -sway, sway)
        at = (i + draw.uniform(-0.25, 0.25)) / count
        points.append((a[0] + (b[0] - a[0]) * at + side[0] * off, a[1] + (b[1] - a[1]) * at + side[1] * off))
    return [*points, b]


def _rift(c, seed, a, b, wide, forks=5, sway=7.0):
    """Rachadura de a a b, com galhos: quanto falta de cada ponto até a beira dela, acima de 0
    dentro, e os pontos por onde ela passa."""
    draw = np.random.default_rng(seed)
    depth = np.full(c.shape, -1e3)

    def split(points, width_at):
        for i, (p, q) in enumerate(zip(points, points[1:])):
            far, along = _segment(c, p, q)
            np.maximum(depth, width_at((i + along) / (len(points) - 1)) - far, out=depth)

    trunk = _wander(draw, a, b, 9, sway)
    split(trunk, lambda t: 0.4 + wide * np.sin(math.pi * np.clip(t, 0, 1)) ** 0.8)
    heading = math.atan2(b[1] - a[1], b[0] - a[0])
    for i in range(forks):
        from_ = trunk[int((i + draw.uniform(0.3, 1.0)) / (forks + 0.4) * (len(trunk) - 1))]
        turn = heading + (1 if i % 2 else -1) * draw.uniform(0.55, 1.15)
        long = draw.uniform(14, 30)
        tip = from_[0] + math.cos(turn) * long, from_[1] + math.sin(turn) * long
        split(_wander(draw, from_, tip, 7, sway * 0.45), lambda t: 0.3 + wide * 0.42 * (1 - t))
    return depth, trunk


def _open(c, depth, ramp, light=4, dark=0):
    """Pinta uma rachadura: o fundo escuro e a beirada de baixo, que pega a luz aqui e ali."""
    cleft = depth > 0
    lip = (shift(cleft, 1) | shift(cleft, 0, 1)) & ~cleft & (c.noise(11, 5) > 0.44)
    c.fill(lip, light, ramp)
    c.fill(cleft, np.where(depth > 0.9, dark, dark + 1), ramp)


def _blades(c, draw, x, y, count, tall, tones, ramp="green"):
    """Uma moita baixa: folhas finas que saem do mesmo pé e se abrem para os lados."""
    h, w = c.shape
    colors = np.array(palette.ramp(ramp), np.uint8)
    for i in np.argsort(draw.uniform(0, 1, count)):
        lean = ((i + 0.5) / count * 2 - 1) * 1.05 + draw.uniform(-0.15, 0.15)
        long = tall * draw.uniform(0.62, 1.0) * (1 - 0.30 * abs(lean))
        foot = x + lean * 2.4
        index = tones[min(len(tones) - 1, int(draw.uniform(0, 1) * len(tones)))]
        for step in np.arange(0, long, 0.5):
            t = step / long
            column = int(round(foot + math.sin(lean) * step * (0.7 + 0.5 * t) + (w - 1) / 2))
            row = int(round(y - math.cos(lean) * step * (1 - 0.15 * t) + (h - 1) / 2))
            if 0 <= row < h and 0 <= column < w:
                c.image[row, column] = (*colors[max(0, index - (t < 0.45))], 255)


def _moss(c, mask, ramp, low=1, high=3):
    """Musgo baixo onde mask manda, com a luz no alto de cada tufo e a sombra embaixo dele."""
    grain = c.noise(6, 77, 2)
    index = np.clip(low + (high - low + 0.99) * (grain * 0.75 + relief(grain * 6, 0.5) * 0.5), low, high)
    under = shift(mask, 1) & ~mask & (c.image[..., 3] > 0)
    c.image[under, :3] = c.image[under, :3] // 5 * 4
    c.fill(mask, index, ramp)


# ---------------------------------------------------------------- pedra


def _break(c, seed, x, y, reach):
    """Verdadeiro no pedaço que se soltou de uma peça, em volta de um ponto, de beira irregular."""
    return np.hypot(c.x - x, c.y - y) + (c.noise(14, seed, 3) - 0.5) * reach * 1.1 < reach


def _snap(c, gone, ramp):
    """Tira de uma peça o que se soltou. Fica a quebra: escura, com a luz na de baixo."""
    solid = c.image[..., 3] > 0
    edge = solid & ~gone & (shift(gone, 1) | shift(gone, -1) | shift(gone, 0, 1) | shift(gone, 0, -1))
    c.image[gone] = 0
    c.fill(edge, np.where(shift(gone, 1) | shift(gone, 0, 1), 4, 1), ramp)


def worn_seal(spec):
    """Medalhão de aduelas em volta de uma flor, gasto de tanto passar gente. Um pedaço dele
    se soltou, e o piso aparece no lugar."""
    c, ramp, seed = _sized(3, 3), spec["f"], spec["seed"] + 500
    labels = np.where((c.r >= 46) & (c.r < 68), 10 + c.wedges(12, 0.5), np.where(c.r < 43, 1, 0))
    petal = np.abs((c.a + math.pi / 8) % (math.pi / 4) - math.pi / 8)
    along, across = np.cos(petal) * c.r, np.sin(petal) * c.r
    flower = (np.hypot((along - 22) / 12.5, across / 5.4) < 1) | (c.r < 6.4) | (np.abs(c.r - 38) < 1.1)
    # De um lado os pés apagaram a flor.
    faded = c.noise(40, seed + 1, 2) + (c.x * 0.5 + c.y) * 0.006
    hew(c, ramp, seed, labels, 0.50, flower & (faded < np.quantile(faded, 0.72)))
    c.fill((c.r >= 43) & (c.r < 46) | (c.r >= 68) & (c.r < 69.3), 1, ramp)
    _snap(c, _break(c, seed + 2, 60, -30, 25) | _break(c, seed + 3, -34, 62, 17), ramp)
    return c.image


def paw_slab(spec):
    """Laje quadrada com a pata do Giorgino gravada e um friso em volta, rachada e sem uma
    das quinas."""
    c, ramp, seed = _sized(2, 2), spec["f"], spec["seed"] + 510
    side = np.maximum(np.maximum(np.abs(c.x), np.abs(c.y)), (np.abs(c.x) + np.abs(c.y)) / 1.72)
    carved = paw(c.x, c.y - 2, 21) | (np.abs(side - 36) < 1.2)
    hew(c, ramp, seed, np.where(side < 43, 1, 0), 0.50, carved)
    c.fill((side >= 43) & (side < 44.3), 1, ramp)
    depth, _trunk = _rift(c, seed + 1, (-46, 20), (-2, 46), 0.8, 2, 4.0)
    _open(c, np.where(side < 43, depth, -1), ramp)
    _snap(c, _break(c, seed + 4, 44, -40, 17), ramp)
    return c.image


def old_grate(spec):
    """Grelha de ferro de um ralo antigo, entupida de terra, numa moldura de pedra."""
    c, ramp, seed = _sized(3, 2), spec["f"], spec["seed"] + 520
    away = _box(c, 5)
    corner = (np.abs(c.x) > c.shape[1] / 2 - 18) & (np.abs(c.y) > c.shape[0] / 2 - 18)
    side = np.where(np.abs(c.x) / 1.5 > np.abs(c.y), np.where(c.x > 0, 2, 3), np.where(c.y > 0, 4, 5))
    split = np.where(side > 3, (c.x > np.where(side == 4, 10, -14)) * 4, 0)
    labels = np.where(corner, 20 + (c.x > 0) * 2 + (c.y > 0), side + split)
    hew(c, ramp, seed, np.where((away >= 0) & (away < 13), labels, 0), 0.50)
    bed, silt = away >= 13, c.noise(7, seed + 1)
    c.fill(bed, np.where(silt > 0.40, 2, 1), ramp)
    bars, ties = bed & (np.abs((c.x + 6) % 12 - 6) < 2.6), bed & (np.abs(np.abs(c.y) - 13) < 2.4)
    iron = bars | ties
    c.fill(shift(iron, 1, 1) & bed & ~iron, 1, ramp)
    c.fill(bars, tone(bars, 2), "slate")
    c.fill(ties, tone(ties, 2), "slate")
    c.fill(iron & (c.noise(9, seed + 2) > 0.66), 1 + (tone(iron, 2) > 2), "brown")
    # A terra já cobriu um canto dela, e o capim nasceu ali.
    heap = bed & (c.noise(26, seed + 3, 3) + (c.x * 0.7 - c.y) * 0.0052 > 0.62)
    c.fill(heap, 2 + (silt > 0.52), ramp)
    c.fill(heap & ~shift(heap, -1), 1, ramp)
    draw = np.random.default_rng(seed)
    for x, y in ((38, 8), (50, -4), (24, 20), (45, 16)):
        _blades(c, draw, x, y, 6, 9, (2, 2, 3))
    return c.image


def grass_rift(spec, tufts=9, tones=(2, 2, 3)):
    """Rachadura comprida nas lajes, com capim."""
    c, ramp, seed = _sized(4, 2), spec["f"], spec["seed"] + 530
    depth, trunk = _rift(c, seed, (-84, 16), (84, -14), 2.6, 7)
    _open(c, depth, ramp)
    lumps = c.noise(9, seed + 2, 3)
    bed = np.min([_segment(c, p, q)[0] for p, q in zip(trunk, trunk[1:])], axis=0)
    _moss(c, (bed < 7) & (lumps - bed * 0.03 > 0.52), "green", 1, 2)
    draw = np.random.default_rng(seed + 3)
    for i in range(tufts):
        x, y = trunk[int((i + draw.uniform(0.1, 0.9)) / tufts * (len(trunk) - 2)) + 1]
        _blades(c, draw, x + draw.uniform(-3, 3), y + draw.uniform(0, 3), draw.integers(5, 9), draw.uniform(8, 12), tones)
    return c.image


# ---------------------------------------------------------------- castelo


def _panel(c, ramp, seed, base, inset=0):
    """Fundo de um painel assentado no lugar das lajes: placas de uma casa, de dois tons próximos,
    e um filete em volta. Devolve a distância à beira dele."""
    away = _box(c, inset).round()
    veins = np.abs(c.noise(40, seed, 4) - 0.5) < 0.008
    c.fill(away >= 0, base - veins, ramp)
    c.fill((away >= 0) & (away < 1), 1, ramp)
    c.fill((away >= 1) & (away < 2), base + 1, ramp)
    return away


def _petal(c, turn, count, long, fat):
    """Quanto falta de cada ponto até a beira de count pétalas em volta do meio, e de que lado
    do veio delas ele está. Cada uma é o encontro de dois círculos."""
    step = math.tau / count
    a = (c.a + turn + step / 2) % step - step / 2
    along, across = np.cos(a) * c.r, np.sin(a) * c.r
    reach = long / 2
    round_ = (reach**2 + fat**2) / (2 * fat)
    return round_ - np.hypot(along - reach, np.abs(across) + round_ - fat), across


def marble_rose(spec):
    """Rosa de oito pétalas embutida no mármore, em roxos vizinhos dos do piso."""
    c, ramp, seed = _sized(3, 3), "castle_floor", spec["seed"] + 500
    away = _panel(c, ramp, seed, 2)
    veins = np.abs(c.noise(30, seed + 1, 4) - 0.5) < 0.010
    # A barra de dentes entre dois filetes.
    along = np.where(np.abs(c.x) > np.abs(c.y), c.y, c.x)
    tooth = np.abs((along + 6) % 12 - 6) < (away - 6) * 1.1
    c.fill((away >= 6) & (away < 12) & tooth, 3, ramp)
    for low in (5, 12):
        c.fill((away >= low) & (away < low + 1), 1, ramp)
    c.fill(c.r < 57.5, 1, ramp)
    c.fill(c.r < 56, 3 - veins, ramp)
    for turn, long, fat, name, tones in ((math.pi / 8, 53, 10.0, "castle_wall", (2, 3)), (0.0, 54, 9.6, ramp, (2, 4))):
        depth, across = _petal(c, turn, 8, long, fat)
        c.fill(depth > -1.2, 1, ramp)
        c.fill(depth > 0, np.where(across > 0, *tones) - (veins & (across < 0)), name)
    c.fill(c.r < 11, 1, ramp)
    c.fill(c.r < 9.6, 3, ramp)
    c.fill(c.r < 5.5, 3, "castle_wall")
    corner = np.hypot(np.abs(c.x) - 56, np.abs(c.y) - 56)
    c.fill((corner < 12) & (away >= 13), 1, ramp)
    c.fill((corner < 10.8) & (away >= 14), 3, "castle_wall")
    return c.image


def strapwork(spec):
    """Faixa de fitas de mármore trançadas, com um losango em cada olho."""
    c, ramp, seed = _sized(4, 2), "castle_floor", spec["seed"] + 510
    away = _panel(c, ramp, seed, 3)
    c.fill(away >= 6, 1, ramp)
    c.fill(away >= 7, 2, ramp)
    # Quatro olhos: as fitas se cruzam bem embaixo da moldura, dos dois lados.
    pitch, tall, wide = 44.5, 23.0, 6.4
    phase = c.x / pitch * math.pi
    # As duas fitas se cruzam a cada pitch pixels, e a de cima troca a cada cruzamento.
    first = np.cos(phase) > 0
    slope = np.hypot(1, tall * math.pi / pitch * np.cos(phase))
    inside = away >= 8
    spot = np.abs(c.x % pitch - pitch / 2) + np.abs(c.y)
    for above in (False, True):
        side = np.where(first == above, 1, -1)
        off = np.abs(c.y - side * tall * np.sin(phase)) / slope
        c.fill(inside & (off < wide + 1.4), 1, ramp)
        c.fill(inside & (off < wide), 3, ramp)
        c.fill(inside & (np.abs(off - 3.2) < 0.7), 4, ramp)
    c.fill(inside & (spot < 9.4), 1, ramp)
    c.fill(inside & (spot < 8), 3, "castle_wall")
    c.fill(inside & (spot < 3.4), 1, "castle_wall")
    return c.image


def tile_carpet(spec):
    """Ladrilhos pequenos assentados como um tapete, com patas e losangos que se revezam. Alguns
    perderam a tinta."""
    c, ramp, seed = _sized(3, 2), "castle_floor", spec["seed"] + 520
    column, row = np.floor((c.x + 72) / 24).astype(int), np.floor((c.y + 48) / 24).astype(int)
    labels = row * 10 + column + 1
    u, v = (c.x + 72) % 24 - 12, (c.y + 48) % 24 - 12
    odd = (row + column) % 2 == 1
    hew(c, ramp, seed, labels, np.where(odd, 0.36, 0.50), width=2.0)
    worn = c.noise(16, seed + 2, 3) + per_label(labels, seed + 3, -0.10, 0.10)
    paint = worn < np.quantile(worn, 0.78)
    spot = np.abs(u) + np.abs(v)
    c.fill(paint & odd & paw(u, v - 0.5, 8.2), 3, "castle_wall")
    c.fill(paint & ~odd & ((spot < 10) & (spot > 7) | (spot < 3)), 2, ramp)
    return c.image


def gilded_rift(spec):
    """Rachadura antiga do piso nobre, remendada com um fio de ouro."""
    c, seed = _sized(4, 2), spec["seed"] + 530
    depth, _trunk = _rift(c, seed, (-86, -18), (84, 20), 0.35, 6, 8.0)
    seam = depth > 0
    c.fill((shift(seam, 1) | shift(seam, 0, 1)) & ~seam, 1, "castle_floor")
    c.fill(seam, np.where((c.x + c.y) % 46 < 7, 3, 2), "gold")
    return c.image


# ---------------------------------------------------------------- gelo


def _blot(c, seed, spots, lump=9.0):
    """Distância à beira de uma mancha feita de outras redondas, cada uma com o lugar e o raio."""
    depth = np.full(c.shape, -1e3)
    for x, y, r in spots:
        near = r - np.hypot(c.x - x, (c.y - y) / 0.8)
        blend = np.clip(1 - np.abs(depth - near) / 10, 0, 1)
        depth = np.maximum(depth, near) + blend * blend * 2.5
    return depth + (c.noise(17, seed, 3) - 0.5) * lump


def _snowed(c, seed, spots):
    """Neve batida por cima do que houver no piso, para o que se risca nela aparecer inteiro."""
    bed = _blot(c, seed, spots) > 0
    waves = fbm(c.shape, (round(c.shape[0] / 9), round(c.shape[1] / 30)), seed + 1, 3)
    c.fill(bed, np.where(waves > 0.61, 5, 4), "ice_floor")
    return bed


def _score(c, groove):
    """Sulco na neve: escuro no alto, que faz sombra nele, e com a beira de baixo na luz."""
    c.fill(shift(groove, 1) & ~groove, 6, "ice_floor")
    c.fill(groove, np.where(shift(groove, 1), 3, 2), "ice_floor")


def snow_doodle(spec):
    """Um peixe riscado na neve com um graveto, que ficou caído ali do lado."""
    c, seed = _sized(3, 2), spec["seed"] + 500
    bed = _snowed(c, seed, ((-34, -2, 40), (8, -2, 46), (44, 6, 30), (-58, 8, 16)))
    u, v = c.x + 16, c.y + 6 + c.x * 0.12 + np.sin(c.x / 6)
    body = np.hypot(u / 35, v / 18)
    lines = np.abs(body - 1) * 18 < 1.5
    lines |= (body < 1) & (np.abs(np.hypot(u + 36, v) - 20) < 1.3) | (np.hypot(u + 24, v + 4) < 2.1)
    for x in (-13, 3):
        lines |= (body < 0.94) & (u > x + 5) & (np.abs(np.hypot(u - x, v * 1.2) - 14) < 1.2)
    tail = (17, -8), (36, -26), (31, -9), (39, 7), (17, -8)
    for a, b in zip(tail, tail[1:]):
        lines |= _segment(c, a, b)[0] < 1.4
    _score(c, lines & bed)
    stick = np.zeros(c.shape, bool)
    for a, b, wide in (((18, 39), (62, 25), 2.0), ((46, 30), (53, 20), 1.4)):
        far, along = _segment(c, a, b)
        stick |= far < wide * (1 - 0.3 * along)
    c.fill(shift(stick, 2, 1) & bed, 2, "ice_floor")
    c.fill(stick, np.where(shift(stick, 1), 2, 3), "wood")
    return c.image


def sled_ruts(spec):
    """O rastro de um trenó: os sulcos dos dois esquis e, no meio, as patas de quem o puxou."""
    c, seed = _sized(4, 2), spec["seed"] + 510
    bed = _snowed(c, seed, ((-62, 5, 34), (-24, 2, 46), (22, -2, 46), (62, -4, 34)))
    draw = np.random.default_rng(seed)
    sway = 6 * np.sin(c.x / 40)
    blown = np.abs(c.x) + (c.noise(12, seed + 2) - 0.5) * 60 < 80
    ruts = (np.abs(np.abs(c.y - sway) - 21) < 2.0) & blown
    prints = np.zeros(c.shape, bool)
    for i, x in enumerate(range(-74, 80, 11)):
        heading = math.atan(6 / 40 * math.cos(x / 40))
        y = 6 * math.sin(x / 40) + (5 if i % 2 else -5) + draw.uniform(-1, 1)
        u = (c.x - x) * math.cos(heading) + (c.y - y) * math.sin(heading)
        v = (c.y - y) * math.cos(heading) - (c.x - x) * math.sin(heading)
        prints |= paw(v, -u, 5.6)
    _score(c, (ruts | prints) & bed)
    return c.image


def tail_chase(spec):
    """As pegadas de um cachorro que correu atrás do próprio rabo: chega, dá as voltas e sai."""
    c, seed = _sized(3, 3), spec["seed"] + 520
    colors = palette.ramp("ice_floor")
    draw = np.random.default_rng(seed)
    # A neve pisada da roda, um pouco funda.
    lumps = c.noise(12, seed, 3)
    ring = np.abs(np.hypot(c.x, c.y * 1.08) - 41 + (lumps - 0.5) * 12)
    for wide, alpha in ((13, 38), (8, 44)):
        c.image[(ring < wide) & (lumps > 0.42)] = (*colors[1], alpha)
    steps = [(-66 + i * 9.0, 60 - i * 2.4, -0.26) for i in range(5)]
    for i in range(19):
        turn, far = 1.9 - i / 19 * math.tau, draw.uniform(0.92, 1.08)
        steps.append((41 * far * math.cos(turn), 38 * far * math.sin(turn), turn - math.pi / 2))
    steps += [(24 + i * 9.0, -40 - i * 4.4, -0.45) for i in range(5)]
    prints = np.zeros(c.shape, bool)
    for i, (x, y, heading) in enumerate(steps):
        side = 5.0 if i % 2 else -5.0
        x, y = x - math.sin(heading) * side + draw.normal(0, 1), y + math.cos(heading) * side + draw.normal(0, 1)
        u = (c.x - x) * math.cos(heading) + (c.y - y) * math.sin(heading)
        v = (c.y - y) * math.cos(heading) - (c.x - x) * math.sin(heading)
        prints |= paw(v, -u, 5.2)
    c.image[shift(prints, 1) & ~prints] = (*colors[6], 150)
    c.image[prints] = (*colors[1], 130)
    return c.image


def swept_paving(spec):
    """Calçada antiga que alguém varreu: as pedras aparecem inteiras no meio da neve, uma delas
    com uma pata gravada. Redondo, no chão da geleira, é só o contorno do lago."""
    c, seed = _sized(4, 3), spec["seed"] + 540
    row = np.floor((c.y + 72) / 24).astype(int)
    along = c.x + 96 + (row % 2) * 16
    labels = row * 20 + np.floor(along / 32).astype(int) + 1
    far = even_out(np.hypot(c.x / 1.42, c.y * 1.02), labels) + per_label(labels, seed + 1, -14, 14)
    swept = far < 54
    c.image[swept] = bare_slabs(labels, seed + 10)[swept]
    carved = (labels == 64) & paw(along % 32 - 16, (c.y + 72) % 24 - 12.5, 8.6)
    c.fill(shift(carved, 1) & ~carved, 5, "ice_floor")
    c.fill(carved, 3, "sky_floor")
    c.fill(~swept & (shift(swept, 1) | shift(swept, 0, 1)), 5, "ice_floor")
    return c.image


# ---------------------------------------------------------------- ruínas


def lost_mosaic(spec):
    """Mosaico antigo, um peixe entre duas barras, de que o tempo levou uma boa parte."""
    c, seed = _sized(4, 3), spec["seed"] + 5500
    row = np.floor((c.y + 72) / 6).astype(int)
    cells = row * 100 + np.floor((c.x + 96 + (row % 2) * 3) / 6).astype(int)
    middle, tone_of, loose = stones(c, seed, cells, 0.40)
    mostly = lambda mask: middle(mask.astype(float)) > 0.5
    away = middle(_box(c))
    u, v = c.x + 4, c.y - 5 * np.sin(c.x / 20)
    body = np.abs(v) < 21 * np.clip(1 - ((u + 9) / 44) ** 2, 0, 1) ** 0.8
    tail = (u > 27) & (u < 52) & (np.abs(v) < (u - 25) * 0.80) & (np.abs(v) > (u - 40) * 0.8)
    fish = mostly(body | tail)
    # As beiradas se soltam primeiro, e o peixe, por último.
    kept = (loose + np.clip(34 - away, 0, 34) * 0.0075 - 0.02 - 0.07 * fish < 0) & (away > 5)
    c.fill(kept, tone_of(3), "moss_floor")
    c.fill(kept & (away < 14), tone_of(1), "teal")
    c.fill(kept & (away >= 20) & (away < 26), tone_of(2), "brown")
    c.fill(kept & fish, tone_of(1.6), "teal")
    c.fill(kept & mostly(body & (v > 6)), tone_of(4), "moss_floor")
    c.fill(kept & mostly((np.abs(u + 21 - np.abs(v) * 0.2) < 3) & body), tone_of(2), "brown")
    c.fill(kept & mostly(np.hypot(u + 34, v + 3) < 4), tone_of(1), "brown")
    c.fill(kept & ~shift(kept, 1), 1, "moss_floor")
    return c.image


def fish_slab(spec):
    """Laje comprida com um peixe gravado, a oferenda para os gatos."""
    c, ramp, seed = _sized(3, 2), spec["f"], spec["seed"] + 510
    away = _box(c, 5)
    half = np.where(c.x + c.y * 0.12 < 18, 1, 2)
    u, v = c.x + 4, c.y
    width = 17 * np.clip(1 - ((u + 7) / 40) ** 2, 0, 1) ** 0.8
    outline = np.abs(np.abs(v) - width) < 1.3
    outline &= (u > -47) & (u < 27)
    tail = (u >= 26) & (u < 46) & (np.abs(np.abs(v) - (u - 21) * 0.62) < 1.2)
    tail |= (np.abs(u - 44 + np.abs(v) * 0.34) < 1.2) & (np.abs(v) < 15)
    gill = (np.abs(np.hypot(u + 40, v) - 16) < 1.2) & (np.abs(v) < width)
    scales = (np.abs((u + np.abs(v) * 0.75) % 11 - 5.5) < 0.9) & (np.abs(v) < width - 4) & (u > -18) & (u < 22)
    carved = outline | tail | gill | scales | (np.hypot(u + 33, v + 4) < 2.2)
    carved |= (np.abs(away - 6) < 1.1)
    hew(c, ramp, seed, np.where(away >= 0, half, 0), 0.45, carved)
    c.fill((away >= -1.3) & (away < 0), 1, ramp)
    grain = c.noise(10, seed + 1, 3)
    _snap(c, _break(c, seed + 4, 70, 40, 17) | _break(c, seed + 5, -70, -42, 13), ramp)
    _moss(c, (carved & (grain > 0.56) & (away > 0)) | (np.abs(away) < 2.5) & (grain > 0.58), "green", 1, 2)
    return c.image


def _creep(draw, at, heading, long, sway):
    """Uma raiz que sai de um ponto numa direção e serpenteia até sway radianos para os lados."""
    points, turn = [at], 0.0
    for _ in range(int(long / 4)):
        turn = np.clip(turn * 0.90 + draw.uniform(-1, 1) * 0.42, -1, 1)
        far = heading + turn * sway
        points.append((points[-1][0] + math.cos(far) * 4, points[-1][1] + math.sin(far) * 4))
    return points


def root_slabs(spec):
    """Raízes que saem de uma junta, correm por cima das lajes e somem em outra."""
    c, ramp, seed = _sized(4, 3), spec["f"], spec["seed"] + 2520
    draw = np.random.default_rng(seed)
    height = np.zeros(c.shape)

    def grow(points, thick, thin, rise=1.0):
        for i, (p, q) in enumerate(zip(points, points[1:])):
            far, along = _segment(c, p, q)
            t = (i + along) / (len(points) - 1)
            girth = np.minimum(1, 0.25 + t * rise) * (thick + (thin - thick) * t)
            np.maximum(height, np.sqrt(np.clip(1 - (far / girth) ** 2, 0, 1)) * girth, out=height)

    trunk = _creep(draw, (-86, -30), 0.30, 184, 0.55)
    grow(trunk, 4.6, 1.0, 9)
    for i, (at, side, long) in enumerate(((7, 1, 70), (15, -1, 84), (24, 1, 62), (32, -1, 46))):
        heading = math.atan2(trunk[at + 2][1] - trunk[at][1], trunk[at + 2][0] - trunk[at][0])
        limb = _creep(draw, trunk[at], heading + side * 0.60, long, 0.45)
        grow(limb, 3.2 - i * 0.35, 0.6, 99)
        grow(_creep(draw, limb[len(limb) // 2], heading + side * 1.1, long * 0.40, 0.45), 1.5, 0.5, 99)
    root = (height > 0.4) & (_box(c) > 3)
    c.fill((shift(root, 2, 1) | shift(root, 1, 1)) & ~root, 1, ramp)
    grain = c.noise(4, seed + 1, 2)
    c.fill(root, quantize(0.36 + relief(height * 1.5 + grain * 2.0, 0.17), "windmill_wall", 1, 3), "windmill_wall")
    lumps = c.noise(13, seed + 3, 3)
    _moss(c, (height > 0.8) & (lumps > 0.57), "green", 1, 2)
    return c.image


def ruin_rift(spec):
    """Rachadura larga nas lajes da ruína, com mais capim e umas flores."""
    c = Canvas((2 * T, 4 * T))
    c.image = grass_rift(spec, 13, (2, 3, 3))
    draw = np.random.default_rng(spec["seed"] + 540)
    for x, y in ((-52, 3), (-21, 4), (14, -9), (47, -11), (60, -2)):
        x, y = x + draw.uniform(-3, 3), y + draw.uniform(-2, 2)
        u, v = np.abs(np.round(c.x - x)), np.abs(np.round(c.y - y))
        petals = u + v < 2
        c.fill(shift(petals, 1), 1, "green")
        c.fill(petals, 2, "bone")
        c.fill(np.maximum(u, v) < 1, 3, "leaf_dry")
    return c.image


# ---------------------------------------------------------------- canil


def _herringbone(c):
    """O número de cada ladrilho da espinha do piso do canil (themes.floor_kennel), que se
    repete de casa em casa."""
    x, y = np.round(c.x + c.shape[1] / 2 - 0.5).astype(int), np.round(c.y + c.shape[0] / 2 - 0.5).astype(int)
    row, column = y // 12, x // 12
    a = (column + row) % 4
    return np.where(a < 2, row * 100 + column - a % 2, 10000 + column * 100 + row - (a - 2))


def clay_prints(spec):
    """Ladrilhos grandes de barro em que um cachorro pisou antes de eles secarem."""
    c, ramp, seed = _sized(3, 2), spec["f"], spec["seed"] + 500
    column, row = np.floor((c.x + 72) / 48).astype(int), np.floor((c.y + 48) / 48).astype(int)
    prints = np.zeros(c.shape, bool)
    for i, (x, y) in enumerate(((-58, 25), (-37, 9), (-13, 12), (7, -5), (31, -3), (52, -21))):
        turn = -0.36 + (0.10 if i % 2 else -0.06)
        u = (c.x - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
        v = (c.y - y) * math.cos(turn) - (c.x - x) * math.sin(turn)
        prints |= paw(v, -u, 9.4)
    hew(c, ramp, seed, row * 10 + column + 1, 0.36, prints * 0.8, 2.0)
    return c.image


def dug_bone(spec):
    """Ladrilhos arrancados, a terra remexida e um osso mal enterrado."""
    c, ramp, seed = _sized(2, 2), spec["f"], spec["seed"] + 510
    _u, labels = np.unique(_herringbone(c), return_inverse=True)
    labels = labels.reshape(c.shape)
    far = (np.bincount(labels.ravel(), np.hypot(c.x * 0.84, c.y).ravel()) / np.bincount(labels.ravel()))[labels]
    out = far + (per_label(labels, seed) - 0.5) * 12 < 32
    grain, lumps = c.noise(6, seed + 1, 3), c.noise(19, seed + 2, 3)
    value = 0.44 + relief(lumps * 11 + grain * 2.2, 0.12) + (grain - 0.5) * 0.10
    c.fill(out, quantize(value, "mine_floor", 2, 4), "mine_floor")
    # Os ladrilhos em volta têm altura: a sombra cai na terra, e a quina de baixo pega luz.
    c.fill(out & ~shift(out, 2, 1), 1, "mine_floor")
    c.fill(~out & shift(out, 1), 3, ramp)
    turn = 0.50
    u, v = c.x * math.cos(turn) + c.y * math.sin(turn), c.y * math.cos(turn) - c.x * math.sin(turn)
    whole = bone(u, v, 27) & out
    seen = whole & (u + (lumps - 0.5) * 34 + (grain - 0.5) * 8 < 9)
    heap = shift(whole, 2, 1) & ~seen & out
    c.fill(heap, 1, "mine_floor")
    c.fill(whole & ~seen, 3, "mine_floor")
    c.fill(seen, tone(seen, 3), ramp)
    return c.image


def claw_marks(spec):
    """Arranhões de quem passou muito tempo ali, em dois golpes que se cruzam."""
    c, ramp = _sized(3, 2), spec["f"]
    cut = np.full(c.shape, -1e3)
    for x, y, turn, long, bow in ((-20, -4, 0.42, 38, 10), (28, 10, -0.50, 32, -8)):
        u = (c.x - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
        v = (c.y - y) * math.cos(turn) - (c.x - x) * math.sin(turn) + bow * (u / long) ** 2
        for i, reach in enumerate((0.72, 1.0, 0.94, 0.66)):
            off = u - (i - 1.5) * 3.0
            width = 1.7 * np.sqrt(np.clip(1 - (off / (long * reach)) ** 2, 0, 1)) * (1.15 - 0.5 * (off / long + 1) / 2)
            cut = np.maximum(cut, np.where(np.abs(off) < long * reach, width - np.abs(v - (i - 1.5) * 9.0), -1e3))
    mark = cut > 0
    c.fill((shift(mark, 1) | shift(mark, 1, 1)) & ~mark, 3, ramp)
    c.fill(mark, np.where(cut > 0.7, 0, 1), ramp)
    return c.image


def strewn_straw(spec):
    """Palha espalhada, o que sobrou de uma cama."""
    c, seed = _sized(4, 3), spec["seed"] + 530
    draw = np.random.default_rng(seed)
    strands = []
    for _ in range(330):
        a, far = draw.uniform(0, math.tau), draw.uniform(0, 1) ** 0.72
        x, y = math.cos(a) * far * 76, math.sin(a) * far * 50
        lean = a * 0.5 + math.pi / 2 + draw.normal(0, 0.55)
        strands.append((far + draw.uniform(-0.2, 0.2), x, y, lean, draw.uniform(8, 17)))
    for far, x, y, lean, long in sorted(strands, key=lambda s: -s[0]):
        straw(c, x, y, lean, long, int(np.clip(2.6 - far * 1.6 + draw.normal(0, 0.5), 1, 2)), "tan", "kennel_floor")
    return c.image


# ---------------------------------------------------------------- moinho


def set_millstone(spec):
    """Mó velha assentada no assoalho, com os sulcos quase lisos."""
    c, ramp, seed = _sized(3, 3), "windmill_wall", spec["seed"] + 500
    count = 8
    # Em cada setor os sulcos correm paralelos à beira dele.
    a = (np.floor(c.a / math.tau * count) + 1) / count * math.tau
    across = c.x * np.sin(a) - c.y * np.cos(a)
    furrow = (np.abs(across % 9.5 - 1.4) < 1.0) & (c.r < 54) & (c.r > 17)
    worn = c.noise(34, seed + 1, 3)
    carved = furrow & (worn < np.quantile(worn, 0.84)) | (np.abs(c.r - 57) < 1.1)
    grain = c.noise(6, seed)
    value = 0.36 + relief(grain * 1.5 - carved * 1.7 + np.clip(66 - c.r, 0, 2.4) * 0.7, 0.12) + (grain - 0.5) * 0.10
    c.fill(c.r < 67.3, 0, spec["f"])
    c.fill(c.r < 66, quantize(value - 0.12 * carved, ramp, 1, 4), ramp)
    # O olho do meio leva um taco de madeira.
    eye = np.maximum(np.abs(c.x), np.abs(c.y))
    c.fill(eye < 10.4, 1, ramp)
    c.fill(eye < 9, 2 - (np.abs(c.y % 6 - 3) < 0.7), spec["f"])
    return c.image


def patched_boards(spec):
    """Remendo no assoalho: tábuas atravessadas, no lugar das que apodreceram. Cada uma acaba
    numa junta das de baixo, que têm 16 pixels de altura."""
    c, ramp, seed = _sized(2, 2), spec["f"], spec["seed"] + 510
    draw = np.random.default_rng(seed)
    wide = 16
    for i, (base, top, end) in enumerate(((2, 1, 5), (2, 0, 5), (3, 0, 6), (2, 1, 6), (2, 0, 5), (2, 1, 5))):
        tall = (end - top) * 16
        board = np.full((tall, wide), base)
        for column in draw.choice(np.arange(2, wide - 2), 5, replace=False):
            for start in draw.integers(8, tall - 30, 2):
                board[start : start + draw.integers(10, 26), column] = base - 1
        for y in (4, tall - 6):
            board[y : y + 2, (4, 11)] = 1
        board[:, 0], board[:, -1] = base + 1, 0
        board[1], board[(0, -1), :] = base + 1, 0
        piece = np.zeros(c.shape, int)
        piece[top * 16 : end * 16, i * wide : (i + 1) * wide] = board + 1
        c.fill(piece > 0, piece - 1, ramp)
    return c.image


def spilled_flour(spec):
    """Farinha derramada, com o caminho que um rato fez por ela."""
    c, seed = _sized(4, 3), spec["seed"] + 520
    lump = np.hypot(c.x / 84, c.y / 54) + (c.noise(30, seed, 4) - 0.5) * 0.95
    steps = np.zeros(c.shape, bool)
    for i in range(24):
        x = -88 + i * 7.6
        y = 15 * math.sin(x / 27) - 5 + (4.4 if i % 2 else -4.4)
        steps |= np.hypot(c.x - x, (c.y - y) * 1.1) < 1.9
        for toe in (-2.2, 0.0, 2.2):
            steps |= np.hypot(c.x - x - 3.4, c.y - y - toe) < 0.8
    # O risco do rabo, que falha.
    steps |= (np.abs(c.y - 15 * np.sin(c.x / 27) + 5) < 0.8) & ((c.x + 200) % 15 < 11)
    colors = palette.ramp("bone")
    for far, index, alpha in ((0.90, 2, 54), (0.76, 2, 92), (0.60, 3, 116)):
        veil = lump < far
        c.image[veil] = (*colors[index], alpha)
    c.image[steps & (lump < 0.80)] = (*colors[1], 60)
    draw = np.random.default_rng(seed)
    for _ in range(70):
        a, far = draw.uniform(0, math.tau), draw.uniform(0.66, 1.0)
        x, y = int(96 + math.cos(a) * far * 90), int(72 + math.sin(a) * far * 66)
        if c.image[y, x, 3] == 0:
            c.image[y, x : x + int(draw.integers(1, 3))] = (*colors[2], 120)
    return c.image


def spilled_grain(spec):
    """Trigo caído de um saco: os grãos e três espigas."""
    c, seed = _sized(3, 2), spec["seed"] + 530
    draw = np.random.default_rng(seed)
    grains = []
    for _ in range(230):
        a, far = draw.uniform(0, math.tau), abs(draw.normal(0, 0.50))
        grains.append((-6 + math.cos(a) * far * 60, 2 + math.sin(a) * far * 38, draw.uniform(0, math.pi)))
    for x, y, turn in sorted(grains, key=lambda g: g[1]):
        if abs(x) < 68 and abs(y) < 44:
            straw(c, x, y, turn, 3.2, int(draw.integers(1, 3)), "tan", "windmill_floor")
    for x, y, turn, bow in ((20, -24, 0.30, 9), (30, 20, -0.24, -9), (-34, -10, 2.72, 8)):
        _wheat(c, x, y, turn, bow)
    return c.image


def _wheat(c, x, y, turn, bow):
    """Uma espiga deitada: o talo curvo, os grãos aos pares e as barbas deles."""
    u = (c.x - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
    v = (c.y - y) * math.cos(turn) - (c.x - x) * math.sin(turn) - bow * (u / 34) ** 2
    stalk = (np.abs(v) < 0.8) & (u > -36) & (u < 0)
    kernels, lit, beard = (np.zeros(c.shape, bool) for _ in range(3))
    for i in range(7):
        for side in (-1, 1):
            du, dv = u - 1 - i * 3.6 - (side > 0) * 1.8, v - side * (2.5 - i * 0.12)
            a = side * 0.42
            p, q = du * math.cos(a) + dv * math.sin(a), dv * math.cos(a) - du * math.sin(a)
            one = np.hypot(p / 3.3, q / 1.6) < 1
            kernels |= one
            lit |= one & (q < 0.2) & (p < 1.6)
            beard |= (np.abs(q) < 0.55) & (p > 2) & (p < 10)
    whole = stalk | kernels
    c.fill(shift(whole, 1, 1) & ~whole, 1, "windmill_floor")
    c.fill(beard & ~whole, 1, "tan")
    c.fill(stalk, 2, "tan")
    c.fill(kernels, np.where(lit, 3, 2), "tan")


# ---------------------------------------------------------------- torre


def _thread(c, mask, seed):
    """Fio de ouro embutido no mármore, rente a ele, com a luz correndo aqui e ali."""
    c.fill(shift(mask, 1, 1) & ~mask, 2, "sky_floor")
    c.fill(mask, np.where((c.x + c.y + seed) % 52 < 9, 4, 3), "gold")


def _star(c, x, y, big):
    """Estrela de quatro pontas finas."""
    return np.sqrt(np.abs(c.x - x) / big) + np.sqrt(np.abs(c.y - y) / big) < 1


def marble_star(spec):
    """Rosa dos ventos em dois mármores, com o contorno em fio de ouro."""
    c, ramp, seed = _sized(3, 3), "sky_floor", spec["seed"] + 500
    veins = np.abs(c.noise(34, seed, 4) - 0.5) < 0.008
    for turn, long, wide, light in ((math.pi / 4, 44, 12.0, 3), (0.0, 64, 13.0, 4)):
        a = (c.a + turn + math.pi / 4) % (math.pi / 2) - math.pi / 4
        along, across = np.cos(a) * c.r, np.sin(a) * c.r
        reach = (1 - along / long) * wide
        _thread(c, np.abs(across) < reach + 1.4, 0)
        c.fill(np.abs(across) < reach, np.where(across > 0, light - 2, light) - veins, ramp)
    return c.image


# As nuvens do piso: onde cada uma fica e as bolas dela, da esquerda para a direita, com o raio e a
# voluta de quem tem uma (raio, voltas e para que lado ela sai).
CLOUDS = (
    (-26, 10, ((-38, 3, 11, None), (-21, -6, 16, (9, 1.25, -1)), (2, -12, 20, (17, 1.55, 1)), (23, -4, 15, (10, 1.3, 1)), (40, 4, 10, None))),
    (50, -22, ((-22, 2, 8, None), (-8, -4, 11, (7.5, 1.2, -1)), (9, -1, 10, (6.5, 1.1, 1)), (22, 3, 7, None))),
)


def _volute(c, x, y, size, turns, side):
    """Um risco que sai do lado e se enrola até o meio."""
    mark = np.zeros(c.shape, bool)
    for turn in np.arange(0, turns * math.tau, 0.02):
        far = size + (1.6 - size) * turn / (turns * math.tau)
        along, down = far * math.cos(turn - 0.17), far * math.sin(turn - 0.17)
        mark[math.floor(y + down + c.shape[0] / 2), math.floor(x + side * along + c.shape[1] / 2)] = True
    return mark


def cloud_inlay(spec):
    """Nuvens embutidas no piso, do mesmo mármore dele, só um tom acima. O que as desenha é o
    sulco da beira e das volutas, com a luz na borda de baixo."""
    c, ramp = _sized(4, 2), spec["f"]
    for x, y, puffs in CLOUDS:
        base = y + max(dy + r for _dx, dy, r, _scroll in puffs) - 3
        cloud, carved = np.zeros(c.shape, bool), np.zeros(c.shape, bool)
        for dx, dy, r, scroll in puffs:
            far = np.hypot(c.x - x - dx, c.y - y - dy)
            # Só o alto de cada bola se vê: o resto se funde nas do lado.
            carved = carved & ~(far < r) | (np.abs(far - r + 1) < 0.7) & (c.y - y - dy < -r * 0.25)
            if scroll:
                carved |= _volute(c, x + dx, y + dy + 1, *scroll) & (far < r - 1)
            cloud |= far < r
        flat = (c.x > x + puffs[0][0]) & (c.x < x + puffs[-1][0]) & (c.y > y)
        cloud = (cloud | flat) & (c.y < base)
        rim = cloud & ~(shift(cloud, 1, 0) & shift(cloud, -1, 0) & shift(cloud, 0, 1) & shift(cloud, 0, -1))
        carved = carved & ~rim & (c.y < base - 4)
        c.fill(cloud, 4, ramp)
        c.fill(shift(carved | rim, 1, 1) & cloud, 5, ramp)
        c.fill(cloud & (c.y > base - 4), 3, ramp)
        c.fill(carved & cloud, 2, ramp)
        c.fill(rim, 1, ramp)
    return c.image


def constellation(spec):
    """O Cão Maior em fio de ouro: a estrela do focinho é a mais brilhante."""
    c = _sized(4, 3)
    stars = {
        "nose": (-66, -34, 13), "ear": (-46, -52, 6), "neck": (-42, -20, 7), "chest": (-26, 14, 6), "paw": (-52, 40, 8),
        "back": (18, -8, 7), "hip": (42, 12, 9), "leg": (34, 46, 7), "tail": (74, -10, 7),
    }
    links = (("nose", "ear"), ("nose", "neck"), ("ear", "neck"), ("neck", "chest"), ("chest", "paw"),
             ("neck", "back"), ("back", "hip"), ("chest", "hip"), ("hip", "leg"), ("hip", "tail"))
    lines = np.zeros(c.shape, bool)
    for one, other in links:
        (ax, ay, a), (bx, by, b) = stars[one], stars[other]
        far, along = _segment(c, (ax, ay), (bx, by))
        long = math.hypot(bx - ax, by - ay)
        # O fio não encosta nas estrelas.
        lines |= (far < 0.55) & (along * long > a * 0.8 + 2) & ((1 - along) * long > b * 0.8 + 2)
    c.fill(lines, 2, "gold")
    for x, y, big in stars.values():
        mark = _star(c, x, y, big)
        c.fill(shift(mark, 1, 1) & ~mark, 2, "sky_floor")
        c.fill(mark, np.where(c.x - x + c.y - y < 0, 3, 2), "gold")
    return c.image


def fallen_feathers(spec):
    """Duas penas de pomba caídas."""
    c = _sized(2, 2)
    for x, y, turn, long, bow in ((-8, -6, 0.55, 30, 7), (17, 20, -0.55, 20, -5)):
        u = (c.x - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
        v = (c.y - y) * math.cos(turn) - (c.x - x) * math.sin(turn) + bow * (u / long) ** 2
        t = np.clip((u + long * 0.62) / (long * 1.62), 0, 1)
        wide = 8.4 * np.sin(math.pi * t ** 0.78) ** 0.62 * long / 30
        vane = (np.abs(v) < wide) & (t > 0) & (t < 1)
        # As barbas se abrem em dois ou três pontos.
        slits = (np.abs((u - np.abs(v) * 0.9) % (long * 0.46) - 3) < 0.7) & (np.abs(v) > wide * 0.45)
        vane &= ~slits
        quill = (np.abs(v) < 0.8) & (u > -long) & (u < long * 0.92)
        whole = vane | quill
        c.fill((shift(whole, 2, 2) | shift(whole, 1, 1)) & ~whole, 1, "sky_floor")
        c.fill(vane, np.where(v < 0, 5, 4), "sky_floor")
        c.fill(vane & (np.abs((u - np.abs(v) * 0.9) % 4 - 2) < 0.5) & (np.abs(v) > 1.6), 4 - (v > 0), "sky_floor")
        c.fill(quill, 6, "sky_floor")
        c.fill(quill & (u < -long * 0.62), 3, "sky_floor")
    return c.image


# ---------------------------------------------------------------- mina


def board_walk(spec):
    """Tábuas compridas jogadas na lama para o carrinho de mão passar. Cada uma deitou de um jeito,
    com terra entre elas e por cima das pontas, e nada as prende: assentadas lado a lado em duas
    vigas, elas pareciam uma tampa."""
    c, ramp, wood, seed = _sized(4, 2), spec["f"], spec["w"], spec["seed"] + 500
    dirt, grit = c.noise(24, seed + 1, 3), c.noise(5, seed + 2, 2)
    boards = ((-40, -22, 92, 0.05), (48, -17, 74, -0.08), (-58, -4, 60, -0.04), (22, 0, 108, 0.03), (-26, 18, 100, -0.06), (62, 21, 50, 0.09))
    for i, (x, y, long, lean) in enumerate(boards):
        u = (c.x - x) * math.cos(lean) + (c.y - y) * math.sin(lean)
        v = (c.y - y) * math.cos(lean) - (c.x - x) * math.sin(lean)
        ends = long / 2 - 5 * np.abs(np.sin(v * 1.3 + i)) - 26 * np.maximum(dirt - 0.45, 0)
        board = (np.abs(v) < 6) & (np.abs(u) < ends) & (dirt + grit * 0.12 < 0.70)
        # Uma rachou ao comprido.
        board &= (i != 3) | (np.abs(v + 1 + np.sin(u * 0.13)) > 0.8) | (u < 6)
        c.fill((shift(board, 2, 1) | shift(board, 1, 1)) & ~board, 1, ramp)
        grain = np.sin(v * 2.2 + c.noise(40, seed + 3 + i, 2) * 14) > 0.86
        # As mais secas são de um marrom mais claro e frio.
        tone, dry = (3, "mine_wall") if i % 3 == 1 else (2, wood)
        c.fill(board, tone - (grain & (i % 2 == 0)), dry)
        c.fill(board & ~shift(board, 1), tone + 1, dry)
        c.fill(board & ~shift(board, -1), tone - 1, dry)
    return c.image


def ore_seam(spec):
    """Veio de minério: uma faixa de rocha quebrada que atravessa o chão, com ouro nas juntas."""
    c, ramp, seed = _sized(4, 3), spec["f"], spec["seed"] + 510
    draw = np.random.default_rng(seed)
    path = _wander(draw, (-84, -40), (82, 38), 22, 12.0)
    away = np.min([_segment(c, p, q)[0] for p, q in zip(path, path[1:])], axis=0)
    labels, gap = voronoi(c.shape, (13, 16), seed + 1)
    count = np.maximum(1, np.bincount(labels.ravel()))
    middle = (np.bincount(labels.ravel(), away.ravel()) / count)[labels]
    # A faixa se desfaz para os lados e afina nas pontas.
    seam = (middle < (6 + 17 * per_label(labels, seed + 2)) * (1.25 - np.abs(c.x) / 130)) & (_box(c) > 2)
    shard = seam & (gap > 1.0)
    grain = c.noise(6, seed + 4, 2)
    value = per_label(labels, seed + 3, 0.40, 0.54) + relief(np.minimum(gap - 1, 3) * 1.2 + grain, 0.16)
    c.fill(shift(seam, 1, 1) & ~seam, 1, ramp)
    c.fill(seam, 1, ramp)
    c.fill(shard, quantize(value, ramp, 2, 5), ramp)
    rich = c.noise(22, seed + 5, 3) - away * 0.018
    gold = seam & (gap < 0.8 + 6 * (rich - 0.40)) & (rich > 0.40)
    c.fill(gold, np.where(grain > 0.74, 3, np.where(grain > 0.48, 2, 1)), "gold")
    return c.image


def low_rubble(spec):
    """Entulho baixo: lascas de pedra que ninguém recolheu."""
    c, ramp, seed = _sized(3, 2), spec["f"], spec["seed"] + 520
    labels, gap = voronoi(c.shape, (8, 12), seed)
    size = per_label(labels, seed + 1)
    count = np.maximum(1, np.bincount(labels.ravel()))
    middle = (np.bincount(labels.ravel(), np.hypot(c.x / 66, c.y / 42).ravel()) / count)[labels]
    away = gap - 1.4 - 4.2 * size
    stone = (middle + (per_label(labels, seed + 4) - 0.5) * 0.7 < 0.72) & (away > 0) & (_box(c) > 3)
    grain = c.noise(6, seed + 2, 2)
    value = 0.50 + per_label(labels, seed + 3, -0.07, 0.07) + relief(np.minimum(away, 4) * 1.3 + grain * 1.2, 0.17)
    c.fill((shift(stone, 1, 1) | shift(stone, 2, 1)) & ~stone, 1, ramp)
    c.fill(stone, quantize(value, ramp, 2, 5), ramp)
    return c.image


def ammonite(spec):
    """Concha enrolada de um bicho do mar antigo, presa numa laje de rocha."""
    c, ramp, seed = _sized(2, 2), spec["f"], spec["seed"] + 530
    grain = c.noise(8, seed, 3)
    slab = c.r + (c.noise(26, seed + 1, 3) - 0.5) * 18 < 39
    # A espiral cresce a cada volta: em turns cada ponto diz em que volta está.
    growth = 2.05
    x, y = c.x + 2, c.y - 1
    r, a = np.hypot(x, y) + 1e-6, np.arctan2(y, x)
    turns = np.log(r / 31) / math.log(growth) - a / math.tau
    lap = turns - np.floor(turns)
    shell = (turns < 0) & (r > 2.0)
    mouth = np.floor(turns) == -1
    shell &= ~(mouth & (a > 2.6))
    ridge = np.sin(math.pi * np.clip(lap, 0, 1)) ** 0.7
    ribs = np.sin((a + lap * 0.5) * 17 + np.floor(turns) * 1.3) > 0.45
    height = np.where(shell, ridge * np.minimum(5.0, r * 0.24) - 0.9 * ribs * (lap > 0.12), 0)
    # A boca da concha desce até a rocha, sem degrau.
    height *= np.where(mouth, np.clip((2.6 - a) * r / 9, 0, 1), 1)
    value = np.where(shell, 0.58, 0.44) + relief(height * 1.25 + grain * 1.2, 0.17) - 0.20 * (shell & (lap < 0.09))
    c.fill(slab, quantize(value, ramp, 1, 6), ramp)
    c.fill(slab & ~shell & shift(shell, 1, 1), 2, ramp)
    c.fill(slab & ~shift(slab, 1), 4, ramp)
    c.fill(~slab & (shift(slab, 1) | shift(slab, 1, 1)), 1, ramp)
    return c.image


# ---------------------------------------------------------------- castelo final


def knight_slab(spec):
    """Laje de cavaleiro, com a espada dele gravada ao comprido."""
    c, ramp, seed = _sized(4, 2), spec["f"], spec["seed"] + 500
    away = _box(c, 2)
    half = np.where(c.x - c.y * 0.14 < 30, 1, 2)
    u, v = c.x + 4, np.abs(c.y)
    blade = (u > -32) & (u < 78) & (v < 7.4 - np.clip(u - 58, 0, 20) * 0.37)
    hilt = (np.abs(u + 35) < 3.6) & (v < 25) | (u > -60) & (u < -38) & (v < 3.8) | (np.hypot(u + 66, c.y) < 7.4)
    carved = (blade | hilt) & ~((u > -28) & (u < 56) & (v < 1.0)) | (np.abs(away - 7) < 1.1)
    hew(c, ramp, seed, np.where(away >= 0, half, 0), 0.37, carved)
    c.fill((away >= -1.3) & (away < 0), 0, ramp)
    _snap(c, _break(c, seed + 3, 94, 44, 20) | _break(c, seed + 4, -96, -46, 15), ramp)
    return c.image


def worn_crest(spec):
    """Brasão do Rei de Ferro gravado numa laje, com a coroa e duas faixas quase apagadas."""
    c, ramp, seed = _sized(3, 3), spec["f"], spec["seed"] + 510
    side = np.maximum(np.maximum(np.abs(c.x), np.abs(c.y)), (np.abs(c.x) + np.abs(c.y)) / 1.66)
    x, y = np.abs(c.x), c.y + 2
    # O escudo: reto em cima, com os lados que se fecham numa ponta.
    shield = np.minimum(40 * np.sqrt(np.clip(1 - (np.clip(y + 4, 0, None) / 54) ** 2, 0, 1)) - x, y + 44)
    line = (shield > 0) & (shield < 2.6)
    arms = crown(c.x, c.y + 18, 21)
    for low in (9, 23):
        arms |= (np.abs(y - low - 9 + x * 0.42) < 3.0) & (shield > 7)
    worn = c.noise(38, seed + 1, 3) - (c.x * 0.4 - c.y) * 0.003
    carved = line | arms & (worn < np.quantile(worn, 0.78)) | (np.abs(side - 60) < 1.1)
    hew(c, ramp, seed, np.where(side < 67, 1, 0), 0.37, carved)
    c.fill((side >= 67) & (side < 68.4), 0, ramp)
    depth, _trunk = _rift(c, seed + 2, (-70, 34), (30, 70), 0.9, 3, 5.0)
    _open(c, np.where(side < 67, depth, -1), ramp)
    _snap(c, _break(c, seed + 6, 62, -56, 22), ramp)
    return c.image


def scorch(spec):
    """Chão queimado: a fuligem em riscos para fora e as placas que estalaram no meio."""
    c, ramp, seed = _sized(3, 3), spec["f"], spec["seed"] + 520
    rays = c.noise(16, seed, 2)
    spokes = np.random.default_rng(seed).uniform(0, 1, 40)
    spin = np.interp(c.a, np.linspace(0, math.tau, 41), np.append(spokes, spokes[0]))
    far = c.r / (46 + 24 * spin) + (rays - 0.5) * 0.30
    colors = palette.ramp(ramp)
    for reach, index, alpha in ((1.0, 0, 62), (0.78, 0, 104), (0.52, 0, 140)):
        c.image[far < reach] = (*colors[index], alpha)
    draw = np.random.default_rng(seed + 1)
    for i in range(7):
        a = (i + draw.uniform(-0.3, 0.3)) / 7 * math.tau
        long = draw.uniform(22, 40)
        path = _wander(draw, (math.cos(a) * 5, math.sin(a) * 5), (math.cos(a) * long, math.sin(a) * long), 8, 4)
        for p, q in zip(path, path[1:]):
            crack = _segment(c, p, q)[0] < 0.8
            c.fill(crack, 0, ramp)
            c.image[shift(crack, 1) & (c.image[..., 3] < 255)] = (*colors[3], 255)
    return c.image


def claw_gash(spec):
    """Três rasgos fundos de garra nas placas."""
    c, ramp, seed = _sized(3, 2), spec["f"], spec["seed"] + 530
    turn, long = -0.42, 62
    u = c.x * math.cos(turn) + c.y * math.sin(turn)
    v = c.y * math.cos(turn) - c.x * math.sin(turn) + 9 * (u / long) ** 2 - 3
    jag = (c.noise(7, seed, 2) - 0.5) * 3.2
    cut = np.full(c.shape, -1e3)
    for i, (reach, wide) in enumerate(((0.80, 3.0), (1.0, 4.2), (0.86, 3.2))):
        off = u - (i - 1) * 5
        t = np.clip((off / (long * reach) + 1) / 2, 0, 1)
        width = wide * np.sin(math.pi * t ** 0.7) ** 0.8
        cut = np.maximum(cut, np.where((t > 0) & (t < 1), width - np.abs(v - (i - 1) * 17 + jag), -1e3))
    mark = cut > 0
    lip = (shift(mark, 1) | shift(mark, 1, 1) | shift(mark, 2, 1)) & ~mark
    c.fill(lip, np.where(shift(mark, 1), 4, 3), ramp)
    c.fill(shift(mark, -1) & ~mark, 1, ramp)
    c.fill(mark, np.where(cut > 1.6, 0, 1), ramp)
    draw = np.random.default_rng(seed)
    for _ in range(16):
        at, off = draw.uniform(-50, 54), draw.choice([-26, -9, 9, 26]) + draw.uniform(-4, 4)
        x = at * math.cos(turn) - off * math.sin(turn)
        y = at * math.sin(turn) + off * math.cos(turn)
        chip = np.hypot((c.x - x) / 1.4, c.y - y) < draw.uniform(0.8, 1.9)
        c.fill(shift(chip, 1, 1) & ~chip & ~mark, 0, ramp)
        c.fill(chip & ~mark, 4, ramp)
    return c.image


PATCHES = {
    "stone": (worn_seal, paw_slab, old_grate, grass_rift),
    "castle": (marble_rose, strapwork, tile_carpet, gilded_rift),
    "ice": (swept_paving, sled_ruts, snow_doodle, tail_chase),
    "moss": (lost_mosaic, fish_slab, root_slabs, ruin_rift),
    "kennel": (clay_prints, dug_bone, claw_marks, strewn_straw),
    "windmill": (set_millstone, patched_boards, spilled_flour, spilled_grain),
    "sky": (marble_star, cloud_inlay, constellation, fallen_feathers),
    "mine": (board_walk, ore_seam, low_rubble, ammonite),
    "keep": (knight_slab, worn_crest, scorch, claw_gash),
}


def _raised(piece, ramp):
    """A mesma peça no andar de cima, onde o piso é um tom mais claro (themes.atlas)."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    out = piece.copy()
    for low, high in zip(colors, colors[1:]):
        out[(piece[..., 3] == 255) & (piece[..., :3] == low).all(-1), :3] = high
    return out


def sheet(name, spec):
    """As quatro peças de um tema, lado a lado, rentes ao alto da faixa. Há uma faixa para cada
    altura do piso."""
    pieces = [paint(spec) for paint in PATCHES[name]]
    row = np.zeros((3 * T, sum(p.shape[1] for p in pieces), 4), np.uint8)
    left = 0
    for piece in pieces:
        row[: piece.shape[0], left : left + piece.shape[1]] = piece
        left += piece.shape[1]
    rows = [row]
    for _ in range(2):
        rows.append(_raised(rows[-1], spec["f"]))
    return np.vstack(rows)
