"""O que se junta no pé dos cantos de uma sala, encostado nas duas paredes: neve, feno,
folhas, musgo, raízes, nuvem e farinha. Cada desenho recebe o canto dele (nook.Nook)."""

import math

import numpy as np

from . import fx, palette, sdf
from .ground import Rng
from .models import corners as solid
from .nook import (
    FOOT,
    HIGH,
    SIZE,
    blank,
    cast,
    crumbs,
    curve,
    grain,
    inks,
    leaf,
    lengths,
    mound,
    put,
    resting,
    stamp,
    stroke,
    tinted,
    tube,
    walk,
    wander,
)

# ------------------------------------------------------------------- neve


def snow(nook):
    """Neve que o vento juntou no canto."""
    mask, light = mound(nook, 12.5, 40, 11, 13.0, 1.1)
    image = blank()
    resting(image, mask, "ice_floor")
    tinted(image, mask, "ice_floor", np.floor(3.4 + light * 3.4))
    tinted(image, mask & ~np.roll(mask, -1, 0), "ice_floor", 3)
    low, high, top = inks("ice_floor 2 5 6")
    for x, y, k in crumbs(nook, Rng(5 + nook.seed), 9, 18, 46):
        if not mask[y, x]:
            put(image, x, y, top if k > 0.4 else high)
            if k > 0.6:
                put(image, x + 1, y, high)
            put(image, x, y + 1, low, 120)
    return image


BERRY = [".00.", "0320", "0210", ".00."]


def shrub(nook):
    """Arbusto seco que a neve do canto cobriu até o meio, com as últimas frutinhas e neve nas
    forquilhas."""
    rng = Rng(1600 + nook.seed)
    image = blank()
    # No norte ele se abre pela dobra, para não passar na frente da coluna. No sul é menor e
    # fica mais para a sala, porque a neve da parede do lado o cobriria.
    north = nook.sy > 0
    root = nook.path((4, 6) if north else (19, 14))[0]
    size = 1.0 if north else 0.74
    berries = []
    for turn, long in ((-52, 29), (38, 30), (-30, 37), (20, 35), (-6, 39)):
        # A parede estreita acaba logo, e o ramo se levanta para não passar da beira dela.
        turn *= 0.55 if turn < 0 and nook.wide < HIGH else 1.0
        turn = math.radians(turn + rng.uniform(-4, 4)) * nook.sx
        long *= size * rng.uniform(0.94, 1.06)
        ahead = np.array([math.sin(turn), -math.cos(turn)])
        side = np.array([-ahead[1], ahead[0]])
        bend = root + ahead * long * 0.5 - side * long * 0.10 * np.sign(turn)
        stem = curve(root, bend, root + ahead * long)
        for at, way in ((11, 1), (15, -1), (19, 1)):
            fork = stem[at] + (ahead * 0.75 + side * way * 0.7) * rng.uniform(5.5, 8.5) * size
            tube(image, [stem[at], fork], (0.8, 0.5), "brown", 1.0, 4.6, shade=50)
            berries.append(fork)
        tube(image, stem, (1.5, 1.1, 0.8, 0.5), "brown", 1.2, bark=0.1, seed=rng.randint(99), shade=50)
    wood = image[..., 3] == 255
    tinted(image, wood & ~np.roll(wood, 1, 0) & (grain(3.0, 88 + nook.seed) > 0.2), "ice", 5)
    for k, spot in enumerate(berries):
        if k % 3 != 1:
            stamp(image, BERRY, *spot, inks("red 0 1 2 4"))
    return fx.over(image, snow(nook))


# ---------------------------------------------------------- feno e folhas


def straws(image, mask, light, nook, rng, ramp, count, long=(6, 11), low=0.9, high=3.5):
    """Cobre um monte de fios de palha, do fundo para a frente. Cada um pega o tom do ponto em
    que cai, tem a ponta acesa e a sombra embaixo. Os fios se deitam em volta do monte, e só
    um ou outro sai dele."""
    colors = palette.ramp(ramp)
    ys, xs = np.nonzero(mask)
    middle = nook.path((4, 4))[0]
    for i in sorted(rng.randint(0, len(ys), count), key=lambda i: ys[i]):
        x, y = float(xs[i]), float(ys[i])
        loose = rng.rand() < 0.3
        turn = math.atan2(y - middle[1], x - middle[0]) + (0 if loose else math.pi / 2) + rng.normal(0, 0.5)
        half = rng.uniform(*long) / 2
        tone = low + (high - low) * light[ys[i], xs[i]] + rng.uniform(-0.7, 0.7)
        steps = np.arange(-half, half, 0.5)
        px = np.round(x + np.cos(turn) * steps).astype(int)
        py = np.round(y + np.sin(turn) * steps * 0.86).astype(int)
        for step, (a, b) in enumerate(zip(px, py)):
            if not (1 <= a < SIZE - 1 and 1 <= b < SIZE - 2):
                continue
            if mask[b + 1, a]:
                image[b + 1, a] = (*colors[max(0, int(tone) - 2)], 255)
            elif image[b + 1, a, 3] == 0:
                image[b + 1, a] = (*palette.rgb(palette.INK), 90)
            lit = 1 if step > len(steps) * 0.7 else 0
            image[b, a] = (*colors[int(np.clip(tone + lit, 0, len(colors) - 1))], 255)


def hay(nook):
    """Feno varrido para o canto, com palha solta em volta."""
    rng = Rng(300 + nook.seed)
    mask, light = mound(nook, 11.5, 34, 23, 7.0, 1.2, 0.10)
    image = blank()
    resting(image, mask, "kennel_floor")
    tinted(image, mask, "leaf_dry", 1)
    straws(image, mask, light, nook, rng, "leaf_dry", 190)
    low, high = inks("leaf_dry 2 3")
    for x, y, k in crumbs(nook, rng, 9, 22, 44):
        if mask[y, x]:
            continue
        for i in range(4 + int(k * 4)):
            fall = int(i * (k - 0.5))
            put(image, x + i, y + fall + 1, palette.INK, 80)
            put(image, x + i, y + fall, high if i > 2 else low)
    return image


# As folhas secas, deitadas no chão: 0 o contorno, 1 a sombra, 2 o corpo, 3 a luz e 4 a nervura.
DRY = [
    [".......00.", "....00330.", "...033340.", "..0333420.", ".0334220..", ".0342220..", ".042200...", ".4000.....", "4........."],
    ["....0....", "0..030..0", "030333020", ".0334220.", "033343220", ".0022200.", "..00400..", "....4....", "...4....."],
    ["...000....", ".003330...", "0333342200", "034444422.4", ".00222200.", "...0000..."],
    ["..0000..", ".033330.", "03444220", "032222104", ".0111100", "..0000.."],
    ["..00.....", ".0330....", ".03330...", "..03420..", "..034220.", "...02420.", "....00040", "........4"],
]
# As cores delas, uma linha por tom: ouro, laranja, tijolo, palha e a que ainda tem verde.
AUTUMN = [
    inks(name)
    for name in ("leaf_dry 0 1 3 4 1", "orange 0 1 3 4 1", "orange 0 1 2 3 0", "leaf_dry 0 1 2 3 1", "moss_wall 0 2 4 5 2")
]
# Onde fica cada uma no canto: as do monte, umas por cima das outras, e as que rolaram para
# longe, com o chão à vista entre elas.
FALLEN = (
    (5, 6), (14, 4), (7, 15), (23, 6), (15, 13), (3, -3), (34, 5), (6, 25), (24, 16), (-6, 5), (8, 34), (31, 26), (43, 9),
)


def dry_leaves(nook):
    """Folhas secas que o vento trouxe da entrada e deixou no canto: um montinho de folhas
    inteiras, e as outras espalhadas ao longo das paredes."""
    rng = Rng(500 + nook.seed)
    image = blank()
    lift = 3 if nook.sy > 0 else 6
    first = rng.randint(len(DRY))
    spots = []
    for k, (u, v) in enumerate(FALLEN):
        x, y = nook.at(u + rng.uniform(-1.6, 1.6), v + lift + rng.uniform(-1.6, 1.6))
        spots.append((y, x, DRY[(first + k * 2 + k // 5) % len(DRY)], AUTUMN[(first + k * 3 + k // 5) % len(AUTUMN)]))
    for y, x, rows, colors in sorted(spots, key=lambda spot: spot[0]):
        layer = blank()
        stamp(layer, rows, x, y, colors, rng.rand() < 0.5, rng.rand() < 0.4)
        cast(image, layer[..., 3] > 0, 90, ((1, 1), (1, 2)))
        image = fx.over(image, layer)
    return image


# ----------------------------------------------------------------- plantas


def roots(nook):
    """Raízes que entram pelo alto da dobra, descem por ela e se abrem no chão, com
    musgo no lado da luz."""
    rng = Rng(900 + nook.seed)
    image = blank()
    w = nook.wide

    def grow(points, radii, high, bark, sway=2.0):
        line = nook.path(*wander(points, rng, sway))
        tube(image, line, radii, "brown", 0.8, high, bark=bark, seed=rng.randint(99))

    grow([(-w * 0.80, -31), (-w * 0.40, -27), (-3, -21)], (1.8, 0.8), 4.6, 0.12)
    grow([(-w * 0.62, -24), (-w * 0.70, -8), (-w * 0.55, 8)], (1.8, 0.8), 4.6, 0.12)
    grow([(-3, -3), (14, 4), (26, 3), (40, 7)], (3.4, 2.6, 0.9), 4.8, 0.14)
    grow([(-3, -3), (3, 14), (3, 27), (7, 40)], (3.4, 2.6, 0.9), 4.8, 0.14)
    grow([(-5, -5), (9, 10), (18, 14), (27, 24)], (3.6, 2.6, 0.9), 4.8, 0.14)
    trunk = [(-w - 7, -46), (-w + 5, -36), (-w * 0.68, -26), (-w * 0.34, -14), (2, 2)]
    grow(trunk, (0.7, 3.2, 4.4, 4.8, 4.0), 5.0, 0.16, 2.4)
    wood = image[..., 3] == 255
    moss = wood & (grain(5.0, 60 + nook.seed) > 0.18) & ~np.roll(wood, 3, 0)
    tinted(image, moss, "green", 3)
    tinted(image, moss & ~np.roll(wood, 1, 0), "green", 4)
    return image


def frond(image, line, wide, bright=0.0):
    """Uma folha de samambaia ao longo de uma curva: a haste e os folíolos dos dois lados, que
    encolhem até a ponta. Os do lado da luz são mais claros, e entre eles aparece o avesso
    escuro."""
    colors = palette.RAMPS["green"]
    layer = blank()
    for t, spot, ahead in walk(line, 3.0, lengths(line)[-1] * 0.12):
        reach = 0.6 + wide * math.sin(math.pi * min(1.0, 0.28 + 0.72 * t)) ** 0.9
        for side in (-1, 1):
            out = np.array([-ahead[1], ahead[0]]) * side
            lean = out * 0.78 + ahead * 0.66
            tone = 2.9 + (-0.50 * out[0] - 0.66 * out[1]) * 1.2 + bright + t * 0.6
            for thick in (0.9, 0.0):
                for step in np.arange(0.5, reach * (0.72 if thick else 1.0), 0.5):
                    x, y = spot + lean * step + ahead * thick - 0.5
                    put(layer, x, y, colors[int(np.clip(tone - (0.8 if thick else 0.0), 1, 5))])
    for x, y in stroke(line):
        put(layer, x - 0.5, y - 0.5, colors[2])
    solid_part = layer[..., 3] > 0
    ring = fx.outline(layer, colors[0])
    near = sum(np.roll(solid_part, step, (0, 1)).astype(int) for step in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    ring[~solid_part & (near >= 2)] = (*palette.rgb(colors[1]), 255)
    cast(image, solid_part, 80, ((1, 2),))
    image[:] = fx.over(image, ring)


# Para onde se abre cada folha da samambaia, em graus do canto, e o comprimento dela.
FRONDS = ((-128, 24), (-158, 20), (12, 31), (168, 23), (96, 31), (132, 25), (30, 30), (74, 30), (52, 25), (-105, 14), (88, 16), (16, 15))


def fern(nook):
    """Samambaia nascida na junta do canto, com as folhas abertas em leque pela dobra,
    pela parede do lado e pelo chão."""
    rng = Rng(1100 + nook.seed)
    image = blank()
    root = np.array([1.0, 2.0])
    for angle, long in FRONDS:
        turn = math.radians(angle + rng.uniform(-6, 6))
        long *= rng.uniform(0.88, 1.08)
        ahead = np.array([math.cos(turn), math.sin(turn)])
        bend = np.array([-ahead[1], ahead[0]]) * rng.choice([-1, 1]) * long * 0.12
        a, b, c = nook.path(root, root + ahead * long * 0.55 + bend, root + ahead * long)
        b[1] -= long * 0.16
        frond(image, curve(a, b, c, 60), long * 0.19, rng.uniform(-0.5, 0.4))
    return image


# Cogumelos: 0 o contorno, 1 a sombra do chapéu, 2 o chapéu, 3 o lado aceso, 4 a pinta,
# 5 o pé e 6 a sombra do pé.
MUSHROOMS = [
    ["..0000..", ".033220.", "03342210", "03222410", "00112100", ".0056600", "..0560..", "..0560..", "...00..."],
    ["..000..", ".03320.", "0342210", "0221100", ".00560.", "..0560.", "..000.."],
    [".0000.", "033210", "022410", ".0560.", "..00.."],
    [".000.", "03210", "00500", ".050.", "..0.."],
]


def mushrooms(nook):
    """Cogumelos numa almofada de musgo."""
    rng = Rng(1300 + nook.seed)
    mask, light = mound(nook, 8.0, 29, 61, 6.0, 1.2, 0.16)
    image = blank()
    resting(image, mask, "moss_floor", ((2, 80), (1, 120)))
    tinted(image, mask, "green", np.clip(np.floor(1.2 + light * 2.6 + grain(2.4, 70 + nook.seed) * 0.9), 1, 4))
    tinted(image, mask & ~np.roll(mask, -1, 0), "green", 0)
    spots = [(-5, -2, 1), (7, 0, 0), (16, 3, 2), (1, 10, 1), (10, 9, 2), (3, 19, 2), (24, 3, 3), (17, 9, 3), (6, 25, 3)]
    lift = 4 if nook.sy < 0 else 0
    placed = [(*nook.at(u + rng.uniform(-1.5, 1.5), v + lift + rng.uniform(-1.5, 1.5)), kind) for u, v, kind in spots]
    for x, y, kind in sorted(placed, key=lambda at: int(at[1])):
        rows = MUSHROOMS[kind]
        stamp(image, rows, int(x), int(y) - len(rows) // 2 + 1, inks("orange 0 2 3 4", "bone 4 4 2"))
    return image


# As manchas de limo soltas da do canto: o meio e os raios.
PATCHES = ((27, 4, 7.5, 4.0), (4, 28, 4.0, 6.0), (22, 18, 4.5, 2.8), (39, 6, 3.0, 2.0))


def damp(nook):
    """Umidade que desce pela dobra: o escorrido escuro na pedra e no chão e um tapete baixo
    de limo no pé dela, que sobe um pouco pelas paredes e se desfaz em manchas."""
    rng = Rng(1200 + nook.seed)
    image = blank()
    w = nook.wide
    # O escorrido segue a dobra e se abre embaixo, em línguas.
    slope = np.clip(-nook.v / HIGH, 0, 1)
    streak = grain(4.0, 25 + nook.seed) * 4.0 + 9.0 - slope * 4.0 - np.abs(nook.u + slope * w)
    wall = (nook.v < 0) & (nook.v > -HIGH + 3) & (nook.u > -w + 2)
    pool = 30 + grain(6.0, 27 + nook.seed) * 9 - np.hypot(nook.u * 0.8, nook.v)
    for wet, alpha in ((0, 80), (4, 120)):
        tinted(image, ((streak > wet) & wall) | ((pool > wet * 1.6) & nook.floor), "stone_wall", 0, alpha)
    rough = grain(5.0, 71 + nook.seed) * 5.0 + grain(1.7, 73 + nook.seed) * 3.2
    lift = 0 if nook.sy > 0 else 4
    v = nook.v - lift
    carpet = np.where(nook.floor, 18 - np.hypot(np.maximum(nook.u, 0) * 0.84, np.maximum(v, 0) * 1.15), -99.0)
    up = 9 - np.maximum(np.maximum(nook.u, v), 0) * 0.42 - np.maximum(-nook.u, -nook.v)
    carpet = np.where(nook.floor, carpet, up * 1.2)
    for u, down, wide, tall in PATCHES:
        carpet = np.maximum(carpet, (1 - np.hypot((nook.u - u) / wide, (v - down) / tall)) * tall * 1.5 - 60 * (nook.v < -2) - 60 * (nook.u < -2))
    mask = carpet + rough > 0
    resting(image, mask, "stone_wall", ((2, 70), (1, 120)))
    tone = 2.7 + grain(3.4, 91 + nook.seed) * 1.5 + grain(1.5, 93 + nook.seed) * 0.7
    tinted(image, mask, "moss_wall", np.clip(np.floor(tone), 1, 4))
    tinted(image, mask & ~np.roll(mask, 1, 0), "moss_wall", 4)
    tinted(image, mask & ~np.roll(mask, -1, 0), "moss_wall", 1)
    ys, xs = np.nonzero(mask & np.roll(mask, 3, 0))
    leaves = palette.RAMPS["moss_wall"]
    for i in sorted(rng.randint(0, len(ys), 11), key=lambda i: ys[i]):
        for j in range(rng.randint(2, 5)):
            put(image, xs[i] + (j > 2) * nook.sx, ys[i] - j, leaves[min(6, 3 + j)])
    return image


# ----------------------------------------------------------- nuvem e farinha

# Os gomos da nuvem, do que sobe pela dobra ao que se arrasta pela parede: quanto para a sala,
# quanto acima da barriga e o raio.
PUFFS = [(-17, 9, 7.5), (-7, 7, 10.5), (6, 7, 12.0), (18, 5, 9.5), (28, 3.5, 7.0), (37, 1.5, 4.5), (-9, 17, 7.5), (2, 20, 8.5), (12, 14, 8.0), (-22, 3, 4.5)]


def cloud(nook):
    """Nuvem que entrou na torre e se deitou no canto, em gomos redondos e de barriga chata,
    na mesma luz das que passam lá embaixo (pits.clouds), com fiapos soltos rente ao chão."""
    rng = Rng(1700 + nook.seed)
    lean = nook.wide / HIGH
    base = FOOT + 9 if nook.sy > 0 else FOOT - 2
    balls = []
    for u, up, r in PUFFS:
        x = nook.at(u * (lean if u < 0 else 1) + rng.uniform(-1, 1), 0)[0]
        balls.append((x, base - up, r * rng.uniform(0.94, 1.08)))
    mask, light, _thick = fx.cloud(SIZE, SIZE, balls, 77 + nook.seed, 0.05, merge=2.1)
    belly = base + 2.0 + grain(5.0, 12 + nook.seed)[0][None, :] * 1.6
    row = nook.y + FOOT
    mask &= row < belly
    image = blank()
    # A bruma que escorre dela pelo chão.
    mist = 1 - np.hypot((nook.u - 12) / 33, (row - base - 1) / 9) + grain(7.0, 33 + nook.seed) * 0.22
    tinted(image, (mist > 0) & nook.floor, "sky", 5, 70)
    tinted(image, (mist > 0.36) & nook.floor, "sky", 6, 120)
    tinted(image, np.roll(mask, 2, 0) & ~mask, "sky_wall", 1, 90)
    # A barriga fica na sombra.
    tone = 3 + np.digitize(light, (0.14, 0.34, 0.56, 0.80))
    tone = np.where(row > belly - 4, np.minimum(tone, 5), tone)
    tinted(image, mask, "sky", np.maximum(tone, 4))
    low, high = inks("sky 5 7")
    for k in range(3):
        away, down = (rng.uniform(26, 42) if k else 4, 7 + k * 4) if nook.sy > 0 else (30 + k * 5, -8 - k * 5)
        x, y = nook.at(away, 0)[0], base + down + rng.randint(3)
        for i in range(int(rng.uniform(5, 10))):
            put(image, x + i, y, high, 200)
            put(image, x + i + 1, y + 1, low, 130)
    return image


def dust(nook, seed):
    """O pó que voou em volta do monte de farinha e deixa ver o chão, com grãos soltos."""
    image = blank()
    haze = grain(7.0, seed + nook.seed) * 9 + 48 - np.maximum(nook.u, 0) - np.maximum(nook.v, 0) * 1.3
    tinted(image, (haze > 0) & nook.floor, "bone", 3, 56)
    tinted(image, (haze > 9) & nook.floor, "bone", 3, 100)
    low, high = inks("bone 3 4")
    for x, y, k in crumbs(nook, Rng(seed + 8 + nook.seed), 14, 16, 46):
        put(image, x, y, high, 220)
        if k > 0.5:
            put(image, x + 1, y, low, 190)
    return image


def flour(nook):
    """Farinha que vazou de um saco esquecido no canto. O pó não tem contorno de tinta, só a
    beira num tom dele mesmo."""
    sack = sdf.render(solid.torn_sack(nook), (SIZE, SIZE), (FOOT, FOOT))
    pile = sdf.render(solid.flour(nook), (SIZE, SIZE), (FOOT, FOOT), outline=False, inner=0)
    return fx.over(fx.over(dust(nook, 83), sack), fx.outline(pile, palette.RAMPS["bone"][1]))
