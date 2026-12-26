"""O canto de dentro de uma sala e os pincéis das peças que se juntam nele (corners.py e
heaps.py).

As quatro paredes se abrem para fora, como numa caixa vista de cima, então o canto é uma
diagonal, do pé, no chão, à quina do alto. Cada peça nasce em coordenadas do canto: u cresce
para dentro da sala ao longo da parede do norte ou do sul, v ao longo da do lado, e as duas são
negativas em cima das paredes. A luz vem sempre do alto e da esquerda, então cada lado tem o
seu desenho, sem espelhar.
"""

import math

import numpy as np

from . import fx, palette
from .ground import Rng

# O quadro, o pé do canto dentro dele, a altura das paredes, que é também a largura da do lado,
# e a largura dela quando é estreita.
SIZE, FOOT = 108, 54
HIGH, NARROW = 40, 24


class Nook:
    """Um canto: de que lado ele fica, a largura da parede do lado, se há uma coluna
    encostada nele e as coordenadas de cada ponto do quadro."""

    def __init__(self, side, wide, pier=False):
        self.wide, self.pier = wide, pier
        self.sx = 1 if side[1] == "w" else -1
        self.sy = 1 if side[0] == "n" else -1
        x, y = fx.grid(SIZE, SIZE)
        self.x, self.y = x - FOOT, y - FOOT
        self.u, self.v = self.sx * self.x, self.sy * self.y
        self.floor = (self.u > 0) & (self.v > 0)
        self.seed = ("nw", "ne", "sw", "se").index(side) * 7 + (wide < HIGH) * 3

    def at(self, u, v):
        """O ponto do quadro em que fica um ponto do canto."""
        x = FOOT + u if self.sx > 0 else FOOT - 1 - u
        y = FOOT + v if self.sy > 0 else FOOT - 1 - v
        return x, y

    def path(self, *points):
        """Pontos do canto, na conta do quadro."""
        return np.array([self.at(*point) for point in points], float)


# ------------------------------------------------------------------ tinta


def blank():
    return fx.blank(SIZE, SIZE)


def grain(scale, seed):
    """Ruído suave do tamanho do quadro, em volta de zero."""
    return fx.noise(SIZE, SIZE, scale, seed)


def put(image, x, y, color, alpha=255):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < SIZE and 0 <= y < SIZE:
        image[y, x] = (*palette.rgb(color), alpha)


def inks(*names):
    """As cores de cada "rampa tom tom...", na ordem, para os desenhos em texto."""
    return [palette.RAMPS[name.split()[0]][int(tone)] for name in names for tone in name.split()[1:]]


def stamp(image, rows, x, y, colors, flip=False, upside=False):
    """Carimba um desenho em texto com o meio em (x, y). Cada número é uma das cores."""
    x, y = int(round(x)) - len(rows[0]) // 2, int(round(y)) - len(rows) // 2
    for j, row in enumerate(rows[::-1] if upside else rows):
        for i, letter in enumerate(row[::-1] if flip else row):
            if letter != ".":
                put(image, x + i, y + j, colors[int(letter)])


def tinted(image, mask, ramp, index, alpha=255):
    """Pinta a máscara com os tons dados de uma rampa."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    index = np.clip(np.broadcast_to(index, mask.shape), 0, len(colors) - 1).astype(int)
    image[mask, :3] = colors[index[mask]]
    image[mask, 3] = alpha
    return image


def cast(image, mask, alpha=90, steps=((2, 3),), color=palette.INK):
    """Põe a sombra de mask por cima do que já está pintado. steps diz quanto ela anda para
    a direita e para baixo."""
    fall = blank()
    for across, down in steps:
        fall[np.roll(mask, (down, across), (0, 1))] = (*palette.rgb(color), alpha)
    image[:] = fx.over(image, fall)


# ----------------------------------------------------------------- curvas


def curve(start, middle, end, count=24):
    """Curva que sai de start na direção de middle e chega a end."""
    t = np.linspace(0, 1, count)[:, None]
    a, b, c = (np.array(p, float) for p in (start, middle, end))
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t**2 * c


def wander(points, rng, sway, count=26):
    """Uma curva que passa pelos pontos dados e treme um pouco no caminho."""
    points = np.array(points, float)
    knots = np.linspace(0, 1, len(points))
    t = np.linspace(0, 1, count)
    out = np.stack([np.interp(t, knots, points[:, k]) for k in (0, 1)], 1)
    for k in (0, 1):
        wave = np.convolve(np.pad(rng.uniform(-1, 1, count), 3, "edge"), np.ones(5) / 5, "same")[3:-3]
        out[1:-1, k] += wave[1:-1] * sway
    # Amacia as quinas entre os pontos.
    for _ in range(2):
        out[1:-1] = (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
    return out


def stroke(points):
    """Os pontos de um fio de um pixel por uma curva, sem o canto da escada."""
    path = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            spot = (int(round(x0 + (x1 - x0) * i / steps)), int(round(y0 + (y1 - y0) * i / steps)))
            if path and spot == path[-1]:
                continue
            if len(path) > 1 and max(abs(spot[0] - path[-2][0]), abs(spot[1] - path[-2][1])) == 1:
                path.pop()
            path.append(spot)
    return path


def lengths(line):
    """Quanto se andou da curva em cada ponto dela."""
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])


def walk(line, gap, start=0.0):
    """Anda pela curva de gap em gap: a parte do caminho, de 0 a 1, o ponto e a direção dela
    ali."""
    steps = lengths(line)
    for away in np.arange(start, steps[-1], gap):
        i = min(len(line) - 2, int(np.searchsorted(steps, away)))
        ahead = line[i + 1] - line[i]
        yield away / steps[-1], line[i], ahead / max(1e-6, np.hypot(*ahead))


# ------------------------------------------------------------------ formas


def tube(image, line, radii, ramp, low=0.8, high=4.8, rim=0, bark=0.0, seed=1, shade=70):
    """Uma raiz, uma corda ou um pingente: a curva, com a grossura ao longo dela. A luz faz a
    volta no roliço, rim é o tom do contorno, e bark risca a casca."""
    line = np.array(line, float)
    steps = lengths(line)
    along = np.arange(0, steps[-1], 0.5)
    xs, ys = (np.interp(along, steps, line[:, k]) for k in (0, 1))
    rs = np.interp(along / steps[-1], np.linspace(0, 1, len(radii)), radii)
    top, tone = np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE))
    gx, gy = fx.grid(SIZE, SIZE)
    streaks = Rng(seed).uniform(-1, 1, (len(along) // 5 + 3, 7))
    for i, (x, y, r) in enumerate(zip(xs, ys, rs)):
        x0, x1, y0, y1 = int(x - r - 1), int(x + r + 2), int(y - r - 1), int(y + r + 2)
        if x0 < 0 or y0 < 0 or x1 > SIZE or y1 > SIZE:
            continue
        spot = np.s_[y0:y1, x0:x1]
        dx, dy = (gx[spot] - x) / r, (gy[spot] - y) / r
        far = dx * dx + dy * dy
        up = np.sqrt(np.clip(1 - far, 0, 1))
        light = np.clip(-0.50 * dx - 0.66 * dy + 0.56 * up, -0.2, 1)
        if bark:
            before, after = max(0, i - 1), min(i + 1, len(xs) - 1)
            turn = math.atan2(ys[after] - ys[before], xs[after] - xs[before])
            across = np.clip((dy * math.cos(turn) - dx * math.sin(turn)) * 3 + 3, 0, 6).astype(int)
            light = light + streaks[i // 5, across] * bark
        fresh = (far < 1) & (up * r >= top[spot])
        top[spot] = np.where(fresh, np.maximum(up * r, 0.01), top[spot])
        tone[spot] = np.where(fresh, light, tone[spot])
    mask = top > 0
    cast(image, mask, shade, ((1, 2), (0, 3)))
    body = tinted(blank(), mask, ramp, np.floor(low + (high - low) * np.clip(tone, 0, 1)))
    image[:] = fx.over(image, fx.outline(body, palette.RAMPS[ramp][rim]))


def leaf(image, x, y, turn, long, wide, colors, curl=0.0, shade=palette.INK):
    """Uma folha: a nervura, um lado aceso e o outro na sombra, o cabo e a sombra embaixo.
    colors traz a nervura, a sombra, a luz e a beira acesa. curl entorta a nervura, como em
    folha que secou enrolada."""
    gx, gy = fx.grid(SIZE, SIZE)
    # A folha deitada encolhe na altura.
    dx, dy = gx - x, (gy - y) / 0.80
    along = (dx * math.cos(turn) + dy * math.sin(turn)) / long + 0.5
    bulge = np.clip(np.sin(np.clip(along, 0, 1) * math.pi), 0, 1)
    across = -dx * math.sin(turn) + dy * math.cos(turn) - curl * bulge * wide
    reach = wide * 0.5 * bulge**0.75 * (1.18 - 0.5 * np.clip(along, 0, 1))
    body = (along > 0) & (along < 1) & (np.abs(across) < reach)
    stem = (along <= 0.04) & (along > -0.24) & (np.abs(across) < 0.55)
    # O lado da luz é o que olha para o alto e para a esquerda.
    bright = across * np.sign(0.50 * math.sin(turn) - 0.66 * math.cos(turn)) > 0.4
    tone = np.where(bright, np.where(np.abs(across) > reach - 1.0, 3, 2), 1)
    tone = np.where((np.abs(across) <= 0.5) & (tone < 3) | stem, 0, tone)
    whole = body | stem
    cast(image, whole, 96, ((1, 1), (0, 2)), shade)
    image[whole, :3] = np.array([palette.rgb(color) for color in colors], np.uint8)[tone[whole]]
    image[whole, 3] = 255


def mound(nook, thick, reach, seed, climb=5.0, belly=1.0, rough=0.08, merge=5.0):
    """Um monte macio encostado nas duas paredes: a ponta sobe climb pela dobra, os lados se
    deitam ao longo das paredes até reach, um deles mais comprido, e a barriga se abre para a
    sala. A volta dele é cheia: com os lados finos e o meio fundo, ele parecia um bicho de três
    pernas. Devolve a máscara e a luz de 0 a 1."""
    rng = Rng(seed * 13 + nook.seed)
    far = np.array((1.0, 0.76) if rng.rand() < 0.5 else (0.76, 1.0)) * reach
    lean = nook.wide / HIGH
    balls = [(-climb * lean * t, -climb * t, thick * (0.92 - 0.42 * t)) for t in (0.0, 0.35, 0.7, 1.0)]
    # As encostas, da ponta ao meio de cada parede.
    for t in (0.25, 0.5, 0.75):
        r, back = thick * (0.56 - 0.16 * t), -climb * (1 - t)
        balls += [(back * lean + far[0] * 0.62 * t, back, r), (back * lean, back + far[1] * 0.62 * t, r)]
    for turn in np.linspace(0, math.pi / 2, 7):
        way = np.array([math.cos(turn), math.sin(turn)])
        # No meio da volta o monte para antes: ele se deita nas paredes.
        long = float((far * way) @ way) * (1 - (0.42 - 0.24 * belly) * math.sin(2 * turn))
        for t in np.linspace(0.08, 1, 6):
            r = thick * (0.30 + 0.62 * (1 - t) ** 0.85) * rng.uniform(0.92, 1.08)
            u, v = way * (long - r) * t
            # Cada gomo assenta no chão e só encosta o ombro na parede.
            balls.append((max(u, r * 0.45), max(v, r * 0.45), r))
    spots = [(*nook.at(u, v), r) for u, v, r in balls]
    return fx.cloud(SIZE, SIZE, spots, seed + nook.seed, rough, merge=merge)[:2]


def resting(image, mask, ramp, steps=((3, 60), (2, 90), (1, 120))):
    """A sombra curta que um monte põe no chão, no tom mais escuro da rampa."""
    for step, alpha in steps:
        tinted(image, np.roll(mask, step, 0) & ~mask, ramp, 0, alpha)


def crumbs(nook, rng, count, near, far):
    """Lugares de migalhas soltas em volta de um monte, cada um com um sorteio de 0 a 1."""
    for _ in range(count):
        along, off = rng.uniform(near, far), rng.uniform(2, 16)
        x, y = nook.at(*((along, off) if rng.rand() < 0.5 else (off, along)))
        yield int(x), int(y), rng.rand()
