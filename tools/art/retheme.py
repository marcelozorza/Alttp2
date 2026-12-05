"""Troca de paleta de um tile de pedra pela ordem de claridade.

Os tiles de pedra (art/source/floor.txt, wall_face.txt etc.) mudam de letras e
de número de cores quando são redesenhados, como no acabamento de GBA de
2026-12-04. Os temas que os reaproveitam com outras cores (mina, castelo
final, moinho) não amarram cada letra a uma cor: dão a rampa de cores do tema,
e cada cor do tile de base recebe a cor da rampa na mesma posição de claridade,
da mais escura para a mais clara.
"""

import pathlib

SOURCE = pathlib.Path(__file__).resolve().parents[2] / "art" / "source"


def luminance(color):
    """Claridade percebida de uma cor #rrggbb, de 0 a 255."""
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b


def base_palette(name):
    """Letras e cores da paleta do tile de base, como estão no arquivo."""
    palette = {}
    inside = False
    for line in (SOURCE / (name + ".txt")).read_text(encoding="utf-8").splitlines():
        if line == "paleta":
            inside = True
            continue
        if line == "pixels" or line.startswith("usa "):
            break
        if inside and line.strip():
            key, color = line.split()
            palette[key] = color
    return palette


def remap(name, ramp):
    """Paleta nova do tile de base: cada letra recebe a cor da rampa (lista de
    cores do tema, em qualquer ordem) na mesma posição de claridade."""
    base = base_palette(name)
    keys = sorted(base, key=lambda k: luminance(base[k]))
    colors = sorted(dict.fromkeys(ramp), key=luminance)
    result = {}
    for i, key in enumerate(keys):
        index = 0 if len(keys) == 1 else round(i * (len(colors) - 1) / (len(keys) - 1))
        result[key] = colors[index]
    return result
