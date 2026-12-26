"""Itens e o que eles soltam: bomba, osso, frisbee, foguete, relíquia,
ponta da guia e os ícones."""

import math

import numpy as np

from ..sdf import Material, Model


def _ember(local, _world, _chosen):
    """O ferro em brasa: claro no meio e vermelho na borda."""
    away = np.linalg.norm(local[:, :2] - np.array([-1.6, 1.6]), axis=1) / 9.6
    return {}, 0.66 * np.clip(1.0 - away, 0, 1)


IRON = Material("slate", gloss=1.4, shift=-0.36, contrast=1.3)
STRONG_IRON = Material("red", gloss=1.2, shift=-0.08, contrast=1.2)
STEEL = Material("steel", gloss=0.8, shift=0.05)
GOLD = Material("gold", gloss=0.7, shift=0.03)
RED = Material("red", gloss=0.7, shift=0.02)
COLLAR = Material("red", gloss=0.7, shift=-0.22, contrast=0.85)
HOT = Material("fire", glow=0.34, paint=_ember)
ROPE = Material("tan", shift=0.05)
BONE = Material("bone", shift=0.10, gloss=0.3)
# O frisbee: a faixa clara e, no de sempre e no que pega fogo, o disco, a beira e a patinha.
BAND = Material("bone", shift=0.12, contrast=0.6)
RUBBER = (
    Material("green", shift=0.06, gloss=0.6, contrast=0.8),
    Material("green", shift=-0.02, gloss=0.6),
    Material("green", shift=-0.36, contrast=0.5),
)
BURNT = (
    Material("fire", shift=-0.02, gloss=0.6, contrast=0.8),
    Material("fire", shift=-0.10, gloss=0.6),
    Material("fire", shift=-0.46, contrast=0.5),
)
TOES = ((-6.0, -0.8), (-2.4, -5.2), (2.4, -5.2), (6.0, -0.8))
SPARK = Material("fire", glow=0.99)
EMBER = Material("fire", glow=0.70)
# Altura do meio do ossinho de vida.
BONE_AT = 12.0


def spark(m, at, t, size=3.0):
    """Faísca de pavio, com pontas que giram."""
    with m.push(at, (0, 0, 90 * t)):
        for i in range(4):
            a = i * math.tau / 4
            long = size * (1.5 if (i + int(t * 4)) % 2 else 0.9)
            m.limb((0, 0, 0), (math.cos(a) * long, math.sin(a) * long, 0), size * 0.38, 0.4, EMBER)
        m.ball((0, 0, 0.6), size * 0.55, SPARK)


# O caminho do pavio, da tampa até a ponta, e o quanto dele resta na bomba do ícone.
FUSE = ((0.0, 11.4), (0.6, 14.6), (3.2, 16.8), (5.0, 19.3), (4.6, 22.3), (2.5, 24.7))
HALF_BURNT = 6.66164


def bomb(t, shell=IRON, swell=0.0, fuse=HALF_BURNT):
    """A bomba de pé. fuse é o comprimento do pavio, com a faísca na ponta dele, e swell, o
    quanto a bola incha."""
    m = Model()
    m.push(scale=1.0 + swell)
    m.ball((0, 9.6, 0), (9.6, 9.6, 9.6), shell)
    m.push((0, 9.6, 0), (12, 0, -22))
    m.cylinder((0, 9.8, 0), 3.8, 1.8, STEEL, round=0.6)
    for k, (start, end) in enumerate(zip(np.array(FUSE), np.array(FUSE[1:]))):
        long = np.linalg.norm(end - start)
        way = (end - start) / long
        end = start + way * min(fuse, long)
        m.limb((*start, 0), (*end, 0), max(1.0, 1.2 - k * 0.1), max(1.0, 1.1 - k * 0.1), ROPE, blend=min(k, 1))
        fuse -= long
        if fuse <= 0:
            break
    spark(m, (*(end + way * (1.048, 1.2385)), 1.0), t)
    m.pop()
    m.pop()
    return m


def _knobs(m, at, along, r, material):
    """As duas bolinhas da ponta de um osso."""
    x, y = along
    for s in (-1, 1):
        m.ball((at[0] + x * r * 0.35 - y * s * r * 0.95, at[1] + y * r * 0.35 + x * s * r * 0.95, 0), r * 1.12, material)


def _marrow(lean):
    """Creme, com a sombra lilás ao longo da borda de baixo do osso inclinado."""
    lean = math.radians(lean)

    def paint(_local, at, _chosen):
        x, y = at[:, 0], at[:, 1] - BONE_AT
        along, down = x * math.cos(lean) + y * math.sin(lean), x * math.sin(lean) - y * math.cos(lean)
        # Nas pontas a bola é mais larga, e a sombra dela começa mais embaixo.
        start = np.interp(np.abs(along), (7.6, 9.6), (1.0, 3.8))
        return {}, -0.34 * np.clip((down - start) / 2.6, 0, 1)

    return Material("marrow", shift=0.17, contrast=0.8, paint=paint)


def bone(t=0.0):
    """Ossinho de vida, inclinado, balançando de leve."""
    lean = 8 * math.sin(t * math.tau) - 42
    material = _marrow(lean)
    m = Model()
    m.push((0, BONE_AT, 0), (0, 0, lean), 1.46)
    m.limb((-6.4, 0, 0), (6.4, 0, 0), 2.7, 2.7, material)
    _knobs(m, (-6.8, 0), (-1, 0), 3.0, material)
    _knobs(m, (6.8, 0), (1, 0), 3.0, material)
    m.pop()
    return m


def frisbee(t, rubber=RUBBER, tilt=40.0, lean=0.0):
    """Disco de borracha com uma faixa e a patinha em relevo, que mostra o giro. tilt o
    inclina para quem olha, e lean, para o lado."""
    m = Model()
    m.push((0, 0, 0), (0, 0, lean))
    m.push((0, 0, 0), (tilt, 0, 0))
    m.push((0, 0, 0), (0, -360 * t, 0))
    disc(m, rubber)
    m.pop()
    m.pop()
    m.pop()
    return m


def disc(m, rubber=RUBBER):
    """O frisbee deitado, com a patinha para cima."""
    top, lip, mark = rubber
    m.cylinder((0, 1.0, 0), 16.0, 1.4, top, round=1.2)
    m.ring((0, -0.7, 0), 15.4, 2.3, lip)
    m.ring((0, 2.1, 0), 12.2, 1.2, BAND)
    m.ball((0, 2.4, 3.2), (4.6, 0.7, 3.4), mark)
    for x, z in TOES:
        m.ball((x, 2.4, z), (2.0, 0.7, 2.4), mark)


def rocket(t):
    """Bomba voadora, de bico para a frente do modelo."""
    m = Model()
    m.push((0, 0, 0), (0, 0, 90 * t))
    m.ball((0, 0, 0), (8.6, 8.6, 9.6), IRON)
    m.limb((0, 0, 7.0), (0, 0, 13.0), 4.6, 1.2, RED)
    m.push((0, 0, -9.0), (90, 0, 0))
    m.cylinder((0, 0, 0), 4.6, 2.0, STEEL, round=0.6)
    m.pop()
    for i in range(4):
        a = i * math.tau / 4 + math.pi / 4
        m.box((math.cos(a) * 8.0, math.sin(a) * 8.0, -8.0), (3.6, 0.9, 3.6), GOLD, rot=(0, 0, math.degrees(a)), round=0.4)
    m.pop()
    return m


def _paper(local, _world, _chosen):
    """O papel de cada gomo do leque, do cabo para a ponta: as varetas nas beiras, uma
    faixa clara e a borda creme."""
    x, y = local[:, 0], local[:, 1] + 13
    far = np.hypot(x, y)
    ribs = np.abs((np.arctan2(x, y) / 0.30) % 1.0 - 0.5) > 0.38
    band = far > 24.6
    light = (far > 15.5) & (far < 18.5)
    return {"bone": band}, np.where(band, 0.08, np.where(ribs, -0.16, np.where(light, 0.20, 0.02))).astype(np.float32)


PAPER = Material("blue", shift=0.06, paint=_paper, contrast=0.8)
STICK = Material("wood", shift=-0.18)


def fan(m, paper=PAPER):
    """A ventarola aberta, de papel azul, com o cabo na origem. É a mesma no ícone e na
    pata do Giorgino."""
    for i in range(9):
        a = math.radians(-52 + i * 13)
        m.limb((math.sin(a) * 8, math.cos(a) * 8, 0), (math.sin(a) * 24.4, math.cos(a) * 24.4, 0), 1.4, 3.3, paper)
    for side in (-1, 1):
        a = math.radians(side * 56)
        m.limb((0, 0, 0.6), (math.sin(a) * 25, math.cos(a) * 25, 0.6), 1.3, 1.5, STICK)
    m.ball((0, 0, 1.6), 2.6, GOLD)


def collar_tip():
    """Coleira vermelha na ponta da guia, com a fivela de ouro para a frente."""
    m = Model()
    m.push((0, 1.6, 0), (30, 0, 0))
    m.ring((0, 0, 0), 9.0, 2.7, COLLAR)
    m.pop()
    m.ball((0, -4.4, 8.6), 3.2, GOLD)
    return m


WHITE_FUR = Material("fur", shift=0.30, gloss=0.2)
PAD = Material("coat", shift=-0.02, gloss=0.6)


def paw(t=0.0, scale=1.0):
    """Relíquia: a pata branca do Giorgino de almofadas escuras, a mesma do
    letreiro do título."""
    m = Model()
    # Deitada para trás na mesma medida da câmera, para as almofadas aparecerem.
    m.push((0, 21 * scale, 0), (-20, 24 * math.sin(t * math.tau), 0), scale)
    m.ball((0, -6.0, 0), (17.0, 13.6, 7.0), WHITE_FUR)
    for s in (-1, 1):
        m.ball((s * 8.0, -10.0, 0), (9.6, 8.4, 6.4), WHITE_FUR, blend=3)
        for x, y, r in ((18.4, 3.6, 7.2), (7.4, 13.6, 7.6)):
            m.ball((s * x, y, 0), (r, r * 1.2, 6.2), WHITE_FUR, blend=1.5)
            m.ball((s * x, y + 0.6, 5.2), (r * 0.56, r * 0.76, 2.4), PAD)
        m.ball((s * 5.0, -10.4, 5.4), (6.0, 4.4, 3.0), PAD, blend=2)
    m.ball((0, -6.4, 5.8), (8.4, 6.0, 3.0), PAD, blend=2)
    m.pop()
    return m
