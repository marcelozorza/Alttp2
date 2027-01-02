"""A soleira dos vãos sem porta. Marcelo procurou a saída da sala grande do moinho com ela aberta na
frente dele (2027-01-02): "passagem sem porta se confunde com o cenário". O piso de dentro do vão
passou a ser outro, rente ao chão, com uma beira do lado da sala.

A folha tem uma peça para cada lado da sala em que o vão pode estar, na ordem de PIECES, e quem as
põe no lugar é o RoomFloor. O vão tem uma casa em cada uma das duas salas, e as duas soleiras se
encontram no meio dele sem emenda.
"""

import numpy as np

from .ground import T, per_label
from .masonry import INK, colored
from .themes import THEMES

# O canto de cada peça na folha, em casas, e o tamanho dela: o vão do sul, o do norte, o do oeste e o
# do leste.
PIECES = (((0, 0), (2, 1)), ((0, 1), (2, 1)), ((2, 0), (1, 2)), ((3, 0), (1, 2)))
SIZE = (4 * T, 2 * T)
# A largura de uma tábua, de uma beira e de um fio de ouro, e a distância entre dois pregos ou dois
# losangos.
BOARD, BEAM, WIRE, STEP = 12, 11, 2, 24


def windmill(along, deep, lying, seed):
    """Tábuas no sentido contrário ao das do piso e uma viga pregada na beira."""
    across = along if lying else deep
    board = across // BOARD
    index = np.round(3.1 + per_label(board, seed, -0.6, 0.6)).astype(int)
    index = index + (across % BOARD == 1) - 2 * (across % BOARD == 0)
    index = np.where(deep < BEAM + 3, np.maximum(index - 2, 0), index)
    index = np.where(deep < BEAM, 5 - (deep > BEAM - 5) - 2 * (deep > BEAM - 3), index)
    index = np.where((deep == 0) | (deep == BEAM - 1), INK, index)
    image = colored(np.clip(index, 0, INK), THEMES["windmill"]["f"])
    head = (np.abs(along % STEP - STEP // 2) < 2) & (np.abs(deep - BEAM // 2) < 2)
    image[head] = colored(np.where(deep < BEAM // 2, 5, 2), "iron")[head]
    return image


def sky(along, deep, _lying, _seed):
    """Uma laje escura entre dois fios de ouro, com um losango a cada meia casa. Azul, ela
    pareceria o céu de um buraco."""
    index = 2 + (deep == WIRE + 4) - (along % T == 0)
    image = colored(np.clip(index, 0, 5).astype(int), THEMES["sky"]["f"])
    wire = (deep < WIRE) | ((deep >= WIRE + 3) & (deep < WIRE + 4))
    image[wire] = colored(np.where(deep < WIRE // 2, 4, 3), "gold")[wire]
    far = np.abs(along % STEP - STEP / 2 + 0.5) + np.abs(deep - T / 2)
    gem = far < 7
    image[gem] = colored(np.where(far > 5, 1, np.where(deep < T / 2, 3, 2)), "gold")[gem]
    return image


STYLES = {"windmill": windmill, "sky": sky}


def sheet(name):
    out = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    for side, ((left, top), (wide, high)) in enumerate(PIECES):
        y, x = np.mgrid[0 : high * T, 0 : wide * T]
        along, deep = (x, y) if side < 2 else (y, x)
        # A beira fica do lado da sala: no vão do sul e no do leste, antes do piso dele.
        if side in (1, 2):
            deep = T - 1 - deep
        image = STYLES[name](along, deep, side < 2, THEMES[name]["seed"] + 900 + side // 2)
        out[top * T : (top + high) * T, left * T : (left + wide) * T] = image
    return out
