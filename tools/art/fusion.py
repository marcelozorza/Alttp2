"""Desenhos da coleira de fusão e das combinações (2026-12-04).

- icon_fusion: o ícone da coleira, uma coleira vermelha fechada com uma
  medalha dourada brilhante, com o filete claro dos ícones (rim.py).
- rocket_bomb_1 e _2: a bomba voadora da bazuca, apontando para a direita,
  com o rastro de fogo atrás, em dois quadros.
- flame_jet_1 a _3: as labaredas do lança-chamas, apontando para a direita.
- iron_wall: a muralha de ferro, placas cinza chumbo com rebites.
- eternal_ice e eternal_ice_top: o gelo eterno, azul-escuro quase preto com
  veios brancos, face e topo.
- abyss: o fundo do abismo, mais escuro que o do buraco, com a corrente que
  puxa para baixo em setas apagadas.
- glide_trail_1 e _2: os sopros do rastro do voo planado.

Uso, da raiz: python3 tools/art/fusion.py && python3 tools/pixel_svg.py
"""

import pathlib
import random

from rim import _rimmed

SOURCE = pathlib.Path(__file__).resolve().parent.parent.parent / "art" / "source"


def write(name, comment, palette, rows):
    lines = ["# " + line for line in comment.splitlines()]
    lines.append("paleta")
    lines += ["%s %s" % (key, color) for key, color in palette.items()]
    lines.append("pixels")
    lines += rows
    (SOURCE / (name + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def grid(width, height, fill="."):
    return [[fill] * width for _ in range(height)]


def joined(cells):
    return ["".join(row) for row in cells]


# Ícone da coleira --------------------------------------------------------------


def icon_fusion():
    size = 22
    cells = grid(size, size)
    cx, cy = 10.5, 9.0
    # Coleira: um anel largo visto de cima, um pouco achatado.
    for y in range(size):
        for x in range(size):
            dx, dy = (x - cx) / 10.0, (y - cy) / 8.0
            d = (dx * dx + dy * dy) ** 0.5
            if 0.66 <= d <= 1.0:
                if d > 0.92 or d < 0.72:
                    cells[y][x] = "o"
                elif dy < -0.1:
                    cells[y][x] = "p"
                elif dy < 0.4:
                    cells[y][x] = "c"
                else:
                    cells[y][x] = "r"
    # Pontos de costura no couro.
    for x in range(3, 19, 3):
        y = 2 if abs(x - cx) < 6 else 3
        if cells[y][x] == "p":
            cells[y][x] = "r"
    # Argola e medalha penduradas embaixo.
    medal = [
        "...ooo...",
        "..o.o.o..",
        "...ooo...",
        "..ooooo..",
        ".oyywyyo.",
        "oyywwwyyo",
        "oywwhwwdo",
        "oyywwwydo",
        ".oyyyddo.",
        "..ooooo..",
    ]
    top = 12
    for j, row in enumerate(medal):
        for i, ch in enumerate(row):
            if ch != ".":
                x, y = 6 + i, top + j
                if y < size:
                    cells[y][x] = ch
    # Brilho em volta da medalha.
    for x, y in ((4, 15), (17, 15), (16, 13), (5, 18)):
        cells[y][x] = "w"
    rows = _rimmed(joined(cells))
    palette = {
        "o": "#1e181e",
        "r": "#9c2338",
        "c": "#d83a3f",
        "p": "#f0705c",
        "y": "#f7c53a",
        "d": "#d99a1c",
        "w": "#fff1a8",
        "h": "#ffffff",
        "R": "#a9aac2",
    }
    write(
        "icon_fusion",
        "Coleira de fusão do HUD e dos baús: a coleira vermelha fechada com a\n"
        "medalha dourada brilhante. Gerado por tools/art/fusion.py.",
        palette,
        rows,
    )


# Bomba voadora -------------------------------------------------------------------


BOMB = [
    "....aaaaaa....",
    "..aaooooooaa..",
    ".aooddddddooa.",
    ".aoddmhwwmdoa.",
    "aoddmmhwwmmdoa",
    "aoddmmwwmmmdoa",
    "aoddmmmmmmmdoa",
    "aodddmmmmmddoa",
    "aoddddmmddddoa",
    ".aoddddddddoa.",
    ".aaoooooooaa..",
    "...aaaaaaaa...",
]


def rocket(frame):
    width, height = 30, 14
    cells = grid(width, height)
    rng = random.Random(30 + frame)
    # Rastro de fogo: mais largo e quente junto da bomba.
    for x in range(0, 18):
        reach = 1.0 + 4.5 * x / 17.0 + rng.uniform(-0.8, 0.8)
        for y in range(height):
            d = abs(y - 6.5)
            if d <= reach:
                heat = (reach - d) / max(reach, 1.0) + x / 40.0
                if heat > 0.75:
                    cells[y][x] = "w"
                elif heat > 0.5:
                    cells[y][x] = "y"
                elif heat > 0.25:
                    cells[y][x] = "f"
                else:
                    cells[y][x] = "e"
    for j, row in enumerate(BOMB):
        for i, ch in enumerate(row):
            if ch != ".":
                cells[1 + j][16 + i] = ch
    palette = {
        "a": "#1e181e",
        "o": "#0e0b0d",
        "d": "#1b1926",
        "m": "#3a3750",
        "h": "#55526f",
        "w": "#fff1a8",
        "y": "#f7c53a",
        "f": "#f08c2e",
        "e": "#c85a1e",
    }
    write(
        "rocket_bomb_%d" % frame,
        "Bomba voadora da bazuca, para a direita, com o rastro de fogo, quadro %d.\n"
        "Gerado por tools/art/fusion.py." % frame,
        palette,
        joined(cells),
    )


# Labaredas do lança-chamas ------------------------------------------------------


def flame(frame):
    width, height = 18, 14
    cells = grid(width, height)
    rng = random.Random(50 + frame)
    for y in range(height):
        for x in range(width):
            # Gota deitada: redonda na frente, pontas soltas atrás.
            dx = (x - 11.0) / (7.0 if x < 11 else 6.0)
            dy = (y - 6.5) / 6.5
            wobble = 0.15 * ((x + frame * 3) % 4 - 1.5) / 1.5
            d = (dx * dx + dy * dy) ** 0.5 + wobble * (x < 11) + rng.uniform(-0.06, 0.06)
            if d < 0.35:
                cells[y][x] = "w"
            elif d < 0.6:
                cells[y][x] = "y"
            elif d < 0.85:
                cells[y][x] = "f"
            elif d < 1.0:
                cells[y][x] = "e"
    palette = {"w": "#fff1a8", "y": "#f7c53a", "f": "#f08c2e", "e": "#c85a1e"}
    write(
        "flame_jet_%d" % frame,
        "Labareda do lança-chamas, para a direita, quadro %d.\n"
        "Gerado por tools/art/fusion.py." % frame,
        palette,
        joined(cells),
    )


# Muralha de ferro ------------------------------------------------------------------


def iron_wall():
    cells = grid(32, 32, "m")
    for y in range(32):
        for x in range(32):
            # Duas placas de altura, emendadas em x=16 e em y=15, com borda
            # clara no alto e à esquerda e escura embaixo e à direita.
            px, py = x % 16, (y - 2) % 15
            if y < 2:
                cells[y][x] = "l"
            elif y >= 30:
                cells[y][x] = "o"
            elif py == 0 or px == 0:
                cells[y][x] = "h"
            elif py == 14 or px == 15:
                cells[y][x] = "d"
            elif (x * 7 + y * 3) % 23 == 0:
                cells[y][x] = "n"
    # Rebites nos cantos de cada placa, com o brilho em cima.
    for top in (2, 17):
        for left in (0, 16):
            for rx, ry in ((left + 3, top + 3), (left + 12, top + 3), (left + 3, top + 11), (left + 12, top + 11)):
                cells[ry][rx] = "w"
                cells[ry][rx + 1] = "h"
                cells[ry + 1][rx] = "h"
                cells[ry + 1][rx + 1] = "d"
    # Faixa de ferro mais escura no meio, presa por rebites.
    for x in range(32):
        cells[16][x] = "d"
    palette = {
        "l": "#a9aac2",
        "w": "#d6d8e6",
        "h": "#7c7b99",
        "m": "#55526f",
        "n": "#3a3750",
        "d": "#262335",
        "o": "#1e181e",
    }
    write(
        "iron_wall",
        "Muralha de ferro: placas cinza chumbo rebitadas. Só a bazuca abre.\n"
        "Gerado por tools/art/fusion.py.",
        palette,
        joined(cells),
    )


# Gelo eterno ---------------------------------------------------------------------


def eternal_ice():
    rng = random.Random(23)
    top = grid(32, 32, "a")
    for y in range(32):
        for x in range(32):
            if rng.random() < 0.05:
                top[y][x] = "c"
    # Veios brancos que atravessam o topo.
    x = 4
    for y in range(32):
        top[y][x % 32] = "v"
        if y % 3 == 0:
            x += 1
    y = 20
    for x in range(14, 32):
        top[y][x] = "b"
        if x % 4 == 0:
            y -= 1
    write(
        "eternal_ice_top",
        "Gelo eterno, o topo das casas com outra casa de gelo ao sul: azul\n"
        "escuro com veios brancos. Gerado por tools/art/fusion.py.",
        {"a": "#141a3c", "c": "#1a2452", "v": "#c6efff", "b": "#6cc3f2"},
        joined(top),
    )
    face = grid(32, 32, "a")
    for y in range(32):
        for x in range(32):
            if y < 9:
                face[y][x] = "c" if rng.random() < 0.08 else "t"
            elif y == 9:
                face[y][x] = "v"
            elif y >= 31:
                face[y][x] = "e"
            elif y >= 29:
                face[y][x] = "d"
            elif rng.random() < 0.04:
                face[y][x] = "c"
    # Veios na face: rachaduras brancas descendo.
    for start, lean in ((6, 1), (19, -1), (26, 1)):
        x = start
        for y in range(10, 29):
            face[y][x] = "v" if y % 5 else "b"
            if y % 4 == 0:
                x = max(1, min(30, x + lean))
    face[3][8] = "v"
    face[4][9] = "v"
    face[2][22] = "v"
    write(
        "eternal_ice",
        "Gelo eterno, a casa de baixo: topo, a borda de geada e a face quase\n"
        "preta com os veios. Gerado por tools/art/fusion.py.",
        {
            "t": "#141a3c",
            "a": "#1f1238",
            "c": "#1a2452",
            "v": "#c6efff",
            "b": "#6cc3f2",
            "d": "#141a3c",
            "e": "#0e0b0d",
        },
        joined(face),
    )


# Abismo ------------------------------------------------------------------------------


def abyss():
    rng = random.Random(41)
    cells = grid(32, 32, "k")
    # Setas apagadas para baixo, em colunas desencontradas: a corrente.
    for column, offset in ((5, 0), (16, 9), (26, 4)):
        for start in range(offset, 32 + 16, 16):
            for i in range(5):
                y = start + i
                if 0 <= y < 32:
                    for side in (-1, 1):
                        x = column + side * (4 - i)
                        if 0 <= x < 32:
                            cells[y][x] = "n" if i < 4 else "p"
    # Névoa: fiapos que descem.
    for _ in range(18):
        x = rng.randrange(32)
        y = rng.randrange(28)
        for k in range(rng.randrange(2, 5)):
            if y + k < 32 and cells[y + k][x] == "k":
                cells[y + k][x] = "m"
    write(
        "abyss",
        "Fundo do abismo: mais escuro que o buraco, com a corrente que puxa\n"
        "para baixo em setas apagadas e fiapos de névoa. Gerado por\n"
        "tools/art/fusion.py.",
        {"k": "#0e0b0d", "m": "#141a3c", "n": "#1f1238", "p": "#2e1a4f"},
        joined(cells),
    )


# Rastro do voo planado ----------------------------------------------------------


def glide_trail():
    shapes = [
        [
            "..wwww....",
            ".wccccww..",
            "wcc..cccw.",
            ".ww...cw..",
            "......w...",
        ],
        [
            "....www...",
            "..wwcccw..",
            ".wccc..cw.",
            "wcw....w..",
            ".w........",
        ],
    ]
    for i, rows in enumerate(shapes, 1):
        write(
            "glide_trail_%d" % i,
            "Sopro do rastro do voo planado, quadro %d. Gerado por tools/art/fusion.py." % i,
            {"w": "#f4f1ea", "c": "#c6efff"},
            rows,
        )


def main():
    icon_fusion()
    for frame in (1, 2):
        rocket(frame)
    for frame in (1, 2, 3):
        flame(frame)
    iron_wall()
    eternal_ice()
    abyss()
    glide_trail()


if __name__ == "__main__":
    main()
