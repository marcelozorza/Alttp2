"""O caracol das escadas entre andares, nas duas pontas: o buraco no chão, que desce para o
escuro, e a escada em pé, que sobe rente à parede e acaba na altura do muro. É a mesma escada
vista de cima e de baixo, com a mesma guarda de pedra, nas cores do piso e da parede do tema.

Cada ponta é um sólido, e Spiral.piece diz que peça ocupa cada ponto dele. Quem o desenha é um
raio de visão por ponto do quadro, que vê o chão um pouco deitado (LEAN) e a altura encolhida
(lift). x vai para o leste, y para cima e z para o sul, em pixels, com o piso da sala em y = 0.
"""

import functools
import math
from dataclasses import dataclass

import numpy as np

from . import fx, palette

# O quadro, o meio do caracol nele e o meio da base das quatro casas que ele ocupa.
CELL, MIDDLE, FOOT = (120, 144), (60, 95), (60, 138)
# A linha do quadro em que a parede do norte encontra o chão.
WALL_FOOT = FOOT[1] - 96
LEAN = 0.848
# Raios por lado de um pixel, e quanto um raio anda de cada vez.
N, MARCH = 4, 0.3

# Raios das peças, do meio para fora: o miolo, a beira dos degraus e a da guarda.
CORE, INNER, OUTER = 6.0, 41.0, 48.0
# A altura da guarda e a largura dos dois pilaretes da entrada.
RAIL, KNOB = 4.5, 5.2
# A largura do primeiro degrau, que é o patamar da entrada, e a dos outros, em graus.
FIRST, EACH = 42.0, 22.5
# O que um raio encontra.
NOTHING, GROUND, STEP, RIM, POST, PILLAR = range(6)
FLOOR_RAMP, WALL_RAMP = 0, 1
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
CORNERS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
INK, BLACK = (*palette.rgb(palette.INK), 255), (*palette.rgb(palette.BLACK), 255)
# Abaixo disso o poço é breu.
DARK = -46.0


@dataclass(frozen=True)
class Tones:
    """Os tons das peças de uma ponta, de 0 a 1, e de onde vem a luz da guarda (leste, sul)."""

    landing: float
    tread: float
    brink: float
    rim: float
    cap: float
    pillar: float
    light: tuple


@dataclass(frozen=True)
class Spiral:
    """Uma ponta. way é 1 se os degraus seguem pelo leste e -1 se seguem pelo oeste, a partir do
    ângulo start, e gate, o vão da guarda, em graus a partir do sul. first e rise são a altura do
    primeiro degrau e o quanto cada um muda, e post, pillar e bottom, a do miolo, a dos pilaretes
    e a do fundo."""

    way: int
    start: float
    gate: tuple
    count: int
    first: float
    rise: float
    thick: float
    lift: float
    post: float
    pillar: float
    bottom: float
    tones: Tones

    def is_sunk(self):
        return self.rise < 0

    def turn(self, angle):
        """Quanto já se andou no caracol, em graus."""
        return np.mod(self.way * (angle - self.start), 360.0)

    def step(self, turn):
        """O número do degrau, ou -1 depois do último."""
        step = np.where(turn < FIRST, 0, 1 + np.floor((turn - FIRST) / EACH)).astype(int)
        return np.where(step < self.count, step, -1)

    def in_gate(self, angle):
        return (angle > self.gate[0]) & (angle < self.gate[1])

    def piece(self, x, y, z):
        """A peça que ocupa cada ponto. No buraco, o chão em volta vai até o fundo do poço."""
        r, angle = np.hypot(x, z), np.degrees(np.arctan2(x, z))
        step, gate = self.step(self.turn(angle)), self.in_gate(angle)
        tread = self.first + self.rise * step
        above = (step >= 0) & (y > tread - self.thick)
        out = np.where((y <= 0) & ((r >= INNER) | (self.rise > 0)), GROUND, NOTHING)
        out[(r < INNER) & above & (y <= tread)] = STEP
        ring = (r >= INNER) & (r < OUTER) & (y > 0)
        if self.is_sunk():
            out[ring & ~gate & (y <= RAIL)] = RIM
        else:
            out[ring & above & gate & (y <= tread)] = STEP
            out[ring & above & ~gate & (y <= tread + RAIL)] = RIM
        out[(r < CORE) & (y <= self.post)] = POST
        for side in (math.radians(self.gate[0] - 4), math.radians(self.gate[1] + 4)):
            middle = (INNER + OUTER) / 2
            near = np.hypot(x - middle * math.sin(side), z - middle * math.cos(side)) < KNOB
            out[near & (y > 0) & (y <= self.pillar)] = PILLAR
        return out


HOLE = Spiral(
    1, -31.0, (-33.0, 33.0), 14, -0.6, -4.3, math.inf, 0.53, 5.0, 10.0, -70.0,
    Tones(0.69, 0.72, 0.15, 0.68, 0.66, 0.42, (-0.68, -0.73)),
)  # fmt: skip
CLIMB = Spiral(
    -1, 31.0, (-10.5, 31.0), 12, 5.0, 5.0, 6.0, 0.80, 69.0, 14.0, -1.0,
    Tones(0.70, 0.70, 0.16, 0.70, 0.74, 0.46, (-0.62, 0.10)),
)  # fmt: skip


@functools.cache
def _seen(spiral):
    """O que cada raio encontra: a peça, se é o alto dela, e o ponto."""
    v, u = np.mgrid[0 : CELL[1] * N, 0 : CELL[0] * N]
    x, v = (u.ravel() + 0.5) / N - MIDDLE[0], (v.ravel() + 0.5) / N - MIDDLE[1]
    kind, high = np.zeros(x.size, int), np.full(x.size, spiral.bottom)
    is_top = np.zeros(x.size, bool)
    live = np.arange(x.size)
    for y in np.arange(max(spiral.post, spiral.pillar) + 1.0, spiral.bottom, -MARCH):
        z = (v[live] + y * spiral.lift) / LEAN
        here = spiral.piece(x[live], y, z)
        hit = here != NOTHING
        at = live[hit]
        kind[at], high[at] = here[hit], y
        is_top[at] = spiral.piece(x[at], y + 2 * MARCH, z[hit]) == NOTHING
        live = live[~hit]
    return kind, is_top, x, high, (v + high * spiral.lift) / LEAN


def _toned(spiral, spec):
    """O tom de cada raio, de 0 a 1, a rampa dele e se ele é do caracol, e não do piso em volta."""
    kind, is_top, x, y, z = _seen(spiral)
    is_sunk, tones = spiral.is_sunk(), spiral.tones
    is_planks, dim = spec["face"] == "planks", 0.06 * spec.get("dim", 0)
    rng = np.random.default_rng(spec["seed"] + 5)
    r, angle = np.hypot(x, z), np.degrees(np.arctan2(x, z))
    east, south = np.sin(np.radians(angle)), np.cos(np.radians(angle))
    turn = spiral.turn(angle)
    step = spiral.step(turn)
    is_sill = is_sunk & spiral.in_gate(angle) & (r >= INNER) & (r < OUTER)

    # Os degraus: a sombra ao pé do que está acima, a quina do lado que desce e os veios da tábua.
    into = np.where(step == 0, turn, turn - FIRST - (step - 1) * EACH)
    width = np.where(step == 0, FIRST, EACH)
    entry, leave = r * np.sin(np.radians(into)), r * np.sin(np.radians(width - into))
    foot, brink = (entry, leave) if is_sunk else (leave, entry)
    deep = 0.083 * step * is_sunk
    tread = np.where(step == 0, tones.landing, tones.tread) - dim - deep + rng.uniform(-0.02, 0.02, 32)[step]
    if is_sunk:
        joint = np.mod(z * LEAN, 9.0 if is_planks else 17.0) < 1.0
        tread = tread - 0.18 * ((step == 0) & joint)
    if is_planks:
        line = np.floor(leave / 1.6)
        grain = np.mod(r + np.mod(line * 11 + step * 7, 5) * 9, 34) < 20
        tread = tread - 0.075 * (grain & (np.mod(line + step, 4) == 2) & (deep < 0.4))
    tread = np.where((foot < 2.5) & ((step > 0) | (not is_sunk)), tread - 0.13, tread)
    tread = np.where((brink < 1.7) & (deep < 0.7), tread + tones.brink, tread)
    riser = 0.30 - 0.7 * deep if is_sunk else 0.36 + 0.02 * np.mod(step, 2)

    # A guarda, em pedras curvas, mais clara do lado da luz, e a face de fora dela.
    lit = tones.light[0] * east + tones.light[1] * south
    stone = np.floor(np.mod(angle, 360) / 18.0).astype(int)
    joint = np.radians(np.mod(angle, 18.0)) * r < 1.2
    rim = tones.rim - dim + rng.uniform(-0.05, 0.05, 128)[stone]
    rim = np.where(OUTER - r < 1.5, rim + 0.16 * lit, rim)
    rim = np.where(r - INNER < 1.5, rim - 0.16 * lit, rim) - 0.24 * joint
    around = np.radians(np.mod(angle, 360)) * OUTER
    seam = np.mod(around, 9.0) < 1.1 if is_planks else np.mod(y, 9.0) < 1.2
    outside = 0.44 - dim - 0.10 * east + 0.02 * south - 0.13 * seam
    side = 0.34 - dim if is_sunk else np.where(r < (INNER + OUTER) / 2, 0.40 - dim, outside)

    # A soleira do buraco e as paredes do poço, em fiadas que escurecem.
    sill = 0.80 - dim - 0.30 * (r - INNER < 1.4) - 0.14 * (OUTER - r < 1.2)
    course = np.floor(-y / 10.5)
    upright = np.mod(around * INNER / OUTER + 7.5 * np.mod(course, 2), 15.0) < 1.5
    well = 0.36 - 0.115 * course - 0.12 * (upright & (course < 2))

    pole = (0.42 + 0.010 * np.minimum(y, 0) if is_sunk else 0.50 - 0.028 * x) - dim
    cap = tones.cap - dim
    tone = np.select(
        [kind == STEP, kind == RIM, kind == GROUND, kind == POST, kind == PILLAR],
        [
            np.where(is_top, tread, np.where(r < INNER - 0.8, riser - dim, outside)),
            np.where(is_top, rim, side),
            np.where(is_sill, sill, well),
            np.where(is_top, cap - 0.14 * (is_sunk & (r < 3.4)), pole),
            np.where(is_top, cap, tones.pillar - dim),
        ],
    )
    is_floor = is_top & ((kind == STEP) | (kind == GROUND))
    return tone, np.where(is_floor, FLOOR_RAMP, WALL_RAMP), (kind != GROUND) | ~is_top | is_sill


def _by_pixel(values):
    """Os raios de cada pixel, no último eixo."""
    w, h = CELL
    return values.reshape(h, N, w, N).transpose(0, 2, 1, 3).reshape(h, w, N * N)


def draw(spiral, spec):
    """O caracol com o contorno e a sombra dele. Cada pixel leva a cor da peça que mais o cobre."""
    kind, _is_top, _x, y, _z = _seen(spiral)
    tone, ramp, solid = (_by_pixel(values) for values in _toned(spiral, spec))
    is_dark = _by_pixel((kind == NOTHING) | (y < DARK)) & solid
    cover = solid.sum(2)
    walled = (solid & (ramp == WALL_RAMP)).sum(2) * 2 >= cover
    chosen = solid & (ramp == np.where(walled, WALL_RAMP, FLOOR_RAMP)[..., None])
    mean = (tone * chosen).sum(2) / np.maximum(chosen.sum(2), 1)
    image = np.zeros((*cover.shape, 4), np.uint8)
    for name, here in ((spec["f"], ~walled), (spec["w"], walled)):
        colors = np.array(palette.ramp(name), np.uint8)
        index = np.floor(mean * len(colors)).astype(int)
        image[here, :3] = colors[np.clip(index, 0, len(colors) - 1)][here]
        image[here & (index < 0), :3] = INK[:3]
    image[..., 3] = 255
    image[is_dark.sum(2) * 2 > cover] = BLACK
    full = cover * 2 >= N * N
    image[~full] = 0
    image[_around(full, SIDES).any(0) & ~full] = INK
    image = _tidy(image)
    return fx.over(_hole_shadow() if spiral.is_sunk() else _climb_shadow(image[..., 3] > 0), image)


def _around(values, steps):
    return np.stack([np.roll(values, step, (0, 1)) for step in steps])


def _tidy(image):
    """Dá ao pixel que não tem vizinho da mesma cor a cor que mais há em volta dele."""
    color = np.ascontiguousarray(image).view(np.uint32)[..., 0]
    near = _around(color, SIDES + CORNERS)
    votes = (near[:, None] == near[None]).sum(1).argmax(0)
    commonest = np.take_along_axis(near, votes[None], 0)[0]
    tidy = np.where((near == color).any(0), color, commonest)
    return tidy[..., None].view(np.uint8)


def _shade(strength):
    """Uma sombra da cor do contorno, com a força de cada ponto de 0 a 255."""
    out = np.zeros((*strength.shape, 4), np.uint8)
    out[..., :3] = INK[:3]
    out[..., 3] = strength
    return out


def _on_floor(east, south):
    """A distância ao meio e o ângulo de cada pixel do piso, com o meio levado para o lado."""
    v, u = np.mgrid[0 : CELL[1], 0 : CELL[0]] + 0.5
    x, z = u - MIDDLE[0] - east, (v - MIDDLE[1] - south) / LEAN
    return np.hypot(x, z), np.degrees(np.arctan2(x, z))


def _hole_shadow():
    """A guarda é baixa: um fio de sombra do lado contrário ao da luz."""
    past = _on_floor(1.5, 1.5)[0] - OUTER
    return _shade(np.select([past < 1.5, past < 3.5, past < 6.0], [142, 80, 30], 0))


def _climb_shadow(body):
    """A sombra dos degraus no piso, mais fraca quanto mais altos, e a do corpo na parede."""
    r, angle = _on_floor(4.0, 3.0)
    step = CLIMB.step(CLIMB.turn(angle))
    under = np.select([step < 0, step < 4, step < 8], [0, 140, 106], 82)
    floor = np.select([r < OUTER + 1.5, r < OUTER + 5.5], [under, np.minimum(under, 50)], 0)
    wall = np.zeros_like(floor)
    for east, south, strength in ((6, 4, 50), (3, 2, 92)):
        wall[np.roll(body, (south, east), (0, 1))] = strength
    row = np.arange(CELL[1])[:, None]
    return _shade(np.where(row < WALL_FOOT, wall, floor))
