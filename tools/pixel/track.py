"""Os trilhos da mina: dormentes de madeira velha, dois trilhos de ferro gasto e
a brita embaixo. É só desenho, rente ao chão. O canal do bloco pesado, que é do
jogo, está em plates.rail e não tem dormente.

A folha tem, de cima para baixo: as retas em pé, as retas deitadas, as pontas e
as curvas. As pontas são quatro quebradas e quatro que entram na plataforma do
meio da sala (emblems.turntable). Quem põe cada peça no lugar é o MineTrack.
"""

import math

import numpy as np

from . import palette
from .ground import T, Rng, fbm

# Do meio da via ao meio de cada trilho, meio dormente e de um ao outro.
GAUGE = 10.5
SLEEPER = 19.0
STEP = 16.0
# Raio das curvas e o lado do desenho delas, que passa do meio da via.
CURVE = 2 * T
BEND = CURVE + T // 2
STRAIGHTS = 4
# Do meio da plataforma ao aro dela, onde acabam os trilhos que vêm de fora.
RIM = 65


def shift(mask, down, right=0):
    """A máscara empurrada. O que entra pela borda repete a borda, como a via
    que segue na peça do lado."""
    rows = np.clip(np.arange(mask.shape[0]) - down, 0, mask.shape[0] - 1)
    columns = np.clip(np.arange(mask.shape[1]) - right, 0, mask.shape[1] - 1)
    return mask[np.ix_(rows, columns)]


def tone(mask, base):
    """O tom de cada ponto de uma peça baixa, com luz de cima e da esquerda."""
    lit = mask & ~(shift(mask, 1) & shift(mask, 0, 1))
    dark = mask & ~(shift(mask, -1) & shift(mask, 0, -1))
    return base + (lit & ~dark).astype(int) - (dark & ~lit).astype(int)


def paint(image, mask, index, ramp, alpha=255):
    colors = np.array(palette.ramp(ramp), np.uint8)
    index = np.clip(np.broadcast_to(index, mask.shape), 0, len(colors) - 1)
    image[mask, :3] = colors[index[mask]]
    image[mask, 3] = np.maximum(image[mask, 3], alpha)


def rails(image, across, ends=None):
    """Os dois trilhos, com o topo gasto pelas rodas e a sombra embaixo."""
    ends = np.ones(across.shape, bool) if ends is None else ends
    mask = (np.abs(np.abs(across) - GAUGE) <= 1.5) & ends
    rust = fbm(across.shape, tuple(s // 8 for s in across.shape), 4, 2) > 0.64
    paint(image, (shift(mask, 2, 1) | shift(mask, 1, 1)) & ~mask, 0, "mine_wall")
    index = tone(mask, 3)
    index[index == 2] = 1
    paint(image, mask, index, "iron")
    paint(image, mask & rust, tone(mask, 1), "orange")


def lay(along, across, seed, length=T, inside=None, broken=False):
    """Uma peça da via. along anda por ela e across vai de um lado ao outro."""
    shape, rng = along.shape, Rng(seed)
    image = np.zeros(shape + (4,), np.uint8)
    inside = np.ones(shape, bool) if inside is None else inside
    count = round(length / STEP)
    step = length / count
    order = np.clip(np.floor(along / step), 0, count - 1).astype(int)
    pick = lambda low, high: (low + (high - low) * rng.rand(count))[order]
    grain = fbm(shape, tuple(max(1, s // 12) for s in shape), seed + 1, 3)
    # Brita: o chão mais escuro em volta, de beirada irregular, e pedrinhas. Nas
    # emendas a beirada tem sempre a mesma largura.
    bed = inside & (np.abs(across) < 22 + (grain - 0.5) * 14 * np.sin(math.pi * along / length))
    if broken:
        bed &= along < 34 + grain * 16
    paint(image, bed, 1, "mine_floor", 140)
    stones = rng.rand(*shape) > 0.985
    stones = (stones | shift(stones, 0, 1)) & bed
    paint(image, shift(stones, 1) & bed, 0, "mine_wall")
    paint(image, stones, 4, "mine_floor")
    # Dormentes: cada um com o seu tamanho, tom e folga.
    lean = pick(-0.05, 0.05)
    slip = pick(-1.4, 1.4)
    if broken:
        lean = np.where(order == count - 1, 0.24, lean)
        slip = np.where(order == count - 1, 2.0, slip)
    off = along - (order + 0.5) * step - slip - across * lean
    reach = SLEEPER - pick(0.0, 2.6) * (across < 0) - pick(0.0, 2.6) * (across > 0)
    wood = inside & (np.abs(off) < 3.9) & (np.abs(across) < reach)
    snapped = (pick(0, 1) < 0.16) & (across > 2 + grain * 8)
    wood &= ~snapped
    paint(image, (shift(wood, 2) | shift(wood, 1, 1) | shift(wood, 3)) & ~wood, 0, "mine_wall")
    veins = np.sin(off * 2.1 + grain * 9 + order * 1.7) > 0.55
    index = tone(wood, np.where(pick(0, 1) < 0.4, 2, 3)) - (veins & (np.abs(off) < 3)).astype(int)
    paint(image, wood, np.maximum(index, 1), "brown")
    # Pregos de cada lado do trilho.
    spike = wood & (np.abs(off) < 1.1) & (np.abs(np.abs(np.abs(across) - GAUGE) - 3.5) < 0.6)
    paint(image, spike, 4, "iron")
    if not broken:
        rails(image, across, inside)
        return image
    # Na ponta, um trilho acaba antes e o outro abre para fora.
    bend = np.where(across > 0, np.maximum(0, along - 24) ** 2 * 0.022, 0)
    rails(image, across - bend, inside & (along < np.where(across > 0, 41, 29)))
    return image


def _grid(size):
    y, x = np.mgrid[0:size, 0:size]
    return x + 0.5, y + 0.5


def curve(side_x, side_y, seed):
    """Curva que liga a via de pé, que vem de side_y, à deitada, que vem de
    side_x. O cruzamento das duas fica a meia casa do canto do desenho."""
    x, y = _grid(BEND)
    middle = lambda side: T / 2 if side > 0 else BEND - T / 2
    u = CURVE - (x - middle(side_x)) * side_x
    v = CURVE - (y - middle(side_y)) * side_y
    along = np.arctan2(v, np.maximum(u, 1e-6)) * CURVE
    inside = (u >= 0) & (v >= 0)
    return lay(np.where(inside, along, 0), np.hypot(u, v) - CURVE, seed, CURVE * math.pi / 2, inside)


def track_sheet():
    """Três linhas de casas e, embaixo, as quatro curvas de duas casas e meia."""
    x, y = _grid(T)
    half = T / 2
    out = np.zeros((3 * T + BEND, 4 * BEND, 4), np.uint8)
    put = lambda image, left, top: out.__setitem__(
        (slice(top, top + image.shape[0]), slice(left, left + image.shape[1])), image
    )
    for i in range(STRAIGHTS):
        put(lay(y, x - half, 30 + i), i * T, 0)
        put(lay(x, y - half, 40 + i), i * T, T)
    # De onde vem a via que se quebra: de cima, da direita, de baixo, da esquerda.
    ways = ((y, x - half), (T - x, y - half), (T - y, x - half), (x, y - half))
    for i, (along, across) in enumerate(ways):
        put(lay(along, across, 50 + i, broken=True), i * T, 2 * T)
        dock = np.zeros((T, T, 4), np.uint8)
        rails(dock, across, along < 2 * T - RIM)
        put(dock, (4 + i) * T, 2 * T)
    for i, (side_x, side_y) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        put(curve(side_x, side_y, 60 + i), i * BEND, 3 * T)
    return out
