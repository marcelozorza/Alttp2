"""Cenário e logotipo da tela de título, e o mesmo lugar na tela de vitória.

O título é um anoitecer com a lua cheia atrás do Giorgino: céu pontilhado,
nuvens, os castelos do jogo no horizonte, a mata ao longe e, na frente, um
morro de relva com árvores dos dois lados. A vitória é a manhã seguinte, com o
sol nascendo atrás dele.

O lugar vai para o jogo em camadas (ui/vista.gd), para as nuvens andarem e as
árvores balançarem: o céu, as nuvens, o que se vê ao longe, o morro e as
árvores, que são as mesmas nas duas telas."""

import math
from dataclasses import dataclass
from functools import partial

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.interpolate import CubicSpline

from . import foliage, fx, palette, sdf
from .ground import Rng, fbm, over, relief
from .world import scenery
from .world.terrain import blotches

W, H = 960, 540
HORIZON = 432


@dataclass(frozen=True)
class Scene:
    """As cores e a posição de cada parte. Toda lista vai do escuro ao claro,
    menos a do céu, que vai do alto ao horizonte."""

    sky: tuple
    halo: float
    # Centro e raio da lua ou do sol.
    disc: tuple
    face: tuple
    is_moon: bool
    clouds: tuple
    # A serra de trás, a luz e a neve dela, e a da frente com a luz.
    ridges: tuple
    castles: tuple
    castle: str
    window: str
    # Tronco e borda de cada fileira de pinheiros, da de trás à da frente.
    woods: tuple
    # Quanto a relva é mais clara, e a cor da luz na borda das árvores.
    grass: float
    rim: str


NIGHT = Scene(
    sky=("#141a42", "#1b1036", "#321d5b", "#52338c", "#8f2f5f", "#c94d7d", "#f27057", "#f7b159", "#ffdf9b"),
    halo=1.35,
    disc=(480, 268, 172),
    face=("#b5522d", "#de8037", "#f7b159", "#fbd45e", "#ffdf9b", "#fff4b8"),
    is_moon=True,
    clouds=("#321d5b", "#52338c", "#8f2f5f", "#c94d7d", "#f27057", "#f7b159"),
    ridges=("#52338c", "#7c53bd", "#aa83e2", "#321d5b", "#52338c"),
    castles=(196, 724),
    castle="#321d5b",
    window="#ffcf52",
    woods=(("#1d2f70", "#2a53a8"), ("#143c3b", "#1f5c40"), ("#0e2632", "#143c3b")),
    grass=0.0,
    rim="#f7b159",
)
DAWN = Scene(
    sky=("#3265ba", "#3f7ccd", "#5a9be0", "#84bdf0", "#b2dcfa", "#ffe0dc", "#ffdf9b", "#fff4b8", "#fffbec"),
    halo=2.6,
    disc=(255, 282, 150),
    face=("#ffcf52", "#ffdf9b", "#fff4b8", "#fffbec"),
    is_moon=False,
    clouds=("#84bdf0", "#b2dcfa", "#fbb4bd", "#ffe0dc", "#fff4b8", "#fffdf6"),
    ridges=("#7c95c8", "#a5bcdf", "#f4fbff", "#586da9", "#7c95c8"),
    castles=(48, 432),
    castle="#586da9",
    window="#262f5e",
    woods=(("#276849", "#3d8a4c"), ("#1a4a43", "#276849"), ("#123038", "#1a4a43")),
    grass=0.9,
    rim="#fbd45e",
)

BAYER = np.array(
    [
        [0, 32, 8, 40, 2, 34, 10, 42],
        [48, 16, 56, 24, 50, 18, 58, 26],
        [12, 44, 4, 36, 14, 46, 6, 38],
        [60, 28, 52, 20, 62, 30, 54, 22],
        [3, 35, 11, 43, 1, 33, 9, 41],
        [51, 19, 59, 27, 49, 17, 57, 25],
        [15, 47, 7, 39, 13, 45, 5, 37],
        [63, 31, 55, 23, 61, 29, 53, 21],
    ]
) / 64.0


def _dither(value, colors, tight=0.55):
    """Índice de cor com passagem pontilhada, só perto da troca de tom."""
    h, w = value.shape
    grid = np.tile(BAYER, (h // 8 + 1, w // 8 + 1))[:h, :w]
    index = np.floor(value + 0.5 + (grid - 0.5) * tight).astype(int)
    return np.array([palette.rgb(c) for c in colors], np.uint8)[np.clip(index, 0, len(colors) - 1)]


def _put(image, mask, color):
    image[mask, :3] = palette.rgb(color)
    image[mask, 3] = 255


def _sky(scene):
    y, x = np.mgrid[0:H, 0:W].astype(float)
    cx, cy, r = scene.disc
    d = np.hypot(x - cx, y - cy)
    t = y / HORIZON
    value = 0.15 + 3.3 * t**1.5 + 2.2 * np.clip((t - 0.72) / 0.28, 0, 1) ** 1.4
    value += scene.halo * np.clip(1 - (d - r) / 190.0, 0, 1) ** 2.0
    image = np.dstack([_dither(value, scene.sky, 1.0), np.full((H, W), 255, np.uint8)])
    disc = d < r
    if not scene.is_moon:
        image[disc, :3] = _dither(3.4 - 2.2 * (d / r) ** 3, scene.face, 0.9)[disc]
        return image
    # Estrelas pequenas, mais ralas perto da lua.
    rng = Rng(5)
    for _ in range(190):
        sx, sy = rng.randint(W), rng.randint(300)
        if math.hypot(sx - cx, sy - cy) < r + 60 or rng.rand() < sy / 330.0:
            continue
        image[sy, sx, :3] = palette.rgb(["#7d7596", "#aca4c0", "#d5cedd"][rng.randint(3)])
    # Lua cheia dourada, com mares e crateras.
    mare = blotches(11, 58)[:H, :W]
    face = 4.0 - 1.0 * np.clip((x - cx + y - cy) / (r * 1.5), -1, 1) - 0.75 * np.clip((mare - 0.62) / 0.05, 0, 1)
    tones = scene.face
    image[disc, :3] = _dither(face, tones, 0.9)[disc]
    for px, py, pr in ((-104, -46, 17), (-128, 6, 8), (128, -30, 13), (-78, -84, 7), (120, 26, 7)):
        e = np.hypot(x - cx - px, (y - cy - py) * 1.12)
        _put(image, (e < pr) & disc, tones[4])
        _put(image, (np.hypot(x - cx - px + 1.5, (y - cy - py + 2) * 1.12) < pr - 1.5) & disc, tones[2])
    _put(image, (d >= r) & (d < r + 1.6), tones[2])
    return image


# Nuvens: o centro e o raio de cada uma. As que ficam acima da linha CLOUD_SPLIT estão
# mais longe e andam mais devagar.
CLOUDS = ((180, 336, 40), (850, 300, 46), (270, 404, 30), (690, 396, 34), (330, 176, 20), (640, 214, 18))
CLOUD_TOP, CLOUD_SPLIT, CLOUD_END = 141, 225, 414
# Quantos pixels a base desce abaixo da linha dela, no meio da nuvem, e os gomos que
# caem ainda mais: onde ficam, em raios da nuvem a partir do meio, e o tamanho deles.
CLOUD_SAG = 4
CLOUD_DROPS = ((-2.2, 0.36), (-1.0, 0.60), (-0.45, 0.34), (0.8, 0.50), (1.9, 0.44))
# O que cabe na transparência: a luz vai deste número até ele mais SPAN.
DARKEST, SPAN = -1.0, 4.0


def _cloud_light():
    """A luz que cada nuvem tem sozinha, sem a da lua ou a do sol. A base é achatada, e
    cada gomo desce um pouco abaixo dela, uns mais do que outros. A nuvem que sai por um
    lado entra pelo outro. Onde não há nuvem, é nan."""
    rng, loose = Rng(23), Rng(31)
    fold = 240
    y = np.mgrid[0:H, 0 : W + 2 * fold][0].astype(float)
    out = np.full((H, W), np.nan)
    for cx, cy, r in CLOUDS:
        balls = []
        for i in range(26):
            u = rng.uniform(-1, 1)
            size = r * (1 - 0.80 * abs(u) ** 1.3) * rng.uniform(0.42, 1.0) + 4
            balls.append((fold + cx + u * r * 3.9, cy - rng.uniform(0.0, 0.55) * r * (1 - abs(u)), rng.uniform(-9, 9), size))
        top, light = foliage._volume((W + 2 * fold, H), balls)
        # Abaixo da linha da base, as linhas andam mais depressa pelo volume.
        lowest = max(by + size for _bx, by, _bz, size in balls)
        rows = np.arange(H)
        rows = np.where(rows > cy, cy + (rows - cy) * (lowest - cy) / CLOUD_SAG, rows)
        rows = np.minimum(rows.astype(int), H - 1)
        top, light = top[rows], light[rows]
        drops = []
        for along, share in CLOUD_DROPS:
            size = min(share * r, 15) * loose.uniform(0.7, 1.25) + 2
            drops.append((fold + cx + (along + loose.uniform(-0.3, 0.3)) * r, cy - 0.2 * size, 0, size))
        # Achatados também, para não parecerem bolas presas embaixo.
        under, shade = foliage._volume((W + 2 * fold, H), drops)
        rows = np.where(np.arange(H) > cy, cy + (np.arange(H) - cy) * 1.7, np.arange(H))
        rows = np.minimum(rows.astype(int), H - 1)
        under, shade = under[rows], shade[rows] + 0.35
        # Eles só aparecem embaixo da nuvem, e nunca soltos dela.
        hangs = (under > -1e8) & (y > cy - 1) & (top[cy - 2] > -1e8)
        top, light = np.where(hangs, under, top), np.where(hangs, shade, light)
        value = 0.7 + 1.9 * light - 1.6 * np.clip((y - cy + r * 0.8) / (r * 0.9), 0, 1)
        value[top < -1e8] = np.nan
        for turn in (-W, 0, W):
            columns = np.arange(W) + fold + turn
            inside = (columns >= 0) & (columns < W + 2 * fold)
            part = value[:, columns[inside]]
            out[:, inside] = np.where(np.isnan(part), out[:, inside], part)
    used = np.nonzero(~np.isnan(out).all(axis=1))[0]
    assert used.min() >= CLOUD_TOP and used.max() < CLOUD_END and CLOUD_SPLIT not in used, "nuvem fora da faixa dela"
    return out


def clouds():
    """As nuvens das duas telas. A transparência de cada pixel guarda a luz da nuvem. O
    jogo soma a da lua ou a do sol, que não anda com ela, e escolhe a cor
    (ui/clouds.gdshader)."""
    light = _cloud_light()[CLOUD_TOP:CLOUD_END]
    image = fx.blank(W, light.shape[0])
    solid = ~np.isnan(light)
    _put(image, solid, "#fffdf6")
    image[solid, 3] = 1 + np.round(np.clip((light[solid] - DARKEST) / SPAN, 0, 1) * 254)
    return image


def cloud_tones(scene):
    """As cores das nuvens em blocos de 3 pixels."""
    tones = np.array([(*palette.rgb(c), 255) for c in scene.clouds], np.uint8)
    return tones[None].repeat(3, 0).repeat(3, 1)


def _paint_clouds(image, scene):
    """As nuvens como o jogo as mostra ao abrir a tela."""
    light = _cloud_light()
    solid = ~np.isnan(light)
    toward = np.clip(1 - np.abs(np.arange(W) - scene.disc[0]) / 460.0, 0, 1)
    image[solid, :3] = _dither(np.nan_to_num(light) + 1.5 * toward, scene.clouds, 0.8)[solid]


def _ridge(seed, base, height, cells):
    """Linha de serra: altura de cada coluna."""
    line = fbm((8, W), cells, seed, 4)[3]
    return base - (line - line.min()) / (np.ptp(line) + 1e-6) * height


def _towers(image, x, ground, shape, color, window):
    """Silhueta de um castelo, bloco a bloco, com janelas acesas."""
    ink, lit = ((*palette.rgb(c), 255) for c in (color, window))
    for left, width, tall, top in shape:
        a, b = x + left, x + left + width
        image[max(0, ground - tall) : ground + 40, a:b] = ink
        if top == "teeth":
            for i in range(a, b, 6):
                image[ground - tall - 4 : ground - tall, i : i + 3] = ink
        elif top == "cone":
            half = width / 2 + 2
            for j in range(int(half * 2.2)):
                k = int(j / 2.2)
                image[ground - tall - int(half * 2.2) + j, int(a + width / 2 - k) : int(a + width / 2 + k) + 1] = ink
        for j in range(ground - tall + 8, ground - 4, 13):
            if width >= 9 and (j * 7 + left) % 3:
                image[j : j + 4, a + width // 2 - 1 : a + width // 2 + 1] = lit


# A primeira linha da camada do que se vê ao longe.
FAR_TOP = 240


def far(scene=NIGHT):
    """Serras, os castelos e a mata ao longe, da linha FAR_TOP para baixo."""
    image = fx.blank(W, H)
    y = np.mgrid[0:H, 0:W][0]
    back, back_light, snow_light, near, near_light = scene.ridges
    line = _ridge(31, 440, 104, 7)
    _put(image, y > line, back)
    _put(image, (y > line) & (y < line + 2.5), back_light)
    snow = (y > line) & (y < line + 13 + 7 * np.sin(np.arange(W) * 0.31) + 4 * np.sin(np.arange(W) * 0.83)) & (line < 384)
    _put(image, snow, snow_light)
    keep = [(0, 16, 62, "teeth"), (16, 34, 40, "teeth"), (26, 12, 84, "cone"), (50, 16, 58, "teeth"), (-16, 16, 30, "teeth"), (66, 14, 28, "teeth")]
    spire = [(0, 12, 104, "cone"), (-9, 9, 52, "cone"), (12, 9, 66, "cone"), (-18, 9, 26, "teeth"), (21, 10, 34, "teeth")]
    _towers(image, scene.castles[0], 384, keep, scene.castle, scene.window)
    _towers(image, scene.castles[1], 372, spire, scene.castle, scene.window)
    line = _ridge(8, 446, 58, 9)
    _put(image, y > line, near)
    _put(image, (y > line) & (y < line + 2), near_light)
    # Mata: fileiras de pinheiros, cada uma mais escura que a de trás.
    rng = Rng(3)
    for base, tall, (color, edge) in zip((436, 452, 478), (34, 46, 58), scene.woods):
        _put(image, y > base, color)
        x = -10
        while x < W + 10:
            height = tall * rng.uniform(0.62, 1.1)
            for j in range(int(height)):
                k = j / height
                wide = 1 + (k * 0.62 + 0.38 * ((k * 4.0) % 1.0) * k) * height * 0.42
                row = int(base - height + j)
                a, b = int(x - wide), int(x + wide)
                image[row, max(0, a) : max(0, b)] = (*palette.rgb(color), 255)
                if 0 <= a < W - 1:
                    image[row, a] = (*palette.rgb(edge), 255)
            x += tall * rng.uniform(0.22, 0.42)
    assert not image[:FAR_TOP, :, 3].any(), "o que está ao longe passou de FAR_TOP"
    return image[FAR_TOP:]


def sky(scene=NIGHT):
    return _sky(scene)


def back(scene=NIGHT):
    """O fundo inteiro numa imagem só, para o ícone (tools/pixel/app_icon.py)."""
    image = _sky(scene)
    _paint_clouds(image, scene)
    image[FAR_TOP:] = over(image[FAR_TOP:], far(scene))
    return image


# A primeira linha do morro na tela.
HILL_TOP = 426
# As árvores e as moitas: o desenho (TREES), a coluna do pé e quanto ele fica abaixo
# da crista. De manhã, o lugar do carvalho grande fica livre para o Giorgino.
GROVE = (("fir_c", 928, 34), ("oak", 838, 20), ("fir_b", 742, 12), ("bush_a", 690, 26), ("bush_b", 780, 52), ("bush_c", 30, 66), ("bush_d", 900, 70))
NIGHT_GROVE = (("fir_a", 214, 14), ("oak_big", 84, 46), ("bush_e", 262, 30), *GROVE)
DAWN_GROVE = (("fir_a", 34, 14), *GROVE)


def _crest(x):
    """A linha da crista do morro em cada coluna da tela."""
    return 466 - 16 * np.cos((x - 480) / 960 * math.pi * 1.5) + 5 * np.sin(x / 47.0) + 3 * np.sin(x / 19.0 + 1)


def places(grove):
    """O pé de cada árvore, em pixels do mundo, para ui/vista.gd."""
    spots = ((name, x, int(_crest(x)) + down) for name, x, down in grove)
    return [(name, x // 3 * 2, y // 3 * 2) for name, x, y in sorted(spots, key=lambda s: s[2])]


def _backlit(scene, x, y):
    """Onde a luz de trás não chega, de 0 a 1: a sombra do Giorgino e a das árvores vêm
    para a frente e se abrem para longe da lua ou do sol."""
    ragged = 7 * (blotches(29, 12)[:H, :W] - 0.5)
    down = np.maximum(y - _crest(x), 0)
    middle = scene.disc[0]
    dark = np.abs(x - middle) < 58 + down * 0.5 + ragged
    for name, foot, below in NIGHT_GROVE if scene.is_moon else DAWN_GROVE:
        wide = SHADOWS[name.split("_")[0] if name != "oak_big" else name]
        away = (y - _crest(foot) - below) / 0.55
        slant = (foot - middle) / 420.0
        across = np.abs(x - foot - slant * away)
        crown = np.hypot(across / wide, (away - wide * 1.25) / (wide * 1.15)) < 1 + ragged / 60
        trunk = (across < wide * 0.13 + 2) & (away > -4) & (away < wide)
        dark |= crown | trunk
    return dark


# Meia largura da sombra de cada tipo de árvore.
SHADOWS = {"fir": 40, "oak": 48, "oak_big": 104, "bush": 26}


def _blades(rng, tall=5):
    """Ruído em riscos de pé, de um pixel de largura: cada um é uma folha de capim."""
    blade = rng.rand(H // tall + 2, W)
    rows = (np.mgrid[0:H, 0:W][0] + (rng.rand(W) * tall).astype(int)) // tall
    return np.take_along_axis(blade, rows, 0)


def hill(scene=NIGHT):
    """O morro da frente, da linha HILL_TOP para baixo, sem as árvores."""
    image = fx.blank(W, H)
    y, x = np.mgrid[0:H, 0:W].astype(float)
    top = _crest(x[0])
    rng = Rng(12)
    ground = y > top
    glow = np.clip(1 - np.abs(x - scene.disc[0]) / 520.0, 0, 1)
    depth = np.clip((y - top) / 110.0, 0, 1)
    tone = 3.2 + scene.grass + 1.2 * (blotches(41, 46)[:H, :W] - 0.5) + glow * 0.9 - depth * 1.6
    # A luz vem de trás e raspa a crista. Um tom passa ao outro em folhas de capim.
    tone += np.clip(1 - (y - top) / 9.0, 0, 1) * glow * 1.2
    tone -= 1.3 * _backlit(scene, x, y)
    tone += 1.0 * (_blades(rng) - 0.5)
    colors = np.array(palette.ramp("grass"), np.uint8)
    image[ground, :3] = colors[np.clip(tone.astype(int), 0, 5)][ground]
    image[ground, 3] = 255
    # Folhas de capim na crista, acesas por trás, e tufos espalhados.
    for i in range(0, W, 2):
        tall = rng.uniform(4, 13) + 4 * math.sin(i / 23.0) ** 2
        lean = rng.uniform(-0.25, 0.45)
        shade = int(np.clip(3 + glow[0, i] * 1.7 + rng.uniform(-0.8, 0.9), 2, 5))
        for j in range(int(tall)):
            px, py = int(i + lean * j), int(top[i] - j + 3)
            if 0 <= px < W:
                image[py, px] = (*palette.rgb(palette.RAMPS["grass"][min(6, shade + (j > tall - 4))]), 255)
    for _ in range(150):
        i, j = rng.randint(W), HILL_TOP + rng.randint(H - HILL_TOP)
        if j < top[i] + 8:
            continue
        near = (j - top[i]) / 100.0
        for blade in range(3):
            for k in range(int(4 + 5 * near)):
                px, py = int(i + blade * 2 + (blade - 1) * k * 0.4), j - k
                if 0 <= px < W:
                    shade = int(np.clip(tone[j, i] + (1 if k > 2 else -1), 0, 6))
                    image[py, px] = (*palette.rgb(palette.RAMPS["grass"][shade]), 255)
    petals = [("#fffdf6", "#fbd45e"), ("#fbb4bd", "#fff4b8"), ("#aa83e2", "#fbd45e")]
    for _ in range(22):
        i, j = rng.randint(W - 8) + 4, HILL_TOP + rng.randint(H - HILL_TOP - 8)
        if j < top[i] + 14:
            continue
        petal, core = petals[rng.randint(3)]
        for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (0, -1), (0, 1), (-1, 0), (1, 0)):
            image[j + dy, i + dx] = (*palette.rgb(petal), 255)
        image[j, i] = (*palette.rgb(core), 255)
    assert not image[:HILL_TOP, :, 3].any(), "o morro passou de HILL_TOP"
    return image[HILL_TOP:]


# O quadro das árvores, com folga para o carvalho grande, e o pé delas nele.
TREE, TREE_FOOT = (300, 324), (150, 300)


def _big_oak():
    trunk = sdf.render(scenery._trunk(lean=6, tall=120, thick=19), TREE, TREE_FOOT)
    leaves = foliage.crown(TREE, foliage.cluster((156, 112), 112, 13, 6, 0.86), "grass", 6, step=5.4)
    foliage.outline(leaves)
    return over(scenery._under(trunk, leaves, 16), leaves)


def _bush(seed):
    return foliage.outline(foliage.crown((90, 60), foliage.cluster((45, 34), 30, 7, seed, 0.62), "grass", seed))


def _planted(draw, foot):
    """Um desenho menor posto no quadro das árvores, pelo pé."""
    image, small = fx.blank(*TREE), draw()
    left, top = TREE_FOOT[0] - foot[0], TREE_FOOT[1] - foot[1]
    image[top : top + small.shape[0], left : left + small.shape[1]] = small
    return image


# As partes que mudam de uma tela para a outra.
LAYERS = {"sky": sky, "far": far, "hill": hill, "cloud_tones": cloud_tones}
TREES = {
    "oak_big": _big_oak,
    "oak": partial(_planted, partial(scenery.oak, 14, radius=50), scenery.TREE_FOOT),
    "fir_a": partial(_planted, partial(scenery.fir, 21, height=134, width=88), scenery.TREE_FOOT),
    "fir_b": partial(_planted, partial(scenery.fir, 9, height=128, width=84), scenery.TREE_FOOT),
    "fir_c": partial(_planted, partial(scenery.fir, 33, height=136, width=90), scenery.TREE_FOOT),
    "bush_a": partial(_planted, partial(_bush, 8), (45, 56)),
    "bush_b": partial(_planted, partial(_bush, 5), (45, 56)),
    "bush_c": partial(_planted, partial(_bush, 3), (45, 56)),
    "bush_d": partial(_planted, partial(_bush, 6), (45, 56)),
    "bush_e": partial(_planted, partial(_bush, 4), (45, 56)),
}
# As que ficam à esquerda da lua e do sol recebem a luz do lado direito.
LEFT = ("oak_big", "fir_a", "bush_c", "bush_e")


def _dusk(image, steps):
    """Cada cor das folhas e do tronco desce steps tons na rampa dela."""
    out = image.copy()
    for name in ("grass", "green", "wood"):
        tones = [palette.rgb(c) for c in palette.RAMPS[name]]
        for i, tone in enumerate(tones):
            here = (image[..., :3] == tone).all(axis=2)
            out[here, :3] = np.array(tones, np.uint8)[np.maximum(i - steps, 0)][here]
    return out


def tree(scene, name):
    """Uma árvore do morro, com a luz de trás na borda das folhas. De noite, o lado
    longe da lua fica na penumbra."""
    image = TREES[name]()
    across = (np.arange(TREE[0]) - TREE_FOOT[0]) / 90.0 * (1 if name in LEFT else -1)
    across = np.broadcast_to(across, image.shape[:2])
    if scene.is_moon:
        image = _dusk(image, np.clip(np.round(1.4 - 1.1 * across + 0.5 * fx.noise(*TREE, 9, 3)), 0, 2).astype(int))
    return fx.backlight(image, np.clip(0.35 + across, 0, 1), scene.rim, reach=6, strength=0.75)


# Logotipo: o nome escrito com uma pena larga, como nos livros da Idade Média, e talhado em ouro,
# com a patinha à direita.
NAME = "Sir Giorgino"


def _bowl(middle, tall):
    """A volta do o e do g."""
    return tuple((44 + 29 * math.cos(a), middle + tall * math.sin(a)) for a in np.linspace(0, 1.1 * math.tau, 16))


# A largura de cada letra e os traços da pena, pelos pontos em que ela passa. A letra baixa vai de
# 0 a 100, com o y para cima.
LETTERS = {
    " ": (33, ()),
    "S": (
        97,
        (((80, 110), (66, 127), (44, 131), (23, 116), (24, 92), (48, 73), (71, 53), (71, 28), (48, 11), (26, 13), (12, 31)),),
    ),
    "G": (
        117,
        (
            ((96, 108), (82, 125), (58, 131), (30, 110), (18, 72), (28, 34), (54, 11), (82, 16), (93, 34)),
            ((93, 14), (93, 56)),
            ((66, 59), (97, 60)),
        ),
    ),
    "i": (46, (((15, 86), (21, 82)), ((21, 82), (21, 14)), ((21, 14), (33, 14)), ((25, 119), (17, 129)))),
    "n": (
        92,
        (
            ((15, 86), (21, 82)),
            ((21, 82), (21, 12)),
            ((21, 58), (32, 78), (46, 86), (60, 82), (67, 66)),
            ((67, 70), (67, 14)),
            ((67, 14), (79, 14)),
        ),
    ),
    "r": (71, (((15, 86), (21, 82)), ((21, 82), (21, 12)), ((21, 58), (32, 78), (46, 86), (58, 78)))),
    "o": (91, (_bowl(49, 38),)),
    "g": (95, (_bowl(53, 34), ((68, 86), (73, 82)), ((73, 82), (73, 14), (62, -3), (41, -8), (18, 0)))),
}
# O fio da pena: a largura, a grossura e quanto ele se inclina, em graus.
NIB, SLANT = (29, 9), 38
# O tamanho do logotipo, a linha em que o nome se apoia, onde ele começa e quantos pixels tem cada
# medida das letras.
LOGO, BASE, LEFT, SCALE = (822, 153), 111, 46, 0.72
# Amostras por pixel, em cada direção, na hora de escrever.
FINE = 4
# A patinha: o tamanho, o vão entre ela e o nome e o alto dela. As almofadas, com o meio e o raio, e
# quanto pelo há em volta.
PAW, PAW_GAP, PAW_TOP = 0.84, 6, 37
PADS = ((13, 41, 8.0), (33, 21, 9.0), (59, 21, 9.0), (79, 41, 8.0), (46, 56, 13.5), (34, 66, 10.5), (58, 66, 10.5))
FUR = 8.5


def _pen(points):
    """O caminho da pena, em passos bem menores que o fio dela."""
    points = np.array(points, float)
    steps = int(np.hypot(*np.diff(points, axis=0).T).sum() * 4)
    return CubicSpline(range(len(points)), points)(np.linspace(0, len(points) - 1, steps))


def _name():
    """Quantos pixels cada ponto está para dentro das letras, e onde o nome acaba."""
    width, height = LOGO
    turn = math.radians(SLANT)
    along = np.array((math.cos(turn), math.sin(turn))) * NIB[0] / 2
    across = np.array((-math.sin(turn), math.cos(turn))) * NIB[1] / 2
    nib = np.array((along + across, along - across, -along - across, across - along))
    page = Image.new("L", (width * FINE, height * FINE))
    draw = ImageDraw.Draw(page)
    left = LEFT
    for char in NAME:
        wide, strokes = LETTERS[char]
        for stroke in strokes:
            for point in _pen(stroke):
                mark = ((nib + point) * (SCALE, -SCALE) + (left, BASE)) * FINE
                draw.polygon([tuple(corner) for corner in mark], fill=1)
        left += wide * SCALE
    ink = np.asarray(page) > 0
    away = ndimage.distance_transform_edt(ink) - ndimage.distance_transform_edt(~ink)
    return away.reshape(height, FINE, width, FINE).mean(axis=(1, 3)) / FINE, left


def _pads(x, y):
    return np.max([r - np.hypot(x - px, y - py) for px, py, r in PADS], axis=0)


def _carve(image, d, light):
    """Talha a letra em ouro: duas águas que se encontram no meio do traço, cada uma num tom só."""
    down, across = np.gradient(ndimage.gaussian_filter(d, 0.7))
    tone = np.clip(np.round(light + 1.5 * (across * 0.5 + down * 0.86)), 1, 5).astype(int)
    image[d > 0, :3] = np.array(palette.ramp("gold"), np.uint8)[ndimage.median_filter(tone, 3)][d > 0]


def _face(image, d, ramp, light):
    """Pinta uma parte da patinha, abaulada na borda."""
    lift = relief(np.clip(d / 6.0, 0, 1) * 5.0, 0.10)
    image[d > 0, :3] = _dither(light + lift * 3.2, palette.RAMPS[ramp], 0.75)[d > 0]


def logo():
    y, x = np.mgrid[0 : LOGO[1], 0 : LOGO[0]].astype(float)
    name, end = _name()
    px, py = (x - end - PAW_GAP) / PAW, (y - PAW_TOP) / PAW
    pads = _pads(px, py) * PAW
    paw = np.maximum(pads + FUR * PAW, (20 - np.hypot(px - 46, py - 42)) * PAW)
    # Um corpo grosso para baixo, sem furo no meio das letras, o contorno e as faces.
    edge = np.maximum(name, paw) + 3.6
    body = edge.copy()
    for step in range(1, 11):
        body[step:] = np.maximum(body[step:], edge[:-step])
    image = fx.blank(*LOGO)
    _put(image, ndimage.binary_fill_holes(body > -2.4), palette.INK)
    solid = ndimage.binary_fill_holes(body > 0)
    _put(image, solid, palette.RAMPS["purple"][1])
    _put(image, solid & (y > BASE + 1), palette.RAMPS["purple"][2])
    _put(image, edge > 0, palette.INK)
    _carve(image, name, 2.9 + 0.8 * (BASE - y) / 95)
    _face(image, paw, "bone", 4.6 - 1.2 * py / 90)
    _put(image, pads + 1.5 > 0, palette.RAMPS["pink"][1])
    _face(image, pads, "pink", 4.75 - 2.4 * py / 90)
    return image
