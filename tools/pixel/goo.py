"""A gosma que o lobo joga, depois que cai: a coroa do respingo, a poça que borbulha e a que
seca.

A poça é um campo, a distância de cada ponto até a beira dela, e toda ela se desenha em
função dos ticks desde o estouro. Bolha, furo e beirada mexem no campo, e a luz sai dele. É
por isso que um furo da secagem tem a mesma borda grossa da poça inteira.
"""

import functools
import math

import numpy as np
from scipy import ndimage

from . import fx, palette
from .sdf import Material, Model, render

RAMP = "magenta"
SIDE = 144
SEED = 12
# Em ticks desde o estouro: quando a poça acaba de se abrir, quando começa a secar e quando
# some.
OPEN, DRIES, GONE = 16, 46, 106
# A borda abaulada, molhada e seca, e entre que tons ela vai da sombra à luz.
DEPTH, THIN = 8.0, 5.0
WET, DRY = (0.14, 0.66), (0.02, 0.48)
# Bolhas: lugar, raio cheio e tick em que nascem. Vivem 27 ticks e estouram no 21º. Onde as
# últimas estouram, a poça que seca abre um furo. Eles ficam numa diagonal: dois furos na
# mesma altura viravam os olhos de uma máscara.
BUBBLES = (
    (76, 92, 6.0, 5), (52, 56, 5.0, 10), (94, 58, 4.4, 16), (42, 88, 3.8, 20), (102, 92, 4.2, 23),
    (58, 50, 6.0, 27), (78, 80, 4.2, 31), (96, 104, 5.0, 34), (42, 92, 4.4, 37), (106, 62, 4.6, 40),
)
POPS = 21
HOLES = tuple(b for b in BUBBLES if b[3] + POPS >= DRIES)
# Gotas em que a poça seca acaba, na ordem em que somem.
BEADS = ((116, 76, 4.6), (62, 26, 4.4), (27, 74, 4.0), (112, 109, 5.0), (110, 36, 6.0), (33, 34, 5.6), (96, 84, 4.8), (28, 110, 6.0), (59, 87, 5.2), (78, 62, 6.4))


def shape(grow, sway=0.0, beat=0.0):
    """Poça que toma as três por três casas do estouro: um miolo e oito braços, os dos
    cantos mais longos. sway é quanto cada braço balança, cada um na sua vez."""
    c = SIDE / 2
    balls = [(c, c, 42 * grow)]
    for i, (a, b, d, _e) in enumerate(fx.scatter(8, 31)):
        angle = (i + (a - 0.5) * 0.4) / 8 * math.tau
        far, thick = (50 + 7 * b, 15 + 5 * d) if i % 2 else (43 + 7 * b, 14 + 5 * d)
        push = sway * math.sin(beat * math.tau + i * 2.3)
        balls.append((c + math.cos(angle) * (far * grow + push), c + math.sin(angle) * (far * grow + push), thick * grow - push * 0.4))
    return balls


def drops(grow):
    """Gotas soltas em volta da poça."""
    for i, (a, b, d, _e) in enumerate(fx.scatter(6, 47)):
        angle = (i + a * 0.8) / 6 * math.tau
        yield SIDE / 2 + math.cos(angle) * 66 * grow, SIDE / 2 + math.sin(angle) * 66 * grow, (3.4 + 3.0 * d) * grow


def edge(balls):
    return fx.pool_edge(SIDE, SIDE, balls, SEED, 0.04)


@functools.cache
def _grain(scale, seed):
    return fx.noise(SIDE, SIDE, scale, seed)


def _dried(field, tick):
    """O campo da poça que seca: a beira recua torta, os furos crescem, e entre eles sobram
    fios, e dos fios, gotas."""
    u = (tick - DRIES) / (GONE - DRIES)
    x, y = fx.grid(SIDE, SIDE)
    torn = 0.6 * _grain(30.0, 41) + 0.4 * _grain(13.0, 7)
    field = field - 40.0 * u**1.5 * (1 + 0.75 * torn)
    for i, (hx, hy, r, born) in enumerate(HOLES):
        late = tick - born - POPS
        if late < 0:
            continue
        dx, dy = x - hx, y - hy
        turn = np.arctan2(dy, dx)
        wide = 1 + 0.13 * np.sin(2 * turn + i * 1.7) + 0.08 * np.sin(3 * turn + i)
        field = np.minimum(field, np.hypot(dx, dy) - (r * 0.55 + 0.36 * late) * wide)
    # O que resta se junta em gotas, que somem uma de cada vez.
    for i, (bx, by, r) in enumerate(BEADS):
        whole = np.interp(u, (0.30, 0.52, 0.62 + 0.035 * i, 0.74 + 0.035 * i), (0.0, r, r * 0.9, 0.0))
        if whole > 0.8:
            field = _joined(field, whole - np.hypot(x - bx, (y - by) * 1.12), 5.0)
    return ndimage.gaussian_filter(field, 0.8 + 2.4 * u)


def _joined(a, b, soft):
    """A união de dois campos, com um pescoço onde eles se encostam."""
    h = np.clip(soft - np.abs(a - b), 0, None) / soft
    return np.maximum(a, b) + h * h * soft * 0.25


def pool(tick, turned=False):
    """A poça tantos ticks depois do estouro. turned é a mesma, de cabeça para baixo, com a
    luz no lugar."""
    grow = min(1.0, 0.42 + 0.75 * tick / (OPEN - 2))
    calm = max(0.0, 1 - max(0, tick - 10) / 30)
    field = edge(shape(grow, 1.8 * calm if grow == 1 else 0.0, tick / 18) + list(drops(grow)))
    dry = np.clip((tick - DRIES) / (GONE - DRIES), 0, 1)
    whole = field
    if tick >= DRIES:
        field = _dried(field, tick)
    spots = _grain(12.6, SEED + 2)
    bumps = _grain(16.8, SEED + 1)
    if turned:
        field, whole, bumps = field[::-1, ::-1], whole[::-1, ::-1], bumps[::-1, ::-1]
    return _paint(field, whole, bumps, np.roll(spots, round(1.2 * math.sin(tick / 15 * math.tau) - 1.2), 1), dry, tick, turned)


def _paint(field, whole, bumps, spots, dry, tick, turned):
    mask = field > 0
    depth = DEPTH + (THIN - DEPTH) * dry
    dome = depth * (1 - (1 - np.clip(field / depth, 0, 1)) ** 2) + bumps * 0.8 * (1 - dry)
    gy, gx = np.gradient(dome)
    light = np.clip((0.50 * gx + 0.62 * gy + 0.56) / np.sqrt(gx * gx + gy * gy + 1.0), 0, 1)
    # Seca da beira para o meio: o miolo é o último a escurecer.
    wet = whole > 120.0 * dry + 5.0 * bumps if dry > 0 else mask
    tone = np.where(wet, WET[0] + (WET[1] - WET[0]) * light, DRY[0] + (DRY[1] - DRY[0]) * light)
    out = fx.paint(mask, tone, RAMP)
    colors = palette.ramp(RAMP)
    out[mask & (field < 1.5), :3] = colors[0]
    shine = mask & (field > depth * 0.55) & (field < depth * 1.1) & (light > 0.62) & (spots > 0.12 + 7.0 * dry)
    out[_solid(shine), :3] = colors[4]
    for x, y, r, born in BUBBLES:
        _bubble(out, field, *((SIDE - x, SIDE - y) if turned else (x, y)), r, tick - born, dry)
    return out


def _solid(shine, small=9):
    """O brilho sem os riscos de um pixel e sem os pontos soltos."""
    spots, _count = ndimage.label(ndimage.binary_opening(shine, np.ones((2, 2))))
    sizes = np.bincount(spots.ravel())
    sizes[0] = 0
    return sizes[spots] >= small


def _bubble(out, field, x, y, r, age, dry):
    """Uma bolha incha, estoura num anel, que se abre e se parte."""
    if not 0 <= age < POPS + 6:
        return
    colors = palette.ramp(RAMP)
    gx, gy = fx.grid(SIDE, SIDE)
    dx, dy = gx - x, gy - y
    d = np.hypot(dx, dy)
    if age < POPS:
        r = max(2.0, r * (age / POPS) ** 0.7)
        body = (d < r) & (field > 0)
        out[body, :3] = colors[1]
        out[body & (d < r - 1.2), :3] = colors[3]
        out[(np.hypot(dx + r * 0.3, dy + r * 0.35) < max(1.0, r * 0.34)) & body, :3] = colors[5]
        return
    popped = age >= POPS + 3
    ring = r + (2.4 if popped else 0.8)
    here = field > (3.5 if popped else 1.5)
    if not popped:
        # A cratera: sombra do lado da luz, e a beira de baixo acesa.
        out[here & (d <= ring - 1.0) & (dx + dy * 1.3 < 0.25 * r), :3] = colors[1]
    # A onda que sobra só aparece onde pega a luz: em cima, à esquerda, e do lado contrário.
    whole = np.abs(0.6 * dx + 0.8 * dy) > 0.72 * d if popped else True
    out[here & (d < ring) & (d > ring - 1.2) & whole, :3] = colors[3 if popped or dry > 0.1 else 4]


SPLASH = Material(RAMP, gloss=0.55, shift=-0.13)
# O fundo da coroa e a gota que já caiu, na sombra.
SHADED = Material(RAMP, gloss=0.3, shift=-0.27)
# De cima, mais do que os bichos: a coroa tem de mostrar a boca.
TILT = math.radians(44.0)
SPLASH_SIZE, SPLASH_FOOT = (144, 168), (72, 96)
# As pontas da coroa, cada uma de um jeito, para ela não parecer a de um rei: o ângulo, em
# voltas, e quanto cada uma vai longe, engorda, sobe e pende para o lado.
SPIKES = (
    (0.03, 0.8, 0.8, 0.20, 0.03), (0.17, 0.3, 0.1, 0.62, -0.02), (0.23, 0.9, 0.5, 0.05, 0.02), (0.39, 0.5, 0.9, 0.42, 0.03),
    (0.51, 0.9, 0.3, 0.25, -0.03), (0.60, 0.6, 1.0, 0.95, 0.02), (0.68, 0.1, 0.0, 0.40, 0.03), (0.81, 0.8, 0.6, 1.00, 0.04),
    (0.90, 0.4, 0.2, 0.30, -0.02),
)


def _around(turn, far, high):
    return np.array([math.cos(turn * math.tau) * far, high, math.sin(turn * math.tau) * far])


def _flight(v, turn, far, up, side):
    """Onde está a gota de uma ponta: v é 0 quando ela se solta e 1 quando cai."""
    return _around(turn + side * (1 + v), 50 + 11 * far + 9 * v, (31 + 40 * up) * (1 + 0.55 * v - 1.55 * v * v))


def _wall(m, base, rim, high, thick, lip, count):
    """A parede da coroa, que se abre da base para a beira, de beira torta."""
    for i in range(count):
        turn = i / count
        sway = 1 + 0.06 * math.sin(3 * turn * math.tau + 0.6) + 0.04 * math.sin(5 * turn * math.tau)
        tall = high * (1 + 0.24 * math.sin(4 * turn * math.tau + 1.0))
        m.limb(_around(turn, base * sway, 0), _around(turn, rim * sway, tall), thick, lip, SPLASH, blend=3.5)


def splash(k):
    """O estouro, em oito quadros: a bola se esborracha, abre numa coroa, cada ponta dela
    vira um fio com uma gota, e o fio se parte. A poça se abre no chão, por baixo."""
    m = Model()
    if k == 0:
        m.ball((0, 12, 0), (24, 16, 23), SPLASH)
        for turn, far, fat, up, _side in SPIKES:
            m.ball(_around(turn, 20 + 5 * far, 3 + 3 * up), (9 + 3 * fat, 5 + 3 * up, 9), SPLASH, blend=5)
        m.ball((-6, 23, -2), (13, 9, 12), SPLASH, blend=7)
    elif k == 1:
        m.ball((0, 4, 0), (30, 8, 28), SHADED)
        _wall(m, 25, 33, 14, 9, 6, 26)
        for turn, far, fat, up, side in SPIKES:
            m.limb(_around(turn, 30, 11), _around(turn + side / 2, 35 + 5 * far, 16 + 15 * up), 6.5, 3.6 + 1.6 * fat, SPLASH, blend=5)
    elif k == 2:
        _wall(m, 29, 37, 17, 7.5, 4.8, 40)
        for turn, far, fat, up, side in SPIKES:
            root, tip = _around(turn, 36, 14), _around(turn + side, 42 + 9 * far, 25 + 28 * up)
            m.limb(root, tip, 5.4 + 1.6 * fat, 2.2 + fat, SPLASH, blend=5)
            m.ball(tip, 3.4 + 3.2 * fat, SPLASH, blend=3)
    elif k == 3:
        _wall(m, 36, 43, 8, 5.0, 3.4, 52)
        for turn, far, fat, up, side in SPIKES:
            root, tip = _around(turn, 42, 7), _flight(0.0, turn, far, up, side)
            middle = (root + tip) / 2 + np.array([0, 5.0, 0])
            m.limb(root, middle, 3.4 + 1.6 * fat, 1.6, SPLASH, blend=4)
            m.limb(middle, tip, 1.6, 1.9, SPLASH, blend=1)
            m.ball(tip, 3.4 + 3.6 * fat, SPLASH, blend=2)
    else:
        u = (k - 3) / 4
        for turn, far, fat, up, side in SPIKES:
            r = (3.4 + 3.6 * fat) * (1 - 0.30 * u)
            here, last = (_flight(v, turn, far, up, side) for v in (u, u - 0.22))
            if k == 7:
                m.ball((here[0], 1.2, here[2]), (3.6 + 2 * fat, 1.4, 2.8 + fat), SHADED)
                continue
            m.ball(here, r, SPLASH)
            back = (last - here) / np.linalg.norm(last - here)
            m.limb(here, here + back * r * (3.2 - 1.6 * u), r * 0.8, 0.7, SPLASH, blend=1)
            if k == 4:
                root = _around(turn, 44, 5)
                m.limb(root, root + np.array([0, 4 + 9 * up, 0]), 2.6 + fat, 1.0, SPLASH)
                m.ball(root * 0.45 + here * 0.55, 1.9, SPLASH)
    image = render(m, SPLASH_SIZE, SPLASH_FOOT, pitch=TILT)
    # O contorno é o da poça, e não o dos bichos: os dois são a mesma gosma.
    image[(image[..., :3] == palette.rgb(palette.INK)).all(axis=2), :3] = palette.ramp(RAMP)[0]
    return image
