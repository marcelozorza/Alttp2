"""O que o tempo pôs em cima do guardião antigo, o chefe da geleira: a mesma casca do guardião
de gelo (crab.py), mais escura e fosca, com neve no alto, pingentes, um olho debaixo de uma
crosta de gelo e o arpão de quem o caçou, partido e cravado atrás do ombro. Tudo isso é da
casca grossa e some com ela: o corpo nu é o do primeiro guardião, com os dois olhos."""

import math

import numpy as np

from ..sdf import Material, along, rotation
from .common import stripes
from .props import grain

TAU = math.tau


def _matte(value, *_):
    """O gelo velho não brilha: a luz para no quinto tom da rampa azul, e o branco fica para
    a neve."""
    return {}, np.minimum(value, 0.70)


# A casca: a rampa do gelo grosso do mapa, mais escura que a do primeiro guardião.
SHELL = {"ramp": "blue", "shift": -0.19, "gloss": 0.0, "darker": -0.27, "contrast": 0.95, "sheen": _matte}
SNOW = Material("frost", shift=0.0, contrast=1.05)
ICICLE = Material("ice", shift=0.14, contrast=0.9, gloss=0.3)
CRUST = Material("ice_floor", shift=0.08, contrast=0.9)
IRON = Material("iron", shift=0.02, gloss=0.3)
BARB = Material("steel", shift=-0.06, gloss=0.4)
SHAFT = grain("wood", -0.15, 1.0)
SPLINTER = Material("wood", shift=0.20)
ROPE = stripes("tan", scale=2.2, gate=0.2, drop=0.20, shift=0.20)
# A rachadura da crosta e o olho cego que se adivinha embaixo dela.
BLIND = ["..kkk...", ".kkkkkw.", ".kkkkw..", ".kkkwk..", "..kwk.w.", "..w..w.."]
BLIND_COLORS = {"k": "#5283b0", "w": "#e6f5fa"}

# Neve na casca, num gomo só, que escorre mais para um lado: a volta em torno dela, a altura
# e o tamanho de cada gota.
DRIFTS = (
    (-46.0, 57.0, 4.4),
    (-16.0, 49.0, 4.8),
    (10.0, 56.0, 4.2),
    (30.0, 46.0, 4.8),
    (36.0, 39.0, 3.8),
    (76.0, 50.0, 4.8),
    (146.0, 56.0, 4.2),
    (172.0, 47.0, 4.8),
    (180.0, 40.0, 3.8),
    (208.0, 53.0, 4.6),
    (264.0, 54.0, 4.4),
)
# Pingentes da casca, na ponta dos espinhos de baixo: a volta, quanto do espinho e o tamanho.
FRINGE = ((74.0, 0.45, 13.0), (128.0, 0.5, 11.0), (232.0, 0.5, 12.0), (286.0, 0.45, 14.0))
# Onde o arpão entrou, a volta e a altura na casca, e para onde o cabo aponta.
WOUND = (-100.0, 30.0)
LEAN = (-0.27, 0.85, -0.44)
# A barba, por cima da boca: o lado e o comprimento de cada pingente.
BEARD = ((-7.4, 9.0), (-0.6, 11.5), (6.4, 8.0))


def icicle(m, at, size, sway, r=2.8):
    """Um pingente de at para baixo, com a ponta fora do prumo por sway. Ele é do tamanho que
    o chão deixa: na pancada, os de baixo já se foram."""
    at, here = np.array(at, float), m.here()
    height = (here.at + here.turn @ at * here.scale)[1] / here.scale
    size = min(size, height - 1.0)
    if size < 3.0:
        return
    m.limb(at, at + np.array([0, -size, 0]) + np.array(sway, float) * size / 12.0, r * min(1.0, 0.5 + size / 24.0), 0.4, ICICLE)


def snow_cap(m, center, radii, hop):
    """Neve no alto da casca, em gomos que descem entre os espinhos. hop é quanto ela salta
    com o tranco."""
    m.ball(center + np.array([0, radii[1] * 0.76 + hop, 0]), (radii[0] * 0.52, radii[1] * 0.34, radii[2] * 0.52), SNOW)
    for around, rise, r in DRIFTS:
        a, e = math.radians(around), math.radians(rise)
        out = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        m.ball(center + out * (radii - 1.4) + np.array([0, hop * (0.5 + r * 0.06), 0]), (r, r * 0.84, r), SNOW, blend=5)


def harpoon(m):
    """O arpão partido, com a origem onde o ferro entra no gelo e o cabo para y: a haste de
    ferro com as farpas de fora, o encaixe, a corda enrolada e o cabo de madeira que estalou
    de viés. São 44 de comprimento."""
    with m.push((0, 0, 0), (0, 35, 0)):
        m.limb((0, -5.0, 0), (0, 10.0, 0), 1.6, 1.6, IRON)
        for side in (-1, 1):
            m.limb((side * 0.2, 0.0, 0), (side * 6.8, 8.4, 0), 2.4, 0.5, BARB)
        m.limb((0, 9.0, 0), (0, 13.6, 0), 2.0, 3.0, BARB)
        m.limb((0, 13.0, 0), (0, 39.0, 0), 2.4, 2.3, SHAFT)
        # As voltas da corda, uma longe da outra: juntas, pareciam uma mão segurando o cabo.
        for i in range(3):
            m.ring((0, 15.2 + i * 3.4, 0), 2.4, 1.15, ROPE, rot=(0, 0, 14))
        # Lascas de alturas diferentes, para o fim dele não parecer uma ponta feita.
        for x, z, high, r in ((-1.4, 0.3, 44.0, 1.2), (0.3, -0.8, 41.0, 1.3), (1.6, 0.4, 42.4, 0.9)):
            m.limb((x, 38.0, z), (x * 1.2, high, z), r, 0.6, SPLINTER)


def rope(m, at, size, slack):
    """O resto da corda, que cai do arpão numa curva, de ponta desfiada. A ponta balança mais."""
    slack = np.array([slack[0], 0.0, slack[1]])
    points = [at + np.array([-math.sin(k * 2.6) * 4.2, -size * k, k * 3.0]) + slack * k * k for k in np.linspace(0.0, 1.0, 6)]
    for a, b in zip(points, points[1:]):
        m.limb(a, b, 1.25, 1.25, ROPE)
    for x, z in ((-1.8, 0.4), (1.8, -0.4)):
        m.limb(points[-1], points[-1] + np.array([x, -3.4, z]) + slack * 0.2, 0.9, 0.3, ROPE)


def crust(m, eye):
    """Crosta de gelo leitosa por cima de um olho, embaixo da pálpebra, que nunca mais abriu."""
    m.ball(eye + np.array([0.0, -1.2, 1.6]), (6.6, 5.6, 5.4), CRUST)
    m.ball(eye + np.array([4.6, -2.6, 0.2]), (3.8, 3.6, 4.0), CRUST, blend=2)
    m.ball(eye + np.array([-3.4, -4.6, 2.0]), (3.8, 3.2, 3.8), CRUST, blend=2)
    m.stamp(eye + np.array([0.2, -0.4, 6.6]), BLIND, BLIND_COLORS, (0.1, 0.1, 1), depth=9)


def dress(m, dome, lag, hop, lean):
    """A casca vestida: neve, pingentes, barba, e o arpão com a corda. lean é quanto o arpão
    pende para o meio da casca, em graus."""
    center, radii = dome
    snow_cap(m, center, radii, hop)
    for around, along_it, length in FRINGE:
        a = math.radians(around)
        root = np.array([math.sin(a) * (radii[0] + 11.0 * along_it), center[1] - 4.0, center[2] + math.cos(a) * (radii[2] + 11.0 * along_it)])
        icicle(m, root, length, lag, 2.6)
    for x, length in BEARD:
        icicle(m, (x, 13.6, 28.0 + abs(x) * 0.2), length, np.array(lag) * 0.6, 2.7)
    a, e = math.radians(WOUND[0]), math.radians(WOUND[1])
    root = center + radii * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    way = rotation(z=hop * 1.5 + lag[0] * 0.5 - lean) @ LEAN / np.linalg.norm(LEAN)
    with m.push(root, along(way)):
        harpoon(m)
    rope(m, root + way * 19.6 + np.array([-2.4, 0, 1.4]), 20.0, np.array([lag[0], lag[2]]) * 2.0)


def _farthest(radii, way):
    """O ponto de um elipsoide que fica mais para way, a partir do meio."""
    radii = np.array(radii, float)
    return radii**2 * way / np.linalg.norm(radii * way)


def old_claw(m, at, turn, size, lag, hop, gape):
    """O que pende de uma pinça e a neve que ela carrega."""
    up = turn.T @ np.array([0, 1.0, 0])
    low = at + turn @ _farthest((7.0, 8.4, 10.6), -up) * size
    for x, z, length in ((-5.0, 1.0, 11.0), (0.6, 2.6, 17.0), (5.4, -1.4, 8.0)):
        icicle(m, low + np.array([x, abs(x) * 0.5 + 0.8, z]), length * size, lag, 3.0)
    # A neve fica no alto dela: na curva do dedo fixo, com a pinça em pé, e nas costas, com
    # ela deitada. Presa à pinça, ela não fica no ar quando a pinça gira depressa.
    if turn[1, 2] > 0.7:
        bow = min(1.0, gape / 24.0)
        out = np.array([0, -0.4, 0.3]) + up
        out /= np.linalg.norm(out)
        spots = [((0, -4.4 - 2.6 * bow, 19.4) + out * 4.1, 4.4), ((0, -2.8 - 2.0 * bow, 24.6) + out * 2.6, 3.0)]
    else:
        spots = [(_farthest((7.6, 9.0, 11.4), up + np.array([0, 0, k])), much) for k, much in ((-0.35, 5.0), (0.25, 4.4))]
    with m.push(at, turn, size):
        for spot, much in spots:
            with m.push(spot + up * hop * 0.7, turn.T):
                m.ball((0, 0, 0), (much, much * 0.6, much), SNOW, blend=4)


def shaken(m, t):
    """O que a pancada solta dele, com t de 0 a 1: torrões da neve do alto, que pulam para os
    lados, e os pingentes das pinças, que se partem no chão."""
    if t > 0.7:
        return
    for i, (x, y, z) in enumerate(((-13.0, 45.0, 8.0), (-4.0, 49.0, 12.0), (6.0, 48.0, 11.0), (14.0, 44.0, 6.0), (-9.0, 47.0, -14.0), (10.0, 47.0, -15.0))):
        out, r = 1.0 + t * 1.7, 2.6 - t * 1.6 - i % 3 * 0.3
        m.ball((x * out, y + t * 26.0 - t * t * 58.0 + i % 2 * 2.0, z * out), (r, r * 0.9, r), SNOW)
    for i, (x, z, turn) in enumerate(((-44.0, 30.0, 0.4), (-30.0, 46.0, 2.6), (33.0, 47.0, 0.9), (47.0, 30.0, 2.9))):
        out, lie = 1.0 + t * 0.34, turn + t * 5.0
        at = np.array([x * out, 1.6 + 9.0 * t * (0.7 - t) * 4.0 * (0.8 + i % 2 * 0.4), z * out])
        half = np.array([math.cos(lie), 0.25, math.sin(lie)]) * (3.6 - t * 2.4)
        m.limb(at - half, at + half, 1.9 - t * 0.9, 0.4, ICICLE)
