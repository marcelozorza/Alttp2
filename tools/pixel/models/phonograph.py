"""A vitrola da sala da pantera (mechanics/disc_socket.gd): um móvel de madeira laranja preso na
parede, como o aparador da casa do Giorgino, com o prato deitado, o braço da agulha e uma corneta
de latão do lado. O prato vazio é de ferro nu e escuro, só com o pino, e só a beira é do verde da
borracha do frisbee: aberta, ela acende, e é ali que ele cai e gira como um disco. Nada de verde
por dentro, para o prato vazio não parecer o disco já posto. A tampa é de ferro. Levantada,
mostra o forro de dentro; fechada, tapa o prato e leva uma trava, tudo no cinza de quem já foi
usado."""

import math

import numpy as np

from ..sdf import Material, Model, along
from . import items
from .props import grain

# O prato: onde fica o meio dele, o raio e a altura do disco deitado nele.
PLATTER = (-5.0, 1.4, 1.0)
PLATTER_RADIUS = 14.6
DISC_REST = 3.2
# O móvel: meia largura, meia altura e meia fundura. O alto dele fica em y = 0.
CABINET = (24.0, 5.0, 17.0)
WOOD = grain("orange", -0.20, 0.5, axis=0, strength=0.08)
FRONT = grain("orange", -0.02, 0.5, axis=0, strength=0.06)
IRON = Material("iron", gloss=0.5, shift=-0.08)
DARK_IRON = Material("iron", gloss=0.3, shift=-0.22)
LINING = Material("wine", shift=-0.10)
# O prato vazio: ferro nu, escuro e fosco, sem sulco, que lembraria um disco.
BARE = Material("iron", shift=-0.14, contrast=0.8)
BRASS = Material("gold", gloss=0.6, shift=-0.02)
HOLLOW = Material("coat", shift=-0.5)
ARM = Material("steel", gloss=0.7, shift=0.10)
# O que perde a cor quando ela se fecha.
DULL = Material("iron", shift=-0.24, contrast=0.6)
DULL_WOOD = grain("brown", -0.10, 0.5, axis=0, strength=0.06)
# O braço da agulha: o pé, a ponta descansando fora do prato e a ponta em cima do disco.
PIVOT = (17.0, 0.0, -11.0)
PARKED = (18.6, 0.0, 9.0)
ON_DISC = (2.4, 0.0, 6.0)
# A corneta: de onde sai o cano, a boca e o raio dela.
HORN_FOOT = (17.0, 2.0, -13.0)
HORN_BEND = (26.0, 12.0, -13.0)
HORN_MOUTH = (38.0, 17.0, -6.0)
BELL = 9.0
# A tampa, em graus: fechada e levantada.
LID_SHUT, LID_OPEN = 0.0, 72.0


def phonograph(state="open", disc=None, lit=0.5, arm=0.0, lid=None, turn=0.0, hand=1, tilt=0.0, horn=0.0, raised=None):
    """Com a origem no meio do prato, que é onde bate o frisbee. disc é a altura do frisbee
    acima do prato, quanto ele pende e o quanto já girou, em graus. lit é a força da luz da
    beira, arm, o quanto o braço já desceu sobre o disco, de 0 a 1, e lid, o ângulo da tampa
    (se não vem, é o do estado).

    turn gira a vitrola em pé, em graus, para a sala: 0 é a da parede do fundo, de frente, e
    nas dos lados ela fica de costas para a parede, virada para a sala e para a câmera, como as
    luminárias. hand -1 é ela espelhada, com o braço e a corneta à esquerda, para ficarem
    atrás na parede do leste. tilt deita a vitrola inteira para a câmera, depois do giro, para
    o prato se ver de cima igual nas três paredes. horn gira a corneta no pé dela, em graus, e
    raised é o ângulo da tampa levantada (LID_OPEN se não vem)."""
    m = Model()
    m.push(rot=(tilt, 0, 0))
    m.push(rot=(0, turn, 0))
    m.push(rot=np.diag([float(hand), 1.0, 1.0]))
    m.push((-PLATTER[0], -PLATTER[1], -PLATTER[2]))
    shut = state == "shut"
    raised = LID_OPEN if raised is None else raised
    lid = (LID_SHUT if shut else raised) if lid is None else lid
    _cabinet(m, shut)
    _horn(m, shut, horn)
    _platter(m, lit, shut)
    _arm(m, 0.0 if shut else arm, shut)
    _lid(m, lid, shut)
    if disc and not shut:
        high, sway, spin = disc
        x, y, z = PLATTER
        # Espelhada, ela gira para o mesmo lado que as outras.
        with m.push((x + sway, y + DISC_REST + high, z), (sway * 4.0, spin * hand, sway * 3.0)):
            items.disc(m)
    return m


def _cabinet(m, shut):
    """O móvel, com a frente de três gavetas como a do aparador, e os dois suportes de ferro que
    o prendem nos tijolos."""
    wide, high, deep = CABINET
    body, front = (DULL_WOOD, DULL_WOOD) if shut else (WOOD, FRONT)
    for way in (-1, 1):
        m.limb((way * 17.0, -high * 2 - 5.0, -deep + 1.0), (way * 17.0, -high * 2, deep - 4.0), 1.4, 1.6, DARK_IRON)
    m.box((0, -high, 0), (wide, high, deep), body, round=1.4)
    for x in (-15.6, 0.0, 15.6):
        m.box((x, -high - 0.4, deep), (7.2, high - 1.6, 0.8), front, round=0.6)
        # O puxador é um ossinho.
        m.box((x, -high - 0.4, deep + 1.0), (2.0, 0.6, 0.5), Material("bone", shift=-0.1), round=0.4)
        for side in (-1, 1):
            m.ball((x + side * 2.2, -high - 0.4 + 0.5, deep + 1.0), 0.9, Material("bone", shift=-0.1))
            m.ball((x + side * 2.2, -high - 0.4 - 0.5, deep + 1.0), 0.9, Material("bone", shift=-0.1))
    # O tampo, um tom mais claro, em volta do prato.
    m.box((0, -0.5, 0), (wide - 1.0, 0.6, deep - 1.0), FRONT if not shut else DULL_WOOD, round=0.5)


def _platter(m, lit, shut):
    """O prato: o ferro nu, com o pino do meio, e a beira de borracha verde, que acende. O verde
    é só da beira, a forma do disco que falta."""
    x, y, z = PLATTER
    rim = DULL if shut or not lit else Material("green", glow=0.80) if lit > 0.9 else Material("green", glow=0.34 + 0.5 * lit)
    m.cylinder((x, y - 0.6, z), PLATTER_RADIUS + 0.6, 0.9, DARK_IRON, round=0.4)
    m.cylinder((x, y + 0.2, z), PLATTER_RADIUS - 0.6, 0.6, BARE, round=0.3)
    m.ring((x, y + 0.5, z), PLATTER_RADIUS, 1.3, rim)
    # O pino do meio.
    m.cylinder((x, y + 2.0, z), 1.0, 1.6, ARM, round=0.4)


def _arm(m, down, shut):
    """O braço da agulha, do pé no canto de trás até a ponta, que vai de descansar fora do prato
    até cima do disco."""
    metal = DULL if shut else ARM
    px, py, pz = PIVOT
    m.cylinder((px, py + 1.6, pz), 3.0, 1.6, DULL if shut else BRASS, round=0.8)
    m.cylinder((PARKED[0], py + 1.6, PARKED[2]), 1.0, 1.6, metal, round=0.4)
    a0 = math.atan2(PARKED[2] - pz, PARKED[0] - px)
    a1 = math.atan2(ON_DISC[2] - pz, ON_DISC[0] - px)
    turn = a0 + (a1 - a0) * down
    reach = math.hypot(PARKED[0] - px, PARKED[2] - pz) * (1 - down) + math.hypot(ON_DISC[0] - px, ON_DISC[2] - pz) * down
    lift = 4.2 + 2.2 * down
    tip = (px + math.cos(turn) * reach, py + lift, pz + math.sin(turn) * reach)
    m.limb((px, py + 3.8, pz), tip, 1.0, 0.9, metal)
    # A cabeça, com a agulha para baixo.
    m.box((tip[0], tip[1] - 0.4, tip[2]), (1.8, 1.2, 2.4), DULL if shut else DARK_IRON, rot=(0, -math.degrees(turn), 0), round=0.5)


def _horn(m, shut, swing):
    """A corneta de latão, do canto de trás, que sobe e se abre para a sala. swing a gira no
    pé, em graus."""
    metal = DULL if shut else BRASS
    bend, mouth = (_from_foot(HORN_BEND), _from_foot(HORN_MOUTH))
    with m.push(HORN_FOOT, (0, swing, 0)):
        m.cylinder((0, -0.8, 0), 3.4, 1.6, DARK_IRON, round=0.6)
        m.limb((0, 0, 0), bend, 1.4, 1.8, metal)
        axis = [b - a for a, b in zip(bend, mouth)]
        length = math.dist(bend, mouth)
        with m.push(bend, along(axis)):
            m.cylinder((0, length / 2, 0), 1.8, length / 2, metal, top=BELL, round=0.4)
            m.ring((0, length, 0), BELL, 0.9, metal)
            m.cylinder((0, length - 0.2, 0), BELL - 1.0, 0.5, HOLLOW)


def _from_foot(point):
    return tuple(a - b for a, b in zip(point, HORN_FOOT))


def horn_mouth(swing=0.0):
    """A boca da corneta, no lugar do modelo antes dos giros, de onde saem as notas."""
    a = math.radians(swing)
    x, y, z = _from_foot(HORN_MOUTH)
    turned = (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))
    return tuple(f + t - p for f, t, p in zip(HORN_FOOT, turned, PLATTER))


def _lid(m, angle, shut):
    """A tampa de ferro, presa atrás, que gira para cima. Fechada, leva a trava na frente."""
    wide, _high, deep = CABINET
    with m.push((0, 0.4, -deep), (-angle, 0, 0)):
        m.box((0, 1.2, deep), (wide, 1.2, deep), DULL if shut else IRON, round=1.0)
        m.box((0, -0.2, deep), (wide - 2.0, 0.5, deep - 2.0), DULL if shut else LINING, round=0.4)
        for way in (-1, 1):
            m.box((way * 9.0, 2.6, deep), (0.9, 0.4, deep - 1.0), DARK_IRON, round=0.3)
        if shut:
            # A trava: a lingueta que desce pela frente e o cadeado.
            m.box((0, 0.6, 2 * deep + 0.6), (3.0, 2.0, 0.7), DARK_IRON, round=0.4)
            m.ring((0, -3.6, 2 * deep + 1.6), 1.8, 0.6, IRON, rot=(90, 0, 0))
            m.box((0, -6.2, 2 * deep + 1.6), (2.6, 2.2, 1.2), DARK_IRON, round=0.6)
    for way in (-1, 1):
        m.cylinder((way * 14.0, 0.6, -deep), 1.2, 3.0, DARK_IRON, rot=(0, 0, 90))
