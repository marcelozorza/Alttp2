"""O recuo do cenário. O que está na sala só para enfeitar é mais escuro e quase da cor do que
tem atrás, e a cor viva fica para o que se usa: baú, cristal, estaca, pira, bloco, item.

Marcelo jogou e procurou o que fazer com os enfeites, que tinham a mesma força do resto. No A
Link to the Past, o que não se usa leva uma paleta quase sem cor (docs/design.md).

A conta é feita no espaço OKLab, em que a mesma distância é a mesma diferença para o olho: a luz
de uma cor e, em dois eixos, a matiz e a viveza dela.
"""

import numpy as np

from . import palette

TO_CONES = np.array([[0.4122, 0.5363, 0.0514], [0.2119, 0.6807, 0.1074], [0.0883, 0.2817, 0.6300]])
TO_LAB = np.array([[0.2105, 0.7936, -0.0041], [1.9780, -2.4286, 0.4506], [0.0259, 0.7828, -0.8087]])

# O contorno preto é do que salta do cenário. O do enfeite é o tom mais escuro da parede.
OUTLINES = (palette.INK, palette.BLACK)
# A luz mais funda, que não muda, e entre quais fica a mais alta de um enfeite: a da quina clara
# da parede do tema dele.
DEEPEST, BRIGHTEST = 0.16, (0.71, 0.83)
# Quanto da viveza de cada cor fica, até que teto, e quanto ela vai para a cor do que tem atrás: no
# enfeite da parede e na peça do meio do piso.
ON_WALL, ON_FLOOR = (0.60, 0.085, 0.35), (0.90, 0.100, 0.12)
# O fogo de um enfeite ilumina a sala, e a neve de um é a mesma do chão: recuam menos.
GLOWING = {"fire": 0.35, "blue_fire": 0.35, "frost": 0.40}
# A peça do meio do piso é como pintura velha, um pouco mais escura que ele. O tom do corpo do piso
# na rampa, quanto sobra do que a peça tem de mais claro e de mais escuro que ele e quanto ela toda
# desce.
BODY, LIT, DIM, DEEPER = 2, 0.30, 0.65, 0.035


def lab(colors):
    """As cores, em RGB de 0 a 255, no espaço OKLab."""
    part = np.asarray(colors, float) / 255
    light = np.where(part <= 0.04045, part / 12.92, ((part + 0.055) / 1.055) ** 2.4)
    return np.cbrt(light @ TO_CONES.T) @ TO_LAB.T


MASTER = np.array([palette.rgb(color) for color in palette.COLORS], np.uint8)
MASTER_LAB = lab(MASTER)
# Um erro de luz se vê mais que um de cor.
WEIGHTS = np.array([1.6, 1.0, 1.0])


def _calmed(tones, light, ramp, kept, liveliest, pull):
    """As cores com a luz nova e a matiz, que é um vetor, mais curta e puxada para a da rampa."""
    long = np.hypot(*tones[:, 1:].T)
    hues = tones[:, 1:] * (liveliest * np.tanh(kept * long / liveliest) / np.maximum(long, 1e-6))[:, None]
    behind = np.column_stack([np.interp(light, ramp[:, 0], ramp[:, axis]) for axis in (1, 2)])
    return np.column_stack([light, hues * (1 - pull) + behind * pull])


def _repainted(image, change):
    """O desenho com cada cor trocada por change, que recebe todas elas de uma vez."""
    solid = image[..., 3] > 0
    if not solid.any():
        return image
    colors, index = np.unique(image[solid][:, :3], axis=0, return_inverse=True)
    distance = ((change(colors)[:, None] - MASTER_LAB) ** 2 * WEIGHTS).sum(axis=2)
    image = image.copy()
    image[solid, :3] = MASTER[distance.argmin(axis=1)][index.ravel()]
    return image


def _is_any(colors, names):
    wanted = [palette.rgb(name) for name in names]
    return (colors[:, None] == np.array(wanted)).all(axis=2).any(axis=1)


def receded(image, wall, share=1.0):
    """Um enfeite, recuado para a parede da rampa wall. share é quanto do recuo ele leva."""
    ramp = lab(palette.ramp(wall))
    top = np.clip(ramp[5, 0], *BRIGHTEST)

    def change(colors):
        tones = lab(colors)
        far = _calmed(tones, np.interp(tones[:, 0], [0.0, DEEPEST, 1.0], [0.0, DEEPEST, top]), ramp, *ON_WALL)
        far[_is_any(colors, OUTLINES)] = ramp[0]
        much = np.full((len(colors), 1), share)
        for name, part in GLOWING.items():
            much[_is_any(colors, palette.RAMPS[name][2:])] *= part
        return tones + (far - tones) * much

    return _repainted(image, change)


def sunken(image, floor, share=1.0):
    """A peça do meio do piso da rampa floor, escurecida e assentada nele."""
    ramp = lab(palette.ramp(floor))
    body = ramp[BODY, 0]

    def change(colors):
        tones = lab(colors)
        apart = tones[:, 0] - body
        far = _calmed(tones, body - DEEPER + apart * np.where(apart > 0, LIT, DIM), ramp, *ON_FLOOR)
        return tones + (far - tones) * share

    return _repainted(image, change)


def worn(paint, share=1.0):
    """Quem desenha uma peça do piso com cor própria, com ela já escurecida. A talhada na pedra ou
    no gelo do piso não precisa, nem o tapete, de um vinho que se mistura a ele."""
    return lambda spec, *more: sunken(paint(spec, *more), spec["f"], share)
