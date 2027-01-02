"""Superfícies do cenário: relevo, luz e paleta.

Cada chão ou parede nasce como um mapa de altura que se repete sem emenda. A
luz é a mesma dos personagens, do alto e da esquerda, e o resultado é reduzido
aos tons de uma rampa da paleta.
"""

import numpy as np

from . import fx, palette

T = 48
# O pontilhado de 4 por 4 com que um tom vira outro (stipple).
DOTS = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


class Rng(np.random.RandomState):
    pass


class Area:
    """Um pedaço de chão que se repete sem emenda, em casas. As medidas dos
    desenhos são as que valeriam num quadrado de 4 casas de lado, e cells e
    amount as levam para o tamanho do pedaço."""

    def __init__(self, rows=4, columns=4):
        self.rows, self.columns = rows, columns
        self.shape = (rows * T, columns * T)

    def cells(self, down, across=None):
        across = across or down
        return max(1, round(down * self.rows / 4)), max(1, round(across * self.columns / 4))

    def amount(self, count):
        return round(count * self.rows * self.columns / 16)

    def grid(self):
        return np.mgrid[0 : self.shape[0], 0 : self.shape[1]]


def noise(shape, cells, seed):
    """Ruído suave que se repete nas bordas, de 0 a 1. cells é (linhas, colunas)."""
    h, w = shape
    ch, cw = cells if isinstance(cells, tuple) else (cells, cells)
    grid = Rng(seed).rand(ch, cw)
    y = np.arange(h) * ch / h
    x = np.arange(w) * cw / w
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    y1, x1 = (y0 + 1) % ch, (x0 + 1) % cw
    a = grid[np.ix_(y0, x0)] * (1 - fx) + grid[np.ix_(y0, x1)] * fx
    b = grid[np.ix_(y1, x0)] * (1 - fx) + grid[np.ix_(y1, x1)] * fx
    return a * (1 - fy[:, None]) + b * fy[:, None]


def fbm(shape, cells, seed, octaves=3):
    total, weight, out = 0.0, 1.0, np.zeros(shape)
    ch, cw = cells if isinstance(cells, tuple) else (cells, cells)
    for i in range(octaves):
        out += noise(shape, (ch * 2**i, cw * 2**i), seed + i * 17) * weight
        total += weight
        weight *= 0.5
    return out / total


def edge_distance(labels, limit=8):
    """Distância de cada pixel à borda da própria peça, com emenda."""
    distance = np.full(labels.shape, limit, float)
    for step in range(limit - 1, -1, -1):
        for dy in range(-step - 1, step + 2):
            for dx in range(-step - 1, step + 2):
                if max(abs(dy), abs(dx)) != step + 1:
                    continue
                if abs(dy) + abs(dx) > (step + 1) * 1.6:
                    continue
                other = np.roll(labels, (dy, dx), (0, 1)) != labels
                distance[other] = np.minimum(distance[other], step)
    return distance


def bevel(labels, width=3.0):
    """Altura do chanfro das peças, de 0 na junta a 1, e a distância à junta."""
    distance = edge_distance(labels, 5)
    return np.minimum(distance, width) / width, distance


def slabs(shape, seed, unit=24, big=0.45, wobble=0.0):
    """Lajes retangulares de tamanhos variados numa malha que se repete."""
    h, w = shape
    rows, cols = h // unit, w // unit
    rng = Rng(seed)
    grid = -np.ones((rows, cols), int)
    count = 0
    order = [(r, c) for r in range(rows) for c in range(cols)]
    for r, c in order:
        if grid[r, c] >= 0:
            continue
        options = [(1, 1)]
        if rng.rand() < big:
            options = [(2, 2), (1, 2), (2, 1), (2, 3), (3, 2)]
            rng.shuffle(options)
            options.append((1, 1))
        for rh, cw in options:
            cells = [((r + i) % rows, (c + j) % cols) for i in range(rh) for j in range(cw)]
            if all(grid[a, b] < 0 for a, b in cells):
                for a, b in cells:
                    grid[a, b] = count
                break
        count += 1
    y, x = np.mgrid[0:h, 0:w]
    if wobble:
        y = (y + np.round((fbm(shape, 8, seed + 5) - 0.5) * wobble * 2)).astype(int) % h
        x = (x + np.round((fbm(shape, 8, seed + 9) - 0.5) * wobble * 2)).astype(int) % w
    return grid[(y // unit) % rows, (x // unit) % cols]


def bricks(shape, seed, height=12, length=24, jitter=4, wobble=0.0):
    """Fiadas de tijolo com emenda. Devolve o número de cada tijolo."""
    h, w = shape
    rng = Rng(seed)
    y, x = np.mgrid[0:h, 0:w]
    if wobble:
        y = (y + np.round((fbm(shape, (max(2, h // 12), w // 12), seed + 5) - 0.5) * wobble * 2)).astype(int) % h
        x = (x + np.round((fbm(shape, (max(2, h // 12), w // 12), seed + 9) - 0.5) * wobble * 2)).astype(int) % w
    labels = np.zeros(shape, int)
    for row in range(h // height):
        joints = []
        at = (row % 2) * length // 2
        while at < w + (row % 2) * length // 2 - length // 2:
            joints.append((at + rng.randint(-jitter, jitter + 1)) % w)
            at += length
        joints = np.array(sorted(set(joints)))
        index = np.searchsorted(joints, np.arange(w), side="right") % len(joints)
        mask = (y // height) == row
        labels[mask] = row * 100 + index[x[mask]]
    return labels


def voronoi(shape, count, seed, squash=1.0):
    """Pedras irregulares: a semente mais próxima, com emenda. count é o total
    de pedras, numa malha quadrada, ou (linhas, colunas)."""
    h, w = shape
    side = int(round(count**0.5)) if not isinstance(count, tuple) else 0
    rows, cols = (side, side) if side else count
    jitter = Rng(seed).rand(rows * cols, 2).reshape(rows, cols, 2) * 0.9
    high, wide = h / rows, w / cols
    y, x = np.mgrid[0:h, 0:w]
    row, col = (y / high).astype(int), (x / wide).astype(int)
    best, second = np.full(shape, 1e9), np.full(shape, 1e9)
    labels = np.zeros(shape, int)
    # A semente mais próxima e a segunda ficam a no máximo esta distância, o
    # que diz quantas casas da malha em volta é preciso olhar.
    tall = high * squash
    limit = min(np.hypot(1.5 * tall, wide), np.hypot(tall, 1.5 * wide))
    for i in _around(rows, limit / tall):
        for j in _around(cols, limit / wide):
            r, c = row + i, col + j
            spot = jitter[r % rows, c % cols]
            d = np.hypot((y - (r + spot[..., 0]) * high) * squash, x - (c + spot[..., 1]) * wide)
            closer = d < best
            second = np.where(closer, best, np.minimum(second, d))
            labels[closer] = ((r % rows) * cols + c % cols)[closer]
            best = np.where(closer, d, best)
    return labels, second - best


def _around(count, reach):
    reach = int(np.ceil(reach))
    return range(-reach, reach + 1) if 2 * reach + 1 <= count else range(-((count - 1) // 2), count // 2 + 1)


def per_label(labels, seed, low=0.0, high=1.0):
    values = Rng(seed).rand(labels.max() + 1) * (high - low) + low
    return values[labels]


def stipple(shape):
    """O pontilhado num pedaço de chão: a partir de que força, de 0 a 1, cada pixel passa para o
    tom seguinte."""
    h, w = shape
    return np.tile(DOTS, (h // 4 + 1, w // 4 + 1))[:h, :w]


def even_out(value, labels):
    """O valor médio de cada peça, para a peça inteira ter um tom só."""
    total = np.bincount(labels.ravel(), value.ravel())
    return (total / np.maximum(np.bincount(labels.ravel()), 1))[labels]


def relief(height, strength=1.0, wrap_y=True):
    """Quanto a luz clareia ou escurece cada ponto do relevo."""
    left = height - np.roll(height, 1, 1)
    right = np.roll(height, -1, 1) - height
    up = height - np.roll(height, 1, 0)
    down = np.roll(height, -1, 0) - height
    if not wrap_y:
        up[0] = 0
        down[-1] = 0
    dx, dy = (left + right) * 0.5, (up + down) * 0.5
    return (dx * 0.52 + dy * 0.86) * strength


def quantize(value, name, low=None, high=None):
    """Valor de 0 a 1 para os índices da rampa, sem pixel solto."""
    steps = len(palette.RAMPS[name])
    index = np.clip(np.floor(value * steps), low or 0, steps - 1 if high is None else high).astype(int)
    return despeckle(index)


def despeckle(index):
    near = np.stack([np.roll(index, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))])
    alone = (near != index).all(axis=0)
    fixed = np.sort(near, axis=0)[1]
    return np.where(alone, fixed, index)


def paint(index, name):
    colors = np.array(palette.ramp(name), np.uint8)
    out = np.zeros(index.shape + (4,), np.uint8)
    out[..., :3] = colors[index]
    out[..., 3] = 255
    return out


def over(base, layer, at=(0, 0)):
    """Cola layer em base, com o canto de cima e da esquerda em at (y, x)."""
    y, x = at
    part = base[y : y + layer.shape[0], x : x + layer.shape[1]]
    part[:] = fx.over(part, layer)
    return base
