"""O pilar das ruínas em que o gorila sobe: um toco de templo solto na sala, com 5 por 4 casas de chão
em cima e 2 casas de face. Ele é alto como o degrau duplo e fala a língua dele, com a fiada
saliente no meio, porque é com a mola forte que se sobe. O alto se lê como chão: o piso das
ruínas, um pouco mais claro, com uma volta de pedras na borda. São dois desenhos, para os quatro
pilares da sala não saírem iguais."""

import numpy as np

from . import foliage, palette, themes
from .ground import T, Area, Rng, bevel, fbm, over, paint, quantize, relief
from .masonry import masonry

COLUMNS, ROWS = 5, 4
TOP = ROWS * T, COLUMNS * T
# A largura da volta de pedras.
COPING = 15
# As pedras de canto da face, de cima para baixo: onde começam e a altura. A fiada saliente passa
# entre a terceira e a quarta.
QUOINS = ((7, 13), (20, 13), (33, 12), (51, 14), (65, 14), (79, 14))
# De cada desenho, a semente, as moitas de musgo, com o centro e o tamanho de cada uma no alto do
# pilar, e as trepadeiras da face, com a coluna, a semente e quanto elas descem do alto.
KINDS = (
    (77, ((8, 10, 30), (234, 16, 22), (226, 186, 34), (20, 188, 24), (118, 4, 16)), ((0, 5, 0), (3, 8, 0), (4, 12, 2))),
    (91, ((232, 8, 32), (6, 60, 20), (14, 184, 32), (150, 190, 20)), ((0, 12, 2), (1, 8, 0), (4, 5, 0))),
)


def _course(rng, length):
    """Uma fiada de pedras de larguras sorteadas: onde cada uma começa e acaba."""
    cuts = [0]
    while cuts[-1] < length - 42:
        cuts.append(cuts[-1] + int(rng.randint(24, 40)))
    return list(zip(cuts, [*cuts[1:], length]))


def _coping(seed):
    """O número de cada pedra da borda, com zero onde é piso."""
    high, wide = TOP
    rng, labels = Rng(seed), np.zeros(TOP, int)
    near, far = slice(0, COPING), slice(-COPING, None)
    stones = [(side, slice(COPING + a, COPING + b)) for side in (near, far) for a, b in _course(rng, wide - 2 * COPING)]
    stones += [(slice(COPING + a, COPING + b), side) for side in (near, far) for a, b in _course(rng, high - 2 * COPING)]
    stones += [(y, x) for y in (near, far) for x in (near, far)]
    for number, place in enumerate(stones, 1):
        labels[place] = number
    return labels


def _paving(floor, laid, seed, mosses):
    """O alto do pilar: o piso, a volta de pedras um dedo mais alta e o musgo nos cantos."""
    colors = np.array(palette.ramp(floor), int)
    image = laid(floor, seed, 0.68, Area(ROWS, COLUMNS))[: TOP[0], : TOP[1]].copy()
    index = ((image[..., None, :3].astype(int) - colors) ** 2).sum(-1).argmin(-1)
    labels = _coping(seed + 3)
    slope, distance = (part[1:-1, 1:-1] for part in bevel(np.pad(labels, 1, constant_values=-1), 2.5))
    grain = fbm(TOP, 24, seed + 5, 3)
    value = 0.70 + Rng(seed + 9).uniform(-0.05, 0.07, labels.max() + 1)[labels]
    value += relief(slope * 2.0 + grain * 1.1, 0.20) + (grain - 0.5) * 0.14 - 0.20 * (distance < 1)
    ring = labels > 0
    # O piso junto da volta fica na sombra dela.
    shade = ~ring & (np.roll(ring, 3, 0) | np.roll(ring, 2, 1))
    index = np.where(ring, quantize(value, floor), np.where(shade, np.maximum(index - 1, 1), index))
    lush = fbm(TOP, 17, seed + 21, 3)
    y, x = np.mgrid[0 : TOP[0], 0 : TOP[1]]
    near = np.min([np.hypot((x - cx) * 0.85, y - cy) / size for cx, cy, size in mosses], axis=0)
    leaves = foliage.moss(near + (lush - 0.5) * 1.5 < 0.62, 1.5 + lush * 1.6, seed + 31)
    image = themes.grown(paint(index, floor), leaves, index, floor)
    # A quina de trás e as dos lados, claras como a do degrau.
    for i, tone in enumerate((6, 5)):
        image[1 + i, :, :3] = colors[tone]
        image[1:, 1 + i, :3] = colors[tone]
        image[1:, -2 - i, :3] = colors[tone - 1]
    image[0, :, :3] = palette.rgb(palette.INK)
    return image


def _quoins(face, wall):
    """As pedras de canto, que fecham a face dos dois lados."""
    colors = np.array(palette.ramp(wall), np.uint8)
    for side in (0, 1):
        # Vista da quina para dentro, a face do lado direito é a do esquerdo no espelho.
        view = face[:, ::-1] if side else face
        for i, (y, high) in enumerate(QUOINS):
            dim = int(y > T)
            stone = view[y : y + high, 1 : 26 if (i + side) % 2 else 18, :3]
            stone[:] = colors[3 - dim]
            stone[0], stone[1] = colors[5 - dim], colors[4 - dim]
            stone[:, 0] = colors[2 if side else 4]
            stone[-2], stone[-1] = colors[2 - dim], colors[0]
            stone[:, -1] = colors[0]


def perch(spec, kind):
    """O pilar inteiro: o alto e, embaixo dele, a face do sul."""
    seed, mosses, vines = KINDS[kind]
    floor, wall = spec["f"], spec["w"]
    tall = themes.ledges(floor, wall, masonry(spec, spec["seed"] + 34)[0], 0)[1]
    face = np.concatenate([tall, np.roll(tall, 71, 1)[:, :T]], 1)
    _quoins(face, wall)
    image = np.concatenate([_paving(floor, spec["floor"], spec["seed"] + seed, mosses), face])
    for column, seed, drop in vines:
        over(image, themes.wall_vines(spec["seed"] + seed)[: T - drop], (TOP[0] + 2 + drop, column * T))
    image[:, 0, :3] = image[:, -1, :3] = palette.rgb(palette.INK)
    return image
