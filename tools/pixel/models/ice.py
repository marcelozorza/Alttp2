"""Gelo em bloco: o material do cubo de gelo e a barreira que fecha passagem."""

import math

import numpy as np

from .. import palette, sdf
from ..frozen import fissures
from ..ground import T, Rng
from ..sdf import Material, Model
from ..track import shift

BUBBLES = ((-12.0, -8.6, 2.0), (-7.4, -11.0, 1.1), (-15.0, -4.6, 1.1), (13.0, -9.8, 1.1), (-3.0, -8.8, 1.1))
CRACK = ((15.0, 12.0), (9.0, 6.5), (11.0, 2.5), (4.5, -3.0), (6.0, -6.0), (2.0, -10.0))


def _bubbles(u, v, tone):
    """Bolhas de ar presas no gelo: claras do lado da luz e fundas do outro."""
    for x, y, r in BUBBLES:
        lit = (v - y) - (u - x) > -0.6
        tone = np.where(np.hypot(u - x, v - y) < r, tone + np.where(lit, 0.26, -0.12), tone)
    return tone


def _split(u, v):
    """Quanto falta de cada ponto até a trinca."""
    near = np.full(u.shape, 99.0)
    for (ax, ay), (bx, by) in zip(CRACK, CRACK[1:]):
        along_it = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        near = np.minimum(near, np.hypot(u - ax - along_it * (bx - ax), v - ay - along_it * (by - ay)))
    return near


def cube(half, ramp="ice", tone=0.0, gloss=0.6, contrast=0.72, frost=0.06, creep=0.0, calm=None):
    """Gelo de um bloco com esta metade: as quinas foscas, o miolo fundo, que clareia
    embaixo, onde a luz se junta, bolhas, dois reflexos na frente e uma trinca atrás. frost é
    quanto as quinas clareiam, e calm, o meio e a metade da área da frente sem reflexo."""
    wide, tall, deep = half

    def paint(local, _model, _part):
        x, y, z = local.T
        aside = np.abs(x) / wide > np.abs(z) / deep
        u = np.where(aside, -z * np.sign(x), x * np.where(z < 0, -1.0, 1.0))
        edge = np.minimum(np.where(aside, deep, wide) - np.abs(u), tall - np.abs(y))
        inner = edge > 4.4
        if creep:
            # A geada entra das quinas para o miolo em pontas, e mais fundo nos cantos.
            ends = np.hypot(np.maximum(np.abs(u) - np.where(aside, deep, wide) + 9.0, 0), np.maximum(np.abs(y) - tall + 9.0, 0))
            tips = np.abs(np.sin(u * 0.47 + np.sin(y * 0.41) * 1.2)) * np.abs(np.sin(y * 0.52 + np.sin(u * 0.36) * 1.4))
            inner = (edge > 2.2 + creep * tips) & (ends < 8.4 - creep * 0.4 * tips)
        low = np.clip(0.5 - y / tall * 0.5, 0, 1)
        lit = np.where(inner, -0.15 + 0.26 * low**2, frost)
        lit = np.where(inner & (edge < 5.6), lit - 0.08, lit)
        lit = np.where(inner, _bubbles(u, y, lit), lit)
        front = ~aside & (z > 0)
        band = (x * 0.9 - y + 60.0) % 34.0
        lit = np.where(front & ((band < 3.4) | ((band > 5.6) & (band < 7.0))), lit + 0.17, lit)
        if calm:
            (at, up), (across, high) = calm
            face = front & (np.hypot((x - at) / across, (y - up) / high) < 1)
            lit = np.where(face, np.minimum(lit, -0.12), lit)
        gap = np.where(front, 99.0, _split(u, y))
        lit = np.where(gap < 0.7, 0.30, np.where(gap < 1.7, lit - 0.10, lit))
        return {}, lit.astype(np.float32)

    return Material(ramp, shift=tone, gloss=gloss, paint=paint, contrast=contrast)


# ------------------------------------------------------------------ barreira

# Rampa, tom e brilho de cada tipo, do mais claro ao mais escuro.
KINDS = {"common": ("ice", -0.10, 0.6), "thick": ("blue", -0.20, 0.6), "eternal": ("blue", -0.40, 0.0)}
# De cada tamanho em casas: quantos blocos há em cada fileira, da frente para o fundo,
# e a semente do arranjo. A dos veios vem depois. Todas escolhidas olhando.
PILES = {
    (1, 1): ((1, 2), 5),
    (2, 1): ((2, 3), 4),
    (1, 2): ((1, 2, 1), 8),
    (2, 2): ((3, 2, 3), 6),
    (3, 2): ((3, 4, 3), 9),
    (4, 2): ((4, 5, 4), 6),
    (10, 2): ((10, 12, 10), 6),
    (14, 2): ((14, 17, 14), 4),
    (16, 2): ((16, 19, 16), 6),
    (2, 4): ((3, 2, 3, 2, 3, 2, 3), 4),
}
VEINS = {(1, 1): 1, (2, 1): 1, (1, 2): 10, (2, 2): 8, (2, 4): 4}
# Metade da fundura de um bloco, a altura dos blocos e quanto a pilha passa acima
# da primeira casa.
DEEP, HEIGHTS, RISE = 15.0, (24.0, 34.0), 7.0


def _spread(mask, steps):
    for _ in range(steps):
        mask = mask | shift(mask, 1) | shift(mask, -1) | shift(mask, 0, 1) | shift(mask, 0, -1)
    return mask


def _veins(image, seed, w):
    """Veios brancos que sobem do pé da pilha e acendem o gelo em volta."""
    solid = image[..., 3] > 0
    rows, columns = np.where(solid)
    top, left = rows.min(), columns.min()
    tall, wide = rows.max() + 1 - top, columns.max() + 1 - left
    rng, room = Rng(seed), 20
    roots = np.linspace(0.16, 0.84, w + 1) + (rng.rand(w + 1) - 0.5) * 0.12
    starts = [
        (room + tall - 2, room + wide * at, (0.5 - at) * 0.7 - math.pi / 2, tall * (0.75 + 0.45 * rng.rand())) for at in roots
    ]
    mark = np.zeros(solid.shape)
    drawn = fissures((tall + 2 * room, wide + 2 * room), rng, starts, 1.0, 0.028)
    mark[top : top + tall, left : left + wide] = drawn[room:-room, room:-room]
    # O contorno fica inteiro.
    mark[_spread(~solid, 1)] = 0
    colors = np.array(palette.ramp("blue"), np.uint8)
    core = mark > 0
    glow = _spread(core, 3)
    for tone in (3, 2, 1, 0):
        image[glow & (image[..., :3] == colors[tone]).all(-1), :3] = colors[tone + 1]
    image[(shift(core, 0, 1) | shift(core, 1)) & ~core & ~_spread(~solid, 1), :3] = colors[4]
    image[core, :3] = colors[np.where(mark > 0.45, 6, 5)[core]]


def barrier(kind, w, h, cell, foot):
    """Barreira de w por h casas: blocos grandes e arredondados, cada um de um tamanho e
    virado para um lado. Fileira certa de blocos iguais parece muro de tijolo, e alto
    plano parece um lugar em que dá para subir. Os três tipos têm o mesmo arranjo, e o
    eterno tem veios acesos."""
    ramp, tone, gloss = KINDS[kind]
    rows, seed = PILES[w, h]
    rng = np.random.default_rng(seed)
    deep, tall = math.sin(sdf.PITCH), math.cos(sdf.PITCH)
    wide = w * T - 7
    near, far = 8.0, h * T + RISE - HEIGHTS[1] * tall - DEEP * deep
    m = Model()
    for row, count in enumerate(rows):
        z = -(near + (far - near) * row / (len(rows) - 1)) / deep
        # O bloco que está sozinho na fileira não chega aos dois lados dela.
        full = wide * (1.0 if count > 1 else rng.uniform(0.86, 1.0))
        share = rng.uniform(0.62, 1.38, count)
        share *= full / share.sum()
        left = -full / 2 + rng.uniform(-1, 1) * (wide - full) / 2
        for size in share:
            half = (size / 2 - 0.4, rng.uniform(*HEIGHTS) / 2, DEEP * rng.uniform(0.9, 1.1))
            at = (left + size / 2, half[1] + 0.5, z + rng.uniform(-6, 6))
            ice = cube(half, ramp, tone + rng.uniform(-0.05, 0.05), gloss, 0.8)
            m.box(at, half, ice, rot=rng.uniform((-6, -12, -6), (6, 12, 6)), round=5.0)
            left += size
    image = sdf.render(m, cell, foot)
    if kind == "eternal":
        _veins(image, VEINS[w, h], w)
    return image
