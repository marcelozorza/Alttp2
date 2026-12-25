"""A passadeira dos castelos: um tapete estreito, que vai de porta a porta. É do vinho e do
ouro velho do tapete do centro das salas (emblems.rug), um tom mais escuro que ele, para se
misturar ao chão. É só desenho, rente ao piso.

A folha tem uma linha para cada variante, com o pano gasto em outros lugares, e uma coluna
para cada jeito de o pano continuar: para cima, para a direita, para baixo e para a
esquerda, um bit para cada lado, na ordem de FloorPath.Way. Cada peça tem uma casa e fica em
cima de um vértice do caminho. A que só continua para um lado é a ponta, com franja. Quem
põe cada peça no lugar é o RoomFloor.
"""

import numpy as np

from . import palette
from .ground import T, fbm

VARIANTS = 3
# Da beira para dentro: o debrum, a barra entre dois filetes de ouro e, dali em diante, a malha.
HEM, INNER = 3, 10
# Da ponta do pano ao vértice em que o caminho acaba, e quanto disso é franja.
END, FRINGE = 8, 6


def _away(arms):
    """A distância de cada ponto à beira do pano, de 0 em diante, negativa fora dele. Uma
    quina entre dois lados que continuam é beira também."""
    y, x = np.mgrid[0:T, 0:T]
    far = [y, T - 1 - x, T - 1 - y, x]
    kept = [side for side in range(4) if arms >> side & 1]
    if len(kept) == 1:
        far[kept[0] ^ 2] = T // 2 - END - 1 - far[kept[0]]
    edges = [far[side] for side in range(4) if side not in kept]
    edges += [np.maximum(far[a], far[(a + 1) % 4]) for a in kept if (a + 1) % 4 in kept]
    return np.min(edges, axis=0), far


def _weave(seed):
    """A malha: um losango a cada meia casa, com um nó no meio, e os fios. Some onde o pano
    está gasto, sempre longe das emendas."""
    y, x = np.mgrid[0:T, 0:T]
    u, v = np.abs(x % 24 - 11.5), np.abs(y % 24 - 11.5)
    index = np.full((T, T), 1)
    index[((x + y) % 6 == 0) & (y % 2 == 0) | (u + v == 11)] = 2
    index[u + v < 2] = 3
    if seed:
        middle = np.hypot(x - T / 2, y - T / 2) / T
        worn = fbm((T, T), (3, 3), seed, 2) - middle * 0.5
        index[(worn > np.quantile(worn, 0.80)) & (index < 3)] = 1
    return index


def _piece(arms, seed):
    """Uma casa de passadeira."""
    wine, gold = (np.array(palette.ramp(name), np.uint8) for name in ("wine", "gold"))
    y, x = np.mgrid[0:T, 0:T]
    away, far = _away(arms)
    image = np.zeros((T, T, 4), np.uint8)

    def fill(mask, colors):
        image[mask, :3] = np.broadcast_to(colors, (T, T, 3))[mask]
        image[mask, 3] = 255

    fill(away >= 0, wine[_weave(seed)])
    fill((away >= 0) & (away < INNER), wine[0])
    fill(away == INNER, gold[1])
    # O filete de fora só brilha na variante de pano inteiro, para não saltar do chão.
    fill(away == HEM, gold[np.where(((x + y) % T < 6) & (seed == 0), 3, 2)])
    fill(away == HEM + 1, gold[1])
    if arms in (1, 2, 4, 8):
        # Os fios da franja saem de dois em dois.
        side = arms.bit_length() - 1
        out, across = -1 - far[side ^ 2], far[(side + 1) % 4]
        threads = (out >= 0) & (out < FRINGE) & (across % 4 < 2) & (across > 1) & (across < T - 2)
        fill(threads, gold[np.where(out < 3, 2, 1)])
    return image


def runner_sheet(seed):
    out = np.zeros((VARIANTS * T, 16 * T, 4), np.uint8)
    for row in range(VARIANTS):
        for arms in range(1, 16):
            piece = _piece(arms, row and seed + row)
            out[row * T : (row + 1) * T, arms * T : (arms + 1) * T] = piece
    return out
