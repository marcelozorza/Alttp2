"""Portas e grades. Cada uma tem um desenho por tamanho em casas.

De frente (largura 1 ou 2, uma casa de fundo) aparece a folha inteira. De lado
(uma casa de largura, duas de fundo) aparecem o topo comprido e a ponta, como
nas paredes. As medidas de altura e de fundo são em pixels da imagem, e up() e
deep() as convertem para o modelo, que a câmera vê inclinado.
"""

import math

from ..sdf import PITCH, Material, Model
from .props import grain

SIN, COS = math.sin(PITCH), math.cos(PITCH)
IRON = Material("iron", gloss=0.35, shift=0.02)
DARK_IRON = Material("iron", shift=-0.12)
GOLD = Material("gold", gloss=0.7, shift=0.03)
BRASS = Material("gold", gloss=0.4, shift=-0.17)
SKULL_GOLD = Material("gold", gloss=0.8, shift=0.10)
HOLLOW = Material("nose", shift=-0.4, contrast=0.1)
RED_EYE = Material("red", glow=0.72)
BONE = Material("bone", shift=0.10, gloss=0.2)
PLANKS_UP = grain("wood", shift=0.02, axis=1)
PLANKS_LONG = grain("wood", shift=-0.20, axis=2)
EBONY_UP = grain("red", shift=-0.08, axis=1)
EBONY_LONG = grain("red", shift=-0.36, axis=2)

KEYHOLE = [".kkk.", "kkkkk", "kkkkk", ".kkk.", ".kkk.", "kkkkk", "kkkkk"]


def _skull(m, at, tilt=0.0):
    """Caveira de ouro do chefe, em relevo."""
    with m.push(at, (tilt, 0, 0)):
        m.ball((0, 3.4, 0), (14.0, 12.4, 6.6), SKULL_GOLD)
        m.box((0, -8.4, 0.6), (8.4, 5.2, 4.8), SKULL_GOLD, round=2.0, blend=2.0)
        for s in (-1, 1):
            m.ball((s * 9.4, -3.0, 2.0), (4.6, 3.4, 4.0), SKULL_GOLD, blend=2.0)
            m.ball((s * 5.7, 1.2, 6.2), (4.1, 4.5, 2.2), HOLLOW)
            m.ball((s * 5.7, 1.0, 8.0), (1.3, 1.3, 0.9), RED_EYE)
        m.ball((0, -4.4, 6.4), (1.7, 2.2, 1.6), HOLLOW)
        for x in (-4.8, -1.6, 1.6, 4.8):
            m.box((x, -11.0, 5.2), (0.6, 2.8, 0.9), HOLLOW)


def up(pixels):
    return pixels / COS


def deep(pixels):
    return pixels / SIN


def _slab(m, x, base, half_wide, tall, long, material, round=1.4, lift=0.0):
    """Caixa com a ponta em base pixels acima do pé, long pixels de fundo."""
    z = -deep(base) - deep(long) / 2
    m.box((x, up(lift + tall / 2), z), (half_wide, up(tall / 2), deep(long) / 2), material, round=round)


def _planks(m, wide, tall, long, material, count, gap=0.8):
    step = wide / count
    for i in range(count):
        x = -wide / 2 + step * (i + 0.5)
        _slab(m, x, 1, step / 2 - gap / 2, tall - (i % 2), long - 2, material, round=1.2)


def _rivets(m, xs, y, z, r=1.5):
    for x in xs:
        m.ball((x, up(y), z), r, GOLD)


def timber(wide, side, boss=False):
    """Porta de madeira com cintas de ferro e fechadura de ouro. A do chefe é
    de madeira escura e avermelhada, com a caveira."""
    m = Model()
    long = 58 if side else 9
    tall = 42 if side else 44
    planks = (EBONY_LONG if side else EBONY_UP) if boss else (PLANKS_LONG if side else PLANKS_UP)
    band = BRASS if boss else IRON
    _planks(m, wide, tall, long, planks, max(4, round(wide / 11)))
    half = wide / 2
    front = deep(1) * 0.2
    if side:
        # Cintas que abraçam a porta de lado a lado, por cima.
        for at in (7, 29, 51):
            m.box((0, up(tall / 2 + 0.6), -deep(at)), (half + 1.2, up(tall / 2 + 0.6), deep(2.3)), band, round=1.0)
        lock, z = up(tall + 2.2), -deep(29)
        if boss:
            _skull(m, (0, lock + 3.0, z), -60.0)
        else:
            m.box((0, up(tall) + 0.5, z), (9, 3.0, deep(6.8)), GOLD, round=2.0)
            m.stamp((0, lock + 1.6, z), KEYHOLE, {"k": "#120d18"}, (0, 1, 0.2), depth=40)
        for y in (9, 33):
            m.box((0, up(y), 0), (half + 0.6, 2.6, 2.2), band, round=0.8)
            _rivets(m, (-half + 4, half - 4), y, 2.4)
        m.box((0, up(21), 0.6), (6.5, 7.6, 2.4), GOLD, round=1.6)
        m.stamp((0, up(21), 4), KEYHOLE, {"k": "#120d18"}, depth=8)
        return m
    for y in (8, 36):
        m.box((0, up(y), front), (half + 0.8, 3.2, 2.4), band, round=0.9)
        count = max(2, round(wide / 22)) * 2
        _rivets(m, [-half + 5 + i * (wide - 10) / (count - 1) for i in range(count)], y, 3.4)
    m.box((0, up(tall + 0.5), -deep(4)), (half + 1.4, 2.6, deep(3.6)), BRASS if boss else DARK_IRON, round=1.0)
    if wide > 60:
        # Junta das duas folhas.
        m.box((0, up(tall / 2), 1.0), (1.0, up(tall / 2), 1.0), DARK_IRON)
    if boss:
        _skull(m, (0, up(24), 4.0))
        for s in (-1, 1):
            if wide > 60:
                m.ball((s * 31, up(22), 3.2), (4.2, 4.2, 3.0), GOLD)
                m.ring((s * 31, up(18), 5.6), 4.6, 1.1, GOLD, rot=(90, 0, 0))
    else:
        m.box((0, up(22), 2.2), (9, 9.5, 2.6), GOLD, round=2.6)
        m.stamp((0, up(22), 6), KEYHOLE, {"k": "#120d18"}, depth=9)
        if wide > 60:
            for s in (-1, 1):
                m.ring((s * 24, up(20), 3.4), 5.0, 1.2, IRON, rot=(90, 0, 0))
    return m


def _bar(m, x, base, tall, tip, r=2.5):
    z = -deep(base)
    m.cylinder((x, up(tall / 2), z), r, up(tall / 2), IRON)
    m.cylinder((x, up(tall + 1), z), r * 1.7, 1.2, tip, round=0.4)
    m.cylinder((x, up(tall + 5), z), r * 1.35, up(4), tip, top=0.3)


def grate(wide, side, enamel="steel", emblem=None, colors=None):
    """Grade de ferro com as travessas e as pontas na cor do que a abre."""
    m = Model()
    paint = IRON if enamel is None else Material(enamel, gloss=0.55, shift=0.06)
    half = wide / 2 - 3
    tall = 36
    if side:
        long = 52
        for base in (long, long / 2, 0):
            for x in (-half, half):
                _bar(m, x, base, tall, paint)
        for x in (-half / 3, half / 3):
            _bar(m, x, 0, tall, paint)
            _bar(m, x, long, tall, paint)
        for y in (11, 31):
            for x in (-half, half):
                m.box((x, up(y), -deep(long / 2)), (1.9, 2.3, deep(long / 2)), paint, round=0.6)
            for base in (0, long):
                m.box((0, up(y), -deep(base)), (half + 2, 2.3, 3.0), paint, round=0.6)
        m.box((0, up(31), -deep(long / 2)), (half, 2.0, 3.4), paint, round=0.6)
        if emblem:
            _medal(m, (0, up(34), -deep(long / 2) + 4), paint, emblem, colors, 10.5)
        return m
    count = max(4, round(wide / 13))
    for i in range(count):
        _bar(m, -half + i * 2 * half / (count - 1), 5, tall + 3, paint)
    for y in (9, 33):
        m.box((0, up(y), -deep(5)), (half + 3.4, 2.7, 3.6), paint, round=0.8)
    for s in (-1, 1):
        m.box((s * (half + 1.6), up(20), -deep(5)), (2.6, up(20), 4.4), DARK_IRON, round=0.8)
    if emblem:
        _medal(m, (0, up(21), -deep(5) + 5), paint, emblem, colors, 11.5)
    return m


def _medal(m, at, paint, emblem, colors, r):
    with m.push(at, (62, 0, 0)):
        m.cylinder((0, 0, 0), r, 1.8, DARK_IRON, round=1.0)
        m.ring((0, 1.4, 0), r - 0.4, 1.7, paint)
    m.stamp((at[0], at[1] + 1.0, at[2] + 5), emblem, colors, (0, 0.3, 1), depth=22)


# Emblemas das grades: o que abre cada uma. n é o tom claro e m o médio.
EMBLEMS = {
    "shutter": ["m..m..m..m", "nm.nm.nm.n", "n..n..n..n", "nn.nn.nn.n", ".n..n..n..", ".nn.nn.nn.", "..n..n..n.", "...n..n..n"],
    "barrier": ["....nn....", "...nnnm...", "..nnnnmm..", ".nnnnnmmm.", "..nnnmmm..", "...nnmm...", "....mm...."],
    "barrier_alt": ["..nnnnnn..", ".nn....mm.", "nn......mm", "n........m", "nn......mm", ".nn....mm.", "..mmmmmm.."],
    "torch": ["....n.....", "....nn....", "...nnn.m..", "..nnnnmm..", "..nnmnnm..", ".nnmmmnnm.", ".nnm.mmnm.", "..nnmmnm..", "...nnmm..."],
    "timed": ["nnnnnnnn", ".n....m.", ".nn..mm.", "..nnmm..", "...nm...", "..n..m..", ".n.nm.m.", ".nnnnmm.", "nnnnnnnn"],
    "eye": ["...nnnnnn...", ".nn......nn.", "nn..kkkk..nn", "n..kkwwkk..n", "nn..kkkk..nn", ".nn......nn.", "...nnnnnn..."],
    "pinwheel": ["nnn...m...", ".nnn.mmm..", "..nnmmmm..", "...nmm....", "..mmmnnn..", ".mmm.nnnn.", "..m...nnn."],
}
