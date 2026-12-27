"""A manivela da sala da toupeira: um guincho de ferro na parede, com a roda dentada, a corrente
que sobe para o teto e o braço que gira. Na ponta do braço está o mesmo gancho dos postes, que é
onde a guia prende, e no eixo, uma lâmpada do rosa da guia. Puxada, ela solta a pedra do teto e
trava, escura, até as três terem sido usadas."""

import math

from ..sdf import Material, Model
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


def crank(angle=UP, lit=0.5, aside=False, locked=False):
    """Virada para +z, com o eixo na origem. angle é o do braço, lit, a força da luz, e aside, a da
    parede do oeste, com o alto para fora da sala. O gancho fica sempre de pé na tela."""
    m = Model()
    m.push(rot=(0, 0, 90) if aside else (0, 0, 0))
    gear, metal = (DULL_ARM, DULL) if locked else (GEAR, IRON)
    # A chapa aparafusada nos tijolos.
    m.box((0, 0, -6.0), (39.0, 9.0, 2.2), PLATE, round=2.0)
    for way in (-1, 1):
        m.box((way * 33.0, 0, -4.4), (6.4, 11.4, 2.4), metal, round=2.2)
        for high in (-6.4, 6.4):
            m.ball((way * 33.0, high, -1.6), 2.0, gear)
    _chain(m, angle, locked)
    with m.push(rot=(0, 0, angle)):
        m.ring((0, 0, -2.0), 14.2, 3.0, gear, rot=FACING)
        m.cylinder((0, 0, -3.6), 13.0, 1.0, DULL if locked else PLATE, rot=FACING)
        for i in range(TEETH):
            a = i * math.tau / TEETH
            with m.push((18.2 * math.cos(a), 18.2 * math.sin(a), -2.0), (0, 0, math.degrees(a))):
                m.box((0, 0, 0), (2.6, 2.0, 2.0), gear, round=0.6)
        for i in range(2):
            with m.push(rot=(0, 0, 45 + 90 * i)):
                m.box((0, 0, -2.4), (13.0, 1.8, 1.2), gear, round=0.6)
        # O braço, por cima da roda.
        m.limb((0, 0, 3.4), (REACH, 0, 3.4), 3.8, 3.2, DULL_ARM if locked else ARM)
        m.cylinder((0, 0, 3.0), 7.0, 2.4, metal if locked else GOLD, rot=FACING, round=0.8)
        m.ball((0, 0, 5.0), (4.6, 4.6, 2.8), Material("pink", glow=0.36 + 0.58 * lit) if lit else DULL)
    a = math.radians(angle)
    with m.push((REACH * math.cos(a), REACH * math.sin(a), 6.0), (0, 0, -90 if aside else 0), HOOK_SIZE):
        with m.push((0, -4.0, 0)):
            leash_hook(m, DULL_ARM if locked else None)
    return m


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
