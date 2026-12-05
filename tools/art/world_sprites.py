"""Desenhos do mundo de chegada decalcados das folhas do Magnific (pedido de
Marcelo em 2026-12-04: "usa o Magnific para gerar assets"). Cada peça sai da
folha pelo world_trace.py, com as cores levadas à paleta mestra, e é gravada
em art/source com o nome world_*.

Uso: python3 tools/art/world_sprites.py && python3 tools/pixel_svg.py
"""

from multiprocessing import Pool

import trace
import world_trace as W
from canvas import Canvas

LEAF = W.GREEN + W.EARTH
ROCK = W.STONE + W.GREEN + W.EARTH
RUIN = W.STONE + W.GREEN
# (nome, folha, peça, cores, tamanho do pixel ou None para medir, descrição)
PIECES = [
    ("world_tree_1", "arvores_a.png", 0, LEAF, 5.6, "Árvore grande de copa redonda."),
    ("world_tree_2", "arvores_a.png", 4, LEAF, 5.6, "Árvore grande de copa redonda, variação."),
    ("world_tree_3", "arvores_a.png", 1, LEAF, 5.6, "Árvore grande de copa em gomos."),
    ("world_tree_4", "arvores_b.png", 0, LEAF, 5.6, "Árvore grande de copa clara."),
    ("world_cypress_1", "arvores_a.png", 2, LEAF, 5.6, "Cipreste."),
    ("world_cypress_2", "arvores_b.png", 4, LEAF, 5.6, "Cipreste baixo."),
    ("world_bush_1", "arvores_a.png", 7, W.GREEN, 5.6, "Moita pequena."),
    ("world_bush_2", "arvores_a.png", 5, W.GREEN, 5.6, "Moita média."),
    ("world_bush_3", "arvores_a.png", 6, W.GREEN, 5.6, "Moita grande."),
    ("world_cave", "caverna_1.png", 0, ROCK + W.FLOWERS, 5.6, "Paredão de pedras com a boca da caverna de teste."),
    ("world_stairs", "pedras_b.png", 1, ROCK, 5.6, "Escada de pedra que sobe o barranco."),
    ("world_rock_1", "pedras_b.png", 2, ROCK, 5.6, "Pedra com musgo."),
    ("world_rock_2", "pedras_b.png", 6, ROCK, 5.6, "Pedra pequena com musgo."),
    ("world_rock_3", "pedras_b.png", 7, ROCK, 5.6, "Pedra baixa com musgo."),
    ("world_pillar", "objetos_b.png", 0, RUIN, 5.6, "Coluna de ruína com trepadeira."),
    ("world_pillar_broken", "objetos_b.png", 1, RUIN, 5.6, "Coluna de ruína quebrada."),
    ("world_ruin_wall", "objetos_b.png", 2, RUIN, 5.6, "Muro de ruína caído, com musgo."),
    ("world_fence", "objetos_b.png", 3, W.EARTH, 5.6, "Cerca de madeira de quatro mourões."),
    ("world_sign", "objetos_b.png", 4, W.EARTH, 5.6, "Placa de madeira."),
    ("world_campfire", "objetos_b.png", 5, ROCK + W.GOLD, 5.6, "Fogueira acesa num círculo de pedras."),
    ("world_pot_1", "objetos_b.png", 10, W.EARTH, 5.6, "Vaso de barro."),
    ("world_pot_2", "objetos_b.png", 11, W.EARTH + W.STONE, 5.6, "Vaso de barro largo."),
    ("world_waterfall", "objetos_b.png", 15, W.BLUE, 5.6, "Cascata."),
    ("world_bridge_stone", "pontes.png", 0, ROCK, 5.6, "Ponte de pedra norte-sul."),
    ("world_entrance_castle", "entradas_b.png", 0, W.STONE + W.PURPLE + W.RED + W.GOLD + W.GREEN, 5.6, "Portão do castelo, entrada da primeira dungeon."),
    ("world_entrance_ice", "entradas_b.png", 1, W.FROST + W.STONE + W.GREEN, 5.6, "Gruta de gelo, entrada da dungeon gelada."),
    ("world_entrance_ruins", "entradas_b.png", 2, RUIN + W.EARTH + W.GOLD, 5.6, "Templo em ruínas, entrada da dungeon das ruínas."),
    ("world_bridge_wood", "pontes.png", 2, W.EARTH, 5.6, "Ponte de tábuas leste-oeste."),
]


def build(entry):
    name, sheet, index, colors, size, text = entry
    canvas, used = W.take(sheet, index, colors, size)
    canvas = clean(drop_white_border(canvas))
    return name, canvas, used, text


def drop_white_border(c):
    """Tira o branco ligado à borda, que o decalque toma por desenho quando
    o próprio desenho tem branco (espuma da cascata)."""
    todo = [(x, y) for x in range(c.w) for y in (0, c.h - 1)] + [(x, y) for y in range(c.h) for x in (0, c.w - 1)]
    while todo:
        x, y = todo.pop()
        if 0 <= x < c.w and 0 <= y < c.h and c.p[y][x] == "#ffffff":
            c.p[y][x] = None
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return c


def clean(c):
    """Fica só com a maior peça ligada (tira respingos da folha)."""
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
    out = Canvas(c.w, c.h)
    for x, y in keep:
        out.p[y][x] = c.p[y][x]
    return out.crop()


def cliff():
    """Paredão de terra: um trecho da faixa do Magnific entre duas frestas,
    para repetir de lado sem costura, com 64 de altura (duas casas)."""
    path = W.SHEETS / "barranco_2.png"
    box = W.pieces(path)[0]
    c = trace.trace(path, (box[0] + 420, box[1], box[0] + 1660, box[3]), 6.4, W.EARTH + W.GREEN + W.INKS)
    # Coluna mais escura perto de cada ponta: a fresta entre blocos.
    def darkness(x):
        return sum(1 for y in range(c.h // 3, c.h) if c.p[y][x] in ("#3b2530", "#5c4232", "#1e181e"))

    left = max(range(4, 40), key=darkness)
    right = max(range(c.w - 40, c.w - 4), key=darkness)
    # A linha de cima é sobra do fundo da folha.
    top = 0
    while sum(1 for v in c.p[top][left:right] if v in (None, "#dff29a", "#f3dfa6")) > (right - left) // 3:
        top += 1
    out = Canvas(right - left, c.h - top)
    for y in range(out.h):
        out.p[y] = c.p[y + top][left:right]
    return out


if __name__ == "__main__":
    with Pool(8) as pool:
        for name, canvas, used, text in pool.imap_unordered(build, PIECES):
            canvas.save(name, text + "\nDecalcada de uma folha do Magnific por tools/art/world_sprites.py.")
            print(name, canvas.w, canvas.h, "pixel", used)
    strip = cliff()
    strip.save("world_cliff", "Paredão de terra do barranco, repete de lado.\nDecalcado de uma folha do Magnific por tools/art/world_sprites.py.")
    print("world_cliff", strip.w, strip.h)
