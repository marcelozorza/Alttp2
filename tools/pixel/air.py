"""O que anda no ar: poeira, neve, pólen, vaga-lumes, brasas, penas, folhas,
borboletas e, na festa da vitória, pássaros e confetes. São desenhos de poucos
pixels, sem contorno, no meio do quadro."""

import math

import numpy as np

from . import fx, palette

SIZE = (96, 72)
CENTER = (48, 36)


def _dots(rows, colors, at=(0, 0), image=None):
    """Desenho em texto: cada letra é um pixel com a cor dela, e o ponto é vazio.
    at desloca o meio do desenho a partir do meio do quadro."""
    image = fx.blank(*SIZE) if image is None else image
    left = CENTER[0] + at[0] - len(rows[0]) // 2
    top = CENTER[1] + at[1] - len(rows) // 2
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter != ".":
                image[top + y, left + x] = (*palette.rgb(colors[letter]), 255)
    return image


def _tones(ramp, *steps):
    return dict(zip("abc", (palette.RAMPS[ramp][step] for step in steps)))


MOTE = (
    ["aa"],
    [".b.", "bba", ".a."],
    [".bb.", "bcbb", "bbba", ".aa."],
    [".cc.", "ccbb", "cbbb", ".bb."],
    [".bb.", "bcbb", "bbba", ".aa."],
    [".b.", "bba", ".a."],
    ["aa"],
)
SPECK = (["a"], ["bb", "ba"], [".c.", "cbb", ".b."], ["bb", "ba"], ["a"])


def mote(ramp, *steps):
    """Grão de poeira que pega a luz e a perde."""
    return [lambda rows=rows: _dots(rows, _tones(ramp, *steps)) for rows in MOTE]


def speck(ramp, *steps):
    return [lambda rows=rows: _dots(rows, _tones(ramp, *steps)) for rows in SPECK]


FLAKES = (
    [".b", "bb"],
    [".bb.", "bbba", "bbaa", ".aa."],
    ["..bb..", ".bbbb.", "bbbbba", "bbbbaa", ".baaa.", "..aa.."],
)


def flake(size):
    """Floco de neve, em três tamanhos."""
    return lambda: _dots(FLAKES[size], _tones("ice", 4, 5))


def _halo(radius, ramp, tones):
    """Luz redonda em dois degraus, em volta do meio do quadro."""
    x, y = fx.grid(*SIZE)
    away = np.hypot(x - CENTER[0], y - CENTER[1])
    return fx.levels(radius - away, ramp, (0, radius * 0.45), tones, (52, 96))


def firefly(count):
    """Vaga-lume: acende, segura e apaga, com um halo em volta."""

    def draw(glow):
        body = [".cc.", "cccc", "cccb", ".bb."] if glow > 0.6 else [".b.", "bcb", ".b."] if glow > 0.3 else ["b"]
        return _dots(body, _tones("green", 3, 5, 6), image=_halo(16 * glow, "green", (4, 5)))

    return [lambda i=i: draw(math.sin(math.pi * (i + 0.5) / count) ** 0.8) for i in range(count)]


BIG, MIDDLE, SMALL = [".bb.", "bbbb", "bbba", ".aa."], [".b.", "bba", ".a."], ["bb"]
EMBERS = ((SMALL, 4, 5), (BIG, 4, 5), (BIG, 3, 4), (MIDDLE, 3, 4), (MIDDLE, 2, 3), (MIDDLE, 2, 2), (SMALL, 1, 2), (SMALL, 1, 1))


def ember():
    """Brasa que sobe e esfria, do amarelo ao vermelho escuro."""

    def draw(rows, a, b, heat):
        return _dots(rows, _tones("fire", a, b), image=_halo(12 * heat, "fire", (2, 3)))

    return [lambda i=i, step=step: draw(*step, max(0.0, 1 - i / 5)) for i, step in enumerate(EMBERS)]


FUR = (
    [".aab.", "a...b"],
    [".bb.", "a..b", "a..."],
    ["bb...", "..aa.", "....a"],
    ["a...", "a..b", ".bb."],
)


def fur():
    """Tufo de pelo que cai girando."""
    return [lambda rows=rows: _dots(rows, _tones("tan", 3, 4)) for rows in FUR]


def _blade(angle, long, wide, ramp, dark, light, spine):
    """Uma pena ou folha vista de lado, girada em torno do meio."""
    x, y = fx.grid(*SIZE)
    x, y = x - CENTER[0], y - CENTER[1]
    turn = math.radians(angle)
    u = (x * math.cos(turn) + y * math.sin(turn)) / long
    v = -x * math.sin(turn) + y * math.cos(turn)
    half = wide * np.sqrt(np.clip(1 - u * u, 0, 1)) * (1 - 0.35 * u)
    image = fx.blank(*SIZE)
    colors = palette.ramp(ramp)
    inside = (np.abs(u) < 1) & (np.abs(v) < half)
    image[inside] = (*colors[light], 255)
    image[inside & (v > half * 0.25)] = (*colors[dark], 255)
    image[(np.abs(v) < 0.55) & (np.abs(u + 0.12) < 1.0)] = (*colors[spine], 255)
    return image


def feather(count):
    """Pena que balança de um lado para o outro enquanto cai."""
    return [lambda i=i: _blade(38 * math.sin(i / count * math.tau), 5.2, 2.2, "fur", 3, 5, 2) for i in range(count)]


def leaf(count, ramp, dark, light):
    """Folha que roda enquanto cai, mais fina quando fica de perfil."""

    def draw(t):
        return _blade(360 * t, 5.6, 1.0 + 2.0 * abs(math.cos(t * math.tau)), ramp, dark, light, dark)

    return [lambda i=i: draw(i / count) for i in range(count)]


SEEDS = (
    [".c.c.c.", "c.ccc.c", ".ccccc.", "...b...", "...b...", "...a..."],
    ["..c.c.c", ".c.ccc.", "..cccc.", "...b...", "..b....", "..a...."],
    ["c.c.c..", ".ccc.c.", ".cccc..", "...b...", "....b..", "....a.."],
)


def seed():
    """Semente de dente-de-leão, que pende para um lado e para o outro."""
    return [lambda rows=SEEDS[i]: _dots(rows, _tones("bone", 2, 3, 5)) for i in (0, 1, 0, 2)]


WINGS = (
    [
        ".kkk...kkk.",
        "kbbbk.kbbbk",
        "kbcbbkbbcbk",
        "kbbbbkbbbbk",
        ".kbbbkbbbk.",
        "..kaakaak..",
        ".kaabkbaak.",
        ".kaak.kaak.",
        "..kk...kk..",
    ],
    [
        "...kk.kk...",
        "..kbbkbbk..",
        "..kbckcbk..",
        "..kbbkbbk..",
        "...kbkbk...",
        "...kakak...",
        "..kabkbak..",
        "..kak.kak..",
        "...k...k...",
    ],
    [
        "....k.k....",
        "...kbkbk...",
        "...kbkbk...",
        "...kckck...",
        "...kbkbk...",
        "....kak....",
        "...kakak...",
        "...kakak...",
        "....k.k....",
    ],
)
# Altura do voo, em pixels de arte: a sombra fica essa distância abaixo.
FLIGHT = 21


def butterfly(ramp, *steps):
    """Borboleta vista de cima, com a sombra dela no chão: asas abertas, a meio
    caminho e fechadas."""
    colors = dict(_tones(ramp, *steps), k=palette.INK)

    def draw(rows, half):
        image = _dots(rows, colors)
        shadow = image[CENTER[1] + FLIGHT : CENTER[1] + FLIGHT + 2, CENTER[0] - half : CENTER[0] + half + 1]
        shadow[:] = (*palette.rgb(palette.INK), 70)
        return image

    return [lambda i=i: draw(WINGS[i], (4, 3, 2)[i]) for i in (0, 0, 1, 2, 1)]


def breeze(count):
    """Fio de vento: corre para a direita, dá uma volta e se desfaz."""
    path = [(-46 + 60 * u, 7 + 1.6 * math.sin(u * 5)) for u in np.linspace(0, 1, 90)]
    for u in np.linspace(0, 1, 60):
        radius = 7 - 3.4 * u
        turn = math.radians(90 - 330 * u)
        path.append((15 + radius * math.cos(turn), 0.5 + radius * math.sin(turn)))

    def draw(t):
        image = fx.blank(*SIZE)
        head = t * 1.42
        for i, (px, py) in enumerate(path):
            along = i / len(path)
            behind = (head - along) / 0.42
            if 0 <= behind < 1:
                tone = 7 if behind < 0.45 else 6 if behind < 0.75 else 5
                image[int(CENTER[1] + py), int(CENTER[0] + px)] = (*palette.ramp("sky")[tone], 255)
        return image

    return [lambda i=i: draw((i + 1) / (count + 1)) for i in range(count)]


def grit(count):
    """Terra que escorre do teto: grãos que aceleram e o pó onde batem."""
    grains = fx.scatter(7, 41)
    colors = palette.ramp("mine_floor")

    def draw(t):
        image = fx.blank(*SIZE)
        for i, (a, b, c, _d) in enumerate(grains):
            fall = (t - 0.34 * a) / 0.46
            x = int(CENTER[0] + (b - 0.5) * 5)
            if 0 <= fall < 1:
                y = int(3 + 60 * fall * fall)
                size = 2 if c > 0.55 else 1
                image[y : y + size + (fall > 0.5), x : x + size] = (*colors[4 + i % 3], 255)
            elif 1 <= fall < 1.55:
                spread = (fall - 1) / 0.55
                for way in (-1, 1):
                    left = int(x + way * (1 + 7 * spread * (0.5 + c)))
                    top = int(63 - 5 * math.sin(math.pi * min(spread, 1)) * (0.4 + b))
                    image[top, left] = (*colors[4 if spread < 0.6 else 3], 255)
        return image

    return [lambda i=i: draw(i / (count - 1)) for i in range(count)]


# Papel que cai girando: de frente, de quina, de costas e de quina outra vez.
CARD = (
    ["..bbb..", ".cbbbb.", "bbbbbbb", "bbbbbba", ".bbbaa.", "..aa..."],
    ["..ccb..", ".cbbbb.", "bbbbba.", ".baa..."],
    [".cccc..", "..cccc."],
    ["...aa..", ".aaaaa.", "..aaaaa", "....a.."],
    ["..aaa..", ".aaaaa.", "aaaaaaa", "aaaaaab", ".aaabb.", "..bb..."],
    [".aaa...", "aaaaaa.", ".aaabb.", "...b..."],
    ["..cccc.", ".cccc.."],
    ["...bb..", ".bbbbb.", "bbbbba.", "..ba..."],
)


def confetti(ramp, *steps):
    return [lambda rows=rows: _dots(rows, _tones(ramp, *steps)) for rows in CARD]


def ribbon(count, ramp, *steps):
    """Serpentina: uma fita em caracol que escorre para baixo."""
    colors = [(*palette.ramp(ramp)[step], 255) for step in steps]

    def draw(t):
        image = fx.blank(*SIZE)
        for j in range(24):
            turn = j * 0.62 - t * math.tau
            x = round(4.4 * math.sin(turn))
            tone = colors[1 + (math.cos(turn) > 0.5)] if math.cos(turn) > -0.1 else colors[0]
            image[CENTER[1] - 12 + j, CENTER[0] + x - 1 : CENTER[0] + x + 2] = tone
        return image

    return [lambda i=i: draw(i / count) for i in range(count)]


BIRD = (
    ["b.........b", ".bb.....bb.", "..bbc.cbb..", "...bccccc..", "....aa....."],
    ["...........", ".bbb...bbb.", "bb.bbcbb.bb", "....cccc...", "....aa....."],
    ["...........", "...........", "...bccccc..", "..bbaaabb..", ".bb.....bb."],
    ["...........", "...........", ".bbbccccbb.", "bb..aaa..bb", "..........."],
)


def bird():
    """Pássaro branco ao longe, batendo as asas: em cima, no meio e embaixo."""
    return [lambda rows=BIRD[i]: _dots(rows, _tones("fur", 2, 4, 5)) for i in (0, 1, 3, 2, 3, 1)]
