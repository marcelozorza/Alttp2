"""Enfeites das dungeons: o que fica pendurado na parede e o que fica no chão."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from . import giorgino

IRON = Material("iron", gloss=0.35, shift=0.04)
DARK_IRON = Material("iron", shift=-0.14)
STEEL = Material("steel", gloss=0.7)
GOLD = Material("gold", gloss=0.7, shift=0.02)
# O latão sem polimento dos enfeites que o ouro faria parecer prêmio.
OLD_BRASS = Material("clay", shift=-0.08)
WOOD = Material("wood", shift=-0.02)
DARK_WOOD = Material("wood", shift=-0.18)
BONE = Material("bone", shift=0.04)
OLD_BONE = Material("bone", shift=-0.31, contrast=0.7)
RED = Material("red")
WAX = Material("bone", shift=0.12)
SNOW = Material("ice", shift=0.22, contrast=0.8)
GRASS = Material("green", shift=0.02)
SACK = Material("tan", shift=0.02)
ROPE = Material("brown", shift=0.1)
EMBER = Material("fire", glow=0.45)
# O escuro das frestas do piso, perto do rejunte de todos os temas.
CREVICE = palette.RAMPS["kennel_floor"][0]


def grain(ramp="wood", shift=0.0, scale=0.9, axis=1, strength=0.13):
    """Madeira com veios ao longo de um eixo."""
    cross = [i for i in range(3) if i != axis]

    def paint(local, _model, _part):
        a, b, c = local[:, axis], local[:, cross[0]], local[:, cross[1]]
        lines = np.sin((b + np.sin(a * 0.18) * 1.2) * scale * 2.2) * np.sin(a * 0.35 + b * 1.3 + c)
        return {}, np.where(lines > 0.45, -strength, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def torch():
    """Tocheiro de ferro em forma de cálice, com dois aros de ouro."""
    m = Model()
    m.box((0, 13, -1), (5.4, 10.4, 1.2), DARK_IRON, round=1.6)
    _cup(m, 0, 5)
    return m


def _cup(m, x, z):
    m.ball((x, 3.4, z), (2.4, 2.8, 2.4), GOLD)
    m.cylinder((x, 7.0, z), 3.0, 2.6, IRON, top=5.2, round=0.8)
    m.cylinder((x, 15.4, z), 6.0, 6.4, IRON, top=9.2, round=0.8)
    m.cylinder((x, 10.0, z), 6.6, 1.2, GOLD, round=0.6)
    m.cylinder((x, 21.4, z), 10.2, 1.7, GOLD, round=0.8)
    m.cylinder((x, 22.8, z), 8.0, 0.9, EMBER)


# As velas de cada castiçal da parede do norte: a do oeste, a do meio e a do leste, em quanto
# elas ainda têm de altura. None é o braço sem vela. O castelo reveza os quatro
# (world/dungeon_theme.gd), e o pavio de cada um tem de bater com o que está lá.
TALL = 13.0
CANDLES = {"": (TALL, TALL, TALL), "short": (7.0, TALL, TALL), "out": (TALL, TALL, 10.0), "pair": (TALL, None, TALL)}


def candelabra(kind=""):
    """Três velas em braços de ouro, com um espelho oval atrás. As variações são do uso: a que
    queimou mais que as outras, a que se apagou e a que falta."""
    m = Model()
    m.ball((0, 20, -2), (12.6, 18.4, 1.8), GOLD)
    m.ball((0, 20, -0.8), (9.4, 15.0, 1.6), Material("gold", shift=-0.34, gloss=0.5))
    m.ball((0, 40.4, 0), (3.0, 2.4, 1.8), GOLD)
    m.ball((0, 10, 2.4), 2.8, Material("red", gloss=0.9, shift=0.1))
    for x, tall in zip((-15.6, 0, 15.6), CANDLES[kind]):
        z = 6 if x else 8
        if x:
            m.limb((0, 10, 1), (x * 0.62, 7.4, 4), 1.9, 1.7, GOLD, blend=1)
            m.limb((x * 0.62, 7.4, 4), (x, 14, 6), 1.7, 1.5, GOLD, blend=1)
        elif tall:
            m.limb((0, 11, 1), (0, 15, 8), 1.9, 1.6, GOLD, blend=1)
        if tall:
            _candle(m, x, 15 if x else 17, z, tall)
    if kind == "short":
        # A cera que escorreu dela passa do pratinho.
        m.limb((-17.0, 17.0, 9.0), (-17.0, 11.4, 9.4), 1.4, 1.0, WAX)
    if kind == "pair":
        m.ball((0, 15.4, 5), (2.2, 3.0, 2.2), GOLD)
    if kind == "out":
        m.limb((15.6, 24.0, 6), (16.2, 27.4, 6), 0.8, 0.7, Material("coat", shift=-0.1))
    return m


def _candle(m, x, y, z, tall=TALL):
    m.cylinder((x, y, z), 2.6, 1.4, GOLD, top=4.4, round=0.5)
    m.cylinder((x, y + tall / 2 + 0.5, z), 2.7, tall / 2 - 0.5, WAX, round=0.6)


def side_torch(side):
    """O tocheiro visto de lado, com a base na parede e a taça na ponta do braço, que
    aponta para side."""
    m = Model()
    m.box((side * -9.4, 12, 0), (1.5, 9.6, 5.0), DARK_IRON, round=1.0)
    m.ball((side * -7.6, 15.6, 2.4), 1.5, GOLD)
    m.limb((side * -8.0, 8.0, 0), (side * -2.0, 4.4, 0), 1.7, 1.6, IRON)
    m.limb((side * -2.0, 4.4, 0), (side * 4.0, 6.0, 0), 1.6, 2.2, IRON, blend=1)
    _cup(m, side * 4.0, 0)
    return m


def side_candelabra(side):
    """O castiçal visto de lado: o espelho de perfil e duas velas, uma na frente da outra."""
    m = Model()
    m.ball((side * -12.0, 20, 0), (1.9, 18.0, 9.0), GOLD)
    m.ball((side * -11.0, 40.0, 0), (2.4, 2.4, 2.4), GOLD)
    m.ball((side * -8.6, 10, 2.4), 2.6, Material("red", gloss=0.9, shift=0.1))
    m.limb((side * -11.0, 10, 0), (side * -4.0, 6.8, 0), 2.0, 1.8, GOLD, blend=1)
    m.limb((side * -4.0, 6.8, 0), (side * -1.6, 14, 0), 1.8, 1.5, GOLD, blend=1)
    m.limb((side * -4.0, 6.8, 0), (side * 6.6, 7.0, 0), 1.8, 1.7, GOLD, blend=1)
    m.limb((side * 6.6, 7.0, 0), (side * 11.0, 14, 0), 1.7, 1.5, GOLD, blend=1)
    for x, top in ((-1.6, 17), (11.0, 15)):
        _candle(m, side * x, top, 0)
    return m


def side_lantern(side):
    """A lanterna na ponta de um gancho preso na parede do lado."""
    m = Model()
    m.push(scale=1.16)
    m.box((side * -9.4, 31, 0), (1.1, 6.4, 2.8), DARK_IRON, round=0.6)
    m.limb((side * -9.0, 34, 0), (side * 4.0, 34, 0), 1.4, 1.3, IRON)
    m.limb((side * -8.8, 27, 0), (side * -2.6, 33.4, 0), 1.2, 1.1, IRON)
    _lamp(m, side * 4.0, 0)
    m.pop()
    return m


def _cloth(ramp, half_width, height, mark):
    """Pano com dobras, barra e um desenho no meio."""

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        folds = np.sin(x * 0.72) * 0.13 - np.clip(y / height, -1, 1) * 0.02
        names = {}
        edge = np.abs(x) > half_width - 2.6
        gold = edge | mark(x, y)
        names["gold"] = gold
        return names, folds.astype(np.float32) + np.where(gold, 0.27, 0.0)

    return Material(ramp, paint=paint, contrast=0.7, shift=-0.17)


def _paw_mark(cy, scale=1.0):
    def mark(x, y):
        x, y = x / scale, (y - cy) / scale
        out = (x / 3.8) ** 2 + ((y + 1.6) / 3.2) ** 2 < 1
        for tx, ty, r in ((-4.6, 1.6, 1.6), (-1.7, 4.4, 1.7), (1.7, 4.4, 1.7), (4.6, 1.6, 1.6)):
            out |= (x - tx) ** 2 + ((y - ty) * 0.85) ** 2 < r**2
        return out

    return mark


def banner(mark=None, fork=False):
    """Estandarte vermelho de barra de ouro. Acaba em ponta ou, com fork, em
    duas pontas."""
    m = Model()
    m.limb((-14.4, 45, 2), (14.4, 45, 2), 1.7, 1.7, GOLD)
    for side in (-1, 1):
        m.ball((side * 15.4, 45, 2), 2.4, GOLD)
    cloth = _cloth("red", 12.6, 16, mark or _paw_mark(1.5, 1.5))
    m.box((0, 28.0, 1), (12.6, 16.2, 0.9), cloth, round=0.4)
    for i in range(12):
        # A bainha, em fatias que estreitam até a ponta.
        y, cut = 11.2 - i, 12.6 * (i + 1) / 12
        if fork:
            for side in (-1, 1):
                m.box((side * (12.6 + cut * 0.55) / 2, y, 1), ((12.6 - cut * 0.55) / 2, 0.7, 0.9), cloth)
        else:
            m.box((0, y, 1), (12.6 - cut * 0.92, 0.7, 0.9), cloth)
            for side in (-1, 1):
                m.box((side * (12.4 - cut * 0.92), y, 1.6), (1.5, 0.9, 0.9), GOLD)
    if not fork:
        m.ball((0, -0.6, 1.6), 1.9, GOLD)
    return m


def _moon_mark(x, y):
    """Lua crescente com uma estrela dentro, três estrelas embaixo e a barra."""
    out = (np.hypot(x + 0.6, y - 4.6) < 7.2) & (np.hypot(x - 2.2, y - 6.2) > 6.0)
    for sx, sy, big in ((3.0, 6.2, 3.4), (-5.4, -7.0, 2.2), (0.0, -10.0, 2.6), (5.4, -7.0, 2.2)):
        dx, dy = np.abs(x - sx), np.abs(y - sy)
        out |= (dx + dy < big) & (np.minimum(dx, dy) < 0.8)
    return out | (y < -14.4)


def star_banner():
    """Tapeçaria da noite, com a lua, as estrelas e a franja de ouro."""
    m = Model()
    m.limb((-14.0, 45, 2), (14.0, 45, 2), 1.7, 1.7, GOLD)
    for side in (-1, 1):
        m.ball((side * 15.0, 45, 2), 2.4, GOLD)
    m.box((0, 27.0, 1), (12.4, 17.2, 0.9), _cloth("purple", 12.4, 17.2, _moon_mark), round=0.4)
    for i in range(7):
        x = -11.1 + 3.7 * i
        m.limb((x, 9.6, 1.4), (x, 4.6, 1.4), 1.3, 0.9, GOLD)
    return m


def shield():
    m = Model()

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        gold = (np.abs(x) < 1.5) | (np.abs(y - 2) < 1.5)
        half = ((x > 0) == (y > 2)) & ~gold
        return {"gold": gold, "slate": half}, np.zeros(len(x), np.float32)

    for side in (-1, 1):
        m.limb((side * -14, 4, -1), (side * 13, 32, -1), 1.3, 1.1, STEEL)
        m.box((side * -10.6, 7.6, -1), (4.4, 1.2, 1.4), GOLD, rot=(0, 0, side * 44), round=0.6)
    m.ball((0, 19.4, 1), (12.4, 12.6, 4.4), IRON)
    m.ball((0, 19.4, 2.4), (10.4, 10.8, 4.2), Material("red", paint=paint, gloss=0.4))
    m.ball((0, 21.4, 6.2), 2.6, GOLD)
    return m


def portrait():
    """Retrato a óleo de um antepassado do Giorgino, de gola de renda."""
    m = Model()
    m.push(scale=0.92)
    for side in (-1, 1):
        m.box((side * 14.4, 21, 0), (2.4, 19.4, 2.0), GOLD, round=0.8)
        m.ball((side * 14.4, 40.4, 1), 2.6, GOLD)
        m.ball((side * 14.4, 1.6, 1), 2.6, GOLD)
    for y in (3.0, 39.0):
        m.box((0, y, 0), (14.4, 2.4, 2.0), GOLD, round=0.8)
    m.ball((0, 42.6, 0.6), (5.4, 2.8, 1.8), GOLD)
    m.box((0, 21, -2), (13.4, 17.4, 1.0), Material("teal", shift=-0.26, contrast=0.5))
    with m.push((0, 24.4, -1.0), scale=0.60):
        giorgino.head(m, (0, 0, 0), eyes=giorgino.TINY, freckled=False)
        m.ball((0, -21.0, -3.0), (17.4, 12.0, 6.0), Material("purple", shift=-0.16))
        for i in range(9):
            a = math.pi * (i / 8 - 0.5) * 1.1
            m.ball((math.sin(a) * 12.4, -12.6 - math.cos(a) * 2.8, 4.0), (3.0, 3.4, 3.0), WAX)
    m.pop()
    return m


def chain():
    m = Model()
    m.box((0, 40, -1), (3.4, 2.4, 1.2), DARK_IRON, round=0.8)
    for i in range(6):
        y = 35 - i * 5.4
        side = i % 2
        m.ring((math.sin(i * 0.8) * 0.8, y, 1.4), 2.9 if not side else 2.6, 1.1, IRON, rot=(90, 90 if side else 0, 0))
    m.ring((0.4, 3.6, 1.6), 4.2, 1.4, IRON, rot=(90, 0, 0))
    return m


def _outdoors(local, _model, _part):
    """O céu com uma nuvem, do lado de fora de uma janela."""
    x, y = local[:, 0], local[:, 2]
    cloud = ((x + 3) / 6) ** 2 + ((y - 4) / 2.6) ** 2 < 1
    cloud |= ((x - 1) / 4) ** 2 + ((y - 3) / 3.0) ** 2 < 1
    return {"sky_floor": cloud}, np.where(cloud, 0.34, -y * 0.012).astype(np.float32)


OUTDOORS = Material("blue", glow=0.68, paint=_outdoors)


def kennel_bars():
    m = Model()
    with m.push((0, 18, -3.4), (90, 0, 0)):
        m.box((0, 0, 0), (15, 1, 15), OUTDOORS)
    for x in (-10, -3.4, 3.4, 10):
        m.limb((x, 4, 0), (x, 32, 0), 1.6, 1.6, IRON)
    for y in (4, 32):
        m.box((0, y, 0.4), (16.4, 2.2, 2), DARK_IRON, round=0.8)
        for x in (-13.6, 13.6):
            m.ball((x, y, 2.4), 1.2, IRON)
    return m


def gear(size=15.0, turn=0.0):
    """Engrenagem de parede. turn é quanto ela já girou, em graus."""
    m = Model()
    brass = Material("gold", gloss=0.3, shift=-0.12)
    with m.push((0, 18, 0), (90, 0, 8)), m.push(rot=(0, turn, 0)):
        m.cylinder((0, 0, 0), size * 0.74, 1.8, brass, round=0.6)
        m.cylinder((0, 1.6, 0), size * 0.50, 1.4, Material("gold", shift=-0.3), round=0.4)
        for i in range(8):
            a = i * math.tau / 8
            m.box((math.cos(a) * size * 0.84, 0, math.sin(a) * size * 0.84), (2.6, 1.8, 2.4), brass, rot=(0, -math.degrees(a), 0), round=0.5)
        for i in range(4):
            a = i * math.tau / 4 + 0.4
            m.limb((0, 2.0, 0), (math.cos(a) * size * 0.62, 2.0, math.sin(a) * size * 0.62), 1.6, 1.4, brass)
        m.cylinder((0, 2.4, 0), 3.4, 2.2, IRON, round=0.8)
    return m


def window():
    """Janela redonda com o céu do lado de fora."""
    m = Model()
    with m.push((0, 18, 0), (90, 0, 0)):
        m.cylinder((0, -1, 0), 12.4, 1.0, OUTDOORS)
        m.ring((0, 0.4, 0), 12.8, 2.7, WOOD)
    m.limb((0, 7, 1), (0, 29, 1), 1.3, 1.3, DARK_WOOD)
    m.limb((-11, 18, 1), (11, 18, 1), 1.3, 1.3, DARK_WOOD)
    return m


def pennants(wind=None):
    """Bandeirolas numa corda. wind, de 0 a 1, faz cada uma tremular no vento."""
    m = Model()
    colors = ("red", "gold", "teal", "purple", "orange")
    for i in range(12):
        a, b = i / 12, (i + 1) / 12
        drop = lambda t: 28 - 26 * t * (1 - t)
        m.limb((-22 + 44 * a, drop(a), 0), (-22 + 44 * b, drop(b), 0), 0.9, 0.9, ROPE)
    for i, color in enumerate(colors):
        t = (i + 0.5) / 5
        x, y = -22 + 44 * t, 28 - 26 * t * (1 - t)
        cloth = Material(color, shift=0.08, contrast=0.8)
        for j in range(7):
            blown = 0.0 if wind is None else 1.9 * j / 6 * math.sin(math.tau * (wind - 0.09 * j + 0.23 * i))
            m.box((x + blown, y - 1.6 - j * 1.7, 0.6), (3.9 - j * 0.55, 1.1, 0.7), cloth)
    m.ball((-22, 28, 0.4), 1.6, GOLD)
    m.ball((22, 28, 0.4), 1.6, GOLD)
    return m


def _day_and_night(local, _model, _part):
    """O céu do mostrador: o dia de um lado e a noite, com estrelas, do outro."""
    x, y = local[:, 0], -local[:, 2]
    day = y > 0
    stars = np.zeros(len(x), bool)
    for sx, sy in ((-9.4, -2.6), (-6.4, -8.6), (6.4, -8.6), (9.4, -2.6)):
        stars |= np.abs(x - sx) + np.abs(y - sy) < 1.1
    tone = np.where(day, 0.36 - y * 0.014, np.where(stars, 0.4, -0.16))
    return {"sky": day, "gold": stars}, tone.astype(np.float32)


def _crescent(local, _model, _part):
    x, y = local[:, 0], local[:, 1]
    dark = np.hypot(x - 1.9, y - 0.9) < 3.4
    return {"blue": dark}, np.where(dark, -0.62, 0.0).astype(np.float32)


def _blaze(local, _model, _part):
    core = np.hypot(local[:, 0], local[:, 1]) < 2.7
    return {}, np.where(core, 0.16, 0.0).astype(np.float32)


def dial(turn=0.0):
    """Mostrador do dia e da noite. O disco do céu dá a volta, com o sol na metade
    clara e a lua na escura, e o ponteiro do alto da moldura diz a hora."""
    m = Model()
    sky = Material("blue", glow=0.42, paint=_day_and_night)
    sun, moon = Material("gold", glow=0.72, paint=_blaze), Material("bone", glow=0.84, paint=_crescent)
    with m.push((0, 18, 0), (0, 0, -360 * turn)):
        m.cylinder((0, 0, -0.8), 14.2, 1.0, sky, rot=(90, 0, 0))
    a = turn * math.tau
    for way, body in ((1, sun), (-1, moon)):
        m.ball((math.sin(a) * 7.6 * way, 18 + math.cos(a) * 7.6 * way, 1.6), (4.4, 4.4, 1.4), body)
    m.ring((0, 18, 0.4), 14.6, 2.0, GOLD, rot=(90, 0, 0))
    m.ball((0, 18, 1.8), 1.8, GOLD)
    m.limb((0, 33.0, 2.4), (0, 28.6, 2.4), 2.2, 0.6, Material("red", gloss=0.6))
    return m


def chime(wind=None):
    """Sino de vento: cinco tubos numa trave. wind, de 0 a 1, balança um depois do
    outro."""
    m = Model()
    m.ring((0, 34.6, 2), 1.5, 0.6, GOLD, rot=(90, 0, 0))
    m.limb((-11.6, 31, 2), (11.6, 31, 2), 1.7, 1.7, grain("wood", -0.02, axis=0))
    for x in (-12.2, 12.2):
        m.ball((x, 31, 2), 2.0, GOLD)
    for i, long in enumerate((12.0, 15.5, 19.0, 15.5, 12.0)):
        swing = 0.0 if wind is None else 0.15 * math.sin(math.tau * (wind - 0.13 * i))
        way = np.array([math.sin(swing), -math.cos(swing), 0.0])
        top = np.array([-8.6 + 4.3 * i, 29.4, 2.4])
        m.limb(top, top + way * 2.4, 0.5, 0.5, ROPE)
        m.limb(top + way * 3.4, top + way * (3.4 + long), 1.45, 1.45, GOLD if i % 2 else STEEL)
    return m


def lantern():
    m = Model()
    m.push(scale=1.16)
    m.limb((0, 34, -1), (0, 34, 7), 1.5, 1.4, IRON)
    m.box((0, 32, -1.4), (2.6, 4.6, 1), DARK_IRON, round=0.6)
    _lamp(m, 0, 7)
    m.pop()
    return m


def ceiling_lamp():
    """O lampião pendurado no teto da mina, com a corrente que sobe dele."""
    m = Model()
    m.push(scale=1.16)
    _lamp(m, 0, 0)
    # Um elo de frente, um de lado, até sumir no escuro do teto.
    for i in range(9):
        y, iron = 34.6 + i * 3.6, IRON if i < 4 else DARK_IRON
        m.limb((0, y - 1.0, 0), (0, y + 1.0, 0), 0.7 if i % 2 else 1.6, 0.7 if i % 2 else 1.6, iron)
    m.pop()
    return m


def _lamp(m, x, z):
    m.ring((x, 30.6, z), 2.4, 0.8, IRON, rot=(90, 0, 0))
    m.cylinder((x, 26.4, z), 5.4, 1.6, IRON, top=2.4, round=0.6)
    m.cylinder((x, 19.4, z), 4.6, 5.6, Material("fire", glow=0.70), round=1.6)
    m.ball((x, 18.0, z + 2.4), (2.2, 3.6, 2.6), Material("fire", glow=0.95))
    for a in range(4):
        t = math.radians(45 + a * 90)
        post = x + math.cos(t) * 4.8, z + math.sin(t) * 4.8
        m.limb((post[0], 13.6, post[1]), (post[0], 25.4, post[1]), 0.8, 0.8, IRON)
    m.cylinder((x, 12.8, z), 5.2, 1.6, IRON, round=0.6)


def beam():
    """Escora da mina: dois postes, a trave e os pregos."""
    m = Model()
    post = grain("wood", -0.10)
    for x in (-16.5, 16.5):
        m.box((x, 20, 1), (4.2, 20, 3), post, round=1.0)
        m.limb((x * 0.94, 27, 2.6), (x * 0.40, 37, 3), 2.3, 2.3, post)
    m.box((0, 42, 2.4), (23, 4.8, 3.6), grain("wood", -0.06, axis=0), round=1.0)
    for x in (-16.5, 16.5):
        m.ball((x, 42, 6.2), 1.5, IRON)
    return m


# ------------------------------------------------------------------ no chão


def bone(m, a, b, r=1.5):
    m.limb(a, b, r, r, BONE)
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.cross(d, [0, 1, 0])
    side /= max(1e-6, np.linalg.norm(side))
    for end, way in ((a, -1), (b, 1)):
        for s in (-1, 1):
            m.ball(end + d * way * 0.8 + side * s * 1.5, r * 1.25, BONE)


def bones_pile():
    """Caveira e costelas velhas, enterradas até a metade numa fresta do piso.

    Ficam nos três tons escuros da rampa. O creme é só do ossinho que devolve vida.
    """
    m = Model()
    with m.push((-8.0, -1.0, 0), (0, 0, -10)):
        m.ball((0, 4.0, 0), (6.2, 5.2, 6.0), OLD_BONE)
        m.ball((0, 1.4, 2.4), (4.6, 4.0, 4.4), OLD_BONE, blend=1.4)
        m.stamp((0, 5.0, 5.4), ["kk.kk", "kk.kk", "..k..", "k.k.k"], {"k": CREVICE}, (0, 0.1, 1), depth=7)
    for x, radius in ((4.4, 6.6), (9.2, 6.0), (13.4, 4.8)):
        m.ring((x, 0, 0), radius, 1.0, OLD_BONE, rot=(90, 62, 0))
    m.hole = 0.0
    return m


def rock(m, at, size, material, seed=0):
    """Pedra assentada no chão. A grande tem uma lasca encostada."""
    x, y, z = at
    r = np.random.default_rng(seed)
    sizes = [(0, 0, size)]
    if size >= 10:
        side = r.choice((-1, 1))
        sizes.append((side * size * 0.95, size * 0.5, size * r.uniform(0.40, 0.55)))
    for right, front, s in sizes:
        half = r.uniform(0.90, 1.12, 3) * s * (1.12, 0.96, 1.0)
        turn = r.uniform(-20, 20), r.uniform(0, 360), r.uniform(-20, 20)
        m.stone((x + right, y + half[1] * 0.62, z + front), half, material, turn, half[1] * 0.62)


def rubble():
    m = Model()
    stone = Material("stone_wall", shift=0.06)
    rock(m, (-7, 0, 1), 6.4, stone, 1)
    rock(m, (5, 0, -2), 5.4, stone, 2)
    rock(m, (11, 0, 5), 3.4, stone, 3)
    rock(m, (0, 0, 7), 2.8, stone, 5)
    return m


def tuft(m, at, height=9.0, count=7, seed=0, material=GRASS, spread=4.0):
    r = np.random.default_rng(seed)
    for i in range(count):
        a = r.uniform(0, math.tau)
        lean = r.uniform(0.2, 1.0)
        base = (at[0] + math.cos(a) * 1.4, at[1], at[2] + math.sin(a) * 1.4)
        tip = (at[0] + math.cos(a) * spread * lean, at[1] + height * (1.15 - lean * 0.4), at[2] + math.sin(a) * spread * lean)
        m.limb(base, tip, 1.5, 0.5, material)


def grass_tuft():
    """Moita baixa de capim: lâminas em leque, as de trás mais altas."""
    m = Model()
    back, front = Material("green", shift=0.02), Material("green", shift=0.20)
    for row, (count, reach, height, z, blade) in enumerate(((5, 11.0, 18, -3, back), (6, 14.0, 13, 1, front), (3, 6.5, 9, 5, front))):
        for i in range(count):
            u = i / (count - 1) * 2 - 1
            tall = height * (1 - 0.42 * u * u) * (1.0 if (i + row) % 2 else 0.86)
            m.limb((u * reach * 0.42, 0, z), (u * reach, tall, z + 1), 3.0, 0.7, blade)
    m.ball((6.4, 9.0, 6), 1.8, Material("gold", shift=0.15))
    return m


def dog_bowl():
    """Tigela de ração, de esmalte gasto: o vermelho vivo é dos corações."""
    m = Model()
    m.cylinder((0, 3, 0), 11, 3.2, Material("wine", gloss=0.2, shift=-0.12), top=8.6, round=1.0)
    m.cylinder((0, 5.6, 0), 7.4, 1.0, Material("brown", shift=-0.14), round=0.4)
    for x, z in ((-3, 1), (2, 2), (0, -2), (4, -1), (-1, 3)):
        m.ball((x, 6.8, z), 1.7, Material("tan", shift=-0.14))
    m.stamp((0, 2.6, 10.4), ["www.www", ".wwwww.", "www.www"], {"w": palette.RAMPS["bone"][2]}, (0, 0.3, 1), depth=5)
    return m


def flour_sack():
    m = Model()
    m.ball((0, 9, 0), (10, 10, 7.6), SACK)
    m.ball((0, 4, 0), (10.6, 5.4, 8), SACK, blend=4)
    m.limb((0, 17, 0), (0, 23, 0), 3.0, 5.0, SACK, blend=2)
    m.ring((0, 18.6, 0), 3.4, 1.2, ROPE)
    m.stamp((0, 8, 7.4), ["..w..", "w.w.w", ".www.", "..w..", "..w.."], {"w": "#80431f"}, depth=6)
    m.ball((9, 0.4, 7), (6, 1.4, 3), Material("bone", shift=0.2))
    return m


def ore():
    m = Model()
    stone = Material("mine_wall", shift=0.08)
    rock(m, (-3, 0, 0), 10, stone, 11)
    rock(m, (9, 0, 3), 6, stone, 12)
    for x, y, z, r in ((-6, 9, 6, 2.6), (0, 6, 9, 2.0), (-10, 5, 6, 1.8), (9, 5.4, 8, 2.0), (3, 11, 4, 1.7)):
        m.ball((x, y, z), r, GOLD)
    return m


def pickaxe():
    """Picareta esquecida, encostada num monte de pedra."""
    m = Model()
    stone = Material("mine_wall", shift=0.10)
    rock(m, (-6, 0, -1), 8.4, stone, 14)
    rock(m, (6, 0, 0), 6.4, stone, 15)
    rock(m, (13, 0, 4), 3.4, stone, 16)
    m.ball((-9.4, 6.6, 6.6), 1.9, GOLD)
    m.ball((9.4, 4.4, 6.2), 1.6, GOLD)
    with m.push((5.0, 0.8, 9.0), (-10, 0, 20)):
        m.limb((0, 0, 0), (0, 27.0, 0), 1.9, 1.6, grain("wood", 0.06))
        for side in (-1, 1):
            m.limb((0, 26.0, 0), (side * 7.0, 25.2, 0), 2.1, 1.8, STEEL, blend=1)
            m.limb((side * 7.0, 25.2, 0), (side * 12.4, 21.0, 0), 1.8, 0.7, STEEL, blend=1)
        m.box((0, 26.0, 0), (2.4, 2.6, 2.3), IRON, round=0.6)
    return m
