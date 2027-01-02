"""A caixa dos itens do Giorgino, vista de cima: madeira com cantoneiras douradas e oito
divisões de forro acolchoado. O menu de itens (ui/item_menu.gd) desenha a caixa vazia e,
por cima, as divisões que têm item."""

import numpy as np

from . import fx, palette
from .ground import fbm, relief
from .plates import box, disc, grid, layer

COLUMNS, ROWS = 4, 2
# Lado de uma divisão, madeira entre duas e madeira da borda, em pixels de arte.
CELL, GAP, RAIL = 78, 12, 21
SIZE = (
    COLUMNS * CELL + (COLUMNS - 1) * GAP + 2 * RAIL,
    ROWS * CELL + (ROWS - 1) * GAP + 2 * RAIL,
)
# A pata bordada nas divisões vazias: centro e raios da almofada e dos dedos.
PAW = [(0, 6.5, 9.5, 7.5), (-13, -4, 4.0, 5.4), (-5, -10.5, 4.0, 5.8), (5, -10.5, 4.0, 5.8), (13, -4, 4.0, 5.4)]
# Lado da etiqueta que leva a letra do botão.
TAG = 27


def case(full):
    """A caixa inteira, com todas as divisões à espera de um item (full) ou todas vazias."""
    w, h = SIZE
    x, y = grid(w, h)
    image = fx.blank(w, h)
    _wood(image, x, y)
    for row in range(ROWS):
        for column in range(COLUMNS):
            cx = (column - (COLUMNS - 1) / 2) * (CELL + GAP)
            cy = (row - (ROWS - 1) / 2) * (CELL + GAP)
            _lining(image, x - cx, y - cy, full)
    _fittings(image, x, y)
    return image


def _wood(image, x, y):
    """O corpo: réguas com o veio no comprimento delas, e as quinas em meia-esquadria."""
    w, h = SIZE
    out = box(x, y, w / 2 - 1, h / 2 - 1, 7)
    lying = h / 2 - np.abs(y) < np.minimum(w / 2 - np.abs(x), RAIL + 1)
    lying |= (np.abs(y) < GAP / 2 + 1) & (w / 2 - np.abs(x) > RAIL)
    along = fbm((h, w), (h // 3, w // 40), 11, 2)
    across = fbm((h, w), (h // 40, w // 3), 12, 2)
    grain = np.where(lying, along, across) - 0.5
    layer(image, out, "wood", 0.44, 4.0, 3.2, grain=grain * 2.6)


def _lining(image, x, y, full):
    """Uma divisão: a parede de madeira na sombra e o forro, uma almofada com a costura à
    vista. Vazia, ela fica no escuro, com uma pata bordada."""
    layer(image, box(x, y, CELL / 2, CELL / 2, 6), "wood", 0.10, 3.0, -2.4)
    pad = box(x, y, CELL / 2 - 4, CELL / 2 - 4, 6)
    swell = np.sin(np.clip(pad / 16, 0, 1) * np.pi / 2)
    value = (0.26 if full else 0.08) + relief(swell * 7.0, 0.16) + 0.10 * swell * full
    colors = np.array(palette.ramp("slate"), np.uint8)
    inside = pad > 0
    image[inside, :3] = colors[np.clip((value * len(colors)).astype(int), 0, len(colors) - 1)][inside]
    seam = (pad > 6) & (pad <= 7) & ((x + y) % 6 < 3.5)
    image[seam, :3] = palette.rgb(palette.RAMPS["gold" if full else "slate"][2 if full else 1])
    if not full:
        paw = np.max([disc((x - px) / rx, (y - py) / ry, 1.0, 1.0) for px, py, rx, ry in PAW], 0)
        image[paw > 0, :3] = palette.rgb(palette.RAMPS["slate"][1])


def _fittings(image, x, y):
    """Cantoneiras, e o fecho em osso no meio da régua de baixo."""
    w, h = SIZE
    out = box(x, y, w / 2 - 1, h / 2 - 1, 7)
    for sx in (-1, 1):
        for sy in (-1, 1):
            near = np.maximum(w / 2 - x * sx, 0) + np.maximum(h / 2 - y * sy, 0)
            layer(image, np.minimum(out, (31 - near) * 0.72), "gold", 0.56, 2.6, 2.2)
            stud = disc(x - sx * (w / 2 - 9.5), y - sy * (h / 2 - 9.5), 2.4, 1.0)
            layer(image, stud, "gold", 0.70, 1.6, 1.4)
    low = h / 2 - RAIL / 2
    layer(image, box(x, y - low, 25, 8, 5), "gold", 0.44, 2.4, 1.8)
    bone = np.max([box(x, y - low, 11, 2.0, 1.5)] + [disc(x - bx, y - low - by, 3.2, 1.0) for bx in (-11, 11) for by in (-2.2, 2.2)], 0)
    layer(image, bone, "bone", 0.72, 2.0, 1.4)


def tag():
    """Etiqueta redonda na quina da divisão, onde o jogo escreve a letra do botão."""
    x, y = grid(TAG, TAG)
    image = fx.blank(TAG, TAG)
    layer(image, disc(x, y, 12.4, 1.0), "gold", 0.50, 2.4, 2.2)
    layer(image, disc(x, y, 9.8, 1.0), "slate", 0.05, 2.0, -1.0)
    return image
