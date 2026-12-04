"""Buraco no chão e ícone das orelhas de voo (2026-12-04).

O buraco tem duas casas de 32 pixels: hole_face, com chão ao norte, mostra a
beira e a face de terra no alto e o fundo preto embaixo, e hole, o fundo
sozinho, para buracos vizinhos lerem como um só. Cada tema troca a paleta da
face com uma linha "usa", como os tiles de chão.

O ícone das orelhas é uma orelha de cachorro caída, preta com o miolo rosa,
com dois riscos de vento, e o filete claro dos ícones (tools/art/rim.py).

Uso, da raiz: python3 tools/art/hole.py && python3 tools/pixel_svg.py
"""

import pathlib
import random

from rim import _rimmed

SOURCE = pathlib.Path(__file__).resolve().parent.parent.parent / "art" / "source"

# Cores da face por tema: beira (g), terra clara (c), média (b), escura (a) e
# a sombra que encontra o fundo (s).
THEMES = {
    "": ("#a9aac2", "#7c7b99", "#55526f", "#3a3750", "#262335"),
    "_castle": ("#8b8aa8", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
    "_ice": ("#c6efff", "#86a9d6", "#5a7fb5", "#27409a", "#1a2452"),
    "_moss": ("#59b84c", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
}
BLACK = "#0e0b0d"
SPECK = "#1b1926"
INK = "#1e181e"


def face_rows():
    rng = random.Random(7)
    rows = []
    for y in range(32):
        row = ""
        for x in range(32):
            if y == 0:
                ch = "g"
            elif y == 1:
                ch = "o"
            elif y < 13:
                # Faixas de terra, mais escuras para baixo, com pedrinhas.
                band = "c" if y < 5 else ("b" if y < 9 else "a")
                roll = rng.random()
                if roll < 0.05:
                    band = {"c": "b", "b": "a", "a": "s"}[band]
                elif roll < 0.08 and band != "c":
                    band = {"b": "c", "a": "b"}[band]
                ch = band
            elif y < 15:
                ch = "s" if (x + y) % 3 else "a"
            else:
                ch = "d" if rng.random() < 0.03 else "k"
            row += ch
        rows.append(row)
    return rows


def deep_rows():
    rng = random.Random(11)
    return ["".join("d" if rng.random() < 0.03 else "k" for _ in range(32)) for _ in range(32)]


EAR = [
    "........................",
    "...................ooo..",
    "................ooookko.",
    "..............ookkkkkko.",
    "............ookkkkpkkko.",
    "..........ookkkpppppko..",
    ".........okkkppppppkko..",
    "........okkpppppppkko...",
    ".......okkppppppppko....",
    "......okkpppppppkko.....",
    ".....okkpppppppkko......",
    ".....okpppppppkko.......",
    "....okkpppppkkko........",
    "....okkppkkkkoo...wwww..",
    "....okkkkkooo...........",
    ".....oooo.......bbbbww..",
    "........................",
    "..............wwwww.....",
    "........................",
    ".........bbbww..........",
    "........................",
    "........................",
    "........................",
    "........................",
]


def write(name, comment, palette, rows=None, base=None):
    lines = ["# " + line for line in comment.splitlines()]
    lines.append("paleta")
    lines += ["%s %s" % (key, color) for key, color in palette.items()]
    if base:
        lines.append("usa " + base)
    else:
        lines.append("pixels")
        lines += rows
    (SOURCE / (name + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    write(
        "hole",
        "Fundo do buraco, igual em todos os temas. Gerado por tools/art/hole.py.",
        {"k": BLACK, "d": SPECK},
        deep_rows(),
    )
    for suffix, (g, c, b, a, s) in THEMES.items():
        palette = {"g": g, "o": INK, "c": c, "b": b, "a": a, "s": s, "k": BLACK, "d": SPECK}
        comment = "Buraco com chão ao norte: beira, face de terra e fundo. Gerado por tools/art/hole.py."
        if suffix:
            write("hole_face" + suffix, comment, palette, base="hole_face")
        else:
            write("hole_face", comment, palette, face_rows())
    write(
        "icon_ears",
        "Orelhas de voo do HUD e dos baús: orelha de cachorro com riscos de vento.\n"
        "Gerado por tools/art/hole.py, com o filete claro de tools/art/rim.py.",
        {
            "o": BLACK,
            "k": "#2a2329",
            "p": "#e49aa4",
            "w": "#c6efff",
            "b": "#6cc3f2",
            "R": "#a9aac2",
        },
        _rimmed(EAR),
    )


if __name__ == "__main__":
    main()
