"""Giorgino: cachorro branco e esguio, cabeça preta tigrada de marrom, risca
branca na testa, uma orelha em pé e outra dobrada, duas manchas pretas nas
costas, coleira rosa. Anda sempre de pé e carrega uma espada curta. Aqui ficam as
peças dele, as manias, o golpe e o voo. O andar e o correr estão em giorgino_steps.py, e o
resto, em giorgino_acts.py."""

import math

import numpy as np

from ..sdf import PITCH, Material, rotation
from . import items
from .common import figure, inside, joint, moment


def _brindle(seed):
    """Tigrado: faixas marrons irregulares sobre o preto."""

    def paint(local, _model, _part):
        x, y, z = local.T
        wave = np.sin(y * 0.95 + np.sin(x * 0.55 + seed) * 1.4 + z * 0.35 + seed)
        gate = np.sin(x * 0.8 + seed * 2.0) * np.cos(z * 0.6 + y * 0.3)
        return {}, np.where((wave > 0.55) & (gate > -0.1), 0.34, 0.0).astype(np.float32)

    return paint


FUR = Material("fur", shift=0.06)
COAT = Material("coat", shift=-0.27, contrast=0.8, paint=_brindle(0.6))
EAR = Material("coat", shift=-0.24, contrast=0.8, paint=_brindle(2.1))
EAR_IN = Material("coat", shift=0.20)
SPOT = Material("coat", shift=-0.30)
PAW = Material("pink", shift=0.10)
COLLAR = Material("pink", gloss=0.3)
TAG = Material("gold", gloss=0.6, shift=0.1)
NOSE = Material("nose", gloss=0.9)
TONGUE = Material("pink", shift=0.05)
MAW = Material("red", shift=-0.34, contrast=0.3)


def _edge(local, _model, _part):
    """O fio claro no lado de cima da lâmina e a sombra no de baixo."""
    across = local[:, 2]
    return {}, np.where(across < -1.4, 0.30, np.where(across > 0.7, -0.14, 0.0)).astype(np.float32)


# Aço médio de qualquer lado que se veja: a luz cheia o deixava da cor do pelo, e de lado
# a espada parecia uma terceira perna.
BLADE = Material("steel", shift=0.12, contrast=0.2, paint=_edge)
HILT = Material("gold", gloss=0.5, shift=0.05)
GRIP = Material("wood")

EYE_COLORS = {"k": "#120d18", "w": "#ffffff", "i": "#7d2f28", "I": "#b5522d", "b": "#996440", "l": "#dfbf85"}
# Olho esquerdo e direito de cada expressão. Os abertos são castanhos, de pupila grande e
# brilho no alto, como no retrato do título, e o aro os separa do pelo preto. A pálpebra é
# clara, senão some.
OPEN = [[".bbb.", "bwkkb", "bkkkb", "biIib", ".bbb."]] * 2
SHUT = [["l...l", ".lll."]] * 2
HAPPY = [[".lll.", "l...l"]] * 2
HURT = [["ll...", "..ll.", "ll..."], ["...ll", ".ll..", "...ll"]]


TINY = [["wkb", "kkb", "bIb"]] * 2
# As sardas do focinho. O corpo é todo branco, sem pintinhas, a pedido de Marcelo.
FRECKLE = {"f": "#97694a"}
FRECKLES = {-1: ["f..", "..f", ".f."], 1: ["..f", "f..", ".f."]}
# As duas pintas pretas em cima da coluna, a do meio das costas e a de onde sai o rabo.
SPINE = [["..ccc..", ".cKKcc.", "cKKcccc", "ccccccc", "kcccccc", ".kkccc."], [".cccc.", "cKKccc", "cccccc", "kccccc", ".kkcc."]]
SPINE_COLORS = {"k": "#140f18", "c": "#211a24", "K": "#322730"}


def wings(m, angle):
    """Orelhas abertas como asas. angle em graus, positivo para cima."""
    for side in (-1, 1):
        with m.push((side * 9.4, 6.4, 0), (0, side * 10, side * angle)):
            m.ball((side * 7.0, 0.8, 0), (9.0, 5.8, 2.6), EAR)
            m.ball((side * 13.0, 1.0, 0), (7.8, 4.2, 2.2), EAR, blend=2)
            m.limb((side * 17.0, 1.4, 0), (side * 22.4, 2.4, 0), 1.9, 0.7, EAR, blend=1.5)
            m.ball((side * 8.0, 0.4, 1.7), (6.8, 3.4, 1.6), EAR_IN)
            m.ball((side * 13.6, 0.8, 1.3), (5.2, 2.0, 1.3), EAR_IN, blend=1)


def head(m, at, rot=(0, 0, 0), eyes=OPEN, mouth=0.0, ear_lift=0.0, flop=0.0, swept=0.0, bend=0.0, wing=None, freckled=True, gape=0.0, snarl=0.0):
    """As orelhas sobem com ear_lift, a dobrada balança com flop, e as duas deitam para
    trás com swept. bend é quanto a ponta da que fica em pé verga para trás. Num rosto
    menor, os olhos são TINY e as sardas não cabem. mouth mostra a língua, gape abre a boca
    num latido, com o queixo caído, e snarl franze o focinho."""
    with m.push(at, rot):
        # Crânio largo e preto, focinho branco.
        m.ball((0, 0, 0), (13.2, 11.6, 11.2), COAT)
        m.ball((0, -3.2, 7.0), (9.6, 7.2, 6.4), COAT, blend=5)
        m.ball((-6.6, -4.6, 5.4), (5.2, 5.6, 5.2), FUR)
        m.ball((6.6, -4.6, 5.4), (5.2, 5.6, 5.2), FUR)
        m.ball((0, -5.2, 10.6), (6.9, 5.2, 6.2), FUR, blend=3)
        m.ball((0, -3.0, 13.6), (4.6, 3.6, 3.8), FUR, blend=3)
        # Risca branca da testa até o focinho.
        m.limb((0, 7.7, 7.4), (0, -1.0, 12.4), 1.5, 3.0, FUR)
        m.ball((0, -0.9 + snarl * 0.9, 17.0), (2.7, 2.1, 1.7), NOSE)
        if gape > 0:
            _maw(m, gape)
        if mouth > 0:
            m.ball((0, -8.6 - mouth, 12.2), (3.0, 1.2 + mouth, 2.6), TONGUE)
        for side in (-1, 1) if freckled else ():
            m.stamp((side * 4.8, -5.6, 15.2), FRECKLES[side], FRECKLE, (side * 0.35, -0.1, 1), depth=6)
        for side, eye in zip((-1, 1), eyes):
            m.stamp((side * 5.4, 2.0, 10.6), eye, EYE_COLORS, (side * 0.35, 0.05, 1), depth=7)
        if wing is not None:
            wings(m, wing)
            return
        # Orelha em pé, grande e pontuda, do lado esquerdo dele (direita da tela).
        with m.push((8.0, 7.6, -0.5), (-6 + ear_lift * 10 - swept * 52, -14, -17 - ear_lift * 10 - swept * 8)):
            m.ball((0, 4.6, 0), (5.6, 7.4, 2.7), EAR)
            m.ball((0.2, 10.4, -bend * 0.25), (3.9, 7.4, 2.1), EAR, blend=2)
            m.limb((0.4, 14.0, -bend * 0.45), (0.9, 19.6, -bend), 1.7, 0.7, EAR, blend=1.5)
            m.ball((0.1, 5.6, 1.7), (3.3, 6.4, 1.6), EAR_IN)
            m.ball((0.3, 10.8, 1.3 - bend * 0.25), (1.9, 5.4, 1.3), EAR_IN, blend=1)
        # Orelha dobrada, que balança.
        with m.push((-9.2, 7.4, 0), (4 - swept * 30, 12, 32 + ear_lift * 20)):
            m.ball((-0.6, 2.6, 0), (4.6, 5.6, 2.8), EAR)
        with m.push((-13.6, 8.6 + ear_lift * 4, 1.4 - swept * 3), (8 + swept * 40, 0, -30 + flop * 26 - ear_lift * 50)):
            m.ball((-0.6, -4.8, 0.4), (4.3, 7.4, 2.7), EAR, blend=2)


def _maw(m, gape):
    """A boca aberta do latido: o céu da boca escuro, a língua e o queixo branco embaixo."""
    m.ball((0, -8.4 - gape * 2.4, 12.4), (4.8, 1.4 + gape * 3.4, 3.8), MAW)
    m.ball((0, -9.4 - gape * 4.6, 13.6), (3.0, 1.2 + gape * 0.8, 3.0), TONGUE)
    m.ball((0, -10.4 - gape * 6.2, 11.0), (4.8, 1.8, 4.6), FUR)


def arm(m, side, hand, pole=(0, -0.6, -0.8)):
    """Braço do ombro até a pata, em coordenadas do tronco. side é -1 para a
    direita dele, que fica na esquerda da tela. Devolve o ponto da pata."""
    shoulder = (side * 6.0, 12.4, 0.4)
    elbow, hand = joint(shoulder, hand, 7.0, 7.4, (pole[0] * side, pole[1], pole[2]))
    m.limb(shoulder, elbow, 3.2, 2.7, FUR, blend=2)
    m.limb(elbow, hand, 2.7, 2.8, FUR, blend=2)
    m.ball(hand, (3.1, 2.9, 3.1), PAW)
    return hand


# A pata aberta vista de frente: o coxim e as almofadas dos quatro dedos.
PADS = [
    "...d...d...",
    "..dd...dd..",
    "...........",
    "d.........d",
    "dd.......dd",
    "....ddd....",
    "...ddddd...",
    "...ddddd...",
]
PAD_COLORS = {"d": "#8f2f5f"}
# Onde a palma fica para lançar o fogo, a partir dos pés, em cada lado: à frente do peito,
# embaixo do focinho e, de costas, à esquerda da cabeça, que senão a esconderia.
PALM_AT = {0.0: (3.5, 19.0, 21.0), 90.0: (3.0, 16.5, 21.0), 180.0: (15.5, 29.0, 12.0)}
# Com a palma à frente, o giro da cabeça e quanto ela vai para trás em cada lado. De perfil
# ela se afasta e se vira um pouco para a câmera, senão o focinho esconde a palma.
GAZE = {0.0: ((-4.0, 0.0), 0.0), 90.0: ((-10.0, -12.0), -4.4), 180.0: ((-4.0, 0.0), 0.0)}
# Quanto a palma vira para a câmera, em graus, para os dedos aparecerem também de perfil, e
# o tamanho dela.
PALM_LOOK = {0.0: (0.0, 1.15), 90.0: (-25.0, 1.15), 180.0: (0.0, 1.05)}


def open_paw(m, hand, yaw):
    """A pata livre aberta em hand, de palma para a frente e dedos para cima, como a do mago
    que lança o feitiço. Vem depois do braço (arm)."""
    turn, size = PALM_LOOK[yaw]
    # O tronco torce, e a palma segue reta.
    level = m.here().turn.T @ rotation(0, turn, 0)

    def at(x, y, z):
        return np.array(hand, float) + level @ (np.array((x, y, z)) * size)

    m.ball(hand, (4.0 * size, 3.7 * size, 2.3 * size), PAW)
    for x, y in ((-4.3, 2.6), (-1.7, 5.0), (1.7, 5.0), (4.3, 2.6)):
        m.ball(at(x, y, 0.3), 1.75 * size, PAW, blend=0.4)
    m.stamp(at(0, 0.6, 2.2), PADS, PAD_COLORS, normal=level @ np.array((0, 0, 1.0)), depth=5)


def leg(m, hip, swing, lift=0.0):
    x = hip[0]
    foot = (x * 1.02, 2.6 + lift, math.sin(math.radians(swing)) * 13.0)
    knee = (x * 1.08, 9.6 + lift * 0.8, foot[2] * 0.4 + 2.6)
    m.limb(hip, knee, 4.4, 3.5, FUR, blend=2.5)
    m.limb(knee, foot, 3.4, 3.1, FUR, blend=2)
    m.ball((foot[0], foot[1] - 0.2, foot[2] + 2.0), (3.6, 2.5, 4.6), FUR, blend=1.5)
    m.ball((foot[0], foot[1] - 0.4, foot[2] + 5.4), (3.0, 1.9, 1.7), PAW)


def bent_leg(m, side, foot, hip, toe=0.0, back=0.0, out=0.25):
    """Perna do quadril até o pé, de joelho para a frente. toe baixa a ponta do pé."""
    top = (side * 4.3, hip, back)
    knee, end = joint(top, foot, 6.8, 6.8, (side * out, 0.0, 1.0))
    m.limb(top, knee, 4.4, 3.5, FUR, blend=2.5)
    m.limb(knee, end, 3.4, 3.1, FUR, blend=2)
    m.ball((end[0], end[1] - 0.2 - toe * 0.5, end[2] + 2.0 - toe * 0.2), (3.6, 2.5, 4.6), FUR, blend=1.5)
    m.ball((end[0], end[1] - 0.4 - toe * 1.5, end[2] + 5.4 - toe * 0.7), (3.0, 1.9, 1.7), PAW)


def sword(m, hand, toward, length=23.0, blade=BLADE):
    """Espada curta na pata, com a lâmina apontada para toward."""
    toward = np.array(toward, float)
    toward /= np.linalg.norm(toward)
    x, y, z = toward
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, y))))
    with m.push(hand, (0, math.degrees(math.atan2(x, z)), 0)), m.push(rot=(pitch, 0, 0)):
        _sword(m, length, blade)


def _sword(m, length, blade=BLADE):
    """A espada em pé, com o punho na origem."""
    m.limb((0, -4.4, 0), (0, 1.5, 0), 1.3, 1.3, GRIP)
    m.ball((0, -5.2, 0), 1.9, HILT)
    m.box((0, 2.4, 0), (1.7, 1.1, 4.6), HILT, round=0.8)
    m.box((0, 3.4 + length / 2, 0), (0.9, length / 2, 2.4), blade, round=0.5)
    m.ball((0, 3.6 + length, 0), (0.9, 3.4, 2.3), blade)


def body(m, lean=0.0, twist=0.0, bob=0.0, squash=1.0, tail=0.0, curl=0.0, back=0.0):
    """Tronco e rabo, que abana com tail e desce com curl. back é quanto o quadril sai
    do lugar, para trás quando negativo. Devolve com a pilha no peito."""
    m.push((0, 13.5 + bob, back), (lean, twist, 0))
    m.ball((0, 1.5, 0), (7.2, 7.4 * squash, 6.2), FUR)
    m.ball((0, 9.5, 0.2), (6.3, 8.8 * squash, 5.5), FUR, blend=5)
    # As pintas são carimbos redondos. As bolas embaixo delas aparecem de lado, na
    # beira das costas.
    for spot, y, z in zip(SPINE, (10.7, 3.6), (-4.8, -5.6)):
        m.ball((0, y, z), (2.2, 2.2, 1.5), SPOT)
        m.stamp((0, y, z - 0.6), spot, SPINE_COLORS, (0, 0.1, -1), depth=2.5)
    with m.push((0, 1.0, -5.6), (-50 - tail * 8 - curl * 40, tail * 26, 0)):
        m.limb((0, 0, 0), (0, 0, -6), 1.9, 1.6, FUR, blend=2)
        m.limb((0, 0, -6), (0, 3.4, -11.5), 1.6, 1.2, FUR, blend=2)
    m.limb((0, 14.5, 0.4), (0, 18.5, 0.8), 5.2, 5.0, FUR, blend=3)
    # A coleira passa por fora dos ombros e desce no peito, senão o queixo a esconde de
    # quem vê de frente, e o ombro, de quem vê de lado.
    m.ring((0, 14.0, 1.0), 7.6, 1.5, COLLAR, rot=(24, 0, 0))
    m.ball((0, 8.5, 8.5), 2.1, TAG)


SCALE = 1.08


def _figure(spun=0.0):
    """spun são os graus que ele já girou no lugar."""
    m = figure(SCALE)
    return m.push(rot=(0, spun, 0)) if spun else m


def _goo(m):
    """Gosma da granada escorrendo pela cabeça e pelos ombros."""
    m.ball((-4.0, 12.6, -1.0), (8.4, 3.6, 7.6), GOO, blend=2)
    m.ball((-9.8, 7.0, 4.6), (4.2, 6.4, 4.2), GOO, blend=2)
    m.limb((-10.6, 5.0, 6.0), (-10.2, -2.6, 6.8), 2.4, 1.7, GOO, blend=2)
    m.limb((3.4, 11.6, 5.4), (4.2, 7.0, 9.4), 2.6, 1.6, GOO, blend=2)
    m.ball((0, -13.0, -2.6), (9.4, 3.8, 7.0), GOO, blend=2)
    m.limb((7.4, -13.0, 2.0), (7.8, -20.0, 3.4), 2.5, 1.6, GOO, blend=2)


GOO = Material("magenta", gloss=0.8, shift=-0.02)


REST = {"right": (-10.6, 2.6, 2.6), "left": (9.8, 2.2, 1.8), "blade": (-0.62, -0.28, 0.74), "pole": (0, -0.6, -0.8)}


def _stand(bob=0.0, squash=1.0, lean=0.0, twist=0.0, tail=0.0, turn=(0, 0, 0), crane=(0, 0), goo=False, armed=True, hands=REST, spun=0.0, **face):
    """De pé, parado. turn é o giro da cabeça, crane, quanto ela desce e vai
    para a frente, hands, onde ficam as patas e a lâmina, e face, a expressão."""
    hands = {**REST, **hands}
    m = _figure(spun)
    leg(m, (-4.3, 14.5, 0), 0)
    leg(m, (4.3, 14.5, 0), 0)
    body(m, lean, twist, bob, squash, tail)
    right, left = np.array(hands["right"], float), np.array(hands["left"], float)
    hand = arm(m, -1, right + (0, bob, 0), hands["pole"])
    if armed:
        sword(m, hand, hands["blade"])
    arm(m, 1, left + (0, bob, 0), hands["pole"])
    m.push((0, 27.4 + bob - crane[0], 1.2 + crane[1]), turn)
    head(m, (0, 0, 0), **face)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


def idle(t, _yaw=0.0, goo=False, blink=False, armed=True):
    """Parado, respirando."""
    wave = math.sin(t * math.tau)
    eyes = SHUT if blink else OPEN
    return _stand(wave * 0.5, 1.0 + wave * 0.02, tail=wave, goo=goo, armed=armed, eyes=eyes, flop=wave * 0.12)


# Manias de quem espera. t vai de 0 a 1, e nas pontas ele está quase como parado.


def look(t, _yaw=0.0):
    """Olha para um lado, pisca e olha para o outro, de orelha em pé."""
    yaw = moment(t, -14, -36, -40, -40, 4, 36, 40, 14)
    perk = moment(t, 0.1, 0.5, 0.6, 0.4, 0.0, 0.5, 0.6, 0.1)
    eyes = SHUT if 0.5 < t < 0.65 else OPEN
    return _stand(twist=yaw * 0.16, tail=yaw / 40, turn=(-2, yaw, 0), eyes=eyes, ear_lift=perk, flop=-yaw / 90)


def sniff(t, yaw=0.0):
    """Abaixa a cabeça e fareja o chão, abanando o rabo. De lado, o focinho
    vira um pouco para a câmera, senão a orelha o esconde."""
    down = moment(t, 0.35, 0.85, 1.0, 1.0, 1.0, 1.0, 0.85, 0.35)
    twitch = math.sin(t * math.tau * 3.5) * down
    hands = {"right": (-11.4, 3.4, 1.0), "left": (10.6, 3.2, -0.6)}
    turn = (18 * down + twitch * 4, twitch * 6 - (34 * down if yaw == 90.0 else 0), 0)
    return _stand(-down * 0.8, lean=20 * down, tail=twitch * 1.6, turn=turn, crane=(3.4 * down, 3.4 * down), hands=hands, flop=0.4 * down)


def scratch(t, yaw=0.0):
    """Coça a bochecha com a pata livre, de cabeça tombada e olhos de gosto. De
    lado a cabeça esconderia a pata, e ele arfa com a língua de fora."""
    rub = math.sin(t * math.tau)
    if yaw == 90.0:
        return _stand(rub * 0.6, 1.0 + rub * 0.03, tail=rub * 1.6, turn=(-5 - rub * 2.0, -24, 0), eyes=HAPPY, mouth=1.9 + rub * 0.7, flop=rub * 0.25)
    hands = {"left": (11.2, 22.6 + rub * 1.7, 4.2 + rub * 0.8), "pole": (1, -0.6, -0.4)}
    turn = (2, 8, -17 + rub * 2.5)
    return _stand(rub * 0.2, tail=rub * 0.8, turn=turn, hands=hands, eyes=HAPPY, mouth=0.35, flop=rub * 0.3, ear_lift=0.1)


def shake(t, _yaw=0.0):
    """Sacode a cabeça como quem sai da água, e o corpo vai atrás."""
    now, late = math.sin(t * math.tau), math.sin(t * math.tau - 1.2)
    hands = {"right": (-11.6, 4.0, 2.4), "left": (11.0, 3.8, 1.6)}
    turn = (4, now * 20, now * 20)
    return _stand(-0.6, lean=5, twist=-now * 9, tail=-now * 1.4, turn=turn, hands=hands, eyes=SHUT, flop=late * 1.5, ear_lift=0.35 + late * 0.35)


def stretch(t, yaw=0.0):
    """Boceja e se espreguiça, com as patas para o alto. De lado, a pata da
    espada sobe por trás da cabeça, para a lâmina não cobrir o rosto."""
    up = moment(t, 0.12, 0.45, 0.85, 1.0, 1.0, 0.9, 0.5, 0.15)
    raised = {"right": (-13.6, 25.0, 1.0), "left": (12.8, 25.4, 0.6), "blade": (-0.44, 0.88, 0.10)}
    if yaw == 90.0:
        raised |= {"right": (-9.6, 22.4, -9.4), "blade": (-0.10, 0.74, -0.66)}
    open_wide = {"right": (-15.0, 13.0, 4.0), "left": (14.4, 13.0, 3.0), "blade": (-0.84, 0.20, 0.50)}
    path = [REST, open_wide, raised]
    hands = {part: [moment(up, *values) for values in zip(*(step[part] for step in path))] for part in raised}
    hands["pole"] = (0.6 * up, -0.6, -0.8 + 0.4 * up)
    eyes = SHUT if up > 0.4 else OPEN
    return _stand(up * 0.8, 1.0 + up * 0.05, lean=-6 * up, tail=up * 1.2, turn=(-15 * up, 0, 4 * up), hands=hands, eyes=eyes, mouth=2.2 * up if up > 0.4 else 0.0, ear_lift=-0.25 * up, flop=0.4 * up)


# O golpe visto pela câmera, em pixels de arte: a altura do eixo da varredura acima do pé e
# o alcance dela, que são os de player/sword.gd. A lâmina e o rastro (sprites/effects.py)
# saem das mesmas contas, e por isso se encostam em cada quadro.
PIVOT = 21.0
REACH = 75.0
EYE = np.array([[1, 0, 0], [0, math.cos(PITCH), -math.sin(PITCH)], [0, math.sin(PITCH), math.cos(PITCH)]])
# Para onde a frente dele aponta na tela, em graus, no sentido do relógio.
FRONTS = {0.0: 90.0, 90.0: 0.0, 180.0: -90.0}
# Os graus da lâmina a partir da frente, em cada quadro do golpe. No primeiro, o preparo,
# ela está recuada, atrás dele.
CUT = (-112.0, -38.0, 18.0, 62.0, 74.0)
# Em cada quadro, o quanto a pata da espada vem para a câmera, a partir do ombro, e onde
# fica a cabeça. Ela abre caminho para a lâmina, que senão sumiria atrás dela.
NEAR = {0.0: (0, 6, 8, 5, 3), 90.0: (-7, 5, 4, 7, 7), 180.0: (3, 9, -8, -6, -4)}
NECK = {
    0.0: [(0, 27.0, 2.2, 0)] * 5,
    90.0: [(0, 27.0, 1.6, 0), (0, 27.4, -2.6, 0), (0, 27.0, 2.2, 0), (0, 27.0, 2.2, 0), (0, 27.0, 2.0, 0)],
    180.0: [(0, 27.0, 2.2, 0), (1.0, 27.0, 2.2, -4), (-6.4, 25.4, 2.2, 22), (-2.0, 26.6, 2.2, 8), (0, 27.0, 2.2, 0)],
}


def cut_angle(step, yaw):
    """O ângulo da lâmina na tela. De lado, a varredura desce, e de frente e de costas ela
    vai da pata da espada para o outro lado."""
    return FRONTS[yaw] + (CUT[step] if yaw == 90.0 else -CUT[step])


def _wield(m, yaw, angle, near, out=14.0, drop=0.0, length=29.0, roll=24.0, pole=(0.3, -1, -0.2)):
    """O braço da espada com a lâmina na reta que acaba no alcance dela, no ângulo da tela.
    near é o quanto a pata vem para a câmera, a partir do ombro, out, o quanto ela sai do
    eixo da varredura, e drop, o quanto desce. O modelo guarda em grip e tip onde a pata e
    a ponta aparecem, a partir do eixo."""
    here = m.here()
    camera = EYE @ rotation(0, yaw, 0)
    view = camera @ here.turn
    spot = lambda local: camera @ here.at + view @ (np.array(local, float) * here.scale) - (0, PIVOT, 0)
    ray = np.array([math.cos(math.radians(angle)), -math.sin(math.radians(angle))])
    goal = np.array([*ray * out - (0, drop), spot((-6.0, 12.4, 0.4))[2] + near])
    hand = arm(m, -1, view.T @ (goal - spot((0, 0, 0))) / here.scale, pole)
    along = np.array([*ray * REACH - spot(hand)[:2], 0.0])
    along /= np.linalg.norm(along)
    # A face larga da lâmina olha para a câmera, um pouco virada, para um gume pegar luz.
    turn = np.stack([(0, 0, 1), along, np.cross((0, 0, 1), along)], axis=1) @ rotation(0, roll, 0)
    m.grip = spot(hand)[:2] * (1, -1)
    m.tip = m.grip + along[:2] * (1, -1) * (length + 6.0) * here.scale
    with m.push(hand, view.T @ turn):
        _sword(m, length)


def swing(t, yaw=0.0):
    """O golpe. t de 0 (preparo) a 1 (fim), com a lâmina varrendo de um lado
    ao outro no plano do chão."""
    step = round(t * 4)
    first = -1.0 if yaw == 90.0 else 1.0
    ease = (0.0, 0.22, 0.55, 0.86, 1.0)[step]
    turn = first * (96.0 - 186.0 * ease) * 0.34
    lunge = math.sin(min(1.0, ease * 1.25) * math.pi) * 0.7 + ease * 0.5
    m = _figure()
    m.push((0, 0, lunge * 2.2))
    leg(m, (-4.6, 13.8 - lunge * 0.8, 0), 22 * lunge, 0)
    leg(m, (4.6, 13.8 - lunge * 0.8, 0), -26 * lunge, 0)
    body(m, lean=3.0 + 9.0 * lunge, twist=-turn, bob=-lunge, tail=-first * (1 - 2 * ease))
    _wield(m, yaw, cut_angle(step, yaw), NEAR[yaw][step], drop=9.0 if step == 0 and yaw == 0.0 else 0.0)
    arm(m, 1, (11.0, 8.0, -4.0 + 3.0 * ease))
    *neck, roll = NECK[yaw][step]
    m.push(neck, (-4.0, turn * 0.7, roll))
    head(m, (0, 0, 0), flop=0.8 * (ease - 0.4), ear_lift=0.5 * lunge, mouth=0.8 if 0 < t < 1 else 0.0)
    m.pop()
    m.pop()
    m.pop()
    return m


# Os graus da lâmina na tela enquanto ele segura a carga: recuada, atrás dele, do lado de
# onde o giro sai.
DRAWN = {0.0: 187.0, 90.0: 152.0, 180.0: 32.0}


def brace(t, yaw=0.0, shiver=0):
    """Segura a carga, parado. t é quanto dela já veio: ele se encolhe como uma mola, com o
    peso no pé de trás, até o golpe ficar pronto."""
    bob, back = -1.5 - 3.0 * t, -2.4 * t
    m = _figure()
    for side, ahead in ((-1, -3.4), (1, 4.4)):
        bent_leg(m, side, (side * 5.4, 2.6, ahead), 14.5 + bob, back=back, out=0.25 + 0.35 * t)
    return coiled(m, yaw, bob, t, back, shiver)


def brim(t, yaw=0.0):
    """A carga completa: ele fica embaixo, e o corpo treme, com os pés e a espada firmes."""
    return brace(1.0, yaw, shiver=round(t * 2) % 2)


def coiled(m, yaw, bob, coil, back=0.0, shiver=0):
    """Do quadril para cima, quem segura a carga: o corpo torcido e a espada recuada, com a
    ponta sempre no mesmo lugar, para o brilho da carga ficar nela. coil é quanto a mola já
    apertou, e shiver, quantos pixels o tremor o leva para o lado."""
    m.push(rotation(0, yaw, 0).T @ (shiver / SCALE, 0, 0))
    # O rabo sobe pelo lado, sem tapar a pinta. De lado ele fica atrás do corpo: a ponta que
    # passava da pata parecia um esporão no punho da espada.
    up = 0.0 if yaw == 90.0 else coil
    body(m, lean=9.0 + 6.0 * coil, twist=-22.0 - 12.0 * coil, bob=bob, back=back, tail=-1.7 * up, curl=-1.1 * up)
    _wield(m, yaw, DRAWN[yaw], 4.0 if yaw == 90.0 else 0.0, 15.0, drop=9.0 if yaw == 0.0 else 0.0)
    arm(m, 1, (7.0, 9.0, 9.0), pole=(0.6, -1, 0))
    m.push((0, 26.8 - 1.0 * coil, 2.6 + 1.2 * coil), (2.0 - 2.0 * coil, 15.0 + 13.0 * coil, 0))
    head(m, (0, 0, 0), ear_lift=-0.15 * coil, flop=0.3 * coil, swept=0.25 + 0.6 * coil, bend=2.4 * coil)
    for _ in range(3):
        m.pop()
    return m


def spin(t):
    """O giro do golpe carregado, com a lâmina da direita da tela para cima e em volta. Ela
    vem estendida à direita dele, e o corpo gira na frente, de orelhas soltas."""
    angle = -360.0 * t
    m = _figure()
    m.push(rot=(0, 180.0 - angle, 0))
    m.push((0, 0, 0), (0, 0, -7.0))
    leg(m, (-4.8, 13.2, 0), 16)
    leg(m, (4.8, 13.2, 0), -30, 2.6)
    body(m, lean=9.0, twist=-14.0, bob=-1.0, tail=1.4, curl=-0.6)
    _wield(m, 0.0, angle, 10.0 * math.sin(math.radians(angle)), 16.0)
    arm(m, 1, (13.4, 12.0, -4.0), pole=(0.4, -1, 0))
    m.push((1.0, 26.4, 4.6), (4.0, 24.0, 0))
    head(m, (0, 0, 0), ear_lift=0.8, flop=0.9, swept=0.3, mouth=0.8)
    m.pop()
    m.pop()
    m.pop()
    m.pop()
    return m


def _hang(m, reach=0.0):
    """Pernas soltas no ar."""
    for side in (-1, 1):
        hip = (side * 4.3, 15.0, 0)
        knee = (side * 5.0, 9.4, 3.4 + side * reach)
        foot = (side * 4.8, 3.4, -1.6 + side * reach)
        m.limb(hip, knee, 4.4, 3.5, FUR, blend=2.5)
        m.limb(knee, foot, 3.4, 3.0, FUR, blend=2)
        m.ball((foot[0], foot[1] - 0.8, foot[2] + 1.8), (3.5, 2.6, 4.4), FUR, blend=1.5)
        m.ball((foot[0], foot[1] - 1.6, foot[2] + 4.8), (2.9, 1.9, 1.7), PAW)


def flap(t, _yaw=0.0, goo=False):
    """Voando com as orelhas. t vai de uma batida à outra: a orelha desce
    rápido e sobe devagar."""
    down = min(1.0, t / 0.25)
    angle = 52.0 - 96.0 * down if t < 0.25 else -44.0 + 96.0 * (t - 0.25) / 0.75
    rise = 1.6 * math.sin(min(1.0, t / 0.5) * math.pi) if t < 0.5 else 0.0
    m = _figure()
    _hang(m, 1.6 * math.cos(t * math.tau))
    body(m, bob=0.6, squash=1.03, tail=math.cos(t * math.tau))
    hand = arm(m, -1, (-12.0, 8.0 + rise, 3.4))
    sword(m, hand, (-0.70, -0.14, 0.70))
    arm(m, 1, (12.0, 8.6 + rise, 3.0))
    m.push((0, 27.8, 1.2), (-3.0, 0, 0))
    head(m, (0, 0, 0), wing=angle, mouth=0.4 if t < 0.5 else 0.0)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


def glide(t, _yaw=0.0, goo=False):
    """Voo planado: o corpo deitado para a frente e as orelhas de asa."""
    wave = math.sin(t * math.tau)
    m = _figure()
    with m.push((0, 16.0 + wave * 0.6, -4.0), (62, 0, 0)):
        for side in (-1, 1):
            m.limb((side * 3.6, 0, 0), (side * 4.4, -9.0, 1.0 + wave * side), 4.2, 3.2, FUR, blend=2.5)
            m.limb((side * 4.4, -9.0, 1.0 + wave * side), (side * 4.6, -16.0, -1.0), 3.2, 2.8, FUR, blend=2)
            m.ball((side * 4.6, -18.4, -1.0), (3.0, 3.6, 3.0), PAW)
        body(m, bob=-13.5, tail=wave, curl=0.6)
        # As patas vão esticadas embaixo do queixo.
        for side in (-1, 1):
            m.limb((side * 6.0, 12.4, 0.4), (side * 7.2, 19.4, 12.2), 3.2, 2.8, FUR, blend=2)
            m.ball((side * 7.2, 20.6, 13.6), (3.1, 2.9, 3.1), PAW)
        m.pop()
    m.push((0, 27.0, 15.0), (6.0, 0, 0))
    head(m, (0, 0, 0), wing=14.0 + wave * 7.0)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


# A ventarola do ícone, na mão dele.
FAN_SIZE = 0.58
FAN_PAPER = items.PAPER.grown(FAN_SIZE)
# A ventarola em cada quadro do sopro, no alto, descendo, embaixo e subindo: onde fica a pata,
# para que lado ela aponta na tela, em graus, quanto a ponta deita e quanto o papel vira de
# quina, e quanto ela vai para trás do rosto, que assim nunca some.
FANNING = {
    0.0: [((-11.6, 10.6, 8.0), 118.0, 0.0, 0.0, 0.0), ((-12.0, 7.4, 10.4), 152.0, 12.0, 0.0, 0.0), ((-10.6, 1.6, 10.6), 200.0, 44.0, 0.0, 0.0), ((-11.6, 4.6, 9.4), 176.0, 16.0, -40.0, 0.0)],
    90.0: [((-8.4, 9.8, 12.0), 44.0, 0.0, 0.0, 18.0), ((-8.4, 7.4, 13.4), 14.0, 0.0, 0.0, 18.0), ((-9.4, 1.8, 12.6), -36.0, 14.0, 0.0, 0.0), ((-9.0, 4.4, 12.4), -14.0, 0.0, -44.0, 0.0)],
    180.0: [((-12.4, 10.6, 8.0), 60.0, 0.0, 0.0, 8.0), ((-12.8, 7.4, 9.0), 28.0, 0.0, 0.0, 6.0), ((-13.0, 1.6, 8.0), -22.0, -20.0, 0.0, 0.0), ((-12.8, 4.6, 8.0), 2.0, 0.0, 40.0, 0.0)],
}


# Quanto o tronco torce, em graus, para o ombro da pata livre ir à frente com o fogo.
FLAME_TWIST = {0.0: -34.0, 90.0: -38.0, 180.0: -20.0}
# De perfil, com o fogo, a ventarola abana embaixo da palma, para não a cobrir.
FANNING_UNDER = [((-8.8, 4.2, 11.0), -14.0, 0.0, 0.0, 0.0), ((-8.8, 3.4, 11.4), -30.0, 8.0, 0.0, 0.0), ((-9.4, 0.8, 10.4), -58.0, 14.0, 0.0, 0.0), ((-9.0, 2.8, 11.2), -34.0, 0.0, -44.0, 0.0)]


def aim(at, lean, twist, bob, back=0.0):
    """O ponto at, contado dos pés, em coordenadas do tronco posto assim (body)."""
    return inside(at, (0, 13.5 + bob, back), (lean, twist, 0))


def blow(t, yaw=0.0, goo=False, flame=False):
    """Abana a ventarola com força: ela desce do alto do focinho até o quadril, e o corpo vai
    junto. A orelha e o rabo chegam depois. Com flame, a pata livre se abre para a frente, e o
    fogo que a ventarola sopra sai da palma dela."""
    high, late = math.cos(t * math.tau), math.sin(t * math.tau - 0.4)
    fanning = FANNING_UNDER if flame and yaw == 90.0 else FANNING[yaw]
    paw, way, nod, edge, behind = fanning[round(t * 4) % 4]
    bob = -1.4 + high * 1.1
    m = _figure()
    leg(m, (-4.6, 14.4 + bob, 0), 20)
    leg(m, (4.6, 14.4 + bob, 0), -20)
    twisted = FLAME_TWIST[yaw] if flame else 0.0
    lean, twist = 6.5 - high * 5.5, high * 5.0 + twisted
    body(m, lean, twist, bob, tail=late * 0.6, curl=-late * 0.5)
    paw = inside(paw, (0, 0, 0), (0, twisted, 0))
    hand = arm(m, -1, paw, pole=(0.4, -1, 0))
    if flame:
        open_paw(m, arm(m, 1, aim(PALM_AT[yaw], lean, twist, bob), pole=(0, -1, 0)), yaw)
    else:
        arm(m, 1, (9.4, 5.0 - high * 1.6, 4.0 - high * 3.0), pole=(0.4, -1, 0))
    way, view = math.radians(way), EYE @ rotation(0, yaw, 0) @ m.here().turn
    turn = np.array([[math.sin(way), math.cos(way), 0], [-math.cos(way), math.sin(way), 0], [0, 0, 1]])
    with m.push(hand - view.T @ (0, 0, behind), view.T @ turn @ rotation(nod, edge, 0)):
        m.limb((0, -4.0, 0), (0, 3.0, 0), 1.4, 1.4, GRIP)
        m.push((0, 3.0, 0), scale=FAN_SIZE)
        items.fan(m, FAN_PAPER)
        m.pop()
    (tip, look), away = GAZE[yaw] if flame else ((0.0, 0.0), 0.0)
    m.push((0, 27.0 - (1.0 - high) * 0.5, 2.4 + away), (2.0 + (1.0 - high) * 3.0 + tip, look - high * 5.0 - twisted, 0))
    head(m, (0, 0, 0), flop=-0.5 - late * 0.5, ear_lift=0.2, swept=late * 0.24, bend=late * 3.0)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


def reach(t, _yaw=0.0, goo=False):
    """Segura a guia com as duas patas, de pés firmes, e o corpo cede com cada puxão."""
    tug, late = math.sin(t * math.tau), math.sin(t * math.tau - math.pi / 2)
    m = _figure()
    leg(m, (-4.6, 13.6, 0), 20)
    leg(m, (4.6, 13.6, 0), -20)
    body(m, lean=7.0 - tug * 3.0, bob=-0.8, tail=tug * 0.4, back=-tug)
    arm(m, -1, (-4.6, 9.6, 12.0 + tug), pole=(0.4, -1, 0))
    arm(m, 1, (3.6, 9.0, 11.6 + tug), pole=(0.4, -1, 0))
    m.push((0, 27.0, 2.4), (2.0, 0, 0))
    head(m, (0, 0, 0), flop=-0.5 + tug * 0.2 + late * 0.3, ear_lift=0.2, swept=late * 0.12, bend=late * 1.5)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


def cheer(t, _yaw=0.0):
    """Comemora: pula no lugar de braços abertos para o alto. Na metade do laço
    está no ar, e na outra dobra os joelhos."""
    wave = math.sin(t * math.tau)
    rise, crouch = max(0.0, wave), max(0.0, -wave)
    m = _figure()
    m.push((0, rise * 9.0, 0))
    if rise:
        _hang(m)
    else:
        for side in (-1, 1):
            hip, foot = (side * 4.3, 14.5 - crouch * 3.0, 0), (side * 5.0, 2.6, 0.0)
            knee = (side * (5.0 + crouch * 2.4), 8.6 - crouch * 1.4, 2.6 + crouch * 2.6)
            m.limb(hip, knee, 4.4, 3.5, FUR, blend=2.5)
            m.limb(knee, foot, 3.4, 3.1, FUR, blend=2)
            m.ball((foot[0], 2.4, 2.0), (3.6, 2.5, 4.6), FUR, blend=1.5)
            m.ball((foot[0], 2.2, 5.4), (3.0, 1.9, 1.7), PAW)
    body(m, bob=-crouch * 3.0, squash=1.0 + rise * 0.06 - crouch * 0.05, tail=math.sin(t * 2 * math.tau) * 1.4)
    lift = rise * 1.6 - crouch * 3.0
    hand = arm(m, -1, (-15.4, 24.0 + lift, 2.4), pole=(1, -0.4, 0))
    sword(m, hand, (-0.52, 0.82, 0.24))
    arm(m, 1, (15.4, 24.0 + lift, 2.4), pole=(1, -0.4, 0))
    m.push((0, 27.6, 1.2), (-5.0, 0, wave * 2.0))
    head(m, (0, 0, 0), eyes=HAPPY, mouth=1.3, ear_lift=rise, flop=rise * 0.8)
    m.pop()
    m.pop()
    m.pop()
    return m
