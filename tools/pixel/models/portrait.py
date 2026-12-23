"""O Giorgino em tamanho grande, da cintura para cima, para a tela de título.

É o mesmo cachorro dos quadros do jogo, com o que só cabe neste tamanho: íris
castanha, boca aberta, pelo com mechas e a medalha da coleira gravada."""

import copy
import math

import numpy as np

from ..sdf import Material, Model
from .giorgino import TAG, TONGUE

SCALE = 6.6


def _tufts(points, seed, across=1.15, along=0.32):
    """Mechas: ruído esticado na direção do pelo, de -1 a 1."""
    x, y, z = points.T
    a = x * across + z * 0.8 + np.sin(y * 0.55 + seed) * 0.5
    b = y * along + seed
    wave = np.sin(a * 4.1 + np.sin(b * 5.0) * 1.6) * np.sin(b * 7.3 + a * 1.7)
    return wave + 0.6 * np.sin(a * 9.7 + b * 11.0 + seed * 3.0)


def _fur(seed, strength):
    def paint(_local, model, _part):
        t = _tufts(model / SCALE, seed)
        return {}, (np.where(t > 0.75, 1.0, np.where(t < -0.85, -1.0, 0.0)) * strength).astype(np.float32)

    return paint


def _brindle(seed):
    """Tigrado de marrom sobre o preto, com a borda das faixas em mechas."""

    def paint(_local, model, _part):
        p = model / SCALE
        x, y, z = p.T
        rough = _tufts(p, seed) * 0.22
        wave = np.sin(y * 0.95 + np.sin(x * 0.55 + seed) * 1.4 + z * 0.35 + seed) + rough
        gate = np.sin(x * 0.8 + seed * 2.0) * np.cos(z * 0.6 + y * 0.3) + rough * 0.5
        band = np.where((wave > 0.50) & (gate > -0.15), 0.20, 0.0) + np.where((wave > 0.82) & (gate > 0.0), 0.15, 0.0)
        return {}, (band + np.where(rough > 0.26, 0.09, 0.0)).astype(np.float32)

    return paint


FUR = Material("fur", shift=0.05, paint=_fur(0.4, 0.13))
MUZZLE = Material("fur", shift=0.07, paint=_fur(1.9, 0.07))
COAT = Material("coat", shift=-0.20, contrast=0.85, paint=_brindle(0.6))
EAR = Material("coat", shift=-0.20, contrast=0.85, paint=_brindle(2.1))
EAR_IN = Material("brown", shift=0.16, contrast=0.8, paint=_fur(2.6, 0.10))
COLLAR = Material("pink", gloss=0.35)
NOSE = Material("nose", gloss=0.8, shift=0.04)
MOUTH = Material("red", shift=-0.34, contrast=0.4)
BLACK = Material("nose", shift=-0.40, contrast=0.2)
IRIS = Material("orange", shift=-0.16, contrast=0.9)
GLINT = Material("steel", glow=0.99)
LID = Material("tan", glow=0.66)
TOOTH = Material("bone", shift=0.2)
CROWN = Material("gold", gloss=0.6, shift=0.06)
GEM = Material("red", gloss=0.9, shift=0.10)


def _eye(m, side, look):
    with m.push((side * 5.5, 1.5, 9.5), (4, side * 24, 0)):
        if look in ("shut", "happy"):
            # A pálpebra cai na piscada e faz um arco para cima no sorriso.
            curve = 1.3 if look == "shut" else -1.9
            for i in range(9):
                a = math.radians(200 + i * 140 / 8)
                m.ball((math.cos(a) * 2.6, (0.9 if curve > 0 else -0.6) + math.sin(a) * curve, 1.5), 0.46, BLACK if curve > 0 else LID)
            return
        if look == "half":
            # Só a metade de baixo à vista, sob a borda escura da pálpebra.
            m.ball((0, -1.0, 0), (2.7, 1.7, 1.4), BLACK)
            m.ball((0, -1.2, 0.75), (2.0, 1.2, 1.1), IRIS)
            m.ball((0, -0.9, 1.2), (1.4, 1.1, 0.9), BLACK)
            for side in (-1, 1):
                m.limb((side * 2.5, -0.5, 1.0), (0, 0.5, 1.7), 0.42, 0.5, BLACK)
            return
        m.ball((0, 0, 0), (2.75, 2.85, 1.5), BLACK)
        m.ball((0, -0.25, 0.75), (2.1, 2.2, 1.2), IRIS)
        m.ball((0.0, 0.0, 1.35), (1.45, 1.6, 0.9), BLACK)
        m.ball((-0.75, 0.95, 2.2), 0.62, GLINT)
        m.ball((0.75, -0.85, 2.1), 0.30, GLINT)


def _crown(m):
    """A coroa do Rei de Ferro, grande demais para ele."""
    with m.push((0.4, 12.6, 2.2), (-14, 0, -7)):
        m.ring((0, 0, 0), 6.4, 1.15, CROWN)
        m.cylinder((0, 1.6, 0), 6.7, 1.7, CROWN, round=0.4)
        for i in range(8):
            a = math.radians(i * 45)
            x, z = math.sin(a) * 6.4, math.cos(a) * 6.4
            tall = 7.4 if i % 2 == 0 else 5.6
            m.limb((x, 2.6, z), (x * 1.12, tall, z * 1.12), 1.7, 0.45, CROWN)
            m.ball((x * 1.13, tall + 0.7, z * 1.13), 0.95, CROWN)
            m.ball((x * 1.13, 1.5, z * 1.13), (0.95, 0.95, 0.95), GEM)


def bust(look="open", ear=0.0, breath=0.0, lift=None, sway=0.0, pant=0.0, crown=False):
    """look é a expressão dos olhos: open, half, shut ou happy. ear levanta a orelha
    em pé e balança a dobrada, breath enche o peito, lift ergue a cabeça, sway a
    inclina, em graus, e pant abre a boca e põe a língua para fora."""
    lift = breath if lift is None else lift
    pose = _bust(look, ear, breath, lift, sway, pant, crown)
    return _stuck(pose, _bust(look, 0.0, 0.0, 0.0, 0.0, 0.0, crown))


def _stuck(model, rest):
    """Prende o pelo às peças: a pintura lê cada ponto onde ele estaria na pose de
    repouso, e as mechas não escorregam quando a cabeça se mexe."""

    def at_rest(paint):
        def painted(local, _model, part):
            spots = np.empty_like(local)
            for i in np.unique(part):
                _kind, turn, at = rest.parts[i][:3]
                spots[part == i] = local[part == i] @ turn.T + at
            return paint(local, spots, part)

        return painted

    model.materials = [copy.copy(material) for material in model.materials]
    for material in model.materials:
        if material.paint:
            material.paint = at_rest(material.paint)
    return model


def _bust(look, ear, breath, lift, sway, pant, crown):
    m = Model()
    m.push(scale=SCALE)
    # Peito e ombros, que somem atrás da grama.
    m.ball((0, -30.0, -2), (13.5 + breath * 0.3, 14.0, 9.5), FUR)
    m.ball((-8.2, -26.0, -1), (6.2, 8.6, 6.4), FUR, blend=4)
    m.ball((8.2, -26.0, -1), (6.2, 8.6, 6.4), FUR, blend=4)
    m.limb((0, -24, -1), (0, -9, 0), 9.2, 8.0, FUR, blend=5)
    m.ring((0, -14.6 + breath * 0.15, 0.4), 9.3, 1.75, COLLAR, rot=(14, 0, 0))
    m.ball((0, -18.8 + breath * 0.15, 10.4), (2.9, 3.0, 1.1), TAG)
    m.ball((0, -16.2 + breath * 0.15, 10.3), 0.9, TAG)
    with m.push((0, lift * 0.35, 0.6), (0, 0, -4 + sway)):
        # Crânio largo, bochechas e focinho.
        m.ball((0, 0.4, 0), (13.0, 11.4, 10.8), COAT)
        m.ball((0, -3.2, 5.6), (9.8, 7.4, 6.4), COAT, blend=5)
        m.ball((-6.4, -5.2, 5.0), (5.6, 5.6, 5.2), FUR, blend=2)
        m.ball((6.4, -5.2, 5.0), (5.6, 5.6, 5.2), FUR, blend=2)
        # Boca aberta, com a língua, por trás do focinho.
        jaw = pant * 0.5
        m.ball((0, -9.8 - jaw, 7.6), (5.0, 3.9, 4.6), MUZZLE, blend=2)
        m.ball((0, -8.7 - jaw * 0.6, 10.0), (4.3, 3.1 + jaw * 0.3, 3.2), MOUTH)
        m.ball((0, -9.9 - jaw * 1.3, 11.6 + jaw * 0.4), (3.0, 2.0 + jaw * 0.4, 2.2), TONGUE)
        for side in (-1, 1):
            m.ball((side * 3.3, -5.0, 11.2), (4.2, 3.5, 4.4), MUZZLE, blend=2.2)
            m.ball((side * 2.9, -7.7, 12.4), (0.55, 0.9, 0.5), TOOTH)
        m.ball((0, -3.2, 12.6), (4.0, 3.2, 4.4), MUZZLE, blend=2.5)
        # Risca branca da testa até o focinho.
        m.limb((0, 10.2, 5.4), (0, 1.0, 11.2), 1.1, 2.4, MUZZLE, blend=0.8)
        m.ball((0, -1.6, 16.4), (3.1, 2.2, 1.9), NOSE)
        m.ball((-1.35, -2.2, 17.7), (0.65, 0.5, 0.5), BLACK)
        m.ball((1.35, -2.2, 17.7), (0.65, 0.5, 0.5), BLACK)
        for side in (-1, 1):
            _eye(m, side, look)
        # Orelha em pé, do lado direito da tela, e a dobrada.
        with m.push((7.8, 8.6, -0.5), (-4 + ear * 8, -16, -17 - ear * 9)):
            m.ball((0, 6.6, 0), (5.2, 11.4, 2.6), EAR)
            m.ball((0.2, 5.8, 1.9), (3.1, 7.8, 1.5), EAR_IN)
        with m.push((-8.8, 7.6, 0), (4, 12, 34 + ear * 6)):
            m.ball((-0.6, 2.8, 0), (4.8, 5.6, 2.8), EAR, blend=2)
        with m.push((-13.4, 9.0, 1.6), (8, 0, -34 + ear * 10)):
            m.ball((-0.6, -4.6, 0.4), (4.6, 7.6, 2.6), EAR, blend=2)
        if crown:
            _crown(m)
    m.pop()
    return m
