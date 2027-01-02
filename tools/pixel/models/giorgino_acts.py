"""O Giorgino em ação: pulo, pouso, pancada, desmaio, empurrão e o uso de cada item.
Cada pose diz onde ficam os pés, as patas, a lâmina, o tronco e a cabeça."""

import math

from ..tween import between
from .common import footfall, inside, moment
from .giorgino import COLLAR, FUR, GAZE, HURT, OPEN, PALM_AT, PAW, SHUT, _figure, _goo, aim, arm, bent_leg, body, head, idle, open_paw, sword


def _table(t, table):
    """O valor de cada linha da tabela em t. A linha traz um número ou um ponto por
    momento, a intervalos iguais."""
    now = {}
    for name, values in table.items():
        moving = isinstance(values[0], tuple)
        now[name] = [moment(t, *axis) for axis in zip(*values)] if moving else moment(t, *values)
    return now


def _pose(feet, paws, blade, trunk, neck, turn=(0, 0, 0), hip=14.5, toe=0.0, out=0.25, pole=(0, -0.6, -0.8), tilt=0.0, slide=0.0, goo=False, **face):
    """feet e paws são os pontos dos pés no chão e das patas no tronco, da direita dele
    para a esquerda, blade, para onde a lâmina aponta, ou None sem a espada na pata,
    trunk, o que vai para o tronco, neck e turn, o lugar e o giro da cabeça, e tilt e
    slide, quanto o corpo todo tomba e escorrega de lado."""
    m = _figure()
    if tilt:
        m.push((slide, 0, 0), (0, 0, tilt))
    for side, foot in zip((-1, 1), feet):
        bent_leg(m, side, foot, hip, toe, trunk.get("back", 0.0), out)
    body(m, **trunk)
    hand = arm(m, -1, paws[0], pole)
    if blade:
        sword(m, hand, blade)
    arm(m, 1, paws[1], pole)
    m.push(neck, turn)
    head(m, (0, 0, 0), **face)
    if goo:
        _goo(m)
    for _ in range(3 if tilt else 2):
        m.pop()
    return m


JUMP = {
    "right": [(-4.6, 1.4, -4.6), (-5.0, 2.8, -1.6), (-5.8, 5.0, 2.6), (-5.8, 5.4, 3.4), (-5.4, 3.4, 4.0), (-5.0, 2.2, 3.4)],
    "left": [(4.6, 1.8, -7.4), (5.0, 3.4, -4.8), (5.8, 5.0, -3.0), (5.8, 5.2, -1.4), (5.4, 3.2, 0.6), (5.0, 2.2, 2.2)],
    "toe": [2.2, 1.8, 0.8, 0.6, 0.8, 0.2],
    "lean": [9.0, 7.0, 5.0, 3.0, -1.0, -4.0],
    "bob": [1.8, 1.4, 1.0, 1.0, 0.8, 0.4],
    "squash": [1.12, 1.08, 1.05, 1.03, 1.05, 1.07],
    "curl": [0.5, 0.35, -0.4, -1.0, -1.7, -1.9],
    "sword_paw": [(-11.0, 3.6, -3.4), (-13.0, 9.0, 0.6), (-14.6, 14.0, 3.0), (-14.6, 16.0, 3.0), (-13.8, 20.6, 1.6), (-13.8, 19.4, 2.2)],
    "free_paw": [(11.0, 4.4, -4.0), (13.0, 10.0, 0.0), (14.6, 15.0, 2.0), (14.6, 17.0, 2.4), (13.8, 21.4, 1.2), (13.8, 20.0, 2.0)],
    "blade": [(-0.62, -0.62, -0.46), (-0.80, -0.16, 0.40), (-0.80, 0.34, 0.42), (-0.80, 0.42, 0.42), (-0.66, 0.70, 0.26), (-0.66, 0.70, 0.30)],
    "nod": [-13.0, -10.0, -6.0, -2.0, 5.0, 9.0],
    "ear_lift": [-0.5, -0.35, 0.5, 0.95, 1.25, 1.3],
    "swept": [0.75, 0.6, 0.15, 0.0, -0.1, -0.15],
    "mouth": [0.0, 0.2, 0.6, 0.6, 0.9, 1.1],
}
# De lado, a espada erguida na queda passaria na frente dos olhos: ali ela vai à frente.
JUMP_SIDE = JUMP | {
    "sword_paw": [(-11.0, 3.6, -3.4), (-13.0, 9.0, 0.6), (-14.6, 14.0, 3.0), (-14.6, 15.0, 4.0), (-13.8, 16.6, 4.6), (-13.8, 15.4, 4.6)],
    "blade": [(-0.62, -0.62, -0.46), (-0.80, -0.16, 0.40), (-0.80, 0.24, 0.42), (-0.70, 0.10, 0.62), (-0.60, 0.00, 0.80), (-0.60, -0.10, 0.80)],
}


def jump(t, yaw=0.0, goo=False):
    """No ar. t vai do impulso (0) ao instante de tocar o chão (1), com o alto do pulo no
    meio. As patas, o rabo e as orelhas ficam sempre para trás do movimento."""
    k = _table(t, JUMP_SIDE if yaw == 90.0 else JUMP)
    trunk = {name: k[name] for name in ("lean", "bob", "squash", "curl")}
    face = {name: k[name] for name in ("ear_lift", "swept", "mouth")}
    neck = (0, 27.2 + k["bob"], 1.4 + k["lean"] * 0.12)
    return _pose((k["right"], k["left"]), (k["sword_paw"], k["free_paw"]), k["blade"], trunk, neck, (k["nod"], 0, 0), 15.0, k["toe"], pole=(0.2, -1, 0), goo=goo, **face)


def land(t, _yaw=0.0, goo=False):
    """Toca o chão: os joelhos dobram, as orelhas batem e ele se ergue."""
    c = moment(t, 1.0, 0.62, 0.22)
    trunk = {"lean": 9.0 * c, "bob": -5.0 * c, "squash": 1.0 - 0.13 * c, "curl": 0.8 * c}
    paws = ((-13.0, 4.6 - c * 1.4, 3.4), (12.8, 4.6 - c * 1.4, 2.6))
    face = {"eyes": SHUT if c == 1.0 else OPEN, "ear_lift": -0.7 * c, "flop": 0.9 * c, "swept": 0.35 * c}
    return _pose(((-5.4, 2.6, 0.6), (5.4, 2.6, -0.4)), paws, (-0.74, -0.26 + c * 0.2, 0.62), trunk, (0, 27.4 - 6.6 * c, 1.2 + 2.0 * c), (7.0 * c, 0, 0), 14.5 - 5.0 * c, out=0.25 + c * 0.6, goo=goo, **face)


BLOW = {
    "right": [(-5.0, 4.4, 6.4), (-5.4, 3.6, 1.6), (-6.0, 2.6, -2.4)],
    "left": [(5.0, 5.6, 8.0), (5.2, 4.4, 4.4), (5.6, 2.8, 3.4)],
    "toe": [-0.8, -0.2, 0.0],
    "hip": [14.6, 14.6, 13.2],
    "lean": [15.0, -15.0, -8.0],
    "bob": [0.2, 0.6, -1.4],
    "back": [-3.4, -1.6, -0.6],
    "sword_paw": [(-11.4, 14.6, 10.4), (-13.8, 15.6, 5.0), (-14.8, 12.0, 1.0)],
    "free_paw": [(11.4, 15.6, 10.4), (13.8, 16.6, 5.0), (14.8, 13.0, 0.0)],
    "blade": [(-0.62, 0.42, 0.66), (-0.70, 0.60, 0.30), (-0.86, 0.36, 0.20)],
    "neck": [(0, 27.2, -1.0), (0, 27.6, -5.6), (0, 25.6, -2.2)],
    "turn": [(10.0, 0, -3.0), (-14.0, 0, 6.0), (-5.0, 0, 3.0)],
    "ear_lift": [0.2, 0.9, 0.5],
    "flop": [0.6, -0.6, -0.2],
}


def hurt(t=0.0, _yaw=0.0, goo=False):
    """Levando a pancada: o corpo dobra em volta dela, é jogado para trás e procura o
    chão com os pés, de olhos apertados."""
    k = _table(t, BLOW)
    trunk = {"lean": k["lean"], "bob": k["bob"], "back": k["back"], "curl": -0.8}
    return _pose((k["right"], k["left"]), (k["sword_paw"], k["free_paw"]), k["blade"], trunk, k["neck"], k["turn"], k["hip"], k["toe"], pole=(0.2, -1, 0), goo=goo, eyes=HURT, mouth=1.4, ear_lift=k["ear_lift"], flop=k["flop"])


FAINT = {
    "right": [(-5.0, 2.6, 1.4), (-5.4, 2.6, -1.0), (-5.0, 2.4, -7.0), (-5.0, 3.4, -5.0), (-5.6, 4.4, -1.0)],
    "left": [(5.4, 2.6, -2.4), (5.6, 2.6, 1.6), (5.4, 2.4, -5.0), (5.4, 4.4, -2.0), (4.0, 3.4, 2.0)],
    "hip": [13.6, 11.4, 8.0, 8.6, 11.0],
    "lean": [-12.0, 9.0, 13.0, 6.0, 1.0],
    "bob": [-0.9, -3.1, -6.6, -6.0, -3.4],
    "sword_paw": [(-13.0, 9.0, 3.0), (-10.4, 1.4, 5.0), (-9.6, 0.4, 5.0), (-11.0, 4.0, 4.0), (-9.0, 6.0, 7.0)],
    "free_paw": [(13.4, 10.0, 2.0), (10.2, 1.2, 5.4), (9.4, 0.2, 5.0), (12.0, 8.0, 3.0), (9.0, 7.0, 8.0)],
    "blade": [(-0.86, 0.10, 0.46), (-0.72, -0.56, 0.42), (-0.90, -0.20, 0.42), (-0.90, 0.10, 0.42), (-0.90, 0.10, 0.42)],
    "neck": [(0, 26.3, -0.8), (0, 24.1, 3.8), (0, 20.6, 5.4), (0, 21.2, 3.2), (0, 23.6, 1.6)],
    "turn": [(-10.0, 0, 5.0), (15.0, 0, -7.0), (22.0, 0, 8.0), (10.0, 0, -4.0), (6.0, 0, -52.0)],
    "ear_lift": [0.5, -0.5, -0.8, 0.6, 1.0],
    "tilt": [0.0, 0.0, 4.0, 40.0, 76.0],
    "slide": [0.0, 0.0, 0.0, 1.0, 4.0],
}
# Os instantes do desmaio em que a espada sai da pata, em que ela para no chão e em que
# o corpo bate nele.
DROPS, LIES, LANDS = 0.28, 0.5, 0.84


def faint(t, _yaw=0.0, goo=False):
    """Sem vida: cambaleia, cai de joelhos e larga a espada, tomba de lado e bate no
    chão. Depois dela vem fallen."""
    if t > LANDS:
        return fallen(goo=goo, rise=moment((t - LANDS) / (1.0 - LANDS), 3.0, 0.8))
    k = _table(t / LANDS, FAINT)
    held = t < DROPS
    face = {"eyes": HURT if held else SHUT, "mouth": 1.0 if held else 0.0, "ear_lift": k["ear_lift"], "flop": 0.6}
    trunk = {"lean": k["lean"], "bob": k["bob"], "squash": 0.98}
    m = _pose((k["right"], k["left"]), (k["sword_paw"], k["free_paw"]), k["blade"] if held else None, trunk, k["neck"], k["turn"], k["hip"], out=0.5, tilt=k["tilt"], slide=k["slide"], goo=goo, **face)
    if not held:
        _dropped(m, (t - DROPS) / (LIES - DROPS))
    return m


def _dropped(m, t=1.0):
    """A espada que ele larga: de t em 0, na pata, a 1, no chão, na frente dele. No
    caminho ela gira pela frente, com a ponta para a câmera."""
    at = [moment(t, *axis) for axis in zip((-11.0, 5.0, 9.0), (-1.0, 6.0, 13.0), (5.0, 6.0, 15.0), (10.0, 4.0, 16.4), (12.0, 1.6, 17.0))]
    toward = [moment(t, *axis) for axis in zip((-0.72, -0.56, 0.42), (-0.05, 0.55, 0.83), (0.50, 0.50, 0.70), (0.86, 0.26, 0.44), (0.94, 0.0, 0.30))]
    sword(m, at, toward)


def fallen(_t=0.0, _yaw=0.0, goo=False, rise=0.0):
    """Caído de lado, de olhos fechados. rise é quanto ele ainda quica."""
    m = _figure()
    m.push((-4.0, 6.0 + rise, 0), (0, 0, 90 - rise * 4))
    m.ball((0, -6.0, 0), (6.6, 8.0, 6.2), FUR)
    m.ball((0, 3.0, 0), (6.2, 9.0, 5.6), FUR, blend=5)
    m.limb((0, 8.0, 0), (0, 12.0, 0.6), 5.0, 5.0, FUR, blend=3)
    m.ring((0, 6.6, 0.4), 6.6, 1.6, COLLAR)
    for z, x in ((4.0, -3.0), (-3.0, -4.6)):
        m.limb((x * 0.5, -10.0, z), (x - 1.0 + rise, -18.0, z + 2.0), 4.0, 3.0, FUR, blend=2)
        m.ball((x - 1.4 + rise, -21.0, z + 3.0), (3.4, 3.0, 3.4), PAW, blend=1)
    m.limb((-3.0, 6.0, 5.0), (-3.4, -1.0, 12.0), 3.0, 2.8, FUR, blend=2)
    m.ball((-3.4, -2.6, 13.0), 3.0, PAW)
    m.push((1.6, 21.0, 2.0), (0, 0, -74))
    head(m, (0, 0, 0), rot=(6, 0, -8), eyes=SHUT, flop=0.6 - rise * 0.5)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    _dropped(m)
    return m


# Onde as patas ficam na face do bloco, da direita dele para a esquerda.
HOLD = ((-5.6, 15.8, 13.0), (5.6, 15.8, 13.0))


def push(t, yaw=0.0, goo=False):
    """Empurra um bloco: as duas patas firmes na face dele, e atrás delas o corpo deitado, que
    cai em cada pé que pisa e sobe quando ele cava. A cabeça e a orelha chegam depois. De lado,
    o rosto vira para a câmera, senão o focinho esconde as patas."""
    turn = t * math.tau
    heave, late, sway = math.cos(turn * 2 - 0.5), math.cos(turn * 2 - 1.5), math.sin(turn + 0.5)
    feet = [(side * 4.9, 2.6 + height, -7.4 + ahead) for side, (ahead, height) in ((-1, footfall(t, 5.4, 3.0)), (1, footfall(t + 0.5, 5.4, 3.0)))]
    trunk = {"lean": 20.0 + heave * 2.0, "bob": -1.0 + heave * 0.8, "tail": sway * 0.8, "back": -2.4 + heave * 0.4}
    paws = [inside(paw, (0, 13.5 + trunk["bob"], trunk["back"]), (trunk["lean"], 0, 0)) for paw in HOLD]
    nod = (9.0 - late * 3.0, *((-40.0, sway * 1.2) if yaw == 90.0 else (0.0, sway * 2.4)))
    face = {"eyes": HURT, "ear_lift": -0.2 - late * 0.3, "flop": 0.3 + late * 0.4, "swept": 0.35, "bend": 1.0 - late}
    return _pose(feet, paws, None, trunk, (0, 25.4 + late * 0.6, 1.6), nod, 13.4 + heave * 0.8, pole=(0.5, -1, 0), goo=goo, **face)


# O uso de cada item começa no instante em que ele sai, e a passagem para a pose de
# parado é a volta.


def throw(_t=0.0, _yaw=0.0, goo=False):
    """Acaba de lançar com a pata livre: o braço esticado e o corpo atrás dele."""
    trunk = {"lean": 9.0, "twist": -28.0, "bob": -0.9, "tail": -1.2, "curl": -0.6, "back": 1.4}
    paws = ((-13.0, 8.0, -5.0), (2.4, 7.0, 14.6))
    return _pose(((-5.0, 2.6, 5.0), (5.2, 2.8, -6.6)), paws, (-0.74, -0.34, -0.56), trunk, (0, 27.2, 1.6), (-7.0, 5.0, 0), 13.6, goo=goo, mouth=0.7, ear_lift=0.2, flop=-0.5, swept=0.45)


# O lançar da chama em cada quadro: o disparo, o recuo, em que o braço cede, a palma sobe e as
# orelhas chegam depois, e a volta. O recuo da palma é em pixels, para trás e para cima.
KICK = (0.0, 1.0, 0.45)


def cast(t=0.0, yaw=0.0, goo=False, shut=False):
    """Lança a chama como quem lança um feitiço: um passo à frente, a pata livre estendida, de
    palma aberta, e a espada recolhida para trás. A boca fica fechada. Com shut, a pata já se
    fechou."""
    kick = KICK[round(t * (len(KICK) - 1))]
    (nod, turn), away = GAZE[yaw]
    lean, twist, bob, back = (8.0 if yaw == 90.0 else 12.0) - kick * 5.5, -20.0 if yaw == 180.0 else -40.0, -1.0, 0.4
    x, y, z = PALM_AT[yaw]
    m = _figure()
    for side, foot in zip((-1, 1), ((-5.2, 2.8, -6.4), (5.2, 2.6, 5.6))):
        bent_leg(m, side, foot, 13.6, 0.0, back)
    body(m, lean, twist, bob, tail=-1.0, curl=-0.8, back=back)
    sword(m, arm(m, -1, (-12.6, 6.4 - kick, -4.6 + kick)), (-0.70, -0.40, -0.60))
    paw = arm(m, 1, aim((x + kick * 0.6, y + kick * 3.0, z - kick * 2.8), lean, twist, bob, back), (0, -1.0, 0))
    if not shut:
        open_paw(m, paw, yaw)
    m.push((0, 27.0, 1.6 + away), (nod - kick * 3.0, turn - twist, 0))
    head(m, (0, 0, 0), ear_lift=-0.05 - kick * 0.1, flop=-0.4, swept=0.45 + kick * 0.3)
    if goo:
        _goo(m)
    m.pop()
    m.pop()
    return m


def calm(t, yaw=0.0, goo=False):
    """A volta de quem lançou a chama: a pata se fecha e desce."""
    return between(cast(1.0, yaw, goo, shut=True), idle(0.0, yaw, goo=goo), 0.4 + 0.35 * t)


def place(_t=0.0, _yaw=0.0, goo=False):
    """Põe a bomba no chão: agachado, com as duas patas nela."""
    trunk = {"lean": 27.0, "bob": -4.2, "squash": 0.93, "curl": -1.2}
    paws = ((-5.4, 0.6, 13.0), (5.4, 0.6, 13.0))
    return _pose(((-6.2, 2.6, -1.0), (6.2, 2.6, -1.0)), paws, (-0.86, 0.10, 0.50), trunk, (0, 21.6, 8.0), (13.0, 0, 0), 10.4, out=0.8, pole=(0.6, -0.4, -0.4), goo=goo, ear_lift=0.2, flop=0.3, swept=-0.1)
