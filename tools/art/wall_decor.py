"""Adornos da face de parede das dungeons, redesenhados em 2026-12-04 com o
acabamento de GBA (Zelda Minish Cap) que Marcelo aprovou no mundo de fora:
a tocha de parede e as chamas (laranja e azul), o estandarte do castelo, a
trepadeira das ruínas, as estalactites da geleira, a teia de canto e o tile
do tapete do castelo. O candelabro (tools/art/candelabra.py) é o padrão de
qualidade e não é tocado aqui.

Os desenhos são escritos à mão em grades (Canvas.rows), salvo a teia e o
tapete, que são geometria. Tocha, estandarte e estalactites ganham o
contorno de fora de 2 pixels em tinta, dentro do quadro (dois anéis de
Canvas.outline); chamas, trepadeira, teia e tapete não têm contorno de tinta.

Uso: cd tools/art && python3 wall_decor.py && python3 ../pixel_svg.py
"""

from canvas import Canvas
from thicken import MARK

INK = "#1e181e"
THICK = MARK.lstrip("# ")


def thick_outline(c):
    """Contorno de fora de 2 pixels em tinta."""
    c.outline(INK)
    c.outline(INK)


# Tocha ----------------------------------------------------------------------

TORCH_COLORS = {
    "Y": "#fff1a8",
    "y": "#f7c53a",
    "g": "#d99a1c",
    "b": "#b87a18",
    "n": "#8a5a3c",
    "w": "#a9aac2",
    "l": "#7c7b99",
    "m": "#55526f",
    "d": "#3a3750",
    "k": "#2a2329",
}

# Cuia de bronze com a boca larga, bojo de ferro, colar de bronze e a placa
# de ferro rebitada que prende a tocha na parede, com um pingente embaixo.
TORCH_ROWS = [
    "yYYyyyygggbb",
    "bgggggbbbbnn",
    "wwllmmmmmddk",
    ".wllmmmmddk.",
    ".llmmmmmddk.",
    "..llmmmddk..",
    "..lmmmmdkk..",
    ".myYgggggbk.",
    ".mlbbbbnnlk.",
    ".mddlmdkddk.",
    ".mddlmdkddk.",
    ".mldlmdkdlk.",
    ".dkyYggbnkk.",
    "...gggbbn...",
    ".....bn.....",
]


def torch():
    """O quadro tem 30 de altura e a tocha ocupa as 19 linhas de baixo: o
    vão de cima é o lugar da chama. O jogo centra o quadro na casa, então a
    cuia fica no meio da face da parede e a ponta da chama não passa do
    topo da casa (com a chama no alto, ela saía da tela na parede de cima)."""
    c = Canvas(16, 30)
    c.rows(2, 13, TORCH_ROWS, TORCH_COLORS)
    thick_outline(c)
    return c


# Chamas ---------------------------------------------------------------------

FLAME_ROWS = [
    [
        ".......R......",
        "......RrR.....",
        ".....rooR..R..",
        ".....royor.r..",
        "....rooyor.r..",
        "..R.royyorrr..",
        ".rroyyyYyyor..",
        ".royyYYYyyor..",
        ".royYYYYYyoor.",
        "roryYYYYYYyor.",
        "royyYYYYYYyor.",
        "royyYYYYYYyor.",
        ".royYYYYYyor..",
        ".royyYYYyyor..",
        "..roooyyyor...",
        "...rrooorr....",
    ],
    [
        "....R.........",
        "....rR......R.",
        "..R..roor.....",
        "..r..royor.R..",
        "..rr.royyor.r.",
        "...rroyyyoorr.",
        "..royyYYYyyor.",
        "..royYYYYyyor.",
        ".royYYYYYyoor.",
        "roryYYYYYYyor.",
        "royyYYYYYYyor.",
        "royyYYYYYYyor.",
        ".royYYYYYyor..",
        ".royyYYYyyor..",
        "..roooyyyor...",
        "...rrooorr....",
    ],
]
FLAME_ORANGE = {"R": "#d83a3f", "r": "#c85a1e", "o": "#f08c2e", "y": "#f7c53a", "Y": "#fff1a8"}
FLAME_BLUE = {"R": "#305cba", "r": "#3b7bdc", "o": "#6cc3f2", "y": "#c6efff", "Y": "#ffffff"}


def flame(frame, colors):
    c = Canvas(14, 16)
    c.rows(0, 0, FLAME_ROWS[frame], colors)
    return c


# Estandarte -----------------------------------------------------------------

BANNER_COLORS = {
    "Y": "#fff1a8",
    "y": "#f7c53a",
    "g": "#d99a1c",
    "b": "#b87a18",
    "n": "#8a5a3c",
    "D": "#5e1830",
    "d": "#7c1d34",
    "r": "#9c2338",
    "h": "#ba2e3b",
    "H": "#d83a3f",
}
# Dobras do pano, coluna a coluna, com a luz vinda da esquerda.
FOLDS = "hrrdrhrrdrrd"
# Pata de cachorro dourada, o brasão do Giorgino.
PAW = [
    "..Yy..Yy..",
    "..yg..yg..",
    "Yy......Yy",
    "yg......yg",
    "...Yyyg...",
    "..Yyyyyg..",
    ".Yyyyyyyg.",
    ".yyyyyyyg.",
    "..gbbbbg..",
]


def banner():
    c = Canvas(20, 44)
    x0, y0 = 2, 2  # canto de dentro do contorno; o miolo tem 16 por 40
    # Pano: 14 de largura, da linha 3 à ponta em V.
    for row in range(3, 39):
        k = max(0, row - 32)
        left, right = 1 + k, 14 - k
        for col in range(left, right + 1):
            if col == left:
                color = "y"
            elif col == right:
                color = "b"
            else:
                color = FOLDS[(col - 2) % len(FOLDS)]
            if k and col in (left + 1, right - 1):
                color = "g" if col == left + 1 else "n"
            c.px(x0 + col, y0 + row, BANNER_COLORS[color])
    # Sombra do varão sobre o pano e as faixas douradas de cima e de baixo.
    for col in range(2, 14):
        c.px(x0 + col, y0 + 3, BANNER_COLORS["D"])
        c.px(x0 + col, y0 + 6, BANNER_COLORS["g" if col < 8 else "b"])
        c.px(x0 + col, y0 + 7, BANNER_COLORS["D"])
        c.px(x0 + col, y0 + 29, BANNER_COLORS["g" if col < 8 else "b"])
        c.px(x0 + col, y0 + 30, BANNER_COLORS["D"])
    for col in range(2, 14, 2):
        c.px(x0 + col, y0 + 6, BANNER_COLORS["y"])
        c.px(x0 + col, y0 + 29, BANNER_COLORS["y"])
    # Pata, com sombra bordada embaixo e à direita.
    px0, py0 = x0 + 3, y0 + 13
    for dy, line in enumerate(PAW):
        for dx, ch in enumerate(line):
            if ch != ".":
                c.px(px0 + dx + 1, py0 + dy + 1, BANNER_COLORS["D"])
    c.rows(px0, py0, PAW, BANNER_COLORS)
    # Varão de bronze com as pontas redondas, e a borla na ponta do V.
    c.rows(
        x0,
        y0,
        [
            "Yg............Yg",
            "yYyyyyyyyyyyyyyg",
            "gbbbbbbbbbbbbbbn",
        ],
        BANNER_COLORS,
    )
    c.rows(x0 + 7, y0 + 39, ["yg"], BANNER_COLORS)
    thick_outline(c)
    return c


# Trepadeira -----------------------------------------------------------------

VINE_COLORS = {
    "K": "#12332f",
    "d": "#1f5a3a",
    "s": "#27703f",
    "m": "#2f8a45",
    "L": "#59b84c",
    "H": "#a4dc5a",
}
# Folhas pontudas que pendem para fora do caule.
LEAF_RIGHT = ["HLL..", ".mLLm", "...md"]
LEAF_LEFT = ["..LLH", "mLLm.", "dm..."]
# Coluna do caule em cada linha, de cima para baixo: zigue-zague de 5 e 6.
STEM = [5, 5, 5, 6, 6, 6] * 4
# Folhas: (linha, lado). A da direita sai do caule na coluna 5, a da
# esquerda na coluna 6, para caberem no quadro com a borda.
LEAVES = [(0, "R"), (3, "L"), (6, "R"), (9, "L"), (12, "R"), (15, "L"), (18, "R"), (21, "L")]


def vine():
    c = Canvas(12, 28)
    for y, x in enumerate(STEM):
        c.px(x, y + 1, VINE_COLORS["s"])
    for row, side in LEAVES:
        x = STEM[row]
        if side == "R":
            c.rows(x + 1, row + 1, LEAF_RIGHT, VINE_COLORS)
        else:
            c.rows(x - 5, row + 1, LEAF_LEFT, VINE_COLORS)
    # Brotinho na ponta.
    c.px(STEM[-1], len(STEM) + 1, VINE_COLORS["m"])
    c.outline(VINE_COLORS["K"])
    return c


# Estalactites ---------------------------------------------------------------

ICE = {
    "W": "#ffffff",
    "c": "#cfe0f4",
    "b": "#c6efff",
    "e": "#6cc3f2",
    "f": "#9dbbe1",
    "p": "#52a0e8",
}
# Pontas penduradas: (coluna, largura, comprimento).
SPIKES = [(0, 6, 8), (9, 4, 4), (15, 6, 8), (23, 5, 6)]


def icicles():
    c = Canvas(32, 14)
    x0, y0 = 2, 2
    # Beirada de gelo, com as pontas arredondadas e gotas embaixo.
    rows = [
        ".WWWcWWWWWbWWWWWWcWWWWWbWWW.",
        "bbcbbbbfbbbbcbbbbbbbfbbbbcbe",
    ]
    c.rows(x0, y0, rows, ICE)
    for col, width, length in SPIKES:
        for i in range(length):
            w = max(1, width - (i * width) // length)
            for j in range(w):
                if w == 1:
                    color = "f" if i == length - 1 else "c"
                elif j == 0:
                    color = "W"
                elif j == w - 1:
                    color = "p"
                elif j == w - 2 and w > 3:
                    color = "e"
                else:
                    color = "b"
                c.px(x0 + col + j, y0 + 2 + i, ICE[color])
    # Traço fino azul-escuro: com os 2 pixels de tinta, a fileira de
    # estalactites virava um friso preto.
    c.outline("#1a2452")
    return c


# Teia -----------------------------------------------------------------------

def cobweb():
    c = Canvas(20, 20)
    thread, ring, glint = "#f4f1ea", "#c7c1cf", "#ffffff"
    ends = [(19, 1), (18, 9), (14, 14), (9, 18), (1, 19)]
    steps = (0.3, 0.58, 0.86)
    for r in steps:
        pts = [(round(x * r), round(y * r)) for x, y in ends]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            # Fio que cede para o canto no meio do vão.
            sag = 0.16 * r
            mx = round((ax + bx) / 2 * (1 - sag))
            my = round((ay + by) / 2 * (1 - sag))
            c.line(ax, ay, mx, my, ring)
            c.line(mx, my, bx, by, ring)
    for x, y in ends:
        c.line(0, 0, x, y, thread)
    for x, y in ends:
        for r in steps:
            c.px(round(x * r), round(y * r), glint)
    return c


# Tapete ---------------------------------------------------------------------

def carpet():
    """Treliça de losangos de 32 pixels, que emenda em todas as direções."""
    base, line, light, shade = "#9c2338", "#7c1d34", "#ba2e3b", "#5e1830"
    gold, gold_dark, gold_light = "#d99a1c", "#b87a18", "#f7c53a"
    c = Canvas(32, 32, base)
    for y in range(32):
        for x in range(32):
            a, b = (x + y) % 32, (x - y) % 32
            if a == 0 or b == 0:
                c.px(x, y, line)
            elif a == 31 or b == 1:
                c.px(x, y, shade)
            elif a == 1 or b == 31:
                # Luz do alto à esquerda: o lado de baixo da linha brilha.
                c.px(x, y, light)
    # Nós nos cruzamentos da treliça, só com um ponto de ouro.
    for x, y in ((0, 0), (16, 16)):
        for dx, dy, color in (
            (0, 0, gold_dark),
            (-1, 0, shade),
            (1, 0, shade),
            (0, -1, shade),
            (0, 1, shade),
        ):
            c.px((x + dx) % 32, (y + dy) % 32, color)
    # Medalhão no meio de cada losango: anel escuro e miolo dourado.
    for x, y in ((16, 0), (0, 16)):
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                d = abs(dx) + abs(dy)
                color = {3: shade, 2: light, 1: gold, 0: gold_light}.get(d)
                if color:
                    if d == 1 and (dx > 0 or dy > 0):
                        color = gold_dark
                    c.px((x + dx) % 32, (y + dy) % 32, color)
    return c


def main():
    torch().save(
        "torch",
        "Tocha de parede: cuia de bronze, bojo de ferro e placa rebitada.\n"
        "A chama é flame_1 e flame_2 (ou as azuis), desenhada por cima, piscando.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).\n" + THICK,
    )
    for i in (0, 1):
        flame(i, FLAME_ORANGE).save(
            "flame_%d" % (i + 1),
            "Chama da tocha, quadro %d.\n"
            "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04)." % (i + 1),
        )
        flame(i, FLAME_BLUE).save(
            "flame_blue_%d" % (i + 1),
            "Chama azul da geleira, quadro %d. Mesma forma de flame_%d.\n"
            "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04)." % (i + 1, i + 1),
        )
    banner().save(
        "banner",
        "Estandarte vermelho do castelo, pendurado na parede, com o brasão dourado:\n"
        "a pata de cachorro do Giorgino. Varão de bronze, dobras e ponta em V.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).\n" + THICK,
    )
    vine().save(
        "vine",
        "Trepadeira pendurada na face da parede.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).",
    )
    icicles().save(
        "icicles",
        "Estalactites de gelo penduradas na face da parede, sobre o chão.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).\n" + THICK,
    )
    cobweb().save(
        "cobweb",
        "Teia de aranha no canto de cima à esquerda da sala. Espelhada para o\n"
        "canto da direita.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).",
    )
    carpet().save(
        "carpet",
        "Tapete vermelho do castelo, o miolo: treliça de losangos com nós\n"
        "dourados. Emenda em todas as direções.\n"
        "Gerado por tools/art/wall_decor.py (redesenho de 2026-12-04).",
    )


if __name__ == "__main__":
    main()
