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


def _capsule(x, y, a, b, ra, rb):
    """A distância de cada ponto a uma cápsula de a até b, com raio ra numa ponta e rb na
    outra."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy) - (ra + (rb - ra) * t)


def _hound(x, y):
    """A cara do cão de pedra vista de frente, com uma orelha em pé e a outra dobrada: a
    distância de cada ponto a ela e o que nela é chumbo."""
    skull = _capsule(x, y, (-3.4, 2.6), (3.4, 2.6), 9.6, 9.6)
    folded = _capsule(x, y, (-5.6, 9.0), (-13.0, 12.6), 4.4, 3.8)
    away = np.min(
        [
            skull,
            folded,
            _capsule(x, y, (-1.6, -7.0), (1.6, -7.0), 6.0, 6.0),
            _capsule(x, y, (5.6, 8.0), (10.6, 21.0), 4.8, 1.0),
            _capsule(x, y, (-13.0, 12.6), (-16.2, 2.6), 3.6, 2.0),
        ],
        axis=0,
    )
    side = np.abs(x)
    lines = np.hypot(side - 5.0, (y - 3.0) / 1.2) < 1.6
    lines |= (x / 3.2) ** 2 + ((y + 4.4) / 2.0) ** 2 < 1
    lines |= (side < 0.7) & (y < -5) & (y > -9)
    lines |= (np.abs(np.hypot(side - 2.6, y + 8.4) - 2.6) < 0.6) & (y < -8.4)
    lines |= (np.abs(folded) < 0.6) & (skull < 0) & (x < -4) & (y > 6.4)
    return away, lines


def _print(x, y):
    """A pata, maior, no mesmo formato."""
    out = np.minimum(np.hypot(x / 1.3, y + 1.8) - 3.4, 99.0)
    for dx, dy in ((-5.6, 1.6), (-2.1, 5.0), (2.1, 5.0), (5.6, 1.6)):
        out = np.minimum(out, np.hypot(x - dx, y - dy) - 1.7)
    return out, np.zeros(np.shape(x), bool)


# Os três vitrais da sala da estátua, na parede: o meio, o peitoril, a meia largura, o alto
# e a figura. O segundo se repete do outro lado.
TRIPTYCH = ((0, 33, 25, 94, _hound), (56, 26, 15, 80, _print))


def narrow(up):
    """O quanto o arco em ponta estreita, de up 0, onde ele começa, a 1, na ponta."""
    return np.sqrt(np.maximum(0.0, 1.0 - np.clip(up, 0, 1) ** 1.7))


def lancet(x, y, half, tall, figure):
    """Vitral de pé com a figura numa roda de ouro e losangos em volta, com o centro na
    origem e y para cima. half e tall são meia largura e meia altura. Devolve a rampa e o
    tom de cada ponto, e o que é chumbo."""
    ramps, tone = {}, np.zeros(np.shape(x))

    def lay(mask, ramp, step):
        for other in ramps:
            ramps[other] = ramps[other] & ~mask
        ramps[ramp] = ramps.get(ramp, False) | mask
        tone[mask] = step

    checker = (np.floor((x + y) / 9) + np.floor((x - y) / 9)) % 2 == 0
    lay(np.ones(np.shape(x), bool), "purple", 3)
    lay(checker, "magenta", 2)
    lay(checker & (np.floor(y / 9) % 3 == 0), "teal", 2)
    middle, wide = tall * 0.12, half * 0.92
    r, turn = np.hypot(x, y - middle), np.arctan2(y - middle, x) / math.tau * 12
    lay(r < wide, "blue", 2)
    lay((r < wide) & (np.floor(turn) % 2 == 0), "blue", 3)
    lay((r < wide) & (r > wide - 3.4), "gold", 3)
    lead = np.where(r < wide, np.abs(turn - np.round(turn)) * r < 1.6, ((x + y) % 9 < 1.0) | ((x - y) % 9 < 1.0))
    lead &= ~((r < wide) & (r > wide - 3.4))
    lead |= (np.abs(r - wide) < 0.7) | (np.abs(r - wide + 3.6) < 0.6)
    away, lines = figure(x, y - middle)
    lead = lead & (away > 0) | (np.abs(away - 0.7) < 0.7) | lines
    lay(away <= 0, "frost", 5)
    lay((away <= 0) & (away > -4.4) & (x + y * 0.3 < 0), "frost", 4)
    # A luz do dia vem do alto.
    tone += np.where(y > tall * 0.35, 0.6, np.where(y < -tall * 0.45, -0.4, 0.0))
    lay(lead, "castle_wall", 0)
    return ramps, tone, lead


def triptych_light(size):
    """A luz dos três vitrais da sala da estátua, no piso."""
    width = 2 * max(at + half for at, _low, half, *_rest in TRIPTYCH)
    base, crest = min(low for _at, low, *_rest in TRIPTYCH), max(one[3] for one in TRIPTYCH)
    x, y = fx.grid(width, crest - base)
    x, y = x - width / 2, crest - y
    image, clear = fx.blank(width, crest - base), np.zeros(x.shape, bool)
    for side in (-1, 0, 1):
        at, low, half, top, figure = TRIPTYCH[abs(side)]
        u, v, tall = x - side * at, y - (low + top) / 2, (top - low) / 2
        spring = top - half * 1.05
        inside = (y > low) & (y < top) & (np.abs(u) < half * narrow((y - spring) / (top - spring)))
        ramps, tone, lead = lancet(u, v, half, tall, figure)
        for ramp, mask in ramps.items():
            mask = mask & inside
            image[mask, :3] = np.array(palette.ramp(ramp), np.uint8)[np.clip(tone[mask], 0, 5).astype(int)]
            image[mask, 3] = 255
        clear |= inside & ~lead
    return cast(image, clear, size, spread=1.35, alpha=156)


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
    _set_in_stone(image, pad - 2.6, ramp)
    y, x = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    right = x - image.shape[1] / 2
    sill = (y >= pad + height) & (y < pad + height + 2) & (np.abs(right + 0.5) < width / 2 + pad - 2)
    image[sill] = (*palette.ramp(ramp)[5], 255)
    image[sill & (y == pad + height)] = (*palette.ramp(ramp)[6], 255)
    return fx.outline(image)


def _set_in_stone(image, wide, ramp):
    """A moldura em volta do que já está no desenho, com wide pixels."""
    colors = [(*color, 255) for color in palette.ramp(ramp)]
    ys, xs = np.nonzero(image[..., 3])
    y, x = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    away = np.hypot(y[..., None] - ys, x[..., None] - xs).min(-1)
    stone = (away > 0) & (away < wide)
    right, low = x - image.shape[1] / 2, y - image.shape[0] / 2
    image[stone] = colors[5]
    image[stone & (right + low < -8)] = colors[6]
    image[stone & (right + low > 12)] = colors[4]
    image[stone & (away < 1.5)] = colors[2]


# A janela de uma parede do lado fica em pé e se vira para a sala, como as luminárias: quanto da
# largura dela sobra na tela, quanto a base sobe a cada pixel para o fundo, quantos pixels a
# moldura sai da parede, quanto o vidro fica para dentro dela e a largura da moldura.
SEEN, RISE, DEEP, SUNK, JAMB = 0.70, 0.34, 6, 3, 4.4


def side_window(size, side, ramp):
    """A janela alta da parede de um lado, de vidro claro, com o luar atrás: a do oeste com side -1
    e a do leste com 1, que é a do oeste espelhada, com a luz do mesmo lado."""
    width, height = size
    x, y = fx.grid(width, height)
    x, lit = (width - x, False) if side > 0 else (x, True)
    half, tall, base = 10.4, height - 19.0, height - 10.0

    def arch(back=0.0, grown=0.0):
        """O vão da janela, levado back pixels para dentro da parede e crescido para todos os
        lados. Devolve também a distância ao meio dele, na tela, e a altura acima da base."""
        over = x - width * 0.60 + back
        up = base - y - over * RISE - back * 0.1 + grown
        wide, high = half + grown, tall + 2 * grown
        sides = wide * SEEN * narrow((up - high * 0.5) / (high * 0.5))
        return (up > 0) & (up < high) & (np.abs(over) < sides), over, up

    colors = np.array([(*color, 255) for color in palette.ramp(ramp)], np.uint8)
    image = fx.blank(width, height)
    # A grossura da moldura, da parede até a frente dela, em blocos. A do leste fica à sombra.
    for back in range(DEEP, 0, -1):
        body, _, up = arch(back, JAMB)
        image[body] = colors[4 if lit else 2]
        image[body & (np.mod(up, 11) < 1)] = colors[2 if lit else 1]
    front = arch(0, JAMB)[0]
    image[front] = colors[5]
    toward = 1 if lit else -1
    image[front & ~np.roll(front, (-1, -toward), (0, 1))] = colors[4]
    image[front & ~np.roll(front, (1, 1), (0, 1))] = colors[6]
    # Dentro do vão se vê a grossura do lado de lá, e depois o vidro.
    hole = arch()[0]
    image[hole] = colors[2 if lit else 3]
    glass, over, up = arch(SUNK)
    glass &= hole
    bars = (np.abs(over) < 0.55) | (np.abs(up - tall * 0.32) < 0.55) | (np.abs(up - tall * 0.64) < 0.55)
    # O brilho corta o vidro na diagonal, e a lua o deixa mais claro perto da ponta.
    shine = np.mod(x * toward + y, 13) < 4
    tone = 2 + (up > tall * 0.30) + (up > tall * 0.62) + shine
    image[glass, :3] = np.array(palette.ramp("frost"), np.uint8)[np.clip(tone, 0, 5).astype(int)][glass]
    image[glass & bars] = colors[0]
    image[hole & ~arch(0, -0.9)[0] & ~glass] = colors[1]
    return fx.outline(image)


def _dithered(force, steps):
    """Força de 0 a 1 em degraus, com um pontilhado entre um e outro."""
    y, x = np.mgrid[0 : force.shape[0], 0 : force.shape[1]]
    return np.clip(np.floor(force * steps + (x + y) % 2 * 0.5) / steps, 0, 1)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def _toned(force, steps, blend=0.2):
    """O mesmo para uma mancha grande: cada tom é liso, e o pontilhado só aparece numa faixa
    estreita, na passagem de um ao outro, como nas poças das luminárias."""
    high, wide = force.shape
    dots = np.tile(BAYER, (high // 4 + 1, wide // 4 + 1))[:high, :wide]
    return np.clip(np.floor(force * steps + 0.5 + (dots - 0.47) * blend) / steps, 0, 1)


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


def sunbeam(width, height, lean, reach, ramp="gold", from_wall=False):
    """Raios de luz que descem inclinados. lean é quanto o alto fica à esquerda
    do pé, e reach, a metade da largura onde eles batem. Eles surgem aos poucos, do teto,
    ou, com from_wall, já nascem fortes, para o jogo cortar o desenho no alto de uma parede."""
    x, y = fx.grid(width, height)
    down = y / height
    at = (x - (width - reach) + lean * (1 - down)) / (reach * (0.62 + 0.38 * down))
    force = np.zeros((height, width))
    for middle, wide, strength in RAYS:
        force = np.maximum(force, strength * np.clip((wide / 2 - np.abs(at - middle)) / (wide * 0.22), 0, 1))
    force *= (1.0 if from_wall else fx.ease(down, 0.0, 0.25)) * (1 - fx.ease(down, 0.66, 1.0))
    # Em cima do tijolo, que é claro, a mesma força sumia.
    alpha = 40 + (44 * (1 - fx.ease(down, 0.10, 0.50)) if from_wall else 0)
    image = fx.blank(width, height)
    image[..., :3] = palette.ramp(ramp)[5]
    image[..., 3] = np.rint(alpha * _dithered(force, 4))
    return image


def skylight(width, height, columns, rows, bar, ramp="gold", alpha=66, slant=0.24, seed=5):
    """A luz de uma claraboia no piso: os vidros, uns mais empoeirados que os outros, e entre
    eles a sombra do caixilho, de bar pixels. Tudo pende para o lado em que os raios descem."""
    x, y = fx.grid(width, height)
    wide = width - slant * height
    u, v = (x - slant * y) / wide * columns, y / height * rows
    column, row = np.floor(u).astype(int), np.floor(v).astype(int)
    pane = (column >= 0) & (column < columns)
    across = (0.5 - np.abs(u - column - 0.5)) * wide / columns
    down = (0.5 - np.abs(v - row - 0.5)) * height / rows
    dust = np.random.default_rng(seed).uniform(0.62, 1.0, (rows, columns))
    force = np.clip((np.minimum(across, down) - bar / 2) / 5, 0, 1)
    force *= dust[np.clip(row, 0, rows - 1), np.clip(column, 0, columns - 1)] * pane
    image = fx.blank(width, height)
    image[..., :3] = palette.ramp(ramp)[5]
    image[..., 3] = np.rint(alpha * _dithered(force, 4))
    return image


# A pá do moinho: a longarina e, atrás dela, a treliça, com a largura, a distância entre as ripas
# de través e o lugar das que vão ao comprido.
SPAR = 4.5
LATTICE = 38.0
RUNG = 16.0
RAILS = (20.0, 36.0)


def sail_shadow(light, t, hub=400, slant=0.24):
    """O pedaço de light, a luz de uma claraboia no piso, que a pá do moinho tapa ao passar lá em
    cima. O jogo desconta esse pedaço do que já somou. A pá gira no sentido do relógio, com o eixo
    hub pixels abaixo da luz, e t a leva de um lado ao outro."""
    height, width = light.shape[:2]
    x, y = fx.grid(width, height)
    x, y = x - width / 2 - slant * (y - height / 2), height + hub - y
    turn = np.radians(-9.5 + 21.0 * t)
    along, aside = y * np.cos(turn) + x * np.sin(turn), x * np.cos(turn) - y * np.sin(turn)
    rungs = 2.0 - np.abs(np.mod(along, RUNG) - RUNG / 2)
    rails = np.maximum.reduce([2.0 - np.abs(aside + rail) for rail in RAILS])
    lattice = np.minimum(np.maximum(rungs, rails), np.minimum(-aside, aside + LATTICE))
    wood = np.maximum(SPAR - np.abs(aside), lattice)
    image = light.copy()
    image[..., 3] = np.rint(light[..., 3] * 0.86 * np.clip(wood / 2 + 0.5, 0, 1))
    return image


def moonlight(width, height, fall, ramp="sky_wall", tone=4, alpha=96):
    """O luar de uma janela alta da parede do oeste, deitado no piso: nasce no pé da parede, desce
    fall pixels até a ponta do arco e traz a sombra do caixilho, um ferro ao comprido e dois de
    través. A da parede do leste é a mesma, espelhada."""
    x, y = fx.grid(width, height)
    u, half = x / width, (height - fall) / 2 - 2
    off = y - half - 2 - fall * u
    edge = half * narrow((u - 0.70) / 0.29) - np.abs(off)
    away = [edge, x - 2, width - 2 - x, np.abs(off) - 2.5]
    away += [np.abs(u - at) * width - 3.0 for at in (0.27, 0.54)]
    force = np.clip(np.minimum.reduce(away) / 3, 0, 1) * (1.0 - 0.62 * u)
    return _lit(force, ramp, tone, alpha)


def oculus(width, height, bars=4, bar=8, slant=0.14, ramp="sky_wall", tone=4, alpha=90):
    """O luar que entra pela abertura redonda no teto das salas de pedra, com a sombra da grade
    dela no piso."""
    x, y = fx.grid(width, height)
    x, y = x - width / 2, y - height / 2
    radius = width / 2 - 3
    far = np.hypot(x, y * width / height)
    step = 2 * radius / bars
    aside = np.mod(x - slant * y, step)
    across = np.minimum(aside, step - aside) - bar / 2
    force = np.clip(np.minimum.reduce([radius - far, across, np.abs(y) - bar / 2]) / 4, 0, 1)
    force *= 1.0 - 0.56 * fx.ease(far / radius, 0.30, 1.0)
    return _lit(force, ramp, tone, alpha)


def _lit(force, ramp, tone, alpha):
    """Uma cor só, com a força na transparência, em degraus."""
    image = fx.blank(force.shape[1], force.shape[0])
    image[..., :3] = palette.ramp(ramp)[tone]
    image[..., 3] = np.rint(alpha * _toned(force, 4))
    return image
