"""O Giorgino em tamanho grande, da cintura para cima, para a tela de título.

O rosto segue o retrato do Jorginho que Marcelo escolheu para o título: focinho
comprido, sorriso aberto, risca branca fina, sardas, bigodes, uma orelha grande em pé
e a outra dobrada para o lado. A coleira rosa é a dos quadros do jogo."""

import copy
import math

import numpy as np

from ..sdf import Material, rotation
from .common import figure
from .giorgino import TAG

SCALE = 6.6
# A cabeça tomba um pouco para a direita dele, como na foto.
HEAD_AT, ROLL = (0.0, 8.9, 0.6), 5.4
EAR_UP_AT, EAR_UP_TURN = (10.4, 1.6, -2.4), (-6, -18, -39)
EAR_DOWN_AT, EAR_DOWN_TURN = (-10.8, 1.4, -1.8), (6, 14, 0)
COLLAR_RADIUS = 9.4
# A boca aberta: o meio e as três medidas.
MOUTH_AT, MOUTH_SIZE = (0.7, -13.3, 8.0), (7.8, 5.0, 5.6)
# Os bigodes, no sistema da cabeça: a raiz, para onde ele sai e a ponta. Do outro lado, os
# mesmos, espelhados. O último é o da sobrancelha.
WHISKERS = [
    [(6.8, -7.2, 11.0), (11.2, -5.8, 11.0), (16.0, -7.6, 9.0)],
    [(7.2, -8.4, 11.0), (12.0, -8.2, 11.0), (16.4, -11.6, 9.0)],
    [(7.0, -9.6, 11.0), (11.2, -10.4, 11.0), (14.2, -14.6, 9.0)],
    [(6.4, -10.6, 11.0), (9.8, -12.4, 11.0), (11.6, -17.0, 9.0)],
    [(4.4, -4.8, 9.0), (5.8, -4.0, 9.0), (7.8, -3.7, 8.0)],
]


def _tufts(points, seed, across=1.15, along=0.32):
    """Mechas: ruído esticado na direção do pelo, de -1 a 1."""
    x, y, z = points.T
    a = x * across + z * 0.8 + np.sin(y * 0.55 + seed) * 0.5
    b = y * along + seed
    wave = np.sin(a * 4.1 + np.sin(b * 5.0) * 1.6) * np.sin(b * 7.3 + a * 1.7)
    return wave + 0.6 * np.sin(a * 9.7 + b * 11.0 + seed * 3.0)


def _frame(at, turn, outer=None):
    """De um ponto do modelo em repouso para o sistema da cabeça ou de uma orelha."""
    turn, at = rotation(*turn), np.array(at, float)

    def inside(points):
        return ((outer(points) if outer else points / SCALE) - at) @ turn

    return inside


HEAD = _frame(HEAD_AT, (0, 0, ROLL))
EAR_UP = _frame(EAR_UP_AT, EAR_UP_TURN, HEAD)
EAR_DOWN = _frame(EAR_DOWN_AT, EAR_DOWN_TURN, HEAD)


def _near(x, y, at, size):
    """Um borrão em volta de um ponto do rosto, de 0 a 1."""
    return np.exp(-(((x - at[0]) / size[0]) ** 2) - ((y - at[1]) / size[1]) ** 2)


# A meia largura do branco do rosto em cada altura, dos dois lados: uma risca fina na
# testa, que se abre no focinho. À direita da tela o branco vai até o pescoço.
WHITE_Y = [-20.0, -15.0, -11.0, -8.0, -5.6, -3.6, -2.2, -0.8, 1.6, 4.0, 9.0]
WHITE_LEFT = [16.0, 7.6, 8.2, 7.8, 6.4, 4.6, 3.0, 1.7, 0.9, 0.9, 1.6]
WHITE_RIGHT = [16.0, 16.0, 14.0, 10.0, 7.2, 4.8, 3.0, 1.7, 0.9, 0.9, 1.6]
# As sardas do lado direito da tela. As do outro são as mesmas, espelhadas.
FRECKLES = [(3.4, -8.8), (4.8, -8.0), (5.6, -9.4), (4.2, -10.2), (6.8, -8.6), (3.0, -10.6), (6.2, -10.8), (5.0, -11.4)]


def _face(_local, model, _part):
    """O pelo do rosto: branco no meio, marrom na borda e junto da risca, preto em volta dos
    olhos, e as sardas na raiz dos bigodes."""
    p = HEAD(model)
    x, y, _z = p.T
    rough = _tufts(p, 0.6)
    across = np.abs(x)
    side = np.where(x < 0, np.interp(y, WHITE_Y, WHITE_LEFT), np.interp(y, WHITE_Y, WHITE_RIGHT))
    white = across + rough * 0.24 < side
    border = np.where(y > -2, np.hypot(x / 13.4, (y + 2) / 11.0), across / 12.4)
    brown = np.clip((border - 0.72) * 4.5, 0, 1) + 0.62 * _near(across, y, (2.4, 3.6), (1.7, 5.0))
    brown -= 1.2 * _near(across, y, (5.4, 3.6), (2.0, 2.4)) + 0.9 * _near(across, y, (6.9, 0.6), (3.4, 3.4))
    brown += rough * 0.26 + 0.12 * np.sin(across * 2.3 + y * 0.8)
    tone = np.where(brown > 0.22, 0.13, 0.0) + np.where(brown > 0.46, 0.13, 0.0) + np.where(brown > 0.78, 0.13, 0.0)
    soft = np.where(rough > 0.9, 0.10, np.where(rough < -1.0, -0.10, 0.0))
    dots = np.zeros(len(x), bool)
    for fx, fy in FRECKLES:
        dots |= (across - fx) ** 2 + (y - fy) ** 2 < 0.034
    # Entre a língua e a linha do sorriso aparece a gengiva, e não o pelo do queixo.
    (mx, my, _), (wide, tall, _) = MOUTH_AT, MOUTH_SIZE
    gum = (np.hypot((x - mx) / wide, (y - my) / tall) < 1) & (y < my - 1.5)
    shift = np.where(gum, -0.12, np.where(white, 0.28 + soft, tone))
    return {"fur": white & ~dots, "tan": white & dots, "red": gum}, np.where(dots, -0.10, shift).astype(np.float32)


def _throat(_local, model, _part):
    """O branco do pescoço, com as dobras compridas do pelo e algumas pintinhas."""
    p = model / SCALE
    x, y, _z = p.T
    rough = _tufts(p, 0.4, across=0.7, along=0.16)
    fold = np.sin(x * 0.95 + np.sin(y * 0.22 + 0.7) * 1.3 + 0.4) + rough * 0.25
    spots = np.sin(x * 1.9 + 1.0) * np.sin(y * 1.3 + 0.4) > 0.985
    return {}, (np.where(fold > 0.75, 0.10, np.where(fold < -0.80, -0.12, 0.0)) - np.where(spots, 0.26, 0.0)).astype(np.float32)


def _upright(_local, model, _part):
    """A orelha em pé: malva por dentro, com a dobra escura junto da cabeça e a ponta de
    baixo clara, e a borda marrom."""
    p = EAR_UP(model)
    x, y, z = p.T
    rough = _tufts(p, 2.1)
    left = np.interp(y, [0.0, 6.0, 12.0, 17.0], [-3.6, -2.2, -0.4, 1.0]) + rough * 0.22
    right = np.interp(y, [-3.0, 2.0, 8.0, 14.0, 17.0], [6.8, 6.4, 4.0, 2.2, 1.2]) + rough * 0.10
    inside = (x > left) & (x < right) & (z > -0.4)
    fold = np.sin((x - left) * 1.15 + y * 0.22) * 0.6 + rough * 0.16 + np.clip((x - 2.0) * 0.16, -0.3, 0.5) - np.clip(y - 9, 0, 9) * 0.05
    skin = np.where(fold > 0.62, 0.12, np.where(fold > 0.22, 0.0, np.where(fold > -0.25, -0.12, -0.26))) - 0.18
    rim = np.where((x < left - 1.3) | (x > right + 0.3), 0.22, 0.0) + np.where(rough > 0.8, 0.08, 0.0)
    return {"tan": inside}, np.where(inside, skin, rim).astype(np.float32)


def _folded(_local, model, _part):
    """A orelha dobrada: a aba escura, de borda marrom em cima, e o avesso malva embaixo."""
    p = EAR_DOWN(model)
    x, y, _z = p.T
    rough = _tufts(p, 2.6)
    under = y + rough * 0.20 < np.interp(x, [-13.0, -6.6, -4.6, 0.0], [-9.0, -4.0, -1.0, -0.2])
    fold = np.sin(x * 1.5 - y * 0.8) + rough * 0.20
    skin = np.where(fold > 0.4, 0.02, np.where(fold < -0.4, -0.30, -0.14)) - 0.06
    top = np.interp(x, [-12.0, -8.0, -4.0, 0.0], [-2.0, 1.0, 2.4, 2.6])
    rim = np.where(y + rough * 0.4 > top, 0.24, 0.0) + np.where(rough > 0.8, 0.08, 0.0)
    return {"tan": under}, np.where(under, skin, rim).astype(np.float32)


def _gums(_local, model, _part):
    """A boca: escura no fundo e malva por dentro da bochecha."""
    p = HEAD(model)
    side = np.abs(p[:, 0] - 0.4)
    return {}, (np.clip((side - 4.4) * 0.12, 0, 0.26) + np.clip((-15.4 - p[:, 1]) * 0.10, 0, 0.2)).astype(np.float32)


def _stitches(local, _model, _part):
    """A costura da coleira, um ponto escuro atrás do outro perto das duas bordas."""
    x, y, z = local.T / SCALE
    around = np.arctan2(z, x) * COLLAR_RADIUS
    up = np.arctan2(y, np.hypot(x, z) - COLLAR_RADIUS)
    seam = np.abs(np.abs(up) - 0.72) < 0.10
    return {}, np.where(seam & (around % 1.5 < 0.95), -0.18, 0.0).astype(np.float32)


def _snout(_local, model, _part):
    """O nariz: as duas narinas em vírgula, de beira clara, e o risco do meio."""
    p = HEAD(model)
    x, y = np.abs(p[:, 0]), p[:, 1] + 5.9
    hole = np.hypot((x - 2.0) / 1.25, y / 0.95)
    tail = (np.hypot((x - 2.9) / 1.3, (y - 0.55) / 0.42) < 1) & (x > 2.4)
    rim = (hole < 1.6) & (y < 0.5) & (x > 1.0)
    grain = np.where(np.sin(x * 9.1 + y * 5.3) * np.sin(y * 8.7 - x * 3.1) > 0.55, 0.07, 0.0)
    shift = np.where(rim, 0.20, grain)
    return {}, np.where((hole < 1) | tail | ((x < 0.2) & (y < -0.2)), -0.9, shift).astype(np.float32)


def _iris(_local, model, _part):
    """A íris junta luz embaixo."""
    return {}, np.where(HEAD(model)[:, 1] < -0.45, 0.15, 0.0).astype(np.float32)


def _tongue(_local, model, _part):
    x = HEAD(model)[:, 0]
    return {}, np.where(np.abs(x - 0.3) < 0.22, -0.20, 0.0).astype(np.float32)


FUR = Material("fur", shift=0.05, paint=_throat)
FACE = Material("coat", shift=-0.20, contrast=0.85, paint=_face)
EAR = Material("coat", shift=-0.20, contrast=0.85, paint=_upright)
FLAP = Material("coat", shift=-0.20, contrast=0.85, paint=_folded)
COLLAR = Material("pink", gloss=0.35, shift=-0.04, paint=_stitches)
NOSE = Material("nose", gloss=0.5, shift=-0.07, paint=_snout)
MOUTH = Material("red", shift=-0.36, contrast=0.4, paint=_gums)
WET = Material("pink", gloss=0.5, shift=0.02, paint=_tongue)
BLACK = Material("nose", shift=-0.40, contrast=0.2)
RIM = Material("nose", shift=0.06, contrast=1.2)
IRIS = Material("orange", glow=0.24, paint=_iris)
GLINT = Material("steel", glow=0.99)
SKY = Material("steel", glow=0.50)
LID = Material("tan", glow=0.66)
TOOTH = Material("fur", glow=0.90)
CROWN = Material("gold", gloss=0.6, shift=0.06)
GEM = Material("red", gloss=0.9, shift=0.10)


def _eye(m, side, look):
    with m.push((side * 6.9, 0.8, 7.0), (2, side * 18, 0)):
        if look in ("shut", "happy"):
            # A pálpebra cai na piscada e faz um arco para cima no sorriso.
            curve = 1.3 if look == "shut" else -1.9
            for i in range(9):
                a = math.radians(200 + i * 140 / 8)
                m.ball((math.cos(a) * 2.6, (0.9 if curve > 0 else -0.6) + math.sin(a) * curve, 1.5), 0.46, BLACK if curve > 0 else LID)
            return
        # O aro cinza da pálpebra separa o olho do pelo preto.
        m.ball((0, -0.1, -0.35), (3.35, 3.25, 1.5), RIM)
        if look == "half":
            m.ball((0, -0.65, 0), (2.85, 1.95, 1.5), BLACK)
            m.ball((0, -1.0, 0.75), (2.15, 1.35, 1.2), IRIS)
            m.ball((0, -0.8, 1.35), (1.45, 1.0, 0.9), BLACK)
            m.ball((-0.6, -0.3, 2.15), (0.5, 0.35, 0.4), GLINT)
            return
        m.ball((0, 0, 0), (2.85, 2.85, 1.5), BLACK)
        m.ball((0, -0.25, 0.75), (2.15, 2.15, 1.2), IRIS)
        m.ball((0.0, 0.05, 1.35), (1.55, 1.6, 0.9), BLACK)
        m.ball((0.45, 0.95, 1.85), (0.85, 0.6, 0.5), SKY)
        m.ball((-0.55, 0.75, 2.2), 0.62, GLINT)


def _crown(m):
    """A coroa do Rei de Ferro, grande demais para ele."""
    with m.push((0.2, 9.4, 0.4), (-14, 0, -4)):
        m.ring((0, 0, 0), 6.4, 1.15, CROWN)
        m.cylinder((0, 1.6, 0), 6.7, 1.7, CROWN, round=0.4)
        for i in range(8):
            a = math.radians(i * 45)
            x, z = math.sin(a) * 6.4, math.cos(a) * 6.4
            tall = 7.4 if i % 2 == 0 else 5.6
            m.limb((x, 2.6, z), (x * 1.12, tall, z * 1.12), 1.7, 0.45, CROWN)
            m.ball((x * 1.13, tall + 0.7, z * 1.13), 0.95, CROWN)
            m.ball((x * 1.13, 1.5, z * 1.13), (0.95, 0.95, 0.95), GEM)


def bust(look="open", ear=0.0, breath=0.0, lift=None, sway=0.0, pant=0.0, crown=False):
    """look é a expressão dos olhos: open, half, shut ou happy. ear levanta a orelha
    em pé e balança a dobrada, breath enche o peito, lift ergue a cabeça, sway a
    inclina, em graus, e pant abre a boca e põe a língua para fora."""
    lift = breath if lift is None else lift
    pose = _bust(look, ear, breath, lift, sway, pant, crown)
    return _stuck(pose, _bust(look, 0.0, 0.0, 0.0, 0.0, 0.0, crown))


def whiskers(lift=0.0, sway=0.0):
    """Os bigodes na mesma pose de bust(), em pontos do modelo: raiz, meio e ponta."""
    turn = rotation(0, 0, ROLL + sway)
    at = np.array(HEAD_AT) + (0, lift * 0.35, 0)
    return [(np.array(line) * (side, 1, 1) @ turn.T + at) * SCALE for line in WHISKERS for side in (-1, 1)]


def _stuck(model, rest):
    """Prende o pelo às peças: a pintura lê cada ponto onde ele estaria na pose de
    repouso, e as mechas não escorregam quando a cabeça se mexe."""

    def at_rest(paint):
        def painted(local, _model, part):
            spots = np.empty_like(local)
            for i in np.unique(part):
                _kind, turn, at = rest.parts[i][:3]
                spots[part == i] = local[part == i] @ turn.T + at
            return paint(local, spots, part)

        return painted

    model.materials = [copy.copy(material) for material in model.materials]
    for material in model.materials:
        if material.paint:
            material.paint = at_rest(material.paint)
    return model


def _lips(jaw):
    """A linha preta do sorriso, pela beira de baixo da boca, de um canto ao outro."""
    x, y, _z = MOUTH_AT
    wide, tall, _deep = MOUTH_SIZE
    arc = [math.radians(a) for a in range(198, 343, 16)]
    line = [(x + math.cos(a) * wide, y - jaw * 0.6 + math.sin(a) * (tall + jaw * 0.4), 9.6 - math.sin(a) * 2.8) for a in arc]
    return [(-8.0, -11.0, 9.4), *line, (9.7, -9.6, 8.6)]


def _muzzle(m, jaw):
    """O focinho comprido, o sorriso aberto e o nariz."""
    m.ball((0, -6.4, 8.6), (7.0, 5.6, 7.6), FACE, blend=3)
    # O queixo, com a boca e a língua na frente dele.
    m.ball((0.3, -17.9 - jaw, 6.0), (6.5, 4.7, 5.4), FACE, blend=1.5)
    x, y, z = MOUTH_AT
    wide, tall, deep = MOUTH_SIZE
    m.ball((x, y - jaw * 0.6, z), (wide, tall + jaw * 0.4, deep), MOUTH)
    lips = _lips(jaw)
    for a, b in zip(lips, lips[1:]):
        m.limb(a, b, 0.36, 0.36, BLACK)
    m.ball((0.3, -14.9 - jaw * 1.3, 11.6 + jaw * 0.4), (4.4, 2.4 + jaw * 0.3, 2.6), WET)
    for side in (-1, 1):
        m.ball((side * 3.9, -8.8, 10.6), (5.0, 3.9, 5.4), FACE, blend=2.2)
        m.ball((side * 4.7 + 0.3, -12.3, 12.4), (0.4, 0.95, 0.5), TOOTH)
        m.ball((side * 5.9 + 0.3, -11.9, 11.4), (0.35, 0.6, 0.5), TOOTH)
    m.ball((0, -5.25, 14.7), (4.45, 3.5, 2.9), BLACK)
    m.ball((0, -5.2, 15.2), (4.1, 3.2, 3.0), NOSE)
    m.limb((0, -8.0, 17.0), (0, -11.2, 15.4), 0.26, 0.26, BLACK)


def _bust(look, ear, breath, lift, sway, pant, crown):
    m = figure(SCALE)
    # Peito e ombros, que somem atrás da grama, e o pescoço comprido.
    m.ball((3.0, -31.5, -6), (15.5 + breath * 0.3, 14.0, 9.5), FUR)
    m.limb((1.6, -2.5, -6.5), (3.0, -25.5, -6), 8.8, 11.4, FUR, blend=5)
    m.ring((2.4, -15.5 + breath * 0.15, -4.8), COLLAR_RADIUS, 1.5, COLLAR, rot=(14, 0, 0))
    m.ball((2.2, -20.1 + breath * 0.15, 6.0), (2.9, 3.0, 1.1), TAG)
    m.ball((2.2, -17.5 + breath * 0.15, 5.9), 0.9, TAG)
    x, y, z = HEAD_AT
    with m.push((x, y + lift * 0.35, z), (0, 0, ROLL + sway)):
        # Crânio, bochechas e sobrancelhas.
        m.ball((0, 0.2, -1.0), (13.0, 8.8, 9.4), FACE)
        m.ball((0, -6.0, -0.6), (11.8, 9.6, 8.0), FACE, blend=4)
        for side in (-1, 1):
            m.ball((side * 5.4, 3.6, 5.0), (4.6, 3.4, 3.0), FACE, blend=4)
        _muzzle(m, pant * 0.6)
        for side in (-1, 1):
            _eye(m, side, look)
        # A orelha em pé, grande e pontuda, do lado direito da tela, e a dobrada para o
        # lado, com a ponta caída.
        with m.push(EAR_UP_AT, (EAR_UP_TURN[0] + ear * 8, EAR_UP_TURN[1], EAR_UP_TURN[2] + ear * 9)):
            m.ball((0.0, 2.4, 0), (5.8, 5.4, 2.4), EAR)
            m.ball((3.8, 0.6, 0), (3.8, 4.2, 2.0), EAR, blend=3)
            m.ball((0.6, 7.6, 0), (4.8, 6.2, 2.1), EAR, blend=3)
            m.ball((1.0, 12.2, 0), (2.9, 5.6, 1.7), EAR, blend=3)
            m.limb((1.2, 14.0, 0), (1.6, 19.2, 0.2), 1.6, 0.45, EAR, blend=2)
        with m.push(EAR_DOWN_AT, (EAR_DOWN_TURN[0], EAR_DOWN_TURN[1], EAR_DOWN_TURN[2] + ear * 10)):
            m.ball((-1.6, 0.4, 0), (4.6, 4.0, 2.2), FLAP)
            m.ball((-5.2, 1.0, 0.6), (4.4, 2.9, 1.8), FLAP, blend=3)
            m.limb((-7.2, 0.6, 0.9), (-12.2, -2.6, 1.4), 1.9, 0.5, FLAP, blend=2.5)
            m.ball((-2.4, -3.8, -0.6), (3.4, 3.8, 1.6), FLAP, blend=2)
        if crown:
            _crown(m)
    m.pop()
    return m
