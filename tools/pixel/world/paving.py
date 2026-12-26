"""Calçamento gasto do mundo de chegada: lajes assentadas na terra, de quinas
quebradas, com relva nas juntas e avançando pelas beiradas.

Cada laje é uma peça com altura. A quina de cima pega luz, a de baixo tem uma
face escura, e ela faz sombra no chão em volta. O que falta, racha ou o chão
cobriu sai de um sorteio com semente fixa.
"""

import numpy as np
from scipy import ndimage

from .. import palette
from ..ground import Rng, noise, slabs
from ..sdf import move
from .canvas import BLADES, NAMES, pebbles

# Folga em volta da mancha, em pixels: a sombra, o mato e as pedras soltas.
PAD = 24
UNIT = 24
# Raio das quinas inteiras, a parte das quinas que quebrou e até onde vai a quebra.
ROUND = 2
BROKEN, BREAK = 0.38, (5, 13)
# Altura da face de baixo de uma laje.
SIDE = 2
# Laje com menos que isto à mostra, o chão cobriu inteira.
SHOWN = 0.45
# Parte das lajes que rachou.
CRACKED = 0.42


def lay(t, spot, ramp, seed, low=3, missing=0.08, buried=0.3):
    """Calça a mancha com lajes do material. low é o tom da laje mais escura,
    missing, quantas faltam, e buried, quanto da beirada o chão cobriu."""
    ys, xs = np.nonzero(spot)
    top, left = max(0, ys.min() - PAD), max(0, xs.min() - PAD)
    window = np.s_[top : ys.max() + PAD, left : xs.max() + PAD]
    view = t.part(window)
    before = view.ramp.copy(), view.tone.copy()
    labels = _pieces(spot[window], seed, missing)
    cover = _cover(labels > 0, seed, buried)
    laid = np.unique(labels)
    labels[np.isin(labels, laid[ndimage.mean(~cover, labels, laid) < SHOWN])] = 0
    stone = settle(view, before, labels, cover, ramp, seed, low)
    away = ndimage.distance_transform_edt(~stone)
    around = (away > 5) & (away < 18)
    pebbles(view, around, max(3, around.sum() // 1500), seed + 14, ramp, low + 2)


def settle(view, before, labels, cover, ramp, seed, low):
    """Assenta as lajes numeradas em labels e devolve onde há pedra. before é o chão que as
    cobre em cover, e low pode mudar de ponto a ponto."""
    stone = _worn(labels, seed)
    _shadow(view, stone, labels > 0)
    _tops(view, stone, labels, ramp, seed, low)
    _cracks(view, stone, labels, seed)
    _bury(view, before, stone, cover & (labels > 0))
    _growth(view, stone & ~cover, seed)
    view.hard[stone & ~cover] = True
    return stone


def _grain(shape, size, seed):
    """Ruído de manchas de uns size pixels."""
    return noise(shape, tuple(max(2, n // size) for n in shape), seed)


def _pieces(spot, seed, missing):
    """O número da laje em cada ponto, ou 0 onde não há nenhuma: só ficam as que
    estão quase inteiras na mancha."""
    rows, cols = (n // UNIT + 2 for n in spot.shape)
    labels = slabs((rows * UNIT, cols * UNIT), seed, UNIT, 0.5, 1.6)[: spot.shape[0], : spot.shape[1]]
    labels = np.unique(labels, return_inverse=True)[1].reshape(spot.shape) + 1
    count = labels.max() + 1
    keep = Rng(seed + 1).rand(count) > missing
    keep[1:] &= ndimage.mean(spot, labels, range(1, count)) > 0.7
    return np.where(keep[labels], labels, 0)


def _worn(labels, seed):
    """As lajes com junta entre elas, quinas gastas ou quebradas e beiradas
    comidas aqui e ali."""
    rng = Rng(seed + 2)
    disc = np.hypot(*np.mgrid[-ROUND : ROUND + 1, -ROUND : ROUND + 1]) <= ROUND + 0.3
    bite = _grain(labels.shape, 5, seed + 3)
    out = np.zeros(labels.shape, bool)
    for number, box in enumerate(ndimage.find_objects(labels), 1):
        if box is None:
            continue
        piece = np.pad(labels[box] == number, 1)
        depth = ndimage.distance_transform_edt(piece)
        piece = ndimage.binary_opening(np.pad(depth > 1, ROUND), disc)[ROUND:-ROUND, ROUND:-ROUND]
        rough = np.pad(bite[box], 1, mode="edge")
        y, x = np.mgrid[0 : piece.shape[0], 0 : piece.shape[1]]
        for across, along in ((y, x), (y, x[:, ::-1]), (y[::-1], x), (y[::-1], x[:, ::-1])):
            if rng.rand() < BROKEN:
                a, b = rng.uniform(*BREAK, 2)
                piece &= across / a + along / b + (rough - 0.5) * 0.5 > 1.0
        piece &= depth > 1 + (rough > 0.74)
        out[box] |= piece[1:-1, 1:-1]
    return out


def _cover(paved, seed, buried):
    """O que a relva ou a terra já cobriu, em línguas que entram pela beirada."""
    inward = ndimage.distance_transform_edt(ndimage.binary_closing(paved, iterations=3))
    tongues = _grain(paved.shape, 30, seed + 5) + _grain(paved.shape, 6, seed + 6) * 0.2
    return inward < (tongues - 0.9 + buried) * 46


def _shadow(view, stone, paved):
    """A terra funda das juntas e a sombra de cada laje no chão."""
    view.shade(ndimage.binary_closing(stone, iterations=3) & ~stone & paved)
    view.shade(~stone & (move(stone, SIDE + 2) | move(stone, SIDE + 1, 2)))
    view.shade(~stone & (move(stone, 0, 2) | move(stone, 1, 1)))


def _tops(view, stone, labels, ramp, seed, low):
    """O tom de cada laje, o desgaste em manchas, a quina clara e a face escura."""
    rng = Rng(seed + 7)
    step = np.array([0, 1, 1, 2])[rng.randint(0, 4, labels.max() + 1)]
    wear = _grain(stone.shape, 19, seed + 8) + _grain(stone.shape, 6, seed + 15) * 0.25
    wear += (_grain(stone.shape, 2, seed + 17) - 0.5) * 0.3
    glint = _grain(stone.shape, 7, seed + 9)
    grit = Rng(seed + 10).rand(*stone.shape)
    lit = stone & (~move(stone, 1) | (~move(stone, 0, 1) & (glint > 0.35)))
    dim = stone & (~move(stone, -1) | (~move(stone, 0, -1) & (glint < 0.8)))
    flat = stone & ~lit & ~dim
    tone = low + step[labels] - (wear < 0.42) + (lit & (glint > 0.22)) - dim
    tone = tone - (flat & (grit < 0.010)) + (flat & (grit > 0.992))
    side = np.logical_or.reduce([move(stone, i) for i in range(1, SIDE + 1)]) & ~stone
    view.fill(side, ramp, np.maximum(0, low - 2))
    view.fill(stone, ramp, np.clip(tone, 1, len(palette.RAMPS[ramp]) - 1))


def _cracks(view, stone, labels, seed):
    """Rachaduras que cruzam algumas lajes: um risco escuro com a borda de baixo
    clara."""
    rng = Rng(seed + 11)
    dark, light = np.zeros(stone.shape, bool), np.zeros(stone.shape, bool)
    for number, box in enumerate(ndimage.find_objects(labels), 1):
        if box is None or rng.rand() > CRACKED:
            continue
        height, width = (part.stop - part.start for part in box)
        y, x = box[0].start + rng.uniform(0.2, 0.8) * height, float(box[1].start)
        angle = rng.uniform(-0.7, 0.7)
        if width < height:
            y, x, angle = float(box[0].start), box[1].start + rng.uniform(0.2, 0.8) * width, angle + 1.57
        for _ in range(int((height + width) * rng.uniform(0.4, 1.0))):
            at = int(y), int(x)
            if not (0 <= at[0] < stone.shape[0] - 1 and 0 <= at[1] < stone.shape[1]) or labels[at] != number:
                break
            dark[at] = light[at[0] + 1, at[1]] = True
            angle += rng.uniform(-0.55, 0.55)
            y += np.sin(angle)
            x += np.cos(angle)
    view.light(light & stone & ~dark)
    view.shade(dark & stone, 2)


def _bury(view, before, stone, cover):
    """Devolve o chão por cima das lajes, com a sombra dele na pedra ao lado. A
    face e a sombra de uma laje coberta, que passam dela, somem também."""
    seen = ndimage.binary_dilation(stone & ~cover, iterations=SIDE + 1)
    cover = cover | (ndimage.binary_dilation(cover, iterations=SIDE + 3) & ~seen)
    view.ramp[cover], view.tone[cover] = before[0][cover], before[1][cover]
    view.shade(stone & ~cover & (move(cover, 1) | move(cover, 2) | move(cover, 0, 1)))


def _growth(view, stone, seed):
    """Musgo nas lajes que estão na relva e folhas nas juntas e beiradas."""
    rng = Rng(seed + 12)
    green = view.ramp == NAMES.index("grass")
    damp = _grain(stone.shape, 11, seed + 13) + _grain(stone.shape, 4, seed + 16) * 0.2
    moss = ndimage.binary_dilation(green, iterations=6) & stone & (damp > 0.86)
    view.fill(moss, "grass", np.where(damp > 0.95, 3, 2))
    ys, xs = np.nonzero(green & ndimage.binary_dilation(stone, iterations=2))
    for k in rng.randint(0, max(1, len(ys)), len(ys) // 12):
        colors = {"a": ("grass", 4 + rng.randint(0, 2)), "b": ("grass", 2)}
        view.dot(ys[k] + 1, xs[k], BLADES[rng.randint(len(BLADES))], colors)
