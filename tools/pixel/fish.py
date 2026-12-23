"""Os peixes (world/wildlife/shoal.gd), vistos de cima: os vultos embaixo do gelo, as
carpas do lago e o cardume prateado do rio.

O corpo ondula da cabeça para a cauda, e cada folha tem as mesmas poses em TURNS
direções, para nenhum ser girado no jogo.
"""

import numpy as np

from . import fx, palette

# Direções em que um peixe pode nadar e poses de uma batida da cauda.
TURNS = 16
BEATS = 6
# Os vultos: o comprimento, do focinho à cauda, o lado do quadro e os ticks de cada pose.
SHADES = {"small": (25.0, 36, 4), "big": (68.0, 84, 9)}
# Os de escamas: o comprimento, o lado do quadro, os ticks de cada pose, a rampa e o tom
# mais escuro do corpo, os das manchas e onde elas começam e acabam, de 0 no focinho a 1
# na cauda.
SCALES = {
    "koi_fire": (34.0, 48, 7, ("orange", 1), ("fur", 2), [(0.0, 0.15), (0.46, 0.60)]),
    "koi_snow": (34.0, 48, 7, ("fur", 2), ("fire", 1), [(0.10, 0.27), (0.44, 0.66)]),
    "koi_gold": (34.0, 48, 7, ("gold", 2), ("gold", 2), []),
    "silver": (21.0, 36, 4, ("slate", 2), ("slate", 2), []),
}
KINDS = {**SHADES, **SCALES}
# O quanto a água deixa ver do corpo, das barbatanas e da sombra no fundo, e para onde ela
# cai.
BODY, FIN, BED = 226, 140, 96
CAST = (3, 6)


def draw(kind, turn, beat):
    return (_shade if kind in SHADES else _scaled)(kind, turn, beat)


def _swimmer(kind, turn, beat):
    """Para cada pixel: a distância do focinho, de 0 a 1 na ponta da cauda, a distância da
    espinha, já com a ondulação, na mesma medida, e o ângulo do corpo."""
    length, side = KINDS[kind][:2]
    angle = turn / TURNS * 2 * np.pi
    y, x = np.mgrid[0:side, 0:side] + 0.5 - side / 2
    along = (x * np.cos(angle) + y * np.sin(angle)) / length
    across = (-x * np.sin(angle) + y * np.cos(angle)) / length
    u = np.clip(0.5 - along, 0, 1)
    return u, across - 0.09 * u**1.5 * np.sin(beat / BEATS * 2 * np.pi - u * 4.2), angle


def _shade(kind, turn, beat):
    """O vulto através do gelo: escuro no meio e ralo na beira."""
    u, across, _angle = _swimmer(kind, turn, beat)
    body = np.where((u > 0) & (u < 0.8), 0.135 * np.sqrt(np.clip(u / 0.22, 0, 1)) * (1 - np.clip((u - 0.28) / 0.54, 0, 1) ** 1.4), 0)
    tail = np.where((u > 0.74) & (u < 1.0), 0.02 + 0.34 * (u - 0.74) - 0.25 * np.clip(u - 0.9, 0, 1) * 4 * (np.abs(across) < 0.03), 0)
    fins = np.where((u > 0.26) & (u < 0.44), 0.135 + 0.10 * (1 - np.abs(u - 0.38) / 0.12), 0)
    inside = np.abs(across) < np.maximum(np.maximum(body, tail), fins)
    out = fx.blank(*inside.shape)
    deep = palette.ramp("ice_wall")[1]
    out[inside] = (*deep, 92)
    out[inside & (np.abs(across) < body * 0.62)] = (*deep, 146)
    return out


def _scaled(kind, turn, beat):
    """O peixe na água clara: o corpo roliço com o sol do alto à esquerda, as manchas, as
    barbatanas que deixam ver a água e a sombra dele no fundo."""
    length, side, _ticks, coat, patch, spots = KINDS[kind]
    u, across, angle = _swimmer(kind, turn, beat)
    off = np.abs(across)
    half = np.where((u > 0) & (u < 0.82), 0.15 * np.sqrt(np.clip(u / 0.2, 0, 1)) * (1 - 0.8 * np.clip((u - 0.3) / 0.52, 0, 1) ** 1.3), 0)
    body = off < half
    tail = (u > 0.76) & (u < 0.91 + 0.09 * np.clip(off / 0.1, 0, 1)) & (off < 0.02 + 0.52 * (u - 0.76))
    back = u - 0.26
    fins = (back > 0) & (back < 0.17) & (off < 0.13 + 0.16 * np.sin(back / 0.17 * np.pi * 0.8)) & (off < 0.135 + 0.9 * back)
    thin = (tail | fins) & ~body
    out = fx.blank(side, side)
    bed = np.zeros_like(body)
    bed[CAST[1] :, CAST[0] :] = (body | thin)[: -CAST[1], : -CAST[0]]
    out[bed] = (*palette.ramp("water")[0], BED)
    # O quanto cada ponto do dorso está virado para o sol.
    slope = across / np.maximum(half, 1e-6)
    light = slope * (0.45 * np.sin(angle) - 0.75 * np.cos(angle)) + 0.62 * np.sqrt(np.clip(1 - slope**2, 0, 1))
    tone = np.digitize(light, [-0.25, 0.18, 0.62])
    ragged = u + 0.035 * np.sin(across * 60) + 0.02 * np.sin(across * 23 + 1)
    marked = np.any([(ragged > start) & (ragged < end) for start, end in spots] or [np.zeros_like(body)], axis=0)
    for (ramp, darkest), where in ((coat, body & ~marked), (patch, body & marked)):
        colors = palette.ramp(ramp)
        for i in range(4):
            out[where & (tone == i)] = (*colors[min(darkest + i, len(colors) - 1)], BODY)
    colors = palette.ramp(coat[0])
    ray = np.round(off * length) % 3 == 0
    out[thin] = (*colors[min(coat[1] + 2, len(colors) - 1)], FIN)
    out[thin & ray] = (*colors[coat[1] + 1], FIN)
    eyes = body & (np.abs(u - 0.1) < 0.03) & (np.abs(off - half * 0.72) < 0.022)
    out[eyes] = (*palette.ramp("coat")[0], 255)
    return out
