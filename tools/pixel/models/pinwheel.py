"""O cata-vento: quatro pás de papel dobrado numa haste, sobre um pé com o anel de esmalte da
cor da porta que ele abre. Acionado, dois braços de ferro saem do pé e o travam, a cor dele se
apaga e no meio fica acesa a lâmpada da porta (lamp.py)."""

import math

import numpy as np

from .. import fx, lamp, palette
from ..sdf import PITCH, Material, Model, project, render
from .objects import GOLD, STEEL, STONE, STONE_LOW, WOOD_UP

BLADES = ("red", "gold", "teal", "purple")
CELL, FOOT = (75, 90), (36, 78)
# Do eixo à ponta de uma pá e do chão ao eixo, em pixels de arte.
RADIUS, HUB = 28, 47
# A haste fica um pouco atrás do meio do pé, e a roda, na frente dela.
BACK, NEAR = -4, 16.0
# As pás em cada passo do apagar, cada uma com a rampa e os tons que desce: as cores vivas, duas
# vezes mais escuras e o cinza do guizo já usado. E o metal e o esmalte do pé.
FADED = (
    tuple((ramp, 0) for ramp in BLADES),
    tuple((ramp, -1) for ramp in BLADES),
    tuple((ramp, -2) for ramp in BLADES),
    (("iron", -1),) * 4,
)
TRIMS = (GOLD, Material("gold", shift=-0.16, gloss=0.3), Material("iron", shift=0.04, gloss=0.3), Material("iron", shift=0.02, gloss=0.3))
ENAMELS = (Material("teal", gloss=0.5), *(Material("teal", shift=shift, gloss=0.2) for shift in (-0.08, -0.16, -0.22)))
IRON = Material("iron", gloss=0.6, shift=0.16)
# Os braços, da direita, a partir do eixo da roda: a dobradiça, o cotovelo, o ombro, o alto e a
# unha, que passa por cima da pá.
ARM = ((4.0, -30.0), (15.0, -28.0), (20.5, -21.0), (21.5, -12.0), (13.0, -8.0))
THICK = 2.5
# A volta em que a roda para, com as pás em quadrado sobre os braços.
REST = 0.125
# O travar, quadro a quadro: quantos graus faltam para a roda parar, quanto dos braços já saiu
# do pé, quantos graus eles ainda estão abertos, o passo do apagar e o vidro da lâmpada.
LOCK = (
    (-74, 0.40, 42, 0, None),
    (-40, 0.78, 32, 0, None),
    (-10, 1.0, 19, 0, None),
    (15, 1.0, -5, 0, "white"),
    (-9, 1.0, 2, 1, "white"),
    (5, 1.0, 0, 1, "lit"),
    (-2, 1.0, 0, 2, "lit"),
    (0, 1.0, 0, 2, "lit"),
    (0, 1.0, 0, 3, "lit"),
)
# O quadro em que os braços batem, com as faíscas nas unhas.
BITE = 3
# Do lado reto da pá ao meio do papel, onde ele dobra, e até onde a dobra incha, em graus.
BEND, SWELL = 45.0, 70.0
# Pontos por lado de um pixel, na conta do que o cobre.
FINE = 5


def _folded(r, turn, light):
    """O tom de um ponto da pá, de 1 a 5 na rampa, ou 0 fora dela. r vai de 0 a 1 e turn é o
    ângulo a partir do lado reto. A frente do papel fica no lado reto, e a dobra volta por
    cima até o eixo, mais clara, com a sombra dela na frente."""
    flat = math.sqrt(0.5) / np.cos(np.radians(BEND - np.clip(turn, 0, BEND)))
    swollen = math.sqrt(0.5) * np.sqrt(np.clip(1 - ((turn - BEND) / (SWELL - BEND)) ** 2, 0, 1))
    inside = (turn >= 0) & (turn <= SWELL) & (r < np.where(turn < BEND, flat, swollen))
    crease = 25.0 + 9.0 * r
    front = np.where(turn > crease - 8.0, 2, np.where(r > 0.80, 4, 3)) + (light > 0.6)
    back = np.where((turn > SWELL - 14.0) | (r < 0.24), 4, 5) - (light < -0.2)
    return np.where(inside, np.clip(np.where(turn < crease, front, back), 1, 5), 0)


def _picture(shown, width, height, t, faded=0, glass=None):
    """As pás vistas de frente, nas primeiras shown linhas. A volta é a do ponteiro do
    relógio, com a dobra na frente. No meio, o pino de ouro ou, com glass, a lâmpada."""
    radius = (width - 5) / 2.0
    y, x = np.mgrid[0 : height * FINE, 0 : width * FINE]
    x, y = (x + 0.5) / FINE - width / 2.0, height / 2.0 - (y + 0.5) / FINE
    r, angle = np.hypot(x, y) / radius, np.degrees(np.arctan2(x, y)) - 360.0 * t
    which = np.floor(angle / 90.0).astype(int)
    # A luz do jogo vem do alto, à esquerda.
    middle = np.radians(which * 90.0 + 30.0 + 360.0 * t)
    tone = _folded(r, angle - which * 90.0, np.cos(middle - math.radians(-45.0)))
    kind = np.where(tone > 0, which % 4 * 6 + tone + 1, 0)
    cells = kind.reshape(height, FINE, width, FINE).swapaxes(1, 2).reshape(height, width, -1)
    votes = (cells[..., None] == np.arange(25)).sum(axis=2)
    solid = votes[..., 0] < FINE * FINE / 2
    colors = np.array([palette.rgb(palette.RAMPS[ramp][max(0, tone + down)]) for ramp, down in FADED[faded] for tone in range(6)], np.uint8)
    out = fx.blank(width, height)
    out[solid, :3] = colors[votes[..., 1:].argmax(axis=2)][solid]
    out[solid, 3] = 255
    out = fx.over(fx.outline(out), _lamp(width, height, glass) if glass else _pin(x, y, width, height))
    out[max(0, shown) :] = 0
    if 0 < shown < height:
        out[shown - 1, out[shown - 1, :, 3] > 0, :3] = palette.rgb(palette.INK)
    return out


def _pin(x, y, width, height):
    """O pino de ouro. x e y são os pontos do desenho, a partir do eixo."""
    out = fx.blank(width, height)
    away = np.hypot(x, y).reshape(height, FINE, width, FINE).mean(axis=(1, 3))
    glint = np.hypot(x + 1.2, y - 1.2).reshape(height, FINE, width, FINE).mean(axis=(1, 3))
    size = 1.4 + (width - 5) / 2.0 * 0.08
    gold = palette.RAMPS["gold"]
    for mask, color in ((away < size, gold[4]), ((away < size) & (glint > size * 1.05), gold[3]), (glint < size * 0.3, gold[5])):
        out[mask] = (*palette.rgb(color), 255)
    return fx.outline(out)


def _lamp(width, height, glass):
    out = fx.blank(width, height)
    top, left = (height - lamp.SIDE) // 2, (width - lamp.SIDE) // 2
    out[top : top + lamp.SIDE, left : left + lamp.SIDE] = lamp.lamp("teal", glass)
    return out


def wheel(m, at, radius, t, faded=0, glass=None):
    """A roda, um desenho plano virado para a câmera, com o eixo em at. O que ficaria debaixo do
    chão não aparece."""
    side = 2 * radius + 5
    shown = int(round((m.here().at[1] + at[1]) * math.cos(PITCH) + side / 2.0)) + 1
    m.air((at[0], at[1] - side / 2.0 / math.cos(PITCH), at[2]), lambda *box: _picture(shown, *box, faded, glass), (side, side), t)


def pinwheel(t, faded=0, glass=None):
    m = Model()
    trim = TRIMS[faded]
    m.cylinder((0, 2.2, BACK), 12.4, 2.2, STONE_LOW, round=1.2)
    m.cylinder((0, 6.2, BACK), 10.4, 2.0, ENAMELS[faded], round=0.6)
    m.cylinder((0, 9.2, BACK), 8.6, 1.2, trim, round=0.6)
    m.cylinder((0, 12.4, BACK), 7.0, 2.4, STONE, top=3.6, round=0.6)
    m.limb((0, 12, BACK), (0, HUB, BACK), 2.6, 2.2, WOOD_UP)
    m.cylinder((0, 17.0, BACK), 3.8, 1.3, trim, round=0.5)
    # Na frente da haste, com o eixo no alto dela.
    wheel(m, (0, HUB + NEAR * math.tan(PITCH), BACK + NEAR), RADIUS, t, faded, glass)
    return m


def locked(step):
    """Um quadro do travar. A roda ainda corre no primeiro, e o último é o que fica. Os braços
    são outro desenho por cima, com o contorno deles, para se verem contra as pás."""
    left, out, spread, faded, glass = LOCK[step]
    image = render(pinwheel(REST + left / 360.0, faded, glass), CELL, FOOT)
    image = fx.over(image, render(_arms(out, spread), CELL, FOOT))
    if BITE <= step <= BITE + 1:
        for way in (-1, 1):
            x, y = _on_screen(way * (ARM[-1][0] - 2.0 + 4.0 * (step - BITE)), ARM[-1][1] + 1.0 + 4.0 * (step - BITE))
            fx.spark(image, x, y, 3 - 2 * (step - BITE), palette.WHITE)
    return image


def _face(x, y):
    """O ponto do modelo que aparece x à direita e y acima do eixo da roda."""
    return (x, (HUB * math.cos(PITCH) - BACK * math.sin(PITCH) + y) / math.cos(PITCH), 0.0)


def _on_screen(x, y):
    return np.round(project([_face(x, y)], FOOT)[0]).astype(int)


def _arms(out, spread):
    """Os dois braços e a braçadeira do pé, com a parte out do comprimento de fora, abertos
    spread graus em volta da dobradiça."""
    m = Model()
    cos, sin = math.cos(math.radians(spread)), math.sin(math.radians(spread))
    hinge = np.array(ARM[0])
    path = [hinge + (x * cos + y * sin, y * cos - x * sin) for x, y in np.array(ARM) - hinge]
    lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
    for way in (-1, 1):
        shown = sum(lengths) * out
        for index, (a, b, length) in enumerate(zip(path, path[1:], lengths)):
            if shown <= 0:
                break
            b = a + (b - a) * min(1.0, shown / length)
            nail = index == len(lengths) - 1
            m.limb(_face(way * a[0], a[1]), _face(way * b[0], b[1]), THICK, THICK * (0.55 if nail else 0.96), STEEL if nail else IRON)
            shown -= length
    m.box(_face(0, ARM[0][1]), (6.0, 2.8, 1.6), IRON, round=1.0)
    return m
