"""O balanço do que pende da parede: bandeiras e correntes.

O desenho parado entra inteiro, e cada linha dele anda para o lado, em pixels
inteiros, mais quanto mais longe da ponta presa. No pano, a onda desce por ele e
leva junto uma faixa clara e uma escura."""

import math

import numpy as np

from . import palette

# Tons de pano que clareiam e escurecem com a onda, e o mais claro a que chegam.
CLOTHS = (("red", 4), ("purple", 4), ("gold", 4), ("blue", 4), ("slate", 4))
# Do meio da onda ao ponto em que o pano pega a luz, de 0 a 1, e quanto a faixa
# de luz desce de um lado ao outro dele, em voltas.
LIT = 0.88
SLANT = 0.14


def sway(image, held, t, reach, waves=0.0):
    """Um quadro do balanço. held é a última linha presa, reach, quanto a ponta
    de baixo anda, e waves, quantas ondas cabem no pano. Sem onda, a peça vai
    inteira de um lado ao outro, como um pêndulo. t vai de 0 a 1, em laço."""
    out = image.copy()
    end = np.nonzero(image[..., 3].any(1))[0].max()
    across = np.arange(image.shape[1]) / image.shape[1] - 0.5
    for y in range(held + 1, end + 1):
        far = (y - held) / (end - held)
        turn = math.tau * (t - waves * far)
        row = image[y]
        if waves:
            light = np.cos(turn - math.tau * SLANT * across)
            row = _toned(row, (light > LIT).astype(int) - (light < -LIT))
        out[y] = np.roll(row, round(reach * far**1.2 * math.sin(turn)), axis=0)
    return out


def _toned(row, steps):
    """A linha com cada ponto alguns tons mais claro ou mais escuro."""
    out = row.copy()
    for name, top in CLOTHS:
        ramp = np.array(palette.ramp(name), np.uint8)
        for i, color in enumerate(ramp[: top + 1]):
            same = (row[:, :3] == color).all(-1) & (row[:, 3] > 0)
            out[same, :3] = ramp[np.clip(i + steps[same], 0, top)]
    return out
