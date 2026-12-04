"""Toupeira gigante de broca, chefe da Mina Funda (dungeon 7), na arte de GBA.

Pedido de Marcelo em 2026-12-04: a arte provisória dos chefes, desenhada por
programa (tools/art/mine.py), passa a vir de folhas geradas no Magnific e
decalcadas para a paleta do jogo, como o mundo de fora. As folhas ficam fora
do repositório, em /mnt/project-files/dungeons-gba/magnific/drill_mole/:
a2.png (em pé, aviso e tonta) e b2.png (o passo, agarrada, meio enterrada e
o monte de terra), geradas com a folha do Rottweiler como referência de
estilo e a2 como referência do personagem.

Os quadros guardam o que enemies/drill_mole.gd espera: 72 por 68 pixels, os
pés na última linha e o meio no x 36. Em pé e o passo se alternam no andar;
o aviso tem as garras para cima e a broca em brasa (laranja); agarrada à
parede, de braços abertos para cima; tonta, sentada e de olhos em xis (só
aí a espada fere); meio enterrada, saindo da cratera; e o monte de terra,
38 por 14, que corre debaixo do chão atrás do Giorgino.

O decalque usa o mesmo passo de pixel em todos os quadros (a mesma escala) e
as mesmas cores. Depois o gerador retoca à mão: olhos, xis da tonta, pernas
da agarrada (encolhidas para caber no quadro) e o contorno de 2 pixels.

Uso, de dentro de tools/art: python3 gba_drill_mole.py && python3 ../pixel_svg.py
"""

import pathlib

import trace
import world_trace
from canvas import Canvas

SHEETS = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/drill_mole")
INK = "#1e181e"
BLACK = "#0e0b0d"
# Pelo, do escuro ao claro, em roxo acinzentado: separa do chão de pedra.
FUR = ["#2d2440", "#40335c", "#574779", "#6f5d96"]
PINK = ["#8d8798", "#e49aa4", "#f9cfd0"]
GOLD = ["#b87a18", "#d99a1c", "#f7c53a", "#fff1a8"]
STEEL = ["#a9aac2", "#d6d8e6"]
WHITE = ["#f4f1ea", "#ffffff"]
HOT = ["#c85a1e", "#f08c2e"]
RED = "#d83a3f"
EARTH = ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e"]
COLORS = FUR + PINK + GOLD + STEEL + WHITE + [RED, BLACK, INK]
# A broca em brasa só existe no aviso.
HOT_COLORS = COLORS + HOT
# Passo de pixel do decalque: o mesmo em todos os quadros, para a mesma escala.
STEP = 7.0
W, H = 72, 68
MID = 36


def largest(c):
    """Fica só com a maior peça ligada (a cratera solta cascalho em volta)."""
    seen, best = set(), []
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] and (x, y) not in seen:
                piece, todo = [], [(x, y)]
                seen.add((x, y))
                while todo:
                    px, py = todo.pop()
                    piece.append((px, py))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            near = (px + dx, py + dy)
                            if near not in seen and c.get(*near):
                                seen.add(near)
                                todo.append(near)
                if len(piece) > len(best):
                    best = piece
    keep = set(best)
    for y in range(c.h):
        for x in range(c.w):
            if (x, y) not in keep:
                c.p[y][x] = None
    return c.crop()


def despeckle(c):
    """Pixel solto de cor que não tem vizinha igual vira a cor da maioria em
    volta: o decalque deixa respingos nas bordas entre duas cores."""
    changes = []
    for y in range(c.h):
        for x in range(c.w):
            color = c.p[y][x]
            if color is None or color in (INK, BLACK):
                continue
            near = [c.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if color in near:
                continue
            filled = [n for n in near if n is not None]
            if len(filled) == 4:
                changes.append((x, y, max(set(filled), key=filled.count)))
    for x, y, color in changes:
        c.p[y][x] = color


def ink_edge(c):
    """A borda de dentro do desenho vira tinta: o primeiro pixel do contorno."""
    marks = [(x, y) for y in range(c.h) for x in range(c.w) if c.p[y][x] and trace.is_edge(c, x, y)]
    for x, y in marks:
        c.p[y][x] = INK


def outer_ring(c):
    """O segundo pixel do contorno: um anel de tinta por fora, só no vazio
    ligado à borda do quadro (os vãos fechados no corpo ficam sem anel)."""
    outside, todo = set(), [(x, y) for x in range(c.w) for y in (0, c.h - 1)]
    todo += [(x, y) for y in range(c.h) for x in (0, c.w - 1)]
    while todo:
        x, y = todo.pop()
        if (x, y) in outside or not (0 <= x < c.w and 0 <= y < c.h) or c.p[y][x] is not None:
            continue
        outside.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    near = ((1, 0), (-1, 0), (0, 1), (0, -1))
    marks = [
        (x, y)
        for x, y in outside
        if any(c.get(x + dx, y + dy) not in (None,) for dx, dy in near)
    ]
    for x, y in marks:
        c.p[y][x] = INK


def take(sheet, index, colors=COLORS, step=STEP):
    path = SHEETS / sheet
    box = world_trace.pieces(path)[index]
    c = trace.trace(path, box, step, colors)
    c = largest(c)
    despeckle(c)
    ink_edge(c)
    return c


def drop_rows(c, first, count):
    """Tira count linhas a partir de first: encurta a barriga da agarrada,
    que na folha tem as pernas penduradas e não cabe no quadro."""
    out = Canvas(c.w, c.h - count)
    out.p = [row[:] for row in c.p[:first] + c.p[first + count :]]
    return out


def frame(c, middle=None, bottom=H - 1, w=W, h=H):
    """Põe o desenho no quadro com o meio em x e a base na linha bottom,
    deixando 1 pixel de folga para o anel de fora."""
    middle = c.w // 2 if middle is None else middle
    out = Canvas(w, h)
    out.blit(c, w // 2 - middle, bottom - c.h)
    outer_ring(out)
    return out


LAMP = [".kkkk.", "kwwllk", "kwllyk", "kllyyk", ".kkkk."]
LAMP_KEYS = {"k": "#55526f", "w": "#ffffff", "l": "#fff1a8", "y": "#f7c53a"}


def lamp(c):
    """Redesenha a lanterna do capacete, que o decalque deforma: um aro de aço
    com a luz clara e o brilho no alto à esquerda, no meio da luz da folha."""
    spots = [(x, y) for y in range(c.h // 2) for x in range(c.w) if c.p[y][x] == "#fff1a8"]
    if not spots:
        return
    cx = round(sum(x for x, _ in spots) / len(spots))
    cy = round(sum(y for _, y in spots) / len(spots))
    for j, row in enumerate(LAMP):
        for i, key in enumerate(row):
            if key != ".":
                c.p[cy - 2 + j][cx - 3 + i] = LAMP_KEYS[key]


def x_eye(c, x, y):
    """Olho em xis da toupeira tonta, 3 por 3, em coral claro para ler no
    pelo escuro."""
    for i in range(3):
        c.p[y + i][x + i] = "#f0705c"
        c.p[y + i][x + 2 - i] = "#f0705c"


PATCH_KEYS = {
    "a": INK, "f": BLACK, "p": "#e49aa4", "q": "#f9cfd0", "k": "#8d8798", "b": "#f4f1ea",
}


def patch(c, x, y, rows):
    """Retoque à mão: cada letra de rows pinta um pixel a partir de (x, y);
    o ponto apaga e o espaço deixa como está."""
    for j, row in enumerate(rows):
        for i, key in enumerate(row):
            if key == ".":
                c.p[y + j][x + i] = None
            elif key != " ":
                c.p[y + j][x + i] = PATCH_KEYS[key]


# A pata direita da tonta, que o decalque embaralha: palma rosa e quatro
# garras brancas apontando para baixo.
DIZZY_PAW = [
    "fppppppppppppaa.",
    "fqpppppppppppaa.",
    "fpppppppppppkaa.",
    "fkpppppppppkkaa.",
    "fkbbkbbkbbkbkaa.",
    "fabbabbabbabaaa.",
    "fabbabbabbabaa..",
    "faabaabaabaaa...",
]


def calm_dirt(c, top):
    """Na cratera, o pixel de tinta solto no meio da terra vira terra: o
    decalque salpica a terra de pontos pretos."""
    earth = set(EARTH)
    changes = []
    for y in range(top, c.h):
        for x in range(c.w):
            if c.p[y][x] not in (INK, BLACK):
                continue
            near = [c.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            dirt = [n for n in near if n in earth]
            if len(dirt) >= 3:
                changes.append((x, y, max(set(dirt), key=dirt.count)))
    for x, y, color in changes:
        c.p[y][x] = color


def crater(c, top):
    """Refaz à mão a cratera da meio enterrada, que o decalque deixa em
    torrões borrados: tira a terra e a tinta da folha abaixo de top, deixa o
    corpo, e desenha o buraco escuro atrás e a borda de terra na frente, com
    a luz no alto à esquerda e torrões soltos."""
    body = set(FUR + PINK + STEEL + WHITE)
    # Acima da cratera, a cor de terra é engano do decalque (garras, ponta da
    # broca): vira a cor mais comum em volta.
    for y in range(top):
        for x in range(c.w):
            if c.p[y][x] in EARTH:
                near = [c.get(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
                near = [n for n in near if n in body]
                c.p[y][x] = max(set(near), key=near.count) if near else INK
    for y in range(top, c.h):
        for x in range(c.w):
            if c.p[y][x] not in body:
                c.p[y][x] = None
    cx, cy = c.w // 2, c.h - 14

    def inside(x, y, rx, ry, oy=0):
        dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy - oy) / ry
        return dx * dx + dy * dy <= 1.0

    for y in range(top, c.h):
        for x in range(c.w):
            outer = inside(x, y, 34, 11)
            hole = inside(x, y, 23, 5, -2)
            if hole and c.p[y][x] is None:
                c.p[y][x] = EARTH[0]
            elif outer and not hole and (y >= cy - 2 or c.p[y][x] is None):
                # Borda de terra: clara no alto, escura embaixo e à direita.
                if inside(x, y, 32, 9, -1) and y < cy:
                    color = EARTH[3]
                elif y >= cy + 6 or x > cx + 24:
                    color = EARTH[1]
                else:
                    color = EARTH[2]
                c.p[y][x] = color
    # Calombos e torrões na borda.
    for x, y in ((8, 0), (14, -1), (22, -2), (50, -2), (58, -1), (63, 0)):
        c.p[cy + y - 1][x] = EARTH[3]
        c.p[cy + y - 1][x + 1] = "#ddb277"
        c.p[cy + y][x + 1] = EARTH[3]
    for x, y in ((12, 4), (30, 6), (44, 6), (56, 3)):
        c.p[cy + y][x] = EARTH[1]
        c.p[cy + y][x + 1] = EARTH[0]
    ink_edge(c)


def mound():
    """Monte de terra que corre debaixo do chão, 38 por 14, desenhado à mão
    pela folha (pequeno demais para o decalque): terra fofa em calombos, luz
    no alto à esquerda, pedrinhas cinza da mina e o contorno de 2 pixels."""
    c = Canvas(38, 14)
    c.ellipse(19, 8, 16, 4, "#5c4232")
    c.ellipse(12, 6, 7, 3, "#8a5a3c")
    c.ellipse(20, 5, 8, 3, "#8a5a3c")
    c.ellipse(27, 7, 7, 3, "#8a5a3c")
    c.ellipse(18, 9, 12, 2, "#8a5a3c")
    c.ellipse(11, 5, 4, 1, "#b9824e")
    c.ellipse(19, 4, 5, 1, "#b9824e")
    c.ellipse(26, 6, 3, 1, "#b9824e")
    for x, y in ((9, 4), (17, 3), (18, 3)):
        c.px(x, y, "#ddb277")
    # Sombra de baixo e à direita.
    for x in range(8, 32):
        if c.p[11][x]:
            c.px(x, 11, "#3b2530")
    for x, y in ((31, 9), (32, 9), (32, 8), (30, 10), (31, 10)):
        c.px(x, y, "#3b2530")
    # Pedrinhas.
    for x, y in ((14, 8), (24, 9), (29, 6)):
        c.px(x, y, "#7c7b99")
        c.px(x + 1, y, "#a9aac2")
        c.px(x, y + 1, "#55526f")
        c.px(x + 1, y + 1, "#7c7b99")
    ink_edge(c)
    outer_ring(c)
    return c


def support_middle(c):
    xs = [x for y in range(c.h - 3, c.h) for x in range(c.w) if c.p[y][x] is not None]
    return (min(xs) + max(xs) + 1) // 2


def build():
    frames = {}
    walk = take("a2.png", 0)
    frames["walk"] = frame(walk)
    step = take("b2.png", 0)
    frames["step"] = frame(step)
    windup = take("a2.png", 2, HOT_COLORS)
    frames["windup"] = frame(windup)
    dizzy = take("a2.png", 3)
    frames["dizzy"] = frame(dizzy)
    patch(frames["dizzy"], 54, 46, DIZZY_PAW)
    patch(frames["dizzy"], 52, 54, ["pppfaaaaaaaaa....."])
    x_eye(frames["dizzy"], 31, 20)
    x_eye(frames["dizzy"], 44, 21)
    cling = drop_rows(take("b2.png", 1), 43, 6)
    frames["cling"] = frame(cling, bottom=H - 1)
    dig = take("b2.png", 2, COLORS + EARTH)
    frames["dig"] = frame(dig)
    crater(frames["dig"], 37)
    outer_ring(frames["dig"])
    # Os olhos vermelhos, que na cratera o decalque leva para cor de terra.
    for x in (29, 30, 41, 42):
        frames["dig"].p[24][x] = RED
    frames["dig"].p[25][42] = FUR[1]
    frames["mound"] = mound()
    for c in frames.values():
        lamp(c)
        # Respingo vermelho no alto do capacete: só os olhos são vermelhos.
        for y in range(12):
            for x in range(c.w):
                if c.p[y][x] == RED:
                    c.p[y][x] = INK
    return frames


TEXTS = {
    "walk": "em pé, de frente",
    "step": "o passo, um pé no ar (alterna com o em pé)",
    "windup": "o aviso, garras para cima e a broca em brasa",
    "cling": "agarrada à parede, de braços abertos para cima e pernas penduradas",
    "dizzy": "tonta, sentada e de olhos em xis (só aí a espada fere)",
    "dig": "meio enterrada, saindo da cratera de terra com as garras para cima",
    "mound": "o monte de terra que corre debaixo do chão atrás do Giorgino",
}


def main():
    for name, c in build().items():
        c.save(
            "drill_mole_" + name,
            "Toupeira gigante de broca, chefe da Mina Funda: %s.\n"
            "Decalcado de uma folha do Magnific e retocado por tools/art/gba_drill_mole.py.\n"
            "Contorno de fora engrossado por tools/art/thicken.py." % TEXTS[name],
        )


if __name__ == "__main__":
    main()
