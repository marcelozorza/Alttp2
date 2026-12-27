"""A água em volta de quem anda dentro dela, no rio e no lago do mundo (player/wading.gd):
o respingo de quem cai, o colar de espuma no corpo, os anéis dos passos, o respingo de
quem sai e a gota que pinga do pelo molhado.

A origem de cada quadro é o meio do corpo na altura da água. O corpo corta a água numa
oval, e o que se vê dela é o arco da frente: o de trás fica atrás dele.
"""

import math

import numpy as np

from . import fx, palette

RAMP = palette.ramp("water")
SIZE = (108, 96)
FOOT = (54, 66)
# A oval em que o corpo corta a água, em pixels de arte. O shader do corpo
# (world/lighting/body.gdshaderinc) corta o desenho pelo mesmo arco.
WAIST = (15.0, 5.4)
FLAT = WAIST[1] / WAIST[0]

RESTING, STEPPING, SPLASHING, FALLING = 6, 10, 13, 7
# As pontas do respingo de quem cai: o ângulo em volta do corpo, em graus (90 é a frente), a
# altura, a grossura e quanto cada uma se abre para fora. As da frente mal passam da água, para
# não tapar a cara do Giorgino.
CROWN = (
    (-14, 13, 2.5, 13), (6, 18, 3.3, 16), (26, 10, 2.7, 13), (46, 5, 2.6, 9), (65, 3, 2.3, 5),
    (114, 3, 2.2, -5), (131, 5, 2.7, -9), (153, 11, 2.8, -13), (172, 17, 3.2, -17), (195, 12, 2.4, -12),
)
# As de quem sai: a água que sobe com o corpo e cai, mais fina e mais desigual.
TRAIL = ((2, 7, 1.9, 8), (38, 14, 2.2, 7), (75, 5, 1.7, 2), (103, 10, 2.1, -2), (141, 6, 1.8, -6), (170, 12, 2.0, -8))


def _grid():
    y, x = np.mgrid[0 : SIZE[1], 0 : SIZE[0]] + 0.5
    return x - FOOT[0], y - FOOT[1]


def _put(out, mask, tone, alpha=255):
    out[mask] = (*RAMP[tone], alpha)


def _oval(radius, thick):
    """Os pontos de um anel deitado, com esta metade da largura."""
    x, y = _grid()
    return np.abs(np.hypot(x, y / FLAT) - radius) < thick / 2 * np.where(np.abs(x) > radius * 0.8, 1.0, FLAT**-0.35)


def rest(t):
    """O colar: a espuma que lambe o corpo na frente e dos lados. t de 0 a 1 fecha o laço."""
    out = fx.blank(*SIZE)
    x, y = _grid()
    turn = np.arctan2(y / FLAT, x)
    front = y > -1
    lap = 0.9 * np.sin(turn * 5 + math.tau * t) + 0.6 * np.sin(turn * 3 - math.tau * t)
    edge = np.hypot(x, y / FLAT) - WAIST[0]
    _put(out, front & (edge > -1.6) & (edge < 1.6 + lap), 5)
    _put(out, front & (edge > -1.2) & (edge < 0.5 + lap), 6)
    return out


def tread(t):
    """O anel que cada passada abre, embaixo do corpo."""
    out = fx.blank(*SIZE)
    fade = (1 - t) ** 0.8
    _put(out, _oval(11 + 18 * t, 2.2 - 1.2 * t), 5 if t < 0.5 else 4, int(225 * fade))
    if t > 0.25:
        _put(out, _oval(6 + 15 * (t - 0.25), 1.2), 4, int(180 * fade))
    return out


def swell(t):
    """Os anéis do respingo, embaixo do corpo: a espuma que se abre e duas ondas atrás dela."""
    out = fx.blank(*SIZE)
    x, y = _grid()
    fade = (1 - t) ** 0.7
    if t > 0.3:
        _put(out, _oval(11 + 26 * (t - 0.3), 1.6), 4, int(210 * fade))
    wide = 18 + 25 * t**0.7
    if t < 0.36:
        # A espuma se rasga: primeiro clareia aos pedaços, depois a água aparece entre eles.
        foam, torn = np.hypot(x, y / FLAT) < wide, fx.noise(*SIZE, 5, 5)
        _put(out, foam & (torn > -0.5 + 2.6 * t), 5)
        _put(out, foam & (torn > 0.0 + 1.9 * t), 6)
    _put(out, _oval(wide, 3.4 - 2.4 * t), 6 if t < 0.3 else 5, int(255 * fade))
    return out


def plunge(t):
    """O respingo de quem cai, na frente do corpo: a coroa de água, que se parte em gotas."""
    return _spray(CROWN, 14 + 12 * t, 0.09 + 0.91 * t, 0.5)


def leave(t):
    """O de quem sai: a água que ele leva para cima, mais fina."""
    return _spray(TRAIL, 11 + 6 * t, 0.09 + 0.91 * t, 0.26)


def _spray(jets, wide, t, snap):
    """As pontas de um respingo de t, de 0 a 1, num arco de metade da largura wide. Cada uma
    sobe com uma gota gorda na frente, o fio se parte em snap da vida dela, e a gota cai de
    volta."""
    out = fx.blank(*SIZE)
    for i, (turn, tall, thick, lean) in enumerate(jets):
        late, _b, quick, _d = fx.scatter(1, 60 + i)[0]
        life = (t - 0.10 * late) / (0.74 + 0.16 * quick)
        if not 0 < life < 1:
            continue
        angle = math.radians(turn)
        base = np.array([wide * math.cos(angle), wide * FLAT * math.sin(angle)])
        head = base + np.array([lean * life, -tall * 4 * life * (1 - life)])
        if life < snap:
            _stem(out, base, head, thick * (1.1 - 0.65 * life / snap))
        _bead(out, head, thick * (1 - 0.55 * life))
        if life > 0.6 * snap:
            # Duas gotas miúdas que se soltaram antes.
            for a, b, c, _d in fx.scatter(2, 90 + i):
                loose = life * (0.8 + 0.3 * a)
                if loose < 1:
                    off = np.array([lean * (0.5 + 1.2 * b) * loose + 5 * (c - 0.5), -tall * (3 + 2.4 * a) * loose * (1 - loose)])
                    _drop(out, *(base + off))
    return out


def _stem(out, base, head, thick):
    """O fio de água da base à gota, com a luz do lado esquerdo."""
    x, y = _grid()
    way = head - base
    along = np.clip(((x - base[0]) * way[0] + (y - base[1]) * way[1]) / max(float(way @ way), 0.01), 0, 1)
    off_x, off_y = x - base[0] - along * way[0], y - base[1] - along * way[1]
    wide = thick * (1.15 - 0.6 * along)
    body = np.hypot(off_x, off_y) < wide
    _put(out, body, 5)
    _put(out, body & (off_x < -0.05 * wide), 6)


def _bead(out, at, radius):
    """Uma gota gorda: clara, com a beira de baixo mais escura."""
    x, y = _grid()
    body = np.hypot(x - at[0], (y - at[1]) / 1.15) < max(radius, 0.8)
    _put(out, body, 6)
    _put(out, body & (y - at[1] > 0.35 * radius), 5)


def _drop(out, x, y):
    """Uma gota miúda, de dois pixels, com o brilho no alto."""
    i, j = int(round(FOOT[0] + x)), int(round(FOOT[1] + y))
    if 1 <= i < SIZE[0] - 2 and 1 <= j < SIZE[1] - 3:
        out[j + 1, i] = (*RAMP[5], 255)
        out[j, i] = (*RAMP[6], 255)


def drip(t):
    """Uma gota que pinga do pelo e a marca que ela deixa. A origem é o chão. Ela é mais escura
    que a do respingo, para aparecer também na areia clara."""
    out = fx.blank(*SIZE)
    x, y = _grid()
    if t < 0.62:
        fall = -10.5 * (1 - (t / 0.62) ** 2) - 2.5
        _put(out, np.hypot(x, (y - fall) / 1.4) < 1.5, 3)
        _put(out, (np.abs(x) < 0.6) & (np.abs(y - fall - 0.5) < 0.6), 6)
        return out
    spread = (t - 0.62) / 0.38
    wide = 2.4 + 2.6 * spread
    mark = np.hypot(x, y / 0.45)
    _put(out, mark < wide, 3, int(200 - 110 * spread))
    _put(out, (mark < wide) & (mark > wide - 1.3) & (y < 0), 5, int(230 - 150 * spread))
    return out
