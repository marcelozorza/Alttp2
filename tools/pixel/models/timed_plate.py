"""O botão de tempo das grades verdes: um disco esmaltado que sobe de um aro de ferro, com doze
luzes embutidas nele e, no meio, a ampulheta que a grade traz na cabeça. Pisado, ele afunda no
aro e acende, e as luzes se apagam uma a uma, no sentido do relógio."""

import math

import numpy as np

from .. import palette, sdf
from ..sdf import Material, Model

CELL, FOOT = (78, 72), (39, 36)
# O meio do desenho cai no meio de um pixel: a ampulheta e as luzes têm largura ímpar.
MIDDLE = (38.5, 36.5)
# A inclinação do que é pintado no chão (plates.disc).
PITCH = math.asin(0.86)
MARKS = 12
# O raio do aro, o do disco e o da volta das luzes.
RIM, DISC, LAMPS = 30.0, 25.0, 17.2
# A altura do disco solto e a do que afundou.
LOOSE, SUNK = 12.0, 1.8
GREEN = palette.RAMPS["green"]
# Uma luz apagada, com o brilho do vidro, e uma acesa.
GLASS = [".ddddd.", "dnwnnnd", "dnnnnmd", "dnnnmmd", ".ddddd.", "..lll.."]
LIT = [".ggggg.", "ghwwhhg", "hwwwwhh", "ghwwhhg", ".ggggg.", "......."]
HOURGLASS = [
    "#############",
    "#############",
    ".##.......##.",
    "..##.....##..",
    "...##...##...",
    "....#####....",
    ".....###.....",
    "....#####....",
    "...##.#.##...",
    "..##.###.##..",
    ".##.#####.##.",
    "#############",
    "#############",
]


def lamps(left):
    """Onde fica cada luz e se ela está acesa, a partir do alto. left é a fração do tempo."""
    gone = MARKS - math.ceil(left * MARKS - 1e-6)
    for i in range(MARKS):
        turn = math.tau * i / MARKS
        yield math.sin(turn) * LAMPS, -math.cos(turn) * LAMPS, i >= gone


def _enamel(down, shining):
    """O esmalte: abaulado, com a luz no alto à esquerda, e claro em volta de cada luz acesa."""

    def paint(_local, point, _part):
        x, z = point[:, 0], point[:, 2]
        reach = np.hypot(x, z)
        out, toward = reach / DISC, -(x * 0.62 + z * 0.78) / np.maximum(reach, 1e-3)
        value = (1 - down) * 0.16 * np.clip((out - 0.80) / 0.12, 0, 1) * np.clip((toward - 0.30) / 0.5, 0, 1)
        value -= 0.10 * np.clip((out - 0.84) / 0.10, 0, 1) * np.clip((-toward - 0.2) / 0.5, 0, 1)
        for at_x, at_z in shining:
            away = np.hypot(x - at_x, z - at_z)
            value += 0.17 * np.clip(1 - (away - 3.0) / 5.25, 0, 1)
        return {}, value.astype(np.float32)

    return Material("green", gloss=0.0, shift=-0.23 - 0.20 * down, paint=paint)


def _grooved(rows):
    """O sulco de rows, com a sombra na beira de cima e a luz na de baixo."""
    rows = [*rows, "." * len(rows[0])]
    above = [rows[-1], *rows]
    return ["".join(("g" if up == "#" else "s") if ink == "#" else "l" if up == "#" else "." for ink, up in zip(*pair)) for pair in zip(rows, above)]


def button(down=0.0, left=0.0):
    """down é o quanto o disco já afundou, e left, a fração do tempo que resta."""
    m = Model()
    top = LOOSE + (SUNK - LOOSE) * down
    lit = down >= 1.0
    shown = [(x, z, on and lit) for x, z, on in lamps(left)]
    m.ring((0, 1.0, 0), RIM, 3.6, Material("iron", gloss=0.30, shift=-0.14))
    m.cylinder((0, 0, 0), RIM - 0.4, 0.3, Material("iron", shift=-0.40))
    side = (top - 3.0) / 2 + 2.2
    m.cylinder((0, side - 4.4, 0), DISC - 0.5, side, Material("green", glow=0.17), round=0.4)
    m.cylinder((0, top - 2.3, 0), DISC, 2.3, _enamel(down, [(x, z) for x, z, on in shown if on]), round=2.0)
    glass = {"d": GREEN[0], "n": GREEN[1], "m": GREEN[2], "w": GREEN[5], "l": GREEN[4 if down > 0.4 else 5]}
    glow = {"g": GREEN[5], "h": GREEN[6], "w": palette.RAMPS["gold"][5]}
    for x, z, on in shown:
        m.stamp((x, top, z), LIT if on else GLASS, glow if on else glass, normal=(0, 1, 0), depth=24)
    tone = 4 if down < 0.4 else 3 if down < 1 else 2
    groove = {"s": GREEN[max(tone - 3, 0)], "g": GREEN[tone - 2], "l": GREEN[tone + 1]}
    m.stamp((0, top, 0), _grooved(HOURGLASS), groove, normal=(0, 1, 0), depth=24)
    return _parted(sdf.render(m, CELL, MIDDLE, pitch=PITCH))


def _parted(image):
    """Separa com um traço escuro o disco do aro, no alto, onde ele passa pela frente."""
    solid = image[..., 3] > 0
    green, iron = (np.any([np.all(image[..., :3] == palette.rgb(c), -1) for c in palette.RAMPS[ramp]], 0) & solid for ramp in ("green", "iron"))
    around = np.any([np.roll(green, step, axis) for axis in (0, 1) for step in (1, -1)], 0)
    around[FOOT[1] :] = False
    image[around & iron, :3] = palette.rgb(palette.INK)
    return image
