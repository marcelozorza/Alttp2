"""Coloca os objetos no mundo e decide quem é nó do jogo e quem fica pintado
no chão. Só vira nó o objeto que pode ficar na frente do personagem.

    python3 -m tools.pixel.world.place        grava world/overworld/world_layout.gd
"""

import functools
import pathlib

import numpy as np
from scipy import ndimage

from .. import sdf
from ..ground import Rng, over
from ..models import entrances
from . import layout as L
from . import meadow, scenery, terrain

T = L.T
SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "world" / "overworld" / "world_layout.gd"
# Meia largura e altura da caixa de um personagem, em pixels de arte.
ACTOR = (30, 84)
SHADOWS = {"wheat": None, "fence": (34, 6), "column": (19, 9), "sign": (13, 5), "lantern_post": (10, 5)}


@functools.lru_cache(maxsize=None)
def picture(name):
    """Desenho, pé e caixa pintada de um objeto."""
    if name in scenery.TREES:
        image, foot = scenery.TREES[name](), scenery.TREE_FOOT
    else:
        image, foot = scenery.PROPS[name](), scenery.PROP_FOOT
    ys, xs = np.nonzero(image[..., 3])
    return image, foot, (xs.min() - foot[0], ys.min() - foot[1], xs.max() + 1 - foot[0], ys.max() + 1 - foot[1])


def facade_foot(size):
    return (size[0] // 6 * 3, size[1] - 24)


def _grid(value):
    return int(round(value / 3.0)) * 3


def _kind(x, y, rng):
    """Que árvore cresce em cada canto do mundo, em casas."""
    near = lambda cx, cy, r: (x - cx) ** 2 + ((y - cy) * 1.4) ** 2 < r * r
    if near(34, 3.0, 6.2):
        return ("snow_a", "snow_b")[rng.randint(2)]
    if near(25, 3.0, 4.6):
        return ("dead_a", "dead_b")[rng.randint(2)] if y > 2.2 or rng.rand() < 0.5 else "fir_a"
    if x > 31 and y > 16:
        return ("gold_a", "gold_b", "oak_a", "gold_a")[rng.randint(4)]
    if rng.rand() < 0.26:
        return ("fir_a", "fir_b")[rng.randint(2)]
    return ("oak_a", "oak_b", "oak_c", "oak_d")[rng.randint(4)]


def _forest():
    """Mata fechada nas casas "#", em fileiras desencontradas."""
    rng = Rng(77)
    wild = L.cells("#")
    wild[L.CLIFF_ROW : L.CLIFF_ROW + 2, 2 : L.WIDTH - 2] = False
    found = []
    for row, y in enumerate(range(39, L.HEIGHT * T + 100, 42)):
        for x in range(-12 + (row % 2) * 33, L.WIDTH * T + 40, 66):
            fx, fy = _grid(x + rng.randint(-9, 10)), _grid(y + rng.randint(-6, 7))
            cx, cy = int(np.clip(fx // T, 0, L.WIDTH - 1)), int((fy - 8) // T)
            if cy >= L.HEIGHT:
                if fy > L.HEIGHT * T + 48:
                    found.append((_kind(fx / T, fy / T, rng), fx, fy))
                continue
            # Na linha de baixo a mata não pode esconder o caminho.
            if not wild[cy, cx] or (cy >= L.HEIGHT - 3 and 2 < cx < L.WIDTH - 3):
                continue
            if cy == L.HEIGHT - 1:
                continue
            found.append((_kind(fx / T, fy / T, rng), fx, fy))
    # Moitas fecham as casas de mata da penúltima linha.
    for x in range(2, L.WIDTH - 2):
        if wild[L.HEIGHT - 2, x]:
            found.append((("bush_a", "bush_b")[x % 2], _grid((x + 0.5) * T), (L.HEIGHT - 1) * T - 9))
    return found


def objects():
    """Todos os objetos, de trás para a frente: nome e pé, em pixels de arte."""
    found = _forest()
    found += [(name, _grid(x * T), _grid(y * T)) for name, x, y in L.PROPS]
    for x0, y0, w, h in L.WHEAT:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                found.append((("wheat_a", "wheat_b")[(x + y) % 2], _grid((x + 0.5) * T), (y + 1) * T))
    return sorted(found, key=lambda o: (o[2], o[1]))


def facades():
    """Nome, tamanho e pé de cada fachada, em pixels de arte."""
    found = {}
    for chapter, (x, y) in L.entrances().items():
        name, _draw, size = entrances.FACADES[chapter]
        found[chapter] = (name, size, ((x + 1) * T, (y + 1) * T))
    return found


def split():
    """Separa os objetos em nós do jogo e pintura do chão."""
    everything = objects()
    boxes = []
    for name, x, y in everything:
        low_x, low_y, high_x, high_y = picture(name)[2]
        boxes.append((x + low_x, y + low_y, x + high_x, y + high_y))
    walk = np.argwhere(L.cells(".,@S"))
    loose = [False] * len(everything)
    for i, (name, x, y) in enumerate(everything):
        left, top, right, bottom = boxes[i]
        for cy, cx in walk:
            if cy * T < y and left < (cx + 1) * T + ACTOR[0] and right > cx * T - ACTOR[0] and top < (cy + 1) * T and bottom > cy * T - ACTOR[1]:
                loose[i] = True
                break
    # Quem fica na frente de um nó também precisa ser nó.
    fronts = [(fx - w // 2, fy - h, fx + w // 2, fy) for _n, (w, h), (fx, fy) in facades().values()]
    feet = [fy for _n, _s, (_x, fy) in facades().values()]
    changed = True
    while changed:
        changed = False
        for i, (name, x, y) in enumerate(everything):
            if loose[i]:
                continue
            behind = [(b, foot) for b, foot in zip(fronts, feet)] + [(boxes[j], everything[j][2]) for j in range(i) if loose[j]]
            a = boxes[i]
            if any(foot < y and a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1] for b, foot in behind):
                loose[i] = changed = True
    nodes = [o for o, free in zip(everything, loose) if free]
    painted = [o for o, free in zip(everything, loose) if not free]
    return nodes, painted


def plants():
    """O que cresce na relva e na água, sem esconder nem atravessar nada."""
    t = terrain.build()
    y = np.arange(terrain.SHAPE[0])[:, None]
    hill = (y > L.CLIFF_ROW * T - 16) & (y < (L.CLIFF_ROW + 2) * T + 14)
    grass = ndimage.binary_closing(t.ramp == terrain.NAMES.index("grass"), iterations=3) & ~hill
    wild = np.kron(L.cells("#"), np.ones((T, T), bool))
    busy = np.zeros(terrain.SHAPE, bool)
    for name, ox, oy in objects():
        tree = name in scenery.TREES
        wide = {"campfire": 62, "sign": 26}.get(name, 40 if tree else 32)
        j, i = terrain._disc(oy - 2, ox, wide, wide * 0.6 if name == "campfire" else 15)
        busy[j, i] = True
        if tree:
            busy[max(0, oy - 100) : oy, max(0, ox - 34) : ox + 34] = True
    for _name, (w, h), (fx, fy) in facades().values():
        busy[max(0, fy - h) : fy + 9, max(0, fx - w // 2 - 6) : fx + w // 2 + 6] = True
    inside = ndimage.distance_transform_edt(grass)
    free = (inside > 7) & ~wild & ~busy
    wet = t.alpha < 128
    lane = np.zeros(terrain.SHAPE, bool)
    lane[:, L.STAIR[0] * T - 34 : L.STAIR[1] * T + 34] = True
    lane[: (L.CLIFF_ROW + 3) * T + 30, L.FALL[0] * T - 20 : L.FALL[1] * T + 40] = True
    depth = ndimage.distance_transform_edt(wet)
    groups = terrain.blotches(419, 96) > 0.52
    shore = wet & (depth > 2) & (depth < 8) & ~lane & ~wild & groups
    woods = ndimage.distance_transform_edt(~wild) < 46
    dry = np.zeros(terrain.SHAPE, bool)
    dry[17 * T :, 30 * T :] = True
    return meadow.garden(free, shore, inside < 20, woods, dry)


def ground():
    """O chão com as sombras de tudo e os objetos que não viram nó."""
    t = terrain.build()
    woods = terrain.grown(L.cells("#") & ~_cliff_cells(), 211, soft=20)
    dark = np.zeros(terrain.SHAPE, bool)
    for name, x, y in objects():
        if name.startswith("wheat"):
            continue
        rx, ry = (44, 17) if name in scenery.TREES else SHADOWS.get(name.rsplit("_", 1)[0], SHADOWS.get(name, (28, 9)))
        lean = 10 if name in scenery.TREES else 5
        _shadow(dark, x + lean, y - 3, rx, ry, x + y)
    for _name, (w, _h), (x, y) in facades().values():
        _shadow(dark, x + 14, y - 6, w // 2 + 6, 24, x)
    solid = t.alpha == 255
    t.shade(woods & solid, 1)
    t.shade(dark & solid, 1)
    wet = dark & (t.alpha < 128)
    t.alpha[wet] |= 2
    image = t.image()
    for name, x, y in split()[1]:
        drawn, foot, _box = picture(name)
        _paste(image, drawn, x - foot[0], y - foot[1])
    return image


def _cliff_cells():
    cliff = np.zeros((L.HEIGHT, L.WIDTH), bool)
    cliff[L.CLIFF_ROW : L.CLIFF_ROW + 2] = True
    return cliff


def _shadow(mask, x, y, rx, ry, seed):
    j, i = terrain._disc(y, x, rx, ry)
    if not len(j):
        return
    edge = ((i - x) / rx) ** 2 + ((j - y) / ry) ** 2
    rough = Rng(seed % 97).rand(40)[(i // 2 + (j // 3) * 7) % 40]
    keep = edge + rough * 0.22 < 1.0
    mask[j[keep], i[keep]] = True


def _paste(image, drawn, left, top):
    h, w = drawn.shape[:2]
    y0, x0 = max(0, -top), max(0, -left)
    y1, x1 = min(h, image.shape[0] - top), min(w, image.shape[1] - left)
    if y1 > y0 and x1 > x0:
        over(image, drawn[y0:y1, x0:x1], (top + y0, left + x0))


@functools.lru_cache(maxsize=None)
def _open(chapter):
    _name, draw, size = entrances.FACADES[chapter]
    return sdf.render(draw(), size, facade_foot(size), floor=0.0)


def facade(chapter, part):
    """Fachada aberta, ou só a grade que a fecha."""
    _name, draw, size = entrances.FACADES[chapter]
    opened = _open(chapter)
    if part == "open":
        return opened
    closed = sdf.render(draw(True), size, facade_foot(size), floor=0.0)
    closed[(closed == opened).all(axis=2)] = 0
    return closed


def script():
    """O texto de world_layout.gd."""
    logical = lambda v: v * 2 // 3
    nodes, painted = split()
    growing = plants()
    lines = [
        "class_name WorldLayout",
        "## Gerado por python3 -m tools.pixel.world.place. Não editar à mão: mude",
        "## tools/pixel/world/layout.py e rode de novo.",
        "##",
        '## MAP é o mapa de casas do mundo de chegada. Legenda: "#" mata e barranco,',
        '## "~" água, "o" objeto que barra, "." grama, "," caminho, ponte e escada, os',
        "## algarismos as entradas (duas casas cada, com o número do capítulo), \"@\" o",
        '## início, "S" a pedra e as letras dos inimigos de progression/map_legend.gd.',
        "##",
        "## OBJECTS são os objetos que podem ficar na frente do personagem: a",
        "## sequência em world_trees ou world_props e o pé, em pixels do mundo. Os",
        f"## outros {len(painted)} já estão pintados no chão.",
        "##",
        f"## PLANTS são as {len(growing)} plantas da relva e da água, que não barram ninguém:",
        "## a sequência em world_props e o pé de cada uma, em x e y alternados.",
        "",
        "const MAP := [",
        *[f'\t"{row}",' for row in L.MAP],
        "]",
        "",
        "const OBJECTS := [",
        *[f'\t["{name}", {logical(x)}, {logical(y)}],' for name, x, y in nodes],
        "]",
        "",
        "const PLANTS := [",
        *_rows({name: [v for n, x, y in growing if n == name for v in (logical(x), logical(y))] for name in meadow.PLANTS}),
        "]",
    ]
    return "\n".join(lines) + "\n"


def _rows(points, width=14):
    """As plantas de cada nome em linhas curtas."""
    for name, values in points.items():
        for i in range(0, len(values), width):
            yield f'\t["{name}", {", ".join(map(str, values[i : i + width]))}],'


if __name__ == "__main__":
    SCRIPT.write_text(script())
    nodes, painted = split()
    print(f"{len(nodes)} nós, {len(painted)} pintados no chão, {len(plants())} plantas")
