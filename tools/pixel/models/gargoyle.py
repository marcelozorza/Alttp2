"""A gárgula, chefe da Torre: um demônio de pedra musculoso, de asas largas. A pose dela é contada
em números, e no meio de uma passagem tudo se monta de novo com os números do meio: os braços e as
pernas se dobram, e cada osso da asa gira no comprimento que tem."""

import math
from functools import partial
from typing import NamedTuple

import numpy as np

from ..palette import INK
from ..sdf import Material, rotation
from ..snap import Snap, sweep, tremble
from ..tween import mixed, posed
from .common import beast_leg, claws, cracked, eyes, figure, inside, joint, reached, seen_at

TAU = math.tau
SIZE = 1.12
SKIN = cracked("slate", -0.02, drop=0.2, width=1.1)
SKIN_DARK = Material("slate", shift=-0.14)
HORN = Material("slate", shift=0.16, gloss=0.4)
MOUTH = Material("red", shift=-0.16, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.2)
RED_EYE = {"y": "#f27057", "k": "#120d18"}


def _membrane(local, _model, part):
    """Pele da asa: escura junto ao osso, clara na beira e com nervuras."""
    fade = np.clip(local[:, 1] / 26.0, 0.0, 1.0)
    return {}, (-0.17 + 0.24 * fade - 0.09 * (part % 5 == 0)).astype(np.float32)


WING = Material("purple", contrast=0.8, paint=_membrane)
WING_FAR = Material("purple", shift=-0.13, contrast=0.8, paint=_membrane)
# Espinhos das costas, da nuca ao rabo: altura, profundidade e tamanho.
SPIKES = ((46.0, -9.0, 5.0), (38.0, -12.0, 6.4), (29.0, -12.6, 6.8), (20.0, -10.8, 6.0), (11.0, -9.4, 5.2), (3.0, -9.0, 4.4))
# Os chifres, da testa à ponta. De lado eles se curvam para trás, os dois à vista: abertos
# para fora, o de longe parecia o de um unicórnio, e o de perto, um toco.
HORNS = {False: ((5.4, 8.0, 0), (12.6, 12.6, -1.0), (16.4, 19.6, 0), (14.6, 27.0, 2.0)), True: ((6.4, 8.0, 1.0), (10.6, 14.6, -2.0), (13.0, 21.0, -7.6), (12.0, 25.6, -15.6))}
# O olho de quem não aguenta mais: a pálpebra e, embaixo dela, a fresta acesa.
DROOPING = ("..kkk", "kkkkk", "kyyy.")
WING_STRIPS = 17
# Graus que cada asa vem para a frente na vista de lado, a de perto e a de longe. De quina, a de
# longe era um mastro nas costas no mergulho e uma orelha comprida no voo. Na pousada ela se
# dobra para trás, junto da de perto.
SWEEPS = {"perch": (20.0, -85.0), "land": (38.0, -100.0), "fly": (12.8, 32.0), "windup": (15.2, 38.0), "dive": (24.8, 62.0), "reel": (15.2, 38.0)}
# A batida de asa do voo: o t em que as asas estão no alto e em que chegam embaixo. A descida
# leva quatro dos dez quadros, e a subida, seis.
STROKE_TOP, STROKE_END = 0.36, 0.74
# Do ombro ao punho e do punho a cada ponta de dedo: o comprimento, o ângulo no meio da batida
# e quanto ele muda até cada fim dela, em graus. Os dedos de dentro giram menos, para as duas
# asas não se cruzarem embaixo.
FLY_ARM = (36.0, 17.0, 31.0)
FLY_FINGERS = ((48.0, -8.0, 43.0), (49.0, -40.0, 35.0), (51.0, -67.0, 25.0), (56.0, -91.0, 14.0))
# O comprimento de cada osso da asa e quanto ele ainda cresce na pose em que ela mais se abre.
BONES = (FLY_ARM[0], *(finger[0] for finger in FLY_FINGERS))
STRETCH = 1.12
# A asa direita largada no chão, do punho às pontas. Mais aberta, ela prometia o golpe a quem
# ainda não alcança o corpo.
DRAPED = ((36.0, 41.0, -18.0), (50.0, 2.0, -27.0), (51.0, 1.0, -9.0), (46.0, 1.0, 5.0), (37.0, 1.0, 13.0))
# A varrida de asa em quem fica colado nela (ver snap.py), em leque: quantos graus atrás da ponta
# da frente fica cada dedo, a que parte do alcance ele chega e a altura do chão. ELBOW é quanto o
# braço da asa fica atrás do dedo da frente.
WINGBEAT = Snap(-15.0, (105.0, 82.0), sweep)
FAN = ((0.0, 1.0, 10.0), (21.0, 0.98, 8.0), (44.0, 0.92, 6.0), (70.0, 0.80, 5.0))
ELBOW = 24.0
# Na volta, ela se recolhe por cima do corpo: o quanto o braço dela sobe no meio do caminho.
FOLD = 1.2
# No aviso, a asa que vai varrer se abre para trás: onde a tela mostra o punho e cada dedo dela, a
# partir do pé, e a altura de cada um. De lado, por trás dela.
DRAGGED = {
    False: ((52.0, -88.0, 78.0), (106.0, -64.0, 40.0), (99.0, -26.0, 20.0), (80.0, 3.0, 3.0), (54.0, 12.0, 3.0)),
    True: ((-34.0, -96.0, 74.0), (-104.0, -62.0, 24.0), (-96.0, -24.0, 3.0), (-76.0, -4.0, 3.0), (-50.0, 6.0, 3.0)),
}


class Wing(NamedTuple):
    """bones são os cinco ossos da asa, no rumo do mundo (ver _bone), e claw, para onde vai a garra
    do punho. deep é quanto a membrana entra no corpo, embaixo do ombro, e far diz se é a asa de
    longe na vista de lado."""

    bones: tuple
    claw: np.ndarray
    deep: float = -1.0
    far: bool = False


class Pose(NamedTuple):
    """Em volta da bacia, hip, o tronco se deita, lean, e gira, twist, e as pernas ficam para trás,
    trail, e giram, swivel. hands e feet são onde estão as mãos e os pés, e grips, para onde vão as
    garras de cada mão. neck é onde a cabeça nasce no tronco, e ela abaixa, nod, e pende, tilt. tail
    são os pontos do rabo, no tronco. spent é o cansaço, e asleep, o fim."""

    hip: tuple
    lean: float
    hands: tuple
    feet: tuple
    tail: tuple
    twist: float = 0.0
    trail: float = 0.0
    swivel: float = 0.0
    grips: tuple = ((0.0, -0.8, 0.6),) * 2
    neck: tuple = (0.0, 51.0, 6.0)
    mouth: float = 1.0
    nod: float = 0.0
    tilt: float = 0.0
    spent: bool = False
    asleep: bool = False
    wings: tuple = ()


def _stroke(t):
    """Onde a asa está na batida, de 1, no alto, a -1, embaixo, e quanto ela se dobra, de 0
    a 1. Só a subida é dobrada: aberta, a asa empurra o ar, e fechada, passa por ele."""
    t = (t - STROKE_TOP) % 1.0
    down = STROKE_END - STROKE_TOP
    if t < down:
        return math.cos(math.pi * t / down), 0.0
    up = (t - down) / (1.0 - down)
    return -math.cos(math.pi * up), math.sin(math.pi * up)


def _flying_wing(side, t):
    """O punho e as pontas da asa no voo, a partir do ombro. O braço puxa, e a mão chega um
    quadro depois dele: fica para cima na descida e pende na subida."""
    (beat, fold), late = _stroke(t), _stroke(t - 0.10)[0]
    # Descendo, a asa vai também para a frente.
    ahead = -8.0 + 6.0 * math.sin((t - STROKE_TOP) * TAU)

    def reach(length, middle, swing, share, shut, back):
        angle = math.radians(middle + swing * share)
        return np.array([side * math.cos(angle) * length * shut, math.sin(angle) * length * shut, back])

    wrist = reach(*FLY_ARM, beat, 1.0 - 0.14 * fold, ahead)
    points = [wrist]
    for i, (length, middle, swing) in enumerate(FLY_FINGERS):
        # Dobrada, a mão cai, e os dedos se juntam.
        middle -= fold * (25.0 - i * 5.0)
        points.append(wrist + reach(length, middle, swing, late, 1.0 - 0.10 * fold, -5.0 + i * 1.4))
    return points


def _bone(way, length, stretch=STRETCH):
    """Para onde vai um osso e, à parte, o comprimento dele, que assim não encolhe no meio de uma
    passagem."""
    long = float(np.linalg.norm(way))
    return np.array([*way / long, min(long, length * stretch)])


def _end(bone):
    """Aonde o osso chega, a partir de onde nasce."""
    return bone[:3] / np.linalg.norm(bone[:3]) * bone[3]


def _bones(points, stretch=STRETCH):
    """Os ossos de uma asa, do punho e das pontas dela medidos do ombro."""
    wrist, *tips = points
    return tuple(_bone(way, length, stretch) for way, length in zip((wrist, *(tip - wrist for tip in tips)), BONES))


def _root(side):
    """O ombro da asa, no tronco."""
    return np.array([side * 9.0, 37.0, -9.0])


def _turn(pose):
    return rotation(pose.lean, pose.twist, 0)


def _opened(pose, points, clip="", aside=False, stretch=STRETCH, deep=-1.0):
    """A pose com as duas asas abertas: o punho e as pontas da direita, no tronco. De lado, cada uma
    vem para a frente o que SWEEPS diz."""
    turn, wings = _turn(pose), []
    for side in (-1, 1):
        ahead = rotation(0, -SWEEPS[clip][side > 0]) if aside else np.eye(3)
        ways = [ahead @ turn @ (np.array(point) * (side, 1.0, 1.0) - _root(side)) for point in points]
        wings.append(Wing(_bones(ways, stretch), turn @ np.array([side * 2.0, 10.0, 1.0]), deep, aside and side > 0))
    return pose._replace(wings=tuple(wings))


def _dropped(pose, side, aside, wave=0.0, unfurl=0.0):
    """A asa de um lado largada no chão, ou já erguida unfurl do caminho até o alto do voo."""
    shoulder = np.array(pose.hip) + _turn(pose) @ _root(side)
    points = [np.array(point) * (side, 1.0, 1.0) - shoulder for point in DRAPED]
    points[0][1] += wave * 1.6
    bones = mixed(_bones(points), _bones(_flying_wing(side, STROKE_TOP)), unfurl)
    if aside:
        sweep, flying = (SWEEPS[clip][side > 0] for clip in ("land", "fly"))
        ahead = rotation(0, -sweep - (flying - sweep) * unfurl)
        bones = tuple(np.array([*ahead @ bone[:3], bone[3]]) for bone in bones)
    return Wing(bones, np.array([side * 5.0, 9.0, 0.0]), 6.0, far=aside and side > 0)


def _beating(pose, clip, t, side, aside, yaw):
    """A asa que varre, no aviso e no golpe: cada osso aponta para o lugar da tela em que a ponta
    dele tem de estar."""
    shoulder = np.array(pose.hip) + _turn(pose) @ _root(side)
    if clip == "snap_windup":
        shake = tremble(t) * 1.6
        elbow, *spots = (seen_at(x, y - t * 9.0 + (shake if k == 0 else 0.0), high, yaw) / SIZE for k, (x, y, high) in enumerate(DRAGGED[aside]))
        arm = reached(elbow, yaw, shoulder, BONES[0]) - shoulder
    else:
        (angle,), clockwise = WINGBEAT.swing(t, yaw)
        ways = [(math.radians(angle - (late if clockwise else -late)), share, high) for late, share, high in FAN]
        spots = [seen_at(math.cos(way) * WINGBEAT.reach[0] * share, math.sin(way) * WINGBEAT.reach[1] * share + WINGBEAT.middle, high, yaw) / SIZE for way, share, high in ways]
        arm = rotation(0, side * ELBOW, 0) @ (reached(spots[0], yaw, shoulder, BONES[0] + BONES[1]) - shoulder)
        arm *= BONES[0] / np.linalg.norm(arm)
    bones = [_bone(arm, BONES[0])]
    wrist = shoulder + _end(bones[0])
    bones += [_bone(reached(spot, yaw, wrist, long) - wrist, long) for spot, long in zip(spots, BONES[1:])]
    return Wing(tuple(bones), _turn(pose) @ np.array([side * 2.0, 10.0, 1.0]), 8.0)


def _tail(wave=0.0, drop=0.0):
    """O rabo no ar, com ponta de lança, a drop graus do tronco: quando ele se deita, sem isso a ponta
    some atrás da curva."""
    base = np.array([0, 1.0, -8.0])
    points = (0, 1.0, -8.0), (4.0, -7.0, -20.0), (15.0 + wave * 3, -9.0, -26.0), (27.0 + wave * 5, -1.0, -24.0), (34.0 + wave * 5, 6.0, -22.0)
    return tuple(tuple(base + rotation(-drop) @ (point - base)) for point in points)


def _grounded(pose):
    """A pose com o rabo caído no chão, atrás dela."""
    points = ((3.0, 7.0, -29.0), (12.0, 3.0, -36.0), (23.0, 2.6, -34.0), (31.0, 2.0, -27.0))
    return pose._replace(tail=(pose.tail[0], *(tuple(inside(point, pose.hip, (pose.lean, pose.twist, 0))) for point in points)))


def _flying(t, aside, away):
    # As asas que descem jogam o corpo para cima. As mãos, as pernas, a cabeça e o rabo ficam para
    # trás e chegam depois.
    rise, wave = -_stroke(t - 0.08)[0], -_stroke(t - 0.24)[0]
    drag = wave - rise
    # No ar ela se deita, com as pernas para trás. De frente e de costas se inclina menos, para o
    # peito e as pernas continuarem à vista.
    if aside:
        lean, trail, hip, (x, y, z), grip = 36.0, 74.0, (0, 46.0, -12.0), (30.0, 53.0, 36.0), (0, -0.5, 0.9)
        feet = (-10.0, -41.0 + drag * 2.0, 1.0), (10.0, -36.0 + drag * 3.0, 8.0)
    else:
        # De costas as asas tapam os braços, e as mãos, soltas embaixo delas, pareciam duas bolas.
        lean, trail, hip, (x, y, z), grip = 18.0, 34.0, (0, 43.0, -4.0), (12.0, 62.0, 22.0) if away else (29.0, 48.0, 22.0), (0, -0.8, 0.6)
        feet = (-11.0, -34.0 + drag * 2.0, 0.0), (11.0, -38.0 + drag * 3.0, 4.0)
    hip = np.array(hip) + (0, rise * 5.0, 0)
    pose = Pose(
        hip=tuple(hip),
        lean=lean - rise * 3.0,
        trail=trail - drag * 5.0,
        hands=tuple((side * x, y + wave * 4.0, z) for side in (-1, 1)),
        feet=tuple(tuple(hip + foot) for foot in feet),
        grips=(grip, grip),
        mouth=1.0 + max(0.0, rise) * 0.7,
        nod=drag * 2.6,
        tail=_tail(wave),
    )
    wings = []
    for side in (-1, 1):
        # Deitado o corpo, as asas seguem batendo de pé.
        upright = rotation(0, -SWEEPS["fly"][side > 0] if aside else 0.0) @ rotation(6.0)
        wings.append(Wing(_bones([upright @ point for point in _flying_wing(side, t)]), _turn(pose) @ np.array([side * 2.0, 10.0, 1.0]), far=aside and side > 0))
    return pose._replace(wings=tuple(wings))


def _perched(t, aside, _away):
    """Agachada, com as mãos nos joelhos e as asas fechadas atrás do corpo."""
    wave = math.sin(t * TAU)
    hands = tuple((side * 18.0, 25.0 + wave * 0.6, 20.0) for side in (-1, 1))
    pose = Pose((0, 23.0, -4.0), 26.0, hands, ((-15.0, 0, 6.0), (15.0, 0, 6.0)), _tail(wave), grips=((0, -0.5, 0.9) if aside else (0, -0.8, 0.6),) * 2, mouth=0.0, nod=-6.0)
    points = (27.0, 70.0, -20.0), (46.0, 22.0, -18.0), (43.0, 7.0, -18.0), (36.0, -5.0, -18.0), (24.0, -14.0, -17.0)
    return _opened(pose, points, "perch", aside, stretch=math.inf)


def _landed(t, aside, unfurl=0.0, folding=(0.0, 0.0)):
    """Exausta, com as mãos no chão: as costas sobem e descem com o fôlego, e a cabeça pende entre os
    ombros, um pouco atrasada. As asas ficam largadas dos dois lados."""
    wave, late = math.sin(t * TAU), math.sin(t * TAU - 1.2)
    pose = Pose(
        hip=(0, 19.0 + wave * 0.8, -12.0),
        lean=54.0 - wave * 2.6,
        hands=((-26.0, 5.0, 19.0), (25.0, 5.0, 14.0)),
        feet=((-16.0, 0, 0), (16.0, 0, 3.0)),
        grips=((0, -0.3, 1.0),) * 2,
        neck=(0, 46.6, 14.0),
        mouth=2.6 + late * 0.8,
        nod=6.0 - late * 4.0,
        tilt=5.0,
        tail=_tail(),
        spent=True,
    )
    wings = [_dropped(pose, side, aside, wave, unfurl) for side in (-1, 1)]
    wings = [wing._replace(bones=(wing.bones[0] + (0, 4.0 * FOLD * left, 0, 0), *wing.bones[1:])) for wing, left in zip(wings, folding)]
    return _grounded(pose)._replace(wings=tuple(wings))


def _rearing(t, aside, _away):
    """O aviso do mergulho: no ar, com o peito aberto, as garras no alto e as asas abertas."""
    wave = math.sin(t * TAU)
    hands = tuple((side * 34.0, 92.0 + wave, 12.0) for side in (-1, 1))
    pose = Pose((0, 40.0 - wave * 1.6, 0), -12.0, hands, ((-12.0, 12.0, 4.0), (12.0, 9.0, 8.0)), _tail(wave), grips=((0, 1.0, 0.7),) * 2, mouth=3.0)
    return _opened(pose, _wide(1.1 + wave * 0.12), "windup", aside)


def _wide(flap):
    """O punho e as pontas da asa aberta, no tronco: quanto mais flap, mais alta."""
    return (38.0, 58.0 + flap * 14.0, -16.0), (85.0, 60.0 + flap * 24.0, -22.0), (78.0, 30.0 + flap * 19.0, -21.0), (60.0, 12.0 + flap * 12.0, -19.0), (38.0, 2.0 + flap * 6.0, -17.0)


def _diving(t, aside, away):
    """O corpo deita, com as garras na frente, e as asas seguem para o alto, em V."""
    wave = math.sin(t * TAU)
    flap = 0.8 + wave * 0.12
    hands = tuple((side * 12.0, 27.0, 62.0) if away else (side * 25.0, 24.0, 56.0) for side in (-1, 1))
    pose = Pose((0, 44.0, -20.0), 66.0, hands, ((-9.0, 22.0, -50.0), (9.0, 18.0, -46.0)), _tail(wave, 52.0), grips=((0, -0.4, 1.0),) * 2, mouth=3.4)
    points = (30.0, 34.0, -48.0 - flap * 6.0), (72.0, 44.0, -82.0 - flap * 10.0), (70.0, 22.0, -62.0 - flap * 8.0), (56.0, 8.0, -44.0), (34.0, 0, -26.0)
    return _opened(pose, points, "dive", aside)


def _reeling(_t, aside, _away):
    """O golpe que a derrota: o peito abre, e as asas sobem."""
    pose = Pose((0, 33.0, -2.0), -24.0, ((-44.0, 76.0, 8.0), (44.0, 76.0, 8.0)), ((-15.0, 0, 4.0), (15.0, 0, 9.0)), _tail(), grips=((0, 1.0, 0.4),) * 2, mouth=3.2)
    return _opened(pose, _wide(1.2), "reel", aside)


def _fallen(_t, _aside, _away):
    """De bruços, com as asas abertas no chão."""
    pose = Pose((0, 13.0, -16.0), 77.0, ((-36.0, 5.0, 34.0), (36.0, 5.0, 30.0)), ((-19.0, 0, -42.0), (19.0, 0, -46.0)), _tail(), grips=((0, -0.2, 1.0),) * 2, mouth=1.6, nod=6.0, asleep=True)
    points = (44.0, 21.0, 4.0), (90.0, 3.0, -14.0), (88.0, 2.0, 8.0), (74.0, 2.0, 26.0), (50.0, 2.0, 34.0)
    return _opened(pose, [inside(point, pose.hip, (pose.lean, 0, 0)) for point in points], deep=8.0)


def _cocked(t, side):
    """O aviso da varrida: as garras se fincam na laje, e é nelas que o corpo se segura. Ele se torce
    para o lado da asa que se abre."""
    return Pose(
        hip=(0, 23.0, -10.0),
        lean=42.0,
        twist=side * (16.0 + t * 6.0),
        hands=((-27.0, 4.0, 24.0), (27.0, 4.0, 20.0)),
        feet=((-16.0, 0, 0), (16.0, 0, 3.0)),
        grips=((0, -1.0, 0.35),) * 2,
        neck=(0, 49.0, 11.0),
        mouth=3.2,
        nod=-10.0,
        tail=_tail(),
    )


def _lashing(t, side):
    """O golpe: o corpo vira inteiro com a asa, em volta da bacia, para ela bater do lado dele e não
    por baixo do peito. Os pés e uma das mãos já se fincam no meio do caminho, e a mão do lado da asa
    vai no ar, à frente, para o braço não atravessar a pele dela."""
    hip, twist = np.array([0, 21.0, -12.0]), -side * (58.0 + t * 40.0)
    turned, halfway = rotation(0, twist), rotation(0, -side * 78.0)
    held, clawing = hip + halfway @ (-side * 27.0, -17.0, 32.0), hip + turned @ (side * 12.0, -5.0, 58.0)
    down, ahead = (0, -1.0, 0.35), tuple(turned @ (0, -0.5, 1.0))
    return Pose(
        hip=tuple(hip),
        lean=62.0,
        twist=twist,
        swivel=-side * 52.0,
        hands=tuple(tuple(hand) for hand in ((held, clawing) if side > 0 else (clawing, held))),
        feet=((-16.0, 0, 0), (16.0, 0, 3.0)),
        grips=(down, ahead) if side > 0 else (ahead, down),
        neck=(0, 49.0, 11.0),
        mouth=3.8,
        nod=-2.0,
        tail=_tail(),
    )


POSES = {"fly": _flying, "perch": _perched, "windup": _rearing, "dive": _diving, "reel": _reeling, "fallen": _fallen}


def gargoyle(clip, t, yaw=0.0, unfurl=0.0, folding=0.0):
    """yaw é de onde a câmera a vê, que de lado e de costas ela faz outra pose. No meio de uma
    passagem, unfurl é quanto as asas largadas já se ergueram, de 0 a 1, e folding, quanto falta para
    a que varreu se recolher."""
    aside = 45.0 < yaw < 135.0
    # A asa que varre é a do lado direito da tela. A outra fica largada, como no descanso.
    beating = 1 if yaw < 90.0 else -1
    if clip == "land":
        pose = _landed(t, aside, unfurl, (0.0, folding) if beating > 0 else (folding, 0.0))
    elif clip in POSES:
        pose = POSES[clip](t, aside, yaw > 135.0)
    else:
        pose = (_cocked if clip == "snap_windup" else _lashing)(t, beating)
        pose = _grounded(pose)._replace(wings=tuple(_beating(pose, clip, t, side, aside, yaw) if side == beating else _dropped(pose, side, aside) for side in (-1, 1)))
    return posed(partial(_gargoyle, aside), pose)


def _gargoyle(aside, p):
    m = figure(SIZE)
    # As pernas giram em volta da bacia, com os pés junto.
    with m.push(tuple(p.hip), (p.trail, p.swivel, 0)):
        for side, foot in zip((-1, 1), p.feet):
            beast_leg(m, side, (side * 8.0, 0, 0), np.array(foot) - p.hip, SKIN, SKIN_DARK, SKIN, CLAW, r=9.4, upper=18.0, lower=16.0)
    turned = (p.lean, p.twist, 0)
    with m.push(tuple(p.hip), turned):
        m.ball((0, 2.0, 0), (12.0, 9.4, 9.6), SKIN)
        m.ball((0, 13.0, 0), (12.4, 12.0, 9.6), SKIN, blend=5)
        m.ball((0, 30.0, -1.0), (20.0, 14.4, 12.6), SKIN, blend=8)
        m.ball((0, 41.0, -3.0), (15.0, 8.0, 9.4), SKIN, blend=5)
        for side in (-1, 1):
            m.ball((side * 8.6, 29.0, 9.0), (9.6, 7.0, 4.6), SKIN, rot=(0, 0, side * -18), blend=1.5)
            for y in (6.0, 12.4, 18.6):
                m.ball((side * 4.2, y, 8.4), (4.4, 3.4, 2.8), SKIN, blend=1)
            # Omoplata, de onde sai a asa.
            m.ball((side * 9.4, 33.0, -9.0), (7.0, 9.0, 5.4), SKIN, rot=(0, 0, side * 24), blend=2)
        for y, z, size in SPIKES:
            m.limb((0, y, z), (0, y + size * 0.5, z - size * 1.5), size * 0.72, 0.6, HORN, blend=0.8)
        for a, b, r in zip(p.tail, p.tail[1:-1], (4.8, 3.6, 2.6)):
            m.limb(a, b, r, r * 0.74, SKIN, blend=1)
        m.limb(p.tail[-2], p.tail[-1], 4.6, 0.6, SKIN_DARK)
        for side, hand, grip, wing in zip((-1, 1), p.hands, p.grips, p.wings):
            _arm(m, side, hand, grip, p)
            _wing(m, side, wing, _turn(p))
        with m.push(p.neck, (-p.lean * 0.9 - 4.0 + p.nod, 0, p.tilt)):
            _head(m, p.mouth, p.spent, p.asleep, aside)
    m.pop()
    return m


def _arm(m, side, hand, grip, p):
    """Um braço, do ombro às garras, com a mão onde a pose a põe."""
    turned = (p.lean, p.twist, 0)
    shoulder = np.array([side * 20.0, 34.0, -1.0])
    m.ball(shoulder, (9.6, 9.8, 9.6), SKIN, blend=3)
    elbow, wrist = joint(shoulder, inside(hand, p.hip, turned), 19.0, 18.0, (side * 1.0, -0.3, -0.7))
    m.limb(shoulder, elbow, 8.0, 6.2, SKIN, blend=2)
    m.limb(elbow, wrist, 7.2, 5.0, SKIN, blend=2)
    way = inside(grip, (0, 0, 0), turned)
    m.ball(wrist + way * 2.0, (6.2, 6.0, 6.0), SKIN_DARK, blend=1)
    claws(m, wrist + way * 5.0, way, (1, 0, 0), CLAW, gap=3.1, reach=8.0, r=1.7)


def _wing(m, side, wing, turn):
    """Asa de morcego: braço, garra, quatro dedos e a membrana recortada entre eles, em tiras."""
    root, skin = _root(side), WING_FAR if wing.far else WING
    wrist, *fingers = (turn.T @ _end(bone) for bone in wing.bones)
    wrist = root + wrist
    tips = [wrist + finger for finger in fingers]
    m.limb(root, wrist, 4.6, 3.2, SKIN_DARK)
    m.limb(wrist, wrist + turn.T @ wing.claw, 2.4, 0.5, HORN)
    for tip in tips:
        m.limb(wrist, tip, 2.4, 0.8, SKIN_DARK)
    low = root + np.array([side * 3.0, -22.0, wing.deep])
    panels = [(wrist, wrist, a, b) for a, b in zip(tips, tips[1:])] + [(wrist, root, tips[-1], low)]
    for a0, a1, b0, b1 in panels:
        for k in range(1, WING_STRIPS):
            u = k / WING_STRIPS
            a, b = a0 * (1 - u) + a1 * u, b0 * (1 - u) + b1 * u
            b = b + (a - b) * 0.24 * math.sin(u * math.pi)
            m.limb(a + (b - a) * 0.04, b, 1.8, 1.8, skin, blend=1.6)


def _head(m, mouth, spent, asleep, aside):
    """spent é o cansaço: a testa cai, a língua sai e o olho vira uma fresta. asleep o fecha."""
    m.ball((0, 0, 0), (11.4, 11.0, 10.8), SKIN)
    m.ball((0, -6.0, 5.4), (8.8, 5.6, 6.8), SKIN, blend=3)
    m.ball((0, -1.4, 11.6), (3.4, 2.8, 2.6), SKIN_DARK, blend=1.5)
    brow = ((1.8, 6.6, 9.6), (9.4, 3.4, 7.4)) if spent else ((1.8, 4.6, 10.0), (9.0, 7.0, 6.6))
    for side in (-1, 1):
        m.limb(*(np.array(point) * (side, 1.0, 1.0) for point in brow), 2.6, 1.8, SKIN, blend=1.5)
        # Chifre curvo para fora e para cima, e a orelha pontuda embaixo.
        points = HORNS[aside]
        for (x0, y0, z0), (x1, y1, z1), r0, r1 in zip(points, points[1:], (4.2, 3.4, 2.4), (3.4, 2.4, 0.5)):
            m.limb((side * x0, y0, z0), (side * x1, y1, z1), r0, r1, HORN)
        m.limb((side * 9.0, 0, -1.0), (side * 20.0, 4.0, -5.0), 3.6, 0.6, SKIN, blend=1.5)
    if mouth:
        m.ball((0, -9.0 - mouth * 0.5, 8.2), (6.2, 1.6 + mouth, 5.0), MOUTH)
        m.ball((0, -11.6 - mouth * 1.5, 6.4), (6.6, 2.4, 6.2), SKIN, blend=1)
        for side in (-1, 1):
            m.limb((side * 4.4, -7.4, 12.0), (side * 4.2, -11.6, 12.4), 1.5, 0.5, FANG)
            m.limb((side * 4.8, -10.6 - mouth * 1.4, 10.6), (side * 5.0, -7.4 - mouth, 11.2), 1.3, 0.4, FANG)
        if spent:
            tip = (1.0, -19.0 - mouth * 1.8, 14.0)
            m.limb((0, -8.6 - mouth, 10.0), (0, -11.4 - mouth * 1.4, 14.4), 3.2, 3.4, TONGUE)
            m.limb((0, -11.4 - mouth * 1.4, 14.4), tip, 3.4, 2.6, TONGUE, blend=1)
    else:
        m.stamp((0, -8.6, 12.0), ["k.......k", ".kkkkkkk."], {"k": INK}, depth=8)
        for side in (-1, 1):
            m.limb((side * 4.6, -9.4, 11.0), (side * 5.0, -5.0, 11.8), 1.4, 0.4, FANG)
    if asleep:
        eyes(m, 5.6, 1.6, 10.0, "asleep", RED_EYE, spread=0.36, depth=8)
    elif spent:
        for side in (-1, 1):
            m.stamp((side * 5.6, 0.8, 10.4), DROOPING if side < 0 else [row[::-1] for row in DROOPING], RED_EYE, (side * 0.36, 0.05, 1), depth=8)
    else:
        eyes(m, 5.6, 1.6, 10.0, "fierce", RED_EYE, spread=0.36, depth=8)
