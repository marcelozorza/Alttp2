"""A manivela da sala da toupeira: um guincho de ferro na parede, com a roda dentada, a corrente
que sobe para o teto e o braço que gira. Na ponta do braço está o mesmo gancho dos postes, que é
onde a guia prende, e no eixo, uma lâmpada do rosa da guia. Puxada, ela solta a pedra do teto e
trava, escura, até as três terem sido usadas.

Na parede do fundo, a roda fica na chapa aparafusada na pedra. Nas dos lados ela sai da parede num
suporte, como o lampião da mina, virada para a sala e com a cara ainda à vista. Nas três a corrente
sobe reta para o teto e o gancho fica em pé."""

import math

import numpy as np

from ..sdf import Material, Model, rotation
from .objects import leash_hook

PLATE = Material("iron", gloss=0.3, shift=-0.22)
IRON = Material("iron", gloss=0.5, shift=-0.08)
GEAR = Material("iron", gloss=0.7, shift=0.10)
CHAIN = Material("steel", gloss=0.6, shift=-0.06)
ARM = Material("pink", gloss=0.6, shift=0.02)
GOLD = Material("gold", gloss=0.6)
# A mesma peça travada: sem cor e sem brilho.
DULL = Material("iron", shift=-0.24, contrast=0.6)
DULL_ARM = Material("iron", shift=-0.12, contrast=0.8)
FACING = (90, 0, 0)
# O comprimento do braço, do eixo ao pé do gancho, e o ângulo dele, em graus a partir da
# direita: à espera e puxado para dentro da sala.
REACH = 23.0
UP, DOWN = 16.0, -64.0
TEETH = 12
HOOK_SIZE = 0.62
# Até que altura a corrente se vê, e de onde em diante ela escurece.
CHAIN_TOP, CHAIN_DIM = 36.0, 24.0
# Nas paredes dos lados, a roda se vira SIDE_YAW graus para a sala, como as luminárias. O braço
# espera em pé, SIDE_LIFT graus acima do da parede do fundo, e cai para dentro da sala, de onde a
# guia o puxa. A chapa do suporte fica a MOUNT do eixo, com a corrente entre ela e a roda.
SIDE_YAW, SIDE_LIFT = 40.0, 90.0
MOUNT = 22.0
# O ponto do gancho em que a argola da guia prende, no desenho do gancho (objects.leash_hook).
CATCH = (-3.5, 18.5)


def crank(angle=UP, lit=0.5, side=0, locked=False):
    """Virada para +z, com o eixo na origem. angle é o do braço na parede do fundo, e lit, a força
    da luz. side é a parede de onde ela sai, como nas luminárias: 0 a do fundo, 1 a do oeste e -1
    a do leste, que é a do oeste espelhada e desenhada de novo, com a luz do mesmo lado."""
    m = Model()
    gear, metal = (DULL_ARM, DULL) if locked else (GEAR, IRON)
    if side:
        m.push(rot=np.diag([float(side), 1.0, 1.0]))
        _bracket(m, metal, gear)
    else:
        _plate(m, metal, gear)
    yaw, turn = _pose(angle, side)
    with m.push(rot=(0, yaw, 0)):
        _chain(m, angle, locked)
        with m.push(rot=(0, 0, turn)):
            _wheel(m, lit, locked, gear, metal)
    with m.push(_hook_at(angle, side), scale=HOOK_SIZE):
        leash_hook(m, DULL_ARM if locked else None)
    return m


def catch_at(angle, side=0):
    """Onde a argola da guia prende no gancho, com o braço a angle graus na parede do fundo."""
    x, y, z = _hook_at(angle, side)
    return ((x + CATCH[0] * HOOK_SIZE) * (side or 1), y + CATCH[1] * HOOK_SIZE, z)


def _pose(angle, side):
    """Quanto a roda se vira para a sala e o giro do braço, conforme a parede."""
    return (SIDE_YAW, angle + SIDE_LIFT) if side else (0.0, angle)


def _hook_at(angle, side):
    """O pé do gancho, na ponta do braço, antes do espelho da parede do leste."""
    yaw, turn = _pose(angle, side)
    a = math.radians(turn)
    x, y, z = rotation(0, yaw, 0) @ np.array([REACH * math.cos(a), REACH * math.sin(a), 6.0])
    return (x, y - 4.0 * HOOK_SIZE, z)


def _plate(m, metal, gear):
    """A chapa aparafusada na parede do fundo."""
    m.box((0, 0, -6.0), (39.0, 9.0, 2.2), PLATE, round=2.0)
    for way in (-1, 1):
        m.box((way * 33.0, 0, -4.4), (6.4, 11.4, 2.4), metal, round=2.2)
        for high in (-6.4, 6.4):
            m.ball((way * 33.0, high, -1.6), 2.0, gear)


def _bracket(m, metal, gear):
    """O suporte da parede do oeste: a chapa alta, vista de quina, e as duas escoras que vão dela
    às costas da roda."""
    m.box((-MOUNT, 0, -2.0), (1.8, 22.0, 7.0), PLATE, round=1.0)
    x, _, z = rotation(0, SIDE_YAW, 0) @ np.array([0.0, 0.0, -7.0])
    for high in (-16.0, 16.0):
        m.limb((-MOUNT, high, -3.0), (x, high * 0.12, z), 2.0, 2.2, metal)
        m.ball((-MOUNT + 1.8, high * 1.1, 3.0), 2.0, gear)


def _wheel(m, lit, locked, gear, metal):
    """A roda dentada, o braço por cima dela e a lâmpada do eixo."""
    m.ring((0, 0, -2.0), 14.2, 3.0, gear, rot=FACING)
    m.cylinder((0, 0, -3.6), 13.0, 1.0, DULL if locked else PLATE, rot=FACING)
    for i in range(TEETH):
        a = i * math.tau / TEETH
        with m.push((18.2 * math.cos(a), 18.2 * math.sin(a), -2.0), (0, 0, math.degrees(a))):
            m.box((0, 0, 0), (2.6, 2.0, 2.0), gear, round=0.6)
    for i in range(2):
        with m.push(rot=(0, 0, 45 + 90 * i)):
            m.box((0, 0, -2.4), (13.0, 1.8, 1.2), gear, round=0.6)
    m.limb((0, 0, 3.4), (REACH, 0, 3.4), 3.8, 3.2, DULL_ARM if locked else ARM)
    m.cylinder((0, 0, 3.0), 7.0, 2.4, metal if locked else GOLD, rot=FACING, round=0.8)
    m.ball((0, 0, 5.0), (4.6, 4.6, 2.8), Material("pink", glow=0.36 + 0.58 * lit) if lit else DULL)


def _chain(m, angle, locked):
    """A corrente que sobe da roda para o escuro do teto, um elo de frente e um de lado, e anda
    com ela."""
    run = math.radians(UP - angle) * 17.0
    for i in range(-2, 7):
        y = i * 6.0 + run % 12.0
        if -2.0 < y < CHAIN_TOP:
            metal = DULL if locked or y > CHAIN_DIM + 6.0 else PLATE if y > CHAIN_DIM else CHAIN
            if i % 2:
                m.box((-18.6, y, -3.0), (1.0, 3.6, 1.0), metal, round=0.8)
            else:
                m.ring((-18.6, y, -3.0), 2.5, 1.0, metal, rot=FACING)
