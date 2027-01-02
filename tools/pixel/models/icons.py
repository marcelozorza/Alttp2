"""Ícones dos itens, vistos de frente. A origem é o meio do desenho."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from . import giorgino, items, objects
from .items import GOLD, RED, STEEL
from .props import grain

BLADE = Material("steel", gloss=0.6, shift=0.18)
CURSED = Material("magenta", gloss=0.6, shift=0.12)
# A lâmina da x2 e a da x3, nas cores que a da pata dele toma (player/blade.gdshaderinc).
BLUED = Material("blue", gloss=0.6, shift=-0.06)
GILDED = Material("gold", gloss=0.6, shift=0.16)
# A mesma fita da guia lançada (items/leash.gd).
STRAP = Material("pink", shift=0.02, gloss=0.3)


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


def bomb(shell=items.IRON):
    return resized(items.bomb(0.12, shell), 1.12, (-1.4, -12.4, 0))


def resized(model, scale, at=(0, 0, 0)):
    """O mesmo modelo em outra escala e outro lugar."""
    out = Model()
    out.materials = model.materials
    out.parts = [(k, b, o * scale + np.array(at, float), s * scale, mat, bl * scale, r * scale) for k, b, o, s, mat, bl, r in model.parts]
    out.stamps = [(at0 * scale + np.array(at, float), n, rows, colors, depth, flip) for at0, n, rows, colors, depth, flip in model.stamps]
    return out


def frisbee():
    return items.frisbee(0.0, tilt=58.0, lean=-16.0)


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
    m = Model()
    m.push((1.0, 1.0, 0), (0, 0, 24), 0.88)
    m.limb((0, -14, 0), (0, -18, 0), 1.4, 1.2, RED)
    m.push((0, -13, 0))
    items.fan(m)
    m.pop()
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


def strong_ears():
    """As Orelhas x2: as mesmas no dobro do tamanho e batendo para cima. O rosto fica no alto,
    para o selo não o cobrir."""
    head = Model()
    giorgino.head(head, (0, 0, 0), eyes=giorgino.TINY, wing=50, wing_size=2.0, freckled=False)
    return resized(head, 0.46, (-1.0, -1.6, 0))


def bazooka():
    """A Bomba x3: o tubo vermelho da bomba forte, com a boca e a culatra de ouro e dois punhos.
    Na boca está a mesma bomba de bico vermelho que sai voando (items.rocket). O tubo sobe para a
    direita, como o pavio das outras duas, e deixa livre o canto do selo."""
    m = Model()
    tube, grip = Material("red", gloss=0.6, shift=0.02), Material("brown")
    with m.push((-1.0, -0.6, 0), (0, 0, 42)):
        m.cylinder((0, 0, 0), 4.6, 11.5, tube, rot=(0, 0, 90), round=0.6)
        m.cylinder((-12.6, 0, 0), 6.2, 1.8, GOLD, rot=(0, 0, 90), round=0.6)
        m.cylinder((8.6, 0, 0), 5.8, 1.6, GOLD, rot=(0, 0, 90), round=0.6)
        m.limb((-1.0, -4.0, 0), (-3.4, -10.4, 0), 2.0, 1.8, grip)
        m.limb((4.6, -4.0, 0), (4.0, -8.6, 0), 1.7, 1.5, grip)
        m.ball((15.0, 0, 0), 6.6, items.IRON)
        m.limb((20.0, 0, 0), (24.0, 0, 0), 3.2, 0.9, RED)
    return m


def leash():
    """Guia retrátil de passeio: a caixa com o vão da mão e o carretel, marcado com uma pata, a
    fita que sai dela e o mosquetão na ponta. Enrolada e com a coleira na ponta, ela virava duas
    argolas soltas ou uma chupeta."""
    m = Model()
    shell, hook = Material("teal", gloss=0.6, shift=-0.02), Material("steel", gloss=0.8, shift=0.10)
    with m.push((4.0, 7.0, 0), (0, 0, -38), 0.92):
        _bent(m, [(-5.8, -3.0), (-6.6, 6.0), (-3.6, 11.0), (3.6, 11.4), (7.0, 7.0), (6.6, -2.0)], 2.5, shell, 1.0)
        m.cylinder((0, -4.6, 0), 9.4, 3.6, shell, rot=(90, 0, 0), round=1.8)
        m.cylinder((0, -4.6, 3.4), 6.0, 0.9, Material("bone", shift=0.16), rot=(90, 0, 0), round=0.4)
        m.stamp((0, -4.6, 5.0), ["..k.k..", "k.k.k.k", "k.....k", "..kkk..", ".kkkkk.", ".kk.kk."], {"k": palette.RAMPS["teal"][0]}, depth=9)
    turn = [math.radians(a) for a in range(90, 271, 20)]
    _bent(m, [(-4.0, -0.6)] + [(-8.8 + 4.4 * math.cos(a), -5.0 + 4.4 * math.sin(a)) for a in turn] + [(3.4, -9.4)], 1.7, STRAP)
    with m.push((4.0, -9.4, 1.0), (0, 0, 82)):
        m.limb((0, 1.0, 0), (0, -2.0, 0), 2.0, 2.0, hook)
        turn = [math.radians(a) for a in range(90, 346, 15)]
        _bent(m, [(4.5 * math.cos(a), -8.0 + 5.2 * math.sin(a)) for a in turn], 1.2, hook)
    return m


def _bent(m, points, radius, material, blend=0.0):
    """Um tubo que passa pelos pontos, no plano do ícone."""
    for a, b in zip(points, points[1:]):
        m.limb((*a, 0), (*b, 0), radius, radius, material, blend)


def chest():
    """Fora do chão, o ouro dele não escurece embaixo."""
    return resized(objects.chest(0.0, foot=0.0), 0.66, (0, -12.6, 8))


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


def hourglass():
    """Ampulheta, para o tempo do jogo inteiro. Sem colunas dos lados, que fechavam a cintura
    do vidro e a deixavam com cara de lanterna."""
    m = Model()
    pane, sand = Material("steel", shift=0.12, gloss=0.9), Material("orange", shift=0.12, gloss=0.2)
    for side in (-1, 1):
        m.cylinder((0, side * 13.2, 0), 10.6, 1.9, GOLD, round=1.2)
        m.ball((0, side * 6.8, 0), (8.2, 6.4, 8.2), pane)
    m.cylinder((0, 0, 0), 2.0, 2.0, pane)
    # O resto da areia em cima, o fio que cai e o monte embaixo.
    m.ball((0, 4.4, 1.6), (5.4, 2.8, 6.9), sand)
    m.limb((0, 2.0, 2.0), (0, -5.0, 6.8), 0.75, 0.75, sand)
    m.ball((0, -8.6, 1.2), (7.5, 4.6, 7.8), sand)
    return m
