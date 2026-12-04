"""Peças de desenho comuns aos cenários das dungeons, no acabamento de
2026-12-04 (pixel art de RPG de GBA, como o mundo de chegada): pedra manchada
em tons vizinhos, tijolos com tom próprio, luz e junta, pontilhado de sombra.

Tudo aqui se repete de 32 em 32 pixels, para os tiles emendarem sem costura.
Os sorteios são fixos (canvas.noise), então o desenho é sempre o mesmo.
"""

from canvas import Canvas, noise

T = 32


def lattice(ix, iy, salt):
    return noise(ix, iy, salt) / 99.0


def smooth(t):
    return t * t * (3 - 2 * t)


def vnoise(x, y, salt, cell=8, period=T):
    """Ruído suave de 0 a 1 que se repete a cada `period` pixels."""
    n = period // cell
    fx, fy = (x % period) / cell, (y % period) / cell
    ix, iy = int(fx), int(fy)
    tx, ty = smooth(fx - ix), smooth(fy - iy)
    a = lattice(ix % n, iy % n, salt)
    b = lattice((ix + 1) % n, iy % n, salt)
    c = lattice(ix % n, (iy + 1) % n, salt)
    d = lattice((ix + 1) % n, (iy + 1) % n, salt)
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def mottle(c, x0, y0, w, h, dark, base, light, salt, cell=8, lo=0.36, hi=0.66, period=T):
    """Enche a área com manchas largas de três tons vizinhos."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            v = vnoise(x, y, salt, cell, period)
            c.px(x, y, dark if v < lo else light if v > hi else base)


def speckle(c, x0, y0, w, h, color, salt, percent=2, only=None):
    """Grãos soltos de 1 pixel. Com `only`, só sobre pixels dessa cor."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if noise(x % T, y % T, salt) < percent and (only is None or c.get(x, y) == only):
                c.px(x, y, color)


def dither(c, x0, y0, w, h, color, phase=0):
    """Xadrez de 1 pixel: meia sombra."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if (x + y + phase) % 2 == 0:
                c.px(x, y, color)


def bricks(c, x0, y0, w, h, course, length, tones, salt, stagger=None):
    """Fiadas de tijolo. `tones` tem base, alt (tijolo de outro tom), light
    (luz no alto do tijolo), joint (junta) e, se houver, dark (pé do tijolo).
    As juntas verticais desencontram de fiada em fiada. Cada tijolo sorteia
    o tom e o tamanho da luz, e o sorteio se repete a cada 32 pixels."""
    stagger = length // 2 if stagger is None else stagger
    row = 0
    y = y0
    while y < y0 + h:
        end = min(y + course, y0 + h)
        offset = (row * stagger) % length
        x = x0 - length + offset if offset else x0
        while x < x0 + w:
            key = (x - x0) % T
            roll = noise(key, row, salt)
            body = tones["alt"] if roll < 38 else tones["base"]
            for yy in range(y, end):
                for xx in range(max(x, x0), min(x + length, x0 + w)):
                    c.px(xx, yy, body)
            # Luz no alto, mais curta em alguns tijolos.
            shine = length - 2 - (noise(key, row, salt + 1) % 4)
            for xx in range(x + 1, x + 1 + shine):
                if x0 <= xx < x0 + w:
                    c.px(xx, y, tones["light"])
            if "dark" in tones and end - y >= 4:
                for xx in range(x + 1, x + length - 1):
                    if x0 <= xx < x0 + w and noise(xx % T, row, salt + 2) < 55:
                        c.px(xx, end - 2, tones["dark"])
            # Junta à direita e embaixo.
            for yy in range(y, end):
                if x0 <= x + length - 1 < x0 + w:
                    c.px(x + length - 1, yy, tones["joint"])
            x += length
        for xx in range(x0, x0 + w):
            c.px(xx, end - 1, tones["joint"])
        y += course
        row += 1


def transpose(c):
    """Troca x por y: a face de frente vira a face lateral."""
    other = Canvas(c.h, c.w)
    for y in range(c.h):
        for x in range(c.w):
            other.p[x][y] = c.p[y][x]
    return other


def crack(c, points, color, light=None):
    """Rachadura em ziguezague. Com `light`, um fio de luz à direita dela."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if light:
            c.line(x0 + 1, y0, x1 + 1, y1, light)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        c.line(x0, y0, x1, y1, color)
