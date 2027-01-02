"""A neve solta da geleira: os montes que o vento encosta no pé da parede do norte e a que se
junta em volta do que ficou esquecido no chão. Nenhuma tem contorno de tinta, e a beira de baixo
se desfaz em pontos na neve do piso. Com o traço escuro em volta, o monte parecia a nuvem de um
inimigo que acabou de cair."""

import math

import numpy as np

from . import palette
from .ground import fbm, noise, stipple

RAMP = "ice_floor"
# Quantos pixels de altura tem a beira que se desfaz.
FRAY = 6
# De quanta luz para cima começa cada tom do monte: o do piso, o da neve nova e o do brilho.
LIGHTS = (0.30, 0.52, 0.72)


def drift(size, foot, humps, seed):
    """Neve encostada na parede. foot é a linha do pé da parede, e humps tem o meio, a meia
    largura e a altura de cada lombada. Ela sobe pela parede e desce mansa para a sala, mais longe
    onde é mais alta."""
    w, h = size
    at = np.arange(w) + 0.5
    rise = np.zeros(w)
    for middle, half, tall in humps:
        bell = tall * np.clip(1 - ((at - middle) / half) ** 2, 0, 1) ** 0.85
        rise = (rise**4 + bell**4) ** 0.25
    left = min(middle - half for middle, half, _tall in humps)
    right = max(middle + half for middle, half, _tall in humps)
    ends = np.clip(1 - ((at - (left + right) / 2) / ((right - left) / 2 + 4)) ** 2, 0, 1) ** 0.5
    rough = fbm((1, w), (1, max(3, w // 11)), seed + 3, 2)[0] - 0.5
    spread = np.maximum((5.0 + rise * 0.62 + rough * 5) * ends, 0)
    # A neve de cada coluna, em passos da parede até a beira: a altura dela e onde ela cai no
    # desenho.
    steps = np.linspace(0, 1, 80)[:, None]
    lumps = (noise((80, w), (3, max(2, w // 10)), seed + 5) - 0.5) * 3.0 * np.sin(math.pi * steps) * ends
    high = rise * (1 - steps**1.3) + lumps
    out = steps * spread
    row = np.maximum.accumulate(foot + out - high, axis=0)
    front = np.gradient(high, axis=0) / np.maximum(np.gradient(out, axis=0), 0.02)
    side = np.gradient(high, axis=1)
    light = (0.50 * side + 0.16 * front + 0.84) / np.sqrt(front**2 + side**2 + 1)
    y = np.arange(h)[:, None] + 0.5
    solid = (y >= row[0]) & (y <= row[-1]) & ((rise >= 0.8) | (spread >= 2))
    solid &= ((row[-1] - y + 0.8) / (FRAY + 0.6) >= stipple((h, w))) | (row[-1] - y >= FRAY)
    step = np.clip((row[:, None] < y).sum(0), 0, 79)
    tone = 3 + np.digitize(np.take_along_axis(light, step, 0), LIGHTS)
    image = np.zeros((h, w, 4), np.uint8)
    image[solid, :3] = np.array(palette.ramp(RAMP), np.uint8)[tone[solid]]
    image[solid, 3] = 255
    return image


def settled(image, foot, seed):
    """Um enfeite que está ali há tempo: a neve cobre o pé dele, na linha foot, e se desfaz em
    volta."""
    h, w = image.shape[:2]
    y, x = np.mgrid[0:h, 0:w] + 0.5
    columns = np.nonzero(image[..., 3].any(0))[0]
    middle, half = (columns[0] + columns[-1] + 1) / 2, (columns[-1] - columns[0] + 1) / 2 + 3
    ends = np.sqrt(np.clip(1 - ((x - middle) / half) ** 2, 0, 1))
    wave = noise((h, w), (1, max(3, w // 6)), seed)[0] * 4 - 2
    top, low = foot - (2.2 + wave * 0.5) * ends, foot + (2.6 + wave) * ends
    snow = (y >= top) & (y < low) & (ends > 0.12)
    snow &= np.clip((low - y) / 3.4 + 0.1, 0, 1) * np.clip(ends * 2.2, 0, 1) > stipple((h, w))
    out = image.copy()
    colors = palette.ramp(RAMP)
    out[snow] = (*colors[5], 255)
    out[snow & ~np.roll(snow, 1, 0) & (x < middle + half * 0.4)] = (*colors[6], 255)
    return out


# Os montes: o tamanho do desenho, a linha do pé da parede, que é o meio dele, as lombadas e o
# sorteio. A lombada maior fica de um lado ou do outro.
KINDS = {
    "drift_west": ((78, 36), 18, ((28, 21, 13.0), (51, 19, 8.0)), 3),
    "drift_east": ((78, 36), 18, ((50, 21, 12.0), (26, 17, 6.5)), 8),
    "drift_small_west": ((60, 30), 15, ((23, 16, 10.0), (40, 13, 5.5)), 5),
    "drift_small_east": ((60, 30), 15, ((37, 16, 9.0), (20, 13, 5.0)), 12),
    "drift_low": ((42, 24), 12, ((20, 15, 6.0),), 9),
}
