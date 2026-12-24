"""Ícones dos itens, vistos de frente. A origem é o meio do desenho."""

import math

import numpy as np

from ..sdf import Material, Model
from . import giorgino, items, objects
from .items import COLLAR, GOLD, RED, STEEL
from .props import DARK_WOOD, grain

BLADE = Material("steel", gloss=0.6, shift=0.18)
CURSED = Material("magenta", gloss=0.6, shift=0.12)
LEATHER = Material("brown", shift=0.18, gloss=0.3)


def sword(blade=BLADE):
    m = Model()
    m.push((0, 0, 0), (0, 0, -45))
    m.box((0, 5.4, 0), (2.7, 10.6, 1.4), blade, round=0.8)
    m.box((0, 16.0, 0), (1.95, 1.95, 1.3), blade, rot=(0, 0, 45), round=0.4)
    m.box((0, 5.6, 1.1), (0.7, 9.6, 0.8), Material(blade.ramp, shift=0.34))
    m.box((0, -5.4, 0), (6.6, 1.6, 2.2), GOLD, round=1.0)
    m.limb((0, -7.0, 0), (0, -11.4, 0), 1.7, 1.7, grain("brown", 0.12))
    m.ball((0, -13.2, 0), 2.6, GOLD)
    m.ball((0, -5.4, 2.4), 1.4, RED)
    m.pop()
    return m


def bomb():
    return resized(items.bomb(0.12), 1.12, (-1.4, -12.4, 0))


def resized(model, scale, at=(0, 0, 0)):
    """O mesmo modelo em outra escala e outro lugar."""
    out = Model()
    out.materials = model.materials
    out.parts = [(k, b, o * scale + np.array(at, float), s * scale, mat, bl * scale, r * scale) for k, b, o, s, mat, bl, r in model.parts]
    out.stamps = [(at0 * scale + np.array(at, float), n, rows, colors, depth, flip) for at0, n, rows, colors, depth, flip in model.stamps]
    return out


def boomerang():
    return resized(items.boomerang(0.0), 1.0)


def spring():
    """Mola de arame grosso, em espiral e com as pontas soltas. As voltas de trás são
    mais escuras, para o olho separar uma da outra."""
    m = Model()
    near, far = Material("red", gloss=0.9, shift=0.10), Material("red", shift=-0.22)
    turns = [math.radians(95 + 22.5 * i) for i in range(54)]
    coil = [(math.cos(a) * 9.2, 13.8 - 8.4 * (a - turns[0]) / math.tau, math.sin(a) * 9.2) for a in turns]
    with m.push((0, 0, 0), (18, 0, 0)):
        for start, end in zip(coil, coil[1:]):
            m.limb(start, end, 2.1, 2.1, far if start[2] < -2.0 else near)
    return m


def fan():
    """Ventarola de papel azul, com varetas."""
    m = Model()

    def paper(local, _model, _part):
        x, y = local[:, 0], local[:, 1] + 13
        a = np.arctan2(x, y)
        far = np.hypot(x, y)
        ribs = np.abs((a / 0.30) % 1.0 - 0.5) > 0.38
        band = far > 24.6
        light = (far > 15.5) & (far < 18.5)
        return {"bone": band}, np.where(band, 0.08, np.where(ribs, -0.16, np.where(light, 0.20, 0.02))).astype(np.float32)

    leaf = Material("blue", shift=0.06, paint=paper, contrast=0.8)
    m.push((1.0, 1.0, 0), (0, 0, 24), 0.88)
    for i in range(9):
        a = math.radians(-52 + i * 13)
        m.limb((math.sin(a) * 8, -13 + math.cos(a) * 8, 0), (math.sin(a) * 24.4, -13 + math.cos(a) * 24.4, 0), 1.4, 3.3, leaf)
    for side in (-1, 1):
        a = math.radians(side * 56)
        m.limb((0, -13, 0.6), (math.sin(a) * 25, -13 + math.cos(a) * 25, 0.6), 1.3, 1.5, DARK_WOOD)
    m.ball((0, -13, 1.6), 2.6, GOLD)
    m.limb((0, -14, 0), (0, -18, 0), 1.4, 1.2, RED)
    m.pop()
    return m


def key():
    m = Model()
    m.push((0, 0, 0), (0, 0, -40))
    m.push((0, 8.0, 0), (90, 0, 0))
    m.ring((0, 0, 0), 5.0, 2.1, GOLD)
    m.pop()
    m.limb((0, 2.4, 0), (0, -13.2, 0), 1.9, 1.8, GOLD)
    for y in (-12.0, -7.6):
        m.box((3.6, y, 0), (2.8, 1.3, 1.4), GOLD, round=0.5)
    m.pop()
    return m


def boss_key():
    """A chave do chefe, toda de ouro, com os furos da cabeça formando uma caveira."""
    m = Model()
    m.limb((0, -3.0, 0), (0, -16.0, 0), 2.1, 2.1, GOLD)
    m.cylinder((0, -4.6, 0), 4.0, 1.1, GOLD, round=0.8)
    for y in (-15.2, -10.6):
        m.box((4.4, y, 0), (3.4, 1.5, 1.5), GOLD, round=0.6)
    m.ball((0, 9.2, 0), (9.8, 8.0, 6.0), GOLD)
    m.box((0, 0.6, 1.0), (4.6, 3.4, 4.0), GOLD, round=1.0)
    m.stamp((0, 5.4, 7), [".kk...kk.", "kkkk.kkkk", "kkkk.kkkk", ".kk...kk.", "....k....", "...k.k...", ".........", ".k.k.k.k.", ".k.k.k.k."], {"k": "#120d18"}, depth=9)
    return m


def ears():
    """O Giorgino de orelhas abertas, pronto para planar."""
    head = Model()
    giorgino.head(head, (0, 0, 0), eyes=giorgino.TINY, wing=28, freckled=False)
    return resized(head, 0.66, (0, -1.0, 0))


def leash():
    """Guia enrolada, com a coleira vermelha na ponta."""
    m = Model()
    m.push((3.4, 3.8, 0), (74, 0, 0))
    m.ring((0, 0, 0), 9.0, 1.7, LEATHER)
    m.ring((0.8, -1.8, 0.8), 7.4, 1.6, LEATHER)
    m.pop()
    m.limb((-3.6, -2.4, 1.4), (-7.0, -7.0, 2), 1.6, 1.5, LEATHER)
    m.push((-8.4, -9.4, 2), (60, 0, 0))
    m.ring((0, 0, 0), 5.2, 2.0, COLLAR)
    m.pop()
    m.ball((-8.4, -13.6, 5), 2.3, GOLD)
    return m


def fusion():
    """Coleira de fusão: a coleira vermelha com a medalha que brilha."""
    m = Model()
    m.push((0, 4.4, 0), (52, 0, 0))
    m.ring((0, 0, 0), 11.0, 3.0, COLLAR)
    m.pop()
    for i in range(7):
        a = math.pi * (1.08 + 0.84 * i / 6)
        m.ball((math.cos(a) * 11.2, 4.4 + math.sin(a) * 6.6, 9.0 * -math.sin(a) + 2.6), 1.2, GOLD)
    m.ball((0, -8.8, 8), (6.2, 6.4, 3.0), GOLD)
    m.stamp((0, -8.8, 11), ["..w..", ".www.", "wwwww", ".www.", "..w.."], {"w": "#fffdf6"}, depth=8)
    return m


def chest():
    return resized(objects.chest(0.0), 0.66, (0, -12.6, 8))


def clock():
    """Cronômetro de bolso, para o tempo de jogo."""
    m = Model()
    face, hand = Material("bone", shift=0.26), Material("coat")
    m.cylinder((0, -2.4, -2.0), 12.6, 3.0, GOLD, rot=(90, 0, 0), round=1.8)
    m.cylinder((0, -2.4, 0.6), 9.4, 1.8, face, rot=(90, 0, 0), round=0.4)
    for i in range(4):
        turn = math.radians(i * 90)
        m.ball((math.sin(turn) * 7.4, -2.4 + math.cos(turn) * 7.4, 2.2), 0.95, hand)
    m.limb((0, -2.4, 3.0), (0, 3.4, 3.0), 1.0, 0.8, hand)
    m.limb((0, -2.4, 3.0), (3.8, -4.6, 3.0), 1.0, 0.8, hand)
    m.ball((0, -2.4, 3.4), 1.5, RED)
    m.cylinder((0, 11.6, -2.0), 1.6, 1.8, STEEL, round=0.5)
    m.cylinder((0, 14.0, -2.0), 3.4, 1.4, GOLD, round=0.8)
    with m.push((0, -2.4, -2.0), (0, 0, -40)):
        m.cylinder((0, 14.0, 0), 1.9, 1.5, GOLD, round=0.7)
    return m
