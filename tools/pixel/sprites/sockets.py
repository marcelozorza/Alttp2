"""O que se aciona nas paredes das salas dos chefes, de frente e na parede do oeste: o encaixe do
frisbee, da pantera, e a manivela da guia, da toupeira."""

import math
from functools import partial

import numpy as np

from .. import palette, sdf
from ..models.crank import DOWN, UP, crank
from ..models.socket import HOLE, socket
from ..sheet import Sheet

# O quadro, antes do corte, e a origem dele, que é o meio das duas casas de parede. O buraco
# fica no meio da face, que começa depois da moldura do alto.
SIZE, FOOT = (120, 120), (60, 60)
DROP = 6
# De onde se vê cada um: por cima, para aparecer o fundo do tubo, ou pelo lado da sala.
VIEWS = {"front": {"pitch": 0.30}, "side": {"yaw": -18.0, "pitch": 0.0}}
# A respiração da luz de quem espera o frisbee.
BREATH = 8
# O disco entra: quanto está para fora, quanto treme, quanto ainda está deitado e quanto os
# dentes se fecharam. Eles o prendem no último quadro, no sexto tick, a hora do som da trava.
CATCH = ((13.0, 0.0, 44.0, 0.0), (4.0, 0.0, 14.0, 0.0), (0.0, 1.4, 0.0, 0.45), (0.0, -0.9, 0.0, 1.0))
# E se solta: ele bate de um lado e do outro, cada vez mais para fora, e os dentes cedem.
RATTLE = ((0.0, 1.4, 0.0, 1.0), (1.0, 0.0, 5.0, 0.86), (0.0, -1.4, 0.0, 1.0), (1.6, 0.0, -5.0, 0.80))
# O vão entre as duas folhas da porta, enquanto ela fecha.
GAPS = (13.0, 7.0, 2.0)
# O braço da manivela, puxado: ele cede devagar, despenca, passa do ponto e volta. E, sozinho,
# de novo para cima.
PULLED = (12.0, -4.0, -30.0, -58.0, -70.0, DOWN)
RAISED = (-50.0, -22.0, 6.0, 20.0)


def _on_wall(view, model, *args, **more):
    aside = view == "side"
    foot = (FOOT[0] + DROP, FOOT[1]) if aside else (FOOT[0], FOOT[1] + DROP)
    return sdf.render(model(*args, aside=aside, **more), SIZE, foot, **VIEWS[view])


def _seen(view, state, **more):
    return _on_wall(view, socket, state, **more)


def _held(view, step, lit=1.0):
    return _seen(view, "held", disc=step[:3], bite=step[3], lit=lit)


def _sliding(view, gap):
    """A porta no meio do caminho: as duas folhas, com um vão de meia largura gap entre elas."""
    image, shut = _seen(view, "open", lit=0.0), _seen(view, "shut")
    y, x = np.mgrid[: SIZE[1], : SIZE[0]] + 0.5
    along, across = x - FOOT[0], y - FOOT[1] - DROP
    if view == "side":
        along, across = y - FOOT[1], x - FOOT[0] - DROP
    door = (np.hypot(along, across) < HOLE - 1.0) & (np.abs(across) > gap)
    image[door] = shut[door]
    image[door & (np.abs(across) < gap + 1.0), :3] = palette.rgb(palette.INK)
    return image


def _winch():
    """A manivela: à espera, com a luz do eixo que respira, puxada e travada."""
    sheet = Sheet("wall_crank", SIZE, FOOT, trim=True)
    for view in VIEWS:
        seen = partial(_on_wall, view, crank)
        sheet.run(f"{view}_ready", lambda t, seen=seen: seen(UP, lit=0.5 - 0.3 * math.cos(t * math.tau)), BREATH, 7)
        sheet.born(f"{view}_ready", [partial(seen, angle, lit=0.2) for angle in RAISED])
        sheet.clip(f"{view}_turn", [partial(seen, angle, lit=1.0) for angle in PULLED], 3, loop=False)
        sheet.clip(f"{view}_spent", [partial(seen, DOWN, lit=0.0, locked=True)])
        sheet.born(f"{view}_spent", [partial(seen, DOWN, lit=lit) for lit in (0.4, 0.8, 0.1)])
    return sheet


def items():
    sheet = Sheet("disc_socket", SIZE, FOOT, trim=True)
    for view in VIEWS:
        sheet.run(f"{view}_open", lambda t, view=view: _seen(view, "open", lit=0.5 - 0.16 * math.cos(t * math.tau)), BREATH, 7)
        sheet.born(f"{view}_open", [partial(_sliding, view, gap) for gap in reversed(GAPS)])
        sheet.clip(f"{view}_held", [partial(_held, view, (0.0, 0.0, 0.0, 1.0))])
        sheet.born(f"{view}_held", [partial(_held, view, step) for step in CATCH], 2)
        # Bate em dois tempos, com a luz falhando.
        sheet.clip(f"{view}_loose", [partial(_held, view, step, 1.0 - 0.6 * (i % 2)) for i, step in enumerate(RATTLE)], 3)
        sheet.clip(f"{view}_shut", [partial(_seen, view, "shut")])
        sheet.born(f"{view}_shut", [partial(_sliding, view, gap) for gap in GAPS])
    return [sheet, _winch()]
