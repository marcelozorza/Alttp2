"""O gelo liso do chão, em que o Giorgino escorrega. O que fecha passagem está em
models/ice.py.

A chapa é funda e lisa, bem mais escura que a neve do piso (themes.floor_ice), para se ver
de relance onde se escorrega. Ela se repete a cada doze casas, e a neve acaba num barranco
baixo na beirada dela, com a sombra toda do lado do lago. A neve cobre a quina das casas,
então o campo de gelo parece um lago e não um retângulo. O jogo monta a beirada por quartos
de casa (mechanics/ice_field.gd).

No moinho não há lago: é o próprio chão de tábuas que congelou. Elas aparecem escuras embaixo do
mesmo gelo, e em vez de neve a beirada tem geada.
"""

import math

import numpy as np
from scipy import ndimage

from . import fx, palette
from .ground import T, Area, Rng, despeckle, fbm, relief, voronoi
from .themes import THEMES
from .track import shift

SIDE = 12 * T
# A neve: quanto passa para fora do gelo e quanto entra nele, em média, a folga
# em volta das peças e o tamanho em que as beiradas retas se repetem.
OUT, IN = 7.0, 8.0
MARGIN = 12
RUN = 4 * T
# Raio das quinas, meia casa: a do lago e a da neve que entra nele.
CORNER = T / 2
# Altura do barranco de neve e a sombra dele no gelo, em pixels.
BANK, CAST = 3, 4
# As cores do lago: a fresta, a chapa, o reflexo, a emenda dentro dele e o fio das rachaduras.
LAKE_TONES = ("#25609f", "#3488c2", "#56b1dc", "#74b7ef", "#93d9ee", "#dcf8fb")
# As das tábuas do moinho embaixo do gelo, da junta ao fio de luz, na chapa e no reflexo. E a
# fresta, a emenda e o fio das rachaduras por cima delas.
BOARDS = ("#181b2e", "#282f4a", "#33406c", "#37608f", "#4d5f8f")
BOARDS_LIT = ("#24406f", "#37608f", "#5283b0", "#5a93c8", "#74a5cb")
BOARD_CRACKS = ("#152750", "#74a5cb", "#9bc5de", "#dcf8fb")
# Raio das quinas do chão que congelou, menor que o do lago.
FROST_CORNER = 15


def fissures(shape, rng, starts, pull=0.0, forks=0.045):
    """Rachaduras que andam tortas, afinam e soltam ramos. starts tem o começo,
    o rumo e o comprimento de cada uma. pull de 1 faz cada desvio partir do rumo
    dela, e forks é a chance de um ramo sair a cada passo. Devolve a força do traço em cada pixel, de 0 a 1."""
    h, w = shape
    mark = np.zeros(shape)
    todo = list(starts)
    while todo:
        y, x, course, left = todo.pop()
        angle, total = course, left
        while left > 0:
            at = int(y) % h, int(x) % w
            mark[at] = max(mark[at], 0.35 + 0.65 * left / total)
            if rng.rand() < 0.10:
                angle += (course - angle) * pull + (rng.rand() - 0.5) * 1.5
            if left > 12 and rng.rand() < forks:
                side = 1 if rng.rand() < 0.5 else -1
                todo.append((y, x, angle + (0.6 + 0.5 * rng.rand()) * side, left * 0.55))
            y += math.sin(angle) * 0.86
            x += math.cos(angle)
            left -= 1
    return mark


# Feixes de reflexo: onde passam e a meia largura. Dois largos, cada um com um fio ao lado.
SHEEN = ((60, 24), (98, 3), (352, 17), (326, 3))


def _sheet(side, seed):
    """Gelo que se repete sem emenda: uma chapa lisa e funda, de um tom só, com o fio onde duas
    placas se encontram, um reflexo largo a cada seis casas, mais ou menos, e as rachaduras.
    Devolve o lugar de cada pixel em LAKE_TONES."""
    shape = (side, side)
    y, x = np.mgrid[0:side, 0:side]
    warp = fbm(shape, 21, seed + 2, 2) - 0.5
    labels, gap = voronoi(shape, (7, 6), seed + 5, 1.15)
    bend = lambda a: np.round(a * 14).astype(int)
    bent = (y + bend(warp)) % side, (x + bend(np.roll(warp, 97, 0))) % side
    labels, gap = labels[bent], gap[bent]
    slip = (Rng(seed + 60).rand(labels.max() + 1) - 0.5) * 60
    index = np.full(shape, 1)
    # Cada placa inclina um pouco para o seu lado, e o reflexo quebra de uma para a outra.
    run = (x + y + slip[labels]) % side
    reach = fbm(shape, 6, seed + 21, 2)
    for at, half in SHEEN:
        away = np.abs((run - at + side / 2) % side - side / 2)
        index[away < half * fx.ease(reach, 0.36, 0.52)] = 2
    index = despeckle(index)
    # As emendas das placas aparecem aqui e ali, e as rachaduras são um fio claro com a
    # parede funda que ele abre logo abaixo.
    seam = (gap < 0.8) & (fbm(shape, 13, seed + 31, 2) > 0.40)
    index[seam] += 1
    turn = Rng(seed + 40)
    starts = []
    for i in range(16):
        top, left = (i // 4 + 0.1 + 0.8 * turn.rand()) * side / 4, (i % 4 + 0.1 + 0.8 * turn.rand()) * side / 4
        long = (170, 40, 70, 120)[(i + i // 4) % 4] * (0.8 + 0.5 * turn.rand())
        starts.append((top, left, turn.rand() * math.tau, long))
    mark = fissures(shape, turn, starts, 0.55, 0.022)
    line = mark > 0
    under = np.roll(line, 1, 0) & ~line
    index[under] = 0
    index[line] = np.where(mark > 0.62, 5, np.where(mark > 0.46, 4, 3))[line]
    for _ in range(60):  # Bolhas presas.
        top, left = turn.randint(0, side, 2)
        if not line[top, left]:
            index[top, left], index[(top + 1) % side, left] = 4, 0
    return index


def _uneven(run, seed, size, lumps):
    """Quanto a beirada sai da reta em cada ponto dela. Ela só incha no meio de cada meia casa,
    para casar com a peça do lado, seja qual for."""
    swell = (0.4 + 0.6 * np.sin(math.pi * run / (T / 2)) ** 2) * lumps
    return ((fbm((1, RUN), (1, 11), seed, 2)[0] - 0.5) * 2 * size)[run.astype(int) % RUN] * swell


def _snow(deep, run, seed, solid=None, lumps=1.0):
    """A neve de uma beirada. deep é a distância para dentro do gelo e run anda
    ao longo dela. solid é o que ela cobre de todo jeito, e lumps é quanto o
    contorno dela é torto."""
    shape = deep.shape
    out, reach = OUT + _uneven(run, seed, 9.0, lumps), IN + _uneven(run, seed + 9, 7.0, lumps)
    snow = (deep > -out) & (deep < reach)
    if solid is not None:
        snow |= solid & (deep < reach)
    image = np.zeros(shape + (4,), np.uint8)
    lake = deep > 0

    def put(mask, name, tone, alpha=255):
        image[mask, :3] = palette.ramp(name)[tone]
        image[mask, 3] = alpha

    # O barranco: a face da neve virada para nós, o fio escuro no pé dela e a sombra no gelo.
    bank = snow.copy()
    for step in range(1, BANK + 1):
        bank |= shift(snow, step)
    bank &= lake | snow
    foot = (shift(bank, 1) | shift(bank, 0, 1) | shift(bank, -1) | shift(bank, 0, -1)) & ~bank & lake
    cast = np.zeros(shape, bool)
    for step in range(1, CAST + 1):
        cast |= shift(bank, step + 1, (step + 1) // 2)
    put(cast & ~bank & lake, "water", 1, 190)
    put(foot, "water", 0)
    put(bank & ~snow, "ice_floor", 3)
    put(bank & ~snow & ~shift(bank, -1), "ice_floor", 2)
    round_ = np.sin(math.pi * np.clip((deep + out) / (out + reach), 0, 1)) ** 0.7
    grain = fbm(shape, tuple(s // 10 for s in shape), seed + 5, 2)
    value = 5.35 + relief(round_ * 7 + grain * 3, 0.9, wrap_y=False) + (grain - 0.5) * 0.9
    index = despeckle(np.clip(np.floor(value), 4, 6).astype(int))
    colors = np.array(palette.ramp("ice_floor"), np.uint8)
    image[snow, :3] = colors[index[snow]]
    image[snow, 3] = 255
    return image


def _needles(seed):
    """As agulhas de uma beirada de geada: onde cada uma começa e acaba, ao longo dela e para
    dentro do gelo, e a meia largura no pé. As compridas têm farpas. Nenhuma passa de uma meia
    casa para a outra, porque a peça do lado pode ser outra."""
    rng, half = Rng(seed), T // 2
    lines = []
    for left in range(0, RUN, half):
        for foot in rng.uniform(1.5, half - 1.5, rng.randint(4, 7)):
            long = 5 + 17 * rng.rand() ** 2.4
            tip = np.clip(foot + rng.uniform(-0.55, 0.55) * long, 1, half - 1)
            lines.append((left + foot, 0, left + tip, long, 1.5))
            for way in (0.35, 0.6) if long > 9 else ():
                at, start = foot + (tip - foot) * way, long * way
                for side in (-3.2, 3.2):
                    barb = np.clip(at + side, 0.5, half - 0.5)
                    lines.append((left + at, start, left + barb, start + 3, 0.7))
    return lines


def _frost(deep, run, seed, solid=None, lumps=1.0):
    """A geada na beirada de um piso que congelou, com os argumentos de _snow: uma crosta fina em
    cima da borda das casas, as agulhas que crescem dela para dentro do gelo e os grãos soltos no
    piso em volta. Ela não tem altura nem sombra."""
    shape = deep.shape
    out, reach = 3.5 + _uneven(run, seed, 5.0, lumps), 3.2 + _uneven(run, seed + 9, 5.0, lumps)
    crust = (deep > -out) & (deep < reach)
    if solid is not None:
        crust |= solid & (deep < reach)
    needles = np.zeros(shape, bool)
    for foot, start, tip, end, half in _needles(seed + 20):
        way = (deep - start) / (end - start)
        aside = np.abs(run % RUN - foot - (tip - foot) * way)
        needles |= (way >= 0) & (way <= 1) & (aside < half * (1 - way) + 0.45)
    # Nas quinas de dentro a conta ao longo da beirada se aperta, e sobra farpa sem agulha.
    groups, _count = ndimage.label(needles | crust, np.ones((3, 3)))
    needles &= np.isin(groups, groups[crust])
    colors = np.array(palette.ramp("ice_floor"), np.uint8)
    image = np.zeros(shape + (4,), np.uint8)

    def put(mask, tone, alpha=255):
        image[mask, :3] = colors[tone]
        image[mask, 3] = alpha

    # O gelo turvo perto da crosta e os grãos, que rareiam para longe dela.
    put((deep > 0) & (deep < reach + 4.5), 3, 120)
    far = 6 + _uneven(run, seed + 31, 9.0, 1.0)
    put((Rng(seed + 40).rand(*shape) < 0.5 * np.clip(1 + (deep + out) / np.maximum(far, 1), 0, 1) ** 1.5) & (deep < 0), 5)
    put(needles, 4)
    put(needles & (deep < reach + 5), 5)
    grain = fbm(shape, tuple(side // 6 for side in shape), seed + 5, 2)
    put(crust, 4)
    put(crust & (grain >= 0.40), 5)
    put(crust & (grain > 0.56), 6)
    return image


def _bent(along, across, corner):
    """Distância para dentro do gelo na quina de dentro, arredondada: along e across contam a
    partir da ponta da casa que não tem gelo, para fora dela."""
    x, y = along + corner - IN, across + corner - IN
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - corner + IN


def _rims(edge, corner):
    """As beiradas retas de cima e de baixo, as dos lados, as quinas de fora, as de dentro e as
    beiradas que chegam a uma quina de dentro, deitadas e em pé, cada grupo em volta de uma casa
    com a folga. edge pinta a beirada, _snow ou _frost, e corner é o raio das quinas."""
    wide = T + 2 * MARGIN
    # Distância da borda da casa, contada dos dois lados, e o lugar ao longo.
    y, x = np.mgrid[0:wide, 0:RUN] + 0.5
    deep = np.minimum(y - MARGIN, wide - MARGIN - y)
    half = y < wide / 2
    along = np.where(half[..., None], edge(deep, x, 70), edge(deep, x, 71))
    y, x = np.mgrid[0:RUN, 0:wide] + 0.5
    deep = np.minimum(x - MARGIN, wide - MARGIN - x)
    half = x < wide / 2
    down = np.where(half[..., None], edge(deep, y, 72), edge(deep, y, 73))
    y, x = np.mgrid[0:wide, 0:wide] + 0.5 - wide / 2
    turn = np.arctan2(np.abs(y), np.abs(x)) / (math.pi / 2) * (T / 2 - 0.01)
    turn += T / 2 * ((x > 0) * 1 + (y > 0) * 2)
    qx, qy = np.abs(x) - (T / 2 - corner), np.abs(y) - (T / 2 - corner)
    outer = corner - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    cell = (np.abs(x) < T / 2) & (np.abs(y) < T / 2)
    corners = edge(outer, turn, 74, cell)
    # A distância até a casa da ponta, que é a que não tem gelo.
    dx, dy = T / 2 - np.abs(x), T / 2 - np.abs(y)
    hollows = edge(_bent(dx, dy, corner), turn, 75, lumps=0.3)
    side = T / 2 * ((x > 0) * 1 + (y > 0) * 2)
    level = edge(_bent(-dx, dy, corner), np.abs(x) + side, 76, lumps=0.3)
    upright = edge(_bent(dx, -dy, corner), np.abs(y) + side, 77, lumps=0.3)
    return along, down, corners, hollows, level, upright


def _laid_out(sheet, rims):
    """A chapa, de 12 por 12 casas, e as peças da beirada na coluna do lado."""
    out = np.zeros((SIDE, SIDE + RUN, 4), np.uint8)
    out[:, :SIDE, :3] = sheet
    out[:, :SIDE, 3] = 255
    along, down, *turns = rims
    wide = along.shape[0]
    places = [(along, 0, 0), (down, 0, wide)] + [(piece, wide, wide * (i + 1)) for i, piece in enumerate(turns)]
    for piece, left, top in places:
        out[top : top + piece.shape[0], SIDE + left : SIDE + left + piece.shape[1]] = piece
    return out


def ice_floor():
    """O lago da geleira, com a neve do piso na beirada."""
    tones = np.array([palette.rgb(color) for color in LAKE_TONES], np.uint8)
    return _laid_out(tones[_sheet(SIDE, 7)], _rims(_snow, CORNER))


def ice_boards():
    """O chão do moinho que congelou, com as fiadas de tábuas na linha das do piso em volta."""
    mill = THEMES["windmill"]
    boards = mill["floor"](mill["f"], mill["seed"], 0.42, Area(12, 12))[..., :3]
    step = (boards[:, :, None] == np.array(palette.ramp(mill["f"]))).all(-1).argmax(-1)
    crack, *lines = [(color,) * len(BOARDS) for color in BOARD_CRACKS]
    tones = np.array([[palette.rgb(color) for color in row] for row in (crack, BOARDS, BOARDS_LIT, *lines)], np.uint8)
    return _laid_out(tones[_sheet(SIDE, 7), np.minimum(step, len(BOARDS) - 1)], _rims(_frost, FROST_CORNER))
