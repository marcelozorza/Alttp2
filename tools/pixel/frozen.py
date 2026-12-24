"""O gelo: a chapa lisa, em que o Giorgino escorrega, e os blocos que fecham
passagem.

A chapa se repete a cada oito casas, e a neve se junta na beirada dela, de
contorno solto. A neve cobre a quina das casas, então o campo de gelo parece um
lago e não um retângulo. O jogo monta a beirada por quartos de casa
(mechanics/ice_field.gd).
"""

import math

import numpy as np

from . import fx, palette
from .blocks import FACE, block_frame, inked
from .ground import T, Rng, despeckle, fbm, paint, relief, voronoi
from .track import shift

SIDE = 8 * T
# A neve: quanto passa para fora do gelo e quanto entra nele, em média, a folga
# em volta das peças e o tamanho em que as beiradas retas se repetem.
OUT, IN = 6.0, 9.0
MARGIN = 12
RUN = 4 * T
# Raio da quina do lago.
CORNER = 16.0


def _fissures(shape, rng, starts, pull=0.0, forks=0.045):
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


# Feixes de reflexo: onde passam, meia largura e força.
SHEEN = ((22, 15, 1.3), (47, 3, 1.4), (118, 9, 1.0), (176, 22, 1.5), (208, 4, 1.4), (218, 1, 1.4), (292, 12, 1.2), (314, 2, 1.2), (352, 5, 1.0))


def _sheet(side, seed):
    """Lago congelado que se repete sem emenda: placas um pouco inclinadas, que
    quebram os reflexos onde duas se encontram, e a água funda por baixo."""
    shape = (side, side)
    y, x = np.mgrid[0:side, 0:side]
    rng = Rng(seed + 60)
    warp = fbm(shape, 14, seed + 2, 2) - 0.5
    labels, gap = voronoi(shape, (5, 4), seed + 5, 1.15)
    bend = lambda a: np.round(a * 14).astype(int)
    bent = (y + bend(warp)) % side, (x + bend(np.roll(warp, 97, 0))) % side
    labels, gap = labels[bent], gap[bent]
    count = labels.max() + 1
    tilt, slip = rng.rand(count) - 0.5, rng.rand(count) * 90
    value = 3.25 + tilt[labels] * 0.7 + (fbm(shape, 40, seed + 3, 2) - 0.5) * 0.8
    value -= fx.ease(fbm(shape, 4, seed, 4) + warp * 0.10, 0.46, 0.68) * 1.5
    run = (x + y + warp * 16 + slip[labels]) % side
    along = fbm(shape, 5, seed + 21, 2)
    for k, (at, half, power) in enumerate(SHEEN):
        away = np.abs((run - at + side / 2) % side - side / 2)
        reach = fx.ease(np.roll(along, k * 61, 1), 0.36, 0.62)
        value += power * fx.ease(half * (0.5 + 0.5 * reach) - away, -0.5, 2.5) * reach
    index = despeckle(np.clip(np.floor(value), 0, 5).astype(int))
    lift = lambda at, up: index.__setitem__(at, np.clip(index[at] + up, 0, 6))
    # Emendas das placas e rachaduras: fio claro com a sombra logo abaixo.
    seam = (gap < 0.8) & (fbm(shape, 9, seed + 31, 2) > 0.42)
    turn = Rng(seed + 40)
    starts = [(turn.rand() * side, turn.rand() * side, turn.rand() * math.tau, 60 * (0.6 + 0.6 * turn.rand())) for _ in range(7)]
    mark = _fissures(shape, turn, starts)
    line = seam | (mark > 0)
    lift(np.roll(line, 1, 0) & ~line, -1)
    lift(line, np.where(seam, 2, np.where(mark > 0.55, 3, 1))[line])
    for _ in range(80):  # Riscos finos na diagonal.
        step = np.arange(rng.randint(4, 16))
        top, left = rng.randint(0, side, 2)
        lift(((top - step) % side, (left + step) % side), 1)
    for _ in range(60):  # Bolhas presas.
        top, left = rng.randint(0, side, 2)
        lift((top, left), 2)
        lift(((top + 1) % side, left), -1)
    return paint(index, "frost")


def _snow(deep, run, seed, solid=None):
    """A neve de uma beirada. deep é a distância para dentro do gelo e run anda
    ao longo dela. Ela só incha no meio de cada meia casa, para casar com a peça
    do lado, seja qual for. solid é o que ela cobre de todo jeito."""
    shape = deep.shape
    swell = 0.4 + 0.6 * np.sin(math.pi * run / (T / 2)) ** 2
    lump = lambda salt, size: ((fbm((1, RUN), (1, 11), seed + salt, 2)[0] - 0.5) * 2 * size)[run.astype(int) % RUN] * swell
    out, reach = OUT + lump(0, 7.0), IN + lump(9, 11.0)
    snow = (deep > -out) & (deep < reach)
    if solid is not None:
        snow |= solid & (deep < reach)
    image = np.zeros(shape + (4,), np.uint8)

    def put(mask, name, tone, alpha=255):
        image[mask, :3] = palette.ramp(name)[tone]
        image[mask, 3] = alpha

    # Geada que se espalha sobre o gelo, cada vez mais rala.
    speck = fbm(shape, tuple(s // 4 for s in shape), seed + 3, 2)
    put((deep >= reach) & (speck > 0.46 + (deep - reach) * 0.028), "frost", 5, 150)
    # A sombra da neve, no gelo e no chão de fora.
    put(shift(snow, 2) & ~snow & (deep > 0), "frost", 1)
    put((shift(snow, 2, 1) | shift(snow, 1)) & ~snow & (deep <= 0), "ice_floor", 0, 130)
    round_ = np.sin(math.pi * np.clip((deep + out) / (out + reach), 0, 1)) ** 0.7
    grain = fbm(shape, tuple(s // 10 for s in shape), seed + 5, 2)
    value = 5.35 + relief(round_ * 7 + grain * 3, 0.9, wrap_y=False) + (grain - 0.5) * 0.9
    index = despeckle(np.clip(np.floor(value), 3, 6).astype(int))
    colors = np.array(palette.ramp("ice_floor"), np.uint8)
    image[snow, :3] = colors[index[snow]]
    image[snow, 3] = 255
    put(snow & ~shift(snow, 1), "frost", 6)
    return image


def _rims():
    """As beiradas retas de cima e de baixo, as dos lados, as quinas de fora e as
    de dentro, cada grupo em volta de uma casa com a folga."""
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
    inner = np.hypot(T / 2 - np.abs(x), T / 2 - np.abs(y))
    corners = _snow(outer, turn, 74, cell)
    hollows = _snow(np.where(cell, inner, 99.0), turn, 75)
    return along, down, corners, hollows


def ice_floor():
    """A chapa, de 8 por 8 casas, e as peças da beirada na coluna do lado."""
    out = np.zeros((SIDE, SIDE + RUN, 4), np.uint8)
    out[:, :SIDE] = _sheet(SIDE, 7)
    along, down, corners, hollows = _rims()
    wide = along.shape[0]
    for piece, left, top in ((along, 0, 0), (down, 0, wide), (corners, wide, wide), (hollows, wide, 2 * wide)):
        out[top : top + piece.shape[0], SIDE + left : SIDE + left + piece.shape[1]] = piece
    return out


# Os blocos: rampa, tom do topo e tons da face, no alto e no pé.
BLOCKS = {
    "common": ("ice", 4.35, 3.7, 2.3),
    "thick": ("blue", 4.35, 3.2, 1.6),
    "eternal": ("blue", 2.7, 1.75, 0.35),
}


def block(kind, w, h):
    """Bloco de gelo de w por h casas. common é o comum, claro. thick é azul e
    tem uma capa de neve. eternal é quase preto, com veios que brilham."""
    ramp, top, high, low = BLOCKS[kind]
    seed = 5 + w * 7 + h * 13
    mask, x, y, line = block_frame(w, h, 5)
    shape, face = mask.shape, y >= line
    # Facetas grandes, umas mais fundas que as outras, e a luz que some no pé.
    labels, gap = voronoi(shape, max(3, 2 * w * h + 1), seed, 0.8)
    wave = fbm(shape, 5, seed + 2, 2) - 0.5
    value = np.where(face, high + (low - high) * np.clip((y - line) / FACE + wave * 0.5, 0, 1), top)
    value += (Rng(seed + 1).rand(labels.max() + 1)[labels] - 0.5) * 0.8
    # Reflexos na diagonal, que quebram na quina entre o topo e a face.
    slant = (x + (y - line) * 0.9 + 9 * face) % 82
    reach = fbm(shape, 4, seed + 6, 2)
    value += 0.9 * ((slant < 9) & (reach > 0.36) | (slant > 12) & (slant < 15) & (reach > 0.42))
    index = despeckle(np.clip(np.floor(value), 0, 5).astype(int))
    lift = lambda at, up: index.__setitem__(at, index[at] + up)
    # As emendas das facetas aparecem só em parte do caminho.
    seam = (gap < 1.0) & (fbm(shape, 7, seed + 31, 2) > 0.44)
    lift(np.roll(seam, 1, 0) & ~seam, -1)
    lift(seam, 1)
    # A luz pega as quinas do alto e da esquerda.
    lift((y == line) | (y == line + 1) & (fbm((1, shape[1]), (1, 9), seed + 8, 2)[0][x] > 0.42), 1)
    lift((y == line) | (y == 0) | (x < 2), 1)
    lift(x > shape[1] - 4, -1)
    lift(y > shape[0] - 4, -1)
    image = paint(np.clip(index, 0, len(palette.RAMPS[ramp]) - 1), ramp)
    if kind == "eternal":
        _veins(image, seed + 71, w)
    if kind == "thick":
        _snow_cap(image, x, y, line, seed + 20)
    image[~mask, 3] = 0
    return inked(image)


def _spread(mask, steps=1):
    for _ in range(steps):
        mask = mask | shift(mask, 1) | shift(mask, -1) | shift(mask, 0, 1) | shift(mask, 0, -1)
    return mask


def _veins(image, seed, w):
    """Veios brancos que sobem do pé do bloco e acendem o gelo em volta."""
    tall, wide = image.shape[:2]
    rng, room = Rng(seed), 20
    roots = np.linspace(0.16, 0.84, w + 1) + (rng.rand(w + 1) - 0.5) * 0.12
    starts = [
        (room + tall - 2, room + wide * at, (0.5 - at) * 0.7 - math.pi / 2, tall * (0.75 + 0.45 * rng.rand())) for at in roots
    ]
    mark = _fissures((tall + 2 * room, wide + 2 * room), rng, starts, 1.0, 0.028)[room:-room, room:-room]
    colors = np.array(palette.ramp("blue"), np.uint8)
    core = mark > 0
    glow = _spread(core, 3)
    for tone in (3, 2, 1, 0):
        image[glow & (image[..., :3] == colors[tone]).all(-1), :3] = colors[tone + 1]
    image[(shift(core, 0, 1) | shift(core, 1)) & ~core, :3] = colors[4]
    image[shift(mark > 0.7, 0, 1), :3] = colors[5]
    image[core, :3] = colors[np.where(mark > 0.45, 6, 5)[core]]


def _snow_cap(image, x, y, line, seed):
    """A neve em cima do bloco: junta na beira, deixa o gelo à vista no meio e
    escorre pela face em pingentes."""
    tall, wide = shape = image.shape[:2]
    rng = Rng(seed)
    drip, at = np.zeros(wide), 0
    while at < wide:
        size = min(rng.randint(6, 15), wide - at)
        u = (np.arange(size) + 0.5) / size * 2 - 1
        drip[at : at + size] = rng.randint(3, 16) * np.sqrt(1 - u * u)
        at += size
    # Distância da beira do topo, arredondada nos cantos.
    away = np.stack([x, wide - 1 - x, y, np.maximum(line - y, 0)]).astype(float)
    away = -6.0 * np.log(np.exp(-away / 6.0).sum(axis=0))
    rough = fbm(shape, (6, 3 + wide // 24), seed + 3, 2)
    # Os montes nascem na beira e avançam para o meio. Soltos, pareceriam um desenho.
    heap = fx.ease(fbm(shape, (3, 2 + wide // 40), seed + 13, 2), 0.45, 0.80) * min(15.0, wide / 8)
    snow = np.where(y < line, (away < 4 + rough * 9 + heap) | (line < 24), y - line < 2 + drip[x])
    # A neve incha no meio e afina na beirada.
    swell = 6.0 - sum(_spread(~snow, step) for step in range(1, 7))
    grain = fbm(shape, tuple(s // 9 for s in shape), seed + 5, 2)
    value = 5.95 + relief(swell * 0.9 + grain * 4.0, 0.8, wrap_y=False) - np.where(y >= line, 0.55, 0.0)
    index = despeckle(np.clip(np.floor(value), 3, 6).astype(int))
    index[snow & ~shift(snow, -1) & (y >= line)] = 4
    image[shift(snow, 2) & ~snow, :3] = palette.ramp("blue")[3]
    image[shift(snow, 2) & ~snow & (y >= line), :3] = palette.ramp("blue")[1]
    image[snow, :3] = np.array(palette.ramp("ice_floor"), np.uint8)[index[snow]]
    image[snow & ~shift(snow, 1), :3] = palette.ramp("frost")[6]
