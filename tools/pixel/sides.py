"""As paredes dos lados e a do sul, vistas de dentro da sala. A câmera olha do
meio dela, como numa caixa aberta, então toda parede mostra a face, com o pé no
chão e o alto do lado de fora. A do norte é a de masonry.py.

Há dois tamanhos de face. A larga é igual à do norte. A estreita cabe em meia
casa e serve à parede com chão dos dois lados e às ombreiras das portas.
"""

import numpy as np

from . import palette
from .ground import T, bevel, bricks, fbm, noise, per_label, quantize, relief, voronoi
from .masonry import CAP, INK, RIM, colored, plaster, timbered

FRONT, LONG = T - CAP, 4 * T
# O tamanho de uma face: a altura dela e a da quina clara, que fica por cima.
WIDE, NARROW = (FRONT, RIM), (T // 2 - 3, 3)
# As viradas de uma parede do lado: reta, a quina em que ela encontra a face do
# norte ou a do sul, e o canto de dentro com cada uma.
STRAIGHT, FRONT_CORNER, BACK_CORNER, FRONT_NOOK, BACK_NOOK = range(5)
# Os tons da quina do alto, da mais funda para a do lado da sala, e os da beira
# do topo de uma parede fina, a partir da borda.
RIM_TONES = {RIM: (3, 4, 5, 4), 3: (3, 5, 4)}
THIN = (INK, 3, 3, 2, 1, 1)
# Quanto cada parede clareia ou escurece: a luz vem do alto e da esquerda.
LIGHT = {"e": -0.045, "w": 0.01, "n": -0.05}
# Na mina, os lampiões ficam quase todos na parede do norte. A rocha das outras clareia mais que
# a dela, tantas vezes, para as quatro faces se lerem contra o piso. Nas ruínas, quem clareia as
# três é o "far" do tema.
FAR_LIFT = {"e": 3.6, "w": 2.6, "n": 4.4}


# ------------------------------------------------------- a face, deitada


def labels(spec, seed, tall):
    """As peças da face, vistas de longe: a do norte, encolhida até a altura
    dada. Cada linha é uma altura, do alto ao pé."""
    if spec.get("plaster"):
        return plaster(seed, tall, True)[1]
    if spec["face"] == "bricks":
        whole = bricks((T, LONG), seed, *spec.get("brick", (12, 24)), 4, spec.get("wobble", 1.2))
        return whole[((np.arange(tall) + 0.5) * FRONT / tall).astype(int)]
    if spec["face"] == "rock":
        return voronoi((tall, LONG), (3, 9), seed, 1.5)[0]
    at, along = np.mgrid[0:tall, 0:LONG]
    return np.where(_beams(tall), 16 + (at > tall // 2), along // 12)


def _beams(tall):
    """As vigas de uma parede de tábua, no alto e no pé."""
    at, high = np.arange(tall)[:, None], _beam(tall)
    return (at < high) | (at >= tall - high)


def _beam(tall):
    """A grossura de uma viga."""
    return tall // 8 + 3


def turned(image, side):
    """Leva a face deitada para o lugar em que ela aparece."""
    seen = np.swapaxes(image, 0, 1) if side in "we" else image
    return {"e": seen, "w": seen[:, ::-1], "n": seen[::-1]}[side]


def laid(image, side):
    """O contrário: deita a face, com o alto dela em cima."""
    return image[::-1] if side == "n" else np.swapaxes(image if side == "e" else image[:, ::-1], 0, 1)


def _planks(seed, tall):
    """O risco e o veio de cada tábua, antes de a parede virar. No moinho as salas têm parede de
    cal, e a tábua fica para o que segura o piso, como as beiras do buraco."""
    at, along = np.mgrid[0:tall, 0:LONG]
    high = _beam(tall)
    plank = np.where(along % 12 == 0, 0.09, 0) - np.where(along % 12 == 11, 0.22, 0)
    plank += (noise((tall, LONG), (3, 96), seed + 2) - 0.5) * 0.22
    beam = 0.10 + np.where((at == 0) | (at == tall - high), 0.12, 0) - np.where((at == high - 1) | (at == tall - 1), 0.2, 0)
    beam += (noise((tall, LONG), (12, 6), seed + 8) - 0.5) * 0.14
    return np.where(_beams(tall), beam, plank)


def face(spec, seed, side, tall):
    """A face de uma parede, em índices da rampa, com quatro casas de comprido: a
    leste ("e") e a oeste ("w") de pé, com T * 4 linhas, e a do sul ("n") deitada."""
    pieces = np.unique(labels(spec, seed, tall), return_inverse=True)[1].reshape(tall, LONG)
    seen = turned(pieces, side)
    at = turned(np.mgrid[0:tall, 0:LONG][0], side)
    light = LIGHT[side] + spec.get("far", 0)
    value = 0.50 + per_label(seen, seed + 1, -0.07, 0.07) + (0.5 - at / tall) * 0.16 + light
    if spec["face"] == "planks":
        value = turned(plaster(seed, tall, True)[0], side) + LIGHT[side] if spec.get("plaster") else value + turned(_planks(seed, tall), side)
    else:
        slope, distance = bevel(seen, 2.4)
        cells = (4, 16) if side == "n" else (16, 4)
        grain = fbm(seen.shape, cells, seed + 3, 3)
        rough = 5.0 if spec["face"] == "rock" else 1.4
        value += relief(slope * 2.0 + grain * rough, 0.17) + (grain - 0.5) * 0.12 - 0.17 * (distance < 1)
    if "timber" in spec:
        value = turned(timbered(laid(value + spec["timber"] * FAR_LIFT[side], side), tall, seed), side)
    index = quantize(value, spec["w"], 0, 6)
    # A quina joga sombra no alto da face, e o pé acaba no escuro.
    for row, drop in ((1, 2), (2, 1), (3, 1)):
        index[at == row] = np.maximum(0, index[at == row] - drop)
    index[at == tall - 2] = np.minimum(index[at == tall - 2], 1)
    index[at == tall - 1] = 0
    index[at == 0] = INK
    return index


def strip(spec, seed, side, size):
    """A face com a quina clara do alto."""
    tall, rim = size
    index = face(spec, seed, side, tall)
    top = turned(np.repeat(np.array(RIM_TONES[rim])[:, None], LONG, 1), side)
    # A quina do sul fica do lado de cá, mais longe da luz.
    top = np.maximum(0, top - (side == "n"))
    return np.concatenate([index, top] if side in "wn" else [top, index], 0 if side == "n" else 1)


# ------------------------------------------------------------ as viradas


def _height(steps, tall, rim):
    """A altura de um ponto na parede a tantos pontos do pé: 1 no fio escuro do
    alto e, daí para cima, a quina, até 2."""
    steps = steps + 0.5
    return np.where(steps < tall, steps / tall, 1 + (steps - tall) / rim)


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


def _piece(strips, side, shape, phase, size):
    """Uma peça da parede de lado: índices e o quanto cada ponto cobre. A de
    oeste se corta espelhada, como a de leste."""
    index = strips[side][phase * T : (phase + 1) * T].copy()
    if side == "w":
        index = index[:, ::-1]
    part = index, np.full(index.shape, 255)
    if shape != STRAIGHT:
        y, x = np.mgrid[0:T, 0 : sum(size)]
        own = _height(sum(size) - 1 - x, *size)
        other = _height(T - 1 - y if shape in (FRONT_CORNER, FRONT_NOOK) else y, *WIDE)
        part = _corner(part, own, other, shape in (FRONT_NOOK, BACK_NOOK))
        if shape in (FRONT_NOOK, BACK_NOOK):
            part[1][other >= 2] = 0
    index, alpha = part
    return (index[:, ::-1], alpha[:, ::-1]) if side == "w" else (index, alpha)


def _painted(index, alpha, ramp):
    image = colored(index, ramp)
    image[..., 3] = alpha
    return image


def narrow_walls(spec, seed):
    """As paredes estreitas dos lados: as cinco viradas, com quatro casas cada
    uma. Na metade da direita da casa, a parede com chão a leste, e na da
    esquerda, a com chão a oeste."""
    strips = {side: strip(spec, seed + turn, side, NARROW) for turn, side in enumerate("we")}
    out = []
    for shape in range(5):
        row = []
        for phase in range(4):
            halves = [_piece(strips, side, shape, phase, NARROW) for side in "we"]
            index, alpha = (np.concatenate(both, 1) for both in zip(*halves))
            row.append(_painted(index, alpha, spec["w"]))
        out.append(np.concatenate(row, 1))
    return out


def wide_walls(spec, seed, side):
    """As paredes largas de um lado, encostadas no lado da casa em que há chão:
    as cinco viradas em seguida, com quatro casas cada uma."""
    strips = {side: strip(spec, seed, side, WIDE)}
    out = np.zeros((T, 5 * LONG, 4), np.uint8)
    high = sum(WIDE)
    for shape in range(5):
        for phase in range(4):
            left = (shape * 4 + phase) * T + (T - high) * (side == "e")
            out[:, left : left + high] = _painted(*_piece(strips, side, shape, phase, WIDE), spec["w"])
    return out


def back(spec, seed):
    """A face de dentro da parede do sul, quatro casas, no alto delas."""
    image = np.zeros((T, LONG, 4), np.uint8)
    image[: sum(WIDE)] = colored(strip(spec, seed, "n", WIDE), spec["w"])
    return image


def edges(ramp):
    """A parede do sul que é fina só mostra o topo: a beira dele, a ponta dela
    sobre a face do lado e o canto em que a quina do lado vira a beira, na
    parede estreita, nas duas metades, e na larga, com chão a oeste e a leste."""
    edge, end, turn, west, east = np.zeros((5, T, T, 4), np.uint8)
    colors = np.array(palette.ramp(ramp) + [palette.rgb(palette.INK)], np.uint8)
    for image in (edge, turn, west, east):
        image[: len(THIN)] = 255
        image[: len(THIN), :, :3] = colors[list(THIN)][:, None]
    end[0] = (*colors[INK], 255)
    tall, rim = NARROW
    turn[:rim, T // 2 : T // 2 + rim, :3] = colors[list(RIM_TONES[rim])]
    turn[:rim, T // 2 - rim : T // 2, :3] = colors[list(RIM_TONES[rim][::-1])]
    high, rim = sum(WIDE), RIM
    west[:, high:] = east[:, : T - high] = 0
    east[:rim, T - high : T - high + rim, :3] = colors[list(RIM_TONES[rim])]
    west[:rim, high - rim : high, :3] = colors[list(RIM_TONES[rim][::-1])]
    return edge, end, turn, west, east
