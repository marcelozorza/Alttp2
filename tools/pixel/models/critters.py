"""Os oito inimigos comuns. Cada função recebe a sequência e o tempo dela, de 0
a 1, e devolve o modelo naquela pose. São pequenos, cabeçudos e com cara
clara, para o jogador ler a intenção de longe.

view é o lado de que ele é visto, para quem muda com ele. A passada é um caso: de lado, o
pé recua o mesmo tanto que o chão passa. De frente e de costas ele encurta na tela, e a
passada é a mais larga que as pernas dão."""

import math

import numpy as np

from ..sdf import Material, along, rotation
from . import ice
from .common import arm, crack, eyes, figure, footfall, fur, inside, joint, leg, stripes, tread

TAU = math.tau


# ------------------------------------------------------------------ gato

TABBY = stripes("orange", 0.62, 0.45, 0.22, 0.02, axis=1)
TABBY_ROUND = stripes("orange", 0.62, 0.45, 0.22, 0.02, axis=2)
GINGER = Material("orange", shift=0.02)
CREAM = Material("bone", shift=0.06)
PINK = Material("pink", shift=0.08)
MOUTH = Material("red", shift=-0.16, contrast=0.3)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.2)


def _forehead(local, _model, _part):
    x, y, _z = local.T
    mark = (np.abs(np.abs(x) % 5.2 - 2.6) < 0.9) & (np.abs(x) < 8.6) & (y > 3.4)
    cheek = (np.abs((y + 20.0) % 4.4 - 2.2) < 0.8) & (np.abs(x) > 9.4) & (y < 2.0)
    return {}, np.where(mark | cheek, -0.22, 0.0).astype(np.float32)


TABBY_FACE = Material("orange", shift=0.02, paint=_forehead)


def _paw(m, hip, foot, pole, r=3.8, upper=8.6, lower=8.6):
    """Pata de gato: dobra em pole e termina na meia clara."""
    bend, foot = joint(hip, foot, upper, lower, pole)
    m.limb(hip, bend, r * 1.15, r, TABBY, blend=2)
    m.limb(bend, foot, r, r * 0.86, TABBY, blend=2)
    m.ball(foot + np.array([0, -0.6, 1.4]), (3.8, 2.7, 4.8), CREAM)


def cat(clip, t):
    """Gatinho rajado de laranja, de quatro. Abaixa e rebola antes do bote."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.06)
    mood, mouth, ears, nod, puff = "dot", 0.0, 0.0, 0.0, 0.0
    chest, rump = np.array([0, 18.0, 7.0]), np.array([0, 18.0, -11.0])
    head = np.array([0, 13.0, 8.0])
    tail = [(2.0, 8.0, -8.0), (5.0 + wave * 1.6, 17.0, -9.0), (9.0 + wave * 3.0, 24.0, -6.0)]
    paws = [(-5.6, 2.4, 9.0), (5.6, 2.4, 9.0), (-6.0, 2.4, -13.0), (6.0, 2.4, -13.0)]
    if clip == "idle":
        head[1] += wave * 0.5
    elif clip == "walk":
        for i, phase in enumerate((0.0, 0.5, 0.5, 0.0)):
            a = turn + phase * TAU
            x, y, z = paws[i]
            paws[i] = (x, y + max(0.0, math.cos(a)) * 4.0, z + math.sin(a) * 6.0)
        bob = abs(math.cos(turn)) * 1.4
        chest[1] += bob
        rump[1] += bob
    elif clip == "windup":
        chest[1], rump[1], rump[0], mood, ears, nod = 9.0, 16.0, wave * 2.4, "angry", -0.7, -4.0
        paws = [(-7.0, 2.4, 17.0), (7.0, 2.4, 17.0), (-6.6, 2.4, -11.0), (6.6, 2.4, -11.0)]
        head = np.array([0, 9.0, 9.0])
        tail = [(2.0, 8.0, -7.0), (wave * 3.0, 18.0, -9.0), (wave * 9.0, 26.0, -8.0)]
    elif clip == "lunge":
        chest, rump = np.array([0, 23.0, 10.0]), np.array([0, 17.0, -12.0])
        mood, mouth, ears, nod = "angry", 2.6, -0.6, -6.0
        paws = [(-6.0, 20.0 + wave * 2, 29.0), (6.0, 20.0 - wave * 2, 29.0), (-6.0, 5.0, -27.0), (6.0, 7.0, -25.0)]
        tail = [(1.0, 5.0, -11.0), (3.0, 11.0, -18.0), (5.0, 18.0 + wave * 2, -21.0)]
    elif clip == "recover":
        chest, rump, mood, mouth, ears, nod = np.array([0, 17.0, 4.0]), np.array([0, 10.0, -9.0]), "tired", 1.2, -0.5, 8.0 + wave * 2
        paws = [(-5.6, 2.4, 9.0), (5.6, 2.4, 9.0), (-8.6, 2.4, -3.0), (8.6, 2.4, -3.0)]
        tail = [(4.0, -3.0, -8.0), (11.0, -6.0, -10.0), (17.0, -5.0, -4.0)]
    elif clip == "hit":
        chest, rump, mood, mouth, ears, puff = np.array([0, 21.0, 3.0]), np.array([0, 21.0, -10.0]), "hurt", 1.6, -0.8, 1.0
        paws = [(-8.0, 2.4, 11.0), (8.0, 2.4, 11.0), (-8.0, 2.4, -16.0), (8.0, 2.4, -16.0)]
        head = np.array([0, 11.0, 6.0])
        tail = [(0.0, 9.0, -6.0), (1.0, 18.0, -7.0), (2.0, 27.0, -6.0)]
    for i, paw in enumerate(paws):
        front = i < 2
        side = -1 if i % 2 == 0 else 1
        root = (chest if front else rump) + np.array([side * 5.0, -2.0, 1.0 if front else -1.0])
        _paw(m, root, paw, (side * 0.2, 0.2, -1.0 if front else 1.0), 3.7 if front else 4.3)
    middle = (chest + rump) / 2 + np.array([0, 0.6 + puff * 5.0, 0])
    m.ball(rump, (8.6, 8.4, 8.6), TABBY_ROUND)
    m.limb(rump, middle, 8.2, 8.0, TABBY, blend=3)
    m.limb(middle, chest, 8.0, 8.4, TABBY, blend=3)
    m.ball(chest + np.array([0, -1.0, 5.4]), (6.0, 7.0, 4.6), CREAM, blend=1)
    points = [rump + np.array([0, 3.0, -5.0])] + [rump + np.array(p) for p in tail]
    _tube(m, points, [2.4, 2.4 + puff, 2.4 + puff * 1.6, 2.2 + puff], TABBY, 2.0)
    m.ball(points[-1], 2.9 + puff, CREAM)
    with m.push(tuple(chest + head), (nod, 0, 0)):
        m.ball((0, 0, 0), (14.0, 11.6, 11.0), TABBY_FACE)
        for side in (-1, 1):
            m.ball((side * 3.5, -4.4, 9.0), (4.3, 3.3, 3.2), CREAM)
            with m.push((side * 8.8, 8.4, -0.6), (0, 0, side * (-14 + ears * 34))):
                m.cylinder((0, 3.6, 0), 5.4, 5.4, GINGER, top=0.8, round=0.7, blend=2)
                m.cylinder((0, 3.0, 1.8), 3.4, 3.9, PINK, top=0.5, round=0.4)
        m.ball((0, -2.2, 11.8), (1.8, 1.3, 1.1), PINK)
        if mouth:
            m.ball((0, -7.0 - mouth * 0.5, 8.4), (3.2 + mouth * 0.4, 1.4 + mouth, 2.8), MOUTH)
            if mouth > 2:
                for side in (-1, 1):
                    m.limb((side * 2.7, -6.4, 10.6), (side * 2.5, -9.4, 10.8), 1.0, 0.4, FANG)
        eyes(m, 6.2, 1.0, 9.8, {"dot": "round", "angry": "cross", "tired": "tired", "hurt": "hurt"}[mood], spread=0.38)
    m.pop()
    return m


# ------------------------------------------------------------------ cubo de gelo


def _ridges(local, _model, _part):
    """Pingos que congelaram colados uns nos outros, de alto a baixo: cada um tem a crista
    acesa do lado da luz, que falha aqui e ali, e o sulco fundo do outro. O pé é mais claro,
    onde a luz se junta."""
    x, y, z = local.T
    around = np.arctan2(x, z)
    turn = (around + 0.16 * np.sin(around * 3.0 + 1.0)) * 13.0 / TAU + 0.62 + np.sin(y * 0.24 + around * 2.0) * 0.14
    place, own = turn % 1.0, np.floor(turn) % 13.0
    foot = np.clip((np.sin(own * 2.4) * 2.0 - y) * 0.09, 0.0, 0.40)
    lit = (np.sin(y * 0.36 + own * 2.4) > -0.62) & ~((np.abs(x) < 6.0) & (z > 0) & (y > -2.0))
    tone = np.where((place < 0.34) & lit, 0.28, np.where(place > 0.72, foot * 0.4 - 0.26, foot))
    return {}, tone.astype(np.float32)


def _twist(spin):
    """Ponta torcida como uma broca, que no bote gira. spin conta as voltas."""

    def paint(local, _model, _part):
        x, y, z = local.T
        wave = np.sin(y * 1.02 - np.arctan2(x, z) - spin * TAU)
        return {}, np.where(wave > 0.35, 0.08, np.where(wave < -0.45, -0.58, 0.0)).astype(np.float32)

    return Material("rime", shift=0.02, gloss=0.1, paint=paint, contrast=0.9)


def _drifts(local, _model, _part):
    """Neve de cima: ondas rasas que o vento deixou, um tom abaixo do branco."""
    x, y, z = local.T
    wave = z + np.sin(x * 0.22) * 3.0 + 60.0
    low = np.abs(wave % 10.5 - 5.25) < 2.2
    some = np.sin(x * 0.27 + np.floor(wave / 10.5) * 2.3) > 0
    return {}, np.where(low & some & (y > 1.2), -0.2, 0.0).astype(np.float32)


ICE_PLAIN = Material("rime", shift=0.06, gloss=0.3, contrast=0.9)
ICE_DROP = Material("rime", shift=-0.10, gloss=0.1, paint=_ridges)
ICE_FACE = Material("rime", contrast=0.8, sheen=lambda value, *_: ({}, np.clip(value - 0.14, 0.2, 0.49)))
SNOW = Material("frost", shift=0.16, contrast=0.9)
SNOW_TOP = Material("frost", shift=0.16, contrast=0.9, paint=_drifts)
WOOL = Material("red", shift=-0.02, contrast=0.8)
CUFF = Material("bone", shift=0.10, contrast=0.6)
FROWN = {
    "grumpy": ["..kkkkk..", ".kwkwkwk.", "kk.....kk"],
    "squint": [".kkkk.", "krrrrk", "kkkkkk"],
    "spiral": ["ww..ww..w", "..ww..ww."],
}
FROWN_COLORS = {"k": "#120d18", "r": "#c94d7d", "w": "#ecfaff"}
ICE_EYES = {
    "grumpy_l": ["kk.....", "wkkkk..", "wwwkkk.", ".wwkw..", ".wwkw..", "..ww..."],
    "grumpy_r": [".....kk", "..kkkkw", ".kkkwww", "..wkww.", "..wkww.", "...ww.."],
}


def _frozen_face(m, mood, spread, z, turn=0.1, rise=0.05, hollow=None):
    """Cara brava dos dois inimigos de gelo, à altura da origem."""
    if hollow:
        m.ball(hollow[0], hollow[1], ICE_FACE, blend=1)
    if mood == "grumpy":
        for side, name in ((-1, "grumpy_l"), (1, "grumpy_r")):
            m.stamp((side * spread, 0, z), ICE_EYES[name], {"k": "#120d18", "w": "#ecfaff"}, (side * turn, rise, 1), depth=7)
    else:
        eyes(m, spread, 0, z, mood, {"k": "#ecfaff"}, spread=turn, rise=rise, depth=7)
    m.stamp((0, -8.4, z + 0.6), FROWN[mood], FROWN_COLORS, (0, rise, 1), depth=7)


def _mitten(m, shoulder, hand, side):
    """Luva de lã do tamanho da mão, com punho e polegar, na ponta do braço."""
    shoulder, hand = np.array(shoulder, float), np.array(hand, float)
    way = (hand - shoulder) / np.linalg.norm(hand - shoulder)
    m.limb(shoulder, hand - way * 3.4, 3.4, 2.9, ICE_PLAIN, blend=2)
    m.limb(hand - way * 3.6, hand - way * 2.4, 3.1, 3.1, CUFF)
    m.limb(hand - way * 1.0, hand + way * 1.8, 3.1, 3.4, WOOL)
    m.limb(hand - way * 0.6 + np.array([0, 0.6, 1.8]), hand + way * 0.8 + np.array([-side * 0.4, 1.8, 4.2]), 1.6, 1.4, WOOL)


def _snow_cap(m, wide, top, deep, blown=0.0, turn=0.0):
    """Neve em cima do bloco, que transborda em gomos. blown, de 0 a 1, é o vento do bote: a
    capa fica para trás do bloco, e os gomos de trás se esticam e batem."""
    flap = lambda i: blown * max(0.0, math.sin(turn + i * 1.9))
    with m.push((0, blown * (0.9 + 0.7 * math.sin(turn)), -blown * (2.6 + 0.8 * math.cos(turn)))):
        m.box((0, top - 0.4, 0), (wide - 0.4, 3.0, deep - 0.2), SNOW_TOP, round=2.8)
        for i, (x, drop, r) in enumerate(((-15.6, 3.8, 6.0), (-5.0, 1.0, 5.0), (5.4, 2.8, 6.0), (16.0, 1.6, 5.4))):
            for way in (-1, 1):
                tail = 1 - way
                at = (x * wide / 20.6 * way, top - drop - flap(i) * (0.6 + tail), (deep - 2.4) * way - blown * tail)
                m.ball(at, (r, 4.4, 3.8), SNOW, blend=2)
        for i, (z, drop) in enumerate(((-7.0, 1.4), (4.6, 3.4))):
            for way in (-1, 1):
                m.ball((way * (wide - 2.4), top - drop - flap(i + way) * 1.4, z * way), (3.8, 4.2, 6.0), SNOW, blend=2)


def cube(clip, t, view):
    """Cubo de gelo zangado, que desliza de cabeça."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    stride = 11.4 if view == "side" else 14.0
    (lz, ll), (rz, rl), bounce, sway = tread(t, stride, 4.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    mood, squash, lean, roll, drop, blown = "grumpy", 1.0, 0.0, 0.0, 0.0, 0.0
    hands = [(-25.5, -6.0, 4.0), (25.5, -6.0, 4.0)]
    if clip == "idle":
        squash = 1.0 + wave * 0.03
    elif clip == "walk":
        roll = sway * 5.0
        hands = [(-25.5, -5.0, 4.0 - sway * 7), (25.5, -5.0, 4.0 + sway * 7)]
    elif clip == "windup":
        squash, drop, lean = 0.82 + wave * 0.02, 2.0, -8.0
        hands = [(-27.0, 2.0, -6.0), (27.0, 2.0, -6.0)]
    elif clip == "lunge":
        lean, squash, blown = 15.0, 1.04, 1.0
        hands = [(-24.0, 1.0, -13.0), (24.0, 1.0, -13.0)]
        lz, rz, ll, rl = -14.0, -9.0, 3.0 + wave, 3.0 - wave
    elif clip == "recover":
        mood, roll, squash = "spiral", wave * 6.0, 0.95
        hands = [(-23.0, -11.0, 4.0), (23.0, -11.0, 4.0)]
    elif clip == "hit":
        mood, lean = "squint", -14.0
        hands = [(-27.0, 9.0, 4.0), (27.0, 9.0, 4.0)]
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        m.limb((side * 9.0, 8.0, z * 0.5), (side * 9.0, 4.0 + up, z), 4.2, 4.0, ICE_PLAIN)
        m.ball((side * 9.4, 3.4 + up, z + 2.4), (6.0, 3.8, 7.2), ICE_PLAIN, blend=1)
    with m.push((0, 7.0 - drop + bounce * 1.6, 0), (lean, 0, roll)):
        height = 15.6 * squash
        wide = 20.6 / math.sqrt(squash)
        m.box((0, height, 0), (wide, height, 15.4), ice.cube((wide, height, 15.4), "rime", frost=0.14, creep=4.0, calm=((-0.6, -0.6), (12.6, 8.6))), round=5.4)
        _snow_cap(m, wide, height * 2.0, 15.4, blown, turn)
        if clip == "lunge":
            # Duas lascas de neve que ficam para trás, uma de cada lado.
            for side, high, late in ((-1, 23.0, 0.0), (1, 15.0, 0.5)):
                gone = (t + late) % 1.0
                at = (side * (wide - 1.0 + 4.0 * gone), high + 8.0 * gone * (1 - gone), -15.0 - 12.0 * gone)
                m.box(at, (1.9, 1.6, 1.7), SNOW, rot=(360 * gone, 40, 200 * gone), round=0.4)
        for hand, side in zip(hands, (-1, 1)):
            palm = (hand[0], height + hand[1], hand[2])
            _mitten(m, (side * (wide - 1.6), height - 1.0, 1.0), palm, side)
        with m.push((0, height + 3.6, 0)):
            _frozen_face(m, mood, 8.0, 15.4)
    m.pop()
    return m


# ------------------------------------------------------------------ estalactite


# O vão do capuz em que fica a cara, com o meio e o tamanho: em pé e no bote, em que o corpo
# deita e a cara fica na parte mais larga dele. Em pé ele desce até embaixo da boca, porque
# com ela em cima dos pingos claros eles pareciam barba.
HOOD_UP = ((0, -5.2, 5.8), (11.4, 11.6, 9.2))
HOOD_DOWN = ((0, -0.2, 5.8), (12.4, 12.8, 10.2))


def icicle(clip, t, view):
    """Pingo de gelo de ponta torta, que dá o bote de cabeça."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.04)
    stride = 8.5 if view == "side" else 12.0
    (lz, ll), (rz, rl), bounce, sway = tread(t, stride, 4.0) if clip == "walk" else ((0, 0), (0, 0), 0, 0)
    mood, lean, roll, drop, curl = "grumpy", 0.0, 0.0, 0.0, 1.0
    hands = [(-19.0, 9.0, 5.0), (19.0, 9.0, 5.0)]
    stretch, up, spin = 1.0, 0.0, 0.0
    # A ponta pende um quadro depois do resto.
    late = math.sin(turn - TAU / 8)
    hang = 0.0
    if clip == "idle":
        curl, hang, stretch = 1.05 + wave * 0.16, late * 0.32, 1.0 - wave * 0.03
        hands = [(-19.0, 9.0 - late * 0.9, 5.0), (19.0, 9.0 - late * 0.9, 5.0)]
    elif clip == "walk":
        roll, curl, hang = sway * 6.0, 1.0 - sway * 0.5, -late * 0.3
        hands = [(-19.0, 9.0, 5.0 - sway * 7), (19.0, 9.0, 5.0 + sway * 7)]
    elif clip == "windup":
        drop, curl, hang, stretch, lean = 3.0, 1.5 + wave * 0.2, late * 0.3, 0.88, -10.0
        hands = [(-20.0, 25.0, 4.0), (20.0, 25.0, 4.0)]
    elif clip == "lunge":
        lean, curl, stretch, up, spin = 82.0, 0.0, 1.52, 13.0, t
        hands = [(-19.0, 5.0, -5.0), (19.0, 5.0, -5.0)]
    elif clip == "recover":
        mood, roll, curl, hang = "spiral", wave * 5.0, 1.7, late * 0.3
        hands = [(-18.0, 3.0, 7.0), (18.0, 3.0, 7.0)]
    elif clip == "hit":
        mood, lean, curl = "squint", -16.0, 0.4
        hands = [(-22.0, 21.0, 5.0), (22.0, 21.0, 5.0)]
    if clip != "lunge":
        for side, z, high in ((-1, lz, ll), (1, rz, rl)):
            m.ball((side * 7.4, 3.4 + high, z + 2.2), (5.6, 3.7, 6.8), ICE_PLAIN)
    with m.push((0, 5.0 - drop + bounce * 1.6 + up, -14.0 if up else 0), (lean, 0, roll)):
        if clip == "lunge":
            for side in (-1, 1):
                m.limb((side * 7.0, 2.0, 0), (side * 8.6, -9.0 + wave * side * 2, -2.0), 4.6, 4.0, ICE_PLAIN, blend=2)
        m.ball((0, 11.0, 0), (16.0, 13.0, 13.6), ICE_DROP)
        m.limb((0, 14.0, 0), (0, 30.0 * stretch, -0.6), 13.8, 8.6, ICE_DROP, blend=6)
        # A gola de neve, em gomos, no pé da ponta. No bote ela e a ponta giram como uma broca, cada
        # uma um quarto do passo dela por quadro.
        neck = np.array([0, 32.0 * stretch, -0.6])
        for i in range(8):
            around = TAU * i / 8 + 0.3 + spin * TAU / 4
            m.ball(neck + np.array([math.sin(around) * 7.6, (i % 2) * 1.2 - 2.2, math.cos(around) * 7.4]), (4.2, 3.4, 4.0), SNOW, blend=2)
        tip = neck + np.array([curl * 5.0, 10.0 * stretch, -0.4])
        horn, droop = _twist(spin), curl + hang
        m.limb(neck, tip, 8.0, 5.0, horn, blend=2)
        end = tip + np.array([droop * 9.0, 4.0 + (1 - min(1.0, droop)) * 14.0 * stretch - droop * 4.0, 0])
        m.limb(tip, end, 5.0, 0.8, horn, blend=3)
        for hand, side in zip(hands, (-1, 1)):
            _mitten(m, (side * 13.0, 14.0, 1.0), hand, side)
        # No bote o corpo deita, e a cara passa para o lado de cima.
        with m.push((0, 20.6, 0), (180.0 if up else 0.0, 0, 0)):
            _frozen_face(m, mood, 5.8, 12.0, 0.3, -0.7 if up else 0.05, HOOD_DOWN if up else HOOD_UP)
    m.pop()
    return m


# ------------------------------------------------------------------ cobra


def _scales(local, _model, _part):
    x, y, z = local.T
    mark = np.sin(y * 0.8) * np.sin(np.arctan2(x, z) * 5) > 0.5
    return {}, np.where(mark, -0.13, 0.0).astype(np.float32)


SNAKE = Material("green", shift=-0.29, gloss=0.45, paint=_scales)
SNAKE_PLAIN = Material("green", shift=-0.27, gloss=0.5)
BELLY = stripes("tan", 1.2, 0.55, 0.13, 0.22, contrast=0.7)
TONGUE = Material("red", shift=-0.02, contrast=0.6)


def _hood_marks(local, _model, _part):
    """Por dentro do capelo, o peito claro em escamas largas, longe do queixo. A aba dele tem
    um fio claro, que a solta do piso escuro das ruínas."""
    x, y, z = local.T
    wide = np.abs(x)
    chest = (z > 0) & (wide < 8.4 - 0.045 * (y - 1.0) ** 2) & (y < 0.05 * wide**1.5 - 0.8)
    scales = 0.44 - 0.17 * (np.sin(y * 1.2 + 0.8) > 0.4)
    edge = (np.abs(z) < 1.4) & (y > -6.0)
    return {"tan": chest}, np.where(chest, scales, np.where(edge, 0.38, 0.0)).astype(np.float32)


HOOD = Material("green", shift=-0.19, contrast=0.72, paint=_hood_marks)
# O losango claro no meio das costas, por cima do pescoço. Os óculos da naja, pintados no
# capelo, tinham o meio tapado pelo pescoço, e as pontas pareciam duas alças.
BACK_MARK = [
    ".....c.....",
    "....ccc....",
    "...cc.cc...",
    "..cc.k.cc..",
    ".cc.kkk.cc.",
    "..tt.k.tt..",
    "...tt.tt...",
    "....ttt....",
    ".....t.....",
]


def _tube(m, points, radii, material, blend=2.0):
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        m.limb(a, b, ra, rb, material, blend=blend)


def snake(clip, t, view):
    """Naja verde enrolada, de peito claro, que estica o pescoço no bote."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.12)
    hood, rear, ahead, mood, mouth, sway = 1.0, 1.0, 0.0, "glare", 0.0, wave * 1.4
    if clip == "walk":
        sway = wave * 3.6
    elif clip == "windup":
        hood, rear, ahead, sway = 1.7, 1.12, -7.0, wave * 0.6
    elif clip == "lunge":
        hood, rear, ahead, mouth = 0.7, 0.66, 27.0 + wave * 2, 3.0
    elif clip == "recover":
        hood, rear, ahead, mood, mouth = 0.6, 0.66, 9.0, "tired", 0.8
    elif clip == "hit":
        hood, rear, ahead, mood, mouth = 0.7, 0.94, -10.0, "hurt", 1.4
    # De costas, quem se estica para a frente encolhe na tela, e o bote parecia um recuo. A
    # cabeça vai mais alto e mais longe, com o capelo colado nela, e a língua sai por cima.
    away = clip == "lunge" and view == "up"
    if away:
        hood, rear, ahead = 0.5, 0.98, 46.0 + wave * 3
    # Rolo no chão, em espiral, com a ponta do rabo no ar.
    points, radii = [], []
    for i in range(25):
        a = i / 24 * TAU * 1.9 + 0.5
        r = 17.6 - i * 0.44
        rise = max(0, 4 - i) * 2.6
        points.append((math.cos(a) * r, 4.2 + rise + i * 0.15 + 0.4 * math.sin(a * 2 + turn), math.sin(a) * r * 0.86 - 2))
        radii.append(1.0 + min(i, 8) * 0.44)
    _tube(m, points, radii, SNAKE, 1.0)
    start = np.array(points[-1])
    neck = [start, np.array([start[0] * 0.3, 12.0, -3.0]), np.array([sway * 0.6, 22.0 * rear, -3.0 + ahead * 0.35]), np.array([sway, 32.0 * rear, 3.0 + ahead])]
    _tube(m, neck, [4.6, 5.6, 4.6, 3.4] if away else [4.4, 5.4, 5.0, 4.2], SNAKE_PLAIN, 2.0)
    top = neck[-1]
    tilt = -12 + ahead * 1.7
    # Capelo aberto atrás da cabeça, com o peito claro na frente.
    high, far = (27.0, 0.78) if away else (22.4, 0.7)
    m.ball((sway * 0.8, high * rear, 2.0 + ahead * far), (6.4 + 6.4 * hood, 11.4, 3.2), HOOD, rot=(tilt, 0, 0), blend=1)
    m.limb((start[0] * 0.24, 8.0, -0.6), (sway * 0.6, 17.0 * rear, 1.8 + ahead * 0.42), 3.6, 4.2 if away else 5.2, BELLY)
    if view == "up":
        # Só de costas: de lado, no bote, aparecia metade dele, um V solto no pescoço.
        lying = np.array([0, neck[3][2] - neck[1][2], neck[1][1] - neck[3][1]])
        lying /= np.linalg.norm(lying)
        m.stamp(neck[2] + lying * 5.6, BACK_MARK, {"c": "#f6e3b6", "t": "#dfbf85", "k": "#0e2632"}, lying, depth=20)
    with m.push(tuple(top), (4 if mouth < 2 else -8, 0, sway * 1.5)):
        m.ball((0, 2.4, 0.6), (7.6, 5.4, 7.2), SNAKE_PLAIN)
        m.ball((0, 1.0, 7.2), (5.2, 3.5, 5.8), SNAKE_PLAIN, blend=3)
        m.ball((0, 3.6, 4.6), (6.6, 3.4, 4.2), SNAKE_PLAIN, blend=2)
        for side in (-1, 1):
            m.limb((side * 2.4, 5.8, 5.8), (side * 7.2, 5.0, 1.6), 1.5, 1.0, SNAKE_PLAIN, blend=1)
        if mouth:
            m.ball((0, -2.8 - mouth * 0.5, 7.2), (4.9, 1.4 + mouth * 0.9, 5.4), MOUTH)
            m.ball((0, -4.2 - mouth * 1.2, 6.2), (4.7, 1.7, 5.4), BELLY)
        # As presas aparecem até de boca fechada, e a língua passa quase o tempo todo de fora.
        for side in (-1, 1):
            m.limb((side * 2.9, -1.6, 11.0), (side * 2.7, -5.6 if mouth else -4.7, 11.4), 1.1, 0.4, FANG)
        if mouth > 2 or (not mouth and t < 0.7):
            low, flick = -mouth * 1.4, math.sin(turn * 2) * 1.2
            fork = np.array([0, 4.0, 18.0]) if away else np.array([0, -4.6 + low, 16.0])
            m.limb((0, -2.0 + low, 11.0), fork, 1.0, 0.9, TONGUE)
            for side in (-1, 1):
                m.limb(fork, fork + np.array([side * 2.4, (4.0 if away else -2.8) + flick, 2.6]), 0.9, 0.7, TONGUE)
        eyes(m, 5.2, 4.2, 5.8, mood, None, spread=0.5, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ morcego

BAT = fur("purple", -0.10, 0.06)
BAT_DARK = Material("purple", shift=-0.18)
BAT_CHEST = fur("purple", 0.10, 0.06)
MEMBRANE = Material("pink", shift=0.02, contrast=0.8)
MEMBRANE_FAR = Material("pink", shift=-0.16, contrast=0.8)


def bat(clip, t, view):
    """Morcego roxo com a membrana da asa rosada, da cor de dentro da orelha, para a batida
    aparecer também em cima de piso roxo. A origem fica no ar, no meio do corpo. De lado, a
    asa de longe vem para a frente, porque de quina ela era uma ponta fina encostada na
    orelha."""
    turn = t * TAU
    flap = math.sin(turn)
    m = figure(1.12)
    lean, mood, mouth, spread = 10.0, "glare", 1.0, 1.0
    # A ponta da asa chega depois do punho.
    late = 0.0
    if clip in ("idle", "walk"):
        # Na subida a asa se recolhe, e na descida ela se abre inteira e empurra o ar.
        late = math.sin(turn - 1.0) - flap
        spread = 1.0 - 0.20 * math.cos(turn)
    elif clip == "windup":
        flap, spread, lean = 1.1 + math.sin(turn) * 0.15, 0.7, -10.0
    elif clip == "lunge":
        flap, lean, mouth = 0.6 + math.sin(turn) * 0.7, 30.0, 2.4
    elif clip == "recover":
        flap, mood = math.sin(turn) * 0.6 - 0.5, "tired"
    elif clip == "hit":
        flap, mood, lean, mouth = -1.0, "hurt", -18.0, 1.6
    with m.push((0, 13.0 - flap * 1.6, 0), (lean, 0, 0)):
        m.ball((0, 0, 0), (7.4, 8.0, 6.6), BAT)
        m.ball((0, -1.4, 3.6), (5.0, 5.4, 3.6), BAT_CHEST, blend=1)
        for side in (-1, 1):
            # Asa em três dedos, com a membrana recortada entre eles.
            shoulder = np.array([side * 5.4, 3.0, -1.0])
            wrist = shoulder + np.array([side * 8.0 * spread, 7.0 * flap + 2.0, -2.0])
            tip = wrist + np.array([side * 11.0 * spread, 6.0 * flap - 3.0 + 7.0 * late, -4.0])
            middle = wrist + np.array([side * 7.0 * spread, 1.0 * flap - 9.0 + 3.5 * late, -3.0])
            low = wrist + np.array([side * 1.0 * spread, flap * 1.0 - 11.0, -1.5])
            inner = shoulder + np.array([side * 1.0, -9.0, -1.0])
            skin = MEMBRANE
            if view == "side" and side > 0:
                ahead = rotation(0, -45)
                wrist, tip, middle, low = (shoulder + ahead @ (point - shoulder) for point in (wrist, tip, middle, low))
                skin = MEMBRANE_FAR
            m.limb(shoulder, wrist, 1.9, 1.5, BAT_DARK)
            m.limb(wrist, wrist + np.array([side * 0.6, 3.0, 0.4]), 0.9, 0.4, CLAW)
            for finger in (tip, middle, low):
                m.limb(wrist, finger, 1.3, 0.6, BAT_DARK)
            for (a0, a1), (b0, b1) in (((wrist, wrist), (tip, middle)), ((wrist, wrist), (middle, low)), ((wrist, shoulder), (low, inner))):
                for k in range(1, 8):
                    u = k / 8
                    a, b = a0 * (1 - u) + a1 * u, b0 * (1 - u) + b1 * u
                    b = b + (a - b) * 0.22 * math.sin(u * math.pi)
                    m.limb(a + (b - a) * 0.06, b, 0.9, 0.9, skin)
            m.limb((side * 2.6, -6.6, 0.6), (side * 2.8, -10.4, 1.6), 1.4, 0.9, BAT_DARK)
        with m.push((0, 6.8, 2.6), (-lean * 0.7, 0, 0)):
            m.ball((0, 2.0, 0), (8.6, 7.6, 7.2), BAT)
            for side in (-1, 1):
                m.limb((side * 5.0, -1.0, 1.0), (side * 10.0, -3.6, -0.6), 3.4, 0.7, BAT, blend=1.5)
                with m.push((side * 5.4, 7.4, -0.6), (0, 0, side * (-20 if mood != "hurt" else -42))):
                    m.cylinder((0, 3.8, 0), 4.0, 5.8, BAT, top=0.5, round=0.5, blend=1.5)
                    m.cylinder((0, 3.2, 1.4), 2.5, 4.2, Material("pink", shift=-0.05), top=0.4, round=0.3)
            m.ball((0, -0.4, 6.0), (3.6, 2.4, 2.4), BAT_CHEST, blend=2)
            m.ball((0, 0.8, 8.2), (1.4, 1.0, 0.9), BAT_DARK)
            if mouth:
                m.ball((0, -2.8 - mouth * 0.3, 5.4), (3.0, 0.9 + mouth * 0.6, 2.1), MOUTH)
                for side in (-1, 1):
                    m.limb((side * 2.0, -1.8, 7.2), (side * 1.9, -4.8, 7.2), 0.9, 0.35, FANG)
            eyes(m, 4.2, 3.0, 6.2, mood, None, spread=0.36, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ macaco

MONKEY = fur("brown", -0.15, 0.06)


def _lit_back(edge):
    """O pelo do macaco com uma beira clara só por trás: de costas, a orelha, o ombro e a
    cabeça eram o mesmo marrom, numa mancha só."""

    def paint(local, model, part):
        other, tone = MONKEY.paint(local, model, part)
        return other, tone + np.where((local[:, 2] < 0) & edge(*local.T), 0.26, 0.0).astype(np.float32)

    return Material("brown", shift=-0.15, paint=paint)


MONKEY_EAR = _lit_back(lambda x, y, _z: np.hypot(x / 4.6, y / 5.0) > 0.60)
MONKEY_SHOULDER = _lit_back(lambda _x, y, _z: y < 3.6)
MONKEY_SKIN = Material("tan", shift=0.06)
HUSK = fur("brown", 0.16, 0.06)
TUFT = Material("wood", shift=0.05)
MONKEY_EYE = {"k": "#120d18", "w": "#ffffff"}
# De costas e de perfil o rabo sai para trás e fecha um caracol. De frente o corpo o esconderia,
# e o caracol ao lado do braço parecia a asa de uma xícara: ele sobe de lado e a ponta vira para
# fora. São os pontos dele, para o lado e para cima.
TAIL_BEHIND = np.array([0.55, 0.0, -0.83])
TAIL_BESIDE = ((8.0, 1.0), (14.0, 3.0), (18.0, 7.0), (19.2, 12.0), (19.6, 16.6), (21.4, 20.2), (24.8, 21.2), (27.4, 18.8), (26.8, 15.6), (24.2, 15.4))

FLESH = Material("bone", shift=0.26, contrast=0.6)
HOLLOW = Material("bone", shift=0.02, contrast=0.6)


def coconut(m, at=(0, 0, 0), turn=0.0):
    """O mesmo coco na mão do macaco e no ar. turn de 0 a 1 dá uma volta."""
    with m.push(at, (0, 0, -360 * turn), 1.25):
        m.ball((0, 0, 0), 8.0, HUSK)
        m.limb((0, 6.4, 0), (1.4, 9.4, 0), 1.6, 0.8, TUFT)
        for x, y in ((-2.6, -1.4), (2.6, -1.4), (0, 2.4)):
            m.stamp((x, y, 7.4), ["kk", "kk"], {"k": "#120d18"}, depth=9)


def coconut_burst(t):
    """O coco racha no chão: as metades rolam uma para cada lado, com lascas da
    casca. t vai de 0 a 1, e no fim tudo encolhe."""
    m = figure(1.2 * (1 - 0.85 * max(0.0, (t - 0.72) / 0.28)))
    m.hole = 0.0
    run = 1 - (1 - t) ** 2
    hop = 17.0 * abs(math.sin(min(1.0, t * 1.6) * math.pi)) if t < 0.63 else 5.0 * math.sin((t - 0.63) / 0.37 * math.pi)
    for i, side in enumerate((-1, 1)):
        with m.push((side * (4.0 + 15.0 * run), 4.0 + hop * (1.0 - 0.3 * i), i * 6.0 - 2.0), (0, 30 * side, side * (90 - 440 * run))):
            m.cylinder((0, -1.6, 0), 4.4, 4.0, HUSK, top=8.0, round=2.4)
            m.cylinder((0, 2.4, 0), 6.9, 0.6, FLESH)
            m.cylinder((0, 2.9, 0), 4.6, 0.4, HOLLOW)
    rng = np.random.default_rng(3)
    for i in range(7):
        a, far, high = i * 2.4 + 0.5, (6.0 + rng.uniform(8, 22) * run), rng.uniform(12, 26) * 4 * t * (1 - t)
        with m.push((math.cos(a) * far, 1.0 + high, math.sin(a) * far * 0.8), tuple(rng.uniform(-360, 360, 3) * run)):
            m.box((0, 0, 0), (3.0, 0.9, 2.0), HUSK, round=0.5)
            m.box((0, 0.9, 0), (2.4, 0.5, 1.5), FLESH, round=0.3)
    m.pop()
    return m


def monkey(clip, t, view, lifted=None):
    """Macaco cabeçudo de rabo em caracol, que não sai do lugar e joga coco. Parado, ele
    respira duas vezes por volta, passa o peso de um pé para o outro e olha em volta. lifted
    é quanto do caminho o coco já fez, de trás das costas até o alto."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.18)
    drop, lean, stride, mood, mouth, ball = 0.0, 4.0, 0.0, "grumpy", 0.0, False
    # O peso para um pouco em cada pé, e a cabeça, os braços e o rabo chegam depois.
    calm = clip == "idle"
    weight, breath, late, later = 0.0, 0.0, 0.0, wave
    if calm:
        weight, breath = 1.3 * wave - 0.3 * wave**3, math.sin(2 * turn - 0.6)
        late, later = math.sin(turn - 0.7), math.sin(turn - 1.4)
    left, right = (-12.8 + later, 10.4 + breath * 0.8 - weight * 0.5, 6.6), (12.8 + later, 10.4 + breath * 0.8 + weight * 0.5, 6.6)
    if clip == "throw_windup":
        lean, ball, drop = -10.0, True, 1.5
        left, right = (-6.4, 37.0 + wave, -1.0), (6.4, 37.0 + wave, -1.0)
    elif clip == "throw":
        lean, stride, mouth = 22.0, 6.0, 1.6
        left, right = (-6.0, 17.0, 20.0), (6.0, 17.0, 20.0)
    elif clip == "hit":
        lean, mood, mouth = -16.0, "squint", 1.6
        left, right = (-17.0, 23.0, 4.0), (17.0, 23.0, 4.0)
    if calm and 0.80 < t < 0.85:
        mood = "shut"
    hip = np.array([weight * 1.1, 9.6 - drop + breath * 0.3, 0])
    for side in (-1, 1):
        leg(m, hip + np.array([side * 4.4, 0, 0]), (side * 5.6, 2.4, -side * stride), 4.0, MONKEY, MONKEY_SKIN, foot_size=(4.2, 2.5, 5.8), bend=2.8)
    turned = (lean, 0, -weight * 2.4)
    with m.push(tuple(hip), turned):
        m.ball((0, 5.0 + breath * 0.3, 0), (8.0 + breath * 0.4, 8.6 + breath * 0.3, 7.0 + breath * 0.3), MONKEY)
        # O pescoço só aparece quando o corpo se estica entre duas poses.
        m.limb((0, 9.0, 0), (0, 19.0, 0.6), 5.4, 5.8, MONKEY)
        m.ball((0, 4.4 + breath * 0.3, 3.6 + breath * 0.4), (5.8 + breath * 0.3, 6.6 + breath * 0.3, 4.2), MONKEY_SKIN)
        # O rabo balança mais quanto mais perto da ponta.
        points, radii = [(0, 0, -5.6)], [2.1]
        for i, (aside, high) in enumerate(TAIL_BESIDE):
            a, r = -1.1 + i * (0.66 + later * 0.03) + later * 0.18, 7.4 - i * 0.5
            behind = tuple(TAIL_BEHIND * (16.0 + math.cos(a) * r) + np.array([0, 9.0 + math.sin(a) * r, 0]))
            points.append((aside + later * i * 0.14, high - abs(later) * i * 0.05, -4.0) if view == "down" else behind)
            radii.append(2.1 - i * 0.06)
        _tube(m, points, radii, MONKEY, 1.0)
        ends = []
        for hand, side in ((left, -1), (right, 1)):
            goal = inside(hand, hip, turned)
            ends.append(arm(m, (side * 6.2, 10.4, 0), goal, 9.6, 9.6, 3.3, MONKEY_SHOULDER, (side * 1.0, -0.4, -0.5), hand_r=(3.5, 3.4, 3.5), paw=MONKEY_SKIN))
        if ball:
            # Vindo de trás, ele passa primeiro por detrás da cabeça.
            under = 1.0 - (1.0 if lifted is None else lifted)
            middle = (ends[0] + ends[1]) / 2
            coconut(m, (middle[0], middle[1] + 7.0 - 6.0 * under, middle[2] - 8.0 * under))
        elif lifted is not None:
            coconut(m, (0, 9.0, -13.0))
        with m.push((0, 18.4 + breath * 0.4, 1.8), (-lean * 0.8 + breath, late * 7.0, late * 2.4)):
            m.ball((0, 3.0, 0), (11.4, 10.4, 9.8), MONKEY)
            for x, z in ((0, 0), (-2.4, 0.6), (2.4, -0.6)):
                m.limb((x * 0.6, 11.0, z), (x * 1.6, 15.6 - abs(x), z), 2.6, 0.7, MONKEY, blend=1.5)
            for side in (-1, 1):
                m.ball((side * 11.8, 2.6, -0.6), (4.6, 5.0, 2.5), MONKEY_EAR)
                m.ball((side * 12.0, 2.6, 1.2), (2.9, 3.4, 1.8), MONKEY_SKIN)
                m.ball((side * 4.0, 4.6, 6.4), (4.8, 4.6, 3.9), MONKEY_SKIN)
            m.ball((0, -2.0, 7.4), (7.2, 5.0, 4.8), MONKEY_SKIN, blend=2)
            m.stamp((0, 0.8, 11.4), ["kk.kk"], {"k": "#3a2228"}, depth=6)
            if mouth:
                m.ball((0, -4.0 - mouth * 0.4, 10.6), (3.6, 1.0 + mouth, 2.1), MOUTH)
            else:
                m.stamp((0, -3.6, 12.0), [".kkkkk.", "k.....k"], {"k": "#3a2228"}, depth=6)
            eyes(m, 4.6, 5.2, 9.8, mood, MONKEY_EYE, spread=0.2, depth=7)
    m.pop()
    return m


# ------------------------------------------------------------------ tatu


def _plates(local, _model, _part):
    """Cintas de placa atravessadas, cada uma com a borda clara."""
    _x, y, z = local.T
    step = (z + 40.0) % 5.4
    shift = np.where(step < 1.0, -0.26, np.where(step > 4.2, 0.10, 0.0))
    return {}, np.where(y > -4.0, shift, 0.0).astype(np.float32)


PLATES = Material("iron", shift=0.06, gloss=0.35, paint=_plates)
PLATE = Material("iron", shift=0.04, gloss=0.3)
PLATE_EDGE = Material("iron", shift=-0.08)
# As rachaduras da parede que a bomba abre: de longe já se sabe o que quebra a casca.
SHELL_CRACK = {"k": "#17151f", "w": "#c9d9ea"}
SKIN = Material("tan", shift=0.04)
ARMADILLO_EYE = {"k": "#120d18", "w": "#ffffff"}


def armadillo(clip, t, view):
    """Tatu de placas de pedra, de quatro, com o focinho comprido."""
    turn = t * TAU
    wave = math.sin(turn)
    walking = clip == "walk"
    m = figure(1.2)
    drop = 2.6 if clip == "hit" else 0.0
    mood = "hurt" if clip == "hit" else "angry"
    bob = abs(math.cos(turn)) * 1.2 if walking else wave * 0.4
    stride = 7.4 if view == "side" else 11.0
    for z, phase in ((8.0, 0.0), (-8.0, 0.5)):
        for side in (-1, 1):
            dz, up = footfall(t + phase + (0.5 if side > 0 else 0.0), stride, 2.8) if walking else (0, 0)
            m.limb((side * 7.6, 8.0 - drop, z), (side * 8.2, 2.6 + up, z + dz), 3.6, 3.0, SKIN)
            m.ball((side * 8.2, 2.2 + up, z + dz + 1.6), (3.5, 2.3, 4.2), SKIN)
            for k in (-1, 1):
                m.limb((side * 8.2 + k * 1.6, 1.8 + up, z + dz + 4.6), (side * 8.2 + k * 1.8, 1.0 + up, z + dz + 7.0), 0.9, 0.4, CLAW)
    with m.push((0, 9.4 - drop + bob, 0)):
        m.ball((0, 3.0, 0), (13.0, 11.6, 16.0), PLATES)
        m.ring((0, -1.4, 0), 12.0, 1.8, PLATE_EDGE)
        for side in (-1, 1):
            crack(m, "short", (side * 12.0, 6.0, 3.0), (side, 0.5, 0.1), SHELL_CRACK, side < 0)
            crack(m, "short", (side * 6.6, 11.4, -6.0), (side * 0.5, 1, -0.3), SHELL_CRACK, side > 0)
        crack(m, "short", (-1.0, 13.4, 5.0), (0, 1, 0.5), SHELL_CRACK)
        m.limb((0, 0, -14.0), (2.0 + wave, -5.4, -24.0), 3.4, 1.0, PLATE, blend=1)
        with m.push((0, 1.4 - drop * 0.8, 15.0), (6 + drop * 4, 0, wave * 2 if walking else 0)):
            m.ball((0, 1.8, 0), (7.6, 6.8, 7.0), SKIN)
            m.limb((0, 0.6, 3.0), (0, -1.8, 13.0), 4.8, 2.4, SKIN, blend=3)
            m.ball((0, -1.4, 15.2), (1.9, 1.6, 1.4), Material("pink", shift=-0.05))
            # Escudo da testa, no material do casco.
            m.ball((0, 5.6, -0.4), (6.8, 4.4, 6.4), PLATE)
            m.ball((0, 4.4, 5.0), (3.4, 2.6, 4.0), PLATE, blend=2)
            for side in (-1, 1):
                with m.push((side * 5.4, 9.0, -2.4), (-8, 0, side * -18)):
                    m.ball((0, 2.4, 0), (2.7, 5.0, 1.7), PLATE_EDGE)
                    m.ball((0, 2.0, 1.0), (1.6, 3.4, 1.2), Material("pink", shift=-0.02))
            eyes(m, 5.0, 2.8, 5.6, mood, ARMADILLO_EYE, spread=0.5, depth=6)
    m.pop()
    return m


# ------------------------------------------------------------------ bolha de lava


def _molten(local, _model, _part):
    """Lava com veios mais claros, que clareia para baixo, onde está mais quente."""
    x, y, z = local.T
    vein = np.sin(x * 0.42 + np.sin(y * 0.55 + z * 0.3) * 1.6) + np.sin(z * 0.38 - y * 0.3)
    return {}, (np.clip(-y * 0.022, -0.16, 0.22) + np.where(vein > 0.9, 0.13, np.where(vein < -1.1, -0.12, 0.0))).astype(np.float32)


MAGMA = Material("fire", shift=0.10, contrast=0.55, paint=_molten)
SPILL = Material("fire", shift=0.24, contrast=0.5)
# Mais escura do que parece certo na folha: o fogo dela mesma a clareia no jogo.
BASALT = Material("keep_wall", shift=-0.17, contrast=1.15)
FLAMES = [Material("fire", glow=g) for g in (0.42, 0.62, 0.86)]
EYE_GLOW = Material("fire", glow=0.94)
# As placas da casca: giro em volta do corpo, altura e tamanho. A da frente é a máscara.
SLABS = (
    (58, 34, 5.6), (-58, 34, 5.8), (104, 14, 5.2), (-104, 14, 5.4), (148, 30, 5.8), (-148, 30, 5.6), (180, 2, 5.4),
    (90, 54, 4.6), (-90, 54, 4.6), (180, 56, 4.8), (140, -14, 4.4), (-140, -14, 4.4), (66, -8, 3.8), (-66, -8, 3.8),
)


def lava(clip, t):
    """Bolha de lava derretida, com placas de pedra boiando em volta dela, máscara de
    olhos acesos, boca aberta e fogo saindo do alto."""
    turn = t * TAU
    m = figure(1.1)
    squash, lean, loose = 1.0 + math.sin(turn) * 0.04, 0.0, 0.0
    if clip == "walk":
        squash, lean = 1.0 + math.sin(turn * 2) * 0.07, 7.0
    elif clip == "hit":
        squash, lean, loose = 0.86, -14.0, 2.6
    wide = 1.0 / math.sqrt(squash)
    size = np.array([15.4 * wide, 13.0 * squash, 13.8 * wide])
    # A barra derretida escorre em gomos, que avançam um de cada vez.
    m.ball((0, 1.6, -1), (17.6 * wide, 3.4, 15.0 * wide), SPILL)
    for i in range(7):
        a = math.radians(-90 + i * 60)
        push = 1.0 + 0.10 * math.sin(turn + i * 2.1)
        m.ball((math.cos(a) * 14.2 * push, 1.9, math.sin(a) * 11.6 * push), (4.8, 2.7, 4.4), SPILL, blend=2)
    with m.push((0, 1.6, 0), (lean, 0, math.sin(turn) * 3.0 if clip == "walk" else 0)):
        middle = np.array([0, 12.6 * squash, 0])
        m.ball(middle, size, MAGMA, blend=3)
        for i, (around, height, big) in enumerate(SLABS):
            a, e = math.radians(around), math.radians(height)
            way = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
            drift = 0.5 * math.sin(turn + i * 2.4) + loose
            with m.push(middle + way * (size + drift), along(way / size)):
                m.stone((0, 0, 0), (big, 2.5, big * 0.86), BASALT, rot=(0, 47 * i, 0))
        # A máscara salta do corpo, com o cenho no meio, e a boca fica num focinho com
        # queixo de pedra: de lado, a cara tem perfil em vez de acabar na beira da bolha.
        front = size[2] + 3.4
        with m.push(middle + np.array([0, 3.4 * squash, front - 3.4 + loose * 0.5]), (-10, 0, 0)):
            for side in (-1, 1):
                m.box((side * 5.4, 0.6, -0.6), (6.4, 3.9, 3.6), BASALT, rot=(0, side * 16, side * 14), round=1.2)
                m.box((side * 5.2, 3.2 + loose * 0.4, 2.4), (5.6, 1.5, 2.0), BASALT, rot=(0, side * 16, side * (24 - loose * 6)), round=0.8)
                if clip != "hit":
                    m.limb((side * 2.6, -1.2, 3.1), (side * 7.4, 0.4, 2.0), 0.9, 2.3, EYE_GLOW)
            m.box((0, 2.2, 0.8), (2.8, 3.4, 3.4), BASALT, round=0.9)
        jaw = 1.0 + 0.5 * math.sin(turn) if clip != "hit" else 2.6
        mouth = middle + np.array([0, -4.8 * squash, front - 1.6])
        m.ball(mouth - np.array([0, 0.6, 5.0]), (8.4, 5.0, 5.4), MAGMA, blend=5)
        m.ball(mouth, (6.2, 2.2 + jaw * 0.6, 1.8), Material("fire", glow=0.94))
        m.box(mouth - np.array([0, 3.6 + jaw * 0.5, 1.8]), (5.2, 1.4, 2.8), BASALT, round=1.0)
        for x, tall, up in ((-3.6, 3.6, 1), (3.6, 3.6, 1), (0, 3.0, -1)):
            root = mouth + np.array([x, up * (2.8 + jaw * 0.5), 0.9])
            m.limb(root, root - np.array([0, up * tall, -0.5]), 2.0, 0.6, BASALT)
        # A cratera, de onde sai o fogo.
        top = middle[1] + size[1] - 1.4
        for i in range(6):
            a = math.tau * i / 6 + 0.4
            m.stone((math.cos(a) * 6.0, top + 0.6, -1.0 + math.sin(a) * 5.4), (2.7, 2.7, 2.5), BASALT, rot=(20 * math.sin(a), 61 * i, 0))
        # Línguas escuras nas quinas, claras nos lados e a comprida no meio, para o fogo ter
        # as três cores de qualquer ângulo.
        blow = -lean * 0.22
        for i in range(9):
            a = math.tau * (i - 1) / 8
            flick = math.sin(turn + i * 1.9)
            if i == 0:
                far, tall, fat, tone = 0.0, 17.0, 4.2, 1
            elif i % 2:
                far, tall, fat, tone = 4.4, 6.0, 2.2, 2
            else:
                far, tall, fat, tone = 4.0, 11.4, 2.9, 0
            x, z = math.cos(a) * far, math.sin(a) * far * 0.8 - 1.2
            high = tall * (0.88 + 0.12 * math.sin(turn * 2 + i * 1.3))
            waist = (x * 1.05 + flick * 0.6, top + high * 0.46, z + blow * 0.4)
            m.limb((x, top - 1.0, z), waist, fat, fat * 0.78, FLAMES[tone], blend=0.8)
            m.limb(waist, (x * 0.6 + flick * 2.0, top + high, z * 0.7 + blow), fat * 0.78, 0.5, FLAMES[tone], blend=0.8)
        if clip == "hit":
            eyes(m, 5.4, middle[1] + 3.6 * squash, front, "hurt", {"k": "#fff5b4"}, spread=0.25)

    m.pop()
    return m
