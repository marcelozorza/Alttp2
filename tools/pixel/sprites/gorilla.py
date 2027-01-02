"""O gorila das ruínas, a pedra que ele atira e os pilares em que ele sobe."""

import math

from .. import fx, palette, perch, snap
from ..models import gorilla_acts as acts
from ..models.gorilla import chunk, crumbled
from ..sdf import Model, render
from ..sheet import SIDES, Sheet, Still
from ..themes import THEMES

# A folga para desenhar o gorila, com o pé dele, e a pedra no ar, que tem o meio dela no pé da
# folha, e no chão, o lugar em que ela bateu.
ROOM, STAND = (330, 330), (165, 240)
SIZE, FOOT = (228, 180), (114, 108)
FRONT = ("down",)
# De cada gesto, os quadros e os ticks de cada um. O que começa mais depressa do que segue traz
# também os dos primeiros: o lance, por exemplo, solta a pedra no tick 5.
SIDED = {
    "throw_windup": (8, 3),
    "throw": (5, 3, 5, 1),
    "toss_windup": (8, 3),
    "toss": (5, 3, 5, 1),
    "shove": (5, 3, 4, 2),
    "leap_windup": (7, 2),
    "leap": (9, 4, 3, 2),
}
FACING = {"drum": (24, 2), "land": (7, 2), "sit": (12, 2), "stir": (22, 2), "rise": (9, 2), "reel": (1, 6, 2, 2), "fallen": (1, 6, 3, 3)}
# Os riscos da mão aberta em cada quadro do tapa (ver snap.py).
PALMS = (
    ((114, 114, 11, 0, 206), (102, 104, 8, 0, 172), (91, 94, 6, 0, 134), (80, 84, 5, 0, 96), (113, 112, 5, 216, 250, 0.8)),
    ((114, 112, 8, 0, 112), (102, 102, 6, 3, 92), (91, 92, 5, 6, 72), (113, 112, 5, 124, 164, 0.8), (101, 101, 4, 106, 138, 1.0)),
    ((113, 111, 5, 26, 70, 0.8), (101, 101, 4, 30, 68, 1.0), (112, 111, 4, 84, 118, 1.4)),
)
# O sopro do empurrão, à frente das mãos e na altura delas, nos quadros dos ticks 8 e 11: em cada
# risco, a distância até ele, a grossura e a meia volta que ele cobre, em graus.
HANDS_UP = 40
GUSTS = {8: ((98, 9, 38), (86, 5, 26)), 11: ((108, 5, 32), (97, 3, 20))}
AHEAD = {"down": 90.0, "up": 270.0, "side": 0.0}
ZED = {"w": palette.RAMPS["bone"][-1]}


def _zeds(image, tick):
    """Três Z saem de perto da boca, sobem para o lado e crescem. Cada um leva 60 ticks."""
    for k in range(3):
        u = (tick / 60 + k / 3) % 1.0
        if u > 0.94:
            continue
        side = 4 if u < 0.3 else 6 if u < 0.64 else 8
        rows = ["w" * side, *("." * (side - 2 - i) + "ww" + "." * i for i in range(side - 2)), "w" * side]
        x, y = STAND[0] + 27 + 33 * u + 3 * math.sin(u * 9.4), STAND[1] - 62 - 36 * u
        letter = fx.blank(*ROOM)
        fx.dots(letter, rows, ZED, round(x), round(y))
        image = fx.over(image, fx.outline(letter))
    return image


def _drawn(clip, tick, yaw, side):
    """Um gesto num tick, com o que vai no ar em volta dele."""
    image = render(acts.act(clip, tick, side == "side"), ROOM, STAND, yaw=yaw)
    if clip == "doze":
        return _zeds(image, tick)
    if clip == "shove" and tick in GUSTS:
        ahead, (wide, deep) = AHEAD[side], acts.SLAP.reach
        for far, thick, half in GUSTS[tick]:
            streak = ((far, far, thick, 6, 6 + 2 * half),)
            gust = fx.slash(ROOM, (STAND[0], STAND[1] - HANDS_UP), (0, 0), ahead + half + 6, True, streak, reach=wide, ramp="bone", flat=deep / wide)
            image = fx.over(gust, image)
    return image


def _play(sheet, clip, count, ticks, lead=0, pace=1, loop=False, sides=SIDES):
    """Põe um gesto na folha, com os lead primeiros quadros de pace ticks cada um."""
    names = {yaw: side for side, yaw in sheet.yaws.items()}

    def at(first, steps, each):
        return lambda t, yaw: _drawn(clip, first + round(t * steps) * each, yaw, names[yaw])

    sheet.turn(clip, at(lead * pace, count if loop else count - 1, ticks), count, ticks, loop, sides)
    return sheet.close(clip, at(0, lead - 1, pace), lead, pace, sides, ahead=True) if lead else sheet


def _gorilla():
    """O que ele faz para um lado tem as três vistas. O resto é sempre de frente."""
    sheet = Sheet("gorilla", ROOM, STAND, side=78.0, trim=True)
    _play(sheet, "idle", 8, 6, loop=True)
    for clip, pace in SIDED.items():
        _play(sheet, clip, *pace)
    for clip, pace in FACING.items():
        _play(sheet, clip, *pace, sides=FRONT)
    _play(sheet, "doze", 20, 3, loop=True, sides=FRONT)
    snap.add(sheet, lambda clip, t, _yaw: acts.act(clip, t), acts.SLAP, PALMS, still="idle", sides=FRONT)
    # Espera sentado, e o levantar acaba com a mão da primeira batida no alto.
    _play(sheet, "rest", 4, 10, loop=True, sides=FRONT)
    return sheet.close("rest", lambda t, _yaw: acts.act("wake", round(t * 7) * 3), 8, 3, FRONT)


def _tumbling(t):
    """A pedra no ar, que gira para a frente."""
    m = Model()
    chunk(m, turn=(360 * t, 18, 10))
    return render(m, SIZE, FOOT, pitch=0.0)


def _burst(t):
    """A pedra estoura em cacos, e a poeira do piso corre em roda até a borda das três casas."""
    balls, bites = fx.lobes(t, (FOOT[0], FOOT[1] + 3), 13, 12, 14, (20, 52), (9.0, 17.0), 8, slow=0.62, flat=0.76, shut=0.10)
    mask, light, _thick = fx.cloud(*SIZE, balls, 12, bites=bites, frayed=0.10)
    dust = fx.paint(mask, 0.36 + 0.64 * light, "moss_slab", palette.RAMPS["moss_slab"][1])
    return fx.over(dust, render(crumbled(t), SIZE, FOOT))


def items():
    return [
        _gorilla(),
        Sheet("gorilla_rock", SIZE, FOOT, trim=True, loose=True).run("fly", _tumbling, 8, 3).run("burst", _burst, 10, 3, loop=False),
        Sheet("gorilla_rock_aim", (144, 144), (72, 72), loose=True).run("aim", lambda t: fx.square_aim(144, t, "#f27057", "#9e2439", corner=12), 16, 3, loop=False),
        *(Still(name, lambda kind=kind: perch.perch(THEMES["moss"], kind)) for kind, name in enumerate(("perch", "perch_b"))),
    ]
