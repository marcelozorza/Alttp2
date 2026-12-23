"""Janelas, a luz delas no piso e o sol que entra pelo teto das ruínas.

O vidro é um desenho só. A janela o mostra na parede, com a moldura em volta,
e cast() o estende pelo chão, na cor de cada vidro. O jogo soma essas luzes ao
que está embaixo."""

import math

import numpy as np

from . import fx, palette

# Cores de cada vitral: a borda, os losangos, a roda, o miolo e a figura, e o
# chumbo que separa os vidros.
CASTLE = {
    "field": ("purple", 4),
    "diamond": ("magenta", 3),
    "band": ("teal", 3),
    "wheel": ("blue", 3),
    "spoke": ("blue", 4),
    "core": ("red", 4),
    "figure": ("gold", 5),
    "lead": ("castle_wall", 0),
}
KEEP = {
    "field": ("red", 2),
    "diamond": ("red", 3),
    "band": ("orange", 3),
    "wheel": ("purple", 2),
    "spoke": ("purple", 3),
    "core": ("red", 1),
    "figure": ("gold", 4),
    "lead": ("keep_wall", 0),
}


def _paw(x, y):
    out = np.hypot(x / 1.25, y - 1.4) < 2.0
    for dx, dy in ((-3.4, -0.6), (-1.3, -2.6), (1.3, -2.6), (3.4, -0.6)):
        out |= np.hypot(x - dx, y - dy) < 1.05
    return out


def _crown(x, y):
    out = (np.abs(x) < 4) & (y > 0.4) & (y < 3)
    for dx, tall in ((-3.2, 3.0), (0, 4.4), (3.2, 3.0)):
        out |= (np.abs(x - dx) < (y + tall) * 0.5) & (y < 1) & (y > -tall)
    return out & (np.abs(x) < 4.6)


FIGURES = {"paw": _paw, "crown": _crown}


def gothic(width, height, tones, figure):
    """Vitral de arco em ponta: uma figura dourada numa roda, e losangos em
    volta. Devolve as cores e onde a luz passa. O resto é chumbo."""
    x, y = fx.grid(width, height)
    colors = {part: (*palette.ramp(ramp)[tone], 255) for part, (ramp, tone) in tones.items()}
    half, spring = width / 2, width * 0.72
    side = np.abs(x - half)
    inside = (np.hypot(side + half * 0.62, np.maximum(spring - y, 0)) < half * 1.62) & (side < half)
    wheel, radius = np.hypot(x - half, y - spring - 0.5), half * 0.80
    turn = np.arctan2(y - spring - 0.5, x - half) / math.tau * 8
    core = radius * 0.62
    diamond = (np.floor((x + y) / 7) + np.floor((x - y) / 7)) % 2 == 0
    band = np.floor(y / 7).astype(int) % 3 == 1
    image = fx.blank(width, height)
    image[inside] = colors["field"]
    image[inside & diamond] = colors["diamond"]
    image[inside & ~diamond & band] = colors["band"]
    image[inside & (wheel < radius)] = colors["wheel"]
    image[inside & (wheel < radius) & (np.floor(turn) % 2 == 0)] = colors["spoke"]
    image[inside & (wheel < core)] = colors["core"]
    lead = (wheel >= radius) & ((np.mod(x + y, 7) < 1) | (np.mod(x - y, 7) < 1))
    lead |= np.abs(wheel - radius) < 0.6
    lead |= (wheel < radius) & (wheel > core) & (np.abs(turn - np.round(turn)) < 0.10)
    drawn = FIGURES[figure](x - half, y - spring - 0.5)
    lead &= inside & ~drawn
    image[inside & drawn] = colors["figure"]
    image[lead] = colors["lead"]
    return image, inside & ~lead


def round_pane(size, ramp, tone, bar=3):
    """Vidro redondo com uma cruz no meio."""
    x, y = fx.grid(size, size)
    x, y = x - size / 2, y - size / 2
    clear = (np.hypot(x, y) < size / 2) & (np.abs(x) > bar / 2) & (np.abs(y) > bar / 2)
    image = fx.blank(size, size)
    image[clear] = (*palette.ramp(ramp)[tone], 255)
    return image, clear


def barred(width, height, ramp, tone, bars=4):
    """Janela com grades de pé."""
    x, _y = fx.grid(width, height)
    clear = np.abs(np.mod(x / width * (bars + 1) + 0.5, 1.0) - 0.5) > 0.16
    image = fx.blank(width, height)
    image[clear] = (*palette.ramp(ramp)[tone], 255)
    return image, clear


# As nuvens que passam pela janela aberta da torre: a distância de uma à outra, em
# voltas, a altura delas, os tufos e os três tons.
PASSING = (
    (0.55, 9, ((-3.0, 0.6, 2.4), (0.0, -0.6, 3.0), (3.2, 0.6, 2.2)), (4, 5, 6)),
    (0.0, 20, ((-5.0, 1.6, 3.4), (-1.0, -0.8, 4.6), (4.0, 0.8, 3.8), (7.0, 2.2, 2.2)), (5, 6, 7)),
)
# Folga de cada lado para a nuvem sair inteira da janela.
OFFSTAGE = 8


def opening(width, height, t):
    """Um arco aberto para o céu, com a sombra da espessura da parede no alto e à
    esquerda. t, de 0 a 1, leva as nuvens de um lado ao outro."""
    x, y = fx.grid(width, height)
    half = width / 2

    def arch(dx, dy):
        return (np.hypot(x - dx - half, np.maximum(half + dy - y, 0)) < half) & (np.abs(x - dx - half) < half)

    sky = np.array(palette.ramp("sky"), np.uint8)
    checker = (np.floor(x) + np.floor(y)) % 2 * 1.6
    tone = 2 + np.digitize(y + checker, (height * 0.36, height * 0.62, height * 0.86))
    for late, high, tufts, tones in PASSING:
        middle = (t + late) % 1 * (width + 2 * OFFSTAGE) - OFFSTAGE
        light = np.full(x.shape, -1.0)
        for dx, dy, radius in tufts:
            u, v = x - middle - dx, y - high - dy
            light = np.where(np.hypot(u, v * 1.15) < radius, np.maximum(light, 0.5 - (u + 1.6 * v) / (radius * 4.2)), light)
        for low, shade in zip((0.0, 0.36, 0.62), tones):
            tone[light > low] = shade
    image = fx.blank(width, height)
    image[..., :3], image[..., 3] = sky[tone], 255
    image[~arch(2, 2)] = (*palette.ramp("sky_wall")[1], 255)
    image[~arch(0, 0)] = 0
    return image


def framed(panes, pad, ramp):
    """A janela: o vidro dentro de uma moldura de pedra que pega a luz no alto
    e à esquerda, com a soleira embaixo. pad é a folga até a borda, com o
    contorno."""
    height, width = panes.shape[:2]
    image = fx.blank(width + 2 * pad, height + 2 * pad - 3)
    image[pad : pad + height, pad : pad + width] = panes
    colors = [(*color, 255) for color in palette.ramp(ramp)]
    ys, xs = np.nonzero(image[..., 3])
    y, x = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    away = np.hypot(y[..., None] - ys, x[..., None] - xs).min(-1)
    stone = (away > 0) & (away < pad - 2.6)
    right, low = x - image.shape[1] / 2, y - image.shape[0] / 2
    image[stone] = colors[5]
    image[stone & (right + low < -8)] = colors[6]
    image[stone & (right + low > 12)] = colors[4]
    image[stone & (away < 1.5)] = colors[2]
    sill = (y >= pad + height) & (y < pad + height + 2) & (np.abs(right + 0.5) < width / 2 + pad - 2)
    image[sill] = colors[5]
    image[sill & (y == pad + height)] = colors[6]
    return fx.outline(image)


def _dithered(force, steps):
    """Força de 0 a 1 em degraus, com um pontilhado entre um e outro."""
    y, x = np.mgrid[0 : force.shape[0], 0 : force.shape[1]]
    return np.clip(np.floor(force * steps + (x + y) % 2 * 0.5) / steps, 0, 1)


def cast(panes, clear, size, spread=1.3, alpha=120):
    """A luz do vidro no piso, com a janela no alto do desenho: esticada para
    baixo, mais larga (spread) e mais fraca quanto mais longe da parede. O pé
    da janela cai perto dela, e o alto, longe."""
    width, height = size
    rows, columns = panes.shape[:2]
    x, y = fx.grid(width, height)
    down = y / height
    across = (x - width / 2) / (width * (1 / spread + (1 - 1 / spread) * down)) + 0.5
    u = np.clip((across * columns).astype(int), 0, columns - 1)
    v = np.clip(((1 - down) * rows).astype(int), 0, rows - 1)
    mask = clear[v, u] & (across >= 0) & (across < 1)
    image = fx.blank(width, height)
    image[mask] = panes[v, u][mask]
    image[mask, 3] = np.rint(alpha * np.clip(_dithered(1.0 - 0.72 * down, 4), 0.15, 1))[mask]
    return image


def sun_pool(width, height, spots=46, seed=12):
    """Sol coado pelas folhas: rodelas de luz que se juntam no meio da mancha e
    se soltam na borda."""
    x, y = fx.grid(width, height)
    light = np.zeros((height, width))
    for i, (a, b, c, d) in enumerate(fx.scatter(spots, seed)):
        away = math.sqrt((i + 0.5) / spots) * 0.86
        turn = i * 2.39996 + a * 0.8
        middle = (width * (0.5 + 0.5 * away * math.cos(turn)), height * (0.5 + 0.5 * away * math.sin(turn)))
        radius = (0.060 + 0.055 * b) * width * (1.15 - 0.55 * away)
        spot = np.hypot(x - middle[0], (y - middle[1]) * 1.25)
        light += (0.5 + 0.5 * c) * np.clip((radius - spot) / (radius * 0.30), 0, 1) * (1.1 - 0.5 * away)
    image = fx.blank(width, height)
    image[..., :3] = palette.ramp("gold")[5]
    image[..., 3] = np.rint(78 * _dithered(np.clip(light * 0.55, 0, 1), 3))
    return image


# Cada raio: onde ele bate, a largura e a força.
RAYS = ((-0.62, 0.20, 0.6), (-0.30, 0.34, 1.0), (0.10, 0.16, 0.55), (0.34, 0.30, 0.9), (0.72, 0.14, 0.5))


def sunbeam(width, height, lean, reach):
    """Raios de sol que descem inclinados. lean é quanto o alto fica à esquerda
    do pé, e reach, a metade da largura onde eles batem."""
    x, y = fx.grid(width, height)
    down = y / height
    at = (x - (width - reach) + lean * (1 - down)) / (reach * (0.62 + 0.38 * down))
    force = np.zeros((height, width))
    for middle, wide, strength in RAYS:
        force = np.maximum(force, strength * np.clip((wide / 2 - np.abs(at - middle)) / (wide * 0.22), 0, 1))
    force *= fx.ease(down, 0.0, 0.25) * (1 - fx.ease(down, 0.66, 1.0))
    image = fx.blank(width, height)
    image[..., :3] = palette.ramp("gold")[5]
    image[..., 3] = np.rint(40 * _dithered(force, 4))
    return image
