"""Coloca os objetos no mundo e decide quem é nó do jogo e quem fica pintado
no chão. Só vira nó o objeto que pode ficar na frente do personagem.

    python3 -m tools.pixel.world.place        grava world/overworld/world_layout.gd
"""

import functools
import math
import pathlib

import numpy as np
from scipy import ndimage

from .. import palette, sdf
from ..ground import Rng, noise, over
from ..models import entrances
from . import layout as L
from . import canvas, meadow, scenery, terrain

T = L.T
# As casas de mata, com as passagens atrás dos prédios.
WILD = "#-"
SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "world" / "overworld" / "world_layout.gd"
# Meia largura e altura da caixa de um personagem, em pixels de arte.
ACTOR = (30, 84)
SHADOWS = {"fence": (34, 6), "column": (19, 9), "sign": (13, 5), "lantern_post": (10, 5)}
# O sol fica no alto, à esquerda: quanto a sombra anda para a direita e para baixo a
# cada pixel de altura. A de quem anda, no jogo, é a mesma (world_layout.gd).
SUN = (0.6, 0.45)
# Da frente ao meio de uma fachada, de onde sai a sombra dela, em pixels de arte.
FACADE_MIDDLE = 20
# O tamanho das frestas de luz embaixo das copas, em pixels, e quantas são.
GAPS = (11, 7)
GAPS_FROM = 0.79
# Quantos pixels de arte tem cada ponto dos mapas que o jogo lê, o da sombra e o do
# chão fofo.
MAP_STEP = 8
# As rampas de cada chão em que a pata marca, na ordem de world/overworld/scenery.gd, onde a
# água vem depois deles.
SOILS = (("dirt",), ("ice", "ice_floor"), ("keep_floor",), ("tan",))


@functools.lru_cache(maxsize=None)
def picture(name):
    """Desenho, pé e caixa pintada de um objeto."""
    if name in scenery.TREES:
        image, foot = scenery.TREES[name](), scenery.TREE_FOOT
    else:
        image, foot = (scenery.PROPS | meadow.PLANTS)[name](), scenery.PROP_FOOT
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


def _unlike(name, x, y, found):
    """A árvore sorteada ou, se já há uma igual por perto, a da mesma família que está mais
    longe dali, para duas iguais não ficarem lado a lado."""
    near = [(other, math.hypot(x - u, 1.6 * (y - v))) for other, u, v in found if abs(x - u) < 160 and y - v < 90]
    away = {kind: 160.0 for kind in scenery.TREES if kind.split("_")[0] == name.split("_")[0]}
    for other, far in near:
        if other in away:
            away[other] = min(away[other], far)
    return name if away[name] > 120 else max(away, key=away.get)


@functools.lru_cache(maxsize=None)
def _forest():
    """Mata fechada nas casas "#", em fileiras desencontradas, e as árvores que caem nas
    passagens atrás dos prédios, que não ficam. São sorteadas juntas, para abrir uma passagem
    não mudar o resto da mata."""
    rng = Rng(77)
    wild = L.cells(WILD)
    found = []
    for row, y in enumerate(range(39, L.HEIGHT * T + 100, 42)):
        for x in range(-12 + (row % 2) * 33, L.WIDTH * T + 40, 66):
            fx, fy = _grid(x + rng.randint(-9, 10)), _grid(y + rng.randint(-6, 7))
            cx, cy = int(np.clip(fx // T, 0, L.WIDTH - 1)), int((fy - 8) // T)
            if cy >= L.HEIGHT:
                if fy > L.HEIGHT * T + 48:
                    found.append((_unlike(_kind(fx / T, fy / T, rng), fx, fy, found), fx, fy))
                continue
            # Na linha de baixo a mata não pode esconder o caminho.
            if not wild[cy, cx] or (cy >= L.HEIGHT - 3 and 2 < cx < L.WIDTH - 3):
                continue
            if cy == L.HEIGHT - 1:
                continue
            found.append((_unlike(_kind(fx / T, fy / T, rng), fx, fy, found), fx, fy))
    # Moitas na beira das casas de mata da penúltima linha, onde não há tronco: elas se
    # atravessam, e quem barra ali é a mata da última.
    trunks = {(int(x // T), int((y - 1) // T)) for _name, x, y in found}
    for x in range(2, L.WIDTH - 2):
        if wild[L.HEIGHT - 2, x] and (x, L.HEIGHT - 2) not in trunks:
            found.append((("bush_a", "bush_b", "bush_flower")[x % 3], _grid((x + 0.5) * T), (L.HEIGHT - 1) * T - 9))
    clear = L.cells("-")
    felled = [one for one in found if one[2] < L.HEIGHT * T and clear[(one[2] - 8) // T, int(np.clip(one[1] // T, 0, L.WIDTH - 1))]]
    return [one for one in found if one not in felled], felled


def objects():
    """Todos os objetos, de trás para a frente: nome e pé, em pixels de arte."""
    found = list(_forest()[0])
    found += [(name, _grid(x * T), _grid(y * T)) for name, x, y in L.PROPS]
    found += [(name, _grid((x + 0.5) * T), (y + 1) * T) for (x, y), name in scenery.WHEAT.items()]
    return sorted(found, key=lambda o: (o[2], o[1]))


def facades():
    """Nome, tamanho e pé de cada fachada, em pixels de arte."""
    found = {}
    for door, (x, y) in L.entrances().items():
        name, _draw, size = entrances.FACADES[door]
        found[door] = (name, size, ((x + 1) * T, (y + 1) * T))
    return found


def split():
    """Separa os objetos em nós do jogo e pintura do chão."""
    everything = objects()
    boxes = []
    for name, x, y in everything:
        low_x, low_y, high_x, high_y = picture(name)[2]
        boxes.append((x + low_x, y + low_y, x + high_x, y + high_y))
    walk = np.argwhere(L.cells(".,@-~"))
    # A moita balança quando alguém passa por dentro dela.
    loose = [name.startswith("bush") for name, _x, _y in everything]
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


def plants(t):
    """O que cresce na relva e na água do terreno t, sem esconder nem atravessar
    nada: nome e pé."""
    y = np.arange(canvas.SHAPE[0])[:, None]
    hill = (y > L.CLIFF_ROW * T - 16) & (y < (L.CLIFF_ROW + 2) * T + 14)
    grass = ndimage.binary_closing(t.ramp == canvas.NAMES.index("grass"), iterations=3) & ~hill
    wild = np.kron(L.cells(WILD + "^"), np.ones((T, T), bool))
    busy = np.zeros(canvas.SHAPE, bool)
    # Onde caiu uma árvore também não cresce nada, para a boca da passagem ficar limpa.
    for name, ox, oy in objects() + _forest()[1]:
        tree = name in scenery.TREES
        wide = {"campfire": 62, "sign": 26}.get(name, 40 if tree else 32)
        j, i = canvas.disc(oy - 2, ox, wide, wide * 0.6 if name == "campfire" else 15)
        busy[j, i] = True
        if tree:
            busy[max(0, oy - 100) : oy, max(0, ox - 34) : ox + 34] = True
    for _name, (w, h), (fx, fy) in facades().values():
        busy[max(0, fy - h) : fy + 9, max(0, fx - w // 2 - 6) : fx + w // 2 + 6] = True
        # Um tufo tem uns 20 pixels de altura e esconderia o que está ao pé da entrada.
        busy[fy - 20 : fy + 30, max(0, fx - w // 2 - 24) : fx + w // 2 + 24] = True
    inside = ndimage.distance_transform_edt(grass)
    free = (inside > 7) & ~wild & ~busy
    wet = t.alpha < 128
    lane = np.zeros(canvas.SHAPE, bool)
    lane[:, L.STAIR[0] * T - 34 : L.STAIR[1] * T + 34] = True
    lane[: (L.CLIFF_ROW + 3) * T + 30, L.FALL[0] * T - 20 : L.FALL[1] * T + 40] = True
    depth = ndimage.distance_transform_edt(wet)
    groups = terrain.blotches(419, 96) > 0.52
    shore = wet & (depth > 2) & (depth < 8) & ~lane & ~wild & groups
    woods = ndimage.distance_transform_edt(~wild) < 46
    dry = np.zeros(canvas.SHAPE, bool)
    dry[19 * T :, 31 * T :] = True
    return meadow.garden(free, shore, inside < 20, woods, dry)


def ground():
    """O chão com as sombras de tudo e os objetos que não viram nó."""
    t = terrain.build()
    standing = objects() + plants(t)
    woods = terrain.grown(L.cells(WILD) & ~_cliff_cells(), 211, soft=20)
    # Onde cada um encosta no chão, a luz não chega de lado nenhum.
    under = np.zeros(canvas.SHAPE, bool)
    for name, x, y in _casters():
        rx, ry = (44, 17) if name in scenery.TREES else SHADOWS.get(name.rsplit("_", 1)[0], SHADOWS.get(name, (28, 9)))
        _shadow(under, x + 5, y - 3, rx, ry, x + y)
    for _name, (w, _h), (x, y) in facades().values():
        _shadow(under, x + 8, y - 6, w // 2 + 6, 24, x)
    field = np.zeros((L.HEIGHT, L.WIDTH), bool)
    for x, y in scenery.WHEAT:
        field[y, x] = True
    under |= terrain.grown(field, 467, soft=9)
    shadow = sunless()
    solid = t.alpha == 255
    t.shade((woods | under | shadow) & solid, 1)
    t.shade(ndimage.binary_erosion(shadow, iterations=2) & solid, 1)
    wet = (under | shadow) & (t.alpha < 128)
    t.alpha[wet] |= 2
    image = t.image()
    for name, x, y in split()[1]:
        drawn, foot, _box = picture(name)
        _paste(image, drawn, x - foot[0], y - foot[1])
    water = t.alpha < 128
    image[water, :3] = _mirrored(t, water, standing)[water]
    return image


def _casters():
    """Os objetos que fazem sombra: o trigo é um campo só, e não faz."""
    return [one for one in objects() if not one[0].startswith("wheat")]


@functools.lru_cache(maxsize=None)
def sunless():
    """Onde o sol não bate: a silhueta de tudo o que está de pé, deitada no chão, com
    frestas de luz embaixo das copas."""
    leafy, hard = np.zeros(canvas.SHAPE, bool), np.zeros(canvas.SHAPE, bool)
    for name, x, y in _casters():
        drawn, foot, _box = picture(name)
        _lay(leafy if name in scenery.TREES else hard, drawn, foot, x, y - 2)
    for chapter, (_name, size, (x, y)) in facades().items():
        _lay(hard, _open(chapter), facade_foot(size), x, y - FACADE_MIDDLE)
    leafy, hard = _smooth(leafy), _smooth(hard)
    grain = noise(canvas.SHAPE, (canvas.SHAPE[0] // GAPS[1], canvas.SHAPE[1] // GAPS[0]), 91)
    gaps = (grain > GAPS_FROM) & ndimage.binary_erosion(leafy, iterations=5) & ~hard
    return (leafy | hard) & ~(ndimage.median_filter(gaps.astype(np.uint8), size=3) > 0)


def _lay(mask, drawn, foot, x, y):
    """Deita a silhueta de um desenho no chão, para o lado contrário do sol."""
    rows, columns = np.nonzero(drawn[: foot[1] + 1, :, 3])
    tall = foot[1] - rows
    j = y + (tall * SUN[1]).astype(int)
    i = x + columns - foot[0] + np.rint(tall * SUN[0]).astype(int)
    inside = (j >= 0) & (j < mask.shape[0]) & (i >= 0) & (i < mask.shape[1])
    mask[j[inside], i[inside]] = True


def _smooth(mask):
    """Fecha os furos e tira as pontas soltas de uma sombra."""
    whole = ndimage.binary_closing(mask, iterations=2) | mask
    return ndimage.median_filter(whole.astype(np.uint8), size=5) > 0


def shade_map():
    """A sombra do sol numa imagem pequena, para o jogo escurecer quem entra nela.
    Só a transparência conta."""
    return _coded(_shares(sunless()))


def soil_map():
    """O chão fofo e a água numa imagem pequena, para as pegadas e para quem entra nela. A
    transparência vai de nenhuma, onde nada marca, à da água, em partes iguais."""
    t = terrain.build()
    parts = [_shares(np.isin(t.ramp, [canvas.NAMES.index(name) for name in names]) & ~t.hard) for names in SOILS]
    water = len(SOILS) + 1
    kinds = np.select([part > 0.6 for part in parts], range(1, water), 0)
    kinds[_shares(t.flood) > 0.5] = water
    return _coded(kinds / water)


def _shares(mask):
    """Quanto da máscara há em cada ponto de um mapa do jogo, de 0 a 1."""
    rows, columns = (side // MAP_STEP for side in canvas.SHAPE)
    return mask.reshape(rows, MAP_STEP, columns, MAP_STEP).mean(axis=(1, 3))


def _coded(values):
    """Uma imagem branca que leva os valores na transparência."""
    out = np.full(values.shape + (4,), 255, np.uint8)
    out[..., 3] = np.rint(values * 255)
    return out


def _mirrored(t, water, standing):
    """O que cada ponto da água reflete da margem de cima: o barranco e quem está
    de pé perto dela. O resto é preto, que quer dizer céu. O shader mistura isto
    à água, que ele mesmo colore."""
    seen = np.zeros(canvas.SHAPE + (4,), np.uint8)
    rock = canvas.NAMES.index("mine_wall")
    colors = np.array(palette.ramp("mine_wall"), np.uint8)
    tops = water & ~sdf.move(water, 1)
    # Altura do barranco acima de cada ponto em que a água começa.
    bank = np.zeros(canvas.SHAPE, np.int16)
    for y, x in np.argwhere(tops):
        while bank[y, x] < y and t.ramp[y - 1 - bank[y, x], x] == rock:
            bank[y, x] += 1
        high = min(bank[y, x], canvas.SHAPE[0] - y)
        seen[y : y + high, x, :3] = colors[t.tone[y - high : y, x][::-1]]
        seen[y : y + high, x, 3] = 255
    for name, x, y in sorted(standing, key=lambda one: one[2]):
        drawn, foot, _box = picture(name)
        column = min(max(x, 0), canvas.SHAPE[1] - 1)
        below = np.nonzero(tops[y : y + 3 * T, column])[0]
        if y >= canvas.SHAPE[0] or not (len(below) or water[y, column]):
            continue
        # O pé acima da água se reflete outro tanto abaixo dela.
        drop = 0 if water[y, column] else 2 * bank[y + below[0], column]
        _paste(seen, drawn[foot[1] :: -1], x - foot[0], y + drop)
    seen[seen[..., 3] == 0, :3] = palette.rgb(palette.BLACK)
    return seen[..., :3]


def _cliff_cells():
    cliff = np.zeros((L.HEIGHT, L.WIDTH), bool)
    cliff[L.CLIFF_ROW : L.CLIFF_ROW + 2] = True
    return cliff


def _shadow(mask, x, y, rx, ry, seed):
    j, i = canvas.disc(y, x, rx, ry)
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


def _facade(model, size):
    """A fachada, sem o que ficaria abaixo do chão."""
    model.hole = 0.0
    return sdf.render(model, size, facade_foot(size))


@functools.lru_cache(maxsize=None)
def _open(chapter):
    _name, draw, size = entrances.FACADES[chapter]
    return _facade(draw(), size)


@functools.lru_cache(maxsize=None)
def _dark(chapter):
    """Os pixels do escuro de dentro da porta."""
    _name, draw, size = entrances.FACADES[chapter]
    return (_facade(entrances.hollow(draw()), size) != _open(chapter)).any(axis=2)


def facade(chapter, part, grown=1.0):
    """Fachada aberta ou, por cima dela, só a grade que a fecha ou a luz acesa dentro, que
    cresce com grown, de 0 a 1."""
    _name, draw, size = entrances.FACADES[chapter]
    if part == "lit":
        return entrances.lamplight(_dark(chapter), facade_foot(size), grown)
    opened = _open(chapter)
    if part == "open":
        return opened
    closed = _facade(draw(True), size)
    closed[(closed == opened).all(axis=2)] = 0
    return closed


def home():
    """A casa do Giorgino, com a luz sempre acesa lá dentro."""
    image = _open(L.HOME).copy()
    over(image, facade(L.HOME, "lit"), (0, 0))
    return image


def everything():
    """Os nós do jogo, o que fica pintado no chão e o que cresce nele."""
    return *split(), plants(terrain.build())


def script(nodes, painted, growing):
    """O texto de world_layout.gd."""
    logical = lambda v: v * 2 // 3
    lines = [
        "class_name WorldLayout",
        "## Gerado por python3 -m tools.pixel.world.place. Não editar à mão: mude",
        "## tools/pixel/world/layout.py e rode de novo.",
        "##",
        '## MAP é o mapa de casas do mundo de chegada. Legenda: "#" mata, "-" a mata sem',
        '## troncos, por onde se passa atrás de um prédio, "^" barranco, "~" água, "o" objeto,',
        '## "." grama, "," caminho, ponte e escada, os algarismos as entradas (duas casas cada,',
        "## com o número do capítulo), \"h\" a porta da casa do Giorgino, \"@\" o início e as",
        "## letras dos inimigos de progression/map_legend.gd.",
        "##",
        "## SHUT são as casas de relva que barram, sem mudar MAP: as da beira da mata em que as",
        "## copas cobriam o Giorgino inteiro.",
        "##",
        "## OBJECTS são os objetos que podem ficar na frente do personagem: a",
        "## sequência em world_trees ou world_props e o pé, em pixels do mundo. Os",
        f"## outros {len(painted)} já estão pintados no chão.",
        "##",
        f"## PLANTS são as {len(growing)} plantas da relva e da água, que não barram ninguém:",
        "## a sequência em world_props e o pé de cada uma, em x e y alternados.",
        "##",
        "## WEATHER é o ar próprio de alguns terrenos: o tema dele (world/air.gd) e a área",
        "## da elipse, em pixels do mundo.",
        "##",
        "## FLOCKS são os bandos de passarinhos (world/wildlife/bird.gd): a plumagem, o",
        "## meio do bando, em pixels do mundo, e quantos são.",
        "##",
        "## CRITTERS são os bichos do chão (world/wildlife/critter.gd): quem é, a porta da",
        "## casa e os lugares em que ele para, em x e y alternados.",
        "##",
        "## SHOALS são os peixes (world/wildlife/shoal.gd): quem são, a elipse de água em que",
        "## nadam, em pixels do mundo, e quantos.",
        "##",
        "## SUN é para onde vai a sombra de cada pixel de altura. As do chão já estão",
        "## pintadas nele, e a de quem anda sai de world/lighting/cast_shadows.gd.",
        "",
        f"const SUN := Vector2{SUN}",
        "const MAP := [",
        *[f'\t"{row}",' for row in L.MAP],
        "]",
        "",
        "const SHUT: Array[Vector2i] = [",
        *[f"\tVector2i({x}, {y})," for x, y in L.SHUT],
        "]",
        "",
        "const OBJECTS := [",
        *[f'\t["{name}", {logical(x)}, {logical(y)}],' for name, x, y in nodes],
        "]",
        "",
        "const PLANTS := [",
        *_rows({name: [v for n, x, y in growing if n == name for v in (logical(x), logical(y))] for name in meadow.PLANTS}),
        "]",
        "",
        "const WEATHER := [",
        *_weather(),
        "]",
        "",
        "const FLOCKS := [",
        *[f'\t["{kind}", Vector2({_tiles(x, y)}), {count}],' for kind, x, y, count in L.FLOCKS],
        "]",
        "",
        "const CRITTERS := [",
        *[f'\t["{kind}", {_tiles(*door, *sum(spots, ()))}],' for kind, door, spots in L.CRITTERS],
        "]",
        "",
        "const SHOALS := [",
        *_shoals(),
        "]",
    ]
    return "\n".join(lines) + "\n"


def _tiles(*values):
    """Medidas em casas, em pixels do mundo."""
    return ", ".join(str(round(v * T * 2 / 3)) for v in values)


def _shoals():
    """A água de cada grupo de layout.SHOALS: a volta, os dois raios e o meio."""
    for kind, start, end, breadth, count in L.SHOALS:
        along = np.subtract(end, start)
        radii, middle = (np.hypot(*along) / 2, breadth), np.add(start, end) / 2
        water = f"{np.arctan2(along[1], along[0]):.3f}, Vector2({_tiles(*radii)}), 0.0, Vector2({_tiles(*middle)})"
        yield f'\t["{kind}", Transform2D({water}), {count}],'


def _weather():
    """A área de cada elipse de layout.WEATHER, em pixels do mundo."""
    for theme, lands in L.WEATHER.items():
        for x, y, rx, ry in lands:
            yield f'\t["{theme}", Rect2({_tiles(x - rx, y - ry, 2 * rx, 2 * ry)})],'


def _rows(points, width=14):
    """As plantas de cada nome em linhas curtas."""
    for name, values in points.items():
        for i in range(0, len(values), width):
            yield f'\t["{name}", {", ".join(map(str, values[i : i + width]))}],'


if __name__ == "__main__":
    lists = everything()
    SCRIPT.write_text(script(*lists))
    print("{} nós, {} pintados no chão, {} plantas".format(*map(len, lists)))
