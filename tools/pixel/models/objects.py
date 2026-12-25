"""Objetos das salas: baú, caixa, bloco pesado, estaca, totem e os mecanismos
que ficam de pé no chão."""

import math
from functools import partial

import numpy as np

from ..sdf import LIGHT, PITCH, Material, Model, rotation
from .doors import KEYHOLE, deep
from .props import grain

IRON = Material("iron", gloss=0.4, shift=0.03)
DARK_IRON = Material("iron", shift=-0.12)
STEEL = Material("steel", gloss=0.8, shift=0.04)
GOLD = Material("gold", gloss=0.7, shift=0.03)
RED = Material("red", gloss=0.35, shift=0.0)
DARK = Material("coat", shift=-0.3)
STONE = Material("slate", shift=0.05, gloss=0.1)
STONE_LOW = Material("slate", shift=-0.08)
STONE_LIGHT = Material("slate", shift=0.16)
WOOD = grain("wood", shift=0.02, axis=0)
WOOD_UP = grain("wood", shift=0.0, axis=1)
WOOD_DEEP = grain("wood", shift=-0.02, axis=2)
GLOW_GOLD = Material("gold", glow=0.95)
WARM = Material("gold", glow=0.72)
COAL = Material("iron", shift=-0.27)
LID = Material("red", gloss=0.35, shift=-0.12)
LINING = Material("red", glow=0.17, paint=lambda local, _point, _part: ({}, local[:, 2] * 0.012))
MOUTH = Material("coat", shift=-0.6)
EMBER = Material("fire", glow=0.62)


def _gleaming(at):
    """O ouro com um risco de luz inclinado, que cruza a peça parada da esquerda para a direita.
    at é onde ele toca o chão, e sem ele o ouro está em repouso."""
    if at is None:
        return GOLD

    def paint(_local, point, _part):
        away = np.abs(point[:, 0] + point[:, 1] * 0.5 - at)
        return {}, np.select([away < 1.7, away < 3.4], [0.50, 0.18], 0.0).astype(np.float32)

    return Material("gold", gloss=0.7, shift=0.03, paint=paint)


PAW = [
    "..kk..kk..",
    "..kk..kk..",
    "k........k",
    "kk.kkkk.kk",
    "k.kkkkkk.k",
    "..kkkkkk..",
    "..kkkkkk..",
    "...kkkk...",
]


# Quantos graus a tampa do baú gira até encostar atrás, e o raio dos cantos dela.
LID_TURN, LID_CORNER = 156.0, 7.0


def _barrel(wide, deep, corner=6.0):
    """A altura da curva de dentro da tampa em cada ponto, com as duas pontas arredondadas."""

    def height(x, along):
        end = np.clip((np.abs(x) - wide + corner) / corner, 0, 1)
        return deep * np.sqrt(np.clip(1 - (along / deep) ** 2, 0, 1) * np.clip(1 - end**2, 0, 1))

    return height


def _lining(turn, wide, deep, lit):
    """O forro da tampa, que é oca. Cada ponto da abertura mostra o tom do fundo que se vê por
    ele: escuro no alto, onde a curva olha para baixo, e claro junto da dobradiça."""
    height, look = _barrel(wide, deep), math.radians(turn) - PITCH
    rise, run = math.sin(look), -math.cos(look)
    # A luz está no espaço da câmera, e aqui ela é a que a tampa vê.
    lx, ly, lz = LIGHT @ rotation(-math.degrees(look))

    def paint(local, _point, _part):
        x, along, far = local[:, 0], local[:, 2], np.zeros(len(local))
        for _ in range(90):
            far += np.where(rise * far < height(x, along + run * far), 0.4, 0.0)
        at, step = along + run * far, 0.3
        across = (height(x + step, at) - height(x - step, at)) / (2 * step)
        down = (height(x, at + step) - height(x, at - step)) / (2 * step)
        tone = 0.05 + 0.52 * np.clip((across * lx - ly + down * lz) / np.sqrt(1 + across**2 + down**2), 0, 1)
        if lit:
            tone += 0.18 * np.clip(1 - (along + deep) / 12.0, 0, 1)
        strap = np.abs(np.abs(x) - 7.6) < 1.0
        return {"gold": strap}, (tone + np.where(strap, 0.12, 0.0)).astype(np.float32)

    return Material("wine", glow=0.0, paint=paint)


def _mouth(back, front, wide, lit):
    """A boca do baú mostra a tábua de trás, que escurece até o preto. Com o prêmio ainda lá
    dentro, a luz dele sobe do fundo."""

    def paint(_local, point, _part):
        x, z = np.abs(point[:, 0]), point[:, 2]
        deep = (z - back) * math.tan(PITCH)
        board = (x > wide - 1.8) & (deep < 6.5) | (deep < 2.0)
        tone, black = np.where(board, 0.20, 0.05), (deep >= 4.4) & (x <= wide - 1.8)
        glow = 0.92 - (front - z) / 14.0 - (x / 17.0) ** 8
        gold = glow > 0.20 if lit else np.zeros(len(x), bool)
        return {"coat": black & ~gold, "gold": gold}, np.where(gold, np.clip(glow, 0, 0.82), tone).astype(np.float32)

    return Material("wine", glow=0.0, paint=paint)


def _panel(shift):
    """O painel da frente: a beira do alto na luz e a de baixo na sombra."""
    tones = lambda _local, at, _part: ({}, np.select([at[:, 1] > 13.4, at[:, 1] > 6.6], [0.26, 0.10], -0.07).astype(np.float32))
    return Material("red", contrast=0.35, shift=shift, paint=tones)


def _open_lid(m, t, wide, deep, gold, full):
    """A tampa em meia cana, na dobradiça: a casca vermelha de pontas de ouro, o forro e a
    moldura de cantos redondos."""
    turn, ends = LID_TURN * t, lambda local: np.abs(local[:, 0]) > wide - 5.0
    shell = Material("red", gloss=0.4, shift=-0.12 if full else -0.28, paint=lambda local, _at, _part: ({"gold": ends(local)}, 0.15 * ends(local)))
    with m.push((0, 17.4, -26.0), (-turn, 0, 0)):
        m.vault((0, 0.4, deep), wide, deep, shell, round=6.0)
        m.vault((0, -0.4, deep), wide - 1.4, deep - 1.2, _lining(turn, wide - 2.6, deep - 1.6, full), round=6.0)
        m.box((0, 0.2, 0.6), (wide - 2.0, 1.3, 1.1), Material("gold", shift=-0.36))
        thick, front = 1.9, 2 * deep - LID_CORNER
        bend = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (0, 22.5, 45, 67.5, 90)]
        half = [(wide - thick, 0.0)] + [(wide - LID_CORNER + (LID_CORNER - thick) * c, front + (LID_CORNER - thick) * s) for c, s in bend]
        path = half + [(-x, z) for x, z in reversed(half)]
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            m.limb((ax, 0.2, az), (bx, 0.2, bz), thick, thick, gold)
        m.box((0, -1.4, 2 * deep - 1.6), (4.2, 2.4, 2.6), gold, round=0.9)


def chest(t, full=True, gleam=None):
    """Baú vermelho de cantos de ouro. t é quanto a tampa abriu, de 0 a 1. full é o que
    ainda tem o prêmio dentro, e sem ele o ouro e o vermelho descem um tom. gleam é o lugar do
    risco de luz no ouro."""
    m = Model()
    wide, half, z = 20.0, 13.5, -13.5
    gold = _gleaming(gleam) if full else Material("gold", gloss=0.18, shift=-0.17, contrast=0.85)
    red = _panel(0.0 if full else -0.17) if t > 0 else RED
    m.box((0, 8.6, z), (wide, 8.6, half), red, round=1.6)
    for x in (-wide + 2.4, wide - 2.4):
        m.box((x, 8.6, z), (3.0, 9.2, half + 0.8), gold, round=1.2)
    m.box((0, 1.8, z), (wide + 0.6, 1.8, half + 0.8), gold, round=0.9)
    m.box((0, 16.2, z + half - 0.6), (wide, 1.7, 1.5), gold, round=0.7)
    if t > 0:
        # A boca, a fechadura, que a lingueta cobria, e a tampa, que fica um pouco menor que a
        # caixa por estar mais longe de quem olha.
        back, front, inner = 1.6 - 2 * half, -2.0, wide - 2.4
        m.box((0, 17.2, (back + front) / 2), (inner, 0.9, (front - back) / 2), _mouth(back, front, inner, full))
        m.box((0, 12.0, 0.4), (4.8, 5.2, 1.6), gold, round=1.0)
        m.stamp((0, 11.4, 2.2), KEYHOLE, {"k": "#120d18"}, depth=7)
        _open_lid(m, t, wide - 1.4 * min(t, 1.0), half - 1.5 * min(t, 1.0), gold, full)
        return m
    with m.push((0, 17.4, z - half + 1)):
        m.vault((0, 0.6, half - 1), wide, half + 0.2, LID, round=1.4)
        for x in (-wide + 2.4, wide - 2.4):
            m.vault((x, 0.4, half - 1), 3.0, half + 1.0, gold, round=1.0)
        m.box((0, -3.6, half - 1), (wide - 1, 3.8, half - 1), RED)
        m.box((0, 0.6, 2 * half - 1.2), (4.8, 5.6, 1.9), gold, round=1.3)
        m.stamp((0, 0.0, 2 * half + 1.6), KEYHOLE, {"k": "#120d18"}, depth=7)
    return m


def crate():
    """Caixa leve de ripas, com cantoneiras."""
    m = Model()
    wide, tall, half = 22.4, 14.6, 13.0
    m.box((0, tall, -half), (wide - 1.5, tall - 1, half - 1.5), WOOD, round=0.6)
    for y in (3.0, 2 * tall - 3.0):
        m.box((0, y, -0.8), (wide, 2.8, 1.8), WOOD, round=0.8)
        m.box((0, y, -2 * half + 0.8), (wide, 2.8, 1.8), WOOD, round=0.8)
    for x in (-wide + 2.6, wide - 2.6):
        m.box((x, tall, -0.6), (2.8, tall, 2.2), WOOD_UP, round=0.8)
        m.box((x, 2 * tall - 1.0, -half), (2.8, 1.8, half), WOOD_DEEP, round=0.8)
    m.box((0, tall, -0.4), (2.6, 21.5, 1.4), WOOD_UP, rot=(0, 0, 54), round=0.7)
    for x in (-wide + 2.6, wide - 2.6):
        for y in (3.0, 2 * tall - 3.0):
            m.ball((x, y, 2.0), 1.2, IRON)
    return m


def _inlay(gem, local, _model, _part):
    """Moldura rebaixada igual nas seis faces do bloco pesado, com o losango no meio."""
    a = np.sort(np.abs(local), axis=1)
    mid = a[:, 1]
    groove = (mid > 13.4) & (mid < 15.6)
    center = np.abs(a[:, 0]) + mid < 8.4
    ring = (np.abs(a[:, 0]) + mid < 10.6) & ~center
    shift = np.where(groove, -0.22, 0.0) + np.where(ring, -0.24, 0.0)
    # Aceso, o miolo do losango é o mais claro.
    heat = 0.10 if gem == "red" else np.clip(0.52 - (np.abs(a[:, 0]) + mid) * 0.045, 0.16, 0.48)
    return {gem: center}, shift.astype(np.float32) + np.where(center, heat, 0).astype(np.float32)


BLOCK = Material("slate", shift=0.02, gloss=0.15, paint=partial(_inlay, "red"))
LIT_BLOCK = Material("slate", shift=0.02, gloss=0.15, paint=partial(_inlay, "fire"))


def heavy_block(progress=0.0, axis="side", lit=False):
    """Cubo de pedra com a mesma face dos seis lados. No tombo ele gira sobre a
    aresta. O corpo anda em linha reta, e o modelo leva só a diferença. lit é o que já
    ficou preso no interruptor, com o losango da mesma cor da gema dele."""
    m = Model()
    half = 21.5
    turn = progress * math.pi / 2
    rise = half * (math.cos(turn) + math.sin(turn))
    along = (1 - (math.cos(turn) - math.sin(turn))) * 0.5 - progress
    ahead = along * 48
    sign = -1 if axis == "up" else 1
    at = (ahead, rise, -half) if axis == "side" else (0, rise, -half + deep(ahead) * sign)
    rot = (0, 0, -90 * progress) if axis == "side" else (90 * progress * sign, 0, 0)
    with m.push(at, rot):
        m.box((0, 0, 0), (half, half, half), LIT_BLOCK if lit else BLOCK, round=2.6)
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    m.ball((x * (half - 3.2), y * (half - 3.2), z * (half - 3.2)), 5.0, IRON)
    return m


def stake():
    """Poste de madeira com argola de ferro."""
    m = Model()
    z = -7
    m.cylinder((0, 1.8, z), 13.0, 1.8, STONE, round=1.2)
    for i in range(3):
        a = math.radians(-60 + 60 * i)
        m.limb((math.sin(a) * 6.0, 8.0, z + math.cos(a) * 6.0), (math.sin(a) * 12.0, 2.6, z + math.cos(a) * 9.0), 3.0, 2.2, WOOD_UP, blend=1.5)
    m.cylinder((0, 20, z), 7.8, 18.6, WOOD_UP, top=7.0, round=1.2)
    m.cylinder((0, 39.4, z), 6.2, 0.8, Material("tan", shift=0.10), round=0.4)
    m.cylinder((0, 33.4, z), 8.2, 2.0, IRON, round=0.8)
    m.cylinder((0, 23, z), 8.6, 2.0, IRON, round=0.8)
    m.ball((0, 23, z + 8.8), 2.6, IRON)
    m.ring((0, 16.6, z + 10.2), 6.0, 1.7, STEEL, rot=(78, 0, 0))
    return m


def save_stone(lit=0.0, gleam=None):
    """Totem com a pata gravada. Aceso, a pata e a bacia brilham em ouro. gleam é o lugar do
    risco de luz no ouro do que está em repouso."""
    m = Model()
    z = -8
    gold = _gleaming(gleam)
    m.box((0, 2.2, z), (19, 2.2, 13), STONE_LOW, round=1.4)
    m.box((0, 6.0, z), (15.5, 2.4, 9.5), STONE, round=1.4)
    m.box((0, 25, z), (12.5, 18, 5.6), STONE_LIGHT, round=2.4)
    m.cylinder((0, 43, z), 12.6, 5.6, STONE_LIGHT, rot=(90, 0, 0), round=2.2)
    m.ring((0, 43, z + 4.4), 9.4, 1.5, gold if not lit else GLOW_GOLD, rot=(90, 0, 0))
    m.box((0, 17, z + 5.0), (8.6, 1.4, 1.3), gold, round=0.6)
    m.box((0, 12.6, z + 5.0), (8.6, 1.4, 1.3), gold, round=0.6)
    color = {"k": "#fff4b8" if lit > 0.5 else "#fbd45e" if lit else "#282f4a"}
    m.stamp((0, 42.4, z + 8), PAW, color, depth=9)
    m.stamp((0, 28.4, z + 8), ["..k..", ".kkk.", "kkkkk", ".kkk.", "..k.."], color, depth=9)
    for x in (-15.5, 15.5):
        m.ball((x, 6.6, z + 6), (3.4, 2.4, 3.0), Material("green", shift=0.0))
    return m


# Metade da largura e da altura do olho de pedra, e onde os cílios nascem, de -1 a 1.
EYE_WIDE, EYE_HIGH = 14.5, 9.8
LASHES = (-0.74, -0.40, 0.0, 0.40, 0.74)


def _stone_eye(t, stir=0.0):
    """O olho de pedra num relevo só: o aro de ouro, as pálpebras, o branco, a íris e a
    fenda. t é quanto ele abriu. Fechado, a linha das pálpebras é um arco com cílios, que
    treme de quem sonha: stir é quanto ela sobe."""

    def lid(u):
        return (stir - 3.4) * (1 - u * u)

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        u = np.clip(np.abs(x) / EYE_WIDE, 0, 1)
        half = EYE_HIGH * (1 - u**1.9)
        shut = lid(u)
        top, low = shut + (half * 0.92 - shut) * t, shut + (-half * 0.90 - shut) * t
        eye = (np.abs(y) < half) & (np.abs(x) < EYE_WIDE)
        frame = ~eye & (np.abs(y) < half + 2.6) & (np.abs(x) < EYE_WIDE + 2.4)
        white = eye & (y < top) & (y > low) & (t > 0.1)
        iris, slit = np.hypot(x, y * 0.92) < 5.4, (np.abs(x) < 1.7 * np.sqrt(np.clip(1 - (y / 5.0) ** 2, 0, 1)))
        line = eye & (np.minimum(np.abs(y - top), np.abs(y - low)) < 1.0)
        for root in LASHES if t < 0.1 else ():
            far = np.clip((lid(root) - y) / 5.2, 0, 1)
            line |= (np.abs(x - (root + 0.16 * root * far) * EYE_WIDE) < 0.95) & (far > 0) & (far < 1) & (np.abs(y) < half + 1.0)
        fold = eye & (np.abs(y - top - (half - top) * 0.60) < 0.6) & (t < 0.9)
        tone = np.zeros(len(x))
        tone[eye] = np.where(y > top, 0.10, 0.02)[eye]
        tone[fold] = -0.12
        tone[white] = 0.40 - 0.030 * np.clip(y - top + 4, 0, 4)[white] * 4
        tone[white & iris] = 0.06 + 0.10 * (y < 0)[white & iris]
        tone[line | (white & iris & slit)] = -0.9
        tone[frame] = 0.02
        lids = eye & ~white
        return {"purple": lids | line, "gold": frame & ~line, "bone": white & ~iris, "magenta": white & iris}, tone.astype(np.float32)

    return Material("slate", shift=0.04, gloss=0.35, paint=paint)


def eye_switch(t, stir=0.0):
    """Marco de pedra com um olho só. t é quanto ele abriu, e stir, quanto a pálpebra do
    fechado treme."""
    m = Model()
    z = -8
    m.box((0, 2.4, z), (19.0, 2.4, 9.5), STONE_LOW, round=1.4)
    m.box((0, 6.4, z), (16.6, 2.2, 8.0), STONE, round=1.0)
    m.box((0, 20.0, z), (17.2, 13.0, 5.8), STONE, round=2.2)
    m.cylinder((0, 32.0, z), 17.6, 5.8, STONE, rot=(90, 0, 0), round=2.0)
    m.ball((0, 31.0, z + 4.0), (19.0, 14.0, 5.6), _stone_eye(t, stir))
    m.ball((0, 13.2, z + 5.6), (2.8, 3.6, 2.0), Material("magenta" if t else "purple", glow=0.62 if t else None, gloss=0.8, shift=0.05))
    return m


def brazier(lit):
    """Braseiro de ferro no pé de pedra."""
    m = Model()
    z = -8
    m.cylinder((0, 1.8, z), 11.4, 1.8, STONE_LOW, round=1.2)
    m.cylinder((0, 7.2, z), 4.2, 4.6, STONE, top=5.6, round=0.6)
    m.cylinder((0, 16.2, z), 7.4, 4.6, IRON, top=13.0, round=1.2)
    m.cylinder((0, 21.4, z), 14.0, 1.6, GOLD, round=0.8)
    m.cylinder((0, 22.8, z), 11.6, 0.8, EMBER if lit else Material("iron", shift=-0.30))
    live = Material("fire", glow=0.40)
    for i, (x, d) in enumerate(((-6, 2), (1, -3), (6, 3), (-1, 5), (-3, -3), (7, -2))):
        m.box((x, 23.4, z + d), (2.7, 1.9, 2.5), live if lit and i % 3 else COAL, rot=(12 * i, 40 * i, 9 * i), round=0.9)
    return m


BLADES = ("red", "gold", "teal", "purple")


def pinwheel(t):
    """Cata-vento de quatro pás coloridas numa vareta."""
    m = Model()
    z = -4
    m.ball((0, 1.4, z), (8.0, 3.4, 6.6), STONE)
    m.limb((0, 1, z), (0, 37, z), 1.9, 1.7, WOOD_UP)
    with m.push((0, 38, z + 4), (0, 0, -360 * t)):
        for i, ramp in enumerate(BLADES):
            paint = Material(ramp, shift=0.06, gloss=0.3)
            fold = Material(ramp, shift=-0.18)
            with m.push((0, 0, 0), (0, 0, 90 * i)):
                m.limb((0, 1, 0.4), (0, 15, 1.4), 1.6, 3.4, paint)
                m.limb((0, 15, 1.4), (6.6, 10.5, 2.4), 3.4, 2.6, paint, blend=2)
                m.limb((1.6, 3, 1.4), (6.6, 10.5, 2.4), 1.4, 2.4, fold, blend=1)
        m.ball((0, 0, 3.4), 3.0, GOLD)
    return m


def fan(t):
    """Ventilador: tambor de ferro com a hélice, virado para onde sopra."""
    m = Model()
    m.box((0, 2.4, 0), (15, 2.4, 11), STONE_LOW, round=1.4)
    m.box((0, 7.4, 0), (8, 4, 7), STONE, round=1.0)
    with m.push((0, 28, 0)):
        m.cylinder((0, 0, -2), 17.4, 6.4, IRON, rot=(90, 0, 0), round=1.6)
        m.ring((0, 0, 5.4), 15.6, 2.5, GOLD, rot=(90, 0, 0))
        m.cylinder((0, 0, 3.6), 13.6, 1.2, DARK, rot=(90, 0, 0))
        with m.push((0, 0, 6.0), (0, 0, -120 * t)):
            for i in range(3):
                with m.push((0, 0, 0), (0, 0, 120 * i)):
                    m.ball((1.6, 7.2, 0), (4.6, 7.0, 1.6), STEEL, rot=(0, 26, -12))
            m.ball((0, 0, 1.4), 3.2, GOLD)
        m.cylinder((0, 0, -9.6), 9.0, 3.0, DARK_IRON, rot=(90, 0, 0), round=1.4)
        # Seta de bronze no alto, no rumo do sopro.
        m.limb((0, 18.6, -9), (0, 18.6, 2), 1.7, 1.7, GOLD)
        m.cylinder((0, 18.6, 6), 5.0, 4.6, GOLD, rot=(90, 0, 0), top=0.5)
    return m


