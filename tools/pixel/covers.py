"""O que cobre o bloco solto nos temas em que o topo dele não é de laje: o telhado de casinha do canil,
a hera das ruínas e o monte de neve da geleira. Com laje, o topo parecia uma saleta sem porta, e no
canil há chão alto de verdade, com baú em cima. A cobertura passa da quina e cai por cima da face do
sul, e nada em que se pisa transborda.

Cada uma são nove peças: o miolo, que se repete a cada quatro casas, uma faixa para cada lado e um
remate para cada quina. Assim ela serve a um bloco de qualquer tamanho e recorte
(world/block_cover.gd).
"""

import numpy as np

from . import palette
from .foliage import LEAVES
from .ground import T, Rng
from .masonry import S4, shift

LONG = 4 * T
# As faixas do norte e do sul têm BAND de altura, as dos lados, SIDE de largura, e os remates, os
# dois. A quina do bloco fica no meio de SIDE e a tantos pixels do alto das peças do sul e das do norte.
BAND, SIDE = 36, 24
SOUTH_AT, NORTH_AT = 18, 8
# Os lados e as quinas: o nome da peça, para que lado ela vira e, nas quinas, se é a do sul.
SIDES = (("west", -1), ("east", 1))
CORNERS = (("southwest", -1, 1), ("southeast", 1, 1), ("northwest", -1, -1), ("northeast", 1, -1))
# O quanto a sombra da beira escurece a face, e a do beiral, que passa mais dela.
SHADE, DEEP_SHADE = 118, 150


def _sheet(height, width):
    return np.zeros((height, width, 4), np.uint8)


def _put(image, mask, color, alpha=255):
    image[mask] = (*color, alpha)


def _tinted(index, ramp):
    """Um tom da rampa em cada ponto, e nada onde o índice é negativo."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    image = _sheet(*index.shape)
    image[..., :3] = colors[np.clip(index, 0, len(colors) - 1)]
    image[..., 3] = np.where(index < 0, 0, 255)
    return image


def _shaded(image, ramp, drop, side=0, force=SHADE):
    """A sombra que a beira deixa na parede, no tom mais escuro dela, embaixo do que já está na peça."""
    solid = image[..., 3] > 0
    cast = np.zeros(solid.shape, bool)
    for step in range(1, drop + 1):
        cast |= shift(solid, step, round(side * step / drop))
    _put(image, cast & ~solid, palette.ramp(ramp)[0], force)
    return image


# ---------------------------------------------------------------- o telhado

ROOF, WOOD, BONE = "wine", "kennel_wall", "bone"
TILE, ROW = 16, 12
# Quanto falta da ponta redonda da telha em cada coluna.
TIP = np.array([5, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 5])
# O beiral passa EAVE da face do sul. A água do norte aparece curta, e a cumeeira fica a SLOPE da beira.
EAVE, SLOPE = 6, 12
# Os tons da cumeeira, do alto ao pé, e o comprimento de cada peça dela.
CREST, SPAN = (0, 3, 4, 3, 2, 2, 1, 0), 24
# Os tons da tabeira, a tábua ao longo da beira de cada lado, de oeste para leste, e as juntas dela.
VERGES = {-1: (0, 5, 4, 4, 3, 1), 1: (1, 4, 3, 3, 2, 0)}
SEAMS = (31, 127)


def _shingle(y, x, seed, row):
    """O tom de um ponto do telhado. row é a fileira, contada do alto, e y, a altura nela."""
    tile, i = divmod((x + row % 2 * (TILE // 2)) % LONG, TILE)
    left = ROW - TIP[i] - 1 - y
    draw = Rng(seed + row * 37 + tile).rand()
    base = 3 if draw < 0.74 else 2 if draw < 0.93 else 4
    if left < 0:
        return 0
    if left == 0 or i == 0:
        return 1
    if y < 3 - (4 < i < 12):
        return base - 1
    # A luz pega a ponta de cada telha, mais à esquerda.
    return base + (base < 4 and (left == 1 and 2 < i < 9 or left == 2 and 2 < i < 6))


def _roof_field(seed):
    """As fileiras acabam na altura do beiral, que cai sempre no mesmo ponto da casa."""
    rows = [(y - EAVE + ROW // 3) % LONG for y in range(LONG)]
    index = [[_shingle(y % ROW, x, seed, y // ROW) for x in range(LONG)] for y in rows]
    return _tinted(np.array(index), ROOF)


def _eave(seed):
    """A última fileira, com a ponta de cada telha solta por cima da face, no contorno mais escuro."""
    index = np.full((BAND, LONG), -1)
    top = SOUTH_AT + EAVE - ROW
    for y in range(ROW):
        for x in range(LONG):
            tone = _shingle(y, x, seed + 900, 0)
            index[top + y, x] = tone if tone or y < ROW - 4 else -1
    solid = index >= 0
    index[solid & ~shift(solid, -1, 0)] = 0
    return _shaded(_tinted(index, ROOF), WOOD, 5, force=DEEP_SHADE)


def _north_slope(seed):
    """A água do norte, em duas fileiras curtas e no escuro com a ponta para o norte, e a cumeeira, em
    peças cor de osso, com a sombra dela na água do sul."""
    index = np.full((BAND, LONG), -1)
    draws = Rng(seed + 5).rand(2, LONG // TILE)
    for row, (start, high) in enumerate(((NORTH_AT - 3, 8), (NORTH_AT + 5, 7))):
        for x in range(LONG):
            tile, i = divmod((x + row * (TILE // 2)) % LONG, TILE)
            for y in range(high):
                deep = y - max(TIP[i] - 1, 0)
                if deep < 0:
                    tone = 0 if row else -1
                elif deep == 0 or i == 0:
                    tone = 1
                else:
                    tone = (2 if draws[row, tile] < 0.75 else 3) - (y > high - 3)
                index[start + y, x] = tone
    image, bone = _tinted(index, ROOF), palette.ramp(BONE)
    top = NORTH_AT + SLOPE
    for y, tone in enumerate(CREST):
        image[top + y] = (*bone[tone], 255)
    image[top + 1 : top + 7, ::SPAN, :3] = bone[1]
    image[top + 1 : top + 4, 1::SPAN, :3] = bone[4]
    image[top + 4 : top + 7, 1::SPAN, :3] = bone[3]
    for y in range(3):
        image[top + len(CREST) + y] = (*palette.ramp(ROOF)[0], DEEP_SHADE - y * 30)
    return image


def _verge(side):
    image, wood = _sheet(LONG, SIDE), palette.ramp(WOOD)
    left = SIDE // 2 - (4 if side < 0 else 2)
    for i, tone in enumerate(VERGES[side]):
        image[:, left + i] = (*wood[tone], 255)
    for y in SEAMS:
        image[y, left + 1 : left + 5, :3] = wood[1]
        image[y + 1, left + 1 : left + 5, :3] = wood[VERGES[side][1]]
    if side > 0:
        for i in range(3):
            image[:, left + 6 + i] = (*wood[0], SHADE - i * 20)
    return image


def _roof_corner(side, down):
    """A ponta da tabeira. A do norte leva também a da cumeeira."""
    image, plain = _sheet(BAND, SIDE), _verge(side)[SEAMS[0] + 2 :][:BAND]
    end = SOUTH_AT + EAVE if down > 0 else NORTH_AT - 4
    rows = np.s_[: end + 1] if down > 0 else np.s_[end:]
    image[rows] = plain[rows]
    image[end, plain[end, :, 3] == 255, :3] = palette.ramp(WOOD)[0]
    if down > 0:
        return _shaded(image, WOOD, 4, force=DEEP_SHADE)
    return _knob(image, NORTH_AT + SLOPE + 3, SIDE // 2 + 2 * side, side)


def _knob(image, y, x, side):
    """A ponta da cumeeira, com os dois nós de um osso."""
    bone = np.array(palette.ramp(BONE), np.uint8)
    ys, xs = np.mgrid[0:BAND, 0:SIDE]
    ends, light = np.zeros(ys.shape, bool), np.zeros(ys.shape)
    for top in (y - 3, y + 4):
        ends |= np.hypot(ys - top, xs - x - side * 2) < 4.4
        light = np.maximum(light, 1 - np.hypot(ys - top + 1.5, xs - x - side * 2 + 1.2) / 5.0)
    neck = (ys >= y - 2) & (ys < y + 4) & ((x - xs) * side >= -2) & ~ends
    body = ends | neck
    rim = shift(body, 1, 0) | shift(body, -1, 0) | shift(body, 0, 1) | shift(body, 0, -1)
    # Para dentro, o contorno é o da faixa.
    _put(image, rim & ~body & ((x - xs) * side <= 8), bone[0])
    tones = np.where(ends, np.clip(np.round(light * 5.2), 1, 4).astype(int), 0)
    for row, tone in enumerate((4, 3, 3, 2, 2, 1)):
        tones[neck & (ys == y - 2 + row)] = tone
    image[body, :3], image[body, 3] = bone[tones[body]], 255
    return image


def roof(seed):
    pieces = dict(field=_roof_field(seed), south=_eave(seed), north=_north_slope(seed))
    pieces.update({name: _verge(side) for name, side in SIDES})
    pieces.update({name: _roof_corner(side, down) for name, side, down in CORNERS})
    return pieces


# ---------------------------------------------------------------- a beira mole


def _lobes(seed, notches, low, high, dip):
    """Quanto a beira passa da quina em cada ponto, em gomos que acabam nos pontos dados."""
    rng = Rng(seed)
    out = np.zeros(LONG)
    for start, end in zip(notches, notches[1:]):
        deep, lean = rng.uniform(low, high), rng.uniform(0.75, 1.3)
        along = (np.arange(end - start) + 0.5) / (end - start)
        out[start:end] = dip + (deep - dip) * np.sin(np.pi * along**lean) ** 0.55
    return np.round(out).astype(int)


def _gaps(lobes, name):
    """A quantos pixels da beira, para dentro, fica cada ponto de uma faixa. Fora dela é negativo."""
    if name in ("south", "north"):
        rows, lobes = np.arange(BAND)[:, None], lobes[None, :]
        return SOUTH_AT + lobes - 1 - rows if name == "south" else rows - NORTH_AT + lobes
    columns, lobes = np.arange(SIDE)[None, :], lobes[:, None]
    return SIDE // 2 + lobes - 1 - columns if name == "east" else columns - SIDE // 2 + lobes


def _bend(side, down, out, over, radius):
    """O mesmo num remate, em que a beira de um lado encontra a do outro num arco: ela passa out do
    lado e over do norte ou do sul. Devolve também se o ponto olha mais para o lado."""
    ys, xs = np.mgrid[0:BAND, 0:SIDE] + 0.5
    across = (xs - SIDE / 2) * side - (out - radius)
    along = (ys - (SOUTH_AT if down > 0 else NORTH_AT)) * down - (over - radius)
    round_off = (across > 0) & (along > 0)
    gap = np.where(round_off, radius - np.hypot(across, along), radius - np.maximum(across, along))
    return gap, across * (side > 0) > along * (down > 0)


# ---------------------------------------------------------------- a neve

SNOW = "ice_floor"
# Onde acaba cada gomo da beira do sul, da do norte e das dos lados.
HANGING = (0, 22, 50, 74, 96, 122, 144, 170, 192)
RISING = (0, 30, 58, 96, 120, 156, 192)
BESIDE = (0, 34, 60, 96, 132, 158, 192)
# Os trechos da crista que acendem: o meio e a metade do comprimento.
GLINTS = ((26, 21), (74, 14), (113, 17), (160, 24))
WHITE = palette.ramp("frost")[-1]


def _swell(middle, half, tall):
    """Uma onda baixa ao longo de uma faixa, que afina nas pontas."""
    return tall * (1 - ((np.arange(LONG) - middle) / half) ** 2)


def _snow_field(seed):
    """Neve lisa, com poucas ondas que o vento deixou. Ela tem o tom da neve clara do piso e não passa
    dele."""
    index = np.full(S4, 5)
    rng = Rng(seed + 40)
    ys, xs = np.mgrid[0:LONG, 0:LONG]
    for row in range(6):
        for column in range(2):
            y = row * 32 + rng.uniform(6, 26)
            x = (column + row % 2 * 0.5) * 96 + rng.uniform(-20, 20)
            half, tall, bend = rng.uniform(16, 27), rng.uniform(3.0, 4.6), rng.uniform(-0.006, 0.010)
            along = (xs - x + LONG / 2) % LONG - LONG / 2
            down = (ys - y + LONG / 2) % LONG - LONG / 2 - bend * along**2
            swell = tall * np.clip(1 - (along / half) ** 2, 0, 1)
            index[(swell > 0.5) & (down <= 0) & (down > -swell)] = 6
            index[(swell > tall * 0.35) & (down > 0) & (down <= 1.2) & (along > -half * 0.4)] = 4
    return _tinted(index, SNOW)


def _snow_edge(gap, lit, reach):
    """O tom da neve a tantos pixels da beira, até reach dela. lit marca o lado que a luz pega."""
    bright = np.select([gap < 1, gap < 4], [4, 6], 5)
    dark = np.select([gap < 1, gap < 3, gap < 7], [1, 3, 4], 5)
    return np.where((gap < 0) | (gap > reach), -1, np.where(lit, bright, dark))


def snow(seed):
    pieces = dict(field=_snow_field(seed))
    gap = _gaps(_lobes(seed, HANGING, 5.5, 11.5, 2.5), "south")
    index = _snow_edge(gap, False, BAND)
    # O alto de um ou outro gomo pega a luz.
    for start, end in zip(HANGING[1::3], HANGING[2::3]):
        swell = _swell(start + (end - start) * 0.42, (end - start) * 0.27, 2.6)
        index[(gap >= 8) & (gap < 8 + swell)] = 6
    index[:5] = -1
    pieces["south"] = _shaded(_tinted(index, SNOW), "ice_wall", 4)
    gap = _gaps(_lobes(seed + 1, RISING, 3.0, 5.0, 1.0), "north")
    index = _snow_edge(gap, True, BAND)
    turn = np.arange(LONG) * 2 * np.pi / LONG
    wave = np.round(1.8 * np.sin(turn * 2) + 1.2 * np.sin(turn * 3 + 1))
    crest = np.arange(BAND)[:, None] - (NORTH_AT + 11 + wave)
    index[(gap >= 4) & (crest < 0)] = 6
    index[crest >= 6] = -1
    pieces["north"] = _tinted(index, SNOW)
    # O branco puro fica só na crista. Na prova o monte inteiro era branco e estourava ao lado do piso.
    for middle, half in GLINTS:
        _put(pieces["north"], (crest >= 0) & (crest < _swell(middle, half, 4.0)), WHITE)
    for name, side in SIDES:
        gap = _gaps(_lobes(seed + 2 + side, BESIDE, 3.4, 5.0, 2.6), name)
        pieces[name] = _tinted(_snow_edge(gap, side < 0, 8), SNOW)
        if side > 0:
            _shaded(pieces[name], "ice_wall", 2, 2)
    for name, side, down in CORNERS:
        gap, faces_side = _bend(side, down, 5.0, 9.0 if down > 0 else 4.0, 9.0)
        lit = np.where(faces_side, side < 0, down < 0)
        pieces[name] = _tinted(_snow_edge(gap, lit, 8), SNOW)
        if down > 0:
            _shaded(pieces[name], "ice_wall", 4)
    return pieces


# ---------------------------------------------------------------- a hera

IVY = "moss_wall"
# Os gomos dela são curtos, de um tufo cada.
TUFTS = (0, 12, 25, 35, 48, 61, 71, 84, 96, 107, 120, 133, 144, 156, 169, 179, 192)


def _leaves(mask, seed, lift=0):
    """Hera baixa e fechada, folha a folha, da de trás para a da frente. Cada folha entra inteira ou não
    entra. O desenho emenda de quatro em quatro casas nos lados que têm esse tamanho."""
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
                    top = y + a - len(leaf) // 2
                    if char != "." and (high == LONG or 0 <= top < high):
                        tone[top % high, (x + b - len(line) // 2) % wide] = base + int(char) - 1
    return tone


def _bordered(index, drop=0, side=0):
    """A folhagem de uma beira, com o tom mais escuro em volta das folhas e a sombra na parede."""
    solid = index >= 0
    ring = shift(solid, 1, 0) | shift(solid, -1, 0) | shift(solid, 0, 1) | shift(solid, 0, -1)
    image = _tinted(np.where(ring & ~solid, 0, index), IVY)
    return _shaded(image, IVY, drop, side) if drop else image


def ivy(seed):
    pieces = dict(field=_tinted(np.maximum(_leaves(np.ones(S4, bool), seed), 0), IVY))
    rows = np.arange(BAND)[:, None]
    mask = (_gaps(_lobes(seed, TUFTS, 4.5, 7.5, 2.0), "south") >= 0) & (rows > 5)
    pieces["south"] = _bordered(_leaves(mask, seed + 1), 4)
    mask = (_gaps(_lobes(seed + 1, TUFTS, 3.5, 5.5, 1.5), "north") >= 0) & (rows < BAND - 6)
    pieces["north"] = _bordered(_leaves(mask, seed + 2, 1))
    for name, side in SIDES:
        gap = _gaps(_lobes(seed + 4 + side, TUFTS, 3.5, 6.0, 1.5), name)
        leaves = _leaves((gap >= 0) & (gap < 12), seed + 6 + side)
        pieces[name] = _bordered(leaves, 2 if side > 0 else 0, side)
    for name, side, down in CORNERS:
        gap, _faces = _bend(side, down, 5.0, 6.0 if down > 0 else 4.0, 7.0)
        leaves = _leaves((gap > 0) & (gap < 14), seed + 20 + side + 3 * down)
        pieces[name] = _bordered(leaves, 4 if down > 0 else 0)
    return pieces


COVERS = {"kennel": roof, "moss": ivy, "ice": snow}


def edges(pieces):
    """As peças menos o miolo, onde BlockCover as procura: a faixa do sul, a do norte, os quatro remates
    numa linha e as duas dos lados, em pé."""
    out = _sheet(2 * LONG, LONG)
    out[:BAND], out[BAND : 2 * BAND] = pieces["south"], pieces["north"]
    for i, (name, _side, _down) in enumerate(CORNERS):
        out[2 * BAND : 3 * BAND, i * SIDE : (i + 1) * SIDE] = pieces[name]
    for i, (name, _side) in enumerate(SIDES):
        out[3 * BAND : 3 * BAND + LONG, i * SIDE : (i + 1) * SIDE] = pieces[name]
    return out
