"""Fundo do buraco, fundo do abismo e faces de buraco no acabamento de GBA
(2026-12-05).

- hole (32x32): o fundo comum dos buracos (DungeonTheme.hole_fill). Um vazio
  quase preto, com profundidade discreta: uma pedra lá no fundo, uma pedrinha,
  um reflexo apagado e poucos grãos. Tudo em tons muito próximos do preto,
  para uma área grande de buracos não mostrar a estampa repetida.
- abyss (32x32): o fundo do abismo. Mais vazio que o buraco, sem pedra
  nenhuma (não tem fundo), com a corrente que puxa para baixo em fiapos
  verticais apagados. Substitui as setas azuis em "V" de tools/art/fusion.py,
  que destoavam numa área grande.
- hole_face (32x32) e as trocas de paleta hole_face_<tema>: a beira do buraco
  com chão ao norte. Filete claro na borda do chão, traço de tinta, a face
  de pedra ou terra com estratos e fendas, mais clara no alto (a luz vem de
  cima), e a base recortada que some no escuro, como um degrau que desce. A
  face vai até a linha 14: daí para baixo é fundo, e o abismo pinta por cima
  dessa parte (DungeonTheme.HOLE_FACE_DEPTH).

Os três emendam nos quatro lados em 32 px. A face usa as mesmas letras de
antes (g, o, c, b, a, s, k, d), então as trocas de paleta dos outros
geradores continuam valendo. hole_sky e hole_face_sky, da torre suspensa,
ficam como estão (tools/art/gba_aderecos.py).

Os geradores antigos regravariam a versão anterior: tools/art/hole.py (hole e
as faces de pedra, castelo, gelo e musgo), tools/art/fusion.py (abyss) e
kennel.py, windmill.py, mine.py e keep.py (as paletas das faces desses temas).
Depois deles, rode este.

Uso: cd tools/art && python3 gba_abismo.py && python3 ../pixel_svg.py
"""

import pathlib

SOURCE = pathlib.Path(__file__).resolve().parent.parent.parent / "art" / "source"

BLACK = "#0e0b0d"
INK = "#1e181e"
# Tons do fundo, do mais apagado ao menos apagado.
DEEP_1 = "#1b1926"
DEEP_2 = "#211a33"
DEEP_3 = "#262335"
DEEP_4 = "#2d2440"

# Paletas da face por tema: borda do chão (g), face clara (c), média (b),
# escura (a) e a sombra que encontra o fundo (s). A face fica sempre mais
# escura que o chão do tema e o filete mais claro, para ler como degrau.
FACE_THEMES = {
    "": ("#a9aac2", "#7c7b99", "#55526f", "#3a3750", "#262335"),
    "_castle": ("#8b8aa8", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
    "_ice": ("#c6efff", "#86a9d6", "#5a7fb5", "#27409a", "#1a2452"),
    "_moss": ("#59b84c", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
    "_kennel": ("#b9824e", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
    "_windmill": ("#e8c98e", "#8a5a3c", "#5c4232", "#3b2530", "#2a2329"),
    "_mine": ("#ddb277", "#8a5a3c", "#744c38", "#5c4232", "#3b2530"),
    "_keep": ("#8b8aa8", "#433f5a", "#2f2c42", "#262335", "#1b1926"),
}
FACE_NOTES = {
    "": "Buraco com chão ao norte: beira, face de pedra e fundo.",
    "_castle": "Buraco do castelo com chão ao norte: beira e face de terra.",
    "_ice": "Buraco do gelo com chão ao norte: beira de geada e face de gelo.",
    "_moss": "Buraco das ruínas com chão ao norte: beira de musgo e face de terra.",
    "_kennel": "Buraco do canil com chão ao norte: beira de tábua e terra.",
    "_windmill": "Buraco do moinho com chão ao norte: beira clara e terra.",
    "_mine": "Buraco da mina com chão ao norte: beira de terra e face de barro.",
    "_keep": "Buraco do castelo final com chão ao norte: beira da laje e pedra escura.",
}
# Linha em que a face termina: daí para baixo é fundo (HOLE_FACE_DEPTH = 15).
FACE_END = 15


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


def grid(fill):
    return [[fill] * 32 for _ in range(32)]


def put(cells, x, y, ch):
    cells[y % 32][x % 32] = ch


def stamp(cells, x, y, rows):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                put(cells, x + dx, y + dy, ch)


# Fundo do buraco ----------------------------------------------------------------

# Pedra lá no fundo: o corpo quase preto, a luz fraca no alto à esquerda.
ROCK = [
    ".11.",
    "1111",
]
PEBBLE = [
    "11",
]


def hole_cells():
    cells = grid("k")
    stamp(cells, 6, 19, ROCK)
    stamp(cells, 23, 6, PEBBLE)
    # Reflexo apagado, como água parada lá embaixo.
    for x in (17, 18, 19):
        put(cells, x, 27, "1")
    put(cells, 21, 27, "1")
    # Grãos soltos, desencontrados.
    for x, y in ((2, 3), (13, 9), (29, 15), (27, 23)):
        put(cells, x, y, "1")
    return cells


def hole():
    write(
        "hole",
        "Fundo do buraco, igual em todos os temas (DungeonTheme.hole_fill): um\n"
        "vazio quase preto com uma pedra lá no fundo, uma pedrinha, um reflexo\n"
        "apagado e poucos grãos. Emenda nos quatro lados.\n"
        "Gerado por tools/art/gba_abismo.py.",
        {"k": BLACK, "1": DEEP_1, "2": DEEP_2},
        ["".join(row) for row in hole_cells()],
    )


# Fundo do abismo ----------------------------------------------------------------


def abyss():
    cells = grid("k")
    # Fiapos da corrente que puxa para baixo: verticais, de comprimentos e
    # colunas desencontrados, mais claros na ponta de baixo.
    for x, y, length in ((3, 2, 5), (12, 17, 6), (19, 7, 4), (27, 22, 5), (8, 27, 4), (24, 0, 4), (30, 9, 3)):
        put(cells, x, y, "1")
        for i in range(1, length):
            put(cells, x, y + i, "2")
    # Grãos que caem, soltos.
    for x, y in ((15, 3), (6, 13), (21, 29), (1, 21)):
        put(cells, x, y, "1")
    write(
        "abyss",
        "Fundo do abismo: mais vazio que o buraco, sem pedra (não tem fundo),\n"
        "com a corrente que puxa para baixo em fiapos verticais apagados.\n"
        "Emenda nos quatro lados. Gerado por tools/art/gba_abismo.py.",
        {"k": BLACK, "1": DEEP_1, "2": DEEP_2},
        ["".join(row) for row in cells],
    )


# Face do buraco -----------------------------------------------------------------


def face_rows():
    cells = grid("k")
    # Fundo de baixo: os mesmos grãos do buraco, só no tom d.
    deep = hole_cells()
    for y in range(FACE_END, 32):
        for x in range(32):
            cells[y][x] = "k" if deep[y][x] == "k" else "d"
    # Base da face, em lances retos de pedra de alturas diferentes (11 a 13),
    # e não um serrilhado, para ler como blocos e não como franja.
    runs = ((5, 12), (4, 13), (6, 12), (3, 11), (5, 12), (5, 13), (4, 12))
    bottom = []
    for length, level in runs:
        bottom += [level] * length
    assert len(bottom) == 32
    # Juntas verticais das duas fiadas de blocos, desencontradas.
    upper_joints = (7, 19, 27)
    lower_joints = (2, 13, 24)
    for x in range(32):
        cells[0][x] = "g"
        cells[1][x] = "o"
        for y in range(2, bottom[x] + 1):
            # Mais clara no alto, onde a luz pega, e mais escura para baixo.
            if y <= 3:
                ch = "c"
            elif y <= 6:
                ch = "b"
            else:
                ch = "a"
            cells[y][x] = ch
        # Junta de baixo da fiada de cima.
        cells[6][x] = "a" if x % 9 else "s"
        cells[7][x] = "s"
        # A sombra que encontra o fundo, embaixo de cada lance.
        cells[bottom[x] + 1][x] = "s"
    for x in upper_joints:
        for y in range(2, 7):
            cells[y][x] = "a"
        # Luz no canto do bloco à direita da junta.
        for y in range(2, 6):
            cells[y][x + 1] = "c"
    for x in lower_joints:
        for y in range(8, bottom[x] + 1):
            cells[y][x] = "s"
        for y in range(8, bottom[x]):
            cells[y][x + 1] = "b"
    # Linha de luz no alto da fiada de baixo.
    for x in range(32):
        if cells[8][x] == "a":
            cells[8][x] = "b"
    # Pedrinhas e lascas na face.
    for x, y in ((10, 4), (23, 3), (16, 10), (29, 9)):
        cells[y][x] = "a" if y < 6 else "s"
    return ["".join(row) for row in cells]


def faces():
    for suffix, (g, c, b, a, s) in FACE_THEMES.items():
        palette = {"g": g, "o": INK, "c": c, "b": b, "a": a, "s": s, "k": BLACK, "d": DEEP_1}
        comment = FACE_NOTES[suffix] + "\nGerado por tools/art/gba_abismo.py."
        if suffix:
            write("hole_face" + suffix, comment, palette, base="hole_face")
        else:
            write("hole_face", comment, palette, face_rows())


def main():
    hole()
    abyss()
    faces()


if __name__ == "__main__":
    main()
