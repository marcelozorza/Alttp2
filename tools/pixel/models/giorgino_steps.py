"""Os passos do Giorgino: a corridinha em pé, o galope nas quatro patas e a passagem de um
para o outro.

A pata apoiada recua, de um quadro para o outro, o mesmo que o chão anda nesse tempo. Por
isso ela gruda onde pisou, em vez de escorregar."""

import math

import numpy as np

from ..sdf import rotation
from .common import joint, moment
from .giorgino import COLLAR, FUR, PAW, SCALE, SPOT, _figure, _goo, arm, body, coiled, head, sword

# Quantos quadros tem cada volta, os ticks de cada um e quanto o chão anda por quadro, nas
# medidas do modelo. O andar foi desenhado para 4,5 pixels de arte por tick, e o jogo passa a
# folha mais depressa quando ele anda mais (DRAWN_SPEED, em player/player_art.gd). A corrida é
# de 7,5 (player/sprint.gd).
WALK_FRAMES, WALK_TICKS = 10, 2
RUN_FRAMES, RUN_TICKS = 9, 2
WALK_GROUND = 4.5 * WALK_TICKS / SCALE
RUN_GROUND = 7.5 * RUN_TICKS / SCALE
# Do tornozelo à ponta do pé, e a altura do tornozelo com o pé inteiro no chão.
TOES, ANKLE = 5.4, 2.6


def _planted(heel, ground, tilts, toes=TOES, ankle=ANKLE):
    """Os quadros do pé no chão: à frente do quadril, altura e inclinação. heel é onde ele
    chega. A ponta fica parada no chão enquanto o corpo passa por cima."""
    first = heel + toes * math.cos(math.radians(tilts[0]))
    for k, tilt in enumerate(tilts):
        angle = math.radians(tilt)
        yield first - ground * k - toes * math.cos(angle), ankle + toes * max(0.0, math.sin(angle)), tilt


# Uma volta de um pé, começando no contato. Em pé, ele chega de calcanhar, assenta, solta o
# calcanhar e sai pela ponta, e o resto é no ar.
FOOT = [
    *_planted(10.8, WALK_GROUND, (-20.0, 0.0, 14.0, 50.0)),
    *[(-12.6, 9.6, 72.0), (-8.4, 11.0, 62.0), (-1.4, 9.4, 34.0), (6.0, 7.4, 8.0), (11.4, 6.0, -10.0), (13.0, 4.4, -20.0)],
]
# A altura do corpo em cada quadro de um passo: cai no apoio e sobe no impulso.
BOB = (0.2, -1.9, -1.5, 0.6, 2.0)
# A volta de uma pata no galope: três quadros no chão e seis no ar.
PAD, WRIST = 3.6, 2.4
GALLOP = [
    *_planted(12.6, RUN_GROUND, (-8.0, 0.0, 44.0), PAD, WRIST),
    *[(-15.0, 7.0, 66.0), (-11.0, 9.6, 58.0), (-3.0, 9.8, 34.0), (6.6, 8.4, 10.0), (13.4, 6.6, -6.0), (15.0, 4.4, -10.0)],
]


def _around(t, values):
    """O valor em t de uma volta que se repete, com um valor por quadro."""
    at = t % 1.0 * len(values)
    k = int(at)
    now, then = (np.array(values[i % len(values)], float) for i in (k, k + 1))
    return now + (then - now) * (at - k)


def _leg(m, side, hip, ankle, tilt, out=0.12):
    """Perna de joelho para a frente. tilt baixa a ponta do pé, em graus."""
    knee, end = joint(hip, ankle, 7.3, 7.3, (side * out, 0.0, 1.0))
    m.limb(hip, knee, 4.4, 3.5, FUR, blend=2.5)
    m.limb(knee, end, 3.4, 3.0, FUR, blend=2)
    with m.push(end, (tilt, 0, 0)):
        m.ball((0, -0.2, 1.8), (3.5, 2.5, 4.5), FUR, blend=1.5)
        m.ball((0, -0.4, TOES), (3.0, 1.9, 1.8), PAW)


def walk(t, yaw=0.0, goo=False):
    """A corridinha em pé. A cabeça, a orelha, o rabo e a lâmina chegam um quadro depois do
    corpo. De lado, a lâmina vai quase deitada, para não tapar as pernas."""
    aside = yaw == 90.0
    way = math.cos(t * math.tau)
    bob, before = (float(_around(at * 2, BOB)) for at in (t, t - 1.0 / WALK_FRAMES))
    rise = bob - before
    twist = -way * (3.0 if aside else 8.0)
    m = _figure()
    for side, own in ((-1, t), (1, t + 0.5)):
        ahead, height, tilt = _around(own, FOOT)
        _leg(m, side, (side * 4.3, 14.5 + bob, ahead * 0.12), (side * 4.2, height, ahead), tilt)
    # O peso vai para cima do pé que está no chão.
    m.push((-math.cos((t - 0.15) * math.tau) * 0.9, 0, 0))
    body(m, lean=8.0, twist=twist, bob=bob, squash=1.0 + bob * 0.018, tail=math.sin(t * math.tau) * 0.7, curl=-0.35 + rise * 0.16)
    if aside:
        hand = arm(m, -1, (-10.0, 5.8 - rise * 0.3, 3.0 - way * 3.6))
        sword(m, hand, (-0.16, 0.30 - rise * 0.05, 0.90))
    else:
        hand = arm(m, -1, (-10.6, 3.4 + abs(way) * 1.0, 1.6 - way * 5.0))
        sword(m, hand, (-0.55, -0.30 + way * 0.10, 0.76))
    # A pata livre vai à frente até o queixo e volta só até o quadril.
    arm(m, 1, (9.6, 4.4 + way * 2.4, 3.4 + way * 6.2), pole=(0.5, -1, 0) if aside else (0, -0.6, -0.8))
    m.push((0, 27.4 - rise * 0.45, 1.8), (-4.0 + rise * 1.2, -twist * 0.9, way * 2.0))
    head(m, (0, 0, 0), flop=rise * 0.34, ear_lift=-rise * 0.10, swept=0.30 + rise * 0.06, bend=1.4 + rise * 1.2)
    if goo:
        _goo(m)
    for _ in range(3):
        m.pop()
    return m


# Quem anda abaixado levanta menos o pé.
CROUCHED = FOOT[:4] + [(ahead, height * 0.7, tilt) for ahead, height, tilt in FOOT[4:]]


def prowl(t, yaw=0.0, coil=0.4, shiver=0):
    """Anda segurando a carga, com os passos da corridinha e os joelhos mais dobrados."""
    bob = float(_around(t * 2, BOB)) * 0.6 - 1.4 - 2.6 * coil
    m = _figure()
    for side, own in ((-1, t), (1, t + 0.5)):
        ahead, height, tilt = _around(own, CROUCHED)
        _leg(m, side, (side * 4.6, 14.5 + bob, ahead * 0.12), (side * 4.6, height, ahead), tilt)
    return coiled(m, yaw, bob, coil, shiver=shiver)


def stalk(t, yaw=0.0):
    """O mesmo andar com a carga completa: mais baixo e tremendo."""
    return prowl(t, yaw, 1.0, round(t * WALK_FRAMES) // 2 % 2)


def _paw(m, side, hip, wrist, tilt, bend):
    """Perna do galope. bend é para onde o joelho dobra, 1 para a frente e -1 para trás."""
    knee, end = joint(hip, wrist, 8.2, 8.2, (side * 0.1, 0.0, bend))
    m.limb(hip, knee, 4.0, 3.0, FUR, blend=2.5)
    m.limb(knee, end, 2.9, 2.6, FUR, blend=2)
    with m.push(end, (tilt, 0, 0)):
        m.ball((0, -0.2, 1.2), (2.9, 2.2, 3.4), FUR, blend=1.5)
        m.ball((0, -0.3, PAD), (2.6, 1.8, 1.8), PAW)


# Quanto o rabo se ergue no galope e quanto balança, em cada vista. De frente a ponta dele
# piscava por cima da cabeça, e de costas ele tapava a pinta de trás.
TAIL = {0.0: (-34.0, 1.0), 90.0: (18.0, 1.0), 180.0: (-8.0, 0.5)}


def run(t, yaw=0.0, goo=False):
    """Galope nas quatro patas, com a espada presa na coleira. As da frente pisam em t zero
    e as de trás, meia volta depois. Entre uma pisada e outra ele está no ar: esticado
    antes das da frente, e recolhido, de costas arqueadas, antes das de trás."""
    wave = lambda frames, laps=1: math.cos((t * RUN_FRAMES + frames) / RUN_FRAMES * laps * math.tau)
    stretch, late, later = wave(0.8), wave(-0.5), wave(-1.8)
    bob, rock = wave(0.8, 2) * 1.6, wave(-1.0) * 5.0
    arch = max(0.0, -stretch) * 2.4 - max(0.0, stretch) * 0.5
    trunk, turn = np.array((0, 15.0 + bob, 0)), rotation(rock)
    m = _figure()
    for z, own, bend in ((-9.0 - stretch * 1.8, t + 0.5, 1.0), (9.5 + stretch * 1.8, t, -1.0)):
        for side in (-1, 1):
            ahead, height, tilt = _around(own + side * 0.035, GALLOP)
            hip = trunk + turn @ (side * 4.0, -2.0, z)
            _paw(m, side, hip, (side * 4.2, height, z + ahead), tilt, bend)
    m.push(trunk, turn)
    m.ball((0, -max(0.0, -stretch) * 0.8, -7.0 - stretch * 1.8), (6.6, 6.6, 8.2), FUR)
    m.ball((0, arch, -1.0), (6.0, 6.3, 7.4), FUR, blend=5)
    m.ball((0, 0.8, 5.0 + stretch * 1.8), (6.8, 7.2, 8.4), FUR, blend=5)
    m.ball((0, 6.6 + arch, 0.4), (3.0, 1.8, 3.2), SPOT)
    m.ball((0, 5.4, -9.6 - stretch * 1.8), (2.9, 1.8, 2.9), SPOT)
    lift, sway = TAIL[yaw]
    with m.push((0, 3.0, -13.6 - stretch * 1.8), (lift - late * 16 * sway, 0, 0)):
        m.limb((0, 0, 0), (0, 0, -6.0), 1.9, 1.6, FUR, blend=2)
        with m.push((0, 0, -6.0), ((8.0 - later * 26) * sway, 0, 0)):
            m.limb((0, 0, 0), (0, 0, -6.4), 1.6, 1.0, FUR, blend=2)
    ahead = stretch * 1.8
    m.limb((0, 3.0, 10.0 + ahead), (0, 8.0, 13.0 + ahead), 5.4, 5.0, FUR, blend=3)
    m.ring((0, 7.4, 12.6 + ahead), 5.6, 1.6, COLLAR, rot=(52, 0, 0))
    sword(m, (-6.6, 6.6, 7.0 + ahead), (-0.1, 0.05 - late * 0.05, -1.0), length=20.0)
    m.push((0, 14.4 - late * 0.6, 17.0 + ahead), (-rock * 0.9 + late * 2.0, 0, 0))
    head(m, (0, 0, 0), flop=-0.7 + later * 0.5, ear_lift=0.2 - late * 0.15, swept=0.84 + late * 0.16, bend=1.8 + later * 2.2)
    if goo:
        _goo(m)
    for _ in range(3):
        m.pop()
    return m


def _between(t, table):
    """Uma pose entre duas: de cada linha, o valor em t, seja um número ou um ponto."""
    return {name: moment(t, *ends) if np.isscalar(ends[0]) else np.array([moment(t, *axis) for axis in zip(*ends)]) for name, ends in table.items()}


def _settle(k, yaw, goo, wag, **face):
    """Uma pose de pés no chão, de uma tabela: os pés, as patas da frente a partir do tronco
    e para onde a lâmina aponta no mundo, senão ela iria junto com o tronco."""
    lean, bob, back = k["lean"], k["bob"], k["back"]
    m = _figure()
    for side, foot, tilt in ((-1, k["right"], 0.0), (1, k["left"], k["heel"])):
        _leg(m, side, (side * 4.3, 14.4 + bob, back), foot, tilt, 0.3)
    body(m, lean=lean, bob=bob, back=back, squash=k["squash"], curl=(lean - 50.0 - wag) / 40.0)
    hand = arm(m, -1, k["sword_paw"], (0.3, -1, 0))
    sword(m, hand, rotation(lean).T @ (k["blade"] if yaw == 90.0 else k["blade_away"]))
    arm(m, 1, k["free_paw"], (0.3, -1, 0))
    m.push((0, 27.0, k["neck"]), (k["nod"] - lean * 0.86, 0, 0))
    head(m, (0, 0, 0), **face)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


RISE = {
    "right": [(-4.6, 2.6, 2.0), (-4.5, 2.6, 5.0)],
    "left": [(4.6, 3.8, -9.6), (4.5, 2.6, -4.6)],
    "heel": [30.0, 0.0],
    "lean": [56.0, 25.0],
    "bob": [-3.8, -1.8],
    "back": [-6.4, -1.6],
    "squash": [1.12, 1.0],
    "sword_paw": [(-9.4, 9.4, 11.0), (-9.8, 6.2, 5.6)],
    "free_paw": [(8.4, 8.4, 14.0), (8.8, 5.6, 6.2)],
    "blade": [(-0.20, 0.16, 0.94), (-0.18, 0.14, 0.94)],
    "blade_away": [(-0.56, -0.10, 0.76), (-0.56, -0.22, 0.76)],
    "neck": [4.4, 2.4],
    "nod": [0.0, 0.0],
}


def rise(t, yaw=0.0, goo=False):
    """Das quatro patas a em pé: o tronco sobe, as patas da frente saem do chão, e a espada já
    está na pata. Quando ele começa a correr, passa ao contrário."""
    # Só de lado o rabo se ergue: de frente ele apareceria por cima da cabeça, e de costas
    # taparia a pinta.
    return _settle(_between(t, RISE), yaw, goo, 18.0 if yaw == 90.0 else -34.0, swept=0.75 - t * 0.35, bend=2.6 - t * 1.4, flop=-0.5 + t * 0.4)


HALT = {
    "right": [(-4.4, 2.6, 5.4), (-4.4, 2.6, 1.6)],
    "left": [(4.4, 2.6, -4.0), (4.4, 2.6, -1.0)],
    "heel": [0.0, 0.0],
    "lean": [-4.0, 1.0],
    "bob": [-2.6, 0.5],
    "back": [-1.4, 0.0],
    "squash": [0.95, 1.03],
    "sword_paw": [(-10.4, 4.0, 4.4), (-10.6, 3.0, 3.0)],
    "free_paw": [(10.2, 4.4, 4.0), (9.8, 2.8, 2.2)],
    "blade": [(-0.34, 0.02, 0.92), (-0.56, -0.24, 0.80)],
    "blade_away": [(-0.60, -0.20, 0.76), (-0.62, -0.28, 0.74)],
    "neck": [2.2, 1.4],
    "nod": [7.0, -2.0],
}


def halt(t, yaw=0.0, goo=False):
    """Para de andar: o corpo freia com os joelhos, a orelha passa da cabeça e volta, e a
    lâmina desce até o lugar de quem está parado."""
    return _settle(_between(t, HALT), yaw, goo, -40.0, swept=moment(t, -0.24, 0.12), bend=moment(t, -2.4, 1.0), flop=moment(t, -0.7, 0.4))
