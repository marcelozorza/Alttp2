"""A ponte do rio e a escada do barranco, na pedra do calçamento da praça (paving.py).

O que se pisa é laje assentada no chão. As guardas, os pilares e os contrafortes são
modelos (sdf.py), vistos mais do alto que os outros objetos, porque correm para o fundo da
tela.
"""

import math

import numpy as np
from scipy import ndimage

from .. import palette, sdf
from ..ground import Rng, noise
from ..models.props import rock
from ..sdf import Material, Model, move
from . import layout as L
from . import paving
from .canvas import BLADES

T = L.T
LEFT, RIGHT = L.STAIR[0] * T, L.STAIR[1] * T
WIDE = RIGHT - LEFT
MIDDLE = (LEFT + RIGHT) // 2
PITCH = math.radians(55)
DOWN, UP = math.sin(PITCH), math.cos(PITCH)
RAMPS = ("stone_wall", "stone_floor", "grass")
# O sol, no alto à esquerda: o quanto a sombra anda para o lado e para baixo a cada pixel de
# altura (place.py).
SUN = (0.6, 0.45)

# A ponte: onde o piso começa e acaba, a altura dele acima da água nas pontas e quanto o
# meio sobe a mais, em unidades do modelo.
NORTH, SOUTH = L.BRIDGE_ROWS[0] * T - 10, L.BRIDGE_ROWS[1] * T + 10
LONG = SOUTH - NORTH
HIGH, RISE = 26, 17
# As fiadas de lajes e onde fica a emenda de cada uma. Sem emenda, a laje atravessa.
JOINTS = ((58,), (), (36,), (67,), (), (28, 71), (52,), ())
# Meia largura, altura e comprimento das pedras da guarda, e o quanto ela entra no piso.
GUARD, GUARD_HIGH, STONE, INSIDE = 7, 12, 21, 3
# Onde saem os contrafortes de cada lado, de 0 no norte a 1 no sul, e o quanto avançam na
# água. No leste o rio acaba antes: dali para o sul se anda da ponte para a relva, e a
# guarda caiu.
PIERS = {-1: (0.24, 0.51, 0.78), 1: (0.24, 0.51)}
STANDING = {-1: 1.0, 1: 0.68}
REACH = 17
# A pata gravada no alto dos pilares: "k" é o fundo do entalhe e "w", a beira que pega luz.
PAW = [
    "..kk.kk..",
    "..kk.kk..",
    "kk..w..kk",
    "kk.kkk.kk",
    ".wkkkkkw.",
    "..kkkkk..",
    "..kk.kk..",
    "..ww.ww..",
]


def _coursed(light=0.0, course=8.5, long=15.0, damp=0.0):
    """Pedra em fiadas, com a junta escura, e o limo de onde a água bate. damp é até que
    altura ele sobe."""

    def paint(local, model, part):
        row = np.floor(model[:, 1] / course)
        across = model[:, 0] + model[:, 2] + row * long * 0.5 + part * 3.7
        joint = (model[:, 1] % course < 1.5) | (across % long < 1.5)
        side = np.abs(local[:, 1]) < np.abs(local[:, 1]).max() - 1.4
        shift = np.where(joint & side, -0.17, 0.0)
        rough = np.sin(model[:, 0] * 0.9 + model[:, 2] * 0.7) + np.sin(model[:, 0] * 0.37 + 2)
        wet = model[:, 1] < damp + rough * 1.6
        return {"grass": wet & (rough > 0.4)}, np.where(wet, -0.16, shift).astype(np.float32)

    return Material("stone_wall", shift=light, paint=paint)


CAPS = [Material("stone_wall", shift=light) for light in (-0.02, -0.07, 0.03)]
LEDGE = Material("stone_wall", shift=-0.14)
GHOST = Material("stone_wall")


def _lift(s):
    """Quanto o piso da ponte sobe acima das pontas, de 0 no norte a 1 no sul."""
    return RISE * 4 * s * (1 - s)


def _place(row, high=0.0):
    """A profundidade, no modelo, do que tem altura high e aparece na linha row da tela."""
    return (row + high * UP) / DOWN


def _post(m, x, z, base, seed):
    """Pilar de ponta de guarda, com a pata gravada no chapéu."""
    turn = Rng(seed).uniform(-2, 2)
    tall = 21
    m.box((x, base + tall / 2, z), (8.8, tall / 2, 8.0), _coursed(-0.02), round=0.8)
    m.box((x, base + tall + 1.4, z), (11.0, 2.2, 10.4), CAPS[1], rot=(0, turn, 0), round=1.2)
    m.box((x, base + tall + 4.6, z), (8.6, 2.0, 8.0), CAPS[0], rot=(0, turn, 0), round=1.6)
    tones = palette.RAMPS["stone_wall"]
    m.stamp((x, base + tall + 6.6, z), PAW, {"k": tones[2], "w": tones[6]}, normal=(0, 1, 0))


def _pier(m, x, z, side, top):
    """Contraforte em cunha, que corta a correnteza, com o alto em degraus."""
    body, cap = REACH * 0.72, REACH * 0.79
    m.box((x, top / 2, z), (body, top / 2, body), _coursed(-0.02, damp=4.0), rot=(0, 45, 0), round=0.6)
    m.box((x, top + 1.4, z), (cap, 1.7, cap), CAPS[1], rot=(0, 45, 0), round=0.8)
    m.box((x - side * 2, top + 4.6, z), (cap * 0.66, 1.9, cap * 0.66), CAPS[0], rot=(0, 45, 0), round=0.9)


def _render(t, model, size, foot, top):
    """Carimba o modelo, com a origem no meio da largura e na linha top, e devolve onde."""
    image = sdf.render(model, size, foot, pitch=PITCH)
    return t.stamp(image, top - foot[1], MIDDLE - foot[0], RAMPS)


def bridge(t, earth):
    """A ponte, com a sombra dela na água. earth é o chão de antes do rio, que entra nas
    lajes pelas duas pontas. Devolve onde há pedra."""
    deck = _deck(t, earth)
    stone = _render(t, _bridge_guards(), (190, 260), (95, 50), NORTH)
    _shade_river(t, stone, deck)
    _shade_land(t, stone, (NORTH, SOUTH))
    _foam(t, stone)
    return stone | deck


def _deck(t, earth):
    pad = paving.PAD
    window = np.s_[NORTH - pad : SOUTH + pad, LEFT - pad : RIGHT + pad]
    view = t.part(window)
    before = earth[0][window], earth[1][window]
    shape = view.ramp.shape
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]] - pad
    inside = (x >= 0) & (x < WIDE) & (y >= 0) & (y < LONG)
    count = len(JOINTS)
    ends = np.array([k / count * LONG - _lift(k / count) * UP for k in range(count + 1)])
    bend = np.rint((noise(shape, (4, 7), 331) - 0.5) * 3)
    row = np.clip(np.searchsorted(ends, y + bend, side="right") - 1, 0, count - 1)
    labels = np.zeros(shape, int)
    for index, joints in enumerate(JOINTS):
        for number, joint in enumerate((-pad, *joints)):
            labels[(row == index) & (x + bend >= joint)] = index * 4 + number + 1
    labels[~inside] = 0
    view.ramp[inside], view.tone[inside] = before[0][inside], before[1][inside]
    view.alpha[inside] = 255
    # Longe das pontas, a junta é de pedra moída, e não de terra.
    along = (y + 0.5) / LONG + 0.1 * (noise(shape, (9, 9), 337) - 0.5)
    view.fill(inside & (np.abs(along - 0.5) < 0.42), "stone_floor", 2)
    # O meio, mais alto, pega mais luz.
    crown = np.where(np.abs(row - (count - 1) / 2) < 1.6, 4, 3)
    away = np.minimum(y, LONG - 1 - y)
    sides = np.minimum(x, WIDE - 1 - x)
    drift = noise(shape, (9, 6), 341) * 0.75 + noise(shape, (36, 30), 343) * 0.35
    cover = away < drift * 34 - 6 + 10 * np.exp(-sides / 12.0)
    cover |= (y > LONG * STANDING[1]) & (WIDE - 1 - x < drift * 14 - 2)
    cover &= inside
    paving.settle(view, before, labels, cover, "stone_floor", 347, crown)
    view.shade(inside & (x < 11), 1)
    view.shade(inside & (x < 6), 1)
    deck = np.zeros_like(t.hard)
    deck[window] = inside
    return deck


def _bridge_guards():
    m = Model()
    m.hole = 0.0
    m.ghosts = [GHOST]
    rng = Rng(353)
    ground = lambda s: _place(LONG * s, HIGH)
    slope = lambda s: -math.degrees(math.atan(RISE * 4 * (1 - 2 * s) / (LONG / DOWN)))
    for k in range(8):
        # O piso não aparece, mas tapa o que os contrafortes têm por baixo dele.
        s = (k + 0.5) / 8
        deck = HIGH + _lift(s)
        m.box((0, deck / 2, ground(s)), (WIDE / 2, deck / 2, LONG / DOWN / 16 + 1), GHOST)
    for side, end in STANDING.items():
        count = round(LONG * end / STONE)
        half = LONG * end / count / DOWN / 2 - 0.3
        x = side * (WIDE / 2 + GUARD - INSIDE)
        for k in range(count):
            s = (k + 0.5) / count * end
            deck, z, broken = HIGH + _lift(s), ground(s), end < 1 and k == count - 1
            m.box((x, deck + 1.5, z), (GUARD + 1.4, 3.0, half + 0.3), LEDGE, rot=(slope(s), 0, 0), round=0.8)
            high = GUARD_HIGH / 2 + rng.uniform(-0.5, 0.9) - 2.4 * broken
            size = (GUARD - 0.4 + rng.uniform(-0.4, 0.4), high, half - 3.4 * broken)
            turn = (slope(s) + 9 * broken, rng.uniform(-1.6, 1.6) + 7 * broken, 0)
            m.box((x + rng.uniform(-0.5, 0.5), deck + high, z - 2.4 * broken), size, CAPS[rng.randint(3)], rot=turn, round=3.6)
    # O que caiu da guarda, na relva.
    m.box((WIDE / 2 + 13, HIGH + 3.4, ground(0.76)), (5.6, 4.4, 9.0), CAPS[0], rot=(14, 38, 6), round=2.8)
    for right, s, size in ((3, 0.80, 4.0), (21, 0.83, 3.2)):
        rock(m, (WIDE / 2 + right, HIGH, ground(s)), size, CAPS[2], 8)
    for side, spots in PIERS.items():
        x = side * (WIDE / 2 + GUARD - INSIDE)
        for s in spots:
            _pier(m, x + side * (GUARD - 3), ground(s), side, HIGH + _lift(s) - 8)
        for s, seed in ((0.0, 1), (1.0, 2)):
            _post(m, x, ground(s), HIGH, seed + side + 1)
    return m


def _shade_river(t, stone, deck):
    """A sombra da ponte na água, mais larga no meio, que é mais alto."""
    y = np.arange(t.hard.shape[0])[:, None]
    along = np.clip((y - NORTH) / LONG, 0, 1)
    whole = stone | deck
    shadow = _cast(np.where(whole, 22 + 18 * 4 * along * (1 - along), 0)) | move(whole, 0, -3)
    river = shadow & ~whole & (t.alpha < 128)
    t.alpha[river] = (t.alpha[river] - 1) // 4 * 4 + 4


def _cast(high):
    """Onde cai a sombra do que tem high pixels de altura em cada ponto."""
    shadow = np.zeros(high.shape, bool)
    for up in range(1, int(high.max()) + 1):
        shadow |= move(high >= up, round(up * SUN[1]), round(up * SUN[0]))
    return shadow


def _shade_land(t, stone, rows):
    """A sombra dos pilares na terra e na relva. rows são as linhas do pé deles."""
    posts = np.zeros_like(stone)
    for row in rows:
        posts[row - 26 : row + 10] = stone[row - 26 : row + 10]
    t.shade(_cast(posts * 15) & ~stone & (t.alpha == 255) & ~t.hard, 1)


def _foam(t, stone):
    """A espuma em volta dos contrafortes: mais larga onde a água bate, e em riscos que se
    soltam do lado para onde ela corre."""
    x = np.arange(t.hard.shape[1])[None, :]
    y = np.arange(t.hard.shape[0])[:, None]
    edge = WIDE / 2 + 2 * GUARD - INSIDE + 1
    river = (t.alpha < 128) & ~stone
    foot = np.zeros_like(stone)
    for side, spots in PIERS.items():
        for s in spots:
            down = y - (NORTH + LONG * s + HIGH * UP)
            foot |= ((x + 0.5 - MIDDLE) * side > edge) & (np.abs(down - 7) < 10)
    away = ndimage.distance_transform_edt(~(foot & stone & move(river, -1)))
    away -= 3.4 * noise(foot.shape, (foot.shape[0] // 6, foot.shape[1] // 6), 359)
    # A correnteza vai para o leste: do lado de lá sobram riscos.
    past = x - MIDDLE - WIDE // 2 - GUARD
    trail = np.zeros_like(foot)
    for s in PIERS[1]:
        down = y - (NORTH + LONG * s + HIGH * UP + 2)
        thread = noise(foot.shape, (foot.shape[0] // 2, foot.shape[1] // 14), 367)
        trail |= (past > 12) & (past < 58) & (np.abs(down) < 7) & (thread > 0.52 + past / 260)
    code = t.alpha.astype(int)
    dark = (code - 1) % 4
    code = np.where((away < 3.6) | trail, np.minimum(code, 5 + dark), code)
    code = np.where(away < 1.2, 1 + np.minimum(dark, 1), code)
    t.alpha[river] = code[river]


# A escada: onde começa e acaba, a altura de um degrau e quanto dela é piso.
TOP, BOTTOM = L.CLIFF_ROW * T - 8, (L.CLIFF_ROW + 2) * T + 8
STEP, TREAD = 16, 10


def stairs(t):
    """A escada do barranco: piso claro e espelho escuro, como as das dungeons
    (tools/pixel/stairs.py), com a beira dos degraus gasta no meio, onde se pisa."""
    y, x = np.mgrid[0 : BOTTOM - TOP, 0:WIDE]
    count = (BOTTOM - TOP) // STEP
    rng = Rng(211)
    row, deep = np.minimum(y // STEP, count - 1), y % STEP
    fall = row / (count - 1)
    # Por coluna de cada degrau: onde o piso acaba, com a parte gasta e as lascas.
    nose = np.full((count, WIDE), TREAD)
    slab, seam = np.zeros((count, WIDE), int), np.zeros((count, WIDE), bool)
    riser_seam = np.zeros((count, WIDE), bool)
    for step in range(count):
        worn = np.abs(np.arange(WIDE) - WIDE / 2 + rng.uniform(-6, 6))
        nose[step] += (worn < rng.uniform(16, 26)).astype(int)
        for _ in range(rng.randint(2, 5)):
            at, wide = rng.randint(4, WIDE - 10), rng.randint(3, 9)
            nose[step, at : at + wide] -= rng.randint(1, 3)
        joints = np.sort(rng.choice(np.arange(18, WIDE - 16, 6), 1 + step % 2, replace=False))
        slab[step] = np.searchsorted(joints, np.arange(WIDE), side="right")
        seam[step, joints] = True
        riser_seam[step, (joints + 23) % (WIDE - 8) + 4] = True
    nose, seam, riser_seam = nose[row, x], seam[row, x], riser_seam[row, x]
    tint = rng.randint(0, 2, count * 3)[row * 3 + slab[row, x]]
    stain = noise(y.shape, (y.shape[0] // 9, WIDE // 8), 223) + 0.3 * noise(y.shape, (y.shape[0] // 3, WIDE // 3), 227)
    grit = rng.rand(*y.shape)
    tread = 5 - tint * (fall > 0.2) - (stain < 0.40) + (grit > 0.985) - (grit < 0.015)
    tread = np.select([deep == 0, deep == 1, seam], [2, 3, 2], tread)
    tread = np.where(deep == nose - 1, np.where(stain > 0.36, 6, 5), tread)
    riser = np.where(stain < 0.5, 1, 2)
    riser = np.where(riser_seam, 0, riser)
    riser = np.select([deep == nose, deep == STEP - 1], [0, 1], riser)
    walked = deep < nose
    tone = np.where(walked, tread, riser)
    tone = tone - ((x < 11) & (x + deep // 2 < 13)) - ((x < 6) & walked)
    area = np.s_[TOP:BOTTOM, LEFT:RIGHT]
    view = t.part(area)
    view.fill(np.ones_like(walked), "stone_floor", np.clip(tone, 0, 6))
    view.alpha[:] = 255
    view.hard[:] = True
    _weeds(view, x, y, deep, nose)
    stone = _render(t, _stair_guards(), (150, 220), (75, 50), TOP)
    _shade_land(t, stone, (TOP, BOTTOM))


def _weeds(view, x, y, deep, nose):
    """A terra que passa por cima do primeiro degrau e se junta ao pé do último, e o mato que
    nasce nos cantos."""
    rough = noise(y.shape, (y.shape[0] // 7, WIDE // 7), 233) * 7 + 3 * np.exp(-np.minimum(x, WIDE - 1 - x) / 9.0)
    above, below = y < rough - 1, len(y) - 1 - y < rough - 2.4
    earth = above | below
    view.fill(earth, "dirt", np.where(noise(y.shape, (y.shape[0] // 3, WIDE // 9), 239) > 0.5, 4, 3))
    view.shade(earth & ~move(earth, -1) & above, 1)
    view.shade(~earth & move(earth, 1))
    view.hard[earth] = False
    rng = Rng(241)
    corner = (deep == nose - 3) & (np.minimum(x, WIDE - 1 - x) > 3) & ~earth
    ys, xs = np.nonzero(corner & ((np.minimum(x, WIDE - 1 - x) < 16) | (rng.rand(*y.shape) > 0.985)))
    for k in rng.randint(0, len(ys), 15):
        view.dot(ys[k], xs[k], BLADES[rng.randint(len(BLADES))], {"a": ("grass", 4 + rng.randint(0, 2)), "b": ("grass", 2)})


# Quanto a escada desce, em unidades do modelo.
FALL = 66


def _stair_guards():
    m = Model()
    m.hole = 0.0
    rng = Rng(229)
    long = BOTTOM - TOP
    count = 5
    for side in (-1, 1):
        x = side * (WIDE / 2 + GUARD - INSIDE)
        for k in range(count):
            s = (k + 0.5) / count
            base = FALL * (1 - (k + 1) / count)
            top = base + FALL / count + 9
            z = _place(long * s, FALL * (1 - s))
            half = (long / count - FALL / count * UP) / DOWN / 2
            m.box((x + rng.uniform(-0.5, 0.5), top / 2, z), (GUARD + 0.6, top / 2, half), _coursed(-0.06), round=0.8)
            m.box((x + rng.uniform(-0.5, 0.5), top - 2, z), (GUARD + rng.uniform(0, 0.8), 3, half + 0.8), CAPS[rng.randint(3)], round=1.6)
        _post(m, x, _place(0, FALL), FALL, 5 + side)
        _post(m, x, _place(long), 0, 9 + side)
    return m
