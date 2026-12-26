"""Os enfeites dos cantos de dentro das salas: o que o tempo e o dono da casa juntam onde duas
paredes se encontram. Nenhum tem colisão. Aqui ficam os que pendem das paredes e a lista de
todos. Os que se juntam no chão estão em heaps.py, e os que têm volume, em models/corners.py."""

import math
from functools import partial

import numpy as np

from . import fx, heaps, palette, sdf
from .ground import Rng
from .models import corners as solid
from .nook import (
    FOOT,
    HIGH,
    NARROW,
    SIZE,
    Nook,
    blank,
    cast,
    curve,
    grain,
    inks,
    leaf,
    lengths,
    put,
    stamp,
    stroke,
    tinted,
    tube,
    walk,
    wander,
)

# ----------------------------------------------------------- teia e gelo


def web(nook, ramp, dew=None):
    """Teia de aranha, do alto da dobra às duas paredes: os raios, os fios em volta, que caem
    para o lado do canto, e o orvalho nos nós. Sem orvalho, os nós só brilham."""
    rng = Rng(40 + nook.seed)
    wide = nook.wide
    top = np.array([-wide + 2.0, -HIGH + 2.0])
    ends = [(0, -HIGH + 4), (-3, -HIGH + 17), (-11, -11), (-wide + 17, -2), (-wide + 4, 6)]
    if wide < HIGH:
        ends = [(0, -HIGH + 4), (-5, -HIGH + 19), (-wide * 0.40, -9), (-wide + 5, 5)]
    spokes = []
    for u, v in ends:
        end = np.array([u + rng.uniform(-1, 1), v + rng.uniform(-1, 1)])
        spokes.append(curve(top, (top + end) / 2 + (0, 1.0), end, 60))
    threads, knots = [], []
    for ring, share in enumerate((0.27, 0.48, 0.71, 0.95)):
        points = [spoke[int((share + rng.uniform(-0.03, 0.03)) * 59)] for spoke in spokes]
        for a, b in zip(points, points[1:]):
            if ring < 2 or rng.rand() > 0.12:
                threads.append((curve(a, (a + b) / 2 * 0.78 + top * 0.22, b), 5, 225))
        knots += points
    threads += [(spoke, 6 if i in (1, 2) else 5, 255) for i, spoke in enumerate(spokes)]
    shade, image = blank(), blank()
    for points, tone, alpha in threads:
        for x, y in stroke(nook.path(*points)):
            put(shade, x + 1, y + 2, palette.INK, 80)
            put(image, x, y, palette.RAMPS[ramp][tone], alpha)
    low, high = inks(dew or f"{ramp} 4 6")
    for knot in knots:
        if rng.rand() < 0.36:
            x, y = nook.at(*knot)
            put(image, x, y, high)
            put(image, x, y + 1, low)
    return fx.over(shade, image)


def seep(nook):
    """Água que entrou pelo alto da dobra e congelou enquanto caía: a crosta no alto das duas
    paredes, os pingentes, mais compridos perto da quina, e a poça dura no pé."""
    rng = Rng(1000 + nook.seed)
    image = blank()
    w, top = nook.wide, -HIGH + 2
    # A poça, com o brilho no lado da luz.
    edge = grain(5.0, 15 + nook.seed) * 0.22 + 1 - np.hypot((nook.u - 7) / 19, (nook.v - 4) / 9)
    pool = (edge > 0) & nook.floor
    tinted(image, pool, "ice", np.where(edge < 0.22, 3, 4), 225)
    tinted(image, pool & (edge > 0.40) & ((nook.x + 2 * nook.y).astype(int) % 23 < 5), "ice", 5, 235)
    # Os pingentes: os de trás finos e escuros, os da frente grossos e claros.
    for low, high, gap, long, r in ((1.0, 4.6, 5.2, 0.72, 1.7), (1.8, 6.2, 7.4, 1.0, 2.7)):
        spots = np.arange(-w + 3.5, 0.5, gap * (0.8 if w < HIGH else 1.0))
        for u in sorted(spots, key=lambda u: -abs(u + w * 0.62)):
            u += rng.uniform(-1.2, 1.2)
            near = math.exp(-(((u + w * 0.62) / (w * 0.36)) ** 2))
            fall = (8 + 25 * near) * long * rng.uniform(0.78, 1.12)
            thick = r * (0.72 + 0.45 * near)
            line = nook.path((u, top), (u + rng.uniform(-0.6, 0.6), top + fall * 0.5), (u, top + fall))
            tube(image, curve(*line, 16), (thick, thick * 0.92, thick * 0.55, 0.4), "ice", low, high, 1, shade=60)
    # A crosta branca de onde eles saem, que desce um pouco pela parede do lado.
    rough = grain(2.6, 44 + nook.seed) * 1.8
    back = nook.v < -HIGH + 5.2 + rough[0][None, :] - np.maximum(nook.u + 7, 0) * 0.36
    flank = nook.u < -w + 5.0 + rough[:, 0][:, None] - np.maximum(nook.v + 24, 0) * 0.30
    frost = (back | flank) & (nook.v > -HIGH) & (nook.u > -w) & (nook.u < 6) & (nook.v < -12)
    cast(image, frost, 200, ((0, 1),), palette.RAMPS["ice"][1])
    tinted(image, frost, "ice", 5)
    return tinted(image, frost & ~np.roll(frost, -1, 0), "ice", 4)


# --------------------------------------------------------------- cortina

# A borla do cordão e a ponteira da vara, nos tons do ouro.
TASSEL = [".11.", "1331", "1221", ".00.", "1321", "1321", "1210", ".10."]
FINIAL = [".33.", "3421", "3221", ".11."]


def drape(nook):
    """Cortina pesada, presa numa vara no alto da parede do fundo, recolhida para o canto por
    um cordão com borla. Junto de uma coluna, o pano para antes dela."""
    w = nook.wide
    far, folds = (-3, 3.6) if nook.pier else (17, 5.0)
    tie, hem = -13, 4
    x, y = np.floor(nook.x) + 0.5, np.floor(nook.v)
    # As beiras do pano em cada altura: larga em cima, apertada no cordão e solta embaixo.
    down = np.clip((y + HIGH - 2) / (tie + HIGH - 2), 0, 1)
    fall = np.clip((y - tie) / (hem - tie), 0, 1)
    knot = -w * 0.20 + 1.0
    left = np.where(y < tie, (-w + 3) * (1 - down**1.5) + (knot - 4.0) * down**1.5, knot - 4.0 - 3.0 * fall**0.7)
    right = np.where(y < tie, far * (1 - down**1.9) + (knot + 4.5) * down**1.9, knot + 4.5 + 4.5 * fall**0.6)
    # Na parte de cima o pano faz barriga, porque sobra.
    left -= np.sin(down * math.pi) * 1.5
    mask = (y >= -HIGH + 2) & (y <= hem) & (nook.u > left) & (nook.u < right)
    across = np.clip((nook.u - left) / np.maximum(right - left, 1), 0, 1)
    wave = np.sin((across * folds + 0.15 * np.sin(y * 0.16)) * math.tau) * nook.sx
    deep = np.sin((across * folds * 0.5 + 0.2) * math.tau) * 0.35 * nook.sx
    tone = 2.35 + wave * 1.15 + deep - 0.5 * np.exp(-((y - tie) ** 2) / 18.0) + 0.5 * np.exp(-((down - 0.55) ** 2) / 0.05)
    cloth = tinted(blank(), mask, "wine", np.floor(tone - 0.7 * (y < -HIGH + 5)))
    # O galão da barra, o cordão e a borla.
    tinted(cloth, mask & (y > hem - 3), "gold", np.where(y > hem - 1, 1, 2) + (wave > 0.2))
    cloth = fx.outline(cloth, palette.RAMPS["wine"][0])
    cord = mask & (np.abs(y - tie - np.round(across * 2)) < 1.6)
    tinted(cloth, cord, "gold", np.where((x + y) % 3 < 1.5, 3, 2))
    image = blank()
    cast(image, mask)
    image = fx.over(image, cloth)
    gold = palette.RAMPS["gold"]
    at = nook.at(knot + 5.5, tie + 2)
    stamp(image, TASSEL, at[0], at[1] + 4, gold)
    for along in range(-w + 1, far + 3):
        at = nook.at(along, -HIGH + 1)
        for k, tint in enumerate((3, 2, 0)):
            put(image, at[0], at[1] + k - 1, gold[tint])
    at = nook.at(far + 3, -HIGH + 1)
    stamp(image, FINIAL, at[0] + 1, at[1], gold)
    return image


# ------------------------------------------------------------ trepadeiras

# Folhas da roseira: 0 a sombra, 1 o corpo, 2 o lado aceso e 3 a nervura clara.
IVY = [
    [".2.2.", "22321", "23311", ".131.", "..0.."],
    ["22.1.", "23211", ".2311", "..10."],
    [".22.", "2321", "1311", ".10."],
    ["22.", "231", ".10"],
    ["..2.", ".232", "2331", ".110", "..0."],
]
# As rosas, da aberta ao botão: 0 a sombra, 1 a pétala, 2 a acesa e 3 o miolo.
ROSES = [
    [".112.", "12321", "13021", "11211", ".001."],
    [".12.", "1321", "1102", ".01."],
    [".2.", "131", ".0."],
]
# Uma estrela do louro, com os mesmos números.
STAR = ["..2..", ".232.", "22322", ".121.", "..0.."]


def creep(image, line, rng):
    """Um ramo da roseira com folhas dos dois lados, a de trás na sombra da da frente."""
    for x, y in stroke(line):
        if image[y + 1, x, 3] == 0:
            put(image, x, y + 1, palette.INK, 110)
        put(image, x, y, palette.RAMPS["green"][0])
    ramp = palette.RAMPS["teal"]
    side = 1
    for t, spot, ahead in walk(line, 3.4, 3.4 * 0.4):
        side = -side
        off = np.array([-ahead[1], ahead[0]]) * side * rng.uniform(1.6, 3.2)
        rows = IVY[rng.choice([3, 3, 2]) if t > 0.8 else rng.randint(len(IVY))]
        first = int(np.clip(round(0.5 + rng.uniform(-0.6, 0.9) - off[1] / 6), 0, len(ramp) - 3))
        colors = [ramp[max(0, first - 1)], *ramp[first : first + 3]]
        flip, upside = rng.rand() < 0.5, rng.rand() < 0.25
        layer = blank()
        stamp(layer, rows, *(spot + off), colors, flip, upside)
        cast(image, layer[..., 3] > 0, 120, ((1, 1), (0, 1)))
        image[:] = fx.over(image, layer)


def roses(nook):
    """Roseira que entra pelo alto da dobra, corre pelo alto das duas paredes, desce pela
    dobra e pende em ramos curtos, com rosas."""
    rng = Rng(1700 + nook.seed)
    image = blank()
    w = nook.wide
    paths = [
        [(-w * 0.55, -36), (-w * 0.50, -24), (-w * 0.44, -13)],
        [(-7, -36), (-6, -28), (-8, -20)],
        [(-w + 5, -14), (-w + 11, -8), (-w + 13, 0)],
        [(-w + 2, -37), (-w * 0.5, -36), (0, -36)],
        [(-w + 3, -37), (-w + 4, -14), (-w + 5, 12)],
        [(-w + 2, -37), (-w * 0.66, -26), (-w * 0.32, -12), (0, 3)],
    ]
    for points in paths:
        creep(image, nook.path(*wander(points, rng, 1.6)), rng)
    colors = inks("wine 1 2 3 5")
    spots = [(-w * 0.80, -30, 0), (-w * 0.40, -16, 0), (-10, -34, 0), (-w + 6, -6, 1), (-w * 0.52, -23, 1), (-3, -1, 1), (-w + 5, 9, 2), (-1, -36, 2)]
    for u, v, kind in spots:
        x, y = nook.at(u + rng.uniform(-2, 2), v + rng.uniform(-1.5, 1.5))
        stamp(image, ROSES[kind], x, y, colors, rng.rand() < 0.5)
    return image


def laurel(nook):
    """Louro de prata: entra pelo alto da dobra e pende em ramos, com as folhas compridas aos
    pares e uma estrela de ouro aqui e ali."""
    rng = Rng(1900 + nook.seed)
    image = blank()
    w = nook.wide
    shade = palette.RAMPS["sky_wall"][1]
    paths = [
        [(-w * 0.44, -31), (-w * 0.42, -23), (-w * 0.48, -14)],
        [(-w + 6, -33), (-w * 0.5, -35), (-6, -32), (4, -26)],
        [(-w + 6, -33), (-w + 5, -21), (-w + 8, -6), (-w + 8, 7)],
        [(-w + 6, -33), (-w * 0.68, -24), (-w * 0.38, -14), (-4, -4)],
    ]
    for points in paths[w < HIGH :]:
        line = nook.path(*wander(points, rng, 1.0, 40))
        for x, y in stroke(line):
            put(image, x + 1, y + 2, shade, 110)
            put(image, x, y, palette.RAMPS["steel"][1])
        stops = list(walk(line, 6.4, 2.0))
        for t, spot, ahead in stops:
            turn, long = math.atan2(ahead[1], ahead[0]), 10.0 - 2.6 * t
            # As folhas vão aos pares, e a da ponta fica sozinha.
            for side in (0.8, -0.8) if t < stops[-1][0] else (0.0,):
                angle = turn + side + rng.uniform(-0.15, 0.15)
                x, y = spot + np.array([math.cos(angle), math.sin(angle)]) * long * 0.52
                leaf(image, x, y, angle, long, long * 0.54, inks("steel 2 2 3 4"), shade=shade)
    for u, v in ((-w * 0.74, -27), (-w * 0.30, -11), (-w + 6, -13), (-4, -31)):
        x, y = nook.at(u, v)
        stamp(image, STAR, x + 1, y + 2, [shade] * 4)
        stamp(image, STAR, x, y, inks("gold 1 2 3 4"))
    return image


# As luas e estrelas do cordão, nos tons do ouro: 0 a sombra, 1 o corpo, 2 a luz e 3 o brilho.
BIG_STAR = ["...2...", "...2...", ".22322.", "..232..", ".21012.", ".1...1."]
SMALL_STAR = ["..2..", ".232.", "22322", ".121.", ".1.1."]
MOON = [".222.", "223..", "22...", "12...", "112.1", ".111."]
NAIL = [".2.", "231", ".1."]
# Em que parte do cordão cada uma pende, e de que tamanho é o fio.
CHARMS = [(0.10, SMALL_STAR, 4), (0.30, MOON, 6), (0.52, BIG_STAR, 8), (0.74, MOON, 5), (0.93, SMALL_STAR, 3)]


def garland(nook):
    """Cordão de estrelas e luas de uma parede à outra, na frente da dobra."""
    image = blank()
    w = nook.wide
    line = curve(*nook.path((-3, -HIGH + 5), (-w * 0.30, -9), (-w + 4, -1)), 60)
    shade = palette.RAMPS["sky_wall"][1]
    dark, mid, high = inks("steel 1 2 4")
    path = stroke(line)
    for x, y in path:
        put(image, x + 2, y + 3, shade, 110)
    for x, y in path:
        put(image, x, y, dark)
        put(image, x, y - 1, high)
    for part, rows, drop in CHARMS[1:4] if w < HIGH else CHARMS:
        x, y = line[int(part * 59)]
        for j in range(1, drop):
            put(image, x, y + j, mid)
        layer = blank()
        stamp(layer, rows, x, y + drop + len(rows) // 2, inks("gold 2 2 3 4"), nook.sx < 0)
        cast(image, layer[..., 3] > 0, 110, color=shade)
        image = fx.over(image, fx.outline(layer, palette.RAMPS["gold"][0]))
    for x, y in (line[0], line[-1]):
        stamp(image, NAIL, x, y, inks("gold 0 2 3 5"))
    return image


# --------------------------------------------------------- correntes e guia

# Chapa de ferro com a argola: 0 o contorno, 1 a 4 do escuro ao claro.
PLATE = ["..000..", ".04330.", "0433220", "0330220", "0322210", ".02210.", "..000.."]
# O que pende da ponta: a coleira do canil, com a medalha, o gancho do castelo final e o
# mosquetão da guia, cada um com as cores dele.
COLLAR = ["..0000..", ".011110.", "01....10", "01....10", "01....10", ".011110.", "..0220..", "...23...", "...33..."], inks("red 1 3", "gold 2 4")
HOOK = [".0000...", ".0210...", ".0110...", "..010...", "..020...", "..0110..", "0..0110.", "10..0110", "210.0110", ".011110.", "..0110..", "...00..."], inks("iron 0 3 5")
RING = ["..0000..", ".013210.", "03....10", "02....10", "02....10", "01....10", ".011110.", "..0000.."], inks("iron 0 2 4 5")
CLIP = [".020.", "02.20", "02120", ".010.", "02110", "02.10", "02..0", "02110", ".000."], inks("gold 0 2 4")


def plate(image, x, y):
    stamp(image, PLATE, x, y, inks("iron 0 1 2 3 5"))


def charm(image, rows, colors, x, y):
    """Pendura um desenho em texto pelo meio do alto, com a sombra dele na parede."""
    layer = blank()
    stamp(layer, rows, x, y + len(rows) // 2, colors)
    cast(image, layer[..., 3] > 0)
    image[:] = fx.over(image, layer)


def links(image, line, size):
    """Corrente ao longo de uma curva: um elo de frente, um de lado, e a sombra dela na
    parede."""
    steps = lengths(line)
    count = max(2, int(round(steps[-1] / (4.6 * size))))
    gx, gy = fx.grid(SIZE, SIZE)
    layers = blank(), blank()
    for k in range(count + 1):
        away = steps[-1] * k / count
        (x, x0, x1), (y, y0, y1) = (np.interp((away, away - 1, away + 1), steps, line[:, i]) for i in (0, 1))
        turn = math.atan2(y1 - y0, x1 - x0)
        dx, dy = (gx - x) / size, (gy - y) / size
        along = np.abs(dx * math.cos(turn) + dy * math.sin(turn))
        across = dy * math.cos(turn) - dx * math.sin(turn)
        if k % 2:
            mask = np.hypot(np.maximum(along - 2.0, 0), across) < 1.05
            light = 0.62 - 0.30 * across
        else:
            mask = np.abs(np.hypot(np.maximum(along - 1.2, 0), across) - 1.9) < 0.72
            light = 0.56 - (dx * 0.50 + dy * 0.66) / 4.5
        tinted(layers[k % 2], mask, "iron", np.floor(1 + 4 * np.clip(light, 0, 0.999)))
    cast(image, np.any([layer[..., 3] > 0 for layer in layers], 0))
    for layer in layers:
        image[:] = fx.over(image, fx.outline(layer, palette.RAMPS["iron"][0]))


def chains(nook, size, end):
    """Corrente que pende reta na parede do fundo, com uma argola na ponta, antes da dobra. Na
    dobra larga há outra do lado, mais curta, com end nela."""
    image = blank()
    if nook.wide == HIGH:
        high, low = nook.path((-18, -HIGH + 7), (-18, -HIGH + 14))
        links(image, np.linspace(high, low, 20), size)
        charm(image, *end, low[0], low[1] + 2)
        plate(image, *high)
    high, low = nook.path((-6, -HIGH + 7), (-6, -15))
    links(image, np.linspace(high, low, 40), size)
    charm(image, *RING, low[0], low[1] + 1)
    plate(image, *high)
    return image


def leash(nook):
    """Guia de couro enrolada num gancho da dobra, com o mosquetão na ponta que sobra."""
    image = blank()
    x, y = nook.at(-nook.wide * 0.42, -HIGH + 8)
    end = (x + 9 * nook.sx, y + 24)
    tube(image, curve((x, y), (x + 11 * nook.sx, y + 8), end, 20), (1.4, 1.4), "tan", 0.6, 3.6, shade=90)
    charm(image, *CLIP, *end)
    turn = np.linspace(0, math.tau, 40)
    for wide, tall, sway in ((4.6, 9.0, 1.0), (6.6, 11.5, -0.6), (8.4, 13.0, 0.4)):
        ring = np.stack([x + sway + wide * np.sin(turn) * (1 - 0.25 * np.cos(turn)), y + tall - tall * np.cos(turn)], 1)
        tube(image, ring, (1.4, 1.4), "tan", 0.6, 4.0, shade=90)
    plate(image, x, y)
    return image


# ---------------------------------------------------------------- a lista


def modeled(make):
    """Uma peça com volume (models/corners.py), no lugar do canto."""
    return lambda nook: sdf.render(make(nook), (SIZE, SIZE), (FOOT, FOOT))


# As peças de cada tema.
PIECES = {
    "stone": {"web": partial(web, ramp="stone_wall", dew="ice 3 5"), "leaves": heaps.dry_leaves, "damp": heaps.damp},
    "castle": {"drape": drape, "web": partial(web, ramp="castle_wall", dew="ice 3 5"), "roses": roses},
    "ice": {"snow": heaps.snow, "seep": seep, "shrub": heaps.shrub},
    "moss": {"roots": heaps.roots, "fern": heaps.fern, "mushrooms": heaps.mushrooms},
    "kennel": {"hay": heaps.hay, "leash": leash, "chain": partial(chains, size=1.0, end=COLLAR)},
    "windmill": {"flour": heaps.flour, "pulley": modeled(solid.pulley), "broom": modeled(solid.broom), "web": partial(web, ramp="windmill_wall")},
    "sky": {"cloud": heaps.cloud, "laurel": laurel, "garland": garland},
    "mine": {"rocks": modeled(solid.rocks), "brace": modeled(solid.brace), "web": partial(web, ramp="mine_wall")},
    "keep": {"spears": modeled(solid.spears), "chain": partial(chains, size=1.3, end=HOOK), "web": partial(web, ramp="keep_wall")},
}
# As que sobem pela parede do fundo e só servem aos cantos do norte, e as que mudam de forma
# quando há uma coluna encostada no canto.
NORTH_ONLY = {"drape", "seep", "leash", "chain", "pulley", "broom", "brace", "spears"}
BESIDE_PIER = {"drape", "spears"}


def clips(theme):
    """O nome e o desenho de cada versão das peças de um tema: o canto, a parede do lado
    estreita (_narrow) e a coluna encostada nele (_pier)."""
    for name, make in PIECES[theme].items():
        for side in ("nw", "ne") if name in NORTH_ONLY else ("nw", "ne", "sw", "se"):
            for wide, suffix in ((HIGH, ""), (NARROW, "_narrow")):
                yield f"{name}_{side}{suffix}", partial(make, Nook(side, wide))
                if name in BESIDE_PIER:
                    yield f"{name}_{side}{suffix}_pier", partial(make, Nook(side, wide, True))
