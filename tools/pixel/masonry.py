"""A alvenaria das dungeons: a face das paredes em tijolo, rocha ou tábua, o
topo, as quinas e o talho que abre um buraco ou um nicho na parede pronta.
"""

import numpy as np
from scipy import ndimage

from . import palette
from .ground import T, Rng, bevel, bricks, edge_distance, fbm, noise, paint, per_label, quantize, relief, slabs, voronoi

S4, STRIP = (4 * T, 4 * T), (T, 4 * T)
# Quanto do topo da parede aparece na casa da face, e quanto disso é a quina clara.
CAP, RIM = 12, 4
# A altura da viga que escora a rocha da mina, numa face inteira.
BEAM = 8
# O índice da tinta do contorno, depois dos sete tons da rampa.
INK = 7
# A rampa da rocha que segura as ilhas da torre.
ROCK = "sky_wall"
# Onde começa o esteio da parede de cal, em cada duas casas: longe das quinas, que cortam a casa.
STUD = 19


# ---------------------------------------------------------------- a face


def _bricks(seed, height=12, length=24, wobble=1.2):
    """Tijolos: rodapé escuro, luz no alto."""
    labels = bricks(STRIP, seed, height, length, 4, wobble)
    _u, labels = np.unique(labels, return_inverse=True)
    labels = labels.reshape(STRIP)
    height, distance = bevel(labels, 2.4)
    grain = fbm(STRIP, (4, 16), seed + 3, 3)
    y = np.arange(T)[:, None] / (T - 1)
    value = 0.50 + per_label(labels, seed + 1, -0.07, 0.07) + relief(height * 2.0 + grain * 1.4, 0.17, False)
    value += (grain - 0.5) * 0.12 - 0.17 * (distance < 1) + (0.5 - y) * 0.16
    return value, labels


def _rock(seed):
    """Rocha bruta: blocos irregulares."""
    labels, gap = voronoi(STRIP, 36, seed, 1.0)
    lumps = fbm(STRIP, (3, 12), seed + 2, 4)
    height = np.minimum(gap, 6) * 0.7 + lumps * 10
    y = np.arange(T)[:, None] / (T - 1)
    value = 0.46 + per_label(labels, seed + 1, -0.06, 0.06) + relief(height, 0.15, False)
    value += (0.5 - y) * 0.18 - np.where(gap < 1.3, 0.13, 0)
    return value, labels


def _planks(seed):
    """Paredes de tábua em pé com vigas."""
    y, x = np.mgrid[0:T, 0 : 4 * T]
    plank = x // 12
    grain = noise(STRIP, (4, 96), seed + 2) * 0.6 + noise(STRIP, (8, 48), seed + 5) * 0.4
    value = 0.50 + per_label(plank, seed + 1, -0.06, 0.06) + (grain - 0.5) * 0.22
    value += np.where(x % 12 == 0, 0.09, 0) - np.where(x % 12 == 11, 0.22, 0)
    value += (0.5 - y / (T - 1)) * 0.12
    beam = (y < 7) | (y > 41)
    band = 0.60 + np.where((y == 0) | (y == 42), 0.14, 0) - np.where((y == 6) | (y == 47), 0.2, 0)
    band = band + (noise(STRIP, (24, 6), seed + 8) - 0.5) * 0.16
    value = np.where(beam, band, value)
    value -= np.where((y == 7) | (y == 8), 0.14, 0)
    return value, np.where(beam, 16 + (y > 41), plank)


def timbered(value, tall, seed):
    """A viga que escora a rocha no alto da face, em linhas do alto ao pé. O tom dela é o de uma
    madeira escura, e o veio corre ao comprido. A rocha fica na sombra logo abaixo dela."""
    out = value.copy()
    high = BEAM * tall // (T - CAP)
    grain = noise(value.shape, (value.shape[0] // 3, 10), seed + 12)
    lines = np.arange(high)[:, None]
    wood = 0.36 + (grain[:high] - 0.5) * 0.12 - 0.12 * (grain[:high] > 0.70)
    wood = wood + 0.14 * (lines == 0) - 0.14 * (lines == high - 1)
    out[2 : high + 2] = wood
    for row, drop in ((0, 0.24), (1, 0.16), (2, 0.07)):
        out[high + 2 + row] -= drop
    return out


def beam(tall):
    """A grossura das vigas de uma parede de cal com esta altura."""
    return tall // 9 + 2


def plaster(seed, tall, studs=False):
    """Parede de cal entre duas vigas, a do alto e a do pé, vista de frente: o valor de cada ponto
    e o número da placa de reboco em que ele está. Com studs há um esteio a cada duas casas. A
    do norte fica sem eles, porque ali os esteios são as colunas da sala (piers.py)."""
    shape = (tall, 4 * T)
    y, x = np.mgrid[0:tall, 0 : 4 * T]
    high = beam(tall)
    labels, _gap = voronoi(shape, (max(2, tall // 9), 14), seed + 4)
    # A cal é lisa, com manchas largas de umidade, mais fortes ao pé.
    damp = fbm(shape, (2, 7), seed + 3, 3)
    value = 0.75 + (damp - 0.5) * 0.34 - 0.10 * (y / tall) ** 2
    value += relief(fbm(shape, (max(3, tall // 6), 30), seed + 6, 2) * 1.6, 0.16, False)
    wood = np.zeros(shape, bool)
    wood[:high] = wood[tall - high :] = True
    grain = (noise(shape, (tall, 10), seed + 8) - 0.5) * 0.18
    timber = 0.32 + grain + 0.13 * ((y == 0) | (y == tall - high)) - 0.16 * ((y == high - 1) | (y == tall - 1))
    if studs:
        at = (x - STUD) % (2 * T)
        up = ~wood & (at < 10)
        rise = (noise(shape, (3, 4 * T), seed + 11) - 0.5) * 0.16
        timber = np.where(up, 0.37 + rise + 0.13 * (at == 1) - 0.20 * ((at == 0) | (at == 9)), timber)
        value -= 0.16 * ((at >= 10) & (at < 12))
        wood |= up
    value -= 0.18 * (y == high) + 0.09 * (y == high + 1)
    return np.where(wood, timber, value), np.where(wood, labels.max() + 1 + (y > tall // 2) + 2 * ((y >= high) & (y < tall - high)), labels)


def _plaster(seed):
    """A parede de cal do norte, na altura das outras faces: o que passa da altura que aparece
    (front) é a viga do pé, repetida."""
    value, labels = plaster(seed, T - CAP)
    rows = np.minimum(np.arange(T), T - CAP - 2)
    rows[-1] = T - CAP - 1
    return value[rows], labels[rows]


def masonry(spec, seed):
    """A face da parede de um tema: o valor de cada ponto, de 0 a 1, e o número
    da peça (tijolo, pedra ou tábua) em que ele está."""
    if spec.get("plaster"):
        return _plaster(seed)
    if spec["face"] == "bricks":
        return _bricks(seed, *spec.get("brick", (12, 24)), spec.get("wobble", 1.2))
    value, labels = (_rock if spec["face"] == "rock" else _planks)(seed)
    return (timbered(value + spec["timber"], T - CAP, seed) if "timber" in spec else value), labels


def finish_face(value, ramp):
    index = quantize(value, ramp, 0, 6)
    index[-1] = 0
    index[-2] = np.minimum(index[-2], 1)
    index[0] = np.minimum(6, index[0] + 1)
    return paint(index, ramp)


def _with_cap(face, cap, ramp):
    """A casa da face: 12 pixels do topo da parede e, abaixo, a face, com a
    quina clara e a sombra que ela joga no alto da face."""
    out = np.concatenate([cap[-CAP:], face[: T - CAP - 2], face[-2:]])
    colors = palette.ramp(ramp)
    for y, tone in zip(range(CAP - RIM, CAP), (3, 4, 5, 4)):
        out[y, :, :3] = colors[tone]
    out[CAP, :, :3] = palette.rgb(palette.INK)
    index = np.arange(CAP + 1, CAP + 4)
    out[index, :, :3] = (out[index, :, :3] * np.array([0.55, 0.68, 0.82])[:, None, None]).astype(np.uint8)
    snap = np.array(colors + [palette.rgb(palette.INK)], int)
    part = out[index, :, :3].astype(int)
    nearest = ((part[..., None, :] - snap) ** 2).sum(-1).argmin(-1)
    out[index, :, :3] = snap[nearest]
    return out


def front(spec, value):
    """As casas da face de um tema, com o topo, a partir do valor dela."""
    ramp = spec["w"]
    cap = cap_texture(ramp, spec["seed"] + 30, spec["cap"], spec.get("top", 0.23))[:, : value.shape[1]]
    return _with_cap(finish_face(value, ramp), cap, ramp)


# -------------------------------------------------------------------- o topo


def cap_texture(ramp, seed, style, base=0.23):
    """O topo das paredes: escuro, para o olho ficar na sala. base é o tom: o castelo final o
    clareia, porque ao lado do buraco negro o topo escuro parecia outro buraco (2027-01-01)."""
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
    value = base + (grain - 0.5) * 0.12 - np.where(line, 0.10, 0) + np.where(np.roll(line, 1, 0) & ~line, 0.035, 0)
    return paint(quantize(value, ramp, 0, 2), ramp)


def lid_texture(ramp, seed, style, base):
    """A laje que cobre um bloco solto. Ela é mais clara que o topo das paredes e que o piso ao
    lado: escura, o bloco parecia uma caixa aberta. As pedras são pequenas, porque num bloco de uma
    casa de largura uma pedra grande parece um painel liso."""
    if style == "rock":
        labels, _gap = voronoi(S4, 40, seed + 2)
    elif style == "planks":
        # Deitadas, como num tampo de mesa: de pé, pareciam outra face.
        y, x = np.mgrid[0 : S4[0], 0 : S4[1]]
        labels = y // 12 * 2 + (x + y // 12 * 40) % S4[1] // 96
    else:
        labels = slabs(S4, seed + 2, 16, 0.35, 1.0)
    height, distance = bevel(labels, 2.0)
    grain = fbm(S4, 12, seed, 3)
    value = base + per_label(labels, seed + 1, -0.04, 0.04) - 0.12 * (distance < 1)
    return paint(quantize(value + relief(height * 1.2 + grain * 1.2, 0.13), ramp, 0, 5), ramp)


def lid_rims(ramp):
    """A quina em volta da laje, clara no alto e à esquerda: a dos lados, a do alto e as duas
    juntas. O jogo usa cada metade da casa em separado."""
    out = []
    for above, beside in ((0, 1), (1, 0), (1, 1)):
        index = np.full((T, T), -1)
        for i, (light, dark) in reversed(list(enumerate(((INK, INK), (5, 2), (4, 3))))):
            if beside:
                index[:, i], index[:, T - 1 - i] = light, dark
            if above:
                index[i, i * beside : T - i * beside] = light
        image = colored(np.maximum(index, 0), ramp)
        image[index < 0, 3] = 0
        out.append(image)
    return out


def gloom_pieces(color):
    """O breu que toma aos poucos o topo de uma parede grossa. São 16 peças,
    cada uma no encontro de quatro casas, e o número dela soma as que já são
    miolo: 1 a do alto à esquerda, 2 a do alto à direita, 4 e 8 as de baixo."""
    at = (np.arange(T) + 0.5) / T
    x, y = np.meshgrid(at, at)
    out = np.zeros((*S4, 4), np.uint8)
    out[..., :3] = color
    for number in range(16):
        a, b, c, d = (number >> bit & 1 for bit in range(4))
        depth = (a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y
        j, i = divmod(number, 4)
        out[j * T : (j + 1) * T, i * T : (i + 1) * T, 3] = np.round(np.round(depth * 8) / 8 * 255)
    return out


def hole_pieces(ramp, seed, face, deep=2, glow=None):
    """A parede do buraco, que some no escuro depois de deep casas. glow é a
    rampa da luz que sobe do fundo e pega a base dela."""
    down = np.arange(T) - (T - 1) / 2
    # A face clareia no alto: sem tirar isso, a segunda casa emendaria mal.
    slope = (face.mean(axis=1) * down).sum() / (down**2).sum()
    level = face - slope * down[:, None] if deep > 1 else face
    index = np.tile(quantize(level - 0.10, ramp, 0, 6), (deep, 1))
    rows = np.arange(deep * T)[:, None] / (deep * T)
    fade = rows * 6.0 + noise((deep * T, 4 * T), (6 * deep, 24), seed) * 1.4 - 1.0
    index = np.maximum(-1, index - np.maximum(0, fade).astype(int))
    # Sem os fios que sobram das juntas claras, soltos no meio do escuro.
    solid = ndimage.binary_opening(np.pad(index >= 0, ((0, 0), (3, 3)), "wrap"), np.ones((3, 3)))[:, 3:-3]
    out = np.zeros(index.shape + (4,), np.uint8)
    out[..., :3] = np.array(palette.ramp(ramp), np.uint8)[np.maximum(index, 0)]
    if glow:
        lit = (index < 2) & (rows > 0.45)
        out[lit, :3] = np.array(palette.ramp(glow), np.uint8)[np.maximum(index[lit], 0)]
    out[..., 3] = np.where(solid, 255, 0)
    out[0, :, :3] = palette.ramp(ramp)[5]
    out[1, :, :3] = palette.ramp(ramp)[3]
    return out


def foot_pieces(spec, seed, face, reach=88):
    """O pé das ilhas da torre, solto no céu: a fiada de cima da parede e, embaixo dela, a rocha
    que a segura, que afina em pedras penduradas. Ele não some no escuro, porque ali não há
    escuro, e a rocha fica no azul da sombra. São tantas casas que se repetem quantas a face tem,
    cada uma com as suas pedras. Devolve o pé do meio e o das pontas, em que cada metade da casa
    some para o lado de fora."""
    shape, ramp = (2 * T, face.shape[1]), spec["w"]
    cells = shape[1] // T
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    draw = Rng(seed)
    course = min(T // 2, round(reach * 0.45))
    depth, at = np.full(shape[1], course + 3.0), draw.uniform(0, 20)
    while at < shape[1] - 12:
        half, long = draw.uniform(11, 34), draw.uniform(0.50, 1.0) * reach
        away = np.abs((np.arange(shape[1]) - at - half + 2 * T) % shape[1] - 2 * T)
        depth = np.maximum(depth, min(long, half * 3.6) * np.clip(1 - (away / half) ** 2, 0, 1) ** 0.75)
        at += half * draw.uniform(1.1, 1.7)
    jag = np.round((fbm(shape, (12, 6 * cells), seed + 1, 2) - 0.5) * 11)
    labels, gap = voronoi(shape, (7, 3 * cells), seed + 2)
    pieces = []
    for ends in (False, True):
        reaches = depth
        if ends:
            outside = np.minimum(np.arange(shape[1]) % T, T - 1 - np.arange(shape[1]) % T)
            reaches = np.minimum(depth, course * 0.6 + outside * 2.3)
        left = reaches[None] + jag * (y > 6) - y
        # Sem as pontas de um pixel só, que pareciam fios.
        body = ndimage.binary_opening(np.pad(left > 0, ((3, 0), (3, 3)), "wrap"), np.ones((1, 3)))[3:, 3:-3]
        # A pedra solta: volume de gomo, com a luz da esquerda, e cada vez mais escura.
        round_ = np.sqrt(np.clip(left, 0, 46)) * 1.5 + np.minimum(gap, 3) * 0.4
        value = 0.40 + per_label(labels, seed + 3, -0.05, 0.05) + relief(round_, 0.15, False)
        value -= np.where(gap < 1.1, 0.09, 0) + y / shape[0] * 0.20
        value[:course] = face[:course] - 0.06
        index = quantize(value, ramp, 1, 4)
        index[course] = np.maximum(index[course] - 2, 0)
        index[course + 1] = np.maximum(index[course + 1] - 1, 1)
        index[body & ~(shift(body, -1, 0) & np.roll(body, -1, 1))] = 0
        if ends:
            index[body & (x % T == T - 1)] = 0
        out = np.where((y < course)[..., None], colored(index, ramp), colored(index, ROCK))
        out[0, :, :3], out[1, :, :3] = palette.ramp(ramp)[5], palette.ramp(ramp)[3]
        out[~body] = 0
        pieces.append(out)
    return pieces


# ---------------------------------------------------------------- o talho


def shift(mask, dy, dx, fill=False):
    """Anda com a máscara sem dar a volta na borda."""
    out = np.full_like(mask, fill)
    h, w = mask.shape
    ys, xs = slice(max(0, -dy), min(h, h - dy)), slice(max(0, -dx), min(w, w - dx))
    out[ys.start + dy : ys.stop + dy, xs.start + dx : xs.stop + dx] = mask[ys, xs]
    return out


def tones(image, ramp):
    """Da imagem de volta para os índices da rampa. A tinta vira INK."""
    colors = np.array(palette.ramp(ramp) + [palette.rgb(palette.INK)], int)
    return ((image[..., None, :3].astype(int) - colors) ** 2).sum(-1).argmin(-1)


def colored(index, ramp):
    colors = np.array(palette.ramp(ramp) + [palette.rgb(palette.INK)], np.uint8)
    out = np.full(index.shape + (4,), 255, np.uint8)
    out[..., :3] = colors[index]
    return out


def carve(index, hole, groove, ramp, seed, top):
    """Pinta o buraco e as fendas por cima do desenho. top marca o que é topo
    da parede: ali o buraco é um poço, visto de cima, e não um nicho."""
    h, w = index.shape
    solid = ~hole
    out = index.copy()
    # Miolo: pedras de dentro, com a sombra que a beira do alto e a da esquerda
    # jogam sobre elas.
    inner, gap = voronoi((h, 192), (max(3, h // 7), 28), seed + 21)
    inner, gap = inner[:, :w], gap[:, :w]
    value = 0.25 + per_label(inner, seed + 4, -0.05, 0.06) + relief(np.minimum(gap, 4) * 0.8, 0.10, False)
    value -= np.where(gap < 1.0, 0.07, 0) + 0.11 * top
    shade, low = np.zeros((h, w)), np.zeros((h, w))
    for step in range(12):
        low = np.maximum(low, np.where(shift(solid, -1 - step, 0, True), 1 - step / 11, 0))
        if step < 7:
            shade = np.maximum(shade, np.where(shift(solid, step + 1, round((step + 1) * 0.55), True), 1 - step / 8, 0))
    out[hole] = quantize(np.clip(value - 0.17 * shade + 0.07 * low, 0, 1), ramp, 0, 3)[hole]
    # Nicho: o topo das peças de baixo pega luz, menos junto da beira esquerda.
    dark = np.zeros((h, w), bool)
    for step in range(1, 7):
        dark |= shift(solid, 0, step, True)
    done = top | ~shift(hole, 4, 0)
    for step, tone in ((1, 5), (2, 4), (3, 3)):
        lip = hole & shift(solid, -step, 0, True) & ~done
        out[lip] = np.where(dark[lip], tone - 1, tone)
        done |= lip
    # Poço: a parede de dentro, ao norte.
    done = ~top
    for step, tone in enumerate((3, 3, 2, 2, 1), 1):
        wall = hole & shift(solid, step, 0, True) & ~done
        out[wall] = tone - (per_label(inner, seed + 6)[wall] < 0.35)
        done |= wall
    # Beiras: clara embaixo e à direita, escura no alto do nicho.
    body = solid & (out != INK)
    edge = body & shift(hole, 1, 0)
    out[edge] = np.minimum(5, np.maximum(out[edge], 2) + 1 + ~top[edge])
    edge = body & shift(hole, -1, 0)
    out[edge] = np.where(top[edge], np.minimum(4, out[edge] + 1), np.maximum(0, out[edge] - 1))
    edge = body & shift(hole, 0, 1)
    out[edge] = np.minimum(5, out[edge] + 1)
    # Fendas: o sulco e, abaixo e à direita dele, a quina que pega luz.
    dig = (groove > 0) & solid
    lit = body & (shift(dig, 1, 0) | shift(dig, 0, 1)) & ~dig
    out[lit] = np.minimum(5, out[lit] + 1 + top[lit])
    out[dig] = np.where((groove[dig] > 0.6) | top[dig], 0, 1)
    return out


def niche(spec, seed, column):
    """Uma casa da face com uma peça a menos: um nicho raso, do tamanho da peça,
    com a sombra da de cima. É só enfeite, e não se confunde com a parede que a
    bomba abre, de buraco torto, fendas e pedras caídas ao pé."""
    value, labels = masonry(spec, seed)
    ramp, across = spec["w"], slice(column * T, (column + 1) * T)
    out = np.zeros((T, T, 4), np.uint8)
    seen = labels.copy()
    seen[T - CAP - 3 :] = -1
    whole = [n for n in np.unique(seen[:, across]) if n >= 0 and (seen[:, across] == n).sum() == (labels == n).sum()]
    if not whole:
        return out
    gone = np.zeros((T, T), bool)
    gone[CAP:] = seen[: T - CAP, across] == max(whole, key=lambda n: (labels == n).sum())
    solid = ~gone
    grain = fbm((T, T), 12, seed + 7, 2)
    index = quantize(0.27 + (grain - 0.5) * 0.24, ramp, 1, 2)
    for step in range(1, 6):
        index[gone & shift(solid, step, min(step, 3), True) & (index > (step > 3))] -= 1
    index[gone & shift(solid, 0, -1, True)] = 3
    index[gone & shift(solid, -1, 0, True)] = 4
    index[gone & (shift(solid, 0, 2, True) | shift(solid, 3, 0, True))] = 0
    out[gone] = colored(index, ramp)[gone]
    return out
