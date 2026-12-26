"""Gelo em bloco: o material do cubo de gelo e a barreira que fecha passagem."""

import math

import numpy as np

from .. import sdf
from ..ground import T
from ..sdf import Material, Model

BUBBLES = ((-12.0, -8.6, 2.0), (-7.4, -11.0, 1.1), (-15.0, -4.6, 1.1), (13.0, -9.8, 1.1), (-3.0, -8.8, 1.1))
CRACK = ((15.0, 12.0), (9.0, 6.5), (11.0, 2.5), (4.5, -3.0), (6.0, -6.0), (2.0, -10.0))


def _bubbles(u, v, tone):
    """Bolhas de ar presas no gelo: claras do lado da luz e fundas do outro."""
    for x, y, r in BUBBLES:
        lit = (v - y) - (u - x) > -0.6
        tone = np.where(np.hypot(u - x, v - y) < r, tone + np.where(lit, 0.26, -0.12), tone)
    return tone


def _split(u, v, crack=CRACK):
    """Quanto falta de cada ponto até a trinca."""
    near = np.full(u.shape, 99.0)
    for (ax, ay), (bx, by) in zip(crack, crack[1:]):
        along_it = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        near = np.minimum(near, np.hypot(u - ax - along_it * (bx - ax), v - ay - along_it * (by - ay)))
    return near


def _glint(x, y):
    """Onde caem os dois reflexos deitados, como num vidro."""
    band = (x * 0.9 - y + 60.0) % 34.0
    return (band < 3.4) | ((band > 5.6) & (band < 7.0))


def cube(half, ramp="ice", tone=0.0, gloss=0.6, contrast=0.72, frost=0.06, creep=0.0, calm=None):
    """Gelo de um bloco com esta metade: as quinas foscas, o miolo fundo, que clareia
    embaixo, onde a luz se junta, bolhas, dois reflexos na frente e uma trinca atrás. frost é
    quanto as quinas clareiam, creep, quantos pixels a geada delas avança em pontas para o
    miolo, e calm, o meio e a metade da área da frente sem reflexo."""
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
        lit = np.where(front & _glint(x, y), lit + 0.17, lit)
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
KINDS = {"common": ("ice", -0.10, 0.6), "thick": ("blue", -0.20, 0.6), "eternal": ("blue", -0.57, 0.0)}
# De cada tamanho em casas: quantos blocos há em cada fileira, da frente para o fundo,
# e a semente do arranjo. Todas escolhidas olhando.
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
# Metade da fundura de um bloco, a altura dos blocos e quanto a pilha passa acima
# da primeira casa.
DEEP, HEIGHTS, RISE = 15.0, (24.0, 34.0), 7.0


def _old(half, ramp, tone, rng):
    """O gelo eterno: o mesmo bloco, com uma trinca curta que nasce numa quina e morre dentro
    dele, e a geada no alto, que se junta no fundo e escorre em fiapos. Ela cobre só um
    pedaço do bloco, para o alto não parecer uma laje."""
    ice = cube(half, ramp, tone, 0.0, 0.8)
    wide, tall, deep = half
    side = 1.0 if rng.uniform() < 0.5 else -1.0
    # A trinca desce do alto do bloco ou entra por um lado dele.
    if rng.uniform() < 0.6:
        path, course = [np.array([side * wide * rng.uniform(0.35, 0.85), tall - 1.5])], -math.pi / 2 - side * 0.35
    else:
        path, course = [np.array([side * (wide - 1.0), tall * rng.uniform(-0.1, 0.5)])], -math.pi / 2 - side * 1.05
    for bend in (0.5, -0.45, 0.35)[: rng.integers(2, 4)]:
        turn = course - side * bend * rng.uniform(0.7, 1.2)
        path.append(path[-1] + np.array([math.cos(turn), math.sin(turn)]) * rng.uniform(3.4, 5.8))
    middle, reach, thick = rng.uniform(-0.14, 0.14) * wide, wide * rng.uniform(0.84, 1.0), rng.uniform(4.6, 7.4)
    gap, slip, seed = rng.uniform(5.0, 6.6), rng.uniform(0, 9), rng.uniform(0, 9)

    def paint(local, model, part):
        x, y, z = local.T
        other, lit = ice.paint(local, model, part)
        front = (z > 0) & (np.abs(x) / wide <= np.abs(z) / deep)
        near = np.where(front, _split(x, y, path), 99.0)
        # Tão escuro, o bloco só se solta do vizinho pelo fio das quinas da frente.
        rim = np.minimum(wide - np.abs(x), y + tall)
        lit = np.where(front & (y < tall - 5.0) & (rim > 1.0) & (rim < 3.2), lit + 0.26, lit)
        lit = np.where(front & (rim > 5.0) & (y < 0.45 * tall) & _glint(x, y), lit + 0.17, lit)
        # Quanto a geada desce na tela, em pixels, mais no meio dela que nas pontas, e um fiapo a
        # cada tantas colunas.
        round_ = np.sqrt(np.clip(1 - ((x - middle) / reach) ** 2, 0, 1))
        thread = np.floor((x + slip) / gap)
        aside = np.abs((x + slip) % gap - gap / 2)
        drip = np.clip(2.0 - aside, 0, 1) * (0.6 + 2.6 * np.abs(np.sin(thread * 2.7 + seed)))
        edge = (thick * (0.80 + 0.20 * np.sin(x * 0.55 + seed)) + drip) * round_
        share = (z + deep) * math.sin(sdf.PITCH) / np.maximum(edge, 0.1)
        frost = (y > tall - 8.0) & (share < 1)
        lit = np.where(near < 1.5, lit - 0.08, lit)
        lit = np.where(near < 0.62, 0.62 + (y - tall) * 0.012, np.where(frost, 1.0 - 0.55 * share**3, lit))
        return {"ice": near < 0.62, "frost": frost & (near >= 0.62)}, lit.astype(np.float32)

    return Material(ice.ramp, shift=ice.shift, gloss=ice.gloss, paint=paint, contrast=ice.contrast)


def barrier(kind, w, h, cell, foot):
    """Barreira de w por h casas: blocos grandes e arredondados, cada um de um tamanho e
    virado para um lado. Fileira certa de blocos iguais parece muro de tijolo, e alto
    plano parece um lugar em que dá para subir. Os três tipos têm o mesmo arranjo, e o
    eterno, quase preto, tem trincas e geada."""
    ramp, tone, gloss = KINDS[kind]
    rows, seed = PILES[w, h]
    rng, own = np.random.default_rng(seed), np.random.default_rng((seed, w, h))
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
            tint = tone + rng.uniform(-0.05, 0.05)
            ice = _old(half, ramp, tint, own) if kind == "eternal" else cube(half, ramp, tint, gloss, 0.8)
            m.box(at, half, ice, rot=rng.uniform((-6, -12, -6), (6, 12, 6)), round=5.0)
            left += size
    return sdf.render(m, cell, foot)
