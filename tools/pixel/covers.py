"""A cobertura do bloco solto, nos temas em que o topo dele não é laje: o telhado de casinha do canil,
o canteiro das ruínas e o monte de neve da geleira. Com laje, o topo parecia uma saleta sem porta ou um
piso em cima da parede, e no canil há chão alto de verdade, com baú. O que cobre passa da quina e cai
por cima da face do sul, e nada em que se pisa transborda.

Cada cobertura são nove peças: o miolo, que se repete a cada quatro casas, uma faixa para cada lado e
um remate para cada quina. Assim ela serve a um bloco de qualquer tamanho e recorte (RoomPainter).
"""

import numpy as np

from . import palette
from .foliage import LEAVES
from .ground import T, Rng, fbm, noise
from .masonry import S4, shift

LONG = 4 * T
# As faixas do norte e do sul e os remates têm BAND de altura. As dos lados e os remates, SIDE de
# largura. A quina do bloco fica a tantos pixels do alto da faixa do sul e da do norte, e no meio das
# outras.
BAND, SIDE = 36, 24
SOUTH_AT, NORTH_AT = 18, 8
# O quanto a sombra da beira escurece a face.
SHADE = 118


def _sheet(height, width):
    return np.zeros((height, width, 4), np.uint8)


def _put(image, mask, color, alpha=255):
    image[mask] = (*(palette.rgb(color) if isinstance(color, str) else color), alpha)


def _tinted(index, ramp):
    """Um tom da rampa em cada ponto, e nada onde o índice é negativo."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    image = _sheet(*index.shape)
    image[..., :3] = colors[np.clip(index, 0, len(colors) - 1)]
    image[..., 3] = np.where(index < 0, 0, 255)
    return image


def _shaded(image, color, drop, side=0, force=SHADE):
    """A sombra que a beira deixa na face, por baixo do que já está na faixa."""
    solid = image[..., 3] > 0
    cast = np.zeros(solid.shape, bool)
    for step in range(1, drop + 1):
        cast |= shift(solid, step, round(side * step / drop))
    _put(image, cast & ~solid, color, force)
    return image


# ---------------------------------------------------------------- telhado

TILE, ROW = 16, 12
# Quanto falta da ponta redonda da telha em cada coluna.
TIP = np.array([5, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 5])
ROOF = "wine"
# O beiral passa da face do sul, e a tabeira, dos lados. A água do norte aparece curta, e depois dela
# vem a cumeeira.
EAVE, SLOPE, RIDGE = 6, 12, 7


def _shingle(y, x, seed, row, columns=LONG // TILE):
    """O tom de um ponto do telhado. row é a fileira, contada do alto, e y, a altura nela."""
    along = (x + (row % 2) * (TILE // 2)) % LONG
    tile, i = along // TILE, along % TILE
    left = ROW - TIP[i] - 1 - y
    draw = Rng(seed + row * 37 + tile).rand()
    base = 3 if draw < 0.74 else 2 if draw < 0.93 else 4
    if left < 0:
        return 0
    if left == 0:
        return 1
    if i == 0:
        return 1
    if y < 3 - (4 < i < 12):
        return base - 1
    if left <= 2 and 2 < i < 9 and base < 4:
        return base + 1 if left == 1 or i < 6 else base
    return base


def _roof_field(seed):
    index = np.zeros(S4, int)
    for y in range(LONG):
        row = (y - 2) % LONG // ROW
        for x in range(LONG):
            index[y, x] = _shingle((y - 2) % ROW, x, seed, row)
    return _tinted(index, ROOF)


def _roof_south(seed):
    """A última fileira, com a ponta de cada telha solta por cima da face."""
    image = _sheet(BAND, LONG)
    index = np.full((BAND, LONG), -1)
    top = SOUTH_AT + EAVE - ROW
    for y in range(ROW):
        for x in range(LONG):
            tone = _shingle(y, x, seed + 900, 0)
            index[top + y, x] = tone if tone or y < ROW - 4 else -1
    # O contorno da ponta das telhas, mais escuro que o das outras fileiras.
    solid = index >= 0
    index[solid & ~shift(solid, -1, 0)] = 0
    image = _tinted(index, ROOF)
    return _shaded(image, palette.ramp("kennel_wall")[0], 5, force=150)


def _roof_north(seed):
    """A água do norte, de telhas curtas e no escuro, com a ponta para o norte, e a cumeeira."""
    index = np.full((BAND, LONG), -1)
    rng = Rng(seed + 5)
    draws = rng.rand(3, LONG // TILE)
    short = np.maximum(TIP - 1, 0)
    top = NORTH_AT - 3
    for row, high in enumerate((8, 7)):
        start = top + (0 if row == 0 else 8)
        for x in range(LONG):
            along = (x + row * (TILE // 2)) % LONG
            tile, i = along // TILE, along % TILE
            for y in range(high):
                deep = y - short[i]
                tone = 2 if draws[row, tile] < 0.75 else 3
                if deep < 0:
                    tone = 0 if row else -1
                elif deep == 0 or i == 0:
                    tone = 1
                elif y > high - 3:
                    tone -= 1
                index[start + y, x] = tone
    image = _tinted(index, ROOF)
    _ridge(image, NORTH_AT + SLOPE, 0, LONG)
    return image


BONE_TONES = (0, 3, 4, 3, 2, 2, 1, 0)


def _ridge(image, top, left, right, seams=True):
    """A cumeeira, em peças cor de osso que se encaixam, com a sombra dela na água do sul."""
    bone = palette.ramp("bone")
    for x in range(left, right):
        k = x % 24
        for y, tone in enumerate(BONE_TONES):
            image[top + y, x] = (*bone[tone], 255)
        if seams and k in (0, 1):
            image[top + 1 : top + 7, x, :3] = bone[1] if k == 0 else bone[4]
            if k == 1:
                image[top + 4 : top + 7, x, :3] = bone[3]
        for y in range(3):
            image[top + 8 + y, x] = (*palette.ramp(ROOF)[0], 150 - y * 30)


def _verge(seed, side):
    """A tabeira do lado, uma tábua ao longo da beira do telhado."""
    image = _sheet(LONG, SIDE)
    wood = palette.ramp("kennel_wall")
    middle = SIDE // 2
    tones = (0, 5, 4, 4, 3, 1) if side < 0 else (1, 4, 3, 3, 2, 0)
    left = middle - 4 if side < 0 else middle - 2
    for i, tone in enumerate(tones):
        image[:, left + i] = (*wood[tone], 255)
    # A junta das tábuas, uma a cada duas casas.
    for y in (31, 127):
        image[y, left + 1 : left + 5] = (*wood[1], 255)
        image[y + 1, left + 1 : left + 5] = (*wood[min(tones[1] + 0, 5)], 255)
    if side > 0:
        for i in range(3):
            image[:, left + 6 + i] = (*wood[0], SHADE - i * 20)
    return image


def _roof_corner(seed, side, north):
    image = _sheet(BAND, SIDE)
    verge = _verge(seed, side)
    if not north:
        end = SOUTH_AT + EAVE + 1
        image[:end] = verge[60 : 60 + end]
        solid = image[..., 3] == 255
        rows = np.arange(BAND)[:, None]
        _put(image, solid & (rows == end - 1), palette.ramp("kennel_wall")[0])
        return _shaded(image, palette.ramp("kennel_wall")[0], 4, force=150)
    top = NORTH_AT - 4
    image[top:] = verge[60 : 60 + BAND - top]
    rows = np.arange(BAND)[:, None]
    _put(image, (image[..., 3] == 255) & (rows == top), palette.ramp("kennel_wall")[0])
    image[BAND - 1 - 0 :] = verge[60:61]
    _knob(image, NORTH_AT + SLOPE + 3, SIDE // 2 - 2 * -side, side)
    return image


def _knob(image, y, x, side):
    """A ponta da cumeeira, com os dois nós de um osso."""
    bone = palette.ramp("bone")
    ys, xs = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    whole = np.zeros(ys.shape, bool)
    light = np.zeros(ys.shape)
    for dy in (-3, 4):
        d = np.hypot(ys - (y + dy) + 0.0, xs - (x + side * 2))
        whole |= d < 4.4
        light = np.where(d < 4.4, np.maximum(light, 1 - np.hypot(ys - (y + dy - 1.5), xs - (x + side * 2 - 1.2)) / 5.0), light)
    inner = slice(x - 2, SIDE) if side < 0 else slice(0, x + 3)
    neck = np.zeros(ys.shape, bool)
    neck[y - 2 : y + 4, inner] = True
    rim = np.zeros(ys.shape, bool)
    body = whole | neck
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rim |= shift(body, dy, dx)
    _put(image, rim & ~body & ~_ahead(xs, x, side), bone[0])
    tone = np.clip(np.round(light * 5.2), 1, 4).astype(int)
    colors = np.array(bone, np.uint8)
    image[whole, :3], image[whole, 3] = colors[tone[whole]], 255
    only = neck & ~whole
    for i, tone in enumerate((4, 3, 3, 2, 2, 1)):
        row = np.zeros(ys.shape, bool)
        row[y - 2 + i] = True
        _put(image, only & row, bone[tone])


def _ahead(xs, x, side):
    """O lado de dentro, em que o contorno da cumeeira continua na faixa."""
    return (xs - x) * -side > 8


def roof(seed):
    return dict(
        field=_roof_field(seed),
        south=_roof_south(seed),
        north=_roof_north(seed),
        west=_verge(seed, -1),
        east=_verge(seed, 1),
        southwest=_roof_corner(seed, -1, False),
        southeast=_roof_corner(seed, 1, False),
        northwest=_roof_corner(seed, -1, True),
        northeast=_roof_corner(seed, 1, True),
    )


# ---------------------------------------------------------------- neve e folhagem


def _lobes(seed, notches, low, high, dip=0.0):
    """Quanto a beira passa da quina em cada ponto, em gomos que acabam nos pontos dados."""
    rng = Rng(seed)
    out = np.zeros(LONG)
    for start, end in zip(notches, notches[1:]):
        deep = rng.uniform(low, high)
        lean = rng.uniform(0.75, 1.3)
        t = (np.arange(end - start) + 0.5) / (end - start)
        out[start:end] = dip + (deep - dip) * np.sin(np.pi * t**lean) ** 0.55
    return np.round(out).astype(int)


SNOW = "ice_floor"


def _dither(value):
    """O tom inteiro de um valor, com a passagem em xadrez."""
    ys, xs = np.mgrid[0 : value.shape[0], 0 : value.shape[1]]
    low = np.floor(value)
    part = value - low
    checker = (xs + ys) % 2 == 0
    return (low + (part > 0.62) + ((part > 0.38) & (part <= 0.62) & checker)).astype(int)


def _snow_field(seed):
    """Neve lisa, com poucas ondas baixas que o vento deixou. Ela tem o tom da neve clara do piso e não
    passa dele."""
    index = np.full(S4, 5)
    rng = Rng(seed + 40)
    ys, xs = np.mgrid[0:LONG, 0:LONG]
    for row in range(6):
        for column in range(2):
            y = row * 32 + rng.uniform(6, 26)
            x = (column + row % 2 * 0.5) * 96 + rng.uniform(-20, 20)
            wide, tall, bend = rng.uniform(16, 27), rng.uniform(3.0, 4.6), rng.uniform(-0.006, 0.010)
            along = (xs - x + LONG / 2) % LONG - LONG / 2
            down = (ys - y + LONG / 2) % LONG - LONG / 2 - bend * along**2
            swell = tall * np.clip(1 - (along / wide) ** 2, 0, 1)
            index[(swell > 0.5) & (down <= 0) & (down > -swell)] = 6
            index[(swell > tall * 0.35) & (down > 0) & (down <= 1.2) & (along > -wide * 0.4)] = 4
    return _tinted(index, SNOW)


def _snow_edge(gap, lit):
    """O tom da neve a tantos pixels da beira. lit diz se é um lado que a luz pega."""
    if lit:
        return np.select([gap < 1, gap < 4], [4, 6], 5)
    return np.select([gap < 1, gap < 3, gap < 7], [1, 3, 4], 5)


def snow(seed):
    ys, xs = np.mgrid[0:BAND, 0:LONG]
    notches = [0, 22, 50, 74, 96, 122, 144, 170, 192]
    hang = _lobes(seed, notches, 6.5, 10.5, 3.0)
    gap = SOUTH_AT + hang[None, :] - ys - 1
    index = np.where(gap < 0, -1, _snow_edge(gap, False))
    # O alto de um ou outro gomo pega a luz.
    for start, end in ((22, 50), (96, 122), (144, 170)):
        middle, wide = start + (end - start) * 0.42, (end - start) * 0.27
        swell = 2.6 * (1 - ((np.arange(LONG) - middle) / wide) ** 2)
        index[(gap >= 8) & (gap < 8 + swell[None, :])] = 6
    index[ys < 5] = -1
    south = _shaded(_tinted(index, SNOW), palette.ramp("ice_wall")[0], 4)
    rise = _lobes(seed + 1, [0, 30, 58, 96, 120, 156, 192], 3.0, 5.0, 1.0)
    gap = ys - (NORTH_AT - rise[None, :])
    index = np.where(gap < 0, -1, _snow_edge(gap, True))
    wave = np.round(1.8 * np.sin(np.arange(LONG) * 2 * np.pi / 96) + 1.2 * np.sin(np.arange(LONG) * 2 * np.pi / 64 + 1)).astype(int)
    crest = ys - (NORTH_AT + 11 + wave[None, :])
    index[(gap >= 4) & (crest < 0)] = 6
    index[(crest >= 6) | (ys > BAND - 3)] = -1
    north = _tinted(index, SNOW)
    # O branco puro fica só na crista, em trechos que afinam nas pontas.
    for middle, wide in ((26, 21), (74, 14), (113, 17), (160, 24)):
        swell = 4.0 * (1 - ((np.arange(LONG) - middle) / wide) ** 2)
        _put(north, (crest >= 0) & (crest < swell[None, :]), "#ffffff")
    side_rows, side_cols = np.mgrid[0:LONG, 0:SIDE]
    sides = {}
    for name, side in (("west", -1), ("east", 1)):
        out = _lobes(seed + 2 + side, [0, 34, 60, 96, 132, 158, 192], 3.4, 5.0, 2.6)
        gap = (side_cols - (SIDE // 2 - out[:, None])) if side < 0 else (SIDE // 2 + out[:, None] - 1 - side_cols)
        index = np.where(gap < 0, -1, _snow_edge(gap, side < 0))
        index[gap > 8] = -1
        sides[name] = _tinted(index, SNOW)
        if side > 0:
            _shaded(sides[name], palette.ramp("ice_wall")[0], 2, 2)
    corners = {}
    for name, side, down in (("southwest", -1, 1), ("southeast", 1, 1), ("northwest", -1, -1), ("northeast", 1, -1)):
        corners[name] = _snow_corner(side, down)
    return dict(field=_snow_field(seed), south=south, north=north, **sides, **corners)


def _snow_corner(side, down):
    ys, xs = np.mgrid[0:BAND, 0:SIDE].astype(float)
    y0 = SOUTH_AT if down > 0 else NORTH_AT
    out, over = 5.0, 9.0 if down > 0 else 4.0
    # Uma quina redonda: a beira de um lado encontra a do outro num arco.
    u = (xs - SIDE / 2 + 0.5) * side
    v = (ys - y0 + 0.5) * down
    radius = 9.0
    du, dv = u - (out - radius), v - (over - radius)
    gap = np.where((du > 0) & (dv > 0), radius - np.hypot(du, dv), np.minimum(out - u, over - v))
    lit = side < 0 and down < 0
    shade = np.where(du * (side > 0) + 0 > dv * (down > 0) + 0, side > 0, down > 0)
    index = np.where(shade & ~np.bool_(lit), _snow_edge(gap, False), _snow_edge(gap, True))
    index = np.where(gap < 0, -1, index)
    index[gap > 8] = -1
    image = _tinted(index, SNOW)
    return _shaded(image, palette.ramp("ice_wall")[0], 4) if down > 0 else image


LEAF = "moss_wall"


def _leaves(mask, seed, lift=0.0):
    """Hera baixa e fechada, folha a folha, da de trás para a da frente. Ela emenda de quatro em quatro
    casas nos lados que têm esse tamanho."""
    high, wide = mask.shape
    rng = Rng(seed)
    tone = np.full(mask.shape, -1)
    rows, columns = round(high / 3), round(wide / 4.8)
    for row in range(rows):
        for column in range(columns):
            y = int((row + 0.5 + rng.uniform(-0.4, 0.4)) * high / rows)
            x = int((column + 0.5 + row % 2 * 0.5 + rng.uniform(-0.4, 0.4)) * wide / columns) % wide
            leaf, turned, draw = LEAVES[rng.randint(len(LEAVES))], rng.rand() < 0.4, rng.rand()
            if not mask[min(y, high - 1), x]:
                continue
            base = 1 + (draw > 0.30) + (draw > 0.86) + lift * (draw > 0.5)
            for a, line in enumerate(leaf):
                for b, char in enumerate(line[::-1] if turned else line):
                    if char != ".":
                        spot = y + a - len(leaf) // 2, (x + b - len(line) // 2) % wide
                        if high == LONG or 0 <= spot[0] < high:
                            tone[spot[0] % high, spot[1]] = max(0, int(base) + int(char) - 1)
    return tone


def planter(seed):
    base = np.maximum(_leaves(np.ones(S4, bool), seed), 0)
    ys, xs = np.mgrid[0:BAND, 0:LONG]
    hang = _lobes(seed, [0, 11, 24, 34, 48, 58, 71, 84, 96, 107, 120, 131, 144, 156, 167, 180, 192], 4.5, 7.5, 2.0)
    mask = (ys < SOUTH_AT + hang[None, :]) & (ys > 5)
    index = _leaves(mask, seed + 1)
    south = _bordered(index, 4)
    rise = _lobes(seed + 1, [0, 12, 23, 36, 48, 61, 72, 84, 96, 109, 120, 133, 144, 157, 168, 181, 192], 3.5, 5.5, 1.5)
    mask = (ys >= NORTH_AT - rise[None, :]) & (ys < BAND - 6)
    north = _bordered(_leaves(mask, seed + 2, 1), 0)
    rows, cols = np.mgrid[0:LONG, 0:SIDE]
    sides = {}
    for name, side in (("west", -1), ("east", 1)):
        out = _lobes(seed + 4 + side, [0, 13, 24, 37, 48, 60, 72, 85, 96, 108, 120, 132, 144, 157, 168, 180, 192], 3.5, 6.0, 1.5)
        mask = (cols - SIDE // 2) * side - (side < 0) < out[:, None]
        mask &= (cols - SIDE // 2) * side > -8
        sides[name] = _bordered(_leaves(mask, seed + 6 + side), 2 if side > 0 else 0, side)
    corners = {}
    for name, side, down in (("southwest", -1, 1), ("southeast", 1, 1), ("northwest", -1, -1), ("northeast", 1, -1)):
        ys, xs = np.mgrid[0:BAND, 0:SIDE].astype(float)
        u, v = (xs - SIDE / 2 + 0.5) * side, (ys - (SOUTH_AT if down > 0 else NORTH_AT) + 0.5) * down
        out, over, radius = 5.0, 6.0 if down > 0 else 4.0, 7.0
        du, dv = u - (out - radius), v - (over - radius)
        gap = np.where((du > 0) & (dv > 0), radius - np.hypot(du, dv), np.minimum(out - u, over - v))
        mask = (gap > 0) & (u > -9) & (v > -9)
        corners[name] = _bordered(_leaves(mask, seed + 20 + side + 3 * down), 4 if down > 0 else 0)
    return dict(field=_tinted(base, LEAF), south=south, north=north, **sides, **corners)


def _bordered(index, drop, side=0):
    """A folhagem de uma beira: o tom mais escuro em volta das folhas e a sombra na face."""
    solid = index >= 0
    ring = np.zeros(solid.shape, bool)
    for dy, dx in ((1, 0), (0, 1), (0, -1), (-1, 0)):
        ring |= shift(solid, dy, dx)
    index = np.where(ring & ~solid, 0, index)
    image = _tinted(index, LEAF)
    return _shaded(image, palette.ramp("moss_wall")[0], drop, side) if drop else image


COVERS = {"kennel": roof, "moss": planter, "ice": snow}


def edges(pieces):
    """As peças menos o miolo, na ordem em que BlockCover as procura: a faixa do sul, a do norte, os
    quatro remates numa linha e as duas dos lados, em pé."""
    out = _sheet(2 * LONG, LONG)
    out[:BAND] = pieces["south"]
    out[BAND : 2 * BAND] = pieces["north"]
    for i, name in enumerate(("southwest", "southeast", "northwest", "northeast")):
        out[2 * BAND : 3 * BAND, i * SIDE : (i + 1) * SIDE] = pieces[name]
    for i, name in enumerate(("west", "east")):
        out[3 * BAND : 3 * BAND + LONG, i * SIDE : (i + 1) * SIDE] = pieces[name]
    return out
