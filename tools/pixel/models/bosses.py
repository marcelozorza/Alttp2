"""Os nove chefes. Grandes, com pose de ameaça. O que muda entre as fases de
um chefe é o material (casca de gelo, armadura, fogo), nunca a silhueta dos
golpes, para o jogador ler o ataque do mesmo jeito em todas."""

import math

import numpy as np

from ..sdf import Material
from .common import arm, eyes, figure, gait, joint, leg

TAU = math.tau
MOUTH = Material("red", shift=-0.16, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.2)
NOSE = Material("nose", gloss=0.9)
GOLD = Material("gold", gloss=0.7, shift=0.03)
STEEL = Material("steel", gloss=0.8, shift=0.02)
IRON = Material("iron", gloss=0.5, shift=0.06)
DARK_IRON = Material("iron", gloss=0.3, shift=-0.10)
WOOD = Material("wood", shift=-0.05)
RED = Material("red", shift=-0.04)
GLOW = Material("fire", glow=0.72)
RED_EYE = {"y": "#f27057", "k": "#120d18"}


def _cracks(ramp, shift, gloss=0.2, scale=0.30, drop=0.24, contrast=1.0):
    """Pedra ou gelo com rachaduras finas."""

    def paint(_local, model, _part):
        x, y, z = model.T
        wave = np.sin(x * scale + np.sin(y * scale * 1.7) * 2.0) + np.sin(z * scale * 1.2 + y * scale) * 0.6
        return {}, np.where(np.abs(wave) < 0.09, -drop, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, gloss=gloss, paint=paint, contrast=contrast)


STONE = _cracks("iron", 0.16)
ICE = _cracks("ice", 0.12, 0.6, 0.26, -0.18, 0.9)
THICK_ICE = _cracks("blue", 0.10, 0.9, 0.24, -0.16)


# ---------------------------------------------------------------- caranguejo

CRAB_BODY = Material("red", shift=-0.20)
CRAB_LIMB = Material("red", shift=-0.14)


def _shell_paint(local, _model, _part):
    x, y, z = local.T
    a = np.arctan2(x, z)
    ridge = np.cos(a * 7 + np.sin(y * 0.3) * 0.5) > 0.90
    band = np.abs((y + 60) % 9.0 - 4.5) < 0.6
    return {}, np.where(ridge | band, -0.10, 0.0).astype(np.float32)


CRAB_SHELLS = {
    "shell": Material("ice", shift=0.12, gloss=0.7, paint=_shell_paint, contrast=0.95),
    "thick": Material("blue", shift=0.06, gloss=1.0, paint=_shell_paint),
    "core": Material("red", shift=0.05, gloss=0.6, paint=_shell_paint),
}


def crab(clip, t, skin="shell"):
    """Eremita de casca espinhuda. A casca é de gelo, de gelo grosso ou nua."""
    turn = t * TAU
    wave = math.sin(turn)
    shell = CRAB_SHELLS[skin]
    m = figure(1.34)
    drop, tilt, mood = 0.0, 0.0, "dot"
    left, right, gape = (-27.0, 9.0, 20.0), (27.0, 9.0, 20.0), 0.35
    moving = clip in ("walk", "charge")
    if clip == "walk":
        left, right = (-27.0, 10.0 + wave * 2, 20.0), (27.0, 10.0 - wave * 2, 20.0)
    elif clip == "slam_windup":
        left, right, gape, tilt, mood = (-33.0, 46.0 + wave, 8.0), (33.0, 46.0 + wave, 8.0), 0.9, -9.0, "angry"
    elif clip == "slam":
        left, right, gape, drop, tilt, mood = (-22.0, 5.0, 30.0), (22.0, 5.0, 30.0), 0.1, 5.0, 10.0, "angry"
    elif clip == "charge_windup":
        left, right, gape, drop, mood = (-31.0, 18.0, 6.0), (31.0, 18.0, 6.0), 0.8, 4.0 + wave, "angry"
        tilt = -8.0
    elif clip == "charge":
        left, right, gape, tilt, mood = (-19.0, 13.0, 33.0), (19.0, 13.0, 33.0), 0.6, 12.0, "angry"
    elif clip == "recover":
        left, right, gape, drop, mood = (-26.0, 5.0, 21.0), (26.0, 5.0, 21.0), 0.1, 6.0 + wave * 0.8, "dizzy"
    bob = abs(math.cos(turn)) * 1.6 if moving else 0.0
    for side in (-1, 1):
        for i, z in enumerate((9.0, -1.0, -11.0)):
            step = turn * (2 if clip == "charge" else 1) + i * 2.1 + (math.pi if side > 0 else 0)
            dz, up = (math.sin(step) * 4.5, max(0.0, math.cos(step)) * 4.0) if moving else (0.0, 0.0)
            hip = (side * 15.0, 13.0 - drop * 0.5, z * 0.8)
            foot = (side * 31.0, 1.4 + up, z * 1.25 + dz)
            knee = (side * 27.0, 17.0 - drop + up, z * 1.1 + dz * 0.6)
            m.limb(hip, knee, 3.6, 3.0, CRAB_LIMB)
            m.limb(knee, foot, 3.0, 1.1, CRAB_LIMB)
    with m.push((0, 13.0 - drop + bob, 0), (tilt, 0, wave * 1.5 if clip == "walk" else 0)):
        m.ball((0, 0, 4.0), (21.0, 9.0, 19.0), CRAB_BODY)
        # Casca em cúpula, com aba e espinhos.
        m.ball((0, 14.0, -3.0), (27.0, 25.0, 23.0), shell)
        m.ring((0, 6.0, -2.0), 23.0, 4.0, shell, blend=3)
        spikes = [(0, 40.0, -3.0, 11.0)]
        spikes += [(math.sin(a) * 17.0, 31.0, -3.0 + math.cos(a) * 14.0, 8.0) for a in (0.8, 2.3, 4.0, 5.5)]
        spikes += [(math.sin(a) * 25.0, 17.0, -3.0 + math.cos(a) * 21.0, 6.5) for a in (1.4, 2.6, 3.7, 4.9)]
        center = np.array([0, 14.0, -3.0])
        for x, y, z, size in spikes:
            p = np.array([x, y, z])
            out = (p - center) / np.linalg.norm(p - center)
            m.limb(p - out * 4.0, p + out * size * 0.75, size * 0.42, 0.7, shell, blend=1.5)
        for side in (-1, 1):
            m.limb((side * 6.0, 1.0, 20.0), (side * 6.6, 9.0, 23.0), 2.6, 2.4, CRAB_LIMB)
            m.ball((side * 6.8, 11.6, 24.0), 4.6, Material("fur", shift=0.16))
        eyes(m, 7.0, 11.6, 27.6, {"angry": "angry", "dizzy": "dizzy"}.get(mood, "dot"), spread=0.12, depth=9)
        m.stamp((0, -1.0, 22.6), ["k.k.k", ".k.k."], {"k": "#120d18"}, depth=7)
    m.pop()
    for hand, side in ((left, -1), (right, 1)):
        hand = np.array(hand, float) - np.array([0, drop * 0.2, 0])
        m.limb((side * 17.0, 13.0 - drop, 11.0), hand + np.array([side * 2.0, -2.0, -8.0]), 4.0, 4.4, CRAB_LIMB)
        with m.push(tuple(hand), (-20 if hand[1] < 30 else -70, side * -16, side * 8)):
            m.ball((0, 0, 0), (8.6, 7.2, 9.4), shell)
            with m.push((side * 2.4, 1.0, 6.0), (-gape * 34, 0, 0)):
                m.limb((0, 0, 0), (0, 1.6, 12.0), 5.0, 1.2, shell, blend=2)
            with m.push((side * -2.0, -2.0, 6.0), (gape * 26, 0, 0)):
                m.limb((0, 0, 0), (0, 0.6, 9.4), 3.6, 1.0, shell, blend=2)
    m.pop()
    return m


# ------------------------------------------------------------------ cães

COAT = Material("coat", shift=-0.23, contrast=0.85)
TAN = Material("orange", shift=-0.12, contrast=0.9)
FAWN = Material("orange", shift=-0.02, contrast=0.95)
FAWN_LIGHT = Material("bone", shift=-0.02)
MASK = Material("coat", shift=0.02)
COLLAR = Material("red", shift=0.06, gloss=0.3)

HOUNDS = {
    # nome: (pelo, pontas, peito, focinho, olho)
    "stone": (STONE, STONE, STONE, STONE, {"y": "#b2b7cb"}),
    "ice": (ICE, ICE, ICE, ICE, {"y": "#ffffff"}),
    "rottweiler": (COAT, TAN, TAN, TAN, {}),
    "mastiff": (FAWN, FAWN_LIGHT, FAWN_LIGHT, MASK, {}),
}


def _hound_head(m, at, rot, looks, mood, mouth, collar, floppy=True):
    coat, points, _chest, muzzle, eye = looks
    with m.push(at, rot):
        m.ball((0, 0, 0), (12.6, 11.4, 11.6), coat)
        for side in (-1, 1):
            m.ball((side * 7.2, -4.0, 6.0), (6.0, 6.4, 6.6), muzzle, blend=2)
            m.ball((side * 4.8, 6.0, 9.0), (2.4, 1.6, 1.6), points)
            if floppy:
                with m.push((side * 10.4, 6.4, -2.0), (10, 0, side * 30)):
                    m.ball((side * 1.4, -4.4, 1.0), (3.6, 8.0, 5.4), muzzle if muzzle is MASK else coat)
            else:
                with m.push((side * 7.6, 9.0, -2.0), (-6, 0, side * -16)):
                    m.cylinder((0, 5.0, 0), 5.0, 7.0, coat, top=0.6, round=0.6, blend=2)
                    m.cylinder((0, 4.2, 1.8), 3.0, 5.0, points, top=0.4, round=0.4)
        m.ball((0, -4.4, 11.6), (8.8, 7.0, 8.0), muzzle, blend=3)
        m.ball((0, -0.4, 18.6), (3.6, 2.8, 2.4), NOSE if coat not in (STONE, ICE) else coat)
        if mouth:
            m.ball((0, -9.0 - mouth * 0.5, 11.0), (6.2, 1.6 + mouth, 6.4), MOUTH)
            m.ball((0, -11.0 - mouth * 1.3, 9.8), (6.6, 2.6, 6.8), muzzle)
            for side in (-1, 1):
                m.limb((side * 4.4, -7.4, 15.4), (side * 4.2, -11.4, 15.6), 1.4, 0.5, FANG)
                m.limb((side * 5.0, -10.0 - mouth, 14.0), (side * 5.0, -7.0 - mouth, 14.4), 1.2, 0.5, FANG)
        else:
            m.stamp((0, -7.4, 18.8), ["k.....k", ".kkkkk.", "..w.w.."], {"k": "#120d18", "w": "#fffbec"}, depth=7)
        eyes(m, 5.6, 2.8, 10.6, mood, eye, spread=0.34, depth=8)


def hound(clip, t, looks="rottweiler", heads=1, collar="red", armor=None, ember=False):
    """Cão de guarda enorme, de quatro, com uma ou três cabeças."""
    turn = t * TAU
    wave = math.sin(turn)
    parts = HOUNDS[looks]
    coat, points, chest, _muzzle, _eye = parts
    m = figure(1.3 if heads == 3 else 1.42)
    drop, pitch, mood, mouth = 0.0, 0.0, "glare", 0.0
    front, back, lift = 0.0, 0.0, 0.0
    neck, nod = 1.0, 0.0
    walking = clip == "walk"
    running = clip == "charge"
    if clip == "slam_windup":
        # Empinado nas patas de trás.
        pitch, lift, mouth, neck = -48.0, 6.0, 3.0, 1.0
    elif clip == "slam":
        drop, pitch, mouth, front = 9.0, 9.0, 2.0, 7.0
    elif clip == "charge_windup":
        drop, pitch, mouth, back = 7.0 + wave, 7.0, 2.4 + wave * 0.6, -4.0
    elif clip == "charge":
        mouth, pitch = 3.0, math.sin(turn) * 7.0
    elif clip == "recover":
        mood, mouth, nod, drop = "tired", 2.2 + wave * 0.6, 16.0, 2.5 + wave * 0.8
    elif clip == "stunned":
        mood, drop, nod = "dizzy", 17.0, 16.0
    if clip == "stunned":
        pitch, neck = 0.0, 0.35
    hip_y = 31.0 - drop
    bob = abs(math.cos(turn)) * 1.6 if walking else math.cos(turn) * 3.0 if running else 0.0
    # Patas de trás no chão; as da frente seguem o tronco quando ele empina.
    for side in (-1, 1):
        step = turn + (math.pi if side > 0 else 0)
        if clip == "stunned":
            m.limb((side * 10.0, 13.0, -20.0), (side * 14.0, 5.0, -8.0), 9.0, 6.0, coat, blend=3)
            m.ball((side * 14.6, 3.6, -1.0), (5.0, 3.6, 7.0), points)
            m.limb((side * 10.0, 12.0, 12.0), (side * 13.0, 4.4, 28.0), 7.0, 4.6, coat, blend=3)
            m.ball((side * 13.4, 3.8, 32.0), (5.4, 3.8, 6.4), points)
            continue
        dz, up = 0.0, 0.0
        if walking:
            dz, up = math.sin(step) * 9.0, max(0.0, math.cos(step)) * 5.0
        elif running:
            dz, up = math.sin(turn + side * 0.4) * 17.0, max(0.0, math.cos(turn)) * 7.0
        hip = np.array([side * 9.0, hip_y + bob, -20.0])
        foot = np.array([side * 11.0, 4.0 + up, -23.0 + dz + back])
        knee = (hip + foot) / 2 + np.array([side * 1.0, 1.0, 5.0])
        m.limb(hip, knee, 9.4, 6.0, coat, blend=4)
        m.limb(knee, foot, 5.8, 4.6, points, blend=2)
        m.ball((foot[0], foot[1] - 0.6, foot[2] + 3.0), (5.4, 3.6, 7.0), points, blend=1)
    m.push((0, hip_y + bob, -20.0), (pitch, 0, 0))
    m.ball((0, 1.0, 0), (13.0, 12.6, 13.0), coat)
    m.limb((0, 1.0, 0), (0, 3.0, 24.0), 12.4, 14.0, coat, blend=6)
    m.ball((0, 4.0, 29.0), (17.4, 16.6, 14.6), coat, blend=5)
    for side in (-1, 1):
        m.ball((side * 11.0, 5.0, 30.0), (8.0, 10.6, 9.6), coat, blend=3)
    m.ball((0, -3.0, 38.0), (9.0, 10.0, 7.6), chest, blend=1)
    with m.push((0, 8.0, -10.0), (-30 - 10 * neck, wave * 18, 0)):
        m.limb((0, 0, 0), (0, 1.0, -9.0), 3.6, 2.2, coat, blend=2)
        if looks == "mastiff":
            m.limb((0, 1.0, -9.0), (0, 5.0, -20.0), 2.4, 1.2, coat, blend=1)
    if clip != "stunned":
        for side in (-1, 1):
            step = turn + (0 if side > 0 else math.pi)
            shoulder = np.array([side * 10.0, -1.0, 30.0])
            if clip == "slam_windup":
                foot = np.array([side * 13.0, -13.0 + wave * side, 47.0])
                bend = np.array([side * 2.0, -6.0, 4.0])
            else:
                dz, up = 0.0, 0.0
                if walking:
                    dz, up = math.sin(step) * 9.0, max(0.0, math.cos(step)) * 5.0
                elif running:
                    dz, up = math.sin(turn + 2.4 + side * 0.4) * 17.0, max(0.0, math.cos(turn + 2.4)) * 7.0
                p = math.radians(pitch)
                down = -(hip_y + bob) + 4.0 + up
                z = 32.0 + dz + front
                foot = np.array([side * (12.0 + front * 0.6), down * math.cos(p) + z * math.sin(p), z * math.cos(p) - down * math.sin(p)])
                bend = np.array([side * 1.0, 0, -3.4])
            knee = (shoulder + foot) / 2 + bend
            m.limb(shoulder, knee, 8.4, 5.8, coat, blend=4)
            m.limb(knee, foot, 5.6, 4.6, points, blend=2)
            m.ball((foot[0], foot[1] - 0.6, foot[2] + 3.0), (5.6, 3.7, 7.0), points, blend=1)
            for k in (-1, 0, 1):
                m.limb((foot[0] + k * 2.8, foot[1] - 1.4, foot[2] + 8.6), (foot[0] + k * 3.0, foot[1] - 2.6, foot[2] + 10.6), 1.1, 0.5, CLAW)
            if armor:
                m.ball((side * 13.6, 6.0, 30.0), (6.6, 8.6, 9.6), armor)
                m.ball((side * 17.6, 10.0, 30.0), 2.4, GOLD)
    if armor:
        m.ball((0, 0.0, 39.0), (12.4, 11.6, 8.0), armor)
        m.box((0, 15.0, 14.0), (9.0, 2.4, 13.0), armor, round=1.6)
        m.ball((0, 1.0, 46.6), (3.4, 4.4, 2.0), GOLD)
    if ember:
        m.ball((0, -1.0, 43.4), (6.6, 7.4, 4.0), GLOW)
        for side in (-1, 1):
            m.limb((side * 5.0, 4.0, 43.0), (side * 11.0, 11.0, 36.0), 1.4, 0.8, GLOW)
            m.limb((side * 5.0, -5.0, 42.0), (side * 10.0, -10.0, 36.0), 1.4, 0.8, GLOW)
    spots = [(0.0, 0.0)] if heads == 1 else [(-1.0, -38.0), (1.0, 38.0), (0.0, 0.0)]
    for lane, yaw in spots:
        sway = math.sin(turn + lane * 1.9) * (1.4 if clip != "charge" else 0.6)
        base = np.array([lane * 10.0, 9.0, 36.0])
        up = 20.0 * neck + (5.0 if heads == 3 and lane == 0 else 0.0)
        top = base + np.array([lane * 17.0, up - abs(lane) * 4.0, 9.0 + (1 - neck) * 12.0 - abs(lane) * 6.0])
        m.limb(base, top, 10.4, 8.6, coat, blend=4)
        if collar:
            middle = base * 0.42 + top * 0.58
            tilt = 32.0 * neck
            m.ring(tuple(middle), 9.8, 2.5, COLLAR if collar == "red" else DARK_IRON, rot=(tilt, 0, -lane * 24))
            if collar == "spiked":
                with m.push(tuple(middle), (tilt, 0, 0)):
                    for i in range(10):
                        a = i / 10 * TAU
                        d = np.array([math.sin(a), 0, math.cos(a)])
                        m.limb(d * 11.0, d * 16.4, 1.9, 0.4, STEEL)
            else:
                m.ball((middle[0], middle[1] - 5.0, middle[2] + 9.6), 2.6, GOLD)
        tilt = nod - pitch * 0.85 + sway
        _hound_head(m, tuple(top + np.array([0, 6.0, 3.0])), (tilt, yaw * 0.9, sway * 1.2), parts, mood, mouth if lane == 0 or clip != "recover" else mouth * 0.5, collar, floppy=heads == 1)
    m.pop()
    m.pop()
    return m


# ------------------------------------------------------------------ espantalho


def _patches(local, model, _part):
    x, y, z = model.T
    patch = (np.sin(x * 0.42 + 1.0) * np.sin(y * 0.31 + z * 0.2) > 0.62)
    return {"tan": patch}, np.where(patch, -0.12, np.sin(x * 0.55 + z * 0.3) * 0.05).astype(np.float32)


CLOTH = Material("red", shift=-0.02, paint=_patches)
STRAW = Material("leaf_dry", shift=0.04)
BURLAP = Material("tan", shift=0.0)
HAT = Material("brown", shift=0.10)
SMOKE = Material("iron", shift=0.24)


def scarecrow(clip, t, lit=True):
    """Espantalho num poste, de chapéu torto. Aceso, tem brasa no chapéu e nas
    mãos. Apagado, solta fumaça."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    lean, roll, hop, head_roll, slump = 0.0, 0.0, 0.0, 6.0, 0.0
    left, right = (-29.0, 58.0, 8.0), (29.0, 58.0, 8.0)
    if clip == "walk":
        hop, roll = abs(wave) * 5.0, wave * 7.0
        left, right = (-29.0, 58.0 + wave * 4, 8.0 - wave * 5), (29.0, 58.0 - wave * 4, 8.0 + wave * 5)
    elif clip == "slam_windup":
        left, right, lean = (-25.0, 140.0 + wave * 2, 2.0), (25.0, 140.0 + wave * 2, 2.0), -8.0
        head_roll = 0.0
    elif clip == "slam":
        left, right, lean, slump = (-20.0, 46.0, 34.0), (20.0, 46.0, 34.0), 26.0, 4.0
    elif clip == "charge_windup":
        left, right, lean = (-36.0, 96.0 + wave * 2, -14.0), (36.0, 96.0 + wave * 2, -14.0), -16.0
    elif clip == "charge":
        left, right, lean, roll, hop = (-26.0, 92.0, 38.0), (26.0, 92.0, 38.0), 30.0, wave * 6.0, 2.0 + wave * 2
        head_roll = -4.0
    elif clip == "recover":
        left, right, lean, slump, head_roll = (-20.0, 44.0 + wave, 16.0), (20.0, 44.0 + wave, 16.0), 14.0, 8.0, 24.0
    with m.push((0, hop, 0), (lean, 0, roll)):
        m.limb((0, 0, 0), (0, 74.0, 0), 3.4, 3.0, WOOD)
        for y in (18.0, 33.0):
            m.ring((0, y, 0), 3.2, 1.0, Material("tan", shift=-0.1))
        # Palha saindo da barra do casaco.
        for i in range(12):
            a = i / 12 * TAU
            m.limb((math.sin(a) * 9.0, 55.0, math.cos(a) * 7.0), (math.sin(a) * 14.5, 42.0 + (i % 3) * 2, math.cos(a) * 11.0), 1.9, 0.5, STRAW)
        m.cylinder((0, 62.0, 0), 15.0, 10.0, CLOTH, top=11.0, round=2.0)
        for i in range(9):
            a = i / 9 * TAU + 0.3
            m.limb((math.sin(a) * 12.0, 56.0, math.cos(a) * 10.0), (math.sin(a) * 15.6, 46.0, math.cos(a) * 12.0), 4.0, 1.2, CLOTH, blend=1)
        m.ball((0, 84.0 - slump, 0), (16.6, 16.0, 11.4), CLOTH, blend=5)
        m.ring((0, 71.0, 0), 11.6, 2.0, Material("brown", shift=0.0))
        m.ball((0, 71.0, 12.0), (3.0, 2.8, 1.6), GOLD)
        for y in (78.0, 86.0):
            m.ball((0, y - slump, 11.4), 1.7, GOLD)
        for hand, side in ((left, -1), (right, 1)):
            shoulder = np.array([side * 14.0, 94.0 - slump, 0])
            elbow, end = joint(shoulder, hand, 21.0, 20.0, (side * 1.0, -0.3, -0.7))
            m.limb(shoulder, elbow, 6.4, 5.4, CLOTH, blend=3)
            m.limb(elbow, end, 5.4, 6.4, CLOTH, blend=2)
            away = (end - elbow) / np.linalg.norm(end - elbow)
            across = np.cross(away, [0, 0, 1.0])
            if np.linalg.norm(across) < 0.2:
                across = np.array([1.0, 0, 0])
            across /= np.linalg.norm(across)
            for k in range(-2, 3):
                m.limb(end + away * 3 + across * k * 1.8, end + away * 13.0 + across * k * 4.6 + np.array([0, 0, abs(k) * 1.4]), 1.9, 0.6, STRAW)
            if lit:
                for k in (-1, 1):
                    m.limb(end + away * 9 + across * k * 3, end + away * 12 + across * k * 3 + np.array([0, 7.0 + wave * k * 2, 0]), 2.4, 0.5, GLOW)
        # Gola de palha, cabeça de estopa e chapéu.
        for i in range(12):
            a = i / 12 * TAU
            m.limb((0, 100.0 - slump, 0), (math.sin(a) * 13.0, 95.5 - slump - (i % 2) * 2, 1.0 + math.cos(a) * 11.0), 2.4, 0.6, STRAW)
        with m.push((0, 108.0 - slump, 2.0), (-lean * 0.7 + slump, 0, head_roll)):
            m.ball((0, 0, 0), (13.0, 13.0, 11.8), BURLAP)
            m.push((0, 9.0, -4.0), (-20, 0, 0))
            m.cylinder((0, 0, 0), 20.0, 1.5, HAT, rot=(0, 0, 3), round=1.2)
            m.cylinder((0, 5.4, 0), 11.6, 5.4, HAT, top=9.4, round=1.0)
            m.ring((0, 2.2, 0), 11.2, 1.9, RED)
            m.limb((0, 10.4, 0), (3.0, 20.4, -1.0), 9.2, 5.0, HAT, blend=2)
            m.limb((3.0, 20.4, -1.0), (12.0, 25.4, -2.0), 5.0, 1.4, HAT, blend=2)
            m.pop()
            eye = {"y": "#ffcf52" if lit else "#d43d40", "k": "#120d18"}
            left_eye = ["kkkk.", "kyyk.", "kkyyk", "..kkk"]
            for side in (-1, 1):
                rows = left_eye if side < 0 else [r[::-1] for r in left_eye]
                m.stamp((side * 5.6, 1.0, 11.0), rows, eye, (side * 0.3, 0, 1), depth=8)
            grin = ["k.........k", "kkk.k.k.kkk", ".kkkkkkkkk.", "..k.k.k.k.."]
            m.stamp((0, -6.6, 11.4), grin, {"k": "#120d18"}, depth=8)
            if lit:
                m.limb((12.0, 31.0, -14.0), (13.0 + wave, 42.0, -14.0), 4.4, 0.8, GLOW)
                m.ball((10.0, 30.0, -13.0), 3.4, GLOW)
            else:
                for i in range(3):
                    a = (t + i / 3) % 1.0
                    m.ball((13.0 + math.sin(a * 6) * 3, 34.0 + a * 16, -14.0), 1.2 + a * 2.2, SMOKE)
    m.pop()
    return m


# ------------------------------------------------------------------ gárgula

SKIN = _cracks("slate", 0.04, 0.15, 0.2, 0.14)
SKIN_DARK = Material("slate", shift=-0.12)
HORN = Material("bone", shift=-0.16)
WING = Material("purple", shift=0.0, contrast=0.8)


def _wing(m, side, root, wrist, tips, bone, skin):
    """Asa de morcego: braço, três dedos e a membrana entre eles."""
    root, wrist = np.array(root, float), np.array(wrist, float)
    tips = [np.array(p, float) for p in tips]
    m.limb(root, wrist, 3.2, 2.4, bone)
    m.limb(wrist, wrist + np.array([side * 1.0, 6.0, 0]), 1.8, 0.4, HORN)
    for tip in tips:
        m.limb(wrist, tip, 1.8, 0.7, bone)
    ribs = [tips[i] for i in range(len(tips))] + [root + np.array([side * 2.0, -16.0, -1.0])]
    for first, second in zip(ribs, ribs[1:]):
        for k in range(1, 12):
            u = k / 12
            edge = first * (1 - u) + second * u
            edge = edge + (wrist - edge) * 0.20 * math.sin(u * math.pi)
            anchor = wrist if second is not ribs[-1] else wrist * (1 - u) + root * u
            m.limb(anchor + (edge - anchor) * 0.05, edge, 1.35, 1.2, skin)


def gargoyle(clip, t):
    """Demônio de pedra de asas largas."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.2)
    flap, lean, crouch, mood, mouth = wave, 6.0, 0.0, "glare", 1.0
    left, right = (-23.0, 22.0, 12.0), (23.0, 22.0, 12.0)
    fly = 14.0
    if clip == "perch":
        flap, crouch, lean, fly, mouth = -1.0, 1.0, 26.0, 0.0, 0.0
        left, right = (-13.0, 14.0 + wave * 0.6, 17.0), (13.0, 14.0 + wave * 0.6, 17.0)
    elif clip == "windup":
        flap, lean, mouth = 1.2 + wave * 0.12, -14.0, 3.0
        left, right = (-30.0, 58.0 + wave, 10.0), (30.0, 58.0 + wave, 10.0)
    elif clip == "dive":
        flap, lean, mouth, fly = 0.9 + wave * 0.12, 62.0, 3.4, 12.0
        left, right = (-20.0, 10.0, 42.0), (20.0, 10.0, 42.0)
    elif clip == "stunned":
        flap, crouch, lean, fly, mouth, mood = -1.2, 1.3, 34.0, 0.0, 1.6, "dizzy"
        left, right = (-22.0, 4.0, 16.0), (22.0, 4.0, 16.0)
    hip = np.array([0, 22.0 + fly - crouch * 9.0 + flap * -1.4, 0])
    for side in (-1, 1):
        root = hip + np.array([side * 7.0, 0, 0])
        if fly:
            knee = root + np.array([side * 5.0, -9.0, 8.0 if clip != "dive" else -8.0])
            foot = knee + np.array([side * 0.5, -10.0, -6.0 if clip != "dive" else -9.0])
        else:
            knee = root + np.array([side * 13.0, 3.0, 11.0])
            foot = np.array([side * 14.0, 3.0, 9.0])
        m.limb(root, knee, 7.4, 5.0, SKIN, blend=3)
        m.limb(knee, foot, 5.0, 3.8, SKIN, blend=2)
        for k in (-1, 0, 1):
            m.limb(foot, foot + np.array([k * 4.4, -2.0, 7.0]), 3.0, 0.8, SKIN_DARK)
    with m.push(tuple(hip), (lean, 0, 0)):
        m.ball((0, 2.0, 0), (10.0, 9.0, 8.0), SKIN)
        m.ball((0, 19.0, 0), (16.0, 12.6, 10.4), SKIN, blend=8)
        for side in (-1, 1):
            m.ball((side * 6.4, 20.0, 7.0), (7.0, 5.6, 4.2), SKIN, blend=2)
            for y in (6.0, 11.0):
                m.ball((side * 3.4, y, 7.0), (3.4, 2.4, 2.4), SKIN, blend=1)
        points = [(0, 0, -7.0), (3.0, -8.0, -16.0), (12.0 + wave * 3, -9.0, -20.0), (20.0 + wave * 4, -2.0, -18.0)]
        for a, b, r in zip(points, points[1:], (4.0, 2.8, 1.9)):
            m.limb(a, b, r, r * 0.7, SKIN, blend=1)
        m.limb(points[-1], (24.0 + wave * 4, 2.0, -17.0), 3.2, 0.5, SKIN_DARK)
        for hand, side in ((left, -1), (right, 1)):
            local = np.array(hand, float) - hip
            p = math.radians(-lean)
            local = np.array([local[0], local[1] * math.cos(p) - local[2] * math.sin(p), local[1] * math.sin(p) + local[2] * math.cos(p)])
            m.ball((side * 15.0, 22.0, 0), (6.6, 6.4, 6.4), SKIN, blend=3)
            end = arm(m, (side * 15.6, 21.0, 0), local, 15.0, 14.0, 5.4, SKIN, (side * 1.0, -0.4, -0.7), r2=4.6, hand_r=(5.0, 4.6, 5.0), paw=SKIN_DARK)
            for k in (-1, 0, 1):
                m.limb(end + np.array([k * 2.6, 0, 3.0]), end + np.array([k * 3.8, -2.4, 9.0]), 1.5, 0.5, CLAW)
            # Asas: fechadas atrás do corpo ou abertas.
            root = (side * 7.0, 26.0, -8.0)
            if clip in ("perch", "stunned"):
                wrist = (side * 17.0, 46.0 - (8 if clip == "stunned" else 0), -13.0)
                tips = [(side * 27.0, 12.0, -12.0), (side * 22.0, -4.0, -12.0), (side * 13.0, -10.0, -12.0)]
            else:
                wrist = (side * 28.0, 38.0 + flap * 13.0, -10.0)
                tips = [(side * 66.0, 34.0 + flap * 22.0, -14.0), (side * 56.0, 9.0 + flap * 14.0, -13.0), (side * 36.0, 0.0 + flap * 6.0, -11.0)]
            _wing(m, side, root, wrist, tips, SKIN_DARK, WING)
        with m.push((0, 35.0, 5.0), (-lean * 0.8, 0, 0)):
            m.ball((0, 0, 0), (9.6, 9.6, 9.2), SKIN)
            m.ball((0, -4.6, 5.0), (7.0, 4.8, 5.6), SKIN, blend=3)
            m.ball((0, -0.6, 9.6), (2.4, 2.0, 2.0), SKIN_DARK, blend=1)
            for side in (-1, 1):
                m.limb((side * 5.4, 6.4, 0), (side * 12.0, 13.0, -1.0), 3.4, 2.4, HORN)
                m.limb((side * 12.0, 13.0, -1.0), (side * 12.6, 21.0, 1.0), 2.4, 0.5, HORN)
                m.limb((side * 8.0, 0, -1.0), (side * 17.0, 3.0, -4.0), 3.0, 0.6, SKIN, blend=1)
            if mouth:
                m.ball((0, -7.0 - mouth * 0.4, 7.4), (4.8, 1.0 + mouth * 0.8, 4.0), MOUTH)
                for side in (-1, 1):
                    m.limb((side * 3.4, -5.4, 10.6), (side * 3.4, -9.0, 10.8), 1.1, 0.4, FANG)
            else:
                for side in (-1, 1):
                    m.limb((side * 3.6, -7.4, 9.8), (side * 4.0, -4.0, 10.6), 1.1, 0.4, FANG)
            eyes(m, 4.4, 1.6, 8.6, mood, RED_EYE, spread=0.32, depth=8)
    m.pop()
    return m


# ------------------------------------------------------------------ toupeira

MOLE = Material("purple", shift=-0.14, contrast=0.9)
MOLE_SKIN = Material("pink", shift=0.04)
HELMET = Material("gold", gloss=0.8, shift=0.05)
LAMP = Material("bone", glow=0.95)


def _spiral(hot):
    def paint(local, _model, _part):
        x, y, z = local.T
        groove = (np.arctan2(x, z) / TAU * 5.0 + y * 0.9) % 5.0 < 1.7
        return {}, np.where(groove, -0.22, 0.04).astype(np.float32)

    return Material("fire" if hot else "steel", shift=0.06, gloss=0.8, paint=paint)


DRILL, HOT_DRILL = _spiral(False), _spiral(True)
DIRT = Material("mine_wall", shift=0.10)


def _drill(m, at, rot, length, hot, spin):
    with m.push(at, rot):
        m.cylinder((0, length / 2, 0), 6.4, length / 2, HOT_DRILL if hot else DRILL, top=0.7, rot=(0, spin, 0), round=0.4)
        m.ring((0, 0.6, 0), 6.2, 1.8, GOLD)


def mole(clip, t):
    """Toupeira de capacete com broca no focinho."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.24)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 7.0, 4.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    lean, roll, mood, hot, drop = 4.0, 0.0, "glare", False, 0.0
    left, right = (-27.0, 20.0, 12.0), (27.0, 20.0, 12.0)
    if clip == "walk":
        left, right, roll = (-27.0, 21.0, 12.0 - sway * 8), (27.0, 21.0, 12.0 + sway * 8), sway * 4.0
    elif clip in ("windup", "cling"):
        left, right, lean, hot = (-29.0, 69.0 + wave * 2, 10.0), (29.0, 69.0 + wave * 2, 10.0), -10.0, clip == "windup"
    elif clip == "dig":
        left, right, lean, drop = (-26.0, 50.0 + wave * 4, 14.0), (26.0, 50.0 - wave * 4, 14.0), 0.0, 26.0
    elif clip == "dizzy":
        left, right, lean, roll, mood, drop = (-25.0, 9.0, 16.0), (25.0, 9.0, 16.0), 14.0, 8.0 + wave * 5, "dizzy", 9.0
    if clip == "mound":
        for i in range(9):
            a = i / 9 * TAU
            m.ball((math.cos(a) * 17.0, 2.0, math.sin(a) * 9.0), (6.0, 4.0 + math.sin(turn + i) * 1.0, 5.0), DIRT)
        m.ball((0, 3.0, 0), (15.0, 7.0 + wave * 0.8, 9.0), DIRT, blend=4)
        m.ball((-3.0, 9.0, 3.0), (3.4, 2.6, 3.0), DIRT)
        m.ball((6.0, 7.6, 4.0), (2.8, 2.2, 2.6), DIRT)
        m.pop()
        return m
    if clip == "dig":
        for i in range(12):
            a = i / 12 * TAU
            m.ball((math.cos(a) * 34.0, 3.0, 2.0 + math.sin(a) * 20.0), (8.0, 6.0 + (i % 3), 7.0), DIRT)
    elif clip == "dizzy":
        for side in (-1, 1):
            m.limb((side * 13.0, 9.0, 6.0), (side * 18.0, 6.0, 20.0), 7.0, 5.4, MOLE, blend=2)
            m.ball((side * 18.0, 8.0, 25.0), (5.6, 7.4, 3.6), MOLE_SKIN)
    else:
        up = 9.0 if clip == "cling" else 0.0
        for side, z, high in ((-1, lz, ll), (1, rz, rl)):
            m.limb((side * 11.0, 14.0, 0), (side * 13.0, 6.0 + high - up * 0.4, z), 7.4, 5.6, MOLE, blend=2)
            m.ball((side * 13.4, 3.4 + high - up * 0.4, z + 5.0), (7.0, 3.4, 9.0), MOLE_SKIN)
            for k in (-1, 0, 1):
                m.limb((side * 13.4 + k * 4.0, 3.0 + high - up * 0.4, z + 12.0), (side * 13.4 + k * 4.6, 1.6 + high - up * 0.4, z + 16.0), 1.6, 0.5, CLAW)
    with m.push((0, 16.0 - drop + bounce * 1.6, 0), (lean, 0, roll)):
        m.ball((0, 11.0, 0), (24.0, 22.0, 19.0), MOLE)
        m.ball((0, 30.0, 1.0), (17.0, 15.0, 14.6), MOLE, blend=8)
        m.ball((0, 9.0, 11.0), (14.0, 14.0, 10.0), Material("purple", shift=0.02, contrast=0.8), blend=2)
        for hand, side in ((left, -1), (right, 1)):
            local = np.array(hand, float) - np.array([0, 16.0 - drop, 0])
            end = arm(m, (side * 17.0, 25.0, 1.0), local, 17.0, 16.0, 7.6, MOLE, (side * 1.0, -0.6, -0.4), r2=6.8)
            m.ball(end, (8.6, 8.0, 5.6), MOLE_SKIN)
            way = 1.0 if hand[1] > 40 else -0.75
            for k in (-1.5, -0.5, 0.5, 1.5):
                m.limb(end + np.array([k * 4.2, way * 5.0, 3.0]), end + np.array([k * 5.2, way * 15.0, 5.0]), 2.2, 0.6, CLAW)
        with m.push((0, 33.0, 6.0), (-lean * 0.8, 0, 0)):
            m.ball((0, -2.0, 9.6), (7.4, 5.8, 6.4), MOLE_SKIN, blend=1)
            _drill(m, (0, -3.0, 14.0), (112 if clip != "dizzy" else 128, 0, 0), 23.0, hot, t * 360.0)
            m.push((0, 8.4, -4.0), (-16, 0, 0))
            m.ball((0, 3.4, 0), (17.0, 12.0, 15.6), HELMET)
            m.cylinder((0, 0, 0.6), 18.6, 1.4, HELMET, round=1.2)
            m.limb((0, 15.0, -13.0), (0, 15.8, 7.0), 2.4, 2.4, HELMET, blend=2)
            m.cylinder((0, 7.0, 14.0), 4.8, 2.4, IRON, rot=(84, 0, 0), round=0.8)
            m.cylinder((0, 7.2, 16.0), 3.4, 1.0, LAMP, rot=(84, 0, 0))
            m.pop()
            eyes(m, 8.8, 0.2, 13.4, mood, RED_EYE, spread=0.4, depth=9)
    m.pop()
    return m


# ------------------------------------------------------------------ rei de ferro

ROBE = Material("red", shift=-0.14)
KING_SKIN = Material("tan", shift=0.02)
BEARD = Material("fur", shift=0.12)
LEATHER = Material("brown", shift=-0.02)
PLATE = Material("iron", gloss=0.9, shift=0.08)


def _hammer(m, hand, toward, hot):
    toward = np.array(toward, float)
    toward /= np.linalg.norm(toward)
    hand = np.array(hand, float)
    head = hand + toward * 36.0
    m.limb(hand - toward * 14.0, head, 2.3, 2.3, WOOD)
    m.ball(hand - toward * 15.0, 3.2, GOLD)
    x, y, z = toward
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, y))))
    with m.push(tuple(head), (0, math.degrees(math.atan2(x, z)), 0)), m.push(rot=(pitch, 0, 0)):
        block = Material("fire", shift=0.02, gloss=0.3) if hot else PLATE
        m.box((0, 0, 0), (13.6, 8.4, 8.4), block, round=1.6)
        for side in (-1, 1):
            m.box((side * 12.0, 0, 0), (2.4, 9.8, 9.8), PLATE if not hot else GLOW, round=1.2)
        m.box((0, 0, 0), (3.4, 9.2, 9.2), GOLD, round=0.8)


def king(clip, t, armored=True):
    """Rei de Ferro com o martelo. Sem armadura, é um velho de barba branca."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.1)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 11.0, 4.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    lean, twist, drop, mood, hot = 4.0, 0.0, 0.0, "glare", False
    # Mão direita dele (esquerda da tela) segura o martelo.
    right, toward = (-24.0, 34.0, 12.0), (-0.12, -0.92, 0.36)
    left = (22.0, 30.0, 8.0)
    cape = wave * 0.6
    if clip == "walk":
        right, left = (-24.0, 35.0, 12.0 + sway * 3), (22.0, 31.0, 8.0 + sway * 9)
        twist = sway * 5
    elif clip == "slam_windup":
        right, toward, left = (-8.0, 88.0 + wave, -2.0), (-0.45, 0.72, -0.55), (7.0, 84.0 + wave, 2.0)
        lean, hot = -12.0, True
    elif clip == "slam":
        right, toward, left, lean, drop = (-7.0, 34.0, 26.0), (0.0, -0.62, 0.78), (6.0, 38.0, 24.0), 30.0, 7.0
        lz, rz, cape = 9.0, -10.0, 1.4
    elif clip == "charge_windup":
        right, toward, left, lean, twist = (-28.0, 40.0, -10.0), (-0.70, 0.10, -0.66), (4.0, 46.0, 16.0), 14.0, 26.0
        drop, lz, rz = 6.0 + wave, 8.0, -9.0
    elif clip == "charge":
        right, toward, left, lean = (-17.0, 44.0, 22.0), (0.30, 0.16, 0.92), (13.0, 44.0, 20.0), 30.0
        (lz, ll), (rz, rl), bounce, _s = gait(t, 15.0, 6.0)
        drop, cape = 3.0, 2.0 + wave * 0.4
    elif clip == "recover":
        right, toward, left, lean, mood = (-10.0, 40.0 + wave, 22.0), (-0.06, -0.99, 0.10), (9.0, 42.0 + wave, 22.0), 26.0, "tired"
        drop = 4.0 + wave
    body = PLATE if armored else ROBE
    limb = PLATE if armored else KING_SKIN
    boots = DARK_IRON if armored else LEATHER
    hip = 32.0 - drop + bounce * 1.4
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        a = np.array([side * 8.0, hip, 0])
        foot = np.array([side * 11.0, 5.0 + up, z])
        knee = (a + foot) / 2 + np.array([side * 1.4, 0, 4.0 + drop * 0.7])
        m.limb(a, knee, 7.0, 5.8, body if armored else LEATHER, blend=3)
        m.limb(knee, foot, 5.6, 5.0, boots, blend=2)
        if armored:
            m.ball(knee + np.array([0, 0, 3.0]), (5.4, 5.6, 4.4), GOLD)
        m.ball((foot[0], foot[1] - 1.2, foot[2] + 4.0), (6.0, 4.0, 9.0), boots)
    with m.push((0, hip, 0), (lean, twist, 0)):
        # Capa atrás do corpo.
        for k in range(-4, 5):
            x = k * 4.2
            m.limb((x * 0.8, 32.0, -9.0), (x * 1.6, -24.0 + abs(k) * 0.8 + cape * 6, -14.0 - cape * 9 - math.sin(turn + k) * 1.4), 4.4, 4.0, Material("red", shift=-0.10 - 0.05 * (k % 2)), blend=1)
        m.ball((0, 3.0, 0), (12.0, 9.0, 9.4), body)
        m.ball((0, 20.0, 0), (17.4 if armored else 14.6, 15.0, 12.0), body, blend=6)
        m.ring((0, 4.0, 0), 11.6, 2.4, GOLD if armored else LEATHER)
        m.box((0, -7.0, 9.4), (5.4, 11.0, 1.6), ROBE, rot=(-6, 0, 0), round=1.0)
        if armored:
            m.box((0, 21.0, 11.4), (1.6, 11.0, 1.6), GOLD, round=0.8)
            m.box((0, 27.0, 11.0), (9.0, 1.6, 1.6), GOLD, round=0.8)
        else:
            for k in range(-3, 4):
                m.limb((k * 3.4, 0, 2.0), (k * 4.4, -13.0 - abs(k) % 2 * 2, 4.0), 5.0, 2.4, ROBE, blend=2)
        for hand, side in ((right, -1), (left, 1)):
            local = np.array(hand, float) - np.array([0, hip, 0])
            for angle, axis in ((-twist, "y"), (-lean, "x")):
                c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                x, y, z = local
                local = np.array([c * x + s * z, y, -s * x + c * z]) if axis == "y" else np.array([x, c * y - s * z, s * y + c * z])
            shoulder = (side * (17.6 if armored else 14.4), 28.0, 0)
            end = arm(m, shoulder, local, 17.0, 16.0, 6.0 if armored else 5.0, limb, (side * 1.0, -0.5, -0.5), r2=5.0 if armored else 4.4, hand_r=(5.8, 5.4, 5.8), paw=DARK_IRON if armored else KING_SKIN)
            if armored:
                m.ball((side * 19.0, 31.0, 0), (10.0, 9.4, 10.0), PLATE)
                m.ring((side * 19.0, 27.6, 0), 8.6, 1.6, GOLD, rot=(0, 0, side * 14))
            else:
                m.ring(tuple(end - (end - np.array(shoulder)) * 0.12), 4.8, 1.6, LEATHER)
            if side < 0:
                way = np.array(toward, float)
                for angle, axis in ((-twist, "y"), (-lean, "x")):
                    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                    x, y, z = way
                    way = np.array([c * x + s * z, y, -s * x + c * z]) if axis == "y" else np.array([x, c * y - s * z, s * y + c * z])
                _hammer(m, end, way, hot)
        with m.push((0, 43.0, 3.0), (-lean * 0.7, -twist * 0.7, 0)):
            if armored:
                m.ball((0, 0, 0), (10.4, 11.4, 10.6), PLATE)
                m.box((0, 0.6, 9.4), (8.0, 1.7, 2.4), Material("coat", shift=-0.4, contrast=0.1), round=0.6)
                m.box((0, -4.4, 10.0), (1.3, 5.6, 1.6), GOLD, round=0.6)
                for side in (-1, 1):
                    m.stamp((side * 4.6, 0.6, 11.8), ["yyy"], {"y": "#f27057"}, (side * 0.2, 0, 1), depth=7)
            else:
                m.ball((0, 0, 0), (9.6, 10.4, 9.6), KING_SKIN)
                m.ball((0, -7.0, 6.4), (8.2, 8.4, 5.4), BEARD)
                m.ball((0, -15.0, 7.0), (5.4, 7.0, 3.8), BEARD, blend=3)
                m.ball((0, 1.0, -3.6), (10.8, 10.0, 8.4), BEARD)
                m.ball((0, -1.4, 10.0), (2.0, 2.2, 2.0), KING_SKIN)
                for side in (-1, 1):
                    m.ball((side * 4.4, 3.6, 8.6), (3.4, 1.4, 1.6), BEARD, rot=(0, 0, side * 14))
                eyes(m, 4.4, 0.8, 9.0, mood if mood != "glare" else "calm", spread=0.24, depth=8)
            m.cylinder((0, 10.4, 0), 9.6, 3.0, GOLD, top=10.4, round=0.6)
            for i in range(7):
                a = i / 7 * TAU
                m.limb((math.sin(a) * 9.8, 12.0, math.cos(a) * 9.8), (math.sin(a) * 11.4, 19.0, math.cos(a) * 11.4), 2.3, 0.7, GOLD)
            m.ball((0, 11.0, 10.4), 2.2, Material("red", gloss=1.0, shift=0.12))
    m.pop()
    return m
