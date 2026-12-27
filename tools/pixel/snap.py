"""O golpe de um chefe em quem fica colado nele (enemies/cling.gd): o aviso, de meio segundo, e o
golpe, que bate no primeiro quadro, varre em volta dele e volta à pose de antes."""

from collections.abc import Callable
from typing import NamedTuple

from . import fx, sdf
from .tween import between

# Os quadros de cada sequência e os ticks de cada um.
WINDUP, HIT = (10, 3), (8, 3)
# O que cada quadro anda da pose de antes até a armada, e o quanto da varrida já passou.
ARMING = (0.82, 1.10, 1.0)
SWEPT = (0.0, 0.72, 1.0)
# A volta desfaz a varrida pelo mesmo caminho, para a pinça não passar por cima da cara: de que
# ponto dela cada quadro parte, e o quanto já anda até a pose de antes.
RETURN = ((0.5, 0.16), (0.0, 0.5), (0.0, 0.86), (0.0, 1.04), (0.0, 1.0))


class Snap(NamedTuple):
    """Como um chefe golpeia, em pixels da tela: o meio da volta, a partir do pé dele, e o
    alcance, para os lados e para a frente. swing(t, yaw) dá os ângulos em que os riscos nascem,
    em graus no sentido do relógio a partir da direita, e se é nesse sentido que ele varre."""

    middle: float
    reach: tuple[float, float]
    swing: Callable


def tremble(t):
    """O tremor de quem se segura no aviso: muda de lado a cada quadro e cresce até o golpe."""
    return (0.4 + 0.6 * t) * (1.0 if round(t * (WINDUP[0] - 1)) % 2 else -1.0)


def sweep(t, yaw):
    """A varrida de quem golpeia com uma coisa só, que se arma sempre do lado direito da tela."""
    clockwise = yaw < 90.0
    turned = 12.0 + 54.0 * t
    return ((0.0 if 45.0 < yaw < 135.0 else 90.0 if clockwise else -90.0) + (turned if clockwise else -turned),), clockwise


def whirl(t, yaw):
    """A de quem bate para os dois lados de uma vez, com um braço oposto ao outro."""
    (angle,), clockwise = sweep(t, yaw)
    return (angle, angle + 180.0), clockwise


def add(sheet, model, snap, streaks, ramp="bone", still="walk", prefix="", sides=None, blur=None, back=None):
    """As duas sequências numa folha. model(clip, t, yaw) é a pose, e still, a de antes e a de
    depois. streaks traz os riscos no ar em cada quadro da varrida (ver fx.slash), que passam por
    trás do corpo: quem golpeia fica à vista. blur(imagem, k, yaw) põe no quadro k do aviso o
    borrão do que já gira, e back(parte) dá o que still leva a mais em cada quadro da volta."""
    size, foot, (wide, deep) = sheet.size, sheet.foot, snap.reach
    named = {"sides": sides} if sides else {}

    def arm(t, yaw):
        pose, k = model(f"{prefix}snap_windup", t, yaw), round(t * (WINDUP[0] - 1))
        if k < len(ARMING) - 1:
            pose = between(model(still, 0.0, yaw), pose, ARMING[k])
        return blur(sdf.render(pose, size, foot, yaw=yaw), k, yaw) if blur else pose

    def strike(t, yaw):
        k = round(t * (HIT[0] - 1))
        if k >= len(SWEPT):
            since, share = RETURN[k - len(SWEPT)]
            return between(model(f"{prefix}snap", since, yaw), model(still, 0.0, yaw, **(back(share) if back else {})), share)
        angles, clockwise = snap.swing(SWEPT[k], yaw)
        image = sdf.render(model(f"{prefix}snap", SWEPT[k], yaw), size, foot, yaw=yaw)
        for angle in angles:
            trail = fx.slash(size, (foot[0], foot[1] + int(snap.middle)), (0, 0), angle, clockwise, streaks[k], taper=0.55, reach=wide, ramp=ramp, flat=deep / wide)
            image = fx.over(trail, image)
        return image

    sheet.turn(f"{prefix}snap_windup", arm, *WINDUP, loop=False, **named)
    return sheet.turn(f"{prefix}snap", strike, *HIT, loop=False, **named)
