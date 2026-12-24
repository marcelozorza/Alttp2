"""Marcas que os golpes deixam no chão: a fuligem de uma explosão, com as brasas que
esfriam nela, e a rachadura da pancada de um chefe. Tudo em branco, só com a força de
cada pixel: o jogo pinta cada camada com um tom do piso da sala (world/scars.gd)."""

import functools
import math
from collections import namedtuple

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from . import fx, sdf

# Lado do desenho. Todas nascem no meio dele.
SIDE = 240
# Força de cada faixa da fuligem, da beirada para o meio, de 0 a 255, e quanto cada uma
# entra na mancha.
SOOT = ((0.0, 72), (0.17, 124), (0.36, 176))
SPECKS, COALS = 26, 7
# Um golpe que racha o chão: até onde ele chega, em pixels de arte, quantos raios abre,
# quantos curtos nascem entre eles, a largura da fenda no meio e as voltas que ligam os
# raios. De cada volta, a distância do meio, em partes do alcance, e a chance de cada trecho.
Blow = namedtuple("Blow", "reach rays stubs width rings")
SLAM = Blow(117, 9, 7, 4.2, ((0.17, 1.0), (0.34, 1.0), (0.56, 0.7)))
DENT = Blow(42, 6, 3, 3.4, ((0.32, 1.0), (0.62, 0.6)))
# Força da fenda e a da beirada dela que pega a luz, no meio e na ponta.
CLEFT, LIP = (255, 190), (190, 70)
# Força da sombra e da luz de uma placa, da menos à mais inclinada, e a maior
# parte do desenho que uma placa ocupa. A de fora é o chão que ficou inteiro.
SHADE, SHINE = (0, 40, 72, 104), (0, 30, 54, 78)
PLATE = 0.12


def _white(strength):
    out = np.full(strength.shape + (4,), 255, np.uint8)
    out[..., 3] = np.clip(strength, 0, 255)
    return out


def _from_middle(reach):
    """Distância de cada pixel ao meio, em partes de reach, e o ângulo dele."""
    x, y = fx.grid(SIDE, SIDE)
    dx, dy = x - SIDE / 2, y - SIDE / 2
    return np.hypot(dx, dy) / reach, np.arctan2(dy, dx)


def _dot(canvas, turn, far, width, height, force):
    """Um ponto solto, a uma distância do meio."""
    left, top = (int(SIDE / 2 + wave(turn) * far) for wave in (math.cos, math.sin))
    spot = canvas[top : top + height, left : left + width]
    spot[spot == 0] = force


def _around(turn, knots, seed):
    """Ruído de 0 a 1 que dá a volta no círculo sem emenda."""
    values = np.random.default_rng(seed).random(knots)
    place = (turn / math.tau % 1.0) * knots
    first = place.astype(int) % knots
    part = place - np.floor(place)
    part = part * part * (3 - 2 * part)
    return values[first] * (1 - part) + values[(first + 1) % knots] * part


def soot(reach, seed):
    """Mancha que se abre em riscos para fora, com respingos em volta."""
    far, turn = _from_middle(reach)
    edge = 0.52 + 0.24 * _around(turn, 7, seed) + 0.24 * _around(turn, 31, seed + 1) ** 2
    depth = edge - far + 0.09 * fx.noise(SIDE, SIDE, 7, seed + 2)
    canvas = np.zeros((SIDE, SIDE))
    for limit, force in SOOT:
        canvas[depth > limit] = force
    for a, b, c, _d in fx.scatter(SPECKS, seed + 3):
        size = 2 if c > 0.6 else 1
        _dot(canvas, a * math.tau, (0.66 + 0.30 * b) * reach, size, size, SOOT[1][1])
    return _white(canvas)


def coals(reach, seed):
    """Brasas soltas na fuligem."""
    canvas = np.zeros((SIDE, SIDE))
    for a, b, c, d in fx.scatter(COALS, seed):
        _dot(canvas, a * math.tau, (0.10 + 0.52 * b) * reach, 2 + (c > 0.6), 1 + (d > 0.4), 255)
    return _white(canvas)


def _walk(rng, turn, start, end, stride):
    """Pontos de uma fenda que segue numa direção aos solavancos."""
    points, far, off = [], start, 0.0
    while far < end:
        points.append((math.cos(turn + off) * far, math.sin(turn + off) * far))
        far += stride * rng.uniform(0.64, 1.36)
        off = rng.uniform(-0.24, 0.24) * min(1.0, 14 / far + 0.25)
    return [*points, (math.cos(turn + off) * end, math.sin(turn + off) * end)]


def _nearest(points, far):
    """O ponto de uma fenda mais perto de uma distância do meio."""
    return min(points, key=lambda p: abs(math.hypot(*p) - far))


def _clefts(blow, seed):
    """Onde o chão se abriu."""
    rng = np.random.default_rng(seed)
    reach, stride = blow.reach, 4 + 0.085 * blow.reach
    canvas = Image.new("L", (SIDE, SIDE), 0)
    draw = ImageDraw.Draw(canvas)

    def split(points, wide):
        for a, b in zip(points, points[1:]):
            width = max(1, round(blow.width * wide * (1 - math.hypot(*a) / reach)))
            draw.line([(SIDE // 2 + round(x), SIDE // 2 + round(y)) for x, y in (a, b)], fill=255, width=width)

    rays = []
    for i in range(blow.rays):
        turn = (i + rng.uniform(-0.28, 0.28)) * math.tau / blow.rays
        rays.append(_walk(rng, turn, 0.04 * reach, reach * rng.uniform(0.66, 1.0), stride))
        split(rays[-1], 1.0)
        if rng.random() < 0.7:
            fork = _nearest(rays[-1], reach * rng.uniform(0.35, 0.6))
            aside = turn + rng.choice((-1, 1)) * rng.uniform(0.30, 0.46)
            far = math.hypot(*fork)
            tip = min(far + reach * rng.uniform(0.16, 0.30), reach)
            split([fork, *_walk(rng, aside, far + 0.08 * reach, tip, stride)], 0.48)
    for i in range(blow.stubs):
        turn = (i + 0.5 + rng.uniform(-0.3, 0.3)) * math.tau / blow.stubs
        split(_walk(rng, turn, 0.07 * reach, reach * rng.uniform(0.26, 0.42), stride), 0.57)
    for ring, chance in blow.rings:
        for pair in zip(rays, rays[1:] + rays[:1]):
            if rng.random() < chance:
                a, b = (_nearest(ray, reach * ring * rng.uniform(0.86, 1.14)) for ray in pair)
                bow = rng.uniform(0.96, 1.12) / 2
                split([a, ((a[0] + b[0]) * bow, (a[1] + b[1]) * bow), b], 0.43)
    return np.array(canvas) > 0


@functools.lru_cache(maxsize=None)
def _cracked(blow, seed):
    """A camada escura, com as fendas e as placas em sombra, e a clara, com a beirada das
    fendas e as placas viradas para a luz."""
    far, _turn = _from_middle(blow.reach)
    cleft = _clefts(blow, seed)
    lip = (sdf.move(cleft, 1) | sdf.move(cleft, 0, 1)) & ~cleft
    dark = np.where(cleft, CLEFT[0] + (CLEFT[1] - CLEFT[0]) * far, 0)
    lit = np.where(lip, LIP[0] + (LIP[1] - LIP[0]) * far, 0)
    plates, count = ndimage.label(~cleft)
    numbers = range(1, count + 1)
    rng = np.random.default_rng(seed + 1)
    for plate, (cy, cx) in zip(numbers, ndimage.center_of_mass(~cleft, plates, numbers)):
        mask = (plates == plate) & ~lip
        if mask.sum() > mask.size * PLATE:
            continue
        # O chão afunda no meio: a placa de baixo e a da direita olham para a luz.
        dx, dy = ((at - SIDE / 2) / blow.reach for at in (cx, cy))
        lean = 3.9 * dx + 4.9 * dy + rng.uniform(-1.4, 1.4)
        step = round(lean * (1.3 - math.hypot(dx, dy)))
        layer, tilts = (lit, SHINE) if step > 0 else (dark, SHADE)
        layer[mask] = tilts[min(abs(step), len(tilts) - 1)]
    return _white(dark), _white(lit)


def crack(blow, seed, layer, grown):
    """Uma camada da rachadura, até a parte dela que já se abriu."""
    out = _cracked(blow, seed)[layer].copy()
    out[_from_middle(blow.reach)[0] > grown] = 0
    return out
