"""Desenhos do osso bumerangue e do olho de pedra (2026-12-04).

O osso em voo, boomerang_1 (dobrado em L) e boomerang_2 (em V, a 45 graus),
é desenhado à mão, branco-creme com contorno escuro. O código gira os dois de
90 em 90 graus, o que dá oito passos de giro. A partir deles, este script gera
em art/source:

- icon_boomerang: ícone do HUD e dos baús, os pixels de boomerang_1 com o
  filete claro de tools/art/rim.py.
- boomerang_fire_1 e boomerang_fire_2: os mesmos pixels em brasa, para o osso
  em chamas. A labareda por cima é a da tocha (flame_1 e flame_2).
- eye_switch e eye_switch_open: o olho de pedra, fechado e aberto.
- eye_door_mark: o olho gravado na porta do olho.

Uso, de dentro de tools/art: python3 boomerang.py
"""

import math
import pathlib

import rim

SOURCE = pathlib.Path(__file__).resolve().parent.parent.parent / "art" / "source"

OUTLINE = "#262335"
CREAM = "#f4f1ea"
WHITE = "#ffffff"
SHADE = "#c7c1cf"
EMBER_DARK = "#9c2338"
EMBER = "#f08c2e"
EMBER_LIGHT = "#f7c53a"
EMBER_CORE = "#fff1a8"


def _write(name, comment, palette, rows=None, base=None):
    lines = ["# " + line for line in comment] + ["paleta"]
    lines += ["%s %s" % (key, color) for key, color in palette]
    if base:
        lines.append("usa " + base)
    else:
        lines.append("pixels")
        lines += rows
    (SOURCE / (name + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


BONE_PALETTE = [("o", OUTLINE), ("w", CREAM), ("c", WHITE), ("m", SHADE)]
EMBER_PALETTE = [("o", EMBER_DARK), ("w", EMBER_LIGHT), ("c", EMBER_CORE), ("m", EMBER)]


def _eye_switch(open_eye):
    """Olho de pedra: um bloco de pedra com o olho no meio. Fechado, a
    pálpebra é uma linha. Aberto, o branco e a íris roxa."""
    width, height = 24, 26
    grid = [["."] * width for _ in range(height)]
    for y in range(2, height):
        for x in range(1, width - 1):
            edge = y in (2, height - 1) or x in (1, width - 2)
            if edge:
                grid[y][x] = "o"
            elif y < 6:
                grid[y][x] = "h"
            elif y > height - 6:
                grid[y][x] = "d"
            else:
                grid[y][x] = "s"
    cx, cy = 11.5, 13.0
    for y in range(height):
        for x in range(width):
            dx, dy = (x - cx) / 7.5, (y - cy) / 4.2
            inside = dx * dx + dy * dy <= 1.0
            if not inside:
                continue
            ring = (x - cx) ** 2 / 6.5 ** 2 + (y - cy) ** 2 / 3.2 ** 2 > 1.0
            if ring:
                grid[y][x] = "o"
            elif open_eye:
                iris = math.hypot(x - cx, y - cy) <= 2.6
                grid[y][x] = "p" if iris else "w"
            else:
                grid[y][x] = "o" if abs(y - cy) < 0.6 else "d"
    if open_eye:
        grid[12][12] = "k"
        grid[13][12] = "k"
        grid[12][11] = "k"
        grid[13][11] = "k"
        grid[11][10] = "w"
    return ["".join(row) for row in grid]


def _eye_mark():
    width, height = 16, 9
    grid = [["."] * width for _ in range(height)]
    cx, cy = 7.5, 4.0
    for y in range(height):
        for x in range(width):
            dx, dy = (x - cx) / 7.8, (y - cy) / 4.4
            if dx * dx + dy * dy > 1.0:
                continue
            ring = (x - cx) ** 2 / 6.4 ** 2 + (y - cy) ** 2 / 3.0 ** 2 > 1.0
            iris = math.hypot(x - cx, y - cy) <= 1.6
            grid[y][x] = "o" if ring or iris else "s"
    return ["".join(row) for row in grid]


STONE_PALETTE = [
    ("o", "#1b1926"),
    ("h", "#7c7b99"),
    ("s", "#55526f"),
    ("d", "#3a3750"),
    ("w", "#d6d8e6"),
    ("p", "#8a59d0"),
    ("k", "#1f1238"),
]


def _pixels(name):
    lines = (SOURCE / (name + ".txt")).read_text(encoding="utf-8").splitlines()
    return lines[lines.index("pixels") + 1 :]


def main():
    _write(
        "icon_boomerang",
        [
            "Osso bumerangue do HUD e dos baús: o osso em voo (boomerang_1) com o",
            "filete claro. Gerado por tools/art/boomerang.py.",
        ],
        BONE_PALETTE + [("R", rim.RIM)],
        rim._rimmed(_pixels("boomerang_1")),
    )
    for index in (1, 2):
        _write(
            "boomerang_fire_%d" % index,
            ["Osso bumerangue em chamas, quadro %d: os pixels do osso em brasa." % index],
            EMBER_PALETTE,
            base="boomerang_%d" % index,
        )
    _write(
        "eye_switch",
        ["Olho de pedra fechado: só o osso bumerangue o abre. tools/art/boomerang.py."],
        STONE_PALETTE,
        _eye_switch(False),
    )
    _write(
        "eye_switch_open",
        ["Olho de pedra aberto, depois de acertado pelo osso. tools/art/boomerang.py."],
        STONE_PALETTE,
        _eye_switch(True),
    )
    _write(
        "eye_door_mark",
        ["Olho gravado na porta do olho. tools/art/boomerang.py."],
        [("o", "#1b1926"), ("s", "#3a3750")],
        _eye_mark(),
    )


if __name__ == "__main__":
    main()
