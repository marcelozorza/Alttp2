"""O que os gatos da caverna de gelo e os do canil deixaram pelas paredes: o barco preso na
neve, o acampamento, o arranhador, a roda de correr. Peças grandes, como as de furniture.py, e
o pouco que ficou pelo chão da caverna, meio coberto de neve.
t, de 0 a 1, é o ponto do laço das que se mexem."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .furnishings import blaze
from .furniture import COAL, HOLLOW, aged
from .props import BONE, DARK_IRON, DARK_WOOD, GOLD, IRON, ROPE, SNOW, STEEL, bone, grain, rock


def _path(m, points, r0, r1, material, blend=0.0):
    """Um cano que passa pelos pontos e afina de r0 a r1."""
    count = len(points) - 1
    for i, (a, b) in enumerate(zip(points, points[1:])):
        m.limb(a, b, r0 + (r1 - r0) * i / count, r0 + (r1 - r0) * (i + 1) / count, material, blend=blend)


def _curve(a, b, c, steps):
    """Pontos da curva que sai de a, puxa para b e chega em c."""
    a, b, c = (np.array(p, float) for p in (a, b, c))
    return [tuple((1 - u) ** 2 * a + 2 * u * (1 - u) * b + u * u * c) for u in np.linspace(0, 1, steps + 1)]


# ---------------------------------------------------------------- gelo


def _carved_cat(m, at, turn, size=1.0):
    """Cabeça de gata entalhada em madeira, de olhos pintados."""
    wood = Material("wood", shift=0.10)
    with m.push(at, (0, turn, 0), size):
        m.ball((0, 0, 0), (8.4, 6.8, 7.0), wood, blend=2)
        m.ball((0, -2.8, 6.0), (4.8, 3.2, 3.4), wood, blend=2)
        m.ball((0, -1.0, 9.4), (1.8, 1.2, 0.9), HOLLOW)
        for side in (-1, 1):
            m.limb((side * 5.0, 3.4, -0.6), (side * 7.0, 11.6, -1.4), 3.6, 0.8, wood, blend=1)
            m.stamp((side * 4.2, 1.6, 6.4), ["kkk", "kgk"], {"k": palette.RAMPS["wood"][0], "g": palette.RAMPS["gold"][4]}, (side * 0.4, 0, 1), depth=7)


def longship():
    """O barco dos gatos, preso na neve: a proa de cabeça de gata, os escudos na borda e a
    vela que o vento rasgou."""
    m = Model()
    m.hole = 0.0
    # O costado de tábuas que se cobrem, da quilha à borda. Do outro lado só se vê o de dentro.
    for i in range(6):
        plank = grain("wood", -0.10 + 0.06 * (i % 2), axis=0)
        bow, mid = (-20.0 - 2.2 * i, 2.0 + 6.2 * i, 0), (-10.0, -6.0 + 6.4 * i, 11.0 + 0.8 * i)
        _path(m, _curve(bow, mid, (33.0, -9.0 + 6.2 * i, 8.0 + 1.0 * i), 7), 3.4, 3.8, plank)
    for i in range(3):
        _path(m, _curve((-30.0, 31.0 - 4.0 * i, 0), (-10.0, 25.0 - 4.0 * i, -13.0), (33.0, 22.6 - 4.0 * i, -11.0), 6), 2.6, 2.6, grain("wood", -0.22, axis=0))
    m.box((6.0, 13.0, 0), (26.0, 1.2, 11.0), grain("wood", -0.16, axis=0))
    rail = Material("red", shift=-0.08)
    for y, z in ((28.0, 16.0), (30.0, -14.0)):
        _path(m, _curve((-31.4, 35.0, 0), (-11.0, y, z), (33.0, y - 2.2, z * 0.86), 7), 2.4, 2.4, rail)
    m.box((-2.0, 24.0, 0), (3.0, 1.2, 12.0), grain("wood", 0.04, axis=2), round=0.5)
    # A roda de proa sobe em curva até a cabeça.
    stem = Material("wood", shift=0.02)
    _path(m, [(-17.0, -2.0, 0), (-24.0, 10.0, 0), (-30.0, 24.0, 0), (-33.0, 37.0, 0), (-31.4, 47.4, 0), (-28.0, 54.0, 0)], 4.0, 4.6, stem, blend=1)
    for y in (40.6, 45.6):
        m.ring((-32.4 + (y - 40.6) * 0.2, y, 0), 4.8, 1.4, GOLD, rot=(0, 0, -6))
    _carved_cat(m, (-27.0, 59.4, 1.0), -34)
    # O mastro e a vela, em panos listrados de comprimentos diferentes.
    m.limb((11.0, 12.0, -2), (11.0, 69.0, -2), 2.0, 1.7, grain("wood", 0.02))
    m.ball((11.0, 69.6, -2), 2.2, GOLD)
    m.limb((-9.0, 67.4, -1), (33.0, 60.0, -1), 1.8, 1.6, grain("wood", 0.06, axis=0))
    for i, long in enumerate((20.0, 27.0, 24.0, 30.0, 23.0, 13.0)):
        x = -6.0 + i * 7.0
        top = 66.6 - (x + 9.0) * 0.176
        red = i % 2 == 0
        cloth = Material("red" if red else "bone", shift=-0.04 if red else 0.02, contrast=0.8)
        m.box((x, top - long / 2, 1.0 + math.sin(i * 1.3) * 1.4), (3.7, long / 2, 0.9), cloth, rot=(0, 0, math.sin(i * 2.1) * 2), round=0.5)
    # Os escudos na borda.
    for x, y, z, one, two in ((-12.0, 26.4, 16.0, "teal", "bone"), (4.6, 24.4, 18.0, "gold", "red"), (20.6, 23.0, 18.6, "bone", "blue")):

        def quarters(local, _model, _part, two=two):
            return {two: (local[:, 0] > 0) != (local[:, 2] > 0)}, np.zeros(len(local), np.float32)

        with m.push((x, y, z), (78, 0, 0)):
            m.cylinder((0, 0, 0), 8.4, 1.2, IRON, round=0.6)
            m.cylinder((0, 0.8, 0), 7.2, 1.0, Material(one, paint=quarters), round=0.4)
            m.ball((0, 2.0, 0), (2.4, 1.6, 2.4), STEEL)
    # A neve que o prendeu cobre a popa.
    for x, y, z, wide, high, deep in ((-22, 0, 9, 14, 6.0, 7), (-6, 0, 16, 16, 5.0, 7), (13, 0, 17.6, 17, 6.4, 7), (28, 3, 12, 9.6, 14.0, 9), (30.6, 12, 2, 7.6, 17.0, 13)):
        m.ball((x, y, z), (wide, high, deep), SNOW, blend=3)
    m.ball((-31.0, 37.4, 1.0), (4.8, 1.8, 3.8), SNOW)
    m.ball((-2.0, 25.6, 2.0), (3.6, 1.2, 8.0), SNOW)
    return m


def camp_fire(t=0.0):
    """Fogueira do acampamento, com a chaleira no tripé e dois peixes assando no espeto."""
    m = Model()
    stone = aged("slate", 0.02, seed=1.4)
    for i in range(9):
        a = math.tau * i / 9 + 0.3
        rock(m, (math.cos(a) * 16.0, 0, 2 + math.sin(a) * 11.0), 4.6, stone, 90 + i)
    bark = grain("brown", -0.04)
    m.limb((-11.0, 3.0, 6), (9.0, 6.0, -2), 3.0, 2.8, bark)
    m.limb((11.0, 3.0, 6), (-9.0, 6.0, -2), 3.0, 2.8, bark)
    m.box((0, 3.0, 2), (10.0, 1.2, 6.0), Material("fire", glow=0.42), round=0.6)
    blaze(m, (0, 5.0, 1.0), 10.0, 23.0, t)
    # O tripé, a corrente e a chaleira, que balança.
    pole = grain("wood", 0.02)
    for a, b in (((-23.0, 0, 6), (3.4, 69.6, -3)), ((23.0, 0, 6), (-3.4, 69.6, -1)), ((3.0, 0, -14), (0.4, 68.8, 0))):
        m.limb(a, b, 2.1, 1.7, pole)
    m.ring((0, 63.0, -1.6), 3.4, 1.7, ROPE)
    with m.push((0, 61.4, 4.0), (0, 0, math.sin(math.tau * t) * 2.4)):
        m.limb((0, 2.0, -3.0), (0, -7.0, 0), 0.8, 0.8, IRON)
        _path(m, [(-9.0, -23.0, 0), (-8.0, -14.0, 0), (-3.4, -8.4, 0), (3.4, -8.4, 0), (8.0, -14.0, 0), (9.0, -23.0, 0)], 1.0, 1.0, IRON)
        m.ball((0, -27.0, 0), (10.4, 8.4, 9.4), DARK_IRON)
        m.cylinder((0, -20.2, 0), 6.8, 1.2, IRON, round=0.6)
        m.ball((0, -17.8, 0), 1.9, GOLD)
        m.limb((8.0, -27.0, 1), (15.0, -19.6, 2), 2.6, 1.6, DARK_IRON, blend=1)
    # Os peixes no espeto, um de cada lado.
    for side, ramp in ((-1, "orange"), (1, "teal")):
        char = Material(ramp, shift=-0.02, gloss=0.3, paint=lambda p, _m, _i: ({}, np.where(np.abs(p[:, 1] % 5.0 - 2.5) < 0.6, -0.24, 0.0).astype(np.float32)))
        with m.push((side * 35.0, 0, 11.0), (0, 0, side * 16)):
            m.limb((0, 0, 0), (0, 37.0, 0), 1.0, 0.9, grain("wood", 0.14))
            m.ball((0, 24.4, 0.6), (4.8, 9.0, 3.0), char)
            for lean in (-1, 1):
                m.limb((0, 16.0, 0.6), (lean * 4.2, 11.4, 0.6), 1.8, 0.9, char)
            m.stamp((0.6 * side, 30.0, 3.4), ["wk"], {"w": "#ffffff", "k": palette.INK}, depth=6)
    m.ball((-27.0, 0, 13), (11.0, 3.4, 5.0), SNOW)
    m.ball((29.0, 0, 13), (9.0, 3.0, 5.0), SNOW)
    return m


def snow_seal():
    """Foca de neve de cachecol, com a bola do cachorro no focinho."""
    m = Model()
    m.push((1.0, 0, 0))
    m.ball((0, 0.4, 3), (28.0, 4.4, 14.0), SNOW)
    m.ball((4.0, 12.0, 0), (17.0, 12.4, 12.0), SNOW, blend=4)
    _path(m, [(14.0, 9.0, -1), (22.0, 9.0, -2), (25.0, 14.0, -2)], 8.0, 3.4, SNOW, blend=4)
    # A cauda levanta em duas pás.
    for side in (-1, 1):
        m.limb((25.0, 14.0, -2), (26.0 + side * 4.4, 23.0, -2 + side * 2), 3.0, 2.2, SNOW, blend=1.5)
    _path(m, [(-3.0, 15.0, 1), (-7.0, 27.0, 1), (-6.4, 38.0, 1), (-7.0, 45.0, 1)], 12.0, 8.4, SNOW, blend=4)
    # A cabeça de lado, de focinho para o alto.
    m.ball((-8.4, 48.0, 1.4), (9.0, 8.8, 8.8), SNOW, blend=3)
    m.limb((-11.0, 51.0, 2.0), (-18.0, 56.4, 3.0), 6.4, 4.0, SNOW, blend=3)
    m.ball((-21.0, 58.6, 3.8), (2.3, 2.1, 2.3), COAL)
    for x, y, z in ((-10.4, 51.6, 10.0), (-16.6, 55.0, -3.0)):
        m.ball((x, y, z), (1.9, 2.3, 1.7), COAL)
    _path(m, [(-19.6, 53.8, 5.0), (-16.4, 50.6, 7.4), (-13.6, 49.6, 9.0)], 0.7, 0.6, Material("ice_wall", shift=-0.10))
    for x, y in ((-18.4, 56.2), (-16.6, 54.2), (-15.4, 56.6)):
        m.ball((x, y, 6.6), 0.7, Material("ice_wall", shift=0.0))

    def stripe(local, _model, _part):
        band = np.abs(local[:, 1] + local[:, 0] * 0.5) < 2.0
        return {"bone": band}, np.where(band, 0.06, 0.0).astype(np.float32)

    m.ball((-22.0, 66.6, 3.4), 7.6, Material("red", gloss=0.5, shift=0.02, paint=stripe))
    scarf = Material("teal", shift=0.02)
    m.ring((-6.6, 37.6, 1.0), 9.6, 2.8, scarf, rot=(8, 0, 4))
    m.limb((1.0, 37.0, 9.6), (5.0, 24.0, 13.0), 3.0, 2.7, scarf)
    m.box((5.3, 22.6, 13.2), (3.0, 1.0, 1.6), Material("gold", shift=0.1), round=0.4)
    # As nadadeiras abertas no chão.
    m.limb((-12.0, 21.0, 6), (-22.0, 3.6, 10), 4.6, 3.0, SNOW, blend=2)
    m.limb((4.0, 20.0, 9), (10.0, 3.6, 15), 4.6, 3.2, SNOW, blend=2)
    m.pop()
    return m


def wood_shed():
    """Lenheiro: a lenha empilhada debaixo do telhado de neve, e o machado no cepo."""
    m = Model()
    m.box((-6.0, 26.0, -8), (25.0, 26.0, 1.4), Material("wood", shift=-0.30))
    for x in (-31.0, 19.0):
        m.box((x, 25.0, 5), (2.2, 25.0, 2.4), grain("wood", -0.08), round=0.7)
    m.box((-6.0, 2.4, 0), (25.0, 1.8, 8.0), grain("wood", -0.06, axis=0), round=0.6)
    draw = np.random.default_rng(11)

    def rings(local, _model, _part):
        return {}, np.where(np.abs(np.hypot(local[:, 0], local[:, 2]) % 2.6 - 1.3) < 0.4, -0.12, 0.0).astype(np.float32)

    cut = [Material("tan", shift=shift, paint=rings) for shift in (-0.04, 0.06, 0.14)]
    for row, sizes in enumerate(((6.4, 4.4, 5.4, 6.2), (4.6, 6.0, 4.4, 5.0, 4.0), (5.8, 4.2, 6.4, 5.0), (4.0, 4.8, 3.8, 5.6, 4.0))):
        x = -6.0 - sum(sizes) + draw.uniform(-0.6, 0.6)
        for r in sizes:
            with m.push((x + r, 9.6 + row * 9.6 + draw.uniform(-1, 1), draw.uniform(-1, 1)), (90, 0, 0)):
                m.cylinder((0, 0, 0), r, 6.0, grain("brown", 0.0), round=0.7)
                m.cylinder((0, 6.0, 0), r - 1.1, 0.8, cut[int(draw.integers(3))], round=0.2)
            x += 2 * r
    # O telhado cai para a frente, debaixo da neve, que passa da beira.
    with m.push((-6.0, 55.0, 4.0), (14, 0, 0)):
        m.box((0, 0, 0), (30.6, 1.8, 10.0), grain("wood", 0.02, axis=2), round=0.6)
        m.box((0, 3.4, -1.0), (29.0, 2.4, 8.6), SNOW, round=2.2)
        for x, z, wide, high in ((-19, 6, 11, 3.8), (-1, 8, 12, 4.8), (18, 6, 11, 4.0), (-15, -6, 13, 11.4), (4, -7, 10, 7.4), (19, -5, 9, 9.4)):
            m.ball((x, 3.4, z), (wide, high, 5.0), SNOW, blend=2)
    for x, long in ((-31.0, 6.0), (-24.0, 9.4), (-9.0, 5.4), (3.0, 7.8), (15.0, 5.0)):
        m.limb((x, 50.0, 14.0), (x, 50.0 - long, 14.2), 1.5, 0.4, Material("frost", shift=0.10, gloss=0.6))
    # O cepo e o machado.
    with m.push((28.0, 0, 12.0)):
        m.cylinder((0, 5.6, 0), 8.6, 5.6, grain("brown", 0.04), round=0.8)
        m.cylinder((0, 11.4, 0), 7.4, 0.6, cut[1], round=0.2)
        m.limb((-1.6, 14.4, 0), (6.4, 36.0, 1.0), 1.6, 1.4, grain("wood", 0.12))
        with m.push((-1.4, 15.0, 0), (0, 0, -20)):
            m.box((-2.0, 0, 0), (4.4, 3.4, 1.4), STEEL, round=0.6)
    m.ball((-20.0, 0, 11), (15.0, 3.0, 5.0), SNOW)
    m.ball((10.0, 0, 12), (8.0, 2.2, 4.0), SNOW)
    return m


def mitten_line(wind=None):
    """Varal de inverno: duas luvas de pata, a meia listrada e o gorro. wind, de 0 a 1, faz
    cada peça balançar."""
    m = Model()
    drop = lambda x: 30.0 - 4.4 * (1 - (x / 25.0) ** 2)
    spots = [-25.0 + 5.0 * i for i in range(11)]
    _path(m, [(x, drop(x), 0) for x in spots], 0.8, 0.8, ROPE)
    for x in (-25.0, 25.0):
        m.ball((x, 30.0, 0.4), 1.7, IRON)

    def swing(x, order):
        blown = 0.0 if wind is None else math.sin(math.tau * (wind + 0.19 * order)) * 5.0
        return m.push((x, drop(x), 0.6), (0, 0, blown))

    wool = lambda ramp, shift=0.0: Material(ramp, shift=shift, paint=_knit)
    for order, (x, way) in enumerate(((-17.0, -1), (-6.0, 1))):
        with swing(x, order):
            m.box((0, -3.4, 0), (3.7, 1.9, 2.2), Material("bone", shift=0.10), round=1.0)
            m.box((0, -10.4, 0), (4.3, 6.4, 2.6), wool("red", 0.02), round=3.4)
            m.limb((way * 3.0, -8.0, 0.4), (way * 7.0, -11.4, 0.6), 1.9, 1.8, wool("red", 0.0))
            # A almofada da pata, de cabeça para baixo como a luva.
            m.ball((0, -10.0, 2.6), (2.0, 1.4, 0.8), Material("pink", shift=0.10))
            for lean in (-1, 0, 1):
                m.ball((lean * 2.2, -12.8 - (0.9 if lean == 0 else 0), 2.4), (0.8, 0.9, 0.7), Material("pink", shift=0.10))
            m.box((0, -0.4, 0.4), (0.9, 1.6, 1.4), Material("wood", shift=0.14), round=0.3)
    with swing(7.0, 2):

        def stripes(local, _model, _part):
            band = (local[:, 1] + 100) % 4.4 < 2.0
            return {"bone": band}, np.where(band, 0.06, 0.0).astype(np.float32)

        sock = Material("teal", shift=0.0, paint=stripes)
        m.limb((0, -2.6, 0), (0.4, -13.0, 0), 3.2, 3.2, sock, blend=1)
        m.limb((0.4, -14.0, 0), (5.2, -16.4, 0.4), 3.3, 2.8, Material("teal", shift=-0.06), blend=1)
        m.box((0, -0.4, 0.4), (0.9, 1.6, 1.4), Material("wood", shift=0.14), round=0.3)
    with swing(18.6, 3):
        # O gorro tem dois furos de orelha, e dorme pendurado pelo pompom.
        m.ball((0, -10.6, 0), (6.2, 7.4, 3.0), wool("purple", 0.04), blend=1)
        m.box((0, -15.4, 0.4), (6.8, 2.0, 3.0), Material("bone", shift=0.08), round=1.2)
        m.ball((0, -3.0, 0.6), (3.0, 2.8, 2.4), Material("bone", shift=0.14, contrast=0.8))
        m.box((0, -0.2, 0.4), (0.9, 1.4, 1.4), Material("wood", shift=0.14), round=0.3)
    return m


def _knit(local, _model, _part):
    """Ponto de tricô."""
    x, y = local[:, 0], local[:, 1]
    return {}, np.where((x * 1.1 + np.abs((y + 60) % 3.0 - 1.5) * 0.9 + 60) % 2.4 < 0.8, -0.12, 0.02).astype(np.float32)


def lost_mitten():
    """Uma luva que alguém perdeu, deitada no chão com o punho para o fundo."""
    m = Model()
    wool = Material("wine", shift=0.10, paint=_knit)
    with m.push((0, 1.6, 0), (0, 24, 0)):
        m.box((0, 0, 3.0), (5.0, 2.0, 6.6), wool, round=2.0)
        m.limb((4.0, 0.2, 4.0), (8.6, 0, 0.6), 2.3, 2.0, wool)
        m.box((0, 0.2, -6.4), (4.6, 2.3, 2.4), Material("bone", shift=0.02), round=1.2)
    return m


# A neve que assentou em cima das coisas pequenas e as pedras de cada grupo: onde fica, o
# tamanho e o giro.
CAPPED = Material("ice_floor", shift=0.20, contrast=0.7)
STONES = (
    (((-9, -1), 7.4, 14), ((5.5, -4), 5.6, 200), ((14.5, 3), 4.2, 100), ((3.5, 6), 2.8, 40)),
    (((7.5, -2), 6.6, 310), ((-6, 1.5), 4.8, 60), ((-14, 5), 2.6, 170)),
)


def capped_stones(group):
    """Pedras com um gorro de neve em cima."""
    m = Model()
    stone = Material("ice_wall", shift=-0.02)
    for (x, z), size, turn in STONES[group]:
        m.stone((x, size * 0.42, z), (size * 1.12, size * 0.92, size), stone, (12, turn, -8), size * 0.42)
        m.ball((x - size * 0.16, size * 1.18, z - size * 0.1), (size * 0.80, size * 0.30, size * 0.74), CAPPED, blend=2)
    return m


# Os galhos secos: a haste, os ramos que saem dela e a neve deitada por cima.
BRANCHES = (
    (
        ((-19, 2.0, 4), (-9, 3.4, 2), (2, 3.0, 0), (12, 4.6, -3), (20, 6.4, -6)),
        (((-7, 3.4, 2), (-1, 9.5, -4), (4, 11.5, -5)), ((5, 3.2, 0), (13, 2.4, 7), (14, 2.4, 7.6))),
        (((-16, 4.2, 3.4), (-8, 5.4, 1.4), 1.7), ((0, 5.0, -0.6), (8, 5.8, -2.4), 1.5), ((-4, 8.0, -1.6), (-1, 10.6, -3.8), 1.0)),
    ),
    (
        ((18, 2.0, 5), (9, 3.2, 1), (0, 3.0, 0), (-9, 4.0, 2), (-17, 5.0, -1)),
        (((1, 3.2, 0), (-6, 7.0, -6), (-9, 10.0, -8)), ((9, 3.2, 1), (3, 2.4, 7), (0, 2.2, 8.4))),
        (((15, 4.0, 3.6), (8, 5.2, 0.8), 1.6), ((-2, 5.0, 0.4), (-9, 5.8, 1.4), 1.4)),
    ),
)


def dry_branch(kind):
    """Galho seco caído, com a neve que assentou em cima."""
    m = Model()
    bark = Material("brown", shift=0.02)
    stem, twigs, snow = BRANCHES[kind]
    _path(m, stem, 2.3, 0.8, bark, blend=1)
    for twig in twigs:
        _path(m, twig, 1.3, 0.4, bark)
    for a, b, r in snow:
        m.limb(a, b, r, r * 0.7, CAPPED)
    return m


def snowshoes():
    """O par de raquetes de neve, pendurado pela ponta. Pela trama se vê a parede."""
    m = Model()

    def netting(local, _model, _part):
        a, b = local[:, 0] + local[:, 1] + 9.6, local[:, 0] - local[:, 1] - 9.6
        cord = ((a + 60) % 4.0 < 1.0) | ((b + 60) % 4.0 < 1.0)
        return {"ice_wall": ~cord}, np.where(cord, 0.20, -0.18).astype(np.float32)

    for side in (-1, 1):
        rim = Material("wood", shift=-0.06)
        with m.push((side * 9.4, 32.0, 0), (0, 0, side * 5)):
            m.box((0, -9.6, 0), (5.4, 8.6, 0.4), Material("tan", contrast=0.4, paint=netting), round=0.2)
            turns = [math.tau * i / 16 for i in range(17)]
            _path(m, [(math.sin(a) * 6.4, -9.6 + math.cos(a) * 9.4, 0) for a in turns], 1.5, 1.5, rim)
            m.limb((0, -18.8, 0), (0, -28.6, 0), 1.8, 1.0, rim)
            m.limb((-5.6, -9.6, 0.5), (5.6, -9.6, 0.5), 1.2, 1.2, rim)
            m.box((0, -9.6, 1.4), (1.8, 2.8, 0.8), Material("red", shift=0.02), round=0.6)
        m.ball((side * 9.4, 32.0, 1.4), 1.5, IRON)
    return m


def trophy_fish():
    """O maior peixe do lago, na placa de madeira. Ele não parece convencido."""
    m = Model()
    m.ball((0, 17.0, -2), (25.0, 14.4, 2.0), grain("wood", -0.10, axis=0))
    m.ball((0, 17.0, -1), (22.4, 12.0, 1.9), grain("wood", 0.06, axis=0))
    scale = Material("teal", gloss=0.5, shift=0.02, paint=_scales)
    m.ball((-2.0, 17.4, 2.0), (15.0, 7.6, 4.6), scale)
    m.ball((-2.0, 14.0, 2.4), (13.6, 4.6, 4.0), Material("bone", shift=0.06, gloss=0.3), blend=1.4)
    for rise in (-1, 1):
        m.limb((11.0, 17.4, 1.6), (18.6, 17.4 + rise * 6.6, 1.6), 2.6, 1.8, Material("teal", shift=-0.06), blend=1.4)
    for x, tall in ((-7.0, 25.4), (-2.6, 27.0), (2.4, 26.0)):
        m.limb((x, 22.0, 1.6), (x + 3.0, tall, 1.6), 2.0, 1.1, Material("teal", shift=-0.06), blend=1.4)
    m.limb((-1.0, 15.0, 6.4), (3.0, 11.4, 6.6), 1.9, 1.1, Material("teal", shift=0.10), blend=0.6)
    m.stamp((-11.0, 19.6, 5.4), [".ww.", "wwkw", "wwkw", ".ww."], {"w": "#ffffff", "k": palette.INK}, (-0.3, 0, 1), depth=8)
    m.stamp((-14.4, 14.4, 4.6), ["kk.", "..k"], {"k": palette.RAMPS["teal"][0]}, (-0.4, 0, 1), depth=8)
    m.box((0, 5.6, 0.8), (6.4, 2.0, 1.0), GOLD, round=0.5)
    return m


def _scales(local, _model, _part):
    x, y = local[:, 0], local[:, 1]
    row = np.floor((y + 60) / 2.6)
    arc = np.hypot((x + (row % 2) * 1.8 + 90) % 3.6 - 1.8, ((y + 60) % 2.6) * 0.9 - 0.6)
    return {}, np.where((arc > 1.5) & (x > -8.0), -0.16, 0.0).astype(np.float32)


# --------------------------------------------------------------- canil

PLUSH = Material("purple", shift=-0.04)
PLUSH_TOP = Material("purple", shift=0.16)


def _sisal(local, _model, _part):
    """Corda enrolada no poste."""
    return {}, np.where((local[:, 1] + 100) % 2.6 < 0.9, -0.20, 0.02).astype(np.float32)


def hydrant():
    """O hidrante antigo num degrau de pedra: é o monumento que os cães respeitam."""
    m = Model()
    stone = aged("clay", 0.10, seed=1.9)
    m.box((0, 3.4, 0), (19.0, 3.4, 13.0), stone, round=0.9)
    m.box((0, 8.0, 0), (15.6, 1.8, 10.6), aged("clay", 0.22, seed=0.6), round=0.8)
    m.push((0, 9.4, 0))
    red, dark = Material("red", gloss=0.6, shift=0.0), Material("red", gloss=0.3, shift=-0.14)
    m.cylinder((0, 2.0, 0), 12.0, 2.0, dark, round=0.8)
    m.cylinder((0, 18.0, 0), 8.8, 15.0, red, top=8.4)
    for y in (31.4, 34.6):
        m.cylinder((0, y, 0), 11.4, 1.5, dark, round=0.6)
    for i in range(7):
        a = math.pi * i / 6
        m.ball((math.cos(a) * 10.4, 4.2, math.sin(a) * 10.4), 1.2, IRON)
    m.ball((0, 35.6, 0), (9.4, 10.0, 9.4), red)
    m.cylinder((0, 46.4, 0), 3.4, 1.4, GOLD, round=0.5)
    m.cylinder((0, 49.0, 0), 2.0, 2.0, GOLD, round=0.6)
    # As bocas dos lados e a da frente, com as tampas de latão e a corrente.
    for side in (-1, 1):
        with m.push((side * 7.6, 23.0, 0.6), (0, 0, -90 * side)):
            m.cylinder((0, 2.4, 0), 4.6, 3.0, red, round=0.5)
            m.cylinder((0, 6.4, 0), 5.6, 1.9, GOLD, round=0.7)
            m.cylinder((0, 9.0, 0), 2.2, 1.2, GOLD, round=0.5)
    with m.push((0, 20.4, 7.4), (90, 0, 0)):
        m.cylinder((0, 2.0, 0), 5.8, 2.4, dark, round=0.5)
        m.cylinder((0, 5.0, 0), 6.8, 1.6, GOLD, round=0.7)
        m.cylinder((0, 7.4, 0), 2.6, 1.3, GOLD, round=0.5)
    _path(m, [(5.4, 15.4, 12.0), (8.4, 10.6, 9.6), (9.4, 14.0, 6.4)], 0.8, 0.8, IRON)
    m.pop()
    m.stamp((0, 4.0, 13.4), [".g.g.", "g.g.g", ".ggg.", ".ggg."], {"g": palette.RAMPS["gold"][3]}, depth=6)
    return m


def dog_bed():
    """Cama de cachorro, com a cabeceira de osso e a manta xadrez."""
    m = Model()
    oak = grain("wood", -0.04)
    for side in (-1, 1):
        m.box((side * 26.0, 17.0, -12), (2.4, 17.0, 2.4), oak, round=0.7)
        m.box((side * 26.0, 7.4, 16), (2.6, 7.4, 2.6), oak, round=0.7)
        m.ball((side * 26.0, 16.0, 16), 2.8, GOLD)
    # A cabeceira é um osso inteiro.
    m.limb((-20.0, 40.0, -12), (20.0, 40.0, -12), 6.2, 6.2, BONE)
    for side in (-1, 1):
        for rise in (-1, 1):
            m.ball((side * 25.0, 40.0 + rise * 5.8, -12), (7.0, 6.8, 5.0), BONE, blend=3)
    m.box((0, 24.0, -12), (24.0, 9.0, 1.4), grain("wood", -0.14, axis=0), round=0.4)
    m.box((0, 8.0, 2), (25.0, 4.0, 14.0), grain("wood", -0.12, axis=0), round=0.6)
    m.box((0, 15.0, 1), (23.4, 4.0, 13.6), Material("bone", shift=0.02), round=2.6)
    m.ball((0, 21.4, -6.4), (15.0, 4.8, 5.4), Material("bone", shift=0.12))

    def plaid(local, _model, _part):
        x, z = local[:, 0], local[:, 2] - local[:, 1]
        wide = (np.abs((x + 60) % 11.0 - 5.5) < 1.7) | (np.abs((z + 60) % 11.0 - 5.5) < 1.7)
        cross = (np.abs((x + 60) % 11.0 - 5.5) < 1.7) & (np.abs((z + 60) % 11.0 - 5.5) < 1.7)
        return {"gold": cross}, np.where(cross, 0.02, np.where(wide, -0.16, 0.02)).astype(np.float32)

    blanket = Material("teal", shift=-0.02, paint=plaid)
    m.box((0, 17.6, 6.4), (24.6, 3.6, 9.4), blanket, round=2.4)
    m.box((0, 11.6, 16.0), (24.0, 6.4, 1.4), blanket, round=1.0)
    m.box((0, 21.0, -2.6), (24.4, 1.7, 2.4), Material("bone", shift=0.10), round=1.2)
    m.box((0, 5.0, 17.4), (25.0, 3.4, 1.6), grain("wood", 0.02, axis=0), round=0.6)
    return m


def cat_tree(t=0.0):
    """O arranhador dos guardas do canil. A bola pendurada balança."""
    m = Model()
    m.box((0, 2.4, 0), (26.0, 2.4, 13.0), PLUSH, round=1.4)
    rope = Material("tan", shift=0.04, paint=_sisal)
    m.cylinder((-13.0, 29.0, -1), 4.6, 25.0, rope)
    m.cylinder((14.0, 17.0, 0), 4.6, 13.0, rope)
    # A toca, com a porta redonda, em cima do poste baixo.
    m.box((13.0, 31.6, 0), (14.0, 1.8, 11.0), PLUSH_TOP, round=1.0)
    m.box((13.0, 42.6, -1), (11.6, 9.6, 9.0), PLUSH, round=2.2)
    with m.push((13.0, 41.6, 7.4), (90, 0, 0)):
        m.cylinder((0, 0, 0), 6.4, 1.0, HOLLOW)
        m.ring((0, 0.8, 0), 6.8, 1.6, Material("magenta", shift=0.02))
    m.box((13.0, 53.6, -1), (13.4, 1.6, 10.4), PLUSH_TOP, round=1.0)
    # O posto do alto, com encosto de orelhas.
    m.cylinder((-13.0, 55.6, -1), 13.4, 2.0, PLUSH_TOP, round=1.2)
    m.ring((-13.0, 57.6, -1), 12.4, 2.4, PLUSH)
    for side in (-1, 1):
        m.limb((-13.0 + side * 6.4, 59.0, -8), (-13.0 + side * 8.8, 68.6, -9), 5.4, 1.0, PLUSH, blend=2)
        m.limb((-13.0 + side * 6.8, 61.0, -4.4), (-13.0 + side * 8.4, 65.6, -6.0), 2.6, 0.6, Material("pink", shift=0.02))
    # A bola de pena, presa na beira da toca.
    with m.push((1.0, 30.0, 9.0), (0, 0, math.sin(math.tau * t) * 20)):
        m.limb((0, 0, 0), (0, -11.0, 0), 0.7, 0.7, Material("bone", shift=0.1))
        m.ball((0, -14.6, 0), 4.2, Material("red", gloss=0.5, shift=0.06))
        for lean in (-1, 1):
            m.limb((lean, -18.0, 0), (lean * 2.8, -22.6, 0), 1.3, 0.5, Material("teal", shift=0.10))
    # O rato de pano esquecido na base.
    m.ball((-15.0, 7.0, 9.6), (5.0, 2.9, 3.0), Material("iron", shift=0.16))
    for z in (8.0, 11.4):
        m.ball((-18.4, 9.6, z), (1.8, 1.8, 0.9), Material("pink", shift=0.06))
    _path(m, [(-10.4, 6.4, 9.6), (-6.4, 6.0, 10.6), (-3.4, 7.4, 11.0)], 0.8, 0.5, Material("pink", shift=0.02))
    return m


def dog_wheel(t=0.0):
    """Roda de correr do tamanho de um cachorro, com o osso pintado no eixo. Ela ainda
    roda sozinha."""
    m = Model()
    turn = 60.0 * t
    m.box((0, 2.6, 0), (33.0, 2.6, 15.0), DARK_WOOD, round=0.8)
    for side in (-1, 1):
        for z in (-12.0, 12.0):
            m.limb((side * 27.0, 3.0, z), (side * 20.0, 14.0, z), 3.0, 2.4, grain("wood", 0.0))
        with m.push((side * 15.0, 7.4, 0), (90, 0, 0)):
            m.cylinder((0, 0, 0), 3.6, 14.0, IRON, round=0.8)
    red, dark = Material("red", gloss=0.4, shift=0.0), Material("red", shift=-0.18)
    with m.push((0, 37.0, 0), (90, 0, 0)), m.push(rot=(0, turn, 0)):
        m.ring((0, -11.0, 0), 29.0, 2.6, dark)
        m.ring((0, 11.0, 0), 29.0, 2.8, red)
        for i in range(18):
            a = math.tau * i / 18
            tone = grain("wood", 0.10 if i % 3 else -0.10, axis=1)
            m.box((math.cos(a) * 28.6, 0, math.sin(a) * 28.6), (1.0, 11.0, 4.7), tone, rot=(0, -math.degrees(a), 0), round=0.4)
        for i in range(6):
            a = math.tau * i / 6
            m.limb((0, -11.0, 0), (math.cos(a) * 28.0, -11.0, math.sin(a) * 28.0), 2.0, 1.7, grain("wood", -0.08))
    # A tampa do eixo não gira.
    with m.push((0, 37.0, -9.4), (90, 0, 0)):
        m.cylinder((0, 0, 0), 7.0, 2.0, GOLD, round=0.8)
        bone(m, (-3.4, 2.6, 0), (3.4, 2.6, 0), 1.4)
    return m


def _collar(m, at, r, material, stud):
    """Coleira afivelada, pendurada pela parte de trás: uma tira larga em volta do vazio."""
    with m.push(at, (46, 0, 0)):
        for i in range(24):
            a = math.tau * i / 24
            m.box((math.cos(a) * r, 0, math.sin(a) * r), (0.9, 2.5, r * 0.145), material, rot=(0, -math.degrees(a), 0), round=0.3)
        for i in range(5):
            a = math.pi * (0.16 + 0.17 * i)
            m.ball((math.cos(a) * (r + 1.0), 0, math.sin(a) * (r + 1.0)), 1.0, stud)


def collar_rack():
    """As coleiras dos cães do canil, cada uma com a sua medalha."""
    m = Model()
    m.box((0, 28.0, -1), (25.4, 3.4, 1.4), grain("wood", 0.0, axis=0), round=0.8)
    for x, ramp, stud in ((-17.0, "red", GOLD), (0.0, "teal", STEEL), (17.0, "purple", GOLD)):
        m.limb((x, 28.0, 0), (x, 27.0, 4.0), 1.5, 1.7, GOLD)
        _collar(m, (x, 17.6, 3.0), 7.4, Material(ramp, shift=-0.02, gloss=0.3), stud)
    # As medalhas: um osso, um disco e um peixe, que é a do capitão gato.
    m.limb((-19.6, 7.6, 8.0), (-14.4, 7.6, 8.0), 1.4, 1.4, BONE)
    for side in (-1, 1):
        for rise in (-1, 1):
            m.ball((-17.0 + side * 3.6, 7.6 + rise * 1.6, 8.0), 1.7, BONE)
    m.cylinder((0, 7.2, 8.0), 3.4, 0.8, GOLD, rot=(90, 0, 0), round=0.4)
    m.ball((0, 7.2, 9.0), (1.4, 1.4, 0.6), Material("gold", shift=-0.2))
    m.ball((16.4, 7.6, 8.0), (3.4, 2.2, 1.0), GOLD)
    for rise in (-1, 1):
        m.limb((19.0, 7.6, 8.0), (21.4, 7.6 + rise * 2.0, 8.0), 1.0, 0.8, GOLD)
    return m


WANTED = [
    "..............kk...",
    ".............kkk...",
    ".............kbk...",
    "..kkkk......kkbk...",
    ".kkkkkkkkkkkkbbk...",
    ".kbbkkkkwkkkkbkk...",
    "kkbkkkkwwwkkkkk....",
    "kbkkkkkwwwkkkkk....",
    "kk..kwekwwkewkk....",
    "....kkkwwwwkkkk....",
    "....kwwwnnnwwwk....",
    "....wwwwwnwwwww....",
    ".....wwwwwwwww.....",
    "......wwwwwww......",
    ".....ppppppppp.....",
    "......pppgppp......",
    "........pgp........",
]


def wanted_poster():
    """Cartaz de procurado, sem uma letra: a cara do Giorgino e a recompensa em peixes."""
    m = Model()
    m.box((0, 17.4, 0), (12.6, 16.0, 0.8), Material("paper", shift=0.10, contrast=0.7, paint=_worn), round=0.4)
    # Uma ponta soltou e enrolou.
    m.limb((8.4, 1.8, 1.2), (13.0, 6.0, 1.2), 1.5, 1.3, Material("paper", shift=0.24))
    for side in (-1, 1):
        m.ball((side * 10.4, 31.4, 1.2), 1.4, IRON)
    coat, paper = palette.RAMPS["coat"], palette.RAMPS["bone"]
    ink = {"k": coat[2], "b": coat[4], "w": paper[5], "e": palette.INK, "n": coat[0], "p": palette.RAMPS["pink"][2], "g": palette.RAMPS["gold"][4]}
    m.stamp((0.4, 20.6, 0.8), WANTED, ink, depth=6)
    for x in (-7.4, 0.0, 7.4):
        m.stamp((x, 5.6, 0.8), [".ggg.g", "geggg.", ".ggg.g"], {"g": palette.RAMPS["gold"][2], "e": palette.RAMPS["gold"][0]}, depth=6)
    return m


def _worn(local, _model, _part):
    """Papel velho: manchas, e a borda mais escura."""
    x, y = local[:, 0], local[:, 1]
    edge = np.maximum(np.abs(x) / 12.6, np.abs(y) / 16.0) > 0.93
    stain = np.sin(x * 0.5 + 1.0) * np.sin(y * 0.4 + x * 0.2) > 0.72
    return {}, np.where(edge, -0.14, np.where(stain, -0.07, 0.0)).astype(np.float32)
