"""Fonte de pixel do Giorgino, desenhada letra a letra.

Nos dois tamanhos menores, cada letra nasce numa grade de 7 pixels de altura e é
ampliada com as diagonais alisadas: duas vezes em ui/font/giorgino e três em
giorgino_big. Um "@" é um canto vivo, que não se arredonda: sem ele o D ficava
igual ao O. O til não cabe nessa grade e é desenhado no tamanho final. A letra dos
títulos, giorgino_title, tem grade própria (tools/pixel/title_letters.py), com
contorno em volta, para se ler sobre a pintura.

A sombra já vai no desenho, para o texto ler sobre qualquer fundo. O formato é o
BMFont, que o Godot importa como fonte. Tem as letras, os números, a pontuação e os
acentos do português.

    python3 -m tools.pixel.font
"""

import pathlib
import zlib

import numpy as np
from PIL import Image

from . import fx, palette, title_letters

OUT = pathlib.Path(__file__).resolve().parents[2] / "ui" / "font"
# Linhas acima das maiúsculas, para os acentos, e abaixo, para as pernas.
ABOVE, BODY, BELOW = 3, 7, 2
HEIGHT = ABOVE + BODY + BELOW

GLYPHS = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "@###./#...#/#...#/####./#...#/#...#/@###.",
    "C": ".###./#...#/#..../#..../#..../#...#/.###.",
    "D": "@###./#...#/#...#/#...#/#...#/#...#/@###.",
    "E": "@####/#..../#..../####./#..../#..../@####",
    "F": "@####/#..../#..../####./#..../#..../#....",
    "G": ".###./#...#/#..../#.##@/#...#/#...#/.###.",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./.#./###",
    "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../@####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#.#.#/#..##/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "@###./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "@###./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/.#.#./.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "####@/....#/...#./..#../.#.../#..../@####",
    "a": "...../...../.###./....#/.####/#...#/.###@",
    "b": "#..../#..../####./#...#/#...#/#...#/@###.",
    "c": "..../..../.###/#.../#.../#.../.###",
    "d": "....#/....#/.####/#...#/#...#/#...#/.###@",
    "e": "...../...../.###./#...#/#####/#..../.###.",
    "f": "..##/.#../###./.#../.#../.#../.#..",
    "g": "...../...../.###@/#...#/#...#/#...#/.####/....#/.###.",
    "h": "#..../#..../####./#...#/#...#/#...#/#...#",
    "i": "#/./#/#/#/#/#",
    "j": "..#/.../..#/..#/..#/..#/..#/..#/##.",
    "k": "#.../#.../#..#/#.#./##../#.#./#..#",
    "l": "#./#./#./#./#./#./.#",
    "m": "...../...../@#.#./#.#.#/#.#.#/#.#.#/#.#.#",
    "n": "...../...../@###./#...#/#...#/#...#/#...#",
    "o": "...../...../.###./#...#/#...#/#...#/.###.",
    "p": "...../...../@###./#...#/#...#/#...#/####./#..../#....",
    "q": "...../...../.###@/#...#/#...#/#...#/.####/....#/....#",
    "r": "..../..../#.##/##../#.../#.../#...",
    "s": "..../..../.###/#.../.##./...#/###.",
    "t": ".#../.#../###./.#../.#../.#../..##",
    "u": "...../...../#...#/#...#/#...#/#...#/.###@",
    "v": "...../...../#...#/#...#/#...#/.#.#./..#..",
    "w": "...../...../#...#/#.#.#/#.#.#/#.#.#/.#.#.",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
    "y": "...../...../#...#/#...#/#...#/#...#/.####/....#/.###.",
    "z": "...../...../####@/...#./..#../.#.../@####",
    "0": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": ".###./#...#/....#/..##./....#/#...#/.###.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "@####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.",
    "7": "####@/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    ".": "././././././#",
    ",": "../../../../../.#/.#/#.",
    ":": "./././#/././#",
    "!": "#/#/#/#/#/./#",
    "?": ".###./#...#/....#/...#./..#../...../..#..",
    "-": ".../.../.../###/.../.../...",
    "'": "#/#/./././././.",
    '"': "#.#/#.#/.../.../.../.../...",
    "(": ".#/#./#./#./#./#./.#",
    ")": "#./.#/.#/.#/.#/.#/#.",
    "/": "....#/...#./...#./..#../.#.../.#.../#....",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "=": "..../..../####/..../####/..../....",
    "%": "##..#/##.#./...#./..#../.#.../.#.##/#..##",
    "<": "...#/..#./.#../#.../.#../..#./...#",
    ">": "#.../.#../..#./...#/..#./.#../#...",
    "º": ".##./#..#/#..#/.##./..../####/....",
}

ACCENTS = {
    "acute": ["..#", ".#."],
    "grave": ["#..", ".#."],
    "circ": [".#.", "#.#"],
    "tilde": [],
}
# O til de cada ampliação, uma onda contínua. Na grade de 7 ele saía em dois riscos, e
# "Botão" virava "Botőo".
TILDES = {
    2: [".###....", "#####.##", "##.#####", "....###."],
    3: ["..####......", ".#######..##", "############", "##..#######.", "......####.."],
}
# Letra acentuada: (letra base, acento). O "i" acentuado perde o pingo.
COMPOSED = {
    "á": ("a", "acute"), "à": ("a", "grave"), "â": ("a", "circ"), "ã": ("a", "tilde"),
    "é": ("e", "acute"), "ê": ("e", "circ"), "í": ("i", "acute"),
    "ó": ("o", "acute"), "ô": ("o", "circ"), "õ": ("o", "tilde"), "ú": ("u", "acute"),
    "Á": ("A", "acute"), "À": ("A", "grave"), "Â": ("A", "circ"), "Ã": ("A", "tilde"),
    "É": ("E", "acute"), "Ê": ("E", "circ"), "Í": ("I", "acute"),
    "Ó": ("O", "acute"), "Ô": ("O", "circ"), "Õ": ("O", "tilde"), "Ú": ("U", "acute"),
}  # fmt: skip
CEDILLA = {"ç": "c", "Ç": "C"}
CHARS = sorted([*GLYPHS, *COMPOSED, *CEDILLA])
SPACE_WIDTH = 3


def glyph_rows(ch):
    """Linhas de um caractere numa caixa de HEIGHT de altura."""
    if ch in COMPOSED:
        base, accent = COMPOSED[ch]
        body = GLYPHS[base].split("/")
        if base == "i":
            body = [".#.", "...", ".#.", ".#.", ".#.", ".#.", ".#."]
            body[0] = "..."
        width = max(len(r) for r in body)
        mark = ACCENTS[accent]
        mark_width = max((len(r) for r in mark), default=0)
        width = max(width, mark_width)
        rows = ["." * width for _ in range(HEIGHT)]
        for i, row in enumerate(body):
            rows[ABOVE + i] = row.ljust(width, ".")
        # Minúscula: o acento fica logo acima da altura do "x", com 1 de vão.
        top = 0 if base.isupper() else ABOVE - 1
        if base.isupper():
            top = 0
        left = (width - mark_width) // 2
        for i, row in enumerate(mark):
            rows[top + i] = ("." * left + row).ljust(width, ".")
        return rows
    if ch in CEDILLA:
        body = GLYPHS[CEDILLA[ch]].split("/")
        width = max(len(r) for r in body)
        rows = ["." * width for _ in range(HEIGHT)]
        for i, row in enumerate(body):
            rows[ABOVE + i] = row.ljust(width, ".")
        mid = width // 2
        rows[ABOVE + BODY] = ("." * mid + "#").ljust(width, ".")
        rows[ABOVE + BODY + 1] = ("." * (mid - 1) + "#").ljust(width, ".")
        return rows
    body = [r for r in GLYPHS[ch].split("/")]
    width = max(len(r) for r in body)
    rows = ["." * width for _ in range(HEIGHT)]
    for i, row in enumerate(body):
        rows[ABOVE + i] = row.ljust(width, ".")
    return rows


def _double(_a, b, _c, d, e, f, _g, k, _i):
    """Os 4 pixels do ponto e, pela regra Scale2x."""
    return [
        b if d == b and d != k and b != f else e,
        f if b == f and b != d and f != k else e,
        d if k == d and k != f and d != b else e,
        k if f == k and f != b and k != d else e,
    ]


def _triple(a, b, c, d, e, f, g, k, i):
    """Os 9 pixels do ponto e, pela regra Scale3x."""
    if b == k or d == f:
        return [e] * 9
    return [
        d if d == b else e,
        b if (d == b and e != c) or (b == f and e != a) else e,
        f if b == f else e,
        d if (d == b and e != g) or (d == k and e != a) else e,
        e,
        f if (b == f and e != i) or (k == f and e != c) else e,
        d if d == k else e,
        k if (d == k and e != i) or (k == f and e != g) else e,
        f if k == f else e,
    ]


RULES = {1: lambda *near: [near[4]], 2: _double, 3: _triple}


def enlarged(rows, scale):
    """Amplia uma letra alisando as diagonais, menos nos cantos vivos."""
    h, w = len(rows), len(rows[0])
    solid = [row.replace("@", "#") for row in rows]

    def at(x, y):
        return solid[y][x] if 0 <= x < w and 0 <= y < h else "."

    out = [["."] * (w * scale) for _ in range(h * scale)]
    for y in range(h):
        for x in range(w):
            near = [at(x + i, y + j) for j in (-1, 0, 1) for i in (-1, 0, 1)]
            part = ["#"] * scale**2 if rows[y][x] == "@" else RULES[scale](*near)
            for n, value in enumerate(part):
                out[y * scale + n // scale][x * scale + n % scale] = value
    return ["".join(r) for r in out]


def _letter(ch, scale):
    """Uma letra ampliada, com o til já no lugar dele, perto dela, para não encostar na
    perna da letra da linha de cima."""
    rows = enlarged(glyph_rows(ch), scale)
    base, accent = COMPOSED.get(ch, (ch, None))
    if accent != "tilde":
        return rows
    mark = TILDES[scale]
    bottom = (2 if base.isupper() else ABOVE + 1) * scale + 1
    left = (len(rows[0]) - len(mark[0])) // 2
    for i, row in enumerate(mark):
        rows[bottom - len(mark) + i] = ("." * left + row).ljust(len(rows[0]), ".")
    return rows


def _shadow(rows, reach):
    """Marca com "s" a sombra da letra, para baixo e para a direita."""
    h, w = len(rows), len(rows[0])
    out = [list(row + "." * reach) for row in rows]
    for y in range(h):
        for x in range(w + reach):
            if out[y][x] == "#":
                continue
            if any(
                0 <= x - dx < w and 0 <= y - dy < h and rows[y - dy][x - dx] == "#"
                for dy in range(reach + 1)
                for dx in range(reach + 1)
                if dx + dy <= reach + 1
            ):
                out[y][x] = "s"
    return ["".join(r) for r in out]


def build(name, scale):
    """Um dos dois tamanhos ampliados."""
    reach = scale - 1
    colors = {"#": (255, 255, 255, 255), "s": (*palette.rgb(palette.INK), 255)}
    cells = {}
    for ch in CHARS:
        rows = _shadow(_letter(ch, scale), reach)
        image = fx.blank(len(rows[0]), len(rows))
        marks = np.array([list(row) for row in rows])
        for mark, color in colors.items():
            image[marks == mark] = color
        cells[ch] = (image, len(rows[0]) - reach + scale)
    line = HEIGHT * scale
    return _save(name, cells, line, (ABOVE + BODY) * scale, line + scale, (SPACE_WIDTH + 1) * scale)


# Na letra dos títulos, o vão entre duas letras, a largura do espaço, a grossura do
# contorno, quanto a sombra desce e a altura da linha, que não conta as pernas, para as
# opções do menu ficarem juntas sem um botão passar por cima do outro.
GAP, TITLE_SPACE, EDGE, DROP, TITLE_LINE = 4, 11, 2, 3, 42
# A linha em que a letra passa ao tom de baixo, contada do alto da maiúscula, e o que
# ele tira de cada cor do texto.
SHADE_FROM = 18
SHADE = (222, 204, 212)


def build_title(name):
    """A letra dos títulos, com contorno por todos os lados e sombra embaixo. A metade
    de baixo escurece, com uma linha pontilhada na passagem."""
    cells = {}
    for ch in CHARS:
        base, accent = COMPOSED.get(ch, (CEDILLA.get(ch, ch), None))
        body = np.pad(title_letters.glyph(base, accent, ch in CEDILLA), ((EDGE, EDGE + DROP), (EDGE, EDGE)))
        edge = np.zeros_like(body)
        for down in range(-EDGE, EDGE + DROP + 1):
            for across in range(-EDGE, EDGE + 1):
                # As quinas do contorno são cortadas, e a sombra o estica para baixo.
                past = max(abs(down) if down < 0 else down - DROP, 0)
                if past + abs(across) < 2 * EDGE:
                    edge |= np.roll(body, (down, across), (0, 1))
        image = fx.blank(body.shape[1], body.shape[0])
        image[edge] = (*palette.rgb(palette.INK), 255)
        image[body] = 255
        down, across = np.mgrid[0 : body.shape[0], 0 : body.shape[1]]
        down -= EDGE + title_letters.ABOVE
        low = (down >= SHADE_FROM) | ((down == SHADE_FROM - 2) & (across % 2 == 0))
        image[body & low, :3] = SHADE
        cells[ch] = (image, body.shape[1] - 2 * EDGE + GAP)
    tall, base = title_letters.TALL, title_letters.ABOVE + title_letters.BASE
    return _save(name, cells, tall, base, TITLE_LINE, TITLE_SPACE, EDGE)


def _save(name, cells, size, base, line, space, edge=0):
    """Grava a folha e o .fnt. cells tem o desenho e o avanço de cada letra, e edge é o
    que o desenho passa do lugar da letra, à esquerda e em cima."""
    per_row = 16
    cell_w = max(image.shape[1] for image, _ in cells.values()) + 1
    cell_h = max(image.shape[0] for image, _ in cells.values()) + 1
    sheet = fx.blank(per_row * cell_w, -(-len(cells) // per_row) * cell_h)
    lines = [
        'info face="%s" size=%d bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 '
        "aa=1 padding=0,0,0,0 spacing=0,0" % (name, size),
        "common lineHeight=%d base=%d scaleW=%d scaleH=%d pages=1 packed=0"
        % (line, base, sheet.shape[1], sheet.shape[0]),
        'page id=0 file="%s.png"' % name,
        "chars count=%d" % (len(cells) + 1),
        "char id=32 x=0 y=0 width=0 height=0 xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15" % space,
    ]
    for i, (ch, (image, advance)) in enumerate(cells.items()):
        x, y = (i % per_row) * cell_w, (i // per_row) * cell_h
        h, w = image.shape[:2]
        sheet[y : y + h, x : x + w] = image
        lines.append(
            "char id=%d x=%d y=%d width=%d height=%d xoffset=%d yoffset=%d xadvance=%d page=0 chnl=15"
            % (ord(ch), x, y, w, h, -edge, -edge, advance)
        )
    picture = Image.fromarray(sheet)
    # O Godot guarda a imagem dentro da fonte e só a lê de novo quando o .fnt
    # muda, então a soma dos pixels vai no cabeçalho.
    lines[0] += " art=%08x" % zlib.crc32(picture.tobytes())
    OUT.mkdir(parents=True, exist_ok=True)
    picture.save(OUT / (name + ".png"))
    (OUT / (name + ".fnt")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(cells)


if __name__ == "__main__":
    build("giorgino", 2)
    build("giorgino_big", 3)
    print(build_title("giorgino_title"), "letras")
