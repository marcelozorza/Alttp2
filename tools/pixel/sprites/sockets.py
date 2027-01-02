"""O que se aciona nas paredes das salas dos chefes: a vitrola do frisbee, da pantera, e a
manivela da guia, da toupeira, cada uma de frente e nas paredes do oeste e do leste."""

import math
from functools import partial

import numpy as np

from .. import palette, sdf
from ..models.crank import DOWN, UP, catch_at, crank
from ..models.phonograph import horn_mouth, phonograph
from ..sheet import Sheet

# O quadro, antes do corte, e a origem dele, que é o meio das duas casas de parede. O prato
# fica no meio da face, que começa depois da moldura do alto.
SIZE, FOOT = (120, 120), (60, 60)
DROP = 6
SIDE_OUT, SIDE_DROP = 6, 9
# A vitrola tem mais folga em cima, para as notas que sobem da corneta.
TALL, TALL_FOOT = (120, 150), (60, 90)
# A manivela se vê com a câmera do jogo, um pouco por cima, nas três paredes. Nas dos lados a
# roda sai da parede num suporte (models/crank.py), com a chapa na beira da pedra, e a do leste é
# a do oeste espelhada e desenhada de novo, como a vitrola. WINCH_OUT é quanto o eixo fica para
# dentro da sala, e WINCH_DROP, quanto abaixo do meio das duas casas.
WINCH_LOOK = {"pitch": 0.30}
WINCHES = {"front": 0, "west": 1, "east": -1}
WINCH_OUT, WINCH_DROP = 18, 4
# A vitrola se vê sempre com a câmera do jogo, um pouco por cima, e se deita TILT graus para
# ela, para o prato se ver de cima igual nas três paredes. Nas dos lados ela fica em pé, de
# costas para a parede e virada para a sala, SIDE_TURN graus, como as luminárias. A do leste é
# a do oeste espelhada, com o braço e a corneta atrás, e desenhada de novo, para a luz vir do
# mesmo lado nas três.
LOOK = {"pitch": 0.30}
TILT = 30.0
SIDE_TURN = 90.0
PHONOGRAPHS = {"front": (0.0, 1), "west": (SIDE_TURN, 1), "east": (-SIDE_TURN, -1)}
# Nas paredes dos lados a corneta se vira para a sala, e a tampa levantada se encosta na
# parede, para não tapar o prato.
SIDE_HORN, SIDE_LID = -70.0, 100.0
# Onde fica o meio do prato, a partir do meio das duas casas de parede: na do fundo, logo
# abaixo dele, e nas dos lados, um pouco para dentro da sala, com as costas do móvel na
# parede.
PLATTER_AT = {"front": (0, DROP), "west": (SIDE_OUT, SIDE_DROP), "east": (-SIDE_OUT, SIDE_DROP)}
# A respiração da luz de quem espera o frisbee.
BREATH = 8
# O frisbee girando no prato: quadros por volta, 78 rotações por minuto, como as vitrolas de
# corneta (uma volta a cada 48 ticks).
SPIN = 16
# O disco cai no prato: a altura acima dele, quanto pende, quanto já girou e quanto o braço
# desceu. O braço o alcança no último quadro, no sexto tick, a hora do som da trava.
CATCH = ((15.0, 0.0, 0.0, 0.0), (5.0, 1.2, 8.0, 0.0), (0.0, -0.8, 16.0, 0.45), (0.0, 0.0, 22.5, 1.0))
# E se solta: ele pula no prato, de um lado e do outro, cada vez mais alto, e o braço salta.
RATTLE = ((0.0, 1.4, 0.0, 1.0), (2.0, 0.0, 30.0, 0.80), (0.0, -1.4, 60.0, 1.0), (3.2, 0.0, 90.0, 0.70))
# A tampa no meio do caminho, subindo, na parede do fundo e nas dos lados.
LIDS = {"front": (18.0, 38.0, 56.0), "side": (25.0, 52.0, 78.0)}
# As notinhas que saem da corneta enquanto o disco gira: o desenho, quanto sobem numa volta e
# para que lado balançam.
NOTES = (
    (".XX.", ".X.X", ".X..", "XX..", "XX.."),
    (".XXXX", ".X..X", ".X..X", "XX.XX", "XX.XX"),
)
RISE, SWAY = 15.0, 2.0
NOTE = palette.rgb("#f5edcf")
# O braço da manivela, puxado: ele cede devagar, despenca, passa do ponto e volta. E, sozinho,
# de novo para cima.
PULLED = (12.0, -4.0, -30.0, -58.0, -70.0, DOWN)
RAISED = (-50.0, -22.0, 6.0, 20.0)


def _hub(view):
    """O pixel do eixo da manivela."""
    side = WINCHES[view]
    return (FOOT[0] + side * WINCH_OUT, FOOT[1] + (WINCH_DROP if side else DROP))


def _on_wall(view, *args, **more):
    return sdf.render(crank(*args, side=WINCHES[view], **more), SIZE, _hub(view), **WINCH_LOOK)


def grips(view):
    """Onde a argola da guia prende no gancho, em pixels do mundo a partir do meio das duas casas:
    à espera e em cada quadro da volta. É o que mechanics/wall_crank.gd guarda."""
    hub = np.array(_hub(view)) - FOOT
    points = [catch_at(angle, WINCHES[view]) for angle in (UP, *PULLED)]
    return [tuple(int(v) for v in np.round((sdf.project(p, hub, 0.0, WINCH_LOOK["pitch"])) / 1.5)) for p in points]


def _seen(view, state, **more):
    turn, hand = PHONOGRAPHS[view]
    if view != "front":
        more = dict(horn=SIDE_HORN, raised=SIDE_LID) | more
    model = phonograph(state, turn=turn, hand=hand, tilt=TILT, **more)
    return sdf.render(model, TALL, _platter_at(view), **LOOK)


def _platter_at(view):
    """O pixel do meio do prato."""
    dx, dy = PLATTER_AT[view]
    return (TALL_FOOT[0] + dx, TALL_FOOT[1] + dy)


def _held(view, step, lit=1.0, t=None):
    """O disco no prato. Com t, ele gira e a corneta solta as notas."""
    high, sway, spin, arm = step
    if t is not None:
        spin += t * 360.0
    image = _seen(view, "held", disc=(high, sway, spin), arm=arm, lit=lit)
    if t is not None:
        _notes(image, view, t)
    return image


def _mouth(view):
    """O pixel da boca da corneta."""
    turn, hand = PHONOGRAPHS[view]
    place = sdf.rotation(TILT, 0, 0) @ sdf.rotation(0, turn, 0) @ np.diag([float(hand), 1.0, 1.0])
    swing = 0.0 if view == "front" else SIDE_HORN
    return sdf.project(place @ np.array(horn_mouth(swing)), _platter_at(view), 0.0, LOOK["pitch"])


def _notes(image, view, t):
    """Duas notas, uma atrás da outra, que sobem da corneta e somem. Têm contorno de tinta, para
    se lerem por cima dos tijolos."""
    x0, y0 = _mouth(view)
    for i, rows in enumerate(NOTES):
        phase = (t + i / len(NOTES)) % 1.0
        if not 0.08 < phase < 0.92:
            continue
        mask = np.array([[c == "X" for c in row] for row in rows])
        h, w = mask.shape
        left = int(round(x0 + 3.0 + SWAY * math.sin(phase * math.tau) - w / 2))
        top = int(round(y0 - 6.0 - RISE * phase - h))
        ring = np.zeros((h + 2, w + 2), bool)
        for dy, dx in ((0, 1), (1, 0), (1, 2), (2, 1)):
            ring[dy : dy + h, dx : dx + w] |= mask
        for grid, color in ((ring, palette.rgb(palette.INK)), (mask, NOTE)):
            off = 1 if grid is mask else 0
            ys, xs = np.nonzero(grid)
            ys, xs = ys + top - 1 + off, xs + left - 1 + off
            keep = (ys >= 0) & (ys < image.shape[0]) & (xs >= 0) & (xs < image.shape[1])
            image[ys[keep], xs[keep], :3] = color
            image[ys[keep], xs[keep], 3] = 255


def _lifting(view, angle):
    """A tampa no meio do caminho, sem luz e sem trava."""
    return _seen(view, "open", lit=0.0, lid=angle)


def _winch():
    """A manivela: à espera, com a luz do eixo que respira, puxada e travada."""
    sheet = Sheet("wall_crank", SIZE, FOOT, trim=True)
    for view in WINCHES:
        seen = partial(_on_wall, view)
        sheet.run(f"{view}_ready", lambda t, seen=seen: seen(UP, lit=0.5 - 0.3 * math.cos(t * math.tau)), BREATH, 7)
        sheet.born(f"{view}_ready", [partial(seen, angle, lit=0.2) for angle in RAISED])
        sheet.clip(f"{view}_turn", [partial(seen, angle, lit=1.0) for angle in PULLED], 3, loop=False)
        sheet.clip(f"{view}_spent", [partial(seen, DOWN, lit=0.0, locked=True)])
        sheet.born(f"{view}_spent", [partial(seen, DOWN, lit=lit) for lit in (0.4, 0.8, 0.1)])
    return sheet


def items():
    sheet = Sheet("disc_socket", TALL, TALL_FOOT, trim=True)
    for view in PHONOGRAPHS:
        sheet.run(f"{view}_open", lambda t, view=view: _seen(view, "open", lit=0.5 - 0.16 * math.cos(t * math.tau)), BREATH, 7)
        lids = LIDS["front" if view == "front" else "side"]
        sheet.born(f"{view}_open", [partial(_lifting, view, angle) for angle in lids])
        sheet.run(f"{view}_held", lambda t, view=view: _held(view, CATCH[-1], t=t), SPIN, 3)
        sheet.born(f"{view}_held", [partial(_held, view, step) for step in CATCH], 2)
        # Pula em dois tempos, com a luz falhando.
        sheet.clip(f"{view}_loose", [partial(_held, view, step, 1.0 - 0.6 * (i % 2)) for i, step in enumerate(RATTLE)], 3)
        sheet.clip(f"{view}_shut", [partial(_seen, view, "shut")])
        sheet.born(f"{view}_shut", [partial(_lifting, view, angle) for angle in reversed(lids)])
    return [sheet, _winch()]
