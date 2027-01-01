"""Os móveis da casa do Giorgino, pelas fotos do cachorro que o inspirou: a colcha bege e a manta
branca, o pano de listras largas, a poltrona marrom com o pufe, o aparador de madeira laranja com
a vitrola e a planta no vaso azul."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from . import giorgino
from .furnishings import blaze, bricks
from .props import grain

OAK, DARK_OAK = grain("wood", -0.08, axis=0), grain("wood", -0.20, axis=1)
LINEN, FLEECE = Material("tan", shift=0.02), Material("bone", shift=0.10)
IRON = Material("iron", shift=-0.10)
HOLLOW = Material("coat", shift=-0.6)
# As listras do pano, da cabeceira ao pé: a rampa, o tom e a largura.
STRIPES = (("bone", 0.0, 5), ("wine", 0.10, 7), ("bone", 0.0, 3), ("slate", 0.10, 6), ("moss_wall", 0.10, 9), ("slate", -0.24, 6), ("moss_wall", 0.10, 7), ("wine", 0.10, 6))


def _striped(axis, start):
    """Listras ao longo de um eixo, a partir de start."""
    edges = np.cumsum([0] + [wide for _ramp, _tone, wide in STRIPES])

    def paint(local, _model, _part):
        at = (local[:, axis] - start) % edges[-1]
        index = np.searchsorted(edges, at, side="right") - 1
        names = {}
        for i, (ramp, _tone, _wide) in enumerate(STRIPES):
            names[ramp] = names.get(ramp, False) | (index == i)
        tone = np.array([tone for _ramp, tone, _wide in STRIPES])[index]
        weft = np.where(np.sin(local[:, 0] * 2.1) * np.sin(local[:, 2] * 2.1) > 0.35, -0.06, 0.0)
        return names, (tone + weft).astype(np.float32)

    return Material("bone", paint=paint)


def bed():
    """A cama, com a cabeceira na parede do fundo."""
    m = Model()
    wide, long = 45.0, 70.0
    # A cabeceira de ripas, com um osso entalhado no alto.
    for side in (-1, 1):
        m.box((side * (wide - 1), 22, -2), (3.4, 22, 3.0), grain("wood", -0.10), round=1.2)
        m.ball((side * (wide - 1), 45.5, -2), 4.2, grain("wood", 0.02))
        m.box((side * (wide - 1), 9, long * 2 - 2), (3.2, 9, 3.0), grain("wood", -0.10), round=1.2)
    m.box((0, 31, -2.4), (wide - 3, 10.5, 1.8), grain("wood", -0.02, axis=0), round=1.0)
    carved = Material("tan", shift=0.02)
    m.limb((-9, 32, 0.4), (9, 32, 0.4), 2.6, 2.6, carved)
    for side in (-1, 1):
        for rise in (-2.8, 2.8):
            m.ball((side * 11, 32 + rise, 0.4), (3.6, 3.6, 2.0), carved)
    m.box((0, 7, long), (wide - 2, 5, long - 2), grain("wood", -0.12, axis=2), round=1.0)
    m.box((0, 15, long + 1), (wide - 4, 5.6, long - 4), LINEN, round=4.0)
    # O travesseiro afundado no meio e a colcha.
    m.ball((-12, 22, 15), (18, 6.0, 11), Material("bone", shift=0.06), rot=(0, 8, 0))
    m.ball((15, 22.6, 17), (17, 6.4, 11), Material("bone", shift=0.12), rot=(0, -10, 0))
    waffle = Material("tan", shift=0.04, paint=_waffle)
    m.box((0, 18.4, long + 14), (wide - 2.4, 4.4, long - 17), waffle, round=3.6)
    # A manta branca, amontoada de um lado, onde ele dorme.
    for x, z, r in ((-24, 52, 15), (-30, 66, 14), (-18, 72, 13), (-26, 84, 11), (-12, 58, 10)):
        m.ball((x, 23.5, z), (r, 5.6, r * 0.8), FLEECE, blend=5)
    # O pano de listras, dobrado ao pé.
    m.box((0, 21.4, long * 2 - 28), (wide - 0.6, 3.4, 13), _striped(0, -60.0), round=2.4)
    m.box((0, 14.0, long * 2 - 1.2), (wide - 5.4, 6.0, 1.4), grain("wood", 0.0, axis=0), round=0.8)
    return m


# As quatro bolas do corpo debaixo da colcha, da nuca ao pé: x, z e o raio.
SLEEPER = ((3, 44, 17), (1, 62, 18), (-1, 80, 16), (0, 94, 12))


def asleep(t, lift=0.0):
    """A cama com o Giorgino dormindo (world/home/home_bed.gd): a cabeça de lado no travesseiro,
    de olhos fechados e orelhas deitadas, e o corpo debaixo da colcha, que sobe e desce com o
    fôlego. t vai de 0 a 1 numa respiração. lift é quanto a colcha ainda está no ar, de 1,
    jogada por cima dele, a 0, assentada, e um pouco abaixo de 0 no quique."""
    m = bed()
    breath = math.sin(t * math.tau)
    m.push(scale=giorgino.SCALE)
    giorgino.head(m, (2, 28, 22), rot=(-55, 0, 28), eyes=giorgino.SHUT, flop=0.6, swept=0.8)
    m.pop()
    puff = 1.0 + 0.25 * lift
    for x, z, r in SLEEPER:
        high = 24 + breath * 1.4 + lift * 16.0
        m.ball((x, high, z), (r * puff, 8.0 + breath * 1.0 + lift * 2.0, r * 0.9 * puff), QUILT, blend=6)
    return m


def _waffle(local, _model, _part):
    knot = ((local[:, 0] + 200) % 5.0 < 1.5) | ((local[:, 2] + 200) % 5.0 < 1.5)
    return {}, np.where(knot, -0.07, 0.02).astype(np.float32)


# A colcha puxada até o queixo de quem dorme, um tom abaixo da que forra a cama.
QUILT = Material("tan", shift=-0.04, paint=_waffle)


def stand():
    """O banquinho debaixo da janela, com a planta no vaso azul."""
    m = Model()
    for x in (-13, 13):
        for z in (-6, 6):
            m.limb((x * 1.1, 0, z), (x * 0.9, 15, z), 2.0, 2.2, grain("wood", -0.12))
    m.box((0, 16.6, 0), (17, 1.8, 10), OAK, round=0.8)
    pot = Material("blue", gloss=0.5, shift=-0.16)
    m.cylinder((0, 26, 0), 8.4, 8.0, pot, top=11.4, round=1.0)
    m.ring((0, 34, 0), 11.2, 1.8, Material("blue", gloss=0.5, shift=-0.06))
    m.cylinder((0, 34, 0), 9.8, 0.8, Material("coat", shift=-0.1))
    for i in range(15):
        a, tall = i * 2.4, 15 + (i * 7 % 10)
        x, z = math.cos(a), math.sin(a)
        reach = 7 + (i * 5 % 9)
        leaf = Material("green", shift=-0.16 + 0.05 * (i % 4))
        tip = (x * reach, 34 + tall, z * reach * 0.8)
        m.limb((x * 3, 34, z * 3), tip, 0.9, 0.7, leaf)
        for k in range(3):
            t = 0.45 + k * 0.27
            for side in (-1, 1):
                at = (x * reach * t - z * side * 3.2, 34 + tall * t + 1, z * reach * 0.8 * t + x * side * 3.2)
                m.ball(at, (2.9, 1.8, 2.9), leaf)
    return m


def hearth():
    """A lareira de pedra, com a prateleira de madeira. O fogo se mexe e fica à parte (fire)."""
    m = Model()
    stone = bricks("clay", 0.02, wide=11, tall=7.4)
    m.box((0, 2.0, 5), (43, 2.0, 15), Material("clay", shift=-0.06), round=1.2)
    m.box((0, 25, -8), (26, 23, 1.4), bricks("coat", -0.02, wide=9, tall=5.6))
    for side in (-1, 1):
        m.box((side * 31, 25, 0), (9.0, 23, 9), stone, round=1.0)
    for i in range(7):
        a = math.radians(-90 + 30 * i)
        with m.push((math.sin(a) * 22.5, 28 + math.cos(a) * 19, 1.0), (0, 0, -math.degrees(a))):
            m.box((0, 2.4, 0), (5.6, 5.0, 9.4), Material("clay", shift=0.03 * (i % 3) - 0.02), round=1.2)
    for side in (-1, 1):
        m.box((side * 24, 47.6, 0), (15, 5.4, 8.6), stone, round=1.0)
    m.box((0, 56.0, 2.6), (44, 3.4, 13), grain("wood", -0.04, axis=0), round=1.2)
    m.box((0, 88, -5), (28, 29, 4), stone, round=1.0)
    return m


def fire(t):
    """A lenha acesa da lareira, no cesto de ferro."""
    m = Model()
    for x in (-13.0, 0.0, 13.0):
        m.limb((x, 4, 9), (x, 11, 9), 1.2, 1.2, IRON)
    m.limb((-15, 9, 9), (15, 9, 9), 1.2, 1.2, IRON)
    log = grain("brown", -0.08, axis=1)
    m.limb((-15, 7, 1), (13, 8.4, 4), 3.2, 3.0, log)
    m.limb((-12, 8.4, 5), (15, 6.6, 1), 3.0, 3.2, log)
    m.box((0, 5.2, 2), (17, 1.2, 6), Material("fire", glow=0.36), round=0.6)
    blaze(m, (0, 8.4, 2), 13.4, 27.0, t)
    return m


def _record(turn):
    def paint(local, _model, _part):
        r = np.hypot(local[:, 0], local[:, 2])
        a = np.arctan2(local[:, 2], local[:, 0]) - turn
        shine = (np.abs(np.sin(a)) < 0.16) & (r > 4.6)
        return {"wine": r < 4.6}, np.where(r < 4.6, 0.26, np.where(shine, 0.34, np.where((r > 8.4) & (r < 9.4), -0.02, -0.24))).astype(np.float32)

    return Material("nose", paint=paint)


def sideboard(turn=0.0):
    """O aparador de madeira laranja, de pés finos, com a vitrola e os discos."""
    m = Model()
    body, front = grain("orange", -0.24, 0.5, axis=0, strength=0.08), grain("orange", -0.04, 0.5, axis=0, strength=0.06)
    for side in (-1, 1):
        for z in (-7, 9):
            m.limb((side * 50, 0, z), (side * 46, 13, z), 1.5, 2.4, grain("wood", -0.14))
    m.box((0, 25, 0), (54, 12.6, 12), body, round=1.2)
    for x in (-35.6, 0, 35.6):
        m.box((x, 24.6, 12.0), (16.4, 9.8, 0.9), front, round=0.6)
        m.cylinder((x + (0 if x == 0 else -math.copysign(12, x)), 25, 13.4), 1.7, 1.0, Material("coat", shift=0.1), rot=(90, 0, 0))
    # A vitrola: a caixa, o prato com o disco e o braço.
    m.box((-20, 41, 0.6), (25, 3.6, 12), Material("cement", shift=0.10), round=1.0)
    m.box((-20, 40.6, 12.4), (24, 1.8, 0.8), Material("cement", shift=-0.16), round=0.4)
    for x in (-40, -36):
        m.ball((x, 40.6, 13.4), 1.2, Material("steel", shift=0.2))
    m.cylinder((-25, 45.4, 0.6), 12.6, 0.9, _record(turn), round=0.3)
    m.cylinder((0, 46.2, -6), 2.6, 1.6, Material("steel", shift=-0.04), round=0.5)
    m.limb((0, 48.6, -6), (-3, 48.6, 5), 1.0, 1.0, Material("steel", shift=0.16))
    m.limb((-3, 48.6, 5), (-13, 47.6, 7), 1.0, 1.5, Material("steel", shift=0.16))
    # Os discos em pé e o abajur.
    for i, (ramp, tone) in enumerate((("wine", 0.0), ("bone", -0.2), ("moss_wall", 0.0), ("slate", 0.0), ("tan", -0.1), ("wine", 0.1), ("slate", -0.2))):
        m.box((13 + i * 2.3, 47.4, -1), (1.0, 9.6, 9.6), Material(ramp, shift=tone), rot=(0, 0, -5 if i > 4 else 0), round=0.3)
    m.cylinder((42, 39, 0), 5.0, 1.2, Material("wood", shift=0.02), round=0.6)
    m.limb((42, 39, 0), (42, 54, 0), 1.7, 1.4, Material("wood", shift=0.02))
    m.cylinder((42, 60, 0), 10.4, 7.4, Material("leaf_dry", glow=0.74), top=7.0, round=0.6)
    return m


def armchair():
    """A poltrona marrom, de couro gasto."""
    m = Model()
    hide, worn = Material("brown", shift=-0.10, gloss=0.12), Material("brown", shift=0.00, gloss=0.12)
    for x in (-15, 15):
        for z in (-6, 10):
            m.limb((x, 0, z), (x, 6, z), 2.0, 2.4, DARK_OAK)
    m.box((0, 31, -8), (17.0, 20, 5.0), hide, rot=(-8, 0, 0), round=4.4)
    for side in (-1, 1):
        m.ball((side * 8.6, 33, -3.4), (8.8, 14, 3.4), worn, rot=(-8, 0, 0), blend=2)
    m.box((0, 11, 1), (17.4, 5.4, 12), hide, round=2.0)
    m.box((0, 18.6, 3.4), (13.0, 3.6, 11), worn, round=3.0)
    for side in (-1, 1):
        m.box((side * 18.6, 18.4, 1.4), (5.2, 10.4, 12), hide, round=4.4)
        m.ball((side * 18.6, 28.0, 3.0), (5.4, 3.0, 11), worn, blend=2)
    return m


def ottoman():
    """O pufe da poltrona."""
    m = Model()
    m.box((0, 9.4, 0), (15.6, 8.6, 11), Material("brown", shift=-0.08, gloss=0.12), round=2.6)
    m.box((0, 17.6, 0), (15.8, 2.6, 11.4), Material("brown", shift=0.02, gloss=0.12), round=2.4)
    return m


def bowls():
    """O tapetinho com as duas tigelas: a água e a comida."""
    m = Model()
    m.box((0, 0.6, 0), (33, 0.8, 15), Material("slate", shift=-0.04), round=1.0)
    for x, ramp in ((-15, "teal"), (15, "wine")):
        m.cylinder((x, 5.0, 0), 13.0, 4.2, Material(ramp, gloss=0.4, shift=-0.06), top=10.6, round=1.2)
        m.ring((x, 8.8, 0), 10.0, 1.4, Material(ramp, gloss=0.4, shift=0.06))
    m.cylinder((-15, 8.0, 0), 9.0, 0.9, Material("water", gloss=0.9, shift=0.06), round=0.4)
    m.cylinder((15, 8.0, 0), 9.0, 0.9, Material("brown", shift=-0.06), round=0.4)
    draw = np.random.default_rng(5)
    for _ in range(18):
        a, r = draw.uniform(0, math.tau), 7.4 * math.sqrt(draw.uniform(0, 1))
        m.ball((15 + math.cos(a) * r, 9.4 + (7.4 - r) * 0.3, math.sin(a) * r), 2.0, Material("brown", shift=0.10))
    return m


def sack():
    """O saco de ração, com a boca enrolada."""
    m = Model()
    paper = Material("tan", shift=-0.02)
    m.ball((0, 12, 0), (16.0, 14, 10.4), paper)
    m.box((0, 24, 0), (13.6, 14, 8.0), paper, round=5.0, blend=4)
    m.limb((-12.4, 38.6, 0), (12.4, 38.6, 0), 3.4, 3.4, Material("tan", shift=0.08))
    m.stamp((0, 19, 9.6), PAW, {"p": palette.RAMPS["wine"][3]}, depth=8)
    return m


def corner_plant():
    """A planta escura do canto, de folhas em pé, num vaso de barro."""
    m = Model()
    m.cylinder((0, 8, 0), 8.0, 8.0, Material("orange", shift=-0.24), top=11.0, round=1.0)
    m.ring((0, 16, 0), 10.8, 1.8, Material("orange", shift=-0.14))
    m.cylinder((0, 16.4, 0), 9.4, 0.8, Material("coat", shift=-0.1))
    for i in range(11):
        a, tall = i * 2.4 + 0.4, 25 + (i * 7 % 13)
        x, z = math.cos(a), math.sin(a) * 0.8
        lean = 5 + (i * 5 % 11)
        leaf = Material("green", shift=-0.22 + 0.05 * (i % 4))
        m.limb((x * 3, 16, z * 3), (x * (3 + lean * 0.5), 16 + tall * 0.6, z * (3 + lean * 0.5)), 1.6, 2.8, leaf)
        m.limb((x * (3 + lean * 0.5), 16 + tall * 0.6, z * (3 + lean * 0.5)), (x * (3 + lean), 16 + tall, z * (3 + lean)), 2.8, 0.7, leaf, blend=1)
    return m


PAW = ["..pp...pp..", "..pp...pp..", "pp.......pp", "pp..ppp..pp", "...ppppp...", "..ppppppp..", "..ppppppp..", "...pp.pp..."]
