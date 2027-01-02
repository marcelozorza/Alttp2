"""A pira que se acende para abrir uma porta (mechanics/timed_torch.gd): um cesto de grade de
ferro, em meia esfera, com a lenha à vista entre as barras e duas toras cruzadas em cima. Apagada,
a lenha está meio queimada, com carvão onde o fogo já esteve."""

import math
from functools import partial

import numpy as np

from .. import fx
from ..sdf import Material, Model, along
from .props import grain

IRON = Material("iron", gloss=0.6, shift=0.14)
IRON_LOW = Material("iron", shift=-0.08)
# As barras são mais claras que as pernas, para a grade se ver contra a sombra do cesto.
BAR = Material("iron", gloss=0.6, shift=0.26)
GOLD = Material("gold", gloss=0.7, shift=0.03)
# O que se vê no fundo do cesto: sombra ou brasa.
HOLLOW = {False: Material("brown", shift=-0.42), True: Material("fire", glow=0.36)}

# A pira fica um pouco atrás da origem, em que o pé dela encosta no chão.
DEEP = -14.0
# A altura da beira do cesto, o raio dela e quanto do raio ele tem de fundura.
RIM, WIDE, BOWL = 33.0, 20.0, 0.94
BARS, THICK = 12, 1.3
# Onde o fogo já esteve: no alto, onde as duas toras se cruzam, e até onde ele chegou.
HEART, SPREAD = np.array([-6.0, RIM + 14.0, DEEP + 6.0]), np.array([14.5, 17.0, 15.0])


def _rings(local, _model, _part):
    """Os anéis da madeira cortada."""
    across = np.hypot(local[:, 0], local[:, 2])
    return {}, np.where(np.abs(across % 2.8 - 1.5) < 0.5, -0.16, 0.0).astype(np.float32)


def _cracks(local, _model, _part):
    """A casca queimada, aberta em fendas de brasa."""
    a, b = local[:, 1], np.arctan2(local[:, 2], local[:, 0])
    open_ = np.abs(np.sin(a * 0.42 + np.sin(b * 2.0) * 1.2)) < 0.16
    return {"fire": open_}, np.where(open_, 0.20, 0.0).astype(np.float32)


def _charred(wood):
    """A madeira meio queimada: inteira nas pontas e, perto do meio, carvão rachado, com cinza nas
    fendas e um resto de brasa no fundo de uma ou outra."""

    def paint(local, point, part):
        _ramps, tone = wood.paint(local, point, part)
        a, b = local[:, 1], np.arctan2(local[:, 2], local[:, 0])
        far = np.linalg.norm((point - HEART) / SPREAD, axis=1) + 0.10 * np.sin(a * 1.1 + np.sin(b * 3) * 1.6)
        char, scorched = far < 1.0, far < 1.22
        # As fendas do carvão, em volta e ao longo da tora, só aqui e ali.
        ring, split = np.abs(np.sin(a * 0.52 + 0.4)), np.abs(np.sin(b * 2.5 + a * 0.1))
        crack = char & (np.minimum(ring, split) < 0.17)
        ember = crack & (far < 0.60) & (np.sin(a * 0.9 + b * 1.3) > 0.35)
        ash = crack & ~ember & (np.sin(a * 0.7 + b * 2.1) > 0.0)
        return {"iron": char & ~ember, "fire": ember}, np.select([ember, ash, crack, char, scorched], [-0.30, -0.02, -0.44, -0.29, -0.24], tone).astype(np.float32)

    return Material(wood.ramp, shift=wood.shift, paint=paint)


# A casca e a ponta cortada, da sombra à luz: fria e em brasa.
BARK = {
    False: [_charred(grain("brown", shift)) for shift in (-0.18, -0.10, 0.02)],
    True: [Material("brown", shift=shift, paint=_cracks) for shift in (-0.34, -0.30, -0.26)],
}
CUT = {
    False: [_charred(Material("tan", shift=shift, paint=_rings)) for shift in (-0.10, 0.10, 0.18, 0.26)],
    True: [Material("fire", glow=glow) for glow in (0.40, 0.50, 0.58, 0.58)],
}
# A lenha, a partir do meio da boca do cesto: de onde a onde, a grossura, a casca e a ponta.
WOOD = (
    ((-6.8, -8.0, -2), (-6.8, -8.0, 14), 5.6, 0, 0),
    ((6.6, -8.6, -2), (6.6, -8.6, 14), 5.4, 0, 0),
    ((-14.0, 6.0, -11), (14.0, 6.6, -10), 4.6, 0, 1),
    ((-12.0, 4.0, 0), (-12.0, 3.8, 13.0), 4.8, 0, 1),
    ((-0.6, 5.0, 0), (-0.6, 4.8, 15.4), 5.8, 0, 3),
    ((11.6, 3.8, 0), (11.6, 3.6, 13.4), 5.0, 0, 2),
    ((-15.0, 6.0, -7), (14.0, 25.0, -5), 4.6, 1, 3),
    ((15.0, 6.0, -3), (-13.0, 24.0, -1), 4.6, 2, 2),
)
# As línguas de cada tamanho de fogo, do fundo para a frente: lugar, largura e altura.
FIRES = {
    "big": (((0.0, 3.0, -3.0), 42.0, 52.0), ((-11.0, 2.0, -6.0), 27.0, 36.0), ((11.5, 2.0, -5.5), 27.0, 39.0), ((0.0, 1.0, 12.0), 22.0, 23.0)),
    "mid": (((0.0, 3.0, -3.0), 34.0, 41.0), ((-9.5, 2.0, -6.0), 23.0, 28.0), ((10.0, 2.0, -5.5), 23.0, 30.0), ((0.0, 1.0, 12.0), 19.0, 19.0)),
    "small": (((0.5, 3.0, -3.0), 25.0, 32.0), ((5.0, 1.0, 12.0), 17.0, 17.0)),
}


def brazier(fire="", t=0.0):
    """fire é o tamanho do fogo (FIRES), ou nada, na pira apagada. t é o momento da chama, de 0
    a 1."""
    lit = bool(fire)
    m = Model()
    with m.push((0, 0, DEEP)):
        _legs(m)
        with m.push((0, RIM, 0)):
            m.cylinder((0, -9.4, -2), 9.0, 7.6, HOLLOW[lit], top=15.0, round=1.0)
            _basket(m)
            for a, b, thick, bark, cut in WOOD:
                _log(m, a, b, thick, BARK[lit][bark], CUT[lit][cut])
            for i, (at, wide, tall) in enumerate(FIRES.get(fire, ())):
                tongue = partial(fx.flame, seed=1.0 + i * 1.7, sparks=0 if i else 2)
                m.air(at, tongue, (wide, tall), (t + i * 0.31) % 1.0)
    return m


def _legs(m):
    """Quatro pernas de ferro, com sapatas de ouro e um aro que as prende."""
    for i in range(4):
        turn = math.tau * (i + 0.5) / 4
        across, along_z = math.cos(turn), math.sin(turn)
        spots = [(r * across, y, r * along_z) for r, y in ((15.0, 1.0), (11.8, 6.6), (7.0, 15.4))]
        for one, other in zip(spots, spots[1:]):
            m.limb(one, other, 2.0, 2.0, IRON)
        m.ball(spots[0], (2.8, 1.8, 2.8), GOLD)
    m.ring((0, 7.0, 0), 11.0, 1.1, IRON_LOW)


def _basket(m):
    """A beira, um aro no meio e as barras, que se juntam embaixo."""
    m.ring((0, 0, 0), WIDE, 1.9, GOLD)
    waist = math.radians(38)
    m.ring((0, -WIDE * BOWL * math.sin(waist), 0), WIDE * math.cos(waist), THICK, BAR)
    for i in range(BARS):
        turn = math.tau * (i + 0.5) / BARS
        spots = []
        for step in range(6):
            down = math.radians(86 * step / 5)
            r = WIDE * math.cos(down)
            spots.append((r * math.cos(turn), -WIDE * BOWL * math.sin(down), r * math.sin(turn)))
        for one, other in zip(spots, spots[1:]):
            m.limb(one, other, THICK, THICK, BAR)


def _log(m, a, b, thick, bark, cut):
    """Uma tora de a até b, com as duas pontas cortadas à vista."""
    a, b = np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    with m.push(tuple((a + b) / 2), along(b - a)):
        m.cylinder((0, 0, 0), thick, long / 2, bark, round=0.7)
        for end in (-1, 1):
            m.cylinder((0, end * long / 2, 0), thick - 1.2, 0.7, cut, round=0.2)
