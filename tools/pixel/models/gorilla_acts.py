"""O que o gorila das ruínas faz (enemies/gorilla.gd): as poses dele e o tick em que ele chega a
cada uma. Os ticks são os da luta e os do som de cada gesto (tools/sfx.py)."""

import math
from typing import NamedTuple

import numpy as np

from ..snap import Snap, sweep, tremble
from ..tween import mixed
from .common import seen_at
from .gorilla import gorilla

TAU = math.tau


class Pose(NamedTuple):
    """Onde está cada parte dele, em pixels a partir do chão entre os pés, e o giro dela, em graus.
    A mão traz o pulso, a forma, para onde a palma olha e para onde os dedos apontam. No punho,
    são o lado dos nós e o do braço. rock é o meio da pedra que ele segura, e crumbs, o quanto
    as lascas do piso já voaram, de 0 a 1. stretch é até quantas vezes o braço se alonga, no
    borrão de um golpe."""

    hips: tuple
    chest: tuple
    head: tuple
    hands: tuple
    feet: tuple
    lean: tuple = (0.0, 0.0, 0.0)
    face: tuple = (0.0, 0.0, 0.0)
    elbows: tuple = ((-1.0, 0.1, -0.5), (1.0, 0.1, -0.5))
    knees: tuple = ((-0.7, 0.2, 1.0), (0.7, 0.2, 1.0))
    toes: float = 0.0
    mood: str = "stern"
    mouth: float = 0.0
    breath: float = 0.0
    rock: tuple = ()
    crumbs: float = 0.0
    stretch: float = 1.0


def both(x, y, z):
    """Um lugar de cada lado dele."""
    return (-x, y, z), (x, y, z)


def hands(at, kind="fist", facing=(0.0, 0.0, 1.0), up=(0.0, 1.0, 0.0)):
    """As duas mãos, cada uma o espelho da outra."""
    return tuple(zip(both(*at), (kind, kind), both(*facing), both(*up)))


def played(tick, *steps):
    """A pose num tick. Cada passo traz o tick em que ele chega à pose."""
    for (start, a), (end, b) in zip(steps, steps[1:]):
        if tick < end:
            return mixed(a, b, max(0.0, (tick - start) / (end - start)))
    return steps[-1][1]


def shifted(pose, high=0.0, side=0.0, ahead=0.0, **more):
    """A mesma pose com o tronco e a cabeça deslocados."""
    moved = {part: tuple(np.add(getattr(pose, part), (side, high, ahead)).tolist()) for part in ("chest", "head")}
    return pose._replace(**(moved | more))


# ------------------------------------------------------------------ de pé

STAND = Pose((0, 35, -15), (0, 60, 0), (0, 73, 26), hands((45, 13, 21)), both(22, 0, -8), (14, 0, 0), (6, 0, 0))
# As palmas dos dois lados da pedra e embaixo dela.
SIDEWAYS, UNDER = ((-1, 0, 0), (0, 0.3, 1)), ((0, 0.77, 0.64), (-0.31, 0.61, -0.73))
AHEAD, DOWNWARD = ((0, 0, 1), (0, 1, 0)), ((0, -0.8, 0.6), (0, 0.6, 0.8))

GRAB = Pose((0, 27, -17), (0, 44, 4), (0, 53, 37), hands((31, 15, 42), "palm", *SIDEWAYS), both(24, 0, -10), (32, 0, 0), (14, 0, 0), rock=(0, 8, 46))
STRAIN = GRAB._replace(hips=(0, 25, -20), chest=(0, 42, -1), head=(0, 52, 31), face=(4, 0, 0), mouth=0.35, rock=(0, 13, 46))
HEAVE = Pose((0, 34, -12), (0, 57, -6), (0, 72, 14), hands((31, 50, 44), "palm", *SIDEWAYS), both(23, 0, -6), (6, 0, 0), (0, 0, 0), mouth=0.5, rock=(0, 56, 48), crumbs=0.4)
RAISE = Pose((0, 35, -9), (0, 64, -6), (0, 79, 14), hands((29, 91, 32), "palm", *UNDER), both(22, 0, -4), (-4, 0, 0), (-4, 0, 0), mouth=0.8, rock=(0, 109, 34), crumbs=0.8)
HOLD = Pose((0, 34, -8), (0, 65, -4), (0, 79, 19), hands((25, 105, 6), "palm", *UNDER), both(22, 0, -2), (-8, 0, 0), (-2, 0, 0), mouth=1.0, rock=(0, 129, 4), crumbs=1.0)
DRAWN = HOLD._replace(hips=(0, 33, -4), chest=(0, 64, -10), lean=(-20, 0, 0), head=(0, 79, 8), face=(-12, 0, 0), hands=hands((25, 102, -14), "palm", *UNDER), rock=(0, 125, -20))
OVER = HOLD._replace(hips=(0, 37, -8), chest=(0, 69, 2), lean=(2, 0, 0), head=(0, 82, 25), face=(4, 0, 0), hands=hands((24, 111, 22), "palm", *UNDER), rock=(0, 132, 28))
FLING = Pose((0, 37, -7), (0, 64, 8), (0, 74, 36), hands((24, 92, 54), "palm", *DOWNWARD), both(22, 0, -6), (26, 0, 0), (8, 0, 0), mouth=1.0, rock=(0, 106, 66))
THROWN = FLING._replace(chest=(0, 59, 11), head=(0, 65, 40), lean=(34, 0, 0), hands=hands((30, 55, 62), "palm", *DOWNWARD), rock=())
LOW = shifted(STAND, -5, hips=(0, 32, -15), lean=(24, 0, 0), mouth=0.4)


def _idle(tick):
    """Respira fundo, de punhos no chão, e a cabeça vai de um lado ao outro."""
    turn = tick / 48 * TAU
    wave, late = math.sin(turn), math.sin(turn - 0.8)
    return STAND._replace(chest=(0, 60 + 1.4 * wave, 0), head=(0, 73 + 1.6 * late, 26), face=(6 - 2 * late, 5 * math.sin(turn - 0.4), 0), breath=wave)


def _rock_windup(tick):
    """Arranca um pedaço do piso, com força, e o ergue de uma vez."""
    if tick >= 21:
        return shifted(HOLD, 0.8 * (-1) ** (tick // 3))
    return played(tick, (-4, STAND), (0, GRAB), (3, GRAB), (7, STRAIN), (12, HEAVE), (15, RAISE), (18, shifted(HOLD, 2, rock=(0, 132, 0))), (21, HOLD))


def _rock_throw(tick):
    """Puxa a pedra para trás e a solta no tick 5, com o corpo todo indo atrás dela."""
    return played(tick, (-1, HOLD), (1, DRAWN), (3, OVER), (4, FLING), (5, THROWN), (8, shifted(THROWN, -4, hands=hands((36, 32, 52)), mouth=0.6)), (12, LOW), (17, STAND))


# De um lado, a mão que joga os cocos. No outro, o punho no chão segura o corpo.
PROP = STAND.hands[1]


# O cotovelo de quem arma o braço, para fora e para baixo.
ARMED = ((-1.0, -0.9, 0.1), (1.0, 0.1, -0.5))


def _tossing(at, facing, up, kind="cup", **more):
    return STAND._replace(hands=((at, kind, facing, up), PROP), **more)


SCOOP = _tossing((-52, 15, 14), (0.6, 0.5, 0.6), (-0.2, -0.3, 1), "palm", chest=(-3, 53, 2), lean=(20, 6, 10), head=(-6, 64, 28), face=(8, -10, 8), mouth=0.6)
SCOOPED = _tossing((-60, 30, 8), (0.2, 1, 0.2), (-0.9, 0.2, 0.4), chest=(-1, 58, 0), lean=(12, -6, 4), head=(-3, 71, 26), face=(6, -4, 4), mouth=0.2)
LIFTED = _tossing((-64, 62, -8), (0.2, 1, 0.3), (-0.8, 0.3, -0.5), chest=(2, 62, -2), lean=(8, -20, -4), head=(1, 77, 25), face=(4, 2, 0), mouth=0.8, elbows=ARMED)
COCKED = _tossing((-58, 88, -30), (0.2, 0.9, 0.4), (-0.5, 0.4, -0.8), chest=(5, 62, -4), lean=(4, -34, -10), head=(4, 78, 24), face=(2, 4, 0), mouth=1.0, elbows=ARMED)
SLUNG = COCKED._replace(hands=(((-34, 108, 24), "cup", (0, 0.5, 0.9), (-0.2, 0.9, -0.4)), PROP), chest=(2, 62, 3), lean=(14, 0, -4), head=(2, 76, 30))
TOSSED = _tossing((-8, 74, 62), (0.2, -0.7, 0.7), (0.3, 0.6, 0.7), "palm", chest=(-3, 58, 8), lean=(26, 28, 4), head=(-1, 68, 36), face=(8, 2, 0), mouth=1.0)
FOLLOWED = TOSSED._replace(hands=(((16, 25, 46), "palm", (0.6, -0.5, 0.4), (0.7, -0.2, 0.6)), PROP), chest=(-3, 54, 8), lean=(30, 36, 6), head=(-1, 63, 36), mouth=0.6)


def _nuts_windup(tick):
    """Cata três cocos do piso com uma mão e a leva para trás da cabeça. São três gritos, nos
    ticks 0, 6 e 11, e o último dura até ele soltar."""
    if tick >= 15:
        return shifted(COCKED, 0.8 * (-1) ** (tick // 3))
    return played(tick, (-4, STAND), (0, SCOOP), (3, SCOOPED), (6, LIFTED), (9, LIFTED._replace(mouth=0.3)), (12, COCKED))


def _nuts_throw(tick):
    return played(tick, (-1, COCKED), (1, shifted(COCKED, -2, lean=(2, -40, -12))), (3, SLUNG), (5, TOSSED), (8, FOLLOWED), (13, LOW), (17, STAND))


GATHERED = Pose((0, 28, -20), (0, 51, -14), (0, 60, 13), hands((27, 36, 20), "palm", *AHEAD), both(22, 0, -8), (4, 0, 0), (22, 0, 0), ((-1, -0.5, -0.4), (1, -0.5, -0.4)))
SHOVED = Pose(
    (0, 33, -4), (0, 58, 18), (0, 70, 43), hands((23, 46, 90), "palm", *AHEAD), ((-23, 0, -16), (23, 0, 6)), (26, 0, 0), (-4, 0, 0), ((-1, -0.6, 0), (1, -0.6, 0)), mouth=1.0
)


def _shove(tick):
    """Recolhe os braços, de cabeça baixa, e no tick 8 empurra com as duas mãos."""
    start = STAND._replace(hands=hands((34, 40, 26), "palm", *AHEAD), chest=(0, 57, -4))
    return played(tick, (-2, STAND), (0, start), (3, GATHERED), (7, shifted(GATHERED, -2, ahead=-3)), (8, SHOVED), (12, shifted(SHOVED, -1, ahead=-2)), (16, LOW), (21, STAND))


# ------------------------------------------------------------------ o pulo

CROUCH = Pose((0, 20, -16), (0, 39, 2), (0, 49, 34), hands((52, 26, -16)), both(24, 0, -6), (34, 0, 0), (-8, 0, 0), ((-1, 0.6, -0.6), (1, 0.6, -0.6)), mouth=0.35)
SPRUNG = Pose((0, 43, -2), (0, 73, 9), (0, 88, 33), hands((48, 92, 26), "palm", *AHEAD), both(17, 3, -26), (22, 0, 0), (-10, 0, 0), knees=((-0.4, 0, 1), (0.4, 0, 1)), toes=42.0, mouth=0.8)
TUCKED = Pose((0, 40, -6), (0, 66, 4), (0, 79, 29), hands((62, 88, 6), "palm", *AHEAD), both(25, 17, 6), (16, 0, 0), (2, 0, 0), mouth=0.6)
FALLING = Pose((0, 38, -9), (0, 68, -4), (0, 81, 21), hands((44, 112, 4)), both(24, 7, 14), (2, 0, 0), (10, 0, 0), toes=-16.0, mouth=1.0)
SMASHED = Pose((0, 17, -16), (0, 38, 2), (0, 46, 32), hands((48, 11, 26)), both(25, 0, -6), (30, 0, 0), (10, 0, 0), mouth=0.4)
# Abertos para os lados, de lado os braços apontam para a câmera: o de perto vira uma bola, e o de
# longe, outra, solta em cima das costas. Visto dali, ele joga um para trás e deixa o outro no
# chão, alcança o alto com os dois, os traz para a frente e os ergue juntos.
FISTED, OPENED = ("fist", (0, 0, 1), (0, 1, 0)), ("palm", (-0.3, 0, 0.95), (0, 1, 0.1))
ASIDE = {
    "crouch": CROUCH._replace(hands=(((-34, 27, -44), *FISTED), ((36, 13, 26), *FISTED)), elbows=((-0.6, 0.9, 0.2), (1.0, 0.1, -0.5))),
    "sprung": SPRUNG._replace(hands=(((-26, 122, 10), *OPENED), ((24, 118, 32), *OPENED)), elbows=((-0.8, -0.2, -0.8), (0.8, -0.2, -0.8))),
    "tucked": TUCKED._replace(hands=(((-30, 54, 40), *FISTED), ((28, 42, 47), *FISTED)), elbows=((-0.6, -0.9, 0.1), (0.6, -0.9, 0.1))),
    "falling": FALLING._replace(hands=(((-18, 122, 2), *FISTED), ((16, 124, 12), *FISTED)), elbows=((-0.9, 0.0, -0.5), (0.9, 0.0, -0.5))),
}
LEAPING = {"crouch": CROUCH, "sprung": SPRUNG, "tucked": TUCKED, "falling": FALLING}


def _leap_windup(tick, aside=False):
    crouch = (ASIDE if aside else LEAPING)["crouch"]
    if tick >= 8:
        return shifted(crouch, 0.7 * (-1) ** (tick // 2))
    return played(tick, (-2, STAND), (6, crouch))


def _leap(tick, aside=False):
    """As pernas empurram, ele se encolhe no alto e desce de punhos erguidos."""
    drift = 1.4 * math.sin(tick / 42 * TAU * 2)
    crouch, sprung, tucked, falling = (ASIDE if aside else LEAPING).values()
    steps = ((-2, crouch), (2, sprung), (6, sprung), (14, tucked), (24, tucked), (32, falling))
    if aside:
        # Os braços sobem pela frente dele: por trás, eles se dobravam em cima do ombro.
        swung = mixed(crouch, sprung, 0.5)._replace(hands=(((-34, 48, 44), *FISTED), ((30, 48, 50), *FISTED)), elbows=((-0.6, -0.9, 0.1), (0.6, -0.9, 0.1)))
        steps = (steps[0], (0, swung), *steps[1:])
    return shifted(played(tick, *steps), drift)


def _land(tick):
    """Batem os pés e, no tick 3, as mãos."""
    return played(tick, (-1, FALLING), (0, SMASHED._replace(hands=hands((52, 60, 30)), mouth=0.8)), (3, SMASHED), (4, SMASHED), (8, shifted(STAND, 3)), (12, STAND))


# ------------------------------------------------------------------ o cansaço

FLOPPED = ((0, 0.93, 0.37), (0.21, 0.37, -0.91))
DOZE = Pose(
    (0, 21, -16), (0, 52, -14), (5, 66, 8), hands((45, 10, 12), "palm", *FLOPPED), both(24, 7, 27), (4, 0, 0), (8, 6, -14),
    knees=((-0.8, 0.9, 0.2), (0.8, 0.9, 0.2)), toes=-58.0, mood="asleep", mouth=0.3,
)  # fmt: skip
SIT = DOZE._replace(head=(0, 68, 10), face=(4, 0, 0), hands=hands((44, 12, 14)), mood="stern", mouth=0.0)
PANTING = Pose((0, 33, -15), (0, 55, 1), (0, 61, 30), hands((45, 13, 21)), both(22, 0, -8), (20, 0, 0), (22, 0, 0), mood="drowsy", mouth=0.7)
BACKING = Pose((0, 29, -22), (0, 57, -14), (0, 69, 10), hands((47, 26, 14)), both(23, 1, 6), (4, 0, 0), (14, 0, 0), toes=-14.0, mood="drowsy", mouth=0.5)
SEATED = DOZE._replace(hips=(0, 17, -16), chest=(0, 45, -14), head=(0, 56, 12), face=(18, 0, -4), hands=hands((48, 9, 14), "palm", *FLOPPED), feet=both(25, 12, 28), toes=-70.0, lean=(8, 0, 0))
WOKEN = SIT._replace(head=(0, 72, 9), face=(-4, 0, 0), mood="drowsy", mouth=0.2)
PUSHING = Pose((0, 26, -20), (0, 50, 2), (0, 59, 30), hands((45, 12, 20)), both(24, 1, 8), (26, 0, 0), (8, 0, 0), toes=-14.0, mouth=0.4)


def _snoring(pose, full, lips=0.0):
    """O peito cheio até full, de 0 a 1, com a cabeça que sobe com ele."""
    (x, y, z), (lean, *turned) = pose.head, pose.lean
    return shifted(pose, 3.0 * full, head=(x, y + 6.0 * full, z - full), lean=(lean - 4.0 * full, *turned), face=(12.0 - 16.0 * full, 6, -14), mouth=0.15 + 0.45 * full + lips, breath=1.6 * full)


def _doze(tick):
    """O ronco: puxa o ar por meio segundo e o solta mais devagar, com os beiços batendo."""
    full = float(np.interp(tick, (0, 28, 35, 57, 60), (0, 1, 1, 0, 0)))
    return _snoring(DOZE, full * full * (3 - 2 * full), 0.12 * (-1) ** (tick // 3) if 37 < tick < 55 else 0.0)


def _sit(tick):
    """Solta o ar, dá um passo atrás e se larga no chão, onde bate no tick 18."""
    return played(tick, (-2, STAND), (3, PANTING), (8, shifted(PANTING, -2)), (13, BACKING), (18, SEATED), (20, _snoring(DOZE, 0.6)), (23, _doze(0)))


def _stir(tick):
    """O ronco engasga três vezes, nos ticks 16, 20 e 24, e ele levanta a cabeça, estranhando."""
    gasp = _snoring(DOZE, 1.7)._replace(mouth=0.0)
    slack = _snoring(DOZE, 0.5)._replace(mouth=0.5)
    blink = WOKEN._replace(mood="asleep")
    steps = ((0, _snoring(DOZE, 0.5)), (12, _snoring(DOZE, 1.0)), (14, slack), (16, gasp), (18, slack), (20, gasp), (22, slack), (24, gasp), (26, slack))
    return played(tick, *steps, (30, blink), (34, WOKEN), (36, blink), (38, WOKEN), (44, shifted(WOKEN, 2)))


def _rise(tick):
    return played(tick, (-2, WOKEN), (4, PUSHING), (10, shifted(STAND, 5, hips=(0, 37, -15), mouth=0.5)), (15, STAND))


def _rest(tick):
    """Sentado, de olho na porta."""
    wave = math.sin(tick / 40 * TAU)
    return shifted(SIT, 1.2 * wave, breath=wave)


# ------------------------------------------------------------------ no peito, no tapa e no chão

UPRIGHT = Pose((0, 40, -8), (0, 74, -6), (0, 92, 15), hands((50, 84, 30), "palm", (-0.8, 0, -0.5), (-0.4, 0.8, 0.3)), both(22, 0, -4), (-6, 0, 0), (2, 0, 0), ((-1, -0.3, 0), (1, -0.3, 0)), mouth=0.2)
BEATEN = hands((13, 60, 31), "palm", (-0.2, 0, -1), (-0.9, 0.5, 0))
ROAR = Pose((0, 40, -6), (0, 75, -8), (0, 94, 10), hands((66, 98, 12), "palm", (0, 0, 1), (0.6, 0.8, 0)), both(23, 0, -4), (-16, 0, 0), (-20, 0, 0), ((-1, -0.6, 0), (1, -0.6, 0)), mouth=1.0)
# Os ticks em que cada mão bate, os do som (ape_wake), e o do rugido.
BEATS, ROARS = ((2, 14, 24, 33), (8, 19, 29)), 35


def _drum(tick):
    """Uma mão de cada vez no peito, cada vez mais depressa, e o rugido de braços abertos."""
    if tick >= ROARS:
        return shifted(mixed(UPRIGHT, ROAR, min(1.0, (tick - ROARS + 2) / 4)), 1.0 * (-1) ** (tick // 2))
    near = [max(0.0, 1.0 - min(abs(tick - beat) for beat in beats) / 4.5) for beats in BEATS]
    struck = tuple(mixed(out, on, k) for out, on, k in zip(UPRIGHT.hands, BEATEN, near))
    sway = near[1] - near[0]
    return shifted(UPRIGHT, 0, 2.0 * sway, hands=struck, lean=(-6, 5 * sway, 2 * sway), mouth=0.2 + 0.4 * tick / ROARS)


def _wake(tick):
    """De sentado a de pé, com a mão da primeira batida já no alto. Leva 24 ticks."""
    return played(tick, (-2, SIT), (4, PUSHING), (12, shifted(UPRIGHT, -8, hips=(0, 36, -10))), (18, shifted(UPRIGHT, 2)), (22, UPRIGHT))


# O tapa em volta: o meio da volta, a partir do pé, e o alcance, na tela (ver snap.py).
SLAP = Snap(-12.0, (114.0, 88.0), sweep)
# Do pulso à ponta dos dedos.
HAND = 22.0
WARN = Pose(
    (0, 32, -14), (-4, 57, 0), (-5, 68, 28), (STAND.hands[0], ((74, 74, -16), "palm", (0, 0, 1), (0.7, 0.7, -0.2))), both(23, 0, -8), (18, 30, -8), (6, -14, 4),
    ((-1.0, 0.1, -0.5), (0.6, -1.0, -0.4)),
)  # fmt: skip
# Os quadros do aviso em que ele tosse, de dentes à mostra, no compasso do som (ape_snap_warn).
BARKS = (0, 3, 5, 7, 9)


def _slap_windup(t):
    return shifted(WARN, side=tremble(t), mouth=0.9 if round(t * 9) in BARKS else 0.45)


def _slap(t):
    """O braço varre em volta, de mão aberta, rente ao chão."""
    (angle,), _clockwise = SLAP.swing(t, 0.0)
    way = math.radians(angle)
    x, y = (SLAP.reach[0] - HAND) * math.cos(way), (SLAP.reach[1] - HAND) * math.sin(way) + SLAP.middle
    # A palma vai à frente, para o lado em que a mão corre, e os dedos seguem o braço.
    slapping = (tuple(seen_at(x, y, 12.0, 0.0).tolist()), "palm", (-math.sin(way), 0.0, math.cos(way)), (math.cos(way), 0.0, math.sin(way)))
    lean = (30.0, -24.0 - 34.0 * t, 6.0)
    return WARN._replace(hands=(STAND.hands[0], slapping), chest=(2, 49, 14), head=(3, 60, 42), lean=lean, face=(6, 8, 0), mouth=1.0, stretch=1.6)


REEL = DOZE._replace(chest=(0, 50, -24), lean=(-22, 0, 4), head=(3, 68, -14), face=(-26, 6, 12), hands=hands((58, 74, 2), "palm", (0, 0, 1), (0.6, 0.8, 0)), feet=both(26, 18, 28), toes=-78.0, mood="pain", mouth=1.0)
SLUMPED = REEL._replace(hips=(0, 21, -20), chest=(0, 48, -4), lean=(26, 0, 0), head=(2, 58, 24), face=(18, 5, 13), hands=hands((55, 46, 30), "palm", (0, -1, 0.2), (0.6, 0, 0.8)), feet=both(25, 6, 14), toes=-40.0)
FALLEN = Pose((0, 19, -26), (0, 24, 6), (2, 18, 44), hands((60, 9, 34), "palm", (0, -1, 0.2), (0.6, 0, 0.8)), both(24, 2, -42), (72, 0, 0), (-6, 4, 14), ((-1, 0.6, 0), (1, 0.6, 0)), toes=60.0, mood="pain", mouth=0.6)


def _reel(tick):
    """O último golpe o pega sentado e o joga para trás."""
    return played(tick, (-2, DOZE), (2, mixed(DOZE, REEL, 1.1)), (4, REEL))


def _fallen(tick):
    """Cai para a frente, de cara no chão."""
    return played(tick, (-3, REEL), (3, SLUMPED), (9, FALLEN))


# Os que mudam de braços conforme de onde a câmera o vê.
TURNED = ("leap_windup", "leap")
# Cada gesto, pela sequência dele na folha.
ACTS = {
    "idle": _idle,
    "throw_windup": _rock_windup,
    "throw": _rock_throw,
    "toss_windup": _nuts_windup,
    "toss": _nuts_throw,
    "shove": _shove,
    "leap_windup": _leap_windup,
    "leap": _leap,
    "land": _land,
    "sit": _sit,
    "doze": _doze,
    "stir": _stir,
    "rise": _rise,
    "rest": _rest,
    "wake": _wake,
    "drum": _drum,
    "snap_windup": _slap_windup,
    "snap": _slap,
    "reel": _reel,
    "fallen": _fallen,
}


def act(clip, tick, aside=False):
    """O modelo dele a tantos ticks do começo de uma sequência. No aviso e no tapa, o tick é a
    parte já passada, de 0 a 1, como snap.py pede. aside é a vista de lado, em que os gestos de
    TURNED são outros."""
    return gorilla(ACTS[clip](tick, aside) if clip in TURNED else ACTS[clip](tick))
