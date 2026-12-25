"""O gelo liso do chão, em que o Giorgino escorrega. O que fecha passagem está em
models/ice.py.

A chapa é funda e lisa, bem mais escura que a neve do piso (themes.floor_ice), para se ver
de relance onde se escorrega. Ela se repete a cada doze casas, e a neve acaba num barranco
baixo na beirada dela, com a sombra toda do lado do lago. A neve cobre a quina das casas,
então o campo de gelo parece um lago e não um retângulo. O jogo monta a beirada por quartos
de casa (mechanics/ice_field.gd).
"""

import math

import numpy as np

from . import fx, palette
from .ground import T, Rng, despeckle, fbm, relief, voronoi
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
    """Lago congelado que se repete sem emenda: uma chapa lisa e funda, de um tom só, com o fio
    onde duas placas se encontram, um reflexo largo a cada seis casas, mais ou menos, e as rachaduras."""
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
    colors = np.array([palette.rgb(color) for color in LAKE_TONES], np.uint8)
    out = np.full(shape + (4,), 255, np.uint8)
    out[..., :3] = colors[index]
    return out


def _snow(deep, run, seed, solid=None, lumps=1.0):
    """A neve de uma beirada. deep é a distância para dentro do gelo e run anda
    ao longo dela. Ela só incha no meio de cada meia casa, para casar com a peça
    do lado, seja qual for. solid é o que ela cobre de todo jeito, e lumps é
    quanto o contorno dela é torto."""
    shape = deep.shape
    swell = (0.4 + 0.6 * np.sin(math.pi * run / (T / 2)) ** 2) * lumps
    lump = lambda salt, size: ((fbm((1, RUN), (1, 11), seed + salt, 2)[0] - 0.5) * 2 * size)[run.astype(int) % RUN] * swell
    out, reach = OUT + lump(0, 9.0), IN + lump(9, 7.0)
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


def _bent(along, across):
    """Distância para dentro do gelo na quina da neve, arredondada: along e across contam a
    partir da ponta da casa que não tem gelo, para fora dela."""
    x, y = along + CORNER - IN, across + CORNER - IN
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - CORNER + IN


def _rims():
    """As beiradas retas de cima e de baixo, as dos lados, as quinas de fora, as de dentro e as
    beiradas que chegam a uma quina de dentro, deitadas e em pé, cada grupo em volta de uma casa
    com a folga."""
    wide = T + 2 * MARGIN
    # Distância da borda da casa, contada dos dois lados, e o lugar ao longo.
    y, x = np.mgrid[0:wide, 0:RUN] + 0.5
    deep = np.minimum(y - MARGIN, wide - MARGIN - y)
    half = y < wide / 2
    along = np.where(half[..., None], _snow(deep, x, 70), _snow(deep, x, 71))
    y, x = np.mgrid[0:RUN, 0:wide] + 0.5
    deep = np.minimum(x - MARGIN, wide - MARGIN - x)
    half = x < wide / 2
    down = np.where(half[..., None], _snow(deep, y, 72), _snow(deep, y, 73))
    y, x = np.mgrid[0:wide, 0:wide] + 0.5 - wide / 2
    turn = np.arctan2(np.abs(y), np.abs(x)) / (math.pi / 2) * (T / 2 - 0.01)
    turn += T / 2 * ((x > 0) * 1 + (y > 0) * 2)
    qx, qy = np.abs(x) - (T / 2 - CORNER), np.abs(y) - (T / 2 - CORNER)
    outer = CORNER - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    cell = (np.abs(x) < T / 2) & (np.abs(y) < T / 2)
    corners = _snow(outer, turn, 74, cell)
    # A distância até a casa da ponta, que é a que não tem gelo.
    dx, dy = T / 2 - np.abs(x), T / 2 - np.abs(y)
    hollows = _snow(_bent(dx, dy), turn, 75, lumps=0.3)
    side = T / 2 * ((x > 0) * 1 + (y > 0) * 2)
    level = _snow(_bent(-dx, dy), np.abs(x) + side, 76, lumps=0.3)
    upright = _snow(_bent(dx, -dy), np.abs(y) + side, 77, lumps=0.3)
    return along, down, corners, hollows, level, upright


def ice_floor():
    """A chapa, de 12 por 12 casas, e as peças da beirada na coluna do lado."""
    out = np.zeros((SIDE, SIDE + RUN, 4), np.uint8)
    out[:, :SIDE] = _sheet(SIDE, 7)
    along, down, *turns = _rims()
    wide = along.shape[0]
    places = [(along, 0, 0), (down, 0, wide)] + [(piece, wide, wide * (i + 1)) for i, piece in enumerate(turns)]
    for piece, left, top in places:
        out[top : top + piece.shape[0], SIDE + left : SIDE + left + piece.shape[1]] = piece
    return out
