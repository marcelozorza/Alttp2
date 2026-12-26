"""O L e o R, na forma dos botões de ombro do controle de Super Nintendo (pedido de Marcelo em
2026-12-26): largos, baixos, com a quina de fora redonda e menores que os do losango
(interface.pad). A capa lisa leva a letra gravada, e o rebaixo, o ícone do item."""

import numpy as np

from . import fx, interface, palette
from .plates import box, grid, layer

CELL = (60, 42)
# Meia largura e meia altura, e o raio das quinas: a de fora em cima, a de fora embaixo e as
# de dentro.
HALF, CORNERS = (27.0, 15.0), (20.0, 8.0, 6.0)
# O rebaixo: a meia largura dele e quanto o meio dele dista do meio do botão, para dentro.
WELL, INWARD = 15.5, 8.0
# O meio da letra, para fora.
LETTER = 17.0
# A etiqueta da caixa de itens, na mesma forma.
TAG, TAG_HALF, TAG_CORNERS = (36, 27), (15.0, 10.6), (13.0, 5.5, 4.0)
SIDES = {"l": -1, "r": 1}


def _shape(x, y, side, half, corners):
    """Quanto o ponto está para dentro da forma. side é o lado de fora: -1 no L e 1 no R."""
    outside = x * side > 0
    r = np.select([outside & (y < 0), outside], corners[:2], corners[2])
    qx, qy = np.abs(x) - half[0] + r, np.abs(y) - half[1] + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def shoulder(name, kind):
    """O L ou o R: ready, held, que é o mesmo apertado, empty, sem item, e spent, o véu de
    quando as cargas acabam."""
    side = SIDES[name]
    x, y = grid(*CELL)
    image = fx.blank(*CELL)
    d = _shape(x, y, side, HALF, CORNERS)
    if kind == "spent":
        image[d > -1] = (*palette.rgb(palette.BLACK), 150)
        return image
    image[_shape(x, y - 1.5, side, HALF, CORNERS) > -1] = (*palette.rgb(palette.INK), 210)
    drop = 2 if kind == "held" else 0
    d = _shape(x, y - drop, side, HALF, CORNERS)
    base, lift = {"ready": (0.56, 2.6), "held": (0.40, -1.8), "empty": (0.36, 2.0)}[kind]
    layer(image, d, interface.UI, base, 2.8, lift)
    well = np.minimum(box(x + side * INWARD, y - drop, WELL, HALF[1] - 3.0, 5), d - 2.4)
    layer(image, well, interface.UI, 0.10 if kind == "empty" else 0.14, 4.0, -2.2)
    _engrave(image, name.upper(), side * LETTER, drop, kind == "empty")
    return image


def _engrave(image, letter, at, drop, dim):
    """A letra gravada na capa, com a luz na beira de baixo de cada traço."""
    glyph = (interface.words(letter, 2, "#ffffff")[..., :3] == 255).all(-1)
    glyph = glyph[:, glyph.any(0)]
    height, width = glyph.shape
    top, left = CELL[1] // 2 - height // 2 + drop, round(CELL[0] / 2 + at - width / 2)
    for below, color in ((1, palette.ramp(interface.UI)[-2 if dim else -1]), (0, palette.rgb(palette.INK))):
        part = image[top + below : top + below + height, left : left + width]
        part[glyph, :3] = color


def tag(name):
    """A etiqueta do L ou do R na quina da divisão, onde o jogo escreve a letra."""
    x, y = grid(*TAG)
    image = fx.blank(*TAG)
    d = _shape(x, y, SIDES[name], TAG_HALF, TAG_CORNERS)
    layer(image, d, "gold", 0.50, 2.4, 2.2)
    layer(image, d - 2.6, "slate", 0.05, 2.0, -1.0)
    return image
