"""Os oito inimigos comuns. Cada função recebe a sequência e o tempo dela, de 0
a 1, e devolve o modelo naquela pose. São pequenos, cabeçudos e com cara
clara, para o jogador ler a intenção de longe."""

import math

import numpy as np

from ..sdf import Material
from .common import arm, eyes, figure, gait, joint, leg, stripes

TAU = math.tau


# ------------------------------------------------------------------ gato

TABBY = stripes("orange", 0.85, 0.35, 0.24, 0.02)
GINGER = Material("orange", shift=0.02)
CREAM = Material("bone", shift=0.06)
PINK = Material("pink", shift=0.08)
MOUTH = Material("red", shift=-0.16, contrast=0.3)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.2)


def cat(clip, t):
    """Gatinho rajado de laranja, em pé."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(0.98)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 6.0, 3.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    drop = lean = 0.0
    mood = "dot"
    left, right = (-9.6, 8.4, 3.0), (9.6, 8.4, 3.0)
    ears = 0.0
    mouth = 0.0
    tail = wave * 0.4
    if clip == "walk":
        left, right = (-9.4, 9.0, 3.0 - sway * 5), (9.4, 9.0, 3.0 + sway * 5)
    elif clip == "windup":
        drop, lean, mood, ears = 5.0 + wave * 0.8, 26.0, "angry", -0.7
        left, right = (-8.6, 3.0, 13.0), (8.6, 3.0, 13.0)
        tail = 1.6 + wave * 0.3
    elif clip == "lunge":
        lean, mood, mouth, ears = 16.0, "angry", 2.6, -0.6
        left, right = (-10.0, 24.0 + wave * 2, 13.0), (10.0, 24.0 - wave * 2, 13.0)
        lz, rz, ll = 7.0, -8.0, 2.0
        tail = -0.6
    elif clip == "recover":
        drop, mood, lean, ears = 1.6 + wave * 0.6, "tired", 9.0, -0.5
        left, right = (-9.0, 6.0, 5.0), (9.0, 6.0, 5.0)
        mouth = 0.8
    elif clip == "hit":
        lean, mood, mouth, ears = -16.0, "hurt", 1.4, -0.8
        left, right = (-13.0, 17.0, 5.0), (13.0, 17.0, 5.0)
    hip = 9.0 - drop + (bounce * 1.4 - 0.7 if clip == "walk" else 0)
    leg(m, (-3.8, hip, 0), (-4.6, 2.2 + ll, lz), 3.4, TABBY, CREAM, foot_size=(3.5, 2.4, 4.4), bend=1.6 + drop * 0.5)
    leg(m, (3.8, hip, 0), (4.6, 2.2 + rl, rz), 3.4, TABBY, CREAM, foot_size=(3.5, 2.4, 4.4), bend=1.6 + drop * 0.5)
    breath = wave * 0.35 if clip == "idle" else 0.0
    with m.push((0, hip, 0), (lean, sway * 6, 0)):
        m.ball((0, 5.0, 0), (7.2, 7.8, 6.2), TABBY)
        m.ball((0, 4.4, 3.4), (4.8, 6.0, 3.6), CREAM)
        # Rabo comprido com a ponta clara.
        base, middle = (0, 0.6, -5.4), (4.0 + tail * 3, 4.4, -11.0)
        tip = (7.0 + tail * 4, 13.0, -12.0)
        m.limb(base, middle, 2.0, 2.0, TABBY, blend=2)
        m.limb(middle, tip, 2.0, 2.1, TABBY, blend=2)
        m.ball(tip, 2.6, CREAM)
        for hand, side in ((left, -1), (right, 1)):
            reach = (hand[0], hand[1] - 9.0 + 3.0, hand[2])
            arm(m, (side * 5.4, 9.0, 0.6), reach, 6.4, 6.4, 2.8, TABBY, (side * 0.6, -1, -0.4), hand_r=(3.0, 2.8, 3.0), paw=CREAM)
        with m.push((0, 16.6 + breath, 1.4), (-lean * 0.75, 0, sway * 2.0)):
            m.ball((0, 3.0, 0), (12.0, 10.2, 9.6), TABBY)
            m.ball((-3.0, -1.0, 8.0), (3.7, 2.9, 2.8), CREAM)
            m.ball((3.0, -1.0, 8.0), (3.7, 2.9, 2.8), CREAM)
            m.ball((0, 0.9, 10.2), (1.5, 1.1, 1.0), PINK)
            if mouth:
                m.ball((0, -3.4 - mouth * 0.5, 7.4), (2.8 + mouth * 0.4, 1.2 + mouth, 2.4), MOUTH)
                if mouth > 2:
                    for side in (-1, 1):
                        m.limb((side * 2.4, -3.0, 9.4), (side * 2.2, -5.6, 9.6), 0.9, 0.4, FANG)
            for side in (-1, 1):
                with m.push((side * 7.4, 10.0, 0), (0, 0, side * (-16 + ears * 34))):
                    m.cylinder((0, 3.0, 0), 4.6, 4.6, TABBY, top=0.8, round=0.6, blend=2)
                    m.cylinder((0, 2.6, 1.5), 3.0, 3.4, PINK, top=0.5, round=0.4)
            eyes(m, 5.2, 4.0, 8.6, mood, spread=0.38)
    m.pop()
    return m


# ------------------------------------------------------------------ lobo

GREY = Material("slate", shift=-0.02)
GREY_DARK = Material("slate", shift=-0.16)
PALE = Material("fur", shift=-0.08)
WOLF_NOSE = Material("nose", gloss=0.8)
GOO = Material("magenta", gloss=0.9)


def wolf(clip, t):
    """Lobo cinza corpulento, que joga a bola de gosma."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 10.0, 4.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    drop, lean, mood, mouth = 0.0, 10.0, "glare", 0.0
    left, right = (-20.0, -4.0, 7.0), (20.0, -4.0, 7.0)
    head_tilt = 0.0
    ball = None
    if clip == "idle":
        left, right = (-20.0, -4.0 + wave * 0.6, 7.0), (20.0, -4.0 + wave * 0.6, 7.0)
    elif clip == "walk":
        left, right = (-19.5, -3.0, 6.0 - sway * 9), (19.5, -3.0, 6.0 + sway * 9)
    elif clip == "windup":
        drop, lean, mouth = 7.0 + wave, 34.0, 1.0
        left, right = (-19.0, 4.0, 18.0), (19.0, 4.0, 18.0)
        head_tilt = -14.0
    elif clip == "lunge":
        drop, lean, mouth = 5.0, 46.0, 3.0
        left, right = (-15.0, 6.0 + wave * 3, 28.0), (15.0, 6.0 - wave * 3, 28.0)
        lz, rz = -10.0, 9.0
        head_tilt = -30.0
    elif clip == "recover":
        drop, lean, mood, mouth = 4.0 + wave, 26.0, "tired", 2.0
        left, right = (-16.0, -9.0, 14.0), (16.0, -9.0, 14.0)
    elif clip == "hit":
        lean, mood, mouth = -12.0, "hurt", 2.0
        left, right = (-25.0, 12.0, 4.0), (25.0, 12.0, 4.0)
    elif clip == "throw_windup":
        lean = -4.0
        left, right = (-9.0, 37.0 + wave, 4.0), (9.0, 37.0 + wave, 4.0)
        ball = (0, 43.0 + wave, 4.0)
        head_tilt = 6.0
    elif clip == "throw":
        lean, mouth = 26.0, 2.0
        left, right = (-9.0, 9.0, 24.0), (9.0, 9.0, 24.0)
    hip = 21.0 - drop + (bounce * 2 - 1 if clip == "walk" else 0)
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        leg(m, (side * 7.0, hip, 0), (side * 9.0, 3.4 + up, z), 6.6, GREY, GREY_DARK, r2=4.4, foot_size=(5.6, 3.4, 7.4), bend=4.0 + drop * 0.6)
    with m.push((0, hip, 0), (lean, sway * 5, 0)):
        m.ball((0, 4.0, 0), (11.0, 10.0, 9.0), GREY)
        m.ball((0, 18.0, -1.0), (16.0, 13.0, 11.0), GREY, blend=8)
        m.ball((0, 6.6, 5.0), (8.0, 9.4, 5.6), PALE, blend=1)
        m.ball((-5.4, 19.0, 6.4), (6.6, 6.0, 5.0), PALE, blend=1)
        m.ball((5.4, 19.0, 6.4), (6.6, 6.0, 5.0), PALE, blend=1)
        with m.push((0, -1.0, -7.0), (-24, wave * 12 + sway * 14, 0)):
            m.limb((0, 0, 0), (0, -3.0, -9.0), 3.0, 5.0, GREY, blend=2)
            m.limb((0, -3.0, -9.0), (0, -1.0, -19.0), 5.0, 1.4, GREY, blend=2)
        for hand, side in ((left, -1), (right, 1)):
            end = arm(m, (side * 14.0, 22.0, 0), hand, 14.0, 13.0, 6.4, GREY, (side * 1.0, -0.2, -0.8), r2=5.0, hand_r=(5.8, 5.4, 5.8), paw=GREY_DARK)
            for k in (-1, 0, 1):
                m.limb(end + np.array([k * 2.6, -1.0, 4.0]), end + np.array([k * 3.0, -3.4, 6.6]), 1.2, 0.4, CLAW)
        if ball:
            m.ball(ball, 10.0, GOO)
        with m.push((0, 31.0, 5.0), (-lean * 0.8 + head_tilt, 0, sway * 2)):
            m.ball((0, 2.0, 0), (10.4, 9.4, 9.0), GREY)
            for side in (-1, 1):
                m.limb((side * 6.0, -1.0, 1.0), (side * 11.4, -4.4, -1.0), 4.4, 1.2, GREY, blend=2)
                with m.push((side * 6.6, 7.6, -1.0), (-6, 0, side * (-22 if mood != "hurt" else 30))):
                    m.cylinder((0, 3.4, 0), 5.0, 5.0, GREY, top=0.5, round=0.6, blend=2)
                    m.cylinder((0, 2.8, 1.7), 3.2, 3.6, GREY_DARK, top=0.4, round=0.4)
            m.ball((0, -2.4, 6.0), (7.4, 5.2, 5.0), PALE, blend=1)
            m.ball((0, -2.0, 11.0), (4.6, 3.6, 5.4), PALE, blend=3)
            m.ball((0, 0.6, 15.6), (2.6, 2.0, 1.8), WOLF_NOSE)
            if mouth:
                m.ball((0, -5.4 - mouth * 0.7, 9.4), (4.4, 1.4 + mouth, 5.0), MOUTH)
                m.ball((0, -7.4 - mouth * 1.5, 8.4), (4.2, 1.8, 5.0), PALE)
                for side in (-1, 1):
                    m.limb((side * 3.2, -4.0, 13.2), (side * 3.0, -7.4, 13.4), 1.1, 0.4, FANG)
            eyes(m, 5.0, 3.8, 8.6, mood, None, spread=0.36)
    m.pop()
    return m


# ------------------------------------------------------------------ cubo de gelo


def _ice(shift=0.10):
    def paint(local, _model, _part):
        x, y, z = local.T
        shine = ((x + y * 1.0) % 17 < 2.2) & (np.abs(z) > 8)
        return {}, np.where(shine, 0.16, 0.0).astype(np.float32)

    return Material("ice", shift=shift, gloss=0.5, paint=paint, contrast=0.9)


ICE = _ice()
ICE_PLAIN = Material("ice", shift=0.08, gloss=0.4)
CHEEK = ["pp.", "ppp"]


def _cheeks(m, x, y, z, spread=0.3):
    for side in (-1, 1):
        m.stamp((side * x, y, z), CHEEK, {"p": "#fbb4bd"}, (side * spread, 0, 1), depth=6)


def cube(clip, t):
    """Cubo de gelo zangado, que desliza de cabeça."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 5.0, 3.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    mood, squash, lean, roll, drop = "angry", 1.0, 0.0, 0.0, 0.0
    hands = [(-17.0, -2.0, 3.0), (17.0, -2.0, 3.0)]
    if clip == "idle":
        squash = 1.0 + wave * 0.03
    elif clip == "walk":
        roll = sway * 5.0
        hands = [(-17.0, -2.0, 3.0 - sway * 5), (17.0, -2.0, 3.0 + sway * 5)]
    elif clip == "windup":
        squash, drop, lean = 0.84 + wave * 0.02, 1.5, -8.0
        hands = [(-18.0, 2.0, -4.0), (18.0, 2.0, -4.0)]
    elif clip == "lunge":
        lean, squash = 24.0, 1.04
        hands = [(-16.0, 1.0, -9.0), (16.0, 1.0, -9.0)]
        lz, rz, ll, rl = -9.0, -6.0, 2.0 + wave, 2.0 - wave
    elif clip == "recover":
        mood, roll, squash = "dizzy", wave * 6.0, 0.96
        hands = [(-15.0, -7.0, 3.0), (15.0, -7.0, 3.0)]
    elif clip == "hit":
        mood, lean = "hurt", -14.0
        hands = [(-19.0, 7.0, 3.0), (19.0, 7.0, 3.0)]
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        m.ball((side * 6.4, 2.6 + up, z + 1.6), (4.2, 2.8, 5.2), ICE_PLAIN)
    with m.push((0, 5.0 - drop + bounce * 1.2, 0), (lean, 0, roll)):
        height = 13.0 * squash
        m.box((0, height + 0.6, 0), (14.4 / math.sqrt(squash), height, 11.6), ICE, round=4.2)
        for hand, side in zip(hands, (-1, 1)):
            m.limb((side * 13.0, height - 1, 0), (hand[0], height + hand[1], hand[2]), 2.8, 3.2, ICE_PLAIN, blend=2)
        eyes(m, 5.4, height + 3.0, 11.6, mood, spread=0.1)
        _cheeks(m, 9.4, height - 1.6, 11.6, 0.1)
        mouth = {"hurt": [".kkk.", "krrrk", "kkkkk"], "dizzy": ["k.k.k", ".k.k."]}.get(mood, [".kkk.", "k...k"])
        m.stamp((0, height - 3.4, 11.8), mouth, {"k": "#120d18", "r": "#c94d7d"}, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ estalactite


def icicle(clip, t):
    """Pingo de gelo de ponta torta, que dá o bote de cabeça."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 5.0, 3.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    mood, lean, roll, drop, curl = "angry", 0.0, 0.0, 0.0, 1.0
    hands = [(-13.0, 6.0, 4.0), (13.0, 6.0, 4.0)]
    stretch = 1.0
    if clip == "idle":
        curl = 1.0 + wave * 0.2
    elif clip == "walk":
        roll, curl = sway * 6.0, 1.0 - sway * 0.5
        hands = [(-13.0, 6.0, 4.0 - sway * 5), (13.0, 6.0, 4.0 + sway * 5)]
    elif clip == "windup":
        drop, curl, stretch, lean = 2.0, 1.5 + wave * 0.2, 0.9, -10.0
        hands = [(-14.0, 17.0, 3.0), (14.0, 17.0, 3.0)]
    elif clip == "lunge":
        lean, curl, stretch = 74.0, 0.0, 1.25
        hands = [(-12.0, 3.0, -4.0), (12.0, 3.0, -4.0)]
        lz, rz, ll, rl = -16.0, -13.0, 5.0 + wave, 5.0 - wave
    elif clip == "recover":
        mood, roll, curl = "tired", wave * 5.0, 1.6
        hands = [(-12.0, 2.0, 5.0), (12.0, 2.0, 5.0)]
    elif clip == "hit":
        mood, lean, curl = "hurt", -16.0, 0.4
        hands = [(-15.0, 14.0, 4.0), (15.0, 14.0, 4.0)]
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        m.ball((side * 5.0, 2.4 + up, z + 1.4), (3.7, 2.5, 4.6), ICE_PLAIN)
    with m.push((0, 4.0 - drop + bounce * 1.2 + (7.0 if clip == "lunge" else 0), 0), (lean, 0, roll)):
        m.ball((0, 7.0, 0), (11.2, 9.0, 9.6), ICE_PLAIN)
        m.limb((0, 9.0, 0), (0, 21.0 * stretch, -0.5), 9.6, 6.4, ICE_PLAIN, blend=4)
        tip = (curl * 5.0, 33.0 * stretch - curl * 1.5, -1.0)
        m.limb((0, 21.0 * stretch, -0.5), tip, 6.2, 2.6, ICE_PLAIN, blend=4)
        m.limb(tip, (tip[0] + curl * 6.0, tip[1] + 3.0 - curl * 4.0 + (1 - min(1, curl)) * 7.0, -1.0), 2.6, 0.7, ICE_PLAIN, blend=2)
        for ring in (17.5, 24.0):
            m.ring((0, ring * stretch, -0.4), (7.6 if ring < 20 else 5.4), 0.9, Material("ice", shift=-0.10), rot=(6, 0, 5))
        for hand, side in zip(hands, (-1, 1)):
            m.limb((side * 9.0, 9.0, 0.6), hand, 2.8, 2.6, ICE_PLAIN, blend=2)
        eyes(m, 4.4, 13.0, 8.8, mood, spread=0.3)
        _cheeks(m, 7.6, 9.4, 8.0, 0.4)
        m.stamp((0, 8.4, 9.6), [".kkk.", "k...k"] if mood != "hurt" else [".kk.", "krrk", ".kk."], {"k": "#120d18", "r": "#c94d7d"}, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ cobra


def _scales(local, _model, _part):
    x, y, z = local.T
    mark = np.sin(y * 1.1) * np.sin(np.arctan2(x, z) * 5) > 0.55
    return {}, np.where(mark, -0.14, 0.0).astype(np.float32)


SNAKE = Material("green", shift=-0.10, gloss=0.35, paint=_scales)
BELLY = stripes("tan", 1.5, 0.55, 0.14, 0.12, contrast=0.8)


def _tube(m, points, radii, material, blend=2.0):
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        m.limb(a, b, ra, rb, material, blend=blend)


def snake(clip, t):
    """Naja enrolada, que estica o pescoço no bote."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    hood, rear, ahead, mood, mouth, sway = 1.0, 1.0, 0.0, "glare", 0.0, wave * 1.2
    if clip == "walk":
        sway = wave * 3.0
    elif clip == "windup":
        hood, rear, ahead, sway = 1.7, 1.18, -6.0, wave * 0.6
    elif clip == "lunge":
        hood, rear, ahead, mouth = 0.8, 0.62, 21.0 + wave * 2, 3.0
    elif clip == "recover":
        hood, rear, ahead, mood = 0.7, 0.66, 8.0, "tired"
        mouth = 0.8
    elif clip == "hit":
        hood, rear, ahead, mood, mouth = 0.8, 0.92, -9.0, "hurt", 1.4
    # Rolo no chão, em espiral.
    points, radii = [], []
    for i in range(23):
        a = i / 22 * TAU * 1.85 + 0.6
        r = 15.0 - i * 0.42
        points.append((math.cos(a) * r, 3.4 + i * 0.13 + 0.4 * math.sin(a * 2 + turn), math.sin(a) * r * 0.86 - 1))
        radii.append(1.2 + min(i, 8) * 0.40)
    _tube(m, points, radii, SNAKE, 1.0)
    start = np.array(points[-1])
    neck = [start, np.array([start[0] * 0.3, 11.0, 0.0]), np.array([sway * 0.6, 20.0 * rear, 1.0 + ahead * 0.35]), np.array([sway, 29.0 * rear, 4.0 + ahead])]
    _tube(m, neck, [4.6, 5.0, 4.8, 4.2], SNAKE, 2.0)
    top = neck[-1]
    # Capelo.
    m.ball((sway * 0.8, 24.0 * rear, 1.2 + ahead * 0.7), (5.0 + 5.6 * hood, 8.4, 3.2), SNAKE, rot=(-14 + ahead * 1.6, 0, 0), blend=3)
    m.ball((sway * 0.7, 21.0 * rear, 4.6 + ahead * 0.62), (3.6 + hood, 8.6, 2.6), BELLY, rot=(-10 + ahead * 1.6, 0, 0))
    m.ball((sway * 0.2, 10.4, 4.4), (3.8, 6.0, 2.8), BELLY)
    with m.push(tuple(top), (6 if mouth < 2 else -6, 0, sway * 1.5)):
        m.ball((0, 2.0, 0.6), (7.4, 5.6, 7.0), SNAKE)
        m.ball((0, 0.8, 6.6), (5.4, 3.6, 5.0), SNAKE, blend=3)
        if mouth:
            m.ball((0, -2.4 - mouth * 0.5, 6.4), (4.4, 1.2 + mouth * 0.8, 4.8), MOUTH)
            m.ball((0, -3.6 - mouth * 1.1, 5.6), (4.2, 1.5, 4.8), BELLY)
            for side in (-1, 1):
                m.limb((side * 2.6, -1.4, 9.8), (side * 2.4, -4.6, 9.8), 0.9, 0.4, FANG)
        elif t < 0.5:
            m.limb((0, -1.2, 11.0), (0, -2.2, 15.0), 0.7, 0.6, Material("red", shift=0.1))
        eyes(m, 4.6, 4.0, 5.0, mood, None, spread=0.5, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ morcego

BAT = Material("purple", shift=-0.06)
BAT_DARK = Material("purple", shift=-0.18)
MEMBRANE = Material("purple", shift=0.24, contrast=0.8)


def bat(clip, t):
    """Morcego roxo de asas claras. A origem fica no ar, no meio do corpo."""
    turn = t * TAU
    flap = math.sin(turn)
    m = figure(1.0)
    lean, mood, mouth, spread = 10.0, "glare", 1.0, 1.0
    if clip == "windup":
        flap, spread, lean = 1.1 + math.sin(turn) * 0.15, 0.62, -10.0
    elif clip == "lunge":
        flap, lean, mouth = -0.5 + math.sin(turn) * 0.5, 44.0, 2.4
    elif clip == "recover":
        flap, mood = math.sin(turn) * 0.6 - 0.5, "tired"
    elif clip == "hit":
        flap, mood, lean, mouth = -1.0, "hurt", -18.0, 1.6
    with m.push((0, 13.0 - flap * 1.6, 0), (lean, 0, 0)):
        m.ball((0, 0, 0), (7.0, 7.4, 6.2), BAT)
        m.ball((0, -1.4, 3.4), (4.6, 4.8, 3.4), Material("purple", shift=0.14))
        for side in (-1, 1):
            # Asa em dois dedos com a membrana entre eles.
            shoulder = np.array([side * 5.4, 3.0, -1.0])
            wrist = shoulder + np.array([side * 9.0 * spread, 8.0 * flap, -1.0])
            tip = wrist + np.array([side * 11.0 * spread, 7.0 * flap - 3.0, -1.5])
            low = wrist + np.array([side * 3.4 * spread, -10.0 + flap * 2.0, -1.0])
            inner = shoulder + np.array([side * 1.6, -8.0, -1.0])
            m.limb(shoulder, wrist, 1.7, 1.4, BAT_DARK)
            m.limb(wrist, tip, 1.4, 0.7, BAT_DARK)
            m.limb(wrist, low, 1.1, 0.7, BAT_DARK)
            for k in range(1, 9):
                u = k / 9
                a, b = wrist * (1 - u) + tip * u, low * (1 - u) + tip * u
                m.limb(a, a * 0.12 + b * 0.88, 0.95, 0.8, MEMBRANE)
                a, b = shoulder * (1 - u) + wrist * u, inner * (1 - u) + low * u
                b = b + np.array([0, math.sin(u * math.pi) * 2.4, 0])
                m.limb(a, b, 0.95, 0.8, MEMBRANE)
            m.limb((side * 2.4, -6.0, 0.6), (side * 2.6, -9.4, 1.4), 1.3, 0.9, BAT_DARK)
        with m.push((0, 6.4, 2.4), (-lean * 0.7, 0, 0)):
            m.ball((0, 2.0, 0), (8.0, 7.0, 6.8), BAT)
            for side in (-1, 1):
                with m.push((side * 5.2, 7.0, -0.6), (0, 0, side * (-20 if mood != "hurt" else 24))):
                    m.cylinder((0, 3.6, 0), 3.7, 5.4, BAT, top=0.5, round=0.5, blend=1.5)
                    m.cylinder((0, 3.0, 1.3), 2.3, 3.9, Material("pink", shift=-0.05), top=0.4, round=0.3)
            m.ball((0, -0.4, 5.6), (3.2, 2.2, 2.2), BAT, blend=2)
            if mouth:
                m.ball((0, -2.6 - mouth * 0.3, 5.0), (2.8, 0.8 + mouth * 0.6, 1.9), MOUTH)
                for side in (-1, 1):
                    m.limb((side * 1.8, -1.8, 6.6), (side * 1.7, -4.4, 6.6), 0.8, 0.35, FANG)
            eyes(m, 3.9, 2.8, 5.8, mood, None, spread=0.36, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ macaco

MONKEY = Material("brown", shift=-0.02)
MONKEY_SKIN = Material("tan", shift=0.02)
COCONUT = Material("brown", shift=-0.16)
MONKEY_EYE = {"k": "#120d18", "w": "#ffffff"}


def monkey(clip, t):
    """Macaco que joga coco."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(0.98)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 6.0, 3.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    drop, lean, mood, mouth, ball = 0.0, 4.0, "angry", 0.0, False
    left, right = (-11.0, 0.0, 4.0), (11.0, 0.0, 4.0)
    if clip == "walk":
        left, right = (-11.0, 1.0, 4.0 - sway * 6), (11.0, 1.0, 4.0 + sway * 6)
    elif clip == "throw_windup":
        lean, ball = -10.0, True
        left, right = (-5.6, 25.0 + wave, 0.0), (5.6, 25.0 + wave, 0.0)
        drop = 1.5
    elif clip == "throw":
        lean, mouth = 22.0, 1.4
        left, right = (-6.0, 7.0, 15.0), (6.0, 7.0, 15.0)
        lz, rz = 5.0, -5.0
    elif clip == "recover":
        drop, mood, lean = 1.6, "tired", 10.0
    elif clip == "hit":
        lean, mood, mouth = -16.0, "hurt", 1.4
        left, right = (-15.0, 12.0, 3.0), (15.0, 12.0, 3.0)
    hip = 9.4 - drop + (bounce * 1.4 - 0.7 if clip == "walk" else 0)
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        leg(m, (side * 4.0, hip, 0), (side * 5.0, 2.2 + up, z), 3.4, MONKEY, MONKEY_SKIN, foot_size=(3.6, 2.2, 5.0), bend=2.6)
    with m.push((0, hip, 0), (lean, sway * 6, 0)):
        m.ball((0, 5.0, 0), (7.2, 8.2, 6.4), MONKEY)
        m.ball((0, 4.6, 3.6), (4.8, 6.0, 3.6), MONKEY_SKIN)
        # Rabo em caracol.
        points, radii = [(0, 0, -5.0)], [1.7]
        for i in range(9):
            a = -0.6 + i * 0.62 + wave * 0.12
            r = 6.0 - i * 0.42
            points.append((9.0 + math.cos(a) * r + (1 - i / 8) * -2, 8.0 + math.sin(a) * r, -9.0))
            radii.append(1.7 - i * 0.04)
        _tube(m, points, radii, MONKEY, 1.0)
        ends = []
        for hand, side in ((left, -1), (right, 1)):
            ends.append(arm(m, (side * 5.6, 10.0, 0), hand, 8.0, 8.0, 2.8, MONKEY, (side * 1.0, -0.4, -0.5), hand_r=(2.9, 2.8, 2.9), paw=MONKEY_SKIN))
        if ball:
            middle = (ends[0] + ends[1]) / 2
            m.ball((middle[0], middle[1] + 4.0, middle[2]), 6.2, COCONUT)
            m.stamp((middle[0], middle[1] + 5.0, middle[2] + 5.6), ["k.k", ".k."], {"k": "#120d18"}, depth=6)
        with m.push((0, 17.6, 1.6), (-lean * 0.75, 0, sway * 2)):
            m.ball((0, 2.6, 0), (10.0, 9.6, 8.8), MONKEY)
            m.ball((0, 11.6, 0.6), (2.6, 2.8, 2.6), MONKEY, blend=3)
            for side in (-1, 1):
                m.ball((side * 10.6, 2.4, -0.6), (4.0, 4.4, 2.2), MONKEY)
                m.ball((side * 10.8, 2.4, 1.0), (2.5, 2.9, 1.6), MONKEY_SKIN)
                m.ball((side * 3.4, 4.4, 5.8), (4.0, 3.9, 3.4), MONKEY_SKIN)
            m.ball((0, -1.6, 6.6), (6.0, 4.4, 4.2), MONKEY_SKIN, blend=2)
            m.stamp((0, 1.0, 9.8), ["k.k"], {"k": "#3a2228"}, depth=5)
            if mouth:
                m.ball((0, -3.4 - mouth * 0.4, 9.4), (3.0, 0.8 + mouth, 1.8), MOUTH)
            else:
                m.stamp((0, -2.8, 10.4), ["k...k", ".kkk."], {"k": "#3a2228"}, depth=5)
            eyes(m, 3.8, 4.8, 8.8, mood, MONKEY_EYE, spread=0.2, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ tatu


def _plates(local, _model, _part):
    z, y = local[:, 2], local[:, 1]
    line = np.abs((z + 40) % 4.4 - 2.2) < 0.62
    return {}, np.where(line & (y > -3), -0.24, 0.0).astype(np.float32)


PLATES = Material("iron", shift=0.12, gloss=0.35, paint=_plates)
PLATE_EDGE = Material("iron", shift=0.02)
SKIN = Material("tan", shift=0.02)
ARMADILLO_EYE = {"k": "#120d18", "w": "#ffffff"}


def armadillo(clip, t):
    """Tatu de placas de pedra, de quatro."""
    turn = t * TAU
    wave = math.sin(turn)
    walking = clip in ("walk", "lunge")
    m = figure(1.0)
    drop = 2.4 if clip == "hit" else 0.0
    mood = "hurt" if clip == "hit" else "tired" if clip == "recover" else "angry"
    bob = abs(math.cos(turn)) * 1.0 if walking else wave * 0.3
    for z, phase in ((7.0, 0.0), (-7.0, 0.5)):
        for side in (-1, 1):
            step = turn + phase * TAU + (math.pi if side > 0 else 0)
            dz, up = (math.sin(step) * 4.0, max(0.0, math.cos(step)) * 2.4) if walking else (0, 0)
            m.limb((side * 7.0, 8.0 - drop, z), (side * 7.4, 2.4 + up, z + dz), 3.0, 2.6, SKIN)
            m.ball((side * 7.4, 1.9 + up, z + dz + 1.6), (3.0, 2.0, 3.6), SKIN)
    with m.push((0, 8.6 - drop + bob, 0)):
        m.ball((0, 3.0, 0), (11.8, 10.4, 14.4), PLATES)
        m.ring((0, -1.0, 0), 11.6, 1.6, PLATE_EDGE)
        m.limb((0, 0, -13.0), (2.0 + wave, -4.4, -21.0), 2.8, 0.9, SKIN, blend=1)
        with m.push((0, -0.6 - drop * 0.6, 14.0), (8 + drop * 4, 0, wave * 2 if walking else 0)):
            m.ball((0, 1.6, 0), (6.4, 5.6, 6.0), SKIN)
            m.ball((0, 4.4, -1.0), (6.0, 4.0, 5.4), PLATES)
            m.ball((0, -0.4, 5.6), (3.6, 3.0, 5.0), SKIN, blend=2.5)
            m.ball((0, 0.4, 10.4), (1.7, 1.4, 1.2), Material("pink", shift=-0.05))
            for side in (-1, 1):
                m.ball((side * 5.0, 7.0, -2.0), (2.0, 4.0, 1.6), SKIN, rot=(0, 0, side * -16))
            eyes(m, 4.0, 2.6, 4.4, mood, ARMADILLO_EYE, spread=0.5, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ bolha de lava

LAVA = Material("fire", gloss=0.4, shift=-0.02, contrast=0.9)
CRUST = Material("brown", shift=-0.16)
FLAMES = [Material("fire", glow=g) for g in (0.42, 0.62, 0.86)]


def lava(clip, t):
    """Bolha de lava com casca de pedra e a cabeça em chamas."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    squash, lean, mood = 1.0 + wave * 0.04, 0.0, "angry"
    if clip == "walk":
        squash, lean = 1.0 + math.sin(turn * 2) * 0.10, 8.0 + wave * 4.0
    elif clip == "hit":
        squash, lean, mood = 0.82, -16.0, "hurt"
    wide = 1.0 / math.sqrt(squash)
    m.ball((0, 2.4, 0), (15.4 * wide, 3.4, 13.0 * wide), LAVA)
    for i in range(5):
        a = i / 5 * TAU + 0.4
        m.ball((math.cos(a) * 13.0 * wide, 1.6, math.sin(a) * 10.6), (4.4 + math.sin(turn + i * 2), 2.4, 4.0), LAVA, blend=3)
    with m.push((0, 2, 0), (lean, 0, wave * 3.0)):
        m.ball((0, 10.0 * squash, 0), (12.6 * wide, 12.0 * squash, 11.4 * wide), LAVA, blend=5)
        # Placas de casca em volta e atrás, com a lava aparecendo entre elas.
        for angle, y, size in ((150, 14, 5.4), (205, 9, 5.6), (264, 14, 4.8), (96, 9, 4.8)):
            a = math.radians(angle)
            m.ball((math.sin(a) * 10.4 * wide, y * squash, math.cos(a) * 9.4 * wide), (size, size * 0.8, size), CRUST)
        m.ball((0, 19.6 * squash, -1.4), (8.6 * wide, 4.0, 7.8 * wide), CRUST)
        # Cabelo de fogo.
        for i, (x, z, h) in enumerate(((0, 0, 17), (-5, -1, 11), (5, -1, 12), (-2.4, 3, 10), (3, -4, 11))):
            sway = math.sin(turn + i * 1.9) * 2.6 - lean * 0.12
            top = 20.0 * squash + h * (0.86 + 0.14 * math.sin(turn * 2 + i))
            hot = FLAMES[i % 2]
            m.limb((x, 19.0 * squash, z), (x * 1.2 + sway * 0.4, (19.0 * squash + top) / 2, z), 4.0, 3.2, hot, blend=1.5)
            m.limb((x * 1.2 + sway * 0.4, (19.0 * squash + top) / 2, z), (x * 0.9 + sway * 1.3, top, z - 1), 3.2, 0.7, hot, blend=1.5)
        m.limb((0, 19.0 * squash, 4), (math.sin(turn + 1) * 1.2, 27.0 * squash, 4), 3.0, 0.7, FLAMES[2])
        eyes(m, 5.2, 12.4 * squash, 10.8 * wide, mood, spread=0.25)
        mouth = [".kkk.", "krrrk", ".kkk."] if mood == "hurt" else ["kkkkkkk", "kwkwkwk", ".kkkkk."]
        m.stamp((0, 6.4 * squash, 11.6 * wide), mouth, {"k": "#120d18", "w": "#fff5b4", "r": "#a92c22"}, depth=7)
    m.pop()
    return m
