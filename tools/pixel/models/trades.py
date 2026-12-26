"""O trabalho dos gatos do moinho, da torre e da mina: fiar, sovar, olhar o céu, fundir e
pesar o ouro. Peças grandes, como as de furniture.py. t, de 0 a 1, é o ponto do laço das que
se mexem."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .furnishings import blaze, bricks
from .furniture import HOLLOW, aged
from .pastimes import _path
from .props import DARK_IRON, GOLD, IRON, OLD_BRASS, RED, ROPE, SACK, STEEL, grain, rock

# -------------------------------------------------------------- moinho

WOOL = Material("bone", shift=0.10, contrast=0.8)


def _yarn(ramp, shift=0.02):
    """Novelo: as voltas do fio, cruzadas."""

    def paint(local, _model, _part):
        x, y, z = local.T
        over = np.sin(np.arctan2(y, x) * 3 + z) > 0
        wave = np.where(over, np.sin((x + y * 0.6) * 2.3), np.sin((y - x * 0.7) * 2.3))
        return {}, np.where(wave > 0.35, -0.16, 0.03).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def spinning_wheel(t=0.0):
    """Roda de fiar, com a lã na roca e o cesto de novelos que nenhum gato largou inteiro."""
    m = Model()
    oak, pale = grain("wood", -0.02), grain("wood", 0.10)
    with m.push((-1.0, 17.0, -2), (0, 0, -7)):
        m.box((0, 0, 0), (25.0, 2.2, 6.6), grain("wood", 0.02, axis=0), round=0.9)
    for a, b in (((18.0, 13.0, 3), (24.0, 0, 8)), ((18.0, 13.0, -6), (24.0, 0, -11)), ((-20.0, 18.0, -2), (-28.0, 0, -1))):
        m.limb(a, b, 2.0, 2.5, oak)
    # A roda, entre os dois montantes.
    spin = 45.0 * t
    m.limb((13.0, 15.0, -7), (13.0, 42.0, -6), 2.0, 1.7, oak)
    with m.push((13.0, 39.0, -1.0), (90, 0, 0)), m.push(rot=(0, spin, 0)):
        m.ring((0, 0, 0), 21.0, 2.5, Material("wood", shift=0.06, gloss=0.3))
        m.ring((0, 1.6, 0), 21.0, 1.3, Material("wood", shift=-0.16))
        for i in range(8):
            a = math.tau * i / 8
            way = (math.cos(a), 0, math.sin(a))
            m.limb((0, 0, 0), (way[0] * 20.0, 0, way[2] * 20.0), 1.0, 1.0, pale)
            m.limb((way[0] * 8.0, 0, way[2] * 8.0), (way[0] * 14.0, 0, way[2] * 14.0), 1.9, 1.3, pale)
        m.cylinder((0, 0.6, 0), 4.4, 2.6, oak, round=0.8)
        m.cylinder((0, 3.4, 0), 2.6, 1.0, GOLD, round=0.5)
    m.limb((13.0, 14.0, 5), (13.0, 41.0, 4), 1.9, 1.6, oak)
    m.ball((13.0, 42.6, 4), 2.4, GOLD)
    # O fuso, com a correia que vem da roda.
    for x in (-21.0, -10.0):
        m.limb((x, 18.0, -1), (x, 38.0, -1), 1.7, 1.5, oak)
        m.ball((x, 39.6, -1), 2.0, oak)
    with m.push((-15.6, 33.0, -1), (0, 0, 90)):
        m.cylinder((0, 0, 0), 4.2 + 0.2 * math.sin(math.tau * t), 4.0, WOOL, round=0.8)
        for end in (-4.6, 4.6):
            m.cylinder((0, end, 0), 5.4, 0.8, pale, round=0.4)
    m.limb((11.0, 60.4, 0), (-10.6, 38.4, 0.6), 0.6, 0.6, ROPE)
    m.limb((9.0, 18.0, 1), (-10.6, 28.6, 0.6), 0.6, 0.6, ROPE)
    # A roca, com a nuvem de lã amarrada de vermelho.
    m.limb((-26.0, 18.0, -4), (-27.0, 56.0, -4), 1.6, 1.4, oak)
    for x, y, z, r in ((-29.6, 50.0, -3, 5.4), (-24.0, 50.6, -2, 5.6), (-31.0, 56.4, -3, 5.4), (-25.6, 56.6, 0, 5.8), (-21.6, 56.0, -4, 4.6), (-28.6, 62.0, -2, 5.2), (-23.6, 62.0, -3, 4.8), (-26.4, 66.4, -3, 4.0)):
        m.ball((x, y, z), r, WOOL, blend=0.6)
    m.ring((-27.0, 49.0, -3.0), 5.9, 1.4, RED, rot=(6, 0, 0))
    m.limb((-23.0, 47.0, 1.0), (-15.6, 37.0, 1.6), 0.7, 0.6, WOOL)
    # O cesto e o novelo que fugiu.
    with m.push((-12.0, 0, 13.0)):

        def weave(local, _model, _part):
            a = np.degrees(np.arctan2(local[:, 0], local[:, 2])) + 360
            row = np.floor((local[:, 1] + 100) / 2.8)
            over = np.sin(np.radians(a * 9) + (row % 2) * math.pi)
            return {}, np.where((local[:, 1] + 100) % 2.8 < 0.8, -0.22, np.where(over > 0.2, 0.06, -0.10)).astype(np.float32)

        m.cylinder((0, 5.0, 0), 9.6, 5.0, Material("tan", shift=0.0, paint=weave), top=12.0, round=0.8)
        for x, y, z, r, ramp in ((-6.4, 12.4, 1.0, 5.8, "red"), (5.6, 12.4, 2.0, 5.8, "teal"), (0, 16.0, -3.4, 5.6, "purple"), (-0.4, 11.0, 6.0, 5.0, "gold")):
            m.ball((x, y, z), r, _yarn(ramp))
        m.ring((0, 10.0, 0), 12.2, 1.5, Material("tan", shift=0.06, paint=weave))
    m.ball((31.0, 4.8, 12.0), 5.0, _yarn("orange", 0.06))
    _path(m, [(27.0, 1.4, 14.0), (21.0, 0.8, 17.0), (15.0, 0.9, 14.0), (9.0, 0.8, 16.0)], 0.9, 0.7, Material("orange", shift=0.10))
    return m


def weather_cat(t=0.0):
    """Cata-vento de telhado, guardado no moinho: a gata de ferro procura o vento."""
    m = Model()
    m.box((0, 3.0, 0), (15.0, 3.0, 10.0), grain("wood", -0.10, axis=0), round=0.8)
    m.box((0, 7.4, 0), (10.0, 1.6, 7.0), grain("wood", 0.04, axis=0), round=0.7)
    m.limb((0, 8.0, 0), (0, 46.0, 0), 2.2, 1.7, IRON)
    for side in (-1, 1):
        _path(m, _path_scroll(side), 1.3, 1.1, IRON)
    m.ball((0, 28.0, 0), 3.2, GOLD)
    for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m.limb((0, 28.0, 0), (x * 15.0, 28.0, z * 15.0), 1.2, 1.1, IRON)
        m.ball((x * 16.4, 28.0, z * 16.4), 2.4, GOLD)
    m.ball((0, 41.0, 0), 2.6, GOLD)
    with m.push((0, 0, 0), (0, 14 + 38 * math.sin(math.tau * t), 0)):
        iron = Material("iron", gloss=0.5, shift=-0.02)
        m.limb((-21.0, 46.0, 0), (19.0, 46.0, 0), 1.4, 1.4, GOLD)
        m.limb((18.0, 46.0, 0), (25.0, 46.0, 0), 4.0, 0.5, GOLD)
        for rise in (-1, 1):
            m.limb((-17.0, 46.0, 0), (-23.0, 46.0 + rise * 4.4, 0), 1.6, 1.2, RED)
        # A gata anda na flecha, de rabo em pé.
        m.limb((-8.0, 56.4, 0), (6.0, 56.0, 0), 4.4, 4.2, iron, blend=2)
        for x, lean in ((-9.0, -1.6), (-5.4, 1.4), (4.0, -1.0), (7.6, 1.8)):
            m.limb((x, 54.0, 0), (x + lean, 47.0, 0), 2.0, 1.5, iron, blend=1)
        m.limb((6.4, 58.0, 0), (11.0, 62.0, 0), 3.6, 3.4, iron, blend=2)
        m.ball((12.6, 62.6, 0), (5.0, 4.6, 3.8), iron, blend=1)
        for x in (10.0, 15.0):
            m.limb((x, 65.2, 0), (x + (x - 12.6) * 0.3, 70.0, 0), 2.0, 0.6, iron, blend=1)
        _path(m, [(-11.0, 58.0, 0), (-16.0, 61.0, 0), (-17.0, 66.0, 0), (-13.4, 69.0, 0)], 1.8, 1.3, iron, blend=1)
        m.ball((14.4, 63.2, 3.4), 0.9, GOLD)
    return m


def _path_scroll(side):
    """A voluta de ferro que escora a haste."""
    return [(side * 9.0, 9.0, 0), (side * 9.6, 15.0, 0), (side * 6.0, 19.4, 0), (side * 1.6, 22.0, 0)]


def _biscuit(m, x, y, z, lean):
    """Biscoito de osso, de frente para quem olha."""
    baked = Material("orange", shift=0.12)
    with m.push((x, y, z), (0, 0, lean)):
        m.limb((-3.4, 0, 0), (3.4, 0, 0), 1.4, 1.4, baked)
        for side in (-1, 1):
            for rise in (-1, 1):
                m.ball((side * 4.2, rise * 1.5, 0), 1.7, baked)


def dough_table():
    """Mesa do padeiro: a massa com o rolo, a que cresce na tigela e os biscoitos de osso na
    assadeira."""
    m = Model()
    oak = grain("wood", -0.08)
    for x in (-31.0, 31.0):
        for z in (-9.0, 10.0):
            m.box((x, 11.4, z), (2.6, 11.4, 2.6), oak, round=0.7)
    m.box((0, 5.0, 0), (30.0, 1.4, 10.0), grain("wood", -0.02, axis=0), round=0.5)
    m.box((0, 18.0, -10.0), (30.0, 4.0, 1.0), Material("wood", shift=-0.26))
    m.box((0, 24.4, 0), (36.0, 2.4, 14.0), grain("wood", 0.06, axis=0), round=0.8)
    # Embaixo, os sacos de farinha e o cesto de ovos.
    for x, size, lean in ((-20.0, 0.78, 6), (-4.0, 0.72, -7)):
        with m.push((x, 5.4, 3.0), (0, 0, lean), size):
            m.ball((0, 6.0, 0), (11.4, 8.4, 9.0), SACK)
            m.limb((0, 12.0, 0), (0, 17.0, 0), 3.0, 5.0, SACK, blend=2)
            m.ring((0, 13.4, 0), 3.4, 1.2, ROPE)
    m.cylinder((17.0, 9.0, 4.0), 7.0, 3.4, Material("tan", shift=0.02), top=9.6, round=0.8)
    for x, z in ((-4.6, 1.0), (0.4, 4.0), (4.8, 0.4), (0, -2.0)):
        m.ball((17.0 + x, 13.4, 4.0 + z), (3.0, 3.6, 3.0), Material("bone", shift=0.10))

    def checkered(local, _model, _part):
        white = (np.floor((local[:, 0] + 60) / 3.2) + np.floor((local[:, 1] - local[:, 2] + 60) / 3.2)) % 2 == 0
        return {"bone": white}, np.where(white, 0.06, 0.0).astype(np.float32)

    # O pano xadrez, a tigela e a massa que passou da borda.
    cloth = Material("red", shift=0.0, paint=checkered)
    m.box((-21.0, 27.0, 1.0), (10.4, 0.7, 13.4), cloth)
    m.box((-21.0, 20.0, 15.0), (10.4, 6.6, 0.8), cloth)
    dough = Material("bone", shift=0.08, contrast=0.8)
    blue = Material("blue", gloss=0.5, shift=-0.04)
    m.cylinder((-21.0, 33.0, 1.0), 6.0, 5.4, blue, top=11.4, round=0.8)
    m.ring((-21.0, 38.0, 1.0), 11.2, 1.3, Material("blue", gloss=0.5, shift=0.14))
    m.ball((-21.0, 39.0, 1.0), (10.4, 7.4, 9.6), dough)
    m.limb((-15.0, 41.0, -2), (-8.0, 54.0, -4), 1.6, 1.8, grain("wood", 0.10))
    # A massa aberta e o rolo.
    m.ball((5.0, 27.2, 6.0), (12.4, 2.4, 8.0), dough)
    with m.push((5.0, 31.6, 5.0), (0, -10, 90)):
        m.cylinder((0, 0, 0), 4.0, 8.4, grain("wood", 0.18), round=0.8)
        for end in (-1, 1):
            m.limb((0, end * 8.4, 0), (0, end * 13.4, 0), 1.7, 2.2, Material("red", shift=0.0, gloss=0.4))
    # A assadeira em pé, com os biscoitos de osso.
    with m.push((24.6, 36.6, -6.0), (-16, 0, 0)):
        m.box((0, 0, 0), (11.4, 10.0, 0.9), IRON, round=0.6)
        m.box((0, 0, 0.8), (9.6, 8.2, 0.6), DARK_IRON, round=0.4)
        for x, y, lean in ((-3.6, 3.0, 50), (3.8, -2.4, 50)):
            _biscuit(m, x, y, 2.0, lean)
    return m


def loom(t=0.0):
    """Tear armado, com o pano pela metade. A lançadeira corre entre os fios, que são riscados
    depois do desenho."""
    m = Model()
    oak = grain("wood", -0.06)
    for side in (-1, 1):
        m.box((side * 34.0, 33.6, -4), (2.8, 33.6, 3.0), oak, round=0.8)
        m.box((side * 34.0, 14.0, 7), (2.6, 14.0, 2.6), oak, round=0.7)
        m.box((side * 34.0, 2.2, 2), (3.4, 2.2, 11.0), grain("wood", -0.14, axis=2), round=0.7)
        m.box((side * 34.0, 27.0, 2), (2.2, 1.8, 8.0), oak, round=0.6)
        m.ball((side * 34.0, 68.4, -4), 2.6, GOLD)
    m.box((0, 65.0, -4), (37.0, 2.6, 3.4), grain("wood", 0.04, axis=0), round=0.8)
    m.limb((-31.0, 8.0, 0), (31.0, 8.0, 0), 2.0, 2.0, grain("wood", -0.14, axis=0))
    # O pano desce e se enrola no cilindro da frente.
    m.limb((-33.0, 14.0, 8), (33.0, 14.0, 8), 4.8, 4.8, grain("wood", 0.02, axis=0))
    m.limb((-26.0, 14.4, 8.4), (26.0, 14.4, 8.4), 5.8, 5.8, Material("teal", shift=-0.10))
    with m.push((0, 28.0, 5.0), (-14, 0, 0)):
        m.box((0, 0, 0), (28.0, 11.4, 0.8), Material("teal", shift=0.0, paint=_weft))
    # O pente bate o fio nas duas pontas da corrida, e a lançadeira vai e volta.
    beat = max(0.0, math.cos(2 * math.tau * t)) ** 6
    y = 46.0 - 5.0 * beat
    m.box((0, y, 1.6), (31.0, 1.8, 1.8), grain("wood", 0.12, axis=0), round=0.7)
    m.box((0, y + 8.0, 0.6), (31.0, 1.4, 1.4), grain("wood", 0.06, axis=0), round=0.6)
    x = -math.cos(math.tau * t) * 20.0
    m.ball((x, 41.4, 4.4), (7.0, 1.9, 2.4), Material("red", gloss=0.5, shift=0.04))
    m.ball((x, 42.4, 6.0), (3.2, 1.2, 1.4), Material("gold", shift=0.14))
    return m


def _weft(local, _model, _part):
    """A trama do pano: a fila de peixes entre duas barras em ziguezague."""
    x, y = local[:, 0], local[:, 1]
    along = (x + 56) % 14.0 - 7.0
    fish = ((along + 1.0) / 4.4) ** 2 + ((y - 0.4) / 2.9) ** 2 < 1
    fish |= (along > 2.6) & (along < 6.0) & (np.abs(y - 0.4) < (along - 2.2) * 0.8)
    eye = np.hypot(along + 3.0, y - 1.0) < 0.8
    wave = np.abs((x + 60) % 6.0 - 3.0)
    zigzag = np.abs(np.abs(y - 0.4) - 5.0 - wave * 0.7) < 0.8
    edge = np.abs(y - 0.4) > 8.8
    return {"gold": fish & ~eye, "bone": zigzag, "red": edge}, np.where(edge, -0.02, np.where(fish | zigzag, 0.06, 0.0)).astype(np.float32)


def cuckoo_clock(t=0.0):
    """Cuco do moinho: o pêndulo é um peixe, e quem sai pela portinha é uma gata."""
    m = Model()
    case, roof = grain("wood", -0.06), grain("wood", -0.22, axis=0)
    m.box((0, 26.0, 0), (9.6, 9.0, 4.4), case, round=0.6)
    m.box((0, 34.6, 0), (6.6, 6.6, 4.0), case, rot=(0, 0, 45), round=0.5)
    for side in (-1, 1):
        m.box((side * 7.4, 37.6, 0.8), (10.4, 1.6, 6.4), roof, rot=(0, 0, -side * 45), round=0.6)
        m.ball((side * 14.4, 30.6, 0.8), (1.9, 1.9, 5.0), GOLD)
    m.ball((0, 45.4, 0.8), (2.2, 2.2, 2.6), GOLD)
    m.box((0, 17.0, 1.0), (11.4, 1.3, 5.6), roof, round=0.6)
    # O mostrador e os ponteiros.
    with m.push((0, 24.6, 4.6), (90, 0, 0)):
        m.cylinder((0, 0, 0), 6.4, 0.8, GOLD, round=0.4)
        m.cylinder((0, 0.8, 0), 5.2, 0.6, Material("bone", shift=0.12, contrast=0.6))
    m.limb((0, 24.6, 6.4), (0, 28.6, 6.4), 0.7, 0.6, HOLLOW)
    m.limb((0, 24.6, 6.4), (2.8, 23.4, 6.4), 0.7, 0.6, HOLLOW)
    # A portinha abre na metade do laço.
    out = max(0.0, min(1.0, 2.6 * math.sin(math.tau * t - 0.5)))
    m.box((0, 36.0, 4.2), (3.7, 3.4, 0.8), HOLLOW)
    if out > 0.05:
        for side in (-1, 1):
            m.box((side * 4.8, 36.0, 5.4), (1.3, 3.4, 0.7), Material("red", shift=0.04), round=0.3)
        fur = Material("orange", shift=0.04)
        with m.push((0, 35.4, 3.0 + 5.0 * out)):
            m.ball((0, 0, 0), (3.6, 3.1, 3.0), fur)
            for side in (-1, 1):
                m.limb((side * 2.0, 1.6, 0), (side * 3.0, 4.2, -0.4), 1.5, 0.5, fur, blend=0.6)
                m.stamp((side * 1.6, 0.6, 2.8), ["k"], {"k": palette.INK}, (side * 0.2, 0, 1), depth=6)
            m.stamp((0, -1.2, 3.0), ["p"], {"p": palette.RAMPS["pink"][2]}, depth=6)
    else:
        for side in (-1, 1):
            m.box((side * 1.8, 36.0, 5.0), (1.6, 3.2, 0.7), Material("red", shift=0.04), round=0.3)
    # Os pesos de pinha e o pêndulo.
    for side, y in ((-1, 6.0), (1, 9.0)):
        m.limb((side * 6.8, 16.0, 1), (side * 6.8, y + 3.0, 1), 0.6, 0.6, IRON)
        m.ball((side * 6.8, y, 1), (1.9, 3.4, 1.9), Material("brown", shift=0.06))
    with m.push((0, 17.0, 2.0), (0, 0, 17 * math.sin(2 * math.tau * t))):
        m.limb((0, 0, 0), (0, -8.0, 0), 0.7, 0.7, GOLD)
        m.ball((0, -11.4, 0), (2.8, 4.0, 1.2), GOLD)
        for side in (-1, 1):
            m.limb((0, -8.6, 0), (side * 2.0, -6.6, 0), 1.0, 0.7, GOLD)
    return m


# ---------------------------------------------------------------- torre


def orrery(t=0.0):
    """Planetário de mesa: os planetas dão a volta no sol, os de dentro mais depressa."""
    m = Model()
    marble = aged("sky_wall", 0.20, seed=1.2)
    m.box((0, 2.6, 0), (16.0, 2.6, 10.6), marble, round=0.8)
    m.cylinder((0, 6.8, 0), 9.4, 1.8, GOLD, round=0.8)
    m.cylinder((0, 14.4, 0), 5.0, 6.4, marble, top=4.0)
    m.cylinder((0, 21.6, 0), 3.6, 1.4, GOLD, top=6.4, round=0.5)
    # O aro do zodíaco, parado, de esmalte azul com as estrelas de ouro.
    m.ring((0, 27.0, 0), 35.0, 1.9, Material("blue", gloss=0.6, shift=-0.12, paint=_zodiac))
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        m.limb((math.cos(a) * 5.0, 22.4, math.sin(a) * 5.0), (math.cos(a) * 34.0, 26.6, math.sin(a) * 34.0), 1.2, 1.1, GOLD)
    m.limb((0, 22.0, 0), (0, 45.0, 0), 1.6, 1.4, GOLD)
    # Duas hastes, cada uma com um planeta em cada ponta.
    sweep = math.tau * t
    for level, turn, ends in ((36.0, sweep + 0.6, ((24.0, "earth"), (-25.0, "rings"))), (31.0, 2 * sweep + 2.2, ((14.0, "red"), (-13.0, "moon")))):
        way = np.array([math.cos(turn), 0.0, -math.sin(turn)])
        for reach, kind in ends:
            at = way * reach + np.array([0, level, 0])
            m.limb((0, level, 0), at, 1.1, 1.0, GOLD)
            _planet(m, at + np.array([0, 8.0 if abs(reach) > 20 else 5.6, 0]), kind, at)
    # O sol.
    sun = Material("gold", glow=0.74, paint=lambda p, _m, _i: ({}, np.where(np.hypot(p[:, 0] + 2, p[:, 1] - 2) < 4.4, 0.16, 0.0).astype(np.float32)))
    for i in range(10):
        a = math.tau * i / 10
        long = 14.6 if i % 2 else 12.4
        m.limb((math.cos(a) * 7.0, 52.0 + math.sin(a) * 7.0, -1), (math.cos(a) * long, 52.0 + math.sin(a) * long, -1), 2.0, 0.6, GOLD)
    m.ball((0, 52.0, 0), 8.6, sun)
    return m


def _zodiac(local, _model, _part):
    a = np.degrees(np.arctan2(local[:, 2], local[:, 0])) + 360
    star = np.abs(a % 30.0 - 15.0) < 2.0
    return {"gold": star}, np.where(star, 0.30, 0.0).astype(np.float32)


def _planet(m, at, kind, root):
    m.limb(root, at, 0.8, 0.8, GOLD)
    if kind == "earth":
        m.ball(at, 5.6, Material("blue", gloss=0.6, shift=0.06, paint=lambda p, _m, _i: ({"green": np.sin(p[:, 0] * 0.7 + 1.0) * np.sin(p[:, 1] * 0.8 + p[:, 2] * 0.3) > 0.2}, np.zeros(len(p), np.float32))))
    elif kind == "rings":
        m.ball(at, 5.2, Material("orange", gloss=0.4, shift=0.06, paint=lambda p, _m, _i: ({}, np.where(np.abs(p[:, 1] % 3.4 - 1.7) < 0.6, -0.14, 0.0).astype(np.float32))))
        with m.push(at, (18, 0, -16)):
            m.ring((0, 0, 0), 8.4, 1.0, Material("bone", shift=0.06))
    elif kind == "red":
        m.ball(at, 4.0, Material("red", gloss=0.5, shift=0.06))
    else:
        m.ball(at, 3.2, Material("steel", gloss=0.4, shift=0.12))


def fish_airship(t=0.0):
    """Dirigível em forma de peixe, amarrado à espera do passeio. Ele sobe e desce no ar, com a
    hélice virando devagar."""
    m = Model()
    m.push((0.0, 1.6 * math.sin(math.tau * t), 0), (0, 0, 1.4 * math.sin(math.tau * t + 0.9)))

    def gores(local, _model, _part):
        turn = np.degrees(np.arctan2(local[:, 2], local[:, 1])) + 360
        pale = np.floor(turn / 30.0) % 2 == 0
        seam = turn % 30.0 < 2.4
        return {"bone": pale}, np.where(seam, -0.12, 0.0).astype(np.float32)

    skin = Material("orange", shift=0.04, gloss=0.3, paint=gores)
    m.ball((-2.0, 52.0, 0), (27.0, 13.6, 13.0), skin)
    m.limb((16.0, 52.0, 0), (29.0, 53.0, 0), 7.4, 3.0, Material("orange", shift=0.0), blend=3)
    fin = Material("red", shift=0.02)
    for rise, long in ((-12.0, 34.0), (-7.0, 34.4), (7.0, 34.4), (12.0, 34.0)):
        m.limb((27.0, 53.0, 0), (long, 53.0 + rise, 0), 2.4, 2.2, fin, blend=1.5)
    for x, tall in ((-9.0, 66.4), (-4.0, 69.0), (1.0, 70.0), (6.0, 69.0), (11.0, 65.6)):
        m.limb((x, 60.0, 0), (x + 5.0, tall, 0), 3.0, 1.6, fin, blend=2.5)
    for reach in (0.0, 3.4, 6.8):
        m.limb((-5.0, 47.0, 12.0), (1.0 + reach, 38.6 + reach * 0.8, 15.0), 2.4, 1.7, fin, blend=1.5)
    m.stamp((-19.0, 55.6, 9.0), [".www.", "wwkkw", "wwkkw", ".www."], {"w": "#ffffff", "k": palette.INK}, (-0.4, 0, 1), depth=9)
    m.stamp((-26.4, 48.6, 5.0), ["k..", ".kk"], {"k": palette.RAMPS["orange"][0]}, (-0.6, 0, 1), depth=9)
    for x in (-13.0, 9.0):
        m.ring((x, 52.0, 0), 13.4 * math.sqrt(1 - ((x + 2) / 27.0) ** 2), 1.0, ROPE, rot=(0, 0, 90))
    # A barquinha de vime, presa pelas cordas.

    def weave(local, _model, _part):
        x, y = local[:, 0] + local[:, 2], local[:, 1] + 100
        row = np.floor(y / 2.8)
        over = np.sin(x * 1.5 + (row % 2) * math.pi) > 0.1
        return {}, np.where(y % 2.8 < 0.8, -0.22, np.where(over, 0.06, -0.10)).astype(np.float32)

    for x, top in ((-11.0, -13.0), (11.0, 9.0)):
        for z in (-6.0, 6.0):
            m.limb((x, 26.0, z), (top, 46.0, z * 1.7), 0.7, 0.7, ROPE)
    m.box((0, 19.6, 0), (12.4, 5.4, 7.0), Material("tan", shift=0.0, paint=weave), round=1.6)
    m.box((0, 25.6, 0), (13.6, 1.3, 8.0), Material("wood", shift=-0.04), round=1.0)
    for x in (-7.0, 7.0):
        m.limb((x, 23.4, 8.4), (x, 20.0, 8.8), 0.6, 0.6, ROPE)
        m.ball((x, 17.4, 8.8), (2.6, 3.2, 2.4), SACK)
    # A hélice gira meia volta por laço, que é o desenho dela inteiro.
    m.limb((12.0, 19.6, 0), (18.0, 19.6, 0), 1.6, 1.2, IRON)
    m.ball((18.6, 19.6, 0), 1.7, GOLD)
    a = math.pi * 2 * t
    for way in (-1, 1):
        m.limb((18.6, 19.6, 0), (18.8, 19.6 + math.cos(a) * 9.0 * way, math.sin(a) * 9.0 * way), 1.1, 2.0, grain("wood", 0.12))
    rope = [(-12.0, 23.0, 5.0), (-19.0, 14.0, 9.0), (-24.0, 5.0, 11.0)]
    m.pop()
    # A âncora, no chão.
    _path(m, rope, 0.7, 0.7, ROPE)
    m.limb((-24.0, 6.0, 11.0), (-26.0, 1.6, 12.0), 1.3, 1.3, IRON)
    _path(m, [(-33.0, 4.4, 11.0), (-30.4, 1.6, 12.4), (-26.0, 0.9, 13.0), (-21.4, 1.6, 13.4), (-18.8, 4.4, 13.0)], 1.5, 1.5, IRON)
    return m


def dovecote():
    """Pombal de mármore, com o telhado de escamas azuis. Uma pomba espia, outra tomou o telhado
    e a terceira desceu."""
    m = Model()
    marble = Material("sky_wall", shift=0.20)
    m.box((0, 2.2, 0), (11.0, 2.2, 8.4), aged("sky_wall", 0.16, seed=2.0), round=0.7)
    m.cylinder((0, 5.6, 0), 6.0, 1.4, GOLD, round=0.6)
    m.cylinder((0, 17.0, 0), 3.8, 11.0, marble, top=3.2)
    m.cylinder((0, 27.0, 0), 4.0, 2.4, marble, top=13.4, round=0.6)
    m.cylinder((0, 41.0, 0), 14.0, 12.0, marble)
    for y in (29.6, 41.4, 53.0):
        m.ring((0, y, 0), 14.2, 1.3, GOLD)
    for row, y in enumerate((35.4, 47.2)):
        for turn in (-52, 0, 52) if row == 0 else (-28, 28):
            with m.push((0, y, 0), (0, turn, 0)):
                m.ball((0, 0.6, 13.6), (3.3, 4.0, 1.2), HOLLOW)
                m.box((0, -2.0, 13.6), (3.3, 2.0, 1.2), HOLLOW, round=0.3)
                m.limb((-3.4, -4.4, 15.4), (3.4, -4.4, 15.4), 0.9, 0.9, GOLD)

    def scales(local, _model, _part):
        turn = np.degrees(np.arctan2(local[:, 0], local[:, 2])) + 360
        row = np.floor((local[:, 1] + 100) / 3.6)
        edge = ((local[:, 1] + 100) % 3.6 < 0.9) | ((turn + (row % 2) * 13) % 26.0 < 3.0)
        return {}, np.where(edge, -0.18, 0.0).astype(np.float32)

    m.cylinder((0, 61.4, 0), 17.4, 8.4, Material("blue", shift=0.02, paint=scales), top=1.6)
    m.ball((0, 70.6, 0), 2.4, GOLD)
    _dove(m, (-14.4, 0, 9.0), 1)
    _dove(m, (11.0, 58.4, 9.0), -1)
    with m.push((0, 0, 0), (0, 28, 0)):
        m.ball((0, 46.4, 13.4), (2.6, 2.6, 2.4), Material("fur", shift=0.2))
        m.limb((0, 45.8, 15.4), (0, 45.2, 17.2), 0.9, 0.4, Material("orange", shift=0.1))
        m.stamp((-0.8, 47.2, 15.8), ["k"], {"k": palette.INK}, depth=6)
    return m


def _dove(m, at, way):
    """Pomba branca pousada, virada para way."""
    white = Material("fur", shift=0.20, contrast=0.8)
    with m.push(at):
        m.ball((0, 3.0, 0), (4.8, 3.4, 3.2), white, blend=1)
        m.ball((way * 3.4, 6.4, 0.4), (2.6, 2.5, 2.4), white, blend=1.5)
        m.limb((way * -3.0, 3.0, 0), (way * -8.4, 1.6, -0.6), 2.0, 1.2, white, blend=1)
        m.limb((way * 1.0, 3.6, 2.8), (way * -4.4, 2.4, 2.6), 2.0, 0.9, Material("fur", shift=0.02))
        m.limb((way * 5.4, 6.2, 0.6), (way * 7.4, 5.6, 0.6), 0.9, 0.4, Material("orange", shift=0.1))
        m.stamp((way * 4.2, 7.0, 2.6), ["k"], {"k": palette.INK}, depth=6)


def carp_pole(t=0.0):
    """Mastro com três peixes de pano que o vento da torre enche."""
    m = Model()
    m.push((4.0, 0, 0))
    m.box((13.0, 2.6, 0), (9.0, 2.6, 7.6), aged("sky_wall", 0.18, seed=0.4), round=0.8)
    m.cylinder((13.0, 6.2, 0), 4.6, 1.4, GOLD, round=0.6)
    m.limb((13.0, 6.0, 0), (13.0, 68.0, 0), 1.9, 1.5, grain("wood", 0.08))
    m.ball((13.0, 69.6, 0), 2.6, GOLD)
    for i, (y, long, ramp) in enumerate(((61.0, 30.0, "red"), (44.0, 26.0, "gold"), (28.4, 22.0, "teal"))):
        steps = 9
        points = []
        for k in range(steps + 1):
            u = k / steps
            wave = math.sin(math.tau * (t - u * 0.9 + i * 0.3)) * u
            points.append((9.0 - u * long, y + wave * 3.2 - u * 3.0, 2.0 + math.cos(math.tau * (t - u * 0.9 + i * 0.3)) * u * 2.4))
        cloth = Material(ramp, shift=0.04, paint=lambda p, _m, _i: ({}, np.where(np.sin(np.arctan2(p[:, 2], p[:, 0]) * 4) > 0.5, -0.08, 0.0).astype(np.float32)))
        fat = 5.6 - i * 0.5
        for k, (a, b) in enumerate(zip(points, points[1:])):
            u, v = k / steps, (k + 1) / steps
            size = lambda w: fat * (0.86 + 0.5 * math.sin(math.pi * min(1, w * 1.5)) * (1 - w) - 0.44 * w)
            m.limb(a, b, size(u), size(v), Material("bone", shift=0.08) if k == 2 else cloth, blend=0.4)
        tail = np.array(points[-1])
        for rise in (-1, 1):
            m.limb(tail, tail + np.array([-5.6, rise * 5.4, 0]), 2.0, 1.4, cloth, blend=1)
        m.ring((9.4, y, 2.0), fat * 0.86, 1.0, GOLD, rot=(0, 0, 90))
        eye = np.array(points[1]) + np.array([0, 1.4, fat])
        m.stamp(tuple(eye), ["wwk", "wwk"] if fat > 5 else ["wk", "wk"], {"w": "#ffffff", "k": palette.INK}, depth=7)
        m.limb((12.0, y, 0.4), (9.0, y, 2.0), 0.7, 0.7, ROPE)
    m.pop()
    return m


# ----------------------------------------------------------------- mina


def smelter(t=0.0):
    """Forno de fundir ouro: o metal escorre pela bica até a forma, ao lado das barras prontas."""
    m = Model()
    m.hole = 0.0
    brick = bricks("slate", -0.04, 30.0, 6.0, curved=True)
    cap = aged("slate", 0.12, seed=1.6)
    m.push((-13.0, 0, -2))
    m.cylinder((0, 3.0, 0), 23.0, 3.0, cap, round=0.8)
    m.cylinder((0, 30.0, 0), 20.4, 25.0, brick, top=12.4)
    for y, r in ((15.0, 19.4), (44.0, 15.0)):
        m.ring((0, y, 0), r, 1.4, IRON)
    m.cylinder((0, 56.4, 0), 14.6, 2.6, cap, round=0.8)
    pulse = 0.05 * math.sin(math.tau * t)
    m.cylinder((0, 58.6, 0), 10.6, 0.8, Material("fire", glow=0.56 + pulse))
    blaze(m, (0, 58.4, 0), 6.4, 11.0, t, tongues=4)
    # A boca em arco, com a brasa atrás da grade.
    m.box((0, 11.4, 18.6), (7.4, 5.4, 2.4), HOLLOW)
    with m.push((0, 16.4, 18.0), (90, 0, 0)):
        m.cylinder((0, 0, 0), 7.4, 2.4, HOLLOW)
    for i in range(7):
        a = math.pi * i / 6
        m.box((math.cos(a) * 9.4, 16.4 + math.sin(a) * 9.4, 18.6), (2.6, 2.1, 2.6), cap, rot=(0, 0, math.degrees(a)), round=0.6)
    for side in (-1, 1):
        m.box((side * 9.4, 10.4, 18.6), (2.6, 4.6, 2.6), cap, round=0.6)
    m.box((0, 8.4, 20.0), (6.8, 2.0, 1.4), Material("fire", glow=0.44 + pulse), round=0.8)
    with m.push((0, 8.6, 20.6), scale=0.62):
        blaze(m, (0, 0, 0), 9.4, 17.0, t)
    m.pop()
    # A bica e o fio de ouro.
    melt = Material("fire", glow=0.74, paint=lambda p, w, _i: ({}, np.where(np.sin((w[:, 0] * 0.6 - w[:, 1]) * 0.9 + math.tau * t) > 0.2, 0.12, -0.06).astype(np.float32)))
    m.limb((4.0, 31.0, 6), (16.0, 25.0, 9), 3.4, 2.8, DARK_IRON)
    m.limb((4.0, 33.4, 7), (16.4, 27.2, 10), 2.0, 1.7, melt)
    _path(m, [(16.4, 27.0, 10.0), (19.0, 24.0, 10.6), (19.6, 16.0, 10.8), (19.6, 8.0, 10.8)], 1.7, 1.4, melt)
    # A forma cheia, num carrinho baixo.
    m.box((20.0, 4.0, 10.6), (10.0, 3.0, 6.0), DARK_IRON, round=0.8)
    m.box((20.0, 6.8, 10.6), (8.0, 0.7, 4.2), melt, round=0.4)
    # As barras frias.
    ingot = Material("gold", gloss=0.8, shift=0.04)
    for x, y, z in ((31.0, 2.6, 0.0), (18.0, 2.6, -4.0), (24.6, 7.6, -3.0)):
        m.box((x, y, z), (6.0, 2.4, 3.4), ingot, rot=(0, 12, 0), round=1.0)
    # A concha de cabo comprido, encostada.
    with m.push((30.6, 0, -9.0), (0, 0, -5)):
        m.limb((0, 8.0, 0), (0, 52.0, 0), 1.3, 1.2, IRON)
        m.ring((0, 54.0, 0), 2.6, 0.9, IRON, rot=(90, 0, 0))
    return m


def gold_scale(t=0.0):
    """Balança de pesar ouro, de ferro e latão velho, com a gata no alto. O ouro é só o das
    pepitas. Elas, de um lado, e os pesos, do outro, nunca se acertam."""
    m = Model()
    m.box((0, 3.0, 0), (19.0, 3.0, 10.0), grain("wood", -0.08, axis=0), round=0.8)
    m.box((0, 7.0, 0), (14.0, 1.4, 7.4), grain("wood", 0.06, axis=0), round=0.6)
    m.cylinder((0, 10.0, 0), 5.0, 2.0, OLD_BRASS, top=2.8, round=0.6)
    m.limb((0, 10.0, 0), (0, 58.0, 0), 2.1, 1.8, IRON)
    for y in (24.0, 40.0):
        m.ring((0, y, 0), 2.4, 1.3, OLD_BRASS)
    # A cabeça de gata no topo.
    m.ball((0, 63.0, 0), (4.6, 4.0, 3.8), OLD_BRASS)
    for side in (-1, 1):
        m.limb((side * 2.6, 65.0, 0), (side * 3.8, 69.6, 0), 1.8, 0.5, OLD_BRASS, blend=0.6)
        m.stamp((side * 1.7, 63.4, 3.6), ["k"], {"k": palette.RAMPS["clay"][0]}, depth=6)
    lean = math.radians(3.0 + 6.0 * math.sin(math.tau * t))
    beam = np.array([math.cos(lean), math.sin(lean), 0.0]) * 24.0
    hub = np.array([0, 55.0, 2.4])
    for side in (-1, 1):
        end = hub + beam * side
        m.limb(hub, hub + beam * side * 0.55 + np.array([0, 2.2, 0]), 2.0, 1.7, IRON)
        m.limb(hub + beam * side * 0.55 + np.array([0, 2.2, 0]), end, 1.7, 1.4, IRON)
        m.ball(end, 2.1, OLD_BRASS)
        dish = end + np.array([math.sin(math.tau * t + 0.8) * 0.9, -30.0, 0])
        for reach, z in ((-10.0, 1.0), (10.0, 1.0), (0.0, 7.0)):
            m.limb(end, dish + np.array([reach, 1.0, z]), 0.6, 0.6, IRON)
        m.cylinder(dish, 9.4, 1.6, IRON, top=11.4, round=0.6)
        m.cylinder(dish + np.array([0, 1.7, 0]), 9.8, 0.4, DARK_IRON)
        if side < 0:
            for i, (x, z, r) in enumerate(((-4.0, 1.0, 4.6), (3.6, -1.0, 4.4), (0.6, 4.4, 4.0), (0, -1.0, 4.2))):
                rock(m, dish + np.array([x, 1.6 + (3.4 if i == 3 else 0), z]), r, Material("gold", gloss=0.8, shift=0.10), 20 + i)
        else:
            for x, r, tall in ((-4.4, 3.6, 3.4), (2.6, 4.4, 4.8)):
                m.cylinder(dish + np.array([x, 1.8 + tall, 1.0]), r, tall, IRON, top=r * 0.8, round=0.6)
                m.ball(dish + np.array([x, 3.4 + tall * 2, 1.0]), 1.4, IRON)
    m.cylinder(hub + np.array([0, 0, 1.4]), 3.6, 1.2, OLD_BRASS, rot=(90, 0, 0), round=0.5)
    return m


def drill_cart(t=0.0):
    """Perfuratriz a vapor da mina, parada de motor ligado: a broca ainda gira."""
    m = Model()
    m.push((-1.6, 0, 0))
    enamel = Material("teal", gloss=0.6, shift=-0.08)
    m.box((-9.0, 12.4, 0), (25.0, 2.6, 9.4), DARK_IRON, round=0.8)
    # As três rodas do lado de cá e as três do lado de lá.
    for z in (-9.0, 11.0):
        for x in (-27.0, -9.0, 9.0):
            with m.push((x, 8.4, z), (90, 0, 0)):
                m.cylinder((0, 0, 0), 8.0, 2.0, IRON, round=0.7)
                m.cylinder((0, 2.0, 0), 5.4, 0.7, DARK_IRON, round=0.3)
                m.cylinder((0, 2.8, 0), 2.4, 0.9, GOLD, round=0.4)
    # A caldeira deitada, com os aros de latão.
    with m.push((-9.0, 29.0, 0), (0, 0, -90)):
        m.cylinder((0, 0, 0), 13.4, 19.0, enamel, round=1.6)
        for y in (-15.0, -2.0, 11.0):
            m.ring((0, y, 0), 13.6, 1.3, GOLD)
        for i in range(8):
            a = math.pi * (i + 0.5) / 8
            m.ball((-math.cos(a) * 13.8, 11.0, math.sin(a) * 13.8), 0.9, GOLD)
    with m.push((-15.6, 28.0, 13.0), (90, 0, 0)):
        m.cylinder((0, 0, 0), 5.2, 1.4, GOLD, round=0.5)
        m.cylinder((0, 1.4, 0), 3.9, 0.5, Material("bone", shift=0.10))
    a = 2.2 + 0.4 * math.sin(2 * math.tau * t)
    m.limb((-15.6, 28.0, 15.2), (-15.6 + math.cos(a) * 3.0, 28.0 + math.sin(a) * 3.0, 15.2), 0.6, 0.5, RED)
    # A chaminé, o assento e a alavanca.
    m.cylinder((-3.0, 46.0, -2), 4.0, 6.0, DARK_IRON, top=3.6)
    m.cylinder((-3.0, 53.4, -2), 4.4, 2.0, IRON, top=6.4, round=0.6)
    m.box((-25.0, 43.4, 0), (7.0, 1.8, 8.0), RED, round=1.2)
    m.box((-31.4, 49.4, 0), (1.8, 7.4, 7.4), RED, round=1.2)
    m.limb((-14.4, 40.0, 5), (-11.0, 52.0, 6), 1.1, 1.0, STEEL)
    m.ball((-10.8, 53.0, 6), 2.0, RED)
    # O colar dentado e a broca, de sulco em espiral.
    turn = math.tau * t

    def flutes(local, _model, _part):
        around = np.arctan2(local[:, 2], local[:, 0])
        wave = np.sin(local[:, 1] * 0.62 + around - turn)
        return {}, np.where(wave > 0.62, 0.14, np.where(wave < -0.45, -0.26, 0.0)).astype(np.float32)

    with m.push((12.0, 27.0, 0), (0, 0, -90)):
        m.cylinder((0, 0, 0), 14.6, 2.4, IRON, round=0.7)
        for i in range(10):
            a = math.tau * i / 10 + turn / 10
            m.box((math.cos(a) * 14.6, 1.0, math.sin(a) * 14.6), (1.8, 1.6, 2.0), GOLD, rot=(0, -math.degrees(a), 0), round=0.5)
        m.cylinder((0, 14.0, 0), 12.6, 12.0, Material("steel", gloss=0.5, shift=0.0, paint=flutes), top=1.2)
        m.ball((0, 26.0, 0), 1.6, STEEL)
    # O farol.
    m.cylinder((8.0, 45.4, 2), 4.6, 3.4, GOLD, rot=(0, 0, -90), round=0.6)
    m.ball((11.6, 45.4, 2.6), (1.8, 3.8, 3.8), Material("fire", glow=0.86))
    m.pop()
    return m


def sluice(t=0.0):
    """Calha de lavar ouro: a água desce do cano à tina e deixa o ouro preso nos degraus."""
    m = Model()
    m.push((-2.0, 0, 0))
    post = grain("wood", -0.06)
    for x, top in ((-25.0, 32.0), (13.0, 20.0)):
        for z in (-8.0, 9.0):
            m.limb((x - 3.0, 0, z * 1.3), (x, top, z), 2.2, 2.0, post)
        m.limb((x - 2.0, 7.0, 10.6), (x - 2.0, 7.0, -9.4), 1.4, 1.4, post)
    m.limb((-26.6, 8.0, 11.2), (10.4, 8.0, 11.2), 1.4, 1.4, grain("wood", -0.12, axis=0))
    flow = math.tau * t

    def stream(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        ripple = np.sin(x * 0.72 - flow + np.sin(z * 0.9) * 1.2) + 0.5 * np.sin(x * 1.44 - 2 * flow + z * 1.1)
        step = (x + 60) % 11.0
        fleck = (step < 3.4) & (np.sin(x * 2.9 + z * 3.7) > 0.45)
        return {"gold": fleck}, np.where(fleck, 0.20, np.where(ripple > 0.8, 0.20, np.where(ripple < -0.9, -0.12, 0.0))).astype(np.float32)

    with m.push((-3.0, 29.0, 0), (16, 0, -17)):
        m.box((0, 0, 0), (31.0, 1.4, 8.6), grain("wood", -0.10, axis=0), round=0.4)
        m.box((0, 2.2, 0), (31.0, 1.0, 7.4), Material("water", shift=-0.02, gloss=0.3, paint=stream))
        for i in range(5):
            m.box((-22.0 + i * 11.0, 2.8, 0), (0.9, 1.2, 7.4), grain("wood", -0.04, axis=2), round=0.3)
        for z in (-8.6, 8.6):
            m.box((0, 2.4, z), (32.0, 3.6, 1.2), grain("wood", 0.06, axis=0), round=0.5)
    # O cano sai da parede.
    pipe = Material("orange", gloss=0.6, shift=-0.10)
    m.limb((-32.0, 53.0, -12), (-32.0, 53.0, 0), 3.0, 3.0, pipe)
    m.limb((-32.0, 53.0, 0), (-31.0, 48.6, 1), 3.0, 3.2, pipe)
    m.ring((-31.0, 48.6, 1), 3.0, 1.2, GOLD, rot=(0, 0, 8))
    fall = Material("water", shift=0.10, paint=lambda _p, w, _i: ({}, np.where(np.sin(w[:, 1] * 0.9 + flow) > 0.1, 0.12, -0.06).astype(np.float32)))
    m.limb((-31.0, 48.0, 1), (-30.0, 41.0, 2), 2.4, 2.8, fall)
    # A tina que recebe, com a espuma.
    _path(m, [(25.0, 21.6, 2.0), (28.4, 19.6, 3.4), (30.0, 13.0, 4.4)], 3.4, 3.0, fall, blend=1)

    def staves(local, _model, _part):
        a = np.degrees(np.arctan2(local[:, 0], local[:, 2])) + 360
        return {}, np.where(a % 26.0 < 3.4, -0.24, np.sin(np.floor(a / 26.0) * 2.3) * 0.05).astype(np.float32)

    m.cylinder((29.0, 6.4, 5.0), 9.4, 6.4, Material("wood", shift=0.02, paint=staves), top=10.4, round=0.6)
    for y, r in ((3.4, 9.8), (10.0, 10.3)):
        m.ring((29.0, y, 5.0), r, 0.9, IRON)
    m.cylinder((29.0, 12.4, 5.0), 8.8, 0.6, Material("water", shift=0.06))
    for i in range(5):
        a = math.tau * i / 5 + 0.4
        m.ball((30.0 + math.cos(a) * 3.8, 13.0, 5.0 + math.sin(a) * 3.0), 1.9 + 0.7 * math.sin(flow + i * 2.1), Material("frost", shift=0.20))
    # A bateia, encostada na perna da calha.
    with m.push((-9.0, 7.0, 15.0), (52, 0, 6)):
        m.cylinder((0, 0, 0), 6.4, 2.0, IRON, top=9.6, round=0.6)
        m.cylinder((0, 1.8, 0), 8.2, 0.5, Material("mine_wall", shift=0.10))
        for x, z in ((-2.4, 1.0), (1.6, -1.8), (2.6, 2.4), (-0.6, 3.6)):
            m.ball((x, 2.4, z), 1.3, Material("gold", gloss=0.8, shift=0.16))
    m.pop()
    return m


def helmet_pegs():
    """Cabides da mina: o capacete de lâmpada, a corda enrolada e os óculos."""
    m = Model()
    m.box((0, 27.0, -1), (25.0, 3.4, 1.4), grain("wood", 0.0, axis=0), round=0.8)
    for x in (-17.8, -0.4, 17.4):
        m.ball((x, 27.0, 1.6), 1.9, IRON)
    with m.push((-17.8, 15.0, 1.0)):
        m.ball((0, 1.0, 0), (8.0, 8.4, 6.0), Material("gold", gloss=0.5, shift=-0.02))
        m.box((0, -3.4, 1.0), (9.2, 1.3, 7.0), Material("gold", shift=-0.10), round=1.1)
        m.box((0, 6.0, 0), (1.3, 3.8, 6.2), Material("gold", shift=0.10), round=0.8)
        m.cylinder((0, 1.4, 5.6), 3.4, 1.6, IRON, rot=(90, 0, 0), round=0.5)
        m.ball((0, 1.4, 7.0), (2.4, 2.4, 0.9), Material("fire", glow=0.90))

    def strands(local, _model, _part):
        turn = np.sin(np.arctan2(local[:, 2], local[:, 0]) * 14 + local[:, 1] * 2) > 0
        return {}, np.where(turn, 0.06, -0.14).astype(np.float32)

    twist = Material("tan", shift=0.02, paint=strands)
    for k, r in enumerate((6.8, 5.6, 7.4)):
        m.ring((-0.4 + (k - 1) * 0.6, 17.8 - k * 0.7, 1.4 + k * 1.1), r, 1.4, twist, rot=(84, 0, 0))
    # Os óculos, pendurados pela tira.
    strap = Material("brown", shift=0.0)
    _path(m, [(11.4, 13.0, 0), (12.4, 20.0, 1), (17.4, 27.4, 2), (22.4, 20.0, 1), (23.4, 13.0, 0)], 1.4, 1.4, strap)
    for x in (13.0, 21.8):
        m.cylinder((x, 11.6, 1.6), 4.6, 1.8, Material("brown", shift=0.10), rot=(90, 0, 0), round=0.6)
        m.cylinder((x, 11.6, 3.4), 3.5, 0.6, Material("teal", shift=0.08), rot=(90, 0, 0))
        m.ball((x - 1.2, 12.9, 4.2), 1.0, Material("frost", shift=0.3))
    return m


def gold_vein(t=None):
    """O veio que a mina segue: pedra bojuda com o ouro à mostra. t, de 0 a 1, leva um brilho
    de pepita em pepita."""
    m = Model()
    stone = aged("mine_wall", 0.10, seed=2.2)
    lumps = ((-19.0, 10.0, 7.0), (-9.0, 13.0, 8.4), (2.0, 17.0, 8.0), (12.0, 21.0, 8.4), (21.0, 25.0, 6.0), (-14.0, 19.0, 5.4), (7.0, 11.0, 5.6))
    for i, (x, y, r) in enumerate(lumps):
        rock(m, (x, y - r * 0.6, -2.0), r, stone, 40 + i)
    ore = Material("gold", gloss=0.8, shift=0.0)
    nuggets = ((-21.0, 9.6, 2.4), (-16.0, 13.0, 3.0), (-10.4, 12.0, 2.2), (-6.6, 16.0, 3.2), (-0.4, 16.4, 2.6), (4.4, 20.0, 3.4), (9.4, 19.6, 2.2), (13.4, 24.0, 3.0), (19.0, 25.4, 2.4), (23.0, 28.0, 2.0), (6.6, 11.4, 2.0))
    for i, (x, y, r) in enumerate(nuggets):
        rock(m, (x, y - r * 0.6, 4.4), r, ore, 70 + i)
    if t is not None:
        for k, i in enumerate((1, 5, 8, 3)):
            u = (t - k * 0.25) % 1.0
            if u < 0.17:
                x, y, _r = nuggets[i]
                small = u < 0.045 or u > 0.125
                rows = [".s.", "sws", ".s."] if small else ["..s..", "..w..", "swwws", "..w..", "..s.."]
                m.stamp((x - 0.6, y + 1.0, 8.0), rows, {"w": "#ffffff", "s": palette.RAMPS["gold"][5]}, depth=12)
    return m


def glow_shrooms(t=None):
    """Cogumelos que brilham no escuro da mina, crescidos numa fenda da parede. t, de 0 a 1,
    faz a luz deles subir e descer."""
    m = Model()
    stone = aged("mine_wall", 0.02, seed=3.1)
    for i, (x, y, r) in enumerate(((-13.0, 4.0, 6.4), (-3.0, 3.4, 7.4), (8.0, 4.0, 6.8), (15.0, 5.4, 4.6))):
        rock(m, (x, y - r * 0.4, -1.0), r, stone, 55 + i)

    def dots(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        dot = np.zeros(len(x), bool)
        for dx, dy, r in ((-3.8, 0.4, 1.25), (0.4, 1.7, 1.2), (4.2, -0.2, 1.1)):
            dot |= np.hypot(x - dx, y - dy) < r
        return {}, np.where(dot, 0.40, 0.0).astype(np.float32)

    caps = (
        (-14.4, 6.0, 9.6, 6.4, -10, "teal"),
        (-3.0, 7.0, 16.4, 9.0, -3, "purple"),
        (9.6, 6.4, 11.4, 7.2, 8, "teal"),
        (17.6, 7.4, 4.6, 4.4, 14, "purple"),
        (-9.4, 5.0, 3.6, 3.8, 6, "purple"),
        (3.4, 4.6, 4.0, 3.8, -6, "teal"),
    )
    for i, (x, y, tall, r, lean, ramp) in enumerate(caps):
        pulse = 0.0 if t is None else 0.07 * math.sin(math.tau * (t + i * 0.37))
        with m.push((x, y, 3.0), (0, 0, -lean)):
            m.limb((0, 0, 0), (0, tall, 0), r * 0.26, r * 0.18, Material("bone", shift=-0.04, contrast=0.8))
            with m.push((0, tall, 0), scale=r / 7.0):
                m.cylinder((0, 0.6, 0), 7.0, 3.0, Material(ramp, shift=pulse - 0.16, paint=dots), top=2.6, round=2.2)
                m.cylinder((0, -2.5, 0), 6.2, 0.7, Material(ramp, glow=0.86 + pulse))
    return m
