"""Paredes que uma explosão abre: a rachada de cada tema, o que sobra dela, as
tábuas e as chapas que seguram as mais fortes e os pedaços que voam.

A rachadura nasce da própria parede do tema, antes de a luz virar tom: peças
soltas e tortas, um buraco com a pedra de dentro na sombra, fendas que ora
seguem as juntas, ora cortam as peças, e a quina do alto lascada. O tom mais
escuro é o primeiro da rampa da parede, e nunca a tinta do contorno.

Na passagem de lado, a parede mostra as duas faces, uma para cada sala, e a
rachadura aparece nas duas, deitada como o resto da parede (sides.py).
"""

import heapq
import math

import numpy as np

from . import fx, palette, sdf, sides
from .ground import T, Rng, even_out, fbm, noise, per_label, quantize, relief, voronoi
from .masonry import CAP, RIM, carve, colored, front, masonry, shift, tones
from .models import debris
from .themes import THEMES

CELL, FOOT = (144, 132), (72, 108)
# A pedra embaixo do que cobre a parede, que dá a cor dos pedaços e da poeira. Nas ruínas ela é
# cinza, e o musgo fica numa face só de um pedaço em cada COATED. Verdes por inteiro, os pedaços
# pareciam esmeraldas para pegar, e a poeira, um arbusto nascendo na passagem.
CORES = {"moss": "moss_slab"}
COATED = 3


def core(theme):
    """A rampa da pedra partida de um tema e a do que a cobre, quando há."""
    wall = THEMES[theme]["w"]
    return (CORES[theme], wall) if theme in CORES else (wall, None)


def settled(image, floor, *ramps):
    """Um pedaço que parou no chão: o contorno passa da tinta para o tom da junta do piso, na rampa
    floor, e cada tom dele desce um. Pequeno, claro e de contorno preto é o que se pega no jogo."""
    seen = image[..., :3].copy()
    for name in ramps:
        colors = palette.ramp(name)
        for tone in range(2, len(colors)):
            image[(seen == colors[tone]).all(-1), :3] = colors[tone - 1]
    image[(seen == palette.rgb(palette.INK)).all(-1), :3] = palette.ramp(floor)[1]
    return image


def matter(theme):
    """No que a parede de um tema se parte. A de cal é de pedra por baixo do reboco."""
    spec = THEMES[theme]
    return "rock" if spec.get("plaster") else spec["face"]


def _away(mask, limit=14):
    """Distância de cada ponto até a máscara, em passos."""
    distance = np.where(mask, 0, 99)
    for step in range(1, limit):
        near = np.zeros_like(mask)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            near |= shift(distance < step, dy, dx)
        distance[near & (distance > step)] = step
    return distance


# ---------------------------------------------------------------- o estrago


def _hole(labels, face, center, radius, seed):
    """Onde a parede caiu. A beira segue as peças, com um pouco de quebra: a
    peça que está quase toda dentro sai inteira."""
    h, w = labels.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    near = 1 - np.hypot((x - center[1]) / radius[1], (y - center[0]) / radius[0])
    rough = fbm((h, w), (h // 6, w // 6), seed, 2) - 0.5
    whole = even_out(np.where(face, near, -1), labels - labels.min())
    return face & (0.45 * near + 0.55 * whole + rough * 0.45 > 0.10)


def _loosen(value, labels, chosen, rng, tilt):
    """Peças soltas: cada uma gira um pouco, cede e deixa um vão escuro."""
    h, w = value.shape
    out, moved = value.copy(), labels.copy()
    spots = {}
    for label in chosen:
        ys, xs = np.nonzero(labels == label)
        if len(ys) >= 24:
            spots[label] = ys, xs
            out[ys, xs], moved[ys, xs] = 0.13, -2
    for label, (ys, xs) in spots.items():
        cy, cx = ys.mean(), xs.mean()
        half = max(np.ptp(xs), np.ptp(ys)) / 2
        angle = rng.choice([-1, 1]) * min(0.16, tilt / max(6, half)) * rng.uniform(0.7, 1.1)
        y, x = np.mgrid[max(0, ys.min() - 3) : min(h, ys.max() + 4), max(0, xs.min() - 3) : min(w, xs.max() + 4)]
        ry, rx = y - cy - rng.choice([0, 1, 1]), x - cx - rng.choice([-1, 0, 1])
        fy = np.round(cy + np.cos(angle) * ry - np.sin(angle) * rx).astype(int)
        fx_ = np.round(cx + np.sin(angle) * ry + np.cos(angle) * rx).astype(int)
        inside = (fy >= 0) & (fy < h) & (fx_ >= 0) & (fx_ < w)
        inside[inside] = labels[fy[inside], fx_[inside]] == label
        out[y[inside], x[inside]] = value[fy[inside], fx_[inside]] + rng.choice([-0.07, 0.05, 0.10])
        moved[y[inside], x[inside]] = label
    return out, moved


def _path(cost, sources, target):
    """Caminho mais barato das fontes até o alvo."""
    h, w = cost.shape
    best = np.where(sources, 0.0, 1e9)
    came = {}
    queue = [(0.0, int(y), int(x)) for y, x in zip(*np.nonzero(sources))]
    while queue:
        so_far, y, x = heapq.heappop(queue)
        if (y, x) == target:
            break
        if so_far > best[y, x]:
            continue
        for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            a, b = y + dy, x + dx
            if 0 <= a < h and 0 <= b < w:
                total = so_far + cost[a, b] * (1.41 if dy and dx else 1.0)
                if total < best[a, b]:
                    best[a, b], came[a, b] = total, (y, x)
                    heapq.heappush(queue, (total, a, b))
    path = [target]
    while path[-1] in came:
        path.append(came[path[-1]])
    return path[::-1]


def _cracks(hole, labels, angles, reach, seed, rows):
    """Fendas que saem do buraco e afinam. As pares cortam as peças, e as
    ímpares correm pelas juntas. Devolve a força de cada ponto, de 0 a 1."""
    h, w = hole.shape
    rng = Rng(seed)
    grain = np.abs(fbm((h, w), (h // 3, w // 3), seed + 9, 2) - 0.5)
    joint = np.zeros((h, w), bool)
    joint[:, 1:] |= labels[:, 1:] != labels[:, :-1]
    joint[1:] |= labels[1:] != labels[:-1]
    ys, xs = np.nonzero(hole)
    tall, wide = np.ptp(ys) / 2 + 1, np.ptp(xs) / 2 + 1
    out = np.zeros((h, w))
    for i, angle in enumerate(np.radians(angles)):
        far = reach * (0.8 + 0.4 * rng.rand())
        y = int(np.clip(ys.mean() + np.sin(angle) * (tall + far * 0.7), *rows))
        x = int(np.clip(xs.mean() + np.cos(angle) * (wide + far), 1, w - 2))
        cost = 1 + 28 * grain
        cost = np.where(joint, 0.8, cost + 2.5) if i % 2 else np.where(joint, cost * 1.3, cost)
        path = _path(cost, hole, (y, x))
        for step, (py, px) in enumerate(path):
            done = step / max(1, len(path) - 1)
            down, across = (3, 2) if done < 0.18 else (2, 2) if done < 0.55 else (1, 1)
            spot = out[py : py + down, px : px + across]
            np.maximum(spot, 1 - 0.6 * done, out=spot)
    out[hole] = 0
    return out


def _teeth(count, spans, seed):
    """Quanto uma quina recuou em cada ponto: dentes irregulares. spans traz
    começo, fim e fundo de cada lasca."""
    rng = Rng(seed)
    at = np.arange(count)
    knots = np.arange(-2, count + 4, 4)
    rough = np.interp(at, knots, rng.uniform(0.35, 1.0, len(knots)))
    out = np.zeros(count)
    for a, b, deep in spans:
        edge = np.clip(np.minimum(at - a, b - at) / 3.0, 0, 1)
        out = np.maximum(out, np.where((at >= a) & (at <= b), np.maximum(1, rough * edge * deep), 0))
    return np.round(out).astype(int)


def _raw(shape, ramp, seed):
    """A pedra bruta que aparece onde a parede lascou."""
    labels, gap = voronoi((192, 192), (32, 32), seed + 50)
    value = 0.36 + per_label(labels, seed + 51, -0.08, 0.09) + relief(np.minimum(gap, 3), 0.09, False)
    return quantize(value - np.where(gap < 0.8, 0.08, 0), ramp, 1, 3)[: shape[0], : shape[1]]


def _chip_front(index, back, ramp, seed):
    """Lasca a quina clara da frente do topo."""
    raw = _raw(index.shape, ramp, seed)
    row = index.shape[0] - T + CAP
    for x in np.nonzero(back)[0]:
        top = row - 4 - back[x]
        index[top : row + 1, x] = raw[top : row + 1, x]
        index[top - 1 : top + 1, x] = 3, 0
        index[row + 1 : row + 3, x] = np.minimum(index[row + 1 : row + 3, x] + 1, 4)
    starts, ends = (back[1:] > 0) & (back[:-1] == 0), (back[1:] == 0) & (back[:-1] > 0)
    index[row - 4 : row, np.nonzero(starts)[0]] = np.array([2, 3, 4, 3])[:, None]
    index[row - 4 : row, np.nonzero(ends)[0] + 1] = np.array([4, 5, 6, 5])[:, None]


def _chip_rim(index, back, ramp, seed):
    """O mesmo na quina de uma parede de lado, deitada, que é mais fina."""
    raw, rim = _raw(index.shape, ramp, seed), sides.NARROW[1]
    for x in np.nonzero(back)[0]:
        deep = min(rim, back[x])
        index[rim - deep : rim + 1, x] = raw[rim - deep : rim + 1, x]
        index[rim - deep, x] = 1
        index[rim + 1, x] = min(index[rim + 1, x] + 1, 4)


# --------------------------------------------------------- a parede rachada


def _front(theme, seed, w, center, radius, angles, reach, chips, loose):
    """Uma casa de fundo, de frente: índices da rampa, buraco, fendas e quanto a quina do alto
    recuou em cada coluna."""
    spec = THEMES[theme]
    ramp, wide = spec["w"], w * T
    rng = Rng(seed + 3)
    value, labels = (part[:, :wide] for part in masonry(spec, seed))
    # A face começa abaixo do topo, que conta como uma peça à parte.
    pieces, light = np.full((T, wide), labels.max() + 1), np.zeros((T, wide))
    pieces[CAP:], light[CAP:] = labels[: T - CAP], value[: T - CAP]
    face = np.zeros((T, wide), bool)
    face[CAP + 1 : T - 4] = True
    hole = _hole(pieces, face, center, radius, seed + 7)
    near = face & (_away(hole) <= 2) & ~hole
    around = [p for p in np.unique(pieces[near]) if (hole & (pieces == p)).sum() < 0.3 * (pieces == p).sum()]
    rng.shuffle(around)
    light, moved = _loosen(light, pieces, around[:loose], rng, 2.6)
    hole |= face & (moved == -2) & (_away(hole) <= 3)
    # A parede escurece de leve em volta do buraco.
    light -= 0.11 * np.exp(-_away(hole) / 4.0) * ~hole
    value = np.concatenate([light[CAP:], value[T - CAP :]])
    index = tones(front(spec, value), ramp)
    back = _teeth(wide, chips, seed + 15)
    _chip_front(index, back, ramp, seed)
    groove = _cracks(hole, moved + 3, angles, reach, seed, (CAP - 3, T - 1))
    return index, hole, groove, back


def _side(theme, cells, side, seed):
    """Uma das faces da parede de lado, a estreita, com cells casas de comprido, já no
    lugar em que aparece. O estrago se faz com a face deitada, do alto ao pé."""
    spec = THEMES[theme]
    ramp, long = spec["w"], cells * T
    index = sides.laid(sides.strip(spec, seed, side, sides.NARROW), side)[:, :long].copy()
    tall, rim = sides.NARROW
    pieces = np.zeros(index.shape, int)
    pieces[rim:] = sides.labels(spec, seed, tall)[:, :long] + 1
    face = np.zeros_like(pieces, bool)
    face[rim + 1 : -2] = True
    center, radius = (rim + 11.0, long / 2), (7.5, long * 0.16 + 7)
    hole = _hole(pieces, face, center, radius, seed + 7)
    index[~hole & face & (_away(hole) < 3) & (index > 0)] -= 1
    middle = int(center[1])
    _chip_rim(index, _teeth(long, ((middle - 11, middle + 9, 3),), seed + 15), ramp, seed)
    groove = _cracks(hole, pieces, (12, 168, 205, 335, 270), long * 0.2, seed, (0, tall + rim - 1))
    top = np.zeros_like(hole)
    top[:rim] = True
    return sides.turned(carve(index, hole, groove, ramp, seed, top), side)


def _litter(canvas, theme, spots, seed):
    """Pedaços parados no chão, do de trás para o da frente, com sombra. Cada
    ponto é (x, y, tamanho), a partir da origem do quadro."""
    ink = palette.rgb(palette.INK)
    shapes, (ramp, coat) = _stones(theme), core(theme)
    for i, (x, y, size) in enumerate(sorted(spots, key=lambda spot: spot[1])):
        cell = int(np.ceil(size * 1.5)) * 2 + 4
        chunk = debris.chunk(shapes[i % len(shapes)], ramp, size, seed + i, 0.0, None if i % COATED else coat)
        stone = sdf.render(chunk, (cell, cell), (cell // 2, cell // 2))
        at = int(FOOT[1] + y - cell / 2 - size * 0.4), int(FOOT[0] + x - cell / 2)
        shadow = np.zeros_like(stone)
        shadow[..., :3] = ink
        gy, gx = np.mgrid[0:cell, 0:cell]
        shadow[..., 3] = np.where(np.hypot((gx - cell / 2 + 0.5) / (size * 1.25), (gy - cell / 2 - size * 0.55) / (size * 0.6)) < 1, 90, 0)
        for layer in (shadow, stone):
            top, left = max(0, at[0]), max(0, at[1])
            part = layer[top - at[0] : canvas.shape[0] - at[0], left - at[1] : canvas.shape[1] - at[1]]
            spot = canvas[top : top + part.shape[0], left : left + part.shape[1]]
            spot[:] = fx.over(spot, part)
    return canvas


def _stones(theme):
    """Do que é feito o entulho de um tema."""
    face = matter(theme)
    return ("rock", "bricks", "bricks") if face == "bricks" else (face,)


def seated(image):
    """Põe o desenho no quadro da folha, com o meio da base no pé."""
    return fx.placed(image, CELL, CELL[1] - FOOT[1])


def cracked(theme, w, h, sideways):
    """Parede rachada, no tamanho dado em casas. sideways diz que a passagem
    corre de leste a oeste: a parede aparece de lado, e as pedras caídas ficam
    ao pé das duas faces. O topo da que se vê de frente é o que o jogo pinta por baixo dela,
    com a beira onde há sala dos dois lados. Daqui vai só o pedaço lascado."""
    ramp = THEMES[theme]["w"]
    seed = THEMES[theme]["seed"] + 80
    if sideways:
        index = np.concatenate([_side(theme, h, "w", seed), _side(theme, h, "e", seed + 1)], 1)
        middle = -h * T // 2
        spots = [(-28, 9, 4.0), (-33, -2, 2.8), (-28, -11, 3.2), (28, 11, 2.8), (32, 3, 4.2), (28, -9, 2.8)]
        spots = [(x, middle + y, size) for x, y, size in spots]
        image = colored(index, ramp)
    else:
        if w > 1:
            index, hole, groove, back = _front(theme, seed, 2, (29, 48), (13, 23), (205, 335, 20, 160, 95, 250), 22, ((30, 56, 4),), 3)
            spots = [(-22, 4, 3.0), (-9, 6, 5.0), (0, 9, 2.8), (12, 5, 4.0), (24, 3, 2.6)]
        else:
            index, hole, groove, back = _front(theme, seed, 1, (30, 24), (12, 14), (200, 340, 30, 150, 265), 13, ((11, 35, 4),), 2)
            spots = [(-10, 4, 4.0), (1, 7, 2.8), (10, 4, 3.4)]
        image = colored(carve(index, hole, groove, ramp, seed, np.zeros(index.shape, bool)), ramp)
        rows = np.arange(CAP - RIM)[:, None]
        image[: CAP - RIM][(back == 0) | (rows < CAP - RIM - 1 - back)] = 0
    return _litter(seated(image), theme, spots, seed)


def rest(theme, w, h, sideways):
    """O que sobra depois da explosão: nas laterais da passagem, um toco da
    parede com a borda quebrada, e o entulho ao pé dele, assentado no piso."""
    spec = THEMES[theme]
    seed = spec["seed"] + 90 + w * 3 + h
    if sideways:
        canvas = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    else:
        index = tones(_whole(spec, w), spec["w"])
        left, right = _stub(w, seed), _stub(w, seed + 1)
        x = np.arange(w * T)[None, :]
        keep = (x < left[:, None]) | (x >= w * T - right[:, None])
        index[(x == left[:, None] - 1) | (x == left[:, None] - 2)] = 1
        index[x == w * T - right[:, None]] = 4
        image = colored(index, spec["w"])
        image[~keep] = 0
        canvas = seated(image)
    heaps = _litter(np.zeros_like(canvas), theme, _heaps(w, h, sideways), seed)
    return fx.over(canvas, settled(heaps, spec["f"], *filter(None, core(theme))))


def _heaps(w, h, sideways):
    """Onde o entulho se junta: ao pé dos dois lados da passagem."""
    wide, tall = w * T // 2, h * T
    if sideways:
        top = [(-15, 9 - tall, 4.2), (-4, 6 - tall, 3.0), (12, 8 - tall, 4.8), (20, 13 - tall, 2.8)]
        return top + [(-18, -5, 3.2), (-7, -3, 4.4), (8, -4, 2.8), (17, -6, 3.8)]
    if w == 1:
        return [(3 - wide, 3, 3.4), (11 - wide, 5, 2.4), (wide - 4, 3, 3.6), (wide - 12, 6, 2.4)]
    left = [(4 - wide, 3, 4.6), (13 - wide, 5, 3.0), (10 - wide, -7, 3.4)]
    return left + [(wide - 5, 3, 4.0), (wide - 14, 6, 2.8), (wide - 11, -6, 3.8)]


def _whole(spec, w):
    """A parede inteira, antes de rachar."""
    return front(spec, masonry(spec, spec["seed"] + 31)[0][:, : w * T])


def _stub(w, seed):
    """Largura do toco em cada linha: fina no alto e larga no chão."""
    rough = np.interp(np.arange(T), np.arange(0, T + 5, 5), Rng(seed).uniform(-1.6, 1.6, 11))
    return np.round((4 if w > 1 else 3) + (7 if w > 1 else 3) * (np.arange(T) / T) ** 2 + rough).astype(int)


def boards(w, h, sideways):
    """As tábuas da parede mais forte, com a sombra delas, para qualquer tema."""
    if sideways:
        return seated(np.concatenate([_side_boards(h, side) for side in "we"], 1))
    image = sdf.render(debris.boards(w), CELL, FOOT)
    solid = image[..., 3] > 0
    shadow = shift(solid, 3, 1) & ~solid
    inside = np.zeros_like(solid)
    inside[FOOT[1] - h * T : FOOT[1], FOOT[0] - w * 24 + 1 : FOOT[0] + w * 24 - 1] = True
    image[shadow & inside] = (*palette.rgb(palette.INK), 120)
    return image


def plates(w, h, sideways):
    """As chapas de ferro da parede que só a bazuca abre, com a sombra delas."""
    if sideways:
        image = sdf.render(debris.side_plates(h), CELL, (FOOT[0], FOOT[1] - h * T // 2), pitch=math.pi / 2)
    else:
        image = sdf.render(debris.plates(w), CELL, FOOT)
    solid = image[..., 3] > 0
    image[shift(solid, 2, 1) & ~solid] = (*palette.rgb(palette.INK), 120)
    return image


def _side_boards(tall, side):
    """O xis de tábuas pregado numa das faces da parede de lado."""
    high, long, rim = sum(sides.NARROW), tall * T, sides.NARROW[1]
    image = np.zeros((high, long, 4), np.uint8)
    y, x = np.mgrid[0:high, 0:long]
    wood, iron = (np.array(palette.ramp(name) + [palette.rgb(palette.INK)], np.uint8) for name in ("wood", "iron"))
    middle, half = rim + 10.5, long / 2 - 5
    for turn in (-1, 1):
        along = x - long / 2 + 0.5
        off = y - middle - turn * along * 6.0 / half
        board = (np.abs(along) < half) & (np.abs(off) < 3)
        cast = np.roll(board, (2, 1), (0, 1)) & ~board & (y > rim)
        image[cast & (image[..., 3] == 0)] = (*palette.rgb(palette.INK), 120)
        tone = np.select([off < -2, off < -1, off < 1, off < 2], [6, 5, 4, 3], 2)
        tone[(np.abs(along) > half - 1) | (np.abs(off) > 2.5) & (off > 0)] = 1
        grain = noise(board.shape, (high, max(4, long // 12)), 7 + turn)
        tone = np.where((grain > 0.68) & (np.abs(off) < 2), tone - 1, tone)
        image[board, :3], image[board, 3] = wood[tone][board], 255
        for end in (-1, 1):
            nail = np.hypot(along - end * (half - 4), off) < 1.5
            image[nail & board, :3] = iron[np.where(off < 0, 5, 2)][nail & board]
    return sides.turned(image, side)


def centered(image):
    """Um desenho pequeno com o meio no pé do quadro da folha."""
    canvas = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    h, w = image.shape[:2]
    canvas[FOOT[1] - h // 2 : FOOT[1] - h // 2 + h, FOOT[0] - w // 2 : FOOT[0] - w // 2 + w] = image
    return canvas


def piece(shape, ramp, size, seed, turn, coat=None, floor=None):
    """Um quadro de um pedaço que gira no ar ou, com a rampa do piso, do mesmo pedaço parado."""
    cell = int(np.ceil(size * 1.7)) * 2 + 2
    image = sdf.render(debris.chunk(shape, ramp, size, seed, turn, coat), (cell, cell), (cell // 2, cell // 2))
    return centered(settled(image, floor, *filter(None, (ramp, coat))) if floor else image)


def _settled(ramp, size, foot, balls, bites, seed, merge, pale=0.45):
    """Funde os gomos em poeira do chão, com a base assentada em foot. pale é o tom mais escuro
    dela, de 0 a 1."""
    mask, light, _ = fx.cloud(*size, balls, seed, rough=0.07, merge=merge, bites=bites, frayed=0.14)
    _, y = fx.grid(*size)
    ground = foot[1] + 2 + 2.5 * fx.noise(*size, 7, seed)
    return fx.paint(mask & (y < ground), pale + 0.44 * light**1.4, ramp)


def _footed(image, foot):
    """Um desenho com o pé dele no pé do quadro da folha."""
    canvas = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    top, left = FOOT[1] - foot[1], FOOT[0] - foot[0]
    canvas[top : top + image.shape[0], left : left + image.shape[1]] = image
    return canvas


def dust(ramp, seed, t):
    """Poeira da parede e do piso: os gomos da fumaça das bombas (fx.lobes), que incham
    depressa, sobem devagar e se abrem cedo, para não tapar quem está ali. t vai de 0 a 1."""
    size, foot = (126, 102), (63, 78)
    middle = (foot[0], foot[1] - 14)
    balls, bites = fx.lobes(t, middle, 6, seed, 9, (8, 31), (9.0, 17.0), 14, slow=0.7, flat=0.46, shut=0.06)
    more, eaten = fx.lobes(t, (middle[0], middle[1] - 5), 3, seed + 3, 3, (4, 15), (13.0, 18.0), 24, slow=0.7, flat=0.46, shut=0.14)
    return _footed(_settled(ramp, size, foot, balls + more, bites + eaten, seed, 1.5), foot)


def low_dust(ramp, t):
    """Poeira rasteira: sai de baixo de uma base de uma casa e corre rente ao chão para os
    dois lados, se abrindo do meio para fora. t vai de 0 a 1."""
    size, foot = (138, 48), (69, 36)
    spread = 1 - (1 - t) ** 2.6
    balls, bites = [], []
    for side in (-1, 1):
        for i, (a, b, c, d) in enumerate(fx.scatter(5, 23 + side)):
            far = (i + 0.8 * a) / 5
            r = (6.0 + 4.0 * c) * (1.25 - 0.5 * far) * (0.72 + 0.4 * spread) * (1 - 0.25 * t)
            x = foot[0] + side * (3 + 18 * far + 34 * (0.25 + 0.75 * far) * spread)
            y = foot[1] - r * 0.55 - (2 + 7 * b) * t
            gone = min(1.0, max(0.0, (t - 0.12 - 0.22 * far - 0.12 * d) / 0.58))
            balls.append((x, y, r))
            bites.append(fx.bite(x, y + r * 0.3 * gone, r, gone, -side * 0.8, 0.6))
    return _footed(_settled(ramp, size, foot, balls, bites, 23, 1.8), foot)


SCRAPE, SCRAPE_FOOT = (138, 72), (69, 48)


def scraped(ramp, t, way):
    """O que a pata joga para trás ao raspar o chão: um leque baixo de poeira que cresce ao se
    afastar dela, com lascas do piso na frente. way é para onde ele voa na tela, e t vai de 0 a
    1."""
    way, foot = np.array(way, float), np.array(SCRAPE_FOOT, float)
    # De lado, a largura do leque é o fundo do chão, que a câmera achata.
    across = np.array([-way[1], way[0] * 0.3]) / np.hypot(*way)
    run = 1 - (1 - t) ** 2.4
    balls, bites = [], []
    for i, (a, b, c, d) in enumerate(fx.scatter(8, 73)):
        far = (i + 0.7 * a) / 8
        r = (5.6 + 3.4 * c) * (0.64 + 0.7 * far) * min(1.0, 0.6 + 2.4 * t) * (1 - 0.3 * t)
        x, y = foot + way * (10 * far + 40 * (0.12 + 0.88 * far) * run) + across * (2 * b - 1) * (3 + 12 * far) * run
        y -= r * 0.55 + (3 + 8 * d) * far * run
        gone = min(1.0, max(0.0, (t - 0.2 - 0.24 * (1 - far) - 0.12 * d) / 0.52))
        balls.append((x, y, r))
        bites.append(fx.bite(x, y + r * 0.3 * gone, r, gone, -way[0] * 0.8, 0.6))
    image = _settled(ramp, SCRAPE, (0, SCRAPE_FOOT[1] + 40 * max(0.0, way[1])), balls, bites, 73, 1.7, 0.58)
    for i, (a, b, c, d) in enumerate(fx.scatter(5, 91)):
        # Um salto só, que passa da poeira, e o pouso.
        hop = min(1.0, t / (0.5 + 0.25 * d))
        x, y = foot + way * (4 + (16 + 34 * (i + a) / 5) * hop) + across * (2 * b - 1) * 16 * hop
        if t < 0.78 + 0.2 * d:
            chip = sdf.render(debris.chunk("rock", ramp, 2.2 + 1.6 * c, 31 + i, hop * (0.6 + d)), (15, 15), (7, 7))
            left, top = int(round(x)) - 7, int(round(y - 4 * (6 + 9 * c) * hop * (1 - hop))) - 9
            spot = image[top : top + 15, left : left + 15]
            spot[chip[..., 3] > 0] = chip[chip[..., 3] > 0]
    return _footed(image, SCRAPE_FOOT)


def heap(ramp, t, size):
    """A poeira de um batente: um monte baixo no pé dele, que corre para a direita, se achata e
    se abre. size é o tamanho dela, 1 no portão do chefe. t vai de 0 a 1."""
    cell, foot = (99, 48), (27, 36)
    run = 1 - (1 - t) ** 2.4
    balls, bites = [], []
    for i, (a, b, c, d) in enumerate(fx.scatter(7, 57)):
        far = (i + 0.7 * a) / 7
        r = size * (7.6 + 4.2 * c) * (1.16 - 0.5 * far) * min(1.0, 0.5 + 2.6 * t) * (1 - 0.34 * t)
        x = foot[0] - 3 + size * (22 * far + 38 * (0.2 + 0.8 * far) * run)
        y = foot[1] - r * 0.55 - size * (7 * b) * (1 - far) * (1 - 0.5 * t)
        gone = min(1.0, max(0.0, (t - 0.16 - 0.24 * (1 - far) - 0.12 * d) / 0.5))
        balls.append((x, y, r))
        bites.append(fx.bite(x, y + r * 0.3 * gone, r, gone, -0.8, 0.6))
    return _footed(_settled(ramp, cell, foot, balls, bites, 57, 1.8), foot)


STEP, STEP_FOOT = (72, 30), (36, 21)


def step_dust(ramp, t):
    """A poeira que as patas levantam na saída e no pouso do pulo: a rasteira, do tamanho
    do Giorgino. t vai de 0 a 1."""
    spread = 1 - (1 - t) ** 2.8
    balls, bites = [], []
    for side in (-1, 1):
        for i, (a, b, c, d) in enumerate(fx.scatter(4, 41 + side)):
            far = (i + 0.8 * a) / 4
            r = (4.2 + 2.6 * c) * (1.2 - 0.45 * far) * (0.8 + 0.3 * spread) * (1 - 0.25 * t)
            x = STEP_FOOT[0] + side * (4 + 7 * far + 18 * (0.3 + 0.7 * far) * spread)
            y = STEP_FOOT[1] - r * 0.5 - (1 + 6 * b) * t
            gone = min(1.0, max(0.0, (t - 0.12 - 0.2 * far - 0.12 * d) / 0.62))
            balls.append((x, y, r))
            bites.append(fx.bite(x, y + r * 0.3 * gone, r, gone, -side * 0.8, 0.6))
    return _settled(ramp, STEP, STEP_FOOT, balls, bites, 41, 1.4)
