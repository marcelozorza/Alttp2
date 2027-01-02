"""O lobo antropomorfizado: o maior dos inimigos comuns. Ombros largos, braços
compridos de garra e pelo em mechas: juba clara que desce da garganta à barriga,
crina nas costas e rabo de escova. Anda em pé e dá o bote de quatro."""

import math

import numpy as np

from ..sdf import Material
from .common import beast_leg, claws, eyes, figure, fur, inside, joint, tread

TAU = math.tau
FUR = fur("iron", -0.02, 0.06)
FUR_DARK = fur("iron", -0.12)
PALE = fur("fur", 0.02, 0.04, 0.8)
NOSE = Material("nose", gloss=0.9)
MOUTH = Material("red", shift=-0.20, contrast=0.3)
TONGUE = Material("pink", shift=-0.06)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.18)
GOO = Material("magenta", gloss=0.55, shift=-0.10)
# Volumes do tronco, do quadril ao pescoço: altura, profundidade, tamanho e emenda.
TRUNK = (
    (2.0, 0.0, (14.6, 11.0, 12.0), 0),
    (14.0, 1.0, (16.0, 15.0, 13.0), 6),
    (33.0, -1.0, (23.0, 16.0, 15.0), 9),
    (44.0, -3.0, (20.0, 10.0, 11.0), 6),
)
# Mechas de pelo: onde cada uma nasce, onde termina em ponta e o raio na base.
NAPE = (((0, 2, -7), (0, -12, -15), 6.0), ((6, 2, -7), (9, -12, -15), 5.4), ((-6, 2, -7), (-9, -12, -15), 5.4))
CHEEK = (((9, 2, -2), (18.4, -3, -7), 5.6), ((9, -3, -1), (17.6, -11, -4), 5.8))
SPINE = (
    ((0, 17, -7), (0, 9, -18.5), 6.0),
    ((0, 27, -9), (0, 19, -20.5), 7.0),
    ((0, 37, -9), (0, 29, -20.5), 7.6),
    ((0, 46, -8), (0, 38, -19.5), 7.0),
)
SHOULDER = (((4, 4, 3), (14.5, -8, 5), 6.4), ((5, 5, -3), (15.5, -4, -6), 6.4), ((2, 2, -6), (8, -12, -14), 6.4))
THIGH = (((6, -3, 2), (12.5, -15, 3), 6.0), ((5, -5, -5), (9, -17, -12), 6.0))
MOODS = {"fierce": "fierce", "tired": "drowsy", "hurt": "pain"}


def _saw(y, step):
    """Serra que abre devagar para baixo e volta de uma vez: a ponta da mecha."""
    return 1.0 - (y / step) % 1.0


def _coat(height):
    """Pelo de um volume do tronco: juba clara na frente, da garganta à barriga,
    e faixa escura nas costas, as duas com a borda em mechas."""

    def paint(local, _model, _part):
        x, y, z = local.T
        y = y + height
        a = np.arctan2(x, z)
        shift = np.sin(a * 7 + np.sin(y * 0.30) * 1.2) * np.sin(y * 0.42 + np.sin(a * 3) * 1.4) * 0.07
        wide = np.interp(y, (-6.0, 4.0, 18.0, 30.0, 40.0), (5.0, 8.0, 7.0, 13.0, 11.0))
        pale = (z > 1.0) & (np.abs(x) < wide + _saw(y + np.sign(x) * 1.6, 8.0) * 3.6 - 1.4)
        spine = (z < 0) & (np.abs(x) < 4.0 + _saw(y + np.sign(x) * 2.0, 9.0) * 5.0)
        shift = np.where(pale, shift + 0.06, np.where(spine, shift * 0.6 - 0.18, shift))
        return {"fur": pale}, shift.astype(np.float32)

    return Material("iron", paint=paint)


COATS = [_coat(part[0]) for part in TRUNK]


def _tufts(m, tufts, side=1, at=(0, 0, 0), material=FUR):
    """Põe as mechas em volta de at. side -1 espelha para o lado esquerdo."""
    flip = np.array([side, 1.0, 1.0])
    for start, tip, r in tufts:
        m.limb(at + flip * start, at + flip * tip, r, 0.7, material, blend=2)


def _head(m, mood, mouth, ears):
    m.ball((0, 2.0, 0), (14.4, 12.4, 12.4), FUR)
    # A nuca desce em mechas e emenda a cabeça na crina das costas.
    _tufts(m, NAPE, material=FUR_DARK)
    for side in (-1, 1):
        # Juba das bochechas, em mechas, e a máscara clara por dentro.
        _tufts(m, CHEEK, side)
        _tufts(m, [((6, -6, 2), (11, -16, 2), 5.6)], side, material=PALE)
        m.limb((side * 6.4, -3.0, 7.0), (side * 14.6, -7.6, 4.0), 5.0, 0.8, PALE, blend=1)
        m.limb((side * 2.6, 6.6, 11.0), (side * 9.6, 10.4, 7.0), 2.4, 1.3, PALE)
        with m.push((side * 8.8, 10.6, -2.0), (-8, side * 12, side * ears)):
            m.cylinder((0, 4.6, 0), 6.2, 7.2, FUR, top=0.5, round=0.7, blend=2)
            m.cylinder((0, 3.8, 2.3), 3.8, 5.2, PALE, top=0.4, round=0.4)
    # Focinho comprido: claro nos lados, com a ponte cinza por cima.
    m.limb((0, -4.0, 8.0), (0, -4.4, 19.6), 8.0, 5.2, PALE, blend=3)
    m.limb((0, 2.6, 9.0), (0, -0.4, 20.0), 4.6, 3.2, FUR, blend=1)
    m.ball((0, -0.6, 24.0), (3.7, 2.9, 2.6), NOSE)
    if mouth:
        gape = mouth * 2.2
        m.ball((0, -8.0 - gape * 0.4, 13.0), (6.0, 2.4 + gape * 0.55, 8.6), MOUTH)
        m.ball((0, -9.0 - gape * 0.7, 14.0), (3.2, 1.4, 6.4), TONGUE)
        m.limb((0, -10.4 - gape * 0.8, 6.0), (0, -9.6 - gape, 17.4), 5.6, 3.6, PALE, blend=1)
        for side in (-1, 1):
            m.limb((side * 3.8, -7.6, 20.4), (side * 3.6, -12.6, 20.8), 1.5, 0.5, FANG)
            m.limb((side * 4.8, -7.4, 15.4), (side * 4.8, -10.4, 15.6), 1.3, 0.5, FANG)
            m.limb((side * 3.0, -8.8 - gape, 19.4), (side * 3.2, -5.6 - gape, 20.0), 1.2, 0.4, FANG)
    else:
        m.limb((0, -9.0, 6.0), (0, -8.8, 17.6), 5.4, 3.8, PALE, blend=1)
        m.stamp((0, -8.0, 23.0), ["k...k...k", ".kkkkkkk.", ".w.....w."], {"k": "#120d18", "w": "#fffbec"}, depth=9)
    eyes(m, 6.6, 3.6, 11.6, MOODS[mood], spread=0.42, depth=9)


def _tail(m):
    """Rabo de escova: fino na base, cheio no meio e com a ponta clara."""
    m.limb((0, 0, 0), (0, -5.0, -9.0), 3.6, 6.2, FUR, blend=2)
    m.limb((0, -5.0, -9.0), (0, -7.6, -17.0), 6.2, 7.6, FUR, blend=2)
    m.limb((0, -7.6, -17.0), (0, -6.4, -24.0), 7.6, 5.8, FUR, blend=2)
    m.limb((0, -6.4, -24.0), (0, 2.6, -36.0), 6.0, 0.7, PALE, blend=1)
    m.limb((0, -9.0, -22.0), (0, -10.0, -32.0), 4.4, 0.7, PALE, blend=1)
    _tufts(m, [((0, -9, -13), (0, -16, -22), 4.4), ((0, -10, -19), (0, -17, -28), 4.6)])


def _arm(m, side, goal, way):
    """Braço até goal, com a pata aberta para way."""
    shoulder = np.array([side * 23.0, 36.0, -1.0])
    elbow, wrist = joint(shoulder, goal, 24.0, 22.0, (side * 1.0, -0.15, -0.65))
    fore = wrist - elbow
    m.ball(shoulder + np.array([side * 1.0, 0, 0]), (11.0, 11.6, 11.0), FUR, blend=4)
    _tufts(m, SHOULDER, side, shoulder)
    m.limb(shoulder, elbow, 9.4, 7.6, FUR, blend=3)
    m.limb(elbow, wrist, 8.4, 6.0, FUR, blend=2)
    # Mechas do cotovelo ao punho, para trás, e as que caem por cima da pata.
    _tufts(m, [(fore * k, fore * k + np.array([6.0 * side, -3.4, -8.8]), r) for k, r in ((0.0, 5.6), (0.32, 5.0), (0.62, 4.4))], 1, elbow)
    m.ball(wrist + way * 3.0, (7.4, 7.2, 7.0), FUR_DARK, blend=1)
    down = fore / np.linalg.norm(fore)
    for x, z, up in ((-4.4, 2.8, 8.0), (0.6, 4.4, 4.0), (4.6, 2.4, 7.0), (3.4, -3.6, 5.0), (-3.4, -3.6, 5.0)):
        ring = np.array([x, 0, z])
        m.limb(wrist + ring - down * up, wrist + ring * 1.35 + down * 4.0, 4.4, 0.7, FUR, blend=3)
    claws(m, wrist + way * 6.0, way + np.array([0, 0, 0.25]), (1, 0, 0), CLAW, gap=3.6, reach=8.6, r=2.0)


def _goo(m, at, size, t):
    """A gosma entre as garras, mole: os calombos rodam nela, ela achata e estica, e dois
    pingos se formam embaixo, um de cada vez. size é quanto dela já brotou, até 1. As peças
    ficam soltas no tronco, sem transformação própria: a mais, ela trocaria de lugar com a da
    cabeça nas passagens (tween.py)."""
    turn = t * TAU
    wide = 1 + 0.09 * math.sin(turn)

    def spot(x, y, z):
        return at + size * np.array([x * wide, y / wide, z])

    m.ball(at, size * np.array([10.6 * wide, 10.6 / wide, 10.4]), GOO)
    for share, r in ((0.0, 8.6), (0.38, 6.8), (0.70, 7.8)):
        a = turn + share * TAU
        m.ball(spot(math.cos(a) * 6.4, math.sin(a) * 5.4, 2.4 * math.sin(a + 1.0)), size * r, GOO, blend=2.0)
    for x, y, run in ((-7.4, -4.6, 4.0 + 5.0 * t), (6.0, -7.0, 0.6 + 2.0 * ((t + 0.5) % 1.0))):
        m.limb(spot(x, y, 7.0), spot(x, y - run, 8.0), size * 2.4, size * 1.3, GOO, blend=2.5)
        m.ball(spot(x, y - run - 0.6, 8.0), size * 1.9, GOO, blend=1)


def wolf(clip, t, view, brew=1.0):
    """brew é quanto da gosma que ele ergue já brotou."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.1)
    # A mesma conta dos outros comuns (critters.py).
    stride = 10.0 if view == "side" else 20.0
    (lz, ll), (rz, rl), bounce, sway = tread(t, stride, 7.0) if clip == "walk" else ((-3, 0), (3, 0), 0, 0)
    hip, lean, twist, roll = np.array([0, 40.0, 0]), 12.0, 0.0, 0.0
    mood, mouth, nod, ears = "fierce", 1.6, 0.0, -14.0
    left, right = (-32.0, 35.0, 8.0), (32.0, 35.0, 8.0)
    grip = (0.0, -1.0, 0.35)
    ball, tail = None, -34.0
    if clip == "idle":
        hip[1] += wave * 0.6
        left, right = (-32.0, 35.0 - wave * 0.8, 8.0), (32.0, 35.0 - wave * 0.8, 8.0)
    elif clip == "walk":
        hip[1] += bounce * 2.4 - 1.6
        twist, roll = sway * 7.0, sway * 2.0
        left, right = (-32.0, 37.0, 6.0 - sway * 15), (32.0, 37.0, 6.0 + sway * 15)
    elif clip == "windup":
        hip, lean, mouth, ears, tail = np.array([0, 30.0 + wave, -9.0]), 44.0, 2.2, -30.0, -41.0
        left, right, grip = (-31.0, 15.0, 27.0), (31.0, 15.0, 27.0), (0, -0.7, 0.8)
        lz, rz = -10.0, -4.0
    elif clip == "lunge":
        # Galope de quatro: estica com as garras à frente e recolhe, com as pernas de
        # trás passando pelo ar.
        reach, swing = (1.0 + math.cos(turn)) / 2, max(0.0, math.sin(turn)) * 5.0
        hip, lean, mouth, ears, tail = np.array([0, 36.0 + reach * 3, -16.0]), 70.0 - reach * 8, 3.0, -34.0, reach * 16 - 92.0
        left, right = (-22.0, 10.0 + reach * 16, 38.0 + reach * 12), (22.0, 6.0 + reach * 20, 44.0 + reach * 4)
        grip = (0, -0.5, 1.0)
        lz, ll, rz, rl = -10.0 - reach * 24, reach * 5 + swing, -2.0 - reach * 24, 3.0 + swing
    elif clip == "recover":
        hip[1] -= 3.0 - wave
        lean, mood, mouth, nod, ears = 30.0, "tired", 2.0 + wave * 0.4, 12.0, -40.0
        left, right = (-27.0, 27.0 + wave, 22.0), (27.0, 27.0 + wave, 22.0)
    elif clip == "hit":
        lean, mood, mouth, nod, ears = -14.0, "hurt", 2.4, -10.0, -52.0
        left, right, grip = (-42.0, 62.0, 6.0), (42.0, 62.0, 6.0), (0, 0.4, 1.0)
    elif clip == "throw_windup":
        lean, mouth = -4.0, 0.0
        left, right, grip = (-14.0, 104.0 + wave, 3.0), (14.0, 104.0 + wave, 3.0), (0, 1.0, 0.1)
        ball = (0, 115.0 + wave, 3.0)
    elif clip == "throw":
        lean, mouth, twist = 24.0, 2.4, 10.0
        left, right, grip = (-10.0, 62.0, 42.0), (14.0, 54.0, 44.0), (0, -0.3, 1.0)
        lz, rz = 9.0, -12.0
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        thigh = hip + np.array([side * 9.0, 0, 0])
        beast_leg(m, side, thigh, (side * 13.0, up, z), FUR, FUR_DARK, PALE, CLAW)
        _tufts(m, THIGH, side, thigh)
    turned = (lean, twist, roll)
    with m.push(tuple(hip), turned):
        for (y, z, size, blend), coat in zip(TRUNK, COATS):
            m.ball((0, y, z), size, coat, blend=blend)
        # Crina das costas, que se eriça e recorta a silhueta de lado.
        _tufts(m, SPINE, material=FUR_DARK)
        # O rabo pende quando ele está em pé e estica para trás no bote.
        with m.push((0, 1.0, -9.0), (tail, wave * 5 + sway * 11 + 42, 0)):
            _tail(m)
        for side, hand in ((-1, left), (1, right)):
            _arm(m, side, inside(hand, hip, turned), inside(grip, (0, 0, 0), turned))
        if ball:
            _goo(m, inside(ball, hip, turned), brew, t)
        with m.push((0, 51.0, 9.0), (-lean * 0.92 - 6.0 + nod, -twist * 0.8, -roll)):
            _head(m, mood, mouth, ears)
    m.pop()
    return m
