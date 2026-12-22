"""O lobo antropomorfizado: o maior dos inimigos comuns. Ombros largos, braços
compridos de garra, peito e barriga claros. Anda em pé e dá o bote de quatro."""

import math

import numpy as np

from ..sdf import Material
from .common import beast_leg, claws, eyes, figure, fur, gait, inside, joint

TAU = math.tau
FUR = fur("iron", -0.02, 0.06)
FUR_DARK = fur("iron", -0.12)
PALE = fur("fur", 0.02, 0.04, 0.8)
NOSE = Material("nose", gloss=0.9)
MOUTH = Material("red", shift=-0.20, contrast=0.3)
TONGUE = Material("pink", shift=-0.06)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.18)
GOO = Material("magenta", gloss=0.9)
MOODS = {"fierce": "fierce", "tired": "drowsy", "hurt": "pain"}


def _head(m, mood, mouth, ears):
    m.ball((0, 2.0, 0), (14.4, 12.4, 12.4), FUR)
    for side in (-1, 1):
        # Juba das bochechas, em mechas, e a máscara clara por dentro.
        for a, b, r in (((9, 3, -1), (18.4, 2.4, -5), 5.2), ((9, -2, 0), (18.6, -6, -3), 5.4), ((7, -6, 1), (14.4, -13, -1), 5.0)):
            m.limb((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), r, 0.8, FUR, blend=2)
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


def wolf(clip, t):
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.1)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 16.0, 7.0) if clip == "walk" else ((-3, 0), (3, 0), 0, 0)
    hip, lean, twist, roll = np.array([0, 40.0, 0]), 12.0, 0.0, 0.0
    mood, mouth, nod, ears = "fierce", 1.6, 0.0, -14.0
    left, right = (-32.0, 35.0, 8.0), (32.0, 35.0, 8.0)
    grip = (0.0, -1.0, 0.35)
    ball = None
    if clip == "idle":
        hip[1] += wave * 0.6
        left, right = (-32.0, 35.0 - wave * 0.8, 8.0), (32.0, 35.0 - wave * 0.8, 8.0)
    elif clip == "walk":
        hip[1] += bounce * 2.4 - 1.6
        twist, roll = sway * 7.0, sway * 2.0
        left, right = (-32.0, 37.0, 6.0 - sway * 15), (32.0, 37.0, 6.0 + sway * 15)
    elif clip == "windup":
        hip, lean, mouth, ears = np.array([0, 30.0 + wave, -9.0]), 44.0, 2.2, -30.0
        left, right, grip = (-31.0, 15.0, 27.0), (31.0, 15.0, 27.0), (0, -0.7, 0.8)
        lz, rz = -10.0, -4.0
    elif clip == "lunge":
        # Galope de quatro, com as garras à frente.
        reach = 1.0 if t < 0.5 else 0.0
        hip, lean, mouth, ears = np.array([0, 36.0 + reach * 3, -16.0]), 70.0 - reach * 8, 3.0, -34.0
        left, right = (-22.0, 10.0 + reach * 16, 38.0 + reach * 12), (22.0, 6.0 + reach * 20, 44.0 + reach * 4)
        grip = (0, -0.5, 1.0)
        (lz, ll), (rz, rl) = ((-34.0, 5.0), (-26.0, 3.0)) if reach else ((-10.0, 0.0), (-2.0, 3.0))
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
        beast_leg(m, side, hip + np.array([side * 9.0, 0, 0]), (side * 13.0, up, z), FUR, FUR_DARK, PALE, CLAW)
    turned = (lean, twist, roll)
    with m.push(tuple(hip), turned):
        m.ball((0, 2.0, 0), (14.6, 11.0, 12.0), FUR)
        m.ball((0, 14.0, 1.0), (16.0, 15.0, 13.0), FUR, blend=6)
        m.ball((0, 33.0, -1.0), (23.0, 16.0, 15.0), FUR, blend=9)
        m.ball((0, 44.0, -3.0), (20.0, 10.0, 11.0), FUR, blend=6)
        # Peito em duas placas e barriga redonda.
        for side in (-1, 1):
            m.ball((side * 8.6, 30.0, 9.6), (10.8, 7.6, 5.2), PALE, rot=(0, 0, side * -24), blend=2)
            m.limb((side * 5.0, 38.0, 9.0), (side * 13.0, 40.0, 6.0), 4.4, 1.0, PALE, blend=2)
        m.ball((0, 10.0, 8.6), (12.0, 12.6, 6.8), PALE)
        # Rabo de escova.
        with m.push((0, 1.0, -9.0), (-30 - lean * 0.4, wave * 10 + sway * 16 + 14, 0)):
            m.limb((0, 0, 0), (0, -3.0, -11.0), 3.4, 6.4, FUR, blend=2)
            m.limb((0, -3.0, -11.0), (0, 1.0, -25.0), 6.4, 1.0, FUR, blend=3)
        for hand, side in ((left, -1), (right, 1)):
            shoulder = np.array([side * 23.0, 36.0, -1.0])
            m.ball(shoulder + np.array([side * 1.0, 0, 0]), (11.0, 11.6, 11.0), FUR, blend=4)
            goal = inside(hand, hip, turned)
            elbow, wrist = joint(shoulder, goal, 24.0, 22.0, (side * 1.0, -0.15, -0.65))
            m.limb(shoulder, elbow, 9.4, 7.6, FUR, blend=3)
            m.limb(elbow, wrist, 8.4, 6.0, FUR, blend=2)
            m.limb(elbow, elbow + (elbow - goal) * 0.18 + np.array([side * 3.0, 0, -3.0]), 5.0, 0.6, FUR, blend=2)
            way = inside(grip, (0, 0, 0), turned)
            m.ball(wrist + way * 3.0, (7.4, 7.2, 7.0), FUR_DARK, blend=1)
            claws(m, wrist + way * 6.0, way + np.array([0, 0, 0.25]), (1, 0, 0), CLAW, gap=3.6, reach=8.6, r=2.0)
        if ball:
            m.ball(inside(ball, hip, turned), 13.4, GOO)
        with m.push((0, 51.0, 9.0), (-lean * 0.92 - 6.0 + nod, -twist * 0.8, -roll)):
            _head(m, mood, mouth, ears)
    m.pop()
    return m
