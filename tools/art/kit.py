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
    """Fiadas de tijolo com volume. `tones` tem base, alt (tijolo de outro
    tom), light (luz no alto e à esquerda do tijolo), joint (junta) e, se
    houver, shade (sombra no pé e à direita do tijolo). As juntas verticais
    desencontram de fiada em fiada. Cada tijolo sorteia o tom e um defeito
    (lasca ou luz mais curta), e o sorteio se repete a cada 32 pixels."""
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

            def put(xx, yy, color):
                if x0 <= xx < x0 + w and y0 <= yy < y0 + h:
                    c.px(xx, yy, color)

            for yy in range(y, end - 1):
                for xx in range(x, x + length - 1):
                    put(xx, yy, body)
            last_x, last_y = x + length - 2, end - 2
            if "shade" in tones and end - y >= 5:
                shade = tones["shade"] if body == tones["base"] else tones["joint"]
                for xx in range(x + 1, last_x + 1):
                    put(xx, last_y, shade)
                for yy in range(y + 1, last_y + 1):
                    put(last_x, yy, shade)
            # Luz no alto, mais curta em alguns tijolos, e à esquerda.
            shine = length - 2 - (noise(key, row, salt + 1) % 5)
            for xx in range(x, x + shine):
                put(xx, y, tones["light"])
            for yy in range(y, last_y):
                put(x, yy, tones["light"])
            # Lasca: um canto roído em um tijolo a cada tantos.
            if noise(key, row, salt + 2) < 22 and end - y >= 5:
                put(last_x, y, tones["joint"])
                put(last_x - 1, y, tones["joint"])
                put(last_x, y + 1, tones["joint"])
            # Junta à direita e embaixo.
            for yy in range(y, end):
                put(x + length - 1, yy, tones["joint"])
            x += length
        for xx in range(x0, x0 + w):
            c.px(xx, end - 1, tones["joint"])
        y += course
        row += 1


def pillow(c, x, y, w, h, light, dark):
    """Volume de almofada numa laje: meia luz por dentro da quina de cima e
    da esquerda e meia sombra por dentro da de baixo e da direita."""
    for i in range(x + 1, x + w - 2):
        if (i + y) % 2 == 0:
            c.px(i, y + 1, light)
        if (i + y + h) % 2 == 0:
            c.px(i, y + h - 3, dark)
    for j in range(y + 1, y + h - 2):
        if (j + x) % 2 == 0:
            c.px(x + 1, j, light)
        if (j + x + w) % 2 == 0:
            c.px(x + w - 3, j, dark)
    c.rect(x + 1, y + h - 2, w - 2, 1, dark)
    c.rect(x + w - 2, y + 1, 1, h - 2, dark)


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


def plank(c, y, h, tones, seam, salt, grain=3):
    """Tábua deitada de uma borda à outra do tile, no acabamento de GBA: quina
    de luz em cima, meia luz por dentro dela, sombra e junta embaixo, a emenda
    de topo na coluna `seam` com um prego de cada lado e veios sorteados.
    `tones` é a rampa do chão: sombra, base, luz, junta e brilho da quina."""
    dark, base, light, joint, shine = tones
    c.rect(0, y, T, h, base)
    c.rect(0, y, T, 1, shine)
    dither(c, 0, y + 1, T, 1, light, y)
    c.rect(0, y + h - 2, T, 1, dark)
    c.rect(0, y + h - 1, T, 1, joint)
    # Veios: riscos de sombra e de luz, de comprimentos diferentes.
    for i in range(grain):
        x = noise(i, y, salt) * T // 100
        n = 4 + noise(i, y, salt + 1) % 7
        yy = y + 2 + noise(i, y, salt + 2) % max(1, h - 5)
        tone = dark if i % 3 != 2 else light
        for k in range(n):
            c.px((x + k) % T, yy, tone)
        # A ponta do veio desce um pixel, para não ser uma régua.
        c.px((x + n) % T, yy + 1 if yy + 1 < y + h - 2 else yy, tone)
    # Emenda de topo: sombra de um lado, junta e a quina de luz do outro.
    c.rect(seam % T, y, 1, h, joint)
    c.rect((seam - 1) % T, y + 1, 1, h - 2, dark)
    c.rect((seam + 1) % T, y, 1, h - 2, shine)
    for x in (seam - 4, seam + 3):
        c.px(x % T, y + h // 2 - 1, joint)
        c.px((x + 1) % T, y + h // 2 - 1, dark)
        c.px(x % T, y + h // 2, shine)


def knot(c, x, y, tones):
    """Nó da madeira: um olho fundo com o veio dando a volta."""
    dark, _base, light, joint, _shine = tones
    c.rect(x, y, 3, 2, dark)
    c.px(x + 1, y, joint)
    c.px(x - 1, y, dark)
    c.px(x + 3, y + 1, dark)
    c.px(x + 1, y + 2, light)
    c.px(x + 2, y + 2, light)
