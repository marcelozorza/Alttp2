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
WOOD = grain("wood", shift=0.02, axis=0)
WOOD_UP = grain("wood", shift=0.0, axis=1)
WARM = Material("gold", glow=0.72)
LID = Material("red", gloss=0.35, shift=-0.12)
LINING = Material("red", glow=0.17, paint=lambda local, _point, _part: ({}, local[:, 2] * 0.012))
MOUTH = Material("coat", shift=-0.6)


def _gilt(at=None, foot=0.34, **look):
    """O ouro do baú, que escurece foot rente ao chão. at é onde toca o chão o risco de luz
    inclinado que cruza a peça parada, da esquerda para a direita, e sem ele o ouro está em
    repouso."""

    def paint(_local, point, _part):
        tone = -foot * np.clip(1.0 - (point[:, 1] - 1.2) / 5.0, 0, 1)
        if at is not None:
            away = np.abs(point[:, 0] + point[:, 1] * 0.5 - at)
            tone += np.select([away < 1.7, away < 3.4], [0.50, 0.18], 0.0)
        return {}, tone.astype(np.float32)

    return Material("gold", paint=paint, **look)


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


def chest(t, full=True, gleam=None, foot=0.34):
    """Baú vermelho de cantos de ouro. t é quanto a tampa abriu, de 0 a 1. full é o que
    ainda tem o prêmio dentro, e sem ele o ouro e o vermelho descem um tom. gleam é o lugar do
    risco de luz no ouro, e foot, quanto ele escurece rente ao chão."""
    m = Model()
    wide, half, z = 20.0, 13.5, -13.5
    gold = _gilt(gleam, foot, gloss=0.7, shift=0.03) if full else _gilt(gloss=0.18, shift=-0.17, contrast=0.85)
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


# O metal do gancho da guia, de brilho duro: claro e macio, ele parecia uma presa de marfim.
HOOK = Material("steel", gloss=1.0, shift=-0.10, contrast=1.8)


def leash_hook(m, dull=None):
    """O gancho em que a argola da guia se encaixa, com o pé no anel de esmalte rosa dela: a haste
    sobe, dobra e desce em ponta. É o que o jogador procura quando tem a guia na pata, e por isso
    nunca é redondo nem de ferro escuro, como a haste em que pende o guizo. dull é o material
    dele inteiro quando não se usa."""
    m.cylinder((0, 0, 0), 11.2, 2.0, dull or Material("pink", gloss=0.5, shift=0.02), round=0.6)
    m.cylinder((0, 3.0, 0), 9.2, 1.2, dull or GOLD, round=0.6)
    m.cylinder((0, 6.0, 0), 6.6, 2.4, dull or IRON, round=1.0)
    middle, high, radius = 2.6, 32.6, 10.4
    left = middle - radius
    path = [(0.0, 6.8), (left * 0.40, 13.3), (left * 0.82, 19.8), (left, high - 5.0)]
    path += [(middle + radius * math.cos(a), high + radius * math.sin(a)) for a in np.radians(range(180, -31, -10))]
    path.append((9.8, 21.8))
    thick = np.interp(np.linspace(0, 1, len(path)), [0, 0.62, 0.86, 1], [3.9, 3.9, 2.8, 0.5])
    for a, b, wide, thin in zip(path, path[1:], thick, thick[1:]):
        m.limb((*a, 0), (*b, 0), wide, thin, dull or HOOK)


def stake():
    """O gancho da guia no alto de um poste, todo acima das pontas das lanças do gradil, que a guia
    cruza por cima. Era uma argola, e a ponta da guia também é uma argola: uma coisa redonda não
    se prende em outra."""
    m = Model()
    z, tall = -6, 38.0
    m.cylinder((0, 2.2, z), 12.0, 2.2, STONE_LOW, round=1.2)
    m.cylinder((0, 5.6, z), 8.6, 1.8, STONE, round=1.0)
    m.cylinder((0, 7.0 + tall / 2, z), 5.0, tall / 2, WOOD_UP, top=4.4, round=0.8)
    m.cylinder((0, 11.0, z), 5.8, 1.5, IRON, round=0.6)
    with m.push((0, 8.4 + tall, z), scale=0.82):
        leash_hook(m)
    return m


# De lado, o ventilador olha um pouco para a câmera. Bem de quina a hélice sumia, e ele parecia
# um sino ou um motor.
FAN_SIDE = 60.0


def fan(t, yaw=0.0):
    """Ventilador: tambor de ferro com a hélice, virado para onde sopra. O pilar e a seta seguem
    retos quando ele se vira para a câmera, porque o vento sai reto."""
    m = Model()
    straight = (0, round(yaw / 90.0) * 90.0 - yaw, 0)
    # Virada para longe da luz, a hélice precisa de mais claro para se ver no escuro do tambor.
    blade = Material("steel", gloss=0.8, shift=0.18) if yaw == FAN_SIDE else STEEL
    with m.push((0, 0, 0), straight):
        m.box((0, 2.4, 0), (15, 2.4, 11), STONE_LOW, round=1.4)
        m.box((0, 7.4, 0), (8, 4, 7), STONE, round=1.0)
    with m.push((0, 28, 0)):
        m.cylinder((0, 0, -2), 17.4, 6.4, IRON, rot=(90, 0, 0), round=1.6)
        m.ring((0, 0, 5.4), 15.6, 2.5, GOLD, rot=(90, 0, 0))
        m.cylinder((0, 0, 3.6), 13.6, 1.2, DARK, rot=(90, 0, 0))
        with m.push((0, 0, 6.0), (0, 0, -120 * t)):
            for i in range(3):
                with m.push((0, 0, 0), (0, 0, 120 * i)):
                    m.ball((1.6, 7.2, 0), (4.6, 7.0, 1.6), blade, rot=(0, 26, -12))
            m.ball((0, 0, 1.4), 3.2, GOLD)
        m.cylinder((0, 0, -9.6), 9.0, 3.0, DARK_IRON, rot=(90, 0, 0), round=1.4)
    # Seta de bronze no alto, no rumo do sopro.
    with m.push((0, 46.6, 0), straight):
        m.limb((0, 0, -9), (0, 0, 2), 1.7, 1.7, GOLD)
        m.cylinder((0, 0, 6), 5.0, 4.6, GOLD, rot=(90, 0, 0), top=0.5)
    return m


