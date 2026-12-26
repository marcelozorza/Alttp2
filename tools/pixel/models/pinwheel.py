"""O cata-vento: quatro pás de papel dobrado numa haste, sobre um pé com o anel de esmalte da
cor da porta que ele abre."""

import math

import numpy as np

from .. import fx, palette
from ..sdf import PITCH, Material, Model
from .objects import GOLD, STONE, STONE_LOW, WOOD_UP

BLADES = ("red", "gold", "teal", "purple")
# Do eixo à ponta de uma pá e do chão ao eixo, em pixels de arte.
RADIUS, HUB = 28, 47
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


def _picture(shown, width, height, t):
    """As pás vistas de frente, nas primeiras shown linhas. A volta é a do ponteiro do
    relógio, com a dobra na frente."""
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
    colors = np.array([palette.rgb(tone) for ramp in BLADES for tone in palette.RAMPS[ramp]], np.uint8)
    out = fx.blank(width, height)
    out[solid, :3] = colors[votes[..., 1:].argmax(axis=2)][solid]
    out[solid, 3] = 255
    out = fx.outline(out)
    pin = fx.blank(width, height)
    away = np.hypot(x, y).reshape(height, FINE, width, FINE).mean(axis=(1, 3))
    glint = np.hypot(x + 1.2, y - 1.2).reshape(height, FINE, width, FINE).mean(axis=(1, 3))
    size = 1.4 + radius * 0.08
    gold = palette.RAMPS["gold"]
    for mask, color in ((away < size, gold[4]), ((away < size) & (glint > size * 1.05), gold[3]), (glint < size * 0.3, gold[5])):
        pin[mask] = (*palette.rgb(color), 255)
    out = fx.over(out, fx.outline(pin))
    out[max(0, shown) :] = 0
    if 0 < shown < height:
        out[shown - 1, out[shown - 1, :, 3] > 0, :3] = palette.rgb(palette.INK)
    return out


def wheel(m, at, radius, t):
    """A roda, um desenho plano virado para a câmera, com o eixo em at. O que ficaria debaixo do
    chão não aparece."""
    side = 2 * radius + 5
    shown = int(round((m.here().at[1] + at[1]) * math.cos(PITCH) + side / 2.0)) + 1
    m.air((at[0], at[1] - side / 2.0 / math.cos(PITCH), at[2]), lambda *box: _picture(shown, *box), (side, side), t)


def pinwheel(t):
    m = Model()
    z = -4
    m.cylinder((0, 2.2, z), 12.4, 2.2, STONE_LOW, round=1.2)
    m.cylinder((0, 6.2, z), 10.4, 2.0, Material("teal", gloss=0.5), round=0.6)
    m.cylinder((0, 9.2, z), 8.6, 1.2, GOLD, round=0.6)
    m.cylinder((0, 12.4, z), 7.0, 2.4, STONE, top=3.6, round=0.6)
    m.limb((0, 12, z), (0, HUB, z), 2.6, 2.2, WOOD_UP)
    m.cylinder((0, 17.0, z), 3.8, 1.3, GOLD, round=0.5)
    # Na frente da haste, com o eixo no alto dela.
    near = 16.0
    wheel(m, (0, HUB + near * math.tan(PITCH), z + near), RADIUS, t)
    return m
