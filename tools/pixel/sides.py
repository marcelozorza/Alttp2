"""As paredes dos lados e a do sul, vistas de dentro da sala. A câmera olha do
meio dela, como numa caixa aberta, então toda parede mostra a face, com o pé no
chão e o alto do lado de fora. A do norte é a de masonry.py, a mais alta.

A face de um lado ocupa meia casa. Cada casa do atlas leva duas peças: na metade
da direita, a da parede com chão a leste, e na da esquerda, a com chão a oeste.
"""

import numpy as np

from . import palette
from .ground import T, bevel, bricks, fbm, noise, per_label, quantize, relief, voronoi
from .masonry import CAP, INK, RIM, colored

# A metade da casa, com a quina clara do alto, o fio escuro e a face. O alto da
# parede do norte tem uma quina de RIM pontos.
HALF = T // 2
EDGE = 3
TALL = HALF - EDGE
FRONT = T - CAP
LONG = 4 * T
# As viradas de uma parede do lado: reta, a quina em que ela encontra a face do
# norte ou a do sul, e o canto de dentro com cada uma.
STRAIGHT, FRONT_CORNER, BACK_CORNER, FRONT_NOOK, BACK_NOOK = range(5)
# Os tons da quina do alto, da mais funda para a do lado da sala, e os da beira
# do topo de uma parede fina, a partir da borda.
RIM_TONES, THIN = (3, 5, 4), (INK, 3, 3, 2, 1, 1)
# Quanto cada parede clareia ou escurece: a luz vem do alto e da esquerda.
LIGHT = {"e": -0.045, "w": 0.01, "n": -0.05}


# ------------------------------------------------------- a face, deitada


def labels(spec, seed):
    """As peças da face, vistas de longe: a do norte, encolhida até a altura das
    outras. Cada linha é uma altura, do alto ao pé."""
    if spec["face"] == "bricks":
        whole = bricks((T, LONG), seed, *spec.get("brick", (12, 24)), 4, spec.get("wobble", 1.2))
        return whole[((np.arange(TALL) + 0.5) * FRONT / TALL).astype(int)]
    if spec["face"] == "rock":
        return voronoi((TALL, LONG), (3, 9), seed, 1.5)[0]
    at, along = np.mgrid[0:TALL, 0:LONG]
    return np.where(_beam(at), 16 + (at > TALL // 2), along // 12)


def _beam(at):
    """As vigas de uma parede de tábua, no alto e no pé."""
    return (at < 5) | (at >= TALL - 5)


def turned(image, side):
    """Leva a face deitada para o lugar em que ela aparece."""
    seen = np.swapaxes(image, 0, 1) if side in "we" else image
    return {"e": seen, "w": seen[:, ::-1], "n": seen[::-1]}[side]


def laid(image, side):
    """O contrário: deita a face, com o alto dela em cima."""
    return image[::-1] if side == "n" else np.swapaxes(image if side == "e" else image[:, ::-1], 0, 1)


def _planks(spec, seed):
    """O risco e o veio de cada tábua, antes de a parede virar."""
    at, along = np.mgrid[0:TALL, 0:LONG]
    grain = noise((TALL, LONG), (3, 96), seed + 2)
    line = np.where(along % 12 == 0, 0.09, 0) - np.where(along % 12 == 11, 0.22, 0)
    beam = 0.10 + np.where((at == 0) | (at == TALL - 5), 0.12, 0) - np.where((at == 4) | (at == TALL - 1), 0.2, 0)
    return np.where(_beam(at), beam + (noise((TALL, LONG), (12, 6), seed + 8) - 0.5) * 0.14, line + (grain - 0.5) * 0.22)


def face(spec, seed, side):
    """A face de uma parede, em índices da rampa, com quatro casas de comprido: a
    leste ("e") e a oeste ("w") de pé, com T * 4 linhas, e a do sul ("n") deitada."""
    pieces = np.unique(labels(spec, seed), return_inverse=True)[1].reshape(TALL, LONG)
    seen = turned(pieces, side)
    at = turned(np.mgrid[0:TALL, 0:LONG][0], side)
    value = 0.50 + per_label(seen, seed + 1, -0.07, 0.07) + (0.5 - at / TALL) * 0.16 + LIGHT[side]
    if spec["face"] == "planks":
        value += turned(_planks(spec, seed), side)
    else:
        slope, distance = bevel(seen, 2.4)
        cells = (4, 16) if side == "n" else (16, 4)
        grain = fbm(seen.shape, cells, seed + 3, 3)
        rough = 5.0 if spec["face"] == "rock" else 1.4
        value += relief(slope * 2.0 + grain * rough, 0.17) + (grain - 0.5) * 0.12 - 0.17 * (distance < 1)
    index = quantize(value, spec["w"], 0, 6)
    # A quina joga sombra no alto da face, e o pé acaba no escuro.
    for row, drop in ((1, 2), (2, 1), (3, 1)):
        index[at == row] = np.maximum(0, index[at == row] - drop)
    index[at == TALL - 2] = np.minimum(index[at == TALL - 2], 1)
    index[at == TALL - 1] = 0
    index[at == 0] = INK
    return index


def strip(spec, seed, side):
    """A face com a quina clara do alto: HALF pontos de largura."""
    index = face(spec, seed, side)
    tones = np.array(RIM_TONES)[:, None]
    rim = turned(np.repeat(tones, LONG, 1), side)
    # A quina do sul fica do lado de cá, mais longe da luz.
    rim = np.maximum(0, rim - (side == "n"))
    return np.concatenate([index, rim] if side in "wn" else [rim, index], 0 if side == "n" else 1)


# ------------------------------------------------------------ as viradas


def _height(steps, tall, rim):
    """A altura de um ponto na parede a tantos pontos do pé: 1 no fio escuro do
    alto e, daí para cima, a quina, até 2."""
    steps = steps + 0.5
    return np.where(steps < tall, steps / tall, 1 + (steps - tall) / rim)


def _heights():
    """A altura de cada ponto da metade da direita de uma casa, contada do pé da
    parede de lado, do da face do norte e do da do sul."""
    y, x = np.mgrid[0:T, HALF:T]
    return _height(T - 1 - x, TALL, EDGE), _height(T - 1 - y, FRONT, RIM), _height(y, TALL, EDGE)


def _corner(part, own, other, inward):
    """Corta a parede de lado na linha em que ela encontra a outra. own e other
    são as alturas nas duas. inward é o canto de dentro: ali a linha é um vinco
    escuro, com sombra dos dois lados, e na quina ela pega luz."""
    index, alpha = part
    apart = own - other if inward else other - own
    alpha[apart <= 0] = 0
    if inward:
        near = np.minimum(own, other) < 1
        alpha[(apart <= 0) & (apart > -0.16) & near] = 64
        alpha[(apart <= 0) & (apart > -0.07) & near] = 110
        index[(apart <= 0)] = INK
        for reach, drop in ((0.16, 1), (0.06, 1)):
            spot = (apart > 0) & (apart < reach) & near & (index != INK)
            index[spot] = np.maximum(0, index[spot] - drop)
    else:
        spot = (apart > 0) & (apart < 0.07) & (own < 0.94) & (index != INK)
        index[spot] = np.minimum(6, index[spot] + 1)
    return index, alpha


def _half(strips, side, shape, phase):
    """Uma peça da parede de lado, na metade da casa em que ela fica. A de oeste
    se corta espelhada, como a de leste."""
    index = strips[side][phase * T : (phase + 1) * T].copy()
    if side == "w":
        index = index[:, ::-1]
    part = index, np.full(index.shape, 255)
    own, front, back = _heights()
    if shape != STRAIGHT:
        other = front if shape in (FRONT_CORNER, FRONT_NOOK) else back
        part = _corner(part, own, other, shape in (FRONT_NOOK, BACK_NOOK))
        if shape in (FRONT_NOOK, BACK_NOOK):
            part[1][other >= 2] = 0
    index, alpha = part
    return (index[:, ::-1], alpha[:, ::-1]) if side == "w" else (index, alpha)


def _painted(index, alpha, ramp):
    image = colored(index, ramp)
    image[..., 3] = alpha
    return image


def walls(spec, seed):
    """As paredes dos lados: as cinco viradas, com quatro casas cada uma."""
    strips = {side: strip(spec, seed + turn, side) for turn, side in enumerate("we")}
    out = []
    for shape in range(5):
        row = []
        for phase in range(4):
            halves = [_half(strips, side, shape, phase) for side in "we"]
            index, alpha = (np.concatenate(both, 1) for both in zip(*halves))
            row.append(_painted(index, alpha, spec["w"]))
        out.append(np.concatenate(row, 1))
    return out


def back(spec, seed):
    """A face de dentro da parede do sul, quatro casas, no alto delas."""
    image = np.zeros((T, LONG, 4), np.uint8)
    image[:HALF] = colored(strip(spec, seed, "n"), spec["w"])
    return image


def edges(ramp):
    """A parede do sul que é fina só mostra o topo: a beira dele, a ponta dela
    sobre a face do lado e o canto em que a quina do lado vira a beira."""
    edge, end, turn = np.zeros((3, T, T, 4), np.uint8)
    colors = np.array(palette.ramp(ramp) + [palette.rgb(palette.INK)], np.uint8)
    edge[: len(THIN)] = turn[: len(THIN)] = 255
    edge[: len(THIN), :, :3] = turn[: len(THIN), :, :3] = colors[list(THIN)][:, None]
    end[0] = (*colors[INK], 255)
    turn[:EDGE, HALF : HALF + EDGE, :3] = colors[list(RIM_TONES)]
    turn[:EDGE, HALF - EDGE : HALF, :3] = colors[list(RIM_TONES[::-1])]
    return edge, end, turn
