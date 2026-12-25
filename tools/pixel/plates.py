"""O que fica deitado no chão: placas, interruptores, trilho, soleira das
grades e a da saída. Pintado de cima, em camadas com bisel, com a mesma
luz do resto. O gelo liso está em frozen.py e os trilhos da mina em track.py."""

import math

import numpy as np

from . import fx, palette
from .ground import T, fbm, relief

S = 48


def grid(w=S, h=S):
    """Coordenadas a partir do centro."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return x - (w - 1) / 2, y - (h - 1) / 2


def box(x, y, hw, hh, r=3.0):
    """Quanto o ponto está para dentro de um retângulo de cantos redondos."""
    qx, qy = np.abs(x) - hw + r, np.abs(y) - hh + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def disc(x, y, r, flat=0.86):
    return r - np.hypot(x, y / flat)


def diamond(x, y, r, flat=0.86):
    return (r - np.abs(x) - np.abs(y / flat)) * 0.72


def layer(image, d, ramp, base, bevel=2.0, lift=1.6, line=True, glow=None, grain=0.0):
    """Uma camada: contorno, bisel e tom. glow ignora a luz."""
    inside = d > 0
    if line:
        rim = (d <= 0) & (d > -1.05)
        image[rim, :3] = palette.rgb(palette.INK)
        image[rim, 3] = 255
    height = np.clip(d / bevel, 0, 1) * lift
    value = np.full(d.shape, base) + relief(height, 0.20) + grain * 0.12
    if glow is not None:
        value = np.full(d.shape, glow) + np.clip(d / 9.0, 0, 1) * 0.25
    steps = len(palette.RAMPS[ramp])
    colors = np.array(palette.ramp(ramp), np.uint8)
    image[inside, :3] = colors[np.clip((value * steps).astype(int), 0, steps - 1)][inside]
    image[inside, 3] = 255
    return image


def _grain(seed, shape=(S, S)):
    return fbm(shape, 8, seed, 2) - 0.5


def switch(down=0.0, hot=0.66):
    """Interruptor quadrado com a gema em losango, a mesma do bloco pesado. down é quanto ele já
    afundou, de 0 a 1. No fundo a gema acende, e hot é a força dela."""
    x, y = grid()
    image = fx.blank(S, S)
    grain = _grain(3)
    lit = down >= 1.0
    layer(image, box(x, y, 21, 20, 4), "iron", 0.46, 2.0, 1.6, grain=grain)
    layer(image, box(x, y, 17, 16, 3), "iron", 0.08, 2.0, -1.4, line=False)
    drop = round(-2 + 3 * down)
    if not lit:
        layer(image, box(x, y - 2.5, 15.5, 13.5, 3), "slate", 0.22, 2.0, 0.6)
    layer(image, box(x, y - drop, 15.5, 13.5, 3), "slate", 0.62 - 0.22 * down, 2.4, 1.8, grain=grain)
    gem = diamond(x, y - drop, 10.5)
    layer(image, gem, "gold", 0.62, 1.5, 1.6)
    layer(image, gem - 2.4, "fire" if lit else "red", 0.5, 3.0, 2.4, glow=hot if lit else None)
    return image


def dial(left=0.0, down=None, hot=0.72):
    """Placa de tempo: disco com doze marcas no sulco. left é a fração do tempo que resta, e zero
    é a placa solta. down e hot são os mesmos do interruptor."""
    x, y = grid()
    image = fx.blank(S, S)
    down = float(left > 0) if down is None else down
    lit = down >= 1.0
    grain = _grain(5)
    layer(image, disc(x, y, 22.5), "iron", 0.46, 2.0, 1.6, grain=grain)
    layer(image, disc(x, y, 19), "iron", 0.10, 1.5, -1.2, line=False)
    turn = (np.arctan2(x, -y / 0.86) / math.tau) % 1.0
    radius = np.hypot(x, y / 0.86)
    marks = 12
    near = np.abs((turn * marks) % 1.0 - 0.5) < 0.36
    groove = (radius > 14.0) & (radius < 18.4) & near
    on = np.floor(turn * marks) < math.ceil(left * marks - 1e-6)
    dark, bright = palette.ramp("green")[2], palette.ramp("green")[6]
    image[groove, :3] = dark
    image[groove & on & lit, :3] = bright
    image[groove & on & lit & (radius < 15.2), :3] = palette.ramp("green")[5]
    drop = round(-2 + 3 * down)
    if not lit:
        layer(image, disc(x, y - 2.0, 12.4), "slate", 0.22, 2.0, 0.6)
    layer(image, disc(x, y - drop, 12.4), "slate", 0.62 - 0.20 * down, 2.2, 1.8, grain=grain)
    layer(image, disc(x, y - drop, 7.2), "gold", 0.60, 1.4, 1.5)
    layer(image, disc(x, y - drop, 5.4), "green", 0.52, 3.0, 2.2, glow=hot if lit else None)
    if not lit:
        shine = np.hypot(x + 1.8, y - drop + 2.2) < 1.3
        image[shine, :3] = palette.ramp("green")[6]
    return image


# Quanto a placa de aviso afunda quando pisada, em pixels.
MESSAGE_SINK = 3


def message(t, sunk=0):
    """Placa de aviso: laje redonda de pedra, no tom do marco com a pata, com a exclamação
    gravada em ouro velho e um brilho que corre pelo filete em volta dela. Pisada, ela afunda
    na cova e o ouro acende. sunk é o quanto já afundou, em pixels."""
    x, y = grid()
    image = fx.blank(S, S)
    lit, up = sunk / MESSAGE_SINK, MESSAGE_SINK - sunk
    turn = np.arctan2(x, -y) / math.tau % 1.0
    # A beira gasta, com três lascas.
    worn = np.minimum(_grain(8) * 3.0, 0)
    for at, deep in ((0.17, 2.6), (0.44, 1.8), (0.78, 3.2)):
        worn -= deep * np.clip(1 - (np.abs(turn - at) / 0.035) ** 2, 0, 1)
    layer(image, disc(x, y - 1, 22.4, 0.90), "slate", 0.10, 1.6, -0.6)
    # A espessura da laje, que some na cova.
    layer(image, disc(x, y, 20.6, 0.90) + worn, "slate", 0.22, 1.4, 0.4, line=False)
    y = y + up
    slab = disc(x, y, 20.6, 0.90) + np.roll(worn, -up, 0)
    layer(image, slab, "slate", 0.62 + 0.05 * lit, 2.2, 1.4, line=up > 0, grain=np.roll(_grain(9), -up, 0) * 3.4)
    if not up:
        shade = (slab > 0) & (disc(x - 1, y - 2, 20.6, 0.90) <= 0)
        image[shade, :3] = palette.ramp("slate")[1]
    ring = np.abs(np.hypot(x, y / 0.90) - 15.8) < 1.4
    # Em dois lugares o ouro já caiu do filete.
    bare = ring & ((np.abs(turn - 0.36) < 0.022) | (np.abs(turn - 0.905) < 0.014))
    _engrave(image, ring, lit)
    image[bare, :3] = palette.ramp("slate")[1]
    stem = (np.abs(x) < 3.5 - (y + 9.5) * 0.10) & (y > -10.5) & (y < 2.2)
    _engrave(image, stem | (np.hypot(x, y - 6.4) < 2.7), lit, 1)
    if not lit:
        # O brilho dá uma volta no filete, com um rastro.
        behind = (t - turn) % 1.0
        gold = palette.ramp("gold")
        for long, tone in ((0.20, 3), (0.11, 4), (0.05, 5)):
            image[ring & ~bare & (behind < long), :3] = gold[tone]
    return image


def _engrave(image, mask, lit, shine=0):
    """Um entalhe cheio de ouro: a beira de cima na sombra, e a de baixo, na luz. lit, de 0 a
    1, acende o ouro, e shine clareia o ouro apagado."""
    gold, stone = palette.ramp("gold"), palette.ramp("slate")
    above, below = np.roll(mask, 1, 0), np.roll(mask, -1, 0)
    if lit < 0.5:
        image[above & ~mask, :3] = stone[5]
        image[mask, :3] = gold[2 + shine]
        image[mask & ~above, :3] = gold[shine]
        image[mask & ~below, :3] = gold[3 + shine]
    else:
        image[mask, :3] = gold[4]
        image[mask & ~above, :3] = gold[3]
        image[mask & below & above & np.roll(mask, 1, 1) & np.roll(mask, -1, 1), :3] = gold[5]


def sill(lying, first, last):
    """Soleira de ferro da grade numa casa: a chapa baixa em que se abrem os buracos das
    estacas. lying é a que atravessa de lado a lado, e first e last dizem se ela acaba
    ali."""
    x, y = grid(T, T)
    along, across = (x, y) if lying else (y, x)
    near, far = -T if not first else -T / 2 + 1.5, T if not last else T / 2 - 1.5
    middle, half = (near + far) / 2, (far - near) / 2
    wide = 9.0 if lying else 13.5
    image = fx.blank(T, T)
    d = box(along - middle, across, half, wide, 2.5)
    layer(image, d, "iron", 0.50, 2.0, 1.6, grain=_grain(12))
    layer(image, d - 3.0, "iron", 0.36, 1.2, -1.0, line=False, grain=_grain(12))
    return image


def socket(ramp, heat=None):
    """Buraco de uma estaca, com o aro esmaltado na cor dela. heat é a força do aro que arde
    quando a grade se move, e a cor dele também chega ao fundo do buraco."""
    x, y = grid()
    image = fx.blank(S, S)
    layer(image, disc(x, y, 11.6, 0.55), ramp, 0.55, 1.2, 1.4, glow=heat)
    layer(image, disc(x, y, 10.0, 0.42), "iron", 0.0, 1.0, 0.0, line=False)
    if heat:
        layer(image, disc(x, y - 1.5, 7.4, 0.36), ramp, 0.0, 1.0, 0.0, line=False, glow=heat * 0.32)
    return image


def rail(mask):
    """Trilho do bloco pesado: canal rebaixado, com borda de ferro nos lados
    sem trilho vizinho. mask soma 1 cima, 2 direita, 4 baixo, 8 esquerda."""
    y, x = np.mgrid[0:T, 0:T]
    image = fx.blank(T, T)
    image[..., :3] = palette.ramp("iron")[0]
    image[..., 3] = 118
    iron = palette.ramp("iron")
    ink = palette.rgb(palette.INK)
    sides = {
        1: (y, x),
        2: (T - 1 - x, y),
        4: (T - 1 - y, x),
        8: (x, y),
    }
    for bit, (away, along) in sides.items():
        if mask & bit:
            continue
        for i, color in enumerate((ink, iron[5] if bit in (1, 8) else iron[3], iron[4] if bit in (1, 8) else iron[2], iron[2], ink)):
            line = away == i
            image[line, :3] = color
            image[line, 3] = 255
        if bit in (1, 8):
            deep = (away > 4) & (away < (11 if bit == 1 else 8))
            image[deep, 3] = np.maximum(image[deep, 3], 176)
        bolt = (away >= 1) & (away <= 3) & (np.abs(along - 24) <= 1)
        image[bolt, :3] = iron[5]
        image[bolt & (away == 3), :3] = iron[1]
    return image


def exit_door():
    """Vão da saída, 108 por 48: um corte na parede, com a luz de fora numa cor só."""
    w, h = 108, 48
    image = fx.blank(w, h)
    gold = palette.ramp("gold")
    # De fora para dentro: o contorno, a quina da parede que a luz pega e a luz.
    for margin, color in ((10, palette.rgb(palette.INK)), (12, gold[4]), (14, gold[5])):
        image[:, margin : w - margin] = (*color, 255)
    return image


def exit_beam():
    """O facho da saída no chão da sala, em três faixas pontilhadas."""
    w, h = 144, 60
    y, x = np.mgrid[0:h, 0:w].astype(float)
    up = (h - 1 - y) / h
    half = 40 + up * 26
    away = np.abs(x - (w - 1) / 2)
    image = fx.blank(w, h)
    color = palette.ramp("gold")[5]
    strength = (1 - up) * np.clip((half - away) / 14, 0, 1)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    threshold = bayer[y.astype(int) % 4, x.astype(int) % 4]
    steps = np.floor(strength * 3 + threshold).clip(0, 3)
    image[..., :3] = color
    image[..., 3] = (steps * 34).astype(np.uint8)
    return image
