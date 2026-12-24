"""O guardião de gelo, o primeiro chefe: um eremita de casca espinhuda, olhos em
hastes e duas pinças desiguais, sempre levantadas, a grande de esmagar e a menor de
cortar. O que muda entre as fases é só a cor da casca e das pinças: gelo, gelo grosso
ou a carne nua."""

import math

import numpy as np

from ..palette import INK
from ..sdf import Material
from .common import figure, joint

TAU = math.tau
BODY = Material("red", shift=-0.30)
LIMB = Material("red", shift=-0.22)
MOUTH = Material("red", shift=-0.16, contrast=0.3)
EYE = Material("coat", shift=-0.34, gloss=0.0, contrast=0.3)
TOOTH = Material("bone", shift=0.3)
# Meio da casca, de onde os espinhos saem, e onde ficam as duas partes dela.
CENTER = np.array([0.0, 14.0, -3.0])
LOW, HIGH = 16.0, 24.0


def _sides(count=30, seed=4):
    """Direções espalhadas por igual, com um desvio: o meio de cada placa da casca."""
    rng = np.random.default_rng(seed)
    i = np.arange(count) + 0.5
    down, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5**0.5) * i
    away = np.stack([np.cos(turn) * np.sin(down), np.cos(down), np.sin(turn) * np.sin(down)], axis=1)
    away += rng.uniform(-0.12, 0.12, away.shape)
    return (away / np.linalg.norm(away, axis=1, keepdims=True)).astype(np.float32), rng.uniform(-0.07, 0.07, count)


PLATES, PLATE_TONES = _sides()


def _plated(ramp, shift, gloss, height, contrast=1.0):
    """Casca de placas: cada uma de um tom, com a quina clara e o vão escuro. height é
    a altura da peça, para as placas seguirem de uma peça para a outra."""

    def paint(local, _model, _part):
        spot = local + np.array([0.0, height - CENTER[1], 1.0], np.float32)
        spot /= np.maximum(np.linalg.norm(spot, axis=1, keepdims=True), 1e-6)
        near = spot @ PLATES.T
        order = np.argpartition(-near, 1, axis=1)[:, :2]
        two = np.take_along_axis(near, order, axis=1)
        gap = np.abs(two[:, 0] - two[:, 1])
        plate = np.take_along_axis(order, two.argmax(axis=1)[:, None], axis=1)[:, 0]
        return {}, (PLATE_TONES[plate] + np.where(gap < 0.030, -0.26, np.where(gap < 0.075, 0.08, 0.0))).astype(np.float32)

    return Material(ramp, shift=shift, gloss=gloss, paint=paint, contrast=contrast)


def _skin(ramp, shift, gloss, darker, contrast=1.0):
    """As cores de uma fase: a parte de baixo e a de cima da casca, os espinhos e as
    pinças, um tom mais escuras para não se confundirem com ela."""
    plates = [_plated(ramp, shift, gloss, height, contrast) for height in (LOW, HIGH)]
    return *plates, Material(ramp, shift=shift, gloss=gloss, contrast=contrast), Material(ramp, shift=darker, gloss=gloss, contrast=contrast)


SHELLS = {
    "shell": _skin("ice", -0.05, 0.6, -0.14, 1.1),
    "thick": _skin("blue", 0.02, 1.0, -0.08),
    "core": _skin("red", -0.08, 0.8, -0.14),
}
# Espinhos: volta em torno da casca, a que altura dela saem, comprimento e grossura.
SPIKES = (
    (0.0, 90.0, 24.0, 7.4),
    *((a, 52.0, 15.0, 5.6) for a in (58.0, 122.0, 238.0, 302.0)),
    *((a, 16.0, 12.0, 4.8) for a in (74.0, 128.0, 232.0, 286.0)),
)


def _aim(way, opening):
    """Giro que aponta z para way e deixa y para o lado em que a pinça abre."""
    z = np.array(way, float) / np.linalg.norm(way)
    x = np.cross(opening, z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def _finger(m, points, radii, shell, teeth):
    """Dedo curvo da pinça, com dentes na borda de dentro. teeth diz para que lado."""
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        m.limb(a, b, ra, rb, shell, blend=1.5)
    for k in (0.30, 0.55, 0.78):
        at = np.array(points[0]) * (1 - k) + np.array(points[-1]) * k + np.array([0, points[1][1] * math.sin(k * math.pi) * 0.7, 0])
        r = np.interp(k, (0, 1), (radii[0], radii[-1]))
        base = at + np.array([0, teeth * r * 0.6, 0])
        m.limb(base, base + np.array([0, teeth * 3.6, 0.6]), 1.9, 0.4, TOOTH)


def _pincer(m, at, turn, gape, shell, size):
    """Pinça: a palma inchada, com espinhos por cima, o dedo fixo e o que abre."""
    with m.push(at, turn, size):
        m.ball((0, 0, 1.0), (7.8, 9.4, 11.4), shell)
        m.ball((0, 1.6, 6.0), (6.8, 8.0, 7.6), shell, blend=2)
        for z, y, r in ((-5.0, 7.4, 6.0), (1.2, 9.2, 7.0), (7.0, 8.4, 5.4)):
            m.limb((0, y - 2.0, z), (0, y + r * 0.62, z - 1.6), 2.9, 0.5, shell)
        _finger(m, [(0, -4.6, 7.0), (0, -7.2, 15.0), (0, -5.4, 22.0), (0, 0.4, 27.0)], (5.4, 4.6, 3.4, 0.7), shell, 1)
        with m.push((0, 4.4, 8.6), (-gape, 0, 0)):
            _finger(m, [(0, 0, 0), (0, 4.4, 7.6), (0, 3.4, 14.0), (0, -2.6, 19.4)], (5.4, 4.8, 3.4, 0.7), shell, -1)


def _legs(m, clip, turn, drop, shell):
    """Três pares de pernas em arco, de joelho alto e ponta fina. Caído, elas abrem.
    Recolhido, elas se dobram debaixo da casca."""
    moving, flat, tuck = clip in ("walk", "charge"), 1.0 if clip == "fallen" else 0.0, 1.0 if clip == "rest" else 0.0
    for side in (-1, 1):
        for i, (z, out) in enumerate(((7.0, 49.0), (-5.0, 52.0), (-17.0, 46.0))):
            step = turn * (2 if clip == "charge" else 1) + i * 2.1 + (math.pi if side > 0 else 0)
            dz, up = (math.sin(step) * 7.0, max(0.0, math.cos(step)) * 7.0) if moving else (0.0, 0.0)
            hip = np.array([side * 18.0, 14.0 - drop * 0.6, z * 0.8])
            knee = np.array([side * out * (0.74 + flat * 0.10 - tuck * 0.10), 31.0 - drop - flat * 6.0 - tuck * 3.0 + up * 0.8, z * 1.35 + dz * 0.6])
            foot = np.array([side * out * (1.0 + flat * 0.22 - tuck * 0.34), 0.8 + up, z * (1.7 - tuck * 0.3) + dz])
            m.limb(hip, knee, 5.2, 4.4, LIMB)
            m.limb(knee, foot, 4.6, 0.9, LIMB)
            # Placa do joelho, da cor da casca.
            m.limb(knee + np.array([side * -1.4, 0.4, 0]), knee + np.array([side * 2.6, 6.4, 0]), 4.2, 0.6, shell)


def _shell(m, low, high, horn):
    """Casca em cúpula, com a borda em dentes e os espinhos curvos para trás."""
    m.cylinder((0, LOW, -2.0), 28.0, 9.0, low, top=25.6, round=6.0)
    m.ball((0, HIGH, -2.0), (26.4, 22.6, 24.4), high, blend=6)
    for i in range(16):
        a = TAU * (i + 0.5) / 16
        away = np.array([math.sin(a), 0, math.cos(a)])
        rim = np.array([0, 9.6, -2.0]) + away * np.array([27.0, 0, 25.0])
        m.limb(rim, rim + away * 5.0 + np.array([0, -4.6, 0]), 4.6, 0.8, horn, blend=1)
    for around, rise, size, r in SPIKES:
        a, e = math.radians(around), math.radians(rise)
        out = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        base = CENTER + out * np.array([25.0, 30.0, 23.0])
        middle = base + out * size * 0.5
        m.limb(base, middle, r, r * 0.62, horn, blend=1.5)
        m.limb(middle, middle + out * size * 0.5 + np.array([0, 1.0, -2.0]), r * 0.62, 0.6, horn)


def _face(m, mood, wave):
    """Olhos pretos em hastes, na frente da casca, e a boca de lâminas."""
    m.ball((0, 9.0, 19.0), (15.0, 7.0, 9.0), BODY)
    for side in (-1, 1):
        eye = np.array({"dizzy": (side * 14.0, 25.0, 28.0), "asleep": (side * 8.0, 15.0, 25.0)}.get(mood, (side * 12.0, 22.0, 30.0)))
        m.limb((side * 5.6, 9.0, 24.0), eye, 3.4, 3.2, LIMB)
        m.ball(eye, (5.4, 5.6, 5.0), EYE)
        glance = (side * 0.2, 0.1, 1)
        if mood == "dizzy":
            m.stamp(eye + np.array([0, 0, 4.8]), [".wwww.", "w....w", "w.ww.w", "w.w..w", "w..ww.", ".w...."], {"w": "#ffffff"}, glance, depth=9)
        else:
            m.stamp(eye + np.array([side * 1.4, 0.4, 4.6]), ["ww", "ww"], {"w": "#ffffff"}, glance, depth=9)
            # A pálpebra cai para dentro e deixa o olho bravo.
            m.ball(eye + np.array([side * -0.8, 3.4, -0.9]), (6.3, 4.7, 5.7), LIMB, rot=(0, 0, side * 20))
        # Lâminas da boca, que mastigam o tempo todo.
        chew = (0.5 + 0.5 * wave * side) * 1.6
        m.limb((side * 6.4, 7.6, 26.0), (side * (3.2 + chew), 1.6, 29.0), 2.9, 1.0, LIMB)
        m.limb((side * (3.4 + chew), 3.4, 28.6), (side * (1.6 + chew * 0.6), -1.0, 30.0), 1.5, 0.4, TOOTH)
    m.stamp((0, 5.6, 28.0), ["k.k", ".k."], {"k": INK}, depth=9)


def crab(clip, t, skin="shell"):
    turn = t * TAU
    wave = math.sin(turn)
    low, high, horn, claw = SHELLS[skin]
    m = figure(1.16)
    drop, tilt, mood, gape = 0.0, 0.0, "angry", 26.0
    # Cada pinça: onde fica, para onde aponta e para que lado abre.
    hands = [np.array([side * 39.0, 12.0, 25.0]) for side in (-1, 1)]
    ways, opens = [(-side * 0.62, 0.16, 0.76) for side in (-1, 1)], [(-side * 0.3, 1.0, 0) for side in (-1, 1)]
    if clip == "walk":
        # Anda com as pinças levantadas, uma de cada lado da cara.
        hands = [np.array([side * 47.0, 33.0 - side * wave * 2.6, 9.0]) for side in (-1, 1)]
        ways, opens = [(-side * 0.16, 1.0, 0.30) for side in (-1, 1)], [(-side, 0.0, 0.9) for side in (-1, 1)]
        gape = 26.0 + wave * 8.0
    elif clip == "slam_windup":
        hands = [np.array([side * 39.0, 60.0 + wave, 8.0]) for side in (-1, 1)]
        ways, opens = [(-side * 0.30, 1.0, 0.16) for side in (-1, 1)], [(-side, 0, 0.7) for side in (-1, 1)]
        gape, tilt = 46.0, -9.0
    elif clip == "slam":
        hands = [np.array([side * 33.0, 7.0, 36.0]) for side in (-1, 1)]
        ways, gape, drop, tilt = [(-side * 0.45, -0.12, 0.9) for side in (-1, 1)], 2.0, 6.0, 10.0
    elif clip == "charge_windup":
        hands = [np.array([side * 53.0, 20.0, 6.0]) for side in (-1, 1)]
        ways, opens = [(side * 0.80, 0.55, 0.45) for side in (-1, 1)], [(-side * 0.4, 0.8, 0.5) for side in (-1, 1)]
        gape, drop, tilt = 52.0, 7.0 + wave, -8.0
    elif clip == "charge":
        hands = [np.array([side * 31.0, 14.0, 36.0]) for side in (-1, 1)]
        ways, gape, tilt = [(-side * 0.35, 0.05, 0.95) for side in (-1, 1)], 34.0 + wave * 12.0, 11.0
    elif clip == "recover":
        hands = [np.array([side * 43.0, 6.0, 20.0]) for side in (-1, 1)]
        ways, gape, drop, mood = [(-side * 0.70, -0.06, 0.7) for side in (-1, 1)], 4.0, 7.0 + wave * 0.8, "dizzy"
    elif clip == "rest":
        # Recolhido na casca, no chão, com as pinças fechando a entrada.
        hands = [np.array([side * 16.0, 7.0, 34.0]) for side in (-1, 1)]
        ways, opens = [(-side * 0.74, 0.36, 0.20) for side in (-1, 1)], [(-side * 0.2, 0.7, 0.7) for side in (-1, 1)]
        gape, drop, mood = 2.0, 12.6 + wave * 1.4, "asleep"
    elif clip == "reel":
        # O golpe que o derrota: ele empina e abre as pinças para os lados.
        hands = [np.array([side * 52.0, 42.0, 8.0]) for side in (-1, 1)]
        ways, opens = [(side * 0.75, 0.7, 0.1) for side in (-1, 1)], [(-side * 0.7, 0.7, 0.1) for side in (-1, 1)]
        gape, drop, tilt, mood = 58.0, -4.0, -22.0, "dizzy"
    elif clip == "fallen":
        # De barriga no chão, com as pernas e as pinças largadas.
        hands = [np.array([side * 47.0, 5.0, 25.0]) for side in (-1, 1)]
        ways, gape, drop, tilt, mood = [(side * 0.30, -0.10, 0.95) for side in (-1, 1)], 44.0, 13.0, 7.0, "dizzy"
    bob = abs(math.cos(turn)) * 2.0 if clip in ("walk", "charge") else 0.0
    _legs(m, clip, turn, drop, horn)
    with m.push((0, 14.0 - drop + bob, 0), (tilt, 0, wave * 1.5 if clip == "walk" else 0)):
        with m.push((0, -14.0, 0)):
            m.ball((0, 14.0, 2.0), (25.0, 9.4, 21.0), BODY)
            _shell(m, low, high, horn)
            _face(m, mood, wave)
    for side, hand, way, opening, size in zip((-1, 1), hands, ways, opens, (1.0, 1.24)):
        hand = hand - np.array([0, drop * 0.2, 0])
        shoulder = np.array([side * 20.0, 13.0 - drop + bob, 14.0])
        back = np.array(way, float) / np.linalg.norm(way) * 9.0 * size
        elbow, wrist = joint(shoulder, hand - back, 22.0, 22.0, (side, 0.35, -0.5))
        m.limb(shoulder, elbow, 6.0, 5.2, LIMB)
        m.limb(elbow, wrist, 5.6, 5.0, LIMB)
        m.ball(elbow, (6.2, 5.8, 6.2), claw)
        _pincer(m, tuple(wrist + back), _aim(way, opening), gape, claw, size)
    m.pop()
    return m
