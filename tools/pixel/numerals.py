"""Placa com o algarismo da dungeon, posta em cima de cada porta do mundo.

É desenhada à mão e de frente, para o número se ler de longe: quadro de aço, campo
azul-noite e algarismo claro. Na dungeon vencida a placa inteira é de ouro, com o algarismo
gravado, e um brilho passa por ela de vez em quando."""

import functools

import numpy as np
from scipy import ndimage

from . import palette

SIZE = (66, 42)
FOOT = (33, 21)
# O tamanho da placa, sem o contorno.
PLATE = (58, 32)
NUMERALS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")
LETTERS = {
    "I": """
        #######
        #######
        .#####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        ..####.
        .#####.
        #######
        #######""",
    "V": """
        #######..#####
        #######..#####
        .#####....###.
        ..####....##..
        ..#####...##..
        ...####...##..
        ...####..###..
        ...#####.##...
        ....####.##...
        ....####.##...
        ....#######...
        .....#####....
        .....#####....
        .....#####....
        ......###.....
        ......###.....
        ......###.....""",
}
SPACE = 2
# Quantos degraus de 2 pixels a quina tem.
STEPS = 2


def _letters(number):
    """O algarismo como máscara, com as letras lado a lado."""
    parts = []
    for letter in NUMERALS[number - 1]:
        rows = LETTERS[letter].split()
        parts += [np.array([[c == "#" for c in row] for row in rows]), np.zeros((len(rows), SPACE), bool)]
    return np.hstack(parts[:-1])


def _plaque(inset=0):
    """A placa como máscara, com as quinas em degraus, encolhida de inset pixels."""
    w, h = PLATE
    y, x = np.mgrid[0 : SIZE[1], 0 : SIZE[0]]
    left, top = (SIZE[0] - w) // 2 + inset, (SIZE[1] - h) // 2 + inset
    across, down = np.minimum(x - left, SIZE[0] - 1 - left - x), np.minimum(y - top, SIZE[1] - 1 - top - y)
    inside = (across >= 0) & (down >= 0)
    return inside & (across // 2 + down // 2 >= STEPS)


def _in_place(mask):
    whole = np.zeros((SIZE[1], SIZE[0]), bool)
    top, left = (SIZE[1] - mask.shape[0]) // 2, (SIZE[0] - mask.shape[1]) // 2
    whole[top : top + mask.shape[0], left : left + mask.shape[1]] = mask
    return whole


def _put(image, mask, color):
    image[mask] = (*color, 255)


@functools.lru_cache(maxsize=None)
def _plate(number, golden):
    """A placa parada. Cada peça tem a luz em cima e à esquerda, e a sombra do outro lado."""
    frame = palette.ramp("gold" if golden else "steel")
    dark = palette.ramp("nose")[0]
    image = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
    out, rim, field = _plaque(), _plaque(2), _plaque(5)
    # O contorno, com a grossura da placa embaixo.
    around = ndimage.binary_dilation(out, iterations=1)
    _put(image, around | np.roll(around, 1, axis=0) | np.roll(around, 2, axis=0), dark)
    _put(image, out, frame[3])
    lit = out & ~(np.roll(out, 1, axis=0) & np.roll(out, 1, axis=1))
    shaded = out & ~(np.roll(out, -1, axis=0) & np.roll(out, -1, axis=1))
    _put(image, shaded, frame[1])
    _put(image, lit, frame[5])
    low = rim & ~(np.roll(rim, 1, axis=0) & np.roll(rim, 1, axis=1))
    _put(image, rim, frame[2])
    _put(image, low, frame[1])
    ground = [frame[4], frame[3]] if golden else [palette.ramp("stone_wall")[1], palette.ramp("stone_wall")[0]]
    _put(image, ndimage.binary_dilation(field, iterations=1), dark if not golden else frame[1])
    _put(image, field, ground[1])
    y = np.arange(SIZE[1])[:, None]
    _put(image, field & (y < SIZE[1] // 2 - 1), ground[0])
    word = _in_place(_letters(number))
    below = np.roll(word, 1, axis=0) | np.roll(np.roll(word, 1, axis=0), 1, axis=1)
    if golden:
        # Gravado: escuro no fundo, com a beira de baixo clara.
        _put(image, below & field & ~word, frame[5])
        _put(image, word, frame[0])
        _put(image, word & ~np.roll(word, 1, axis=0), dark)
    else:
        bone = palette.ramp("bone")
        _put(image, below & field & ~word, dark)
        _put(image, word, bone[4])
        _put(image, word & (y >= SIZE[1] // 2 + 3), bone[3])
        _put(image, word & ~np.roll(word, 1, axis=0), bone[5])
    return image


def plate(number, golden=False, sweep=None):
    """A placa do número. sweep, de 0 a 1, é onde está o brilho que passa pelo ouro, da
    esquerda para a direita: uma faixa larga e um fio atrás dela."""
    image = _plate(number, golden).copy()
    if sweep is None:
        return image
    gold = np.array(palette.ramp("gold"), np.uint8)
    y, x = np.mgrid[0 : SIZE[1], 0 : SIZE[0]]
    ahead = x + y * 0.6 - (4 + (SIZE[0] + 26) * sweep)
    lift = 2 * (np.abs(ahead) < 4) + 1 * (np.abs(ahead + 9) < 1.4)
    for tone, color in enumerate(gold[1:], 1):
        here = (_plate(number, golden)[..., :3] == color).all(axis=2) & (image[..., 3] > 0)
        for step in (1, 2):
            image[here & (lift == step), :3] = gold[min(tone + step, len(gold) - 1)]
    return image
