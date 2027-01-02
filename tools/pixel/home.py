"""A casa do Giorgino por dentro (world/home/), pintada inteira numa imagem só: o piso de tábuas,
o tapete de trança, as quatro paredes, vistas do meio da sala como numa caixa aberta, e tudo o que
fica atrás de quem anda. Em volta da casa é breu.

O que se põe na frente do personagem é folha à parte (sprites/home.py)."""

import numpy as np

from . import fx, palette, sdf
from .backdrop import receded
from .ground import T, Rng, fbm, noise, stipple
from .models import home as furniture
from .models import toys

WIDE, TALL = 20 * T, 10 * T
# O piso, em pixels: esquerda, alto, direita e pé (home_layout.gd, das casas 4 a 15 e 2 a 8).
LEFT, TOP, RIGHT, BOTTOM = 4 * T, 2 * T, 16 * T, 9 * T
# A altura que aparece de cada parede: a do fundo e as outras três.
BACK, SIDE = 86, 40
NAMES = list(palette.RAMPS)
FLOOR, PAPER, WOOD = "windmill_floor", "windmill_wall", "wood"
BOARD = 16
# Quanto do recuo dos enfeites leva um móvel daqui (backdrop.py).
CALM = 0.22
# O meio e o tamanho do tapete, e as tranças, de fora para dentro: a rampa e o tom.
RUG, RUG_SIZE = (480, 282), (150, 84)
BRAIDS = (("slate", 2), ("kennel_floor", 4), ("wine", 3), ("kennel_floor", 4), ("moss_wall", 3), ("kennel_floor", 4), ("slate", 3), ("kennel_floor", 4), ("wine", 3), ("kennel_floor", 4), ("moss_wall", 3), ("kennel_floor", 4))
BRAID = 7.6
# O meio da janela e o que ela mede, sem a cortina, e a claridade que ela deita no piso.
WINDOW, PANE = (356, 47), (25, 21)
SUN = ((338, 132), (398, 132), (430, 214), (364, 214))


class Canvas:
    """Cada ponto guarda uma rampa da paleta e um valor: a sombra desce o valor, e a cor continua
    a ser da paleta."""

    def __init__(self):
        self.ramp = np.full((TALL, WIDE), NAMES.index("nose"))
        self.value = np.zeros((TALL, WIDE))
        self.solid = np.zeros((TALL, WIDE), bool)

    def lay(self, mask, ramp, tone):
        """Tinge mask com uma rampa. tone é o índice nela, com a parte quebrada."""
        self.ramp[mask] = NAMES.index(ramp)
        self.value[mask] = (tone[mask] if isinstance(tone, np.ndarray) else tone) + 0.5
        self.solid |= mask

    def image(self):
        tops = np.array([len(palette.RAMPS[name]) - 1 for name in NAMES])
        table = np.zeros((len(NAMES), max(tops) + 1, 3), np.uint8)
        for i, name in enumerate(NAMES):
            table[i, : tops[i] + 1] = palette.ramp(name)
        index = np.clip(np.floor(self.value).astype(int), 0, tops[self.ramp])
        out = np.zeros((TALL, WIDE, 4), np.uint8)
        out[..., :3] = table[self.ramp, index]
        out[~self.solid, :3] = palette.rgb(palette.BLACK)
        out[..., 3] = 255
        return out


def _boards(shape, seed, high, long):
    """Tábuas deitadas, de comprimentos variados: o número de cada uma, o veio e a junta."""
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    rng = Rng(seed)
    number, joint = np.zeros(shape, int), np.zeros(shape, bool)
    for row in range(shape[0] // high + 1):
        ends, at = [], -rng.randint(0, long)
        while at < shape[1]:
            ends.append(at)
            at += rng.randint(int(long * 0.7), int(long * 1.35))
        lines = slice(row * high, min((row + 1) * high, shape[0]))
        index = np.searchsorted(ends, np.arange(shape[1]), side="right")
        number[lines] = row * 20 + index
        joint[lines] = np.isin(np.arange(shape[1]), ends)
    grain = noise(shape, (shape[0] // 2, max(2, shape[1] // 46)), seed + 3) * 0.6 + noise(shape, (shape[0], shape[1] // 20), seed + 5) * 0.4
    return number, y % high, joint, grain


def _floor(canvas):
    shape = (BOTTOM - TOP, RIGHT - LEFT)
    number, line, joint, grain = _boards(shape, 7, BOARD, 170)
    tones = Rng(12).rand(number.max() + 1)[number]
    value = 2.42 + (tones - 0.5) * 0.9 + (grain - 0.5) * 1.3
    value = np.where(line == 0, value + 0.55, value)
    value = np.where((line == BOARD - 1) | joint, 1.2, value)
    nails = np.roll(joint, 4, 1) & np.isin(line, (4, 11))
    value = np.where(nails, 0.8, value)
    # O pé das paredes, mais escuro, com a beira pontilhada.
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    near = np.minimum.reduce([y / 1.5, x, shape[1] - 1 - x, shape[0] - 1 - y])
    value = np.round(value * 2) / 2 - 1.0 * (np.clip(1.15 - near / 15, 0, 1) > stipple(shape))
    whole = np.zeros((TALL, WIDE))
    whole[TOP:BOTTOM, LEFT:RIGHT] = value
    mask = np.zeros((TALL, WIDE), bool)
    mask[TOP:BOTTOM, LEFT:RIGHT] = True
    canvas.lay(mask, FLOOR, whole - 0.5)


def _rug(canvas):
    """O tapete de trança, nas cores do pano da cama."""
    y, x = np.mgrid[0:TALL, 0:WIDE]
    dx, dy = (x - RUG[0]) / RUG_SIZE[0], (y - RUG[1]) / RUG_SIZE[1]
    r = np.sqrt(dx**2 + dy**2)
    inward = (1 - r) * np.sqrt(RUG_SIZE[0] * RUG_SIZE[1]) * 1.02
    band = np.floor(inward / BRAID).astype(int)
    across = inward / BRAID - band
    inside = r <= 1
    shadow = (np.sqrt(dx**2 + ((y - RUG[1] - 3) / RUG_SIZE[1]) ** 2) <= 1.012) & ~inside
    canvas.value[shadow] -= 1.2
    turns = np.maximum(6, np.round((1 - (band + 0.5) * BRAID / np.sqrt(RUG_SIZE[0] * RUG_SIZE[1])) * 150))
    strand = np.sin(np.arctan2(dy, dx) * turns / 2 + across * 2.6 * np.where(band % 2, 1, -1))
    for i in range(int(band[inside].max()) + 1):
        ramp, tone = BRAIDS[min(i, len(BRAIDS) - 1)]
        value = np.where(strand < -0.35, tone - 1.0, float(tone))
        canvas.lay(inside & (band == i), ramp, np.where(across < 0.15, tone - 2.0, value))


def _walls(canvas):
    """As quatro faces. up é a altura na parede, de 0 no pé a 1 no alto, e along, o comprimento."""
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(float)
    ups = np.stack([(TOP - y) / BACK, (y - BOTTOM + 1) / SIDE, (LEFT - x) / SIDE, (x - RIGHT + 1) / SIDE])
    side = ups.argmax(0)
    up = ups.max(0)
    second = np.sort(ups, 0)[-2]
    inside = (up > 0) & (up <= 1)
    along = np.where(side < 2, x, y)
    # As juntas das tábuas se abrem para o alto, como as quinas.
    plain = along
    along = np.where(side < 2, WIDE / 2 + (along - WIDE / 2) / (1 + up * np.where(side == 0, 0.085, 0.10)), TALL / 2 + (along - TALL / 2) / (1 + up * 0.16))
    light = np.array([0.0, -0.75, 0.15, -0.55])[side]
    grain = fbm((TALL, WIDE), (30, 60), 21, 3) - 0.5
    # O papel de parede, bege, com patinhas e ossos de um tom só.
    high = up * np.array([BACK, SIDE, SIDE, SIDE])[side]
    base = np.array([18, 15, 15, 15])[side]
    paper = np.array([4.0, 3.0, 4.0, 3.0])[side] - _pattern(plain, high - base)
    canvas.lay(inside, PAPER, paper)
    # O lambril de tábuas em pé, com a régua por cima e o rodapé.
    low = inside & (up < 0.36)
    board = np.floor(along / 12).astype(int)
    seam = np.mod(along, 12)
    value = 2.6 + light + (Rng(5).rand(200)[np.clip(board, 0, 199)] - 0.5) * 0.9 + grain * 0.2
    value = np.where(seam < 1, value - 1.3, np.where(seam < 2, value + 0.5, value))
    canvas.lay(low, WOOD, value)
    rail = inside & (up >= 0.33) & (up < 0.40)
    canvas.lay(rail, WOOD, 3.7 + light - (up < 0.35) * 1.6)
    foot = inside & (up < 0.10)
    canvas.lay(foot, WOOD, 1.9 + light - (up < 0.03) * 1.2 + (up > 0.085) * 0.9)
    canvas.value[inside & (up >= 0.40) & (up < 0.43)] -= 0.9
    # A viga do alto e as das quinas.
    beam = inside & (up > 0.885)
    canvas.lay(beam, WOOD, 1.9 + light * 0.6 + grain * 0.3 - (up > 0.975) * 1.4)
    canvas.value[inside & (up > 0.84) & (up <= 0.885)] -= 1.0
    edge = inside & (second > 0) & (up - second < 0.115)
    canvas.lay(edge, WOOD, 1.9 + light * 0.4 + grain * 0.3 - (up - second > 0.095) * 1.0)
    canvas.value[inside & (up < 0.012)] = 0


FIGURES = (
    ("..o.o..", ".oo.oo.", "o..o..o", "oo...oo", "..ooo..", ".ooooo.", ".oo.oo."),
    (".........", "oo.....oo", "ooooooooo", ".ooooooo.", "ooooooooo", "oo.....oo", "........."),
)


def _pattern(along, high):
    """1 onde o papel de parede tem uma patinha ou um osso, em fileiras desencontradas."""
    out = np.zeros(along.shape)
    row = np.floor(high / 14).astype(int)
    shifted = along + (row % 2) * 12
    column = np.floor(shifted / 24).astype(int)
    v, u = np.floor(high - row * 14).astype(int), np.floor(shifted - column * 24).astype(int)
    for kind, rows in enumerate(FIGURES):
        art = np.array([[c == "o" for c in line] for line in rows])[::-1]
        a, b = v - 5, u - 7
        here = ((row + column) % 2 == kind) & (a >= 0) & (a < art.shape[0]) & (b >= 0) & (b < art.shape[1])
        out[here] = art[a[here], b[here]]
    return out


def _window(canvas):
    """A janela, com as árvores da rua lá fora e a cortina cinza dos dois lados."""
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(float)
    dx, dy = x - WINDOW[0], y - WINDOW[1]
    frame = (np.abs(dx) <= PANE[0] + 4) & (np.abs(dy) <= PANE[1] + 4)
    canvas.lay(frame, "bone", np.where(dy < -PANE[1] - 2, 3.0, np.where(dx > PANE[0] + 2, 1.0, 2.0)))
    glass = (np.abs(dx) <= PANE[0]) & (np.abs(dy) <= PANE[1])
    canvas.lay(glass, "sky", 6.0 - (dy > 0))
    leaves = fbm((TALL, WIDE), (46, 92), 31, 3) + dy * 0.006 + np.abs(dx + 4) * 0.004
    crown = glass & (leaves > 0.50)
    canvas.lay(crown, "grass", 2.0 + np.floor((leaves - 0.50) * 16).clip(0, 3))
    trunk = glass & (np.abs(dx - 7 + dy * 0.15) < 1.6) & (dy > -6)
    canvas.lay(trunk, "brown", 1.0)
    bars = glass & ((np.abs(dx) < 1.5) | (np.abs(dy + 2) < 1.5))
    canvas.lay(bars, "bone", 2.0)
    canvas.value[glass & ~bars & (dy < -PANE[1] + 2)] -= 1
    sill = (np.abs(dx) <= PANE[0] + 8) & (dy > PANE[1] + 2) & (dy <= PANE[1] + 7)
    canvas.lay(sill, "bone", np.where(dy < PANE[1] + 4, 3.0, 1.0))
    # O varão e a cortina, em pregas que se abrem para baixo.
    rod = (np.abs(dx) <= PANE[0] + 21) & (np.abs(dy + PANE[1] + 6) <= 1.2)
    fall = (dy + PANE[1] + 5) / (2 * PANE[1] + 16)
    reach = PANE[0] + 19
    inner = PANE[0] - 1 + 5 * np.abs(np.sin(np.clip(fall, 0, 1) * 2.6))
    drape = (np.abs(dx) <= reach) & (np.abs(dx) >= inner) & (fall >= 0) & (fall <= 1)
    fold = np.sin((np.abs(dx) - inner) / (reach - inner + 0.01) * 11.0 + 0.6)
    canvas.lay(drape, "cement", 4.0 + np.where(fold > 0.35, 1.0, np.where(fold < -0.55, -1.0, 0.0)) - (fall > 0.95) - (np.sign(dx) > 0) * 0.5)
    edge = drape & ((np.abs(dx) >= reach - 0.5) | (np.abs(dx) < inner + 1))
    canvas.value[edge] = 1.5
    canvas.lay(rod, "wood", 1.0 + (dy + PANE[1] + 6 < -0.5) * 2.0)


# As fotos e o diploma da parede. Cada letra é uma rampa e um tom.
INKS = {
    "s": ("slate", 5), "h": ("sky", 6), "g": ("moss_wall", 4), "G": ("moss_wall", 3), "k": ("coat", 1), "K": ("coat", 3),
    "w": ("fur", 4), "v": ("fur", 3), "b": ("tan", 2), "p": ("pink", 2), "n": ("nose", 0), "e": ("tan", 4),
    "c": ("bone", 3), "C": ("bone", 2), "r": ("wine", 3), "R": ("wine", 4), "t": ("tan", 3), "m": ("slate", 3), "M": ("slate", 4),
}
# Ele entre dois amigos do sítio, a serra com o disco no ar e o diploma, com a patinha dele no lugar da assinatura.
FRIENDS = [
    "sssssssssssskssssssss",
    "sssssssskksskssssssss",
    "sssssssskkkkkssssssss",
    "skssskssskkwkkssbsssb",
    "skksskksskkwkkssbbsbb",
    "skkkkkkssskwwksssbbwb",
    "skekkeksssswnwsssbwwb",
    "sskkkksssspppsssswnws",
    "sskkkkggswwwwwggwwwws",
    "gkkkkkkggwwwwwggwwbwg",
    "gkkkkkkggwwwwwggwbbwg",
    "gkkGGkkggwwGwwggwwGwg",
    "GGGGGGGGGGGGGGGGGGGGG",
]
MOUNTAINS = [
    "hhhhhhhhhhhhhhhhhhhhhh",
    "hhhhhhhhhhhhhhhRRRhhhh",
    "hhhhhhhMhhhhhhRrrrRhhh",
    "hhhhhhMMMhhhhhhRRRhhhh",
    "hhhhhMMmMMhhhhhhhhhhhh",
    "hhhMMMmmmMMhhhhhhhhhhh",
    "hhMMmmmmmmMMhhhhMMhhhh",
    "hMMmmmmmmmmMMhMMMmMMhh",
    "MMmmmmmmmmmmMMMmmmmMMM",
    "gggggggggggggggggggggg",
    "gGGgggGggggggGggggGggg",
    "GGGGGGGGGGGGGGGGGGGGGG",
]
DIPLOMA = [
    "cccccccccccccccccc",
    "ccKKcKKKKcKKKcKKcc",
    "cccccccccccccccccc",
    "cCCCCCCCCCCCCCCCcc",
    "cCCCCCCCCCCCCcCCcc",
    "cccccccccccccccccc",
    "cccccKcccKcccccccc",
    "ccccKKcKcKKcccrrcc",
    "cccccccKccccccrrrc",
    "cccKKcKKKcKKccrrrc",
    "ccccKKKKKKKccccrcc",
    "cccccKKKKKcccccrrc",
    "ccccccKcKccccccrcc",
    "cccccccccccccccccc",
]


def _hang(image, rows, middle, bottom, frame):
    """Um quadro, de moldura de dois pixels da rampa frame, com o pé em bottom."""
    high, wide = len(rows) + 6, len(rows[0]) + 6
    tones = palette.ramp(frame)
    picture = np.zeros((high, wide, 4), np.uint8)
    picture[..., 3] = 255
    picture[..., :3] = palette.rgb(palette.INK)
    picture[1:-1, 1:-1, :3] = tones[3]
    picture[1, 1:-1, :3] = tones[4]
    picture[2:-2, 2:-2, :3] = tones[1]
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            ramp, tone = INKS[char]
            picture[y + 3, x + 3, :3] = palette.ramp(ramp)[tone]
    top, left = bottom - high, middle - wide // 2
    # A sombra do quadro na parede: o tom de baixo do papel, ou o da pedra da chaminé.
    for dy, dx in ((1, 1), (2, 2)):
        part = image[top + dy : bottom + dy, left + dx : left + wide + dx]
        for name in (PAPER, "clay"):
            ramp = palette.ramp(name)
            for tone in range(len(ramp) - 1, 0, -1):
                hit = (part[..., :3] == ramp[tone]).all(-1)
                part[hit, :3] = ramp[tone - 1] if dy == 1 else ramp[tone]
    image[top:bottom, left : left + wide] = picture


def _sunlight(canvas):
    """A claridade da janela no piso, com a sombra dos caixilhos."""
    y, x = np.mgrid[0:TALL, 0:WIDE].astype(float)
    (ax, ay), (bx, by), (cx, _cy), (ex, ey) = SUN
    v = (y - ay) / (ey - ay)
    left, right = ax + (ex - ax) * v, bx + (cx - bx) * v
    u = (x - left) / (right - left)
    lit = (v > 0) & (v < 1) & (u > 0) & (u < 1) & (np.abs(u - 0.5) > 0.035) & (np.abs(v - 0.46) > 0.04)
    rim = np.minimum.reduce([v * 14, (1 - v) * 9, u * 12, (1 - u) * 12])
    canvas.value[lit & (rim > stipple((TALL, WIDE)))] += 0.8


def _shade(canvas, center, size, by=1.1):
    """A sombra de um móvel no piso, com a beira pontilhada."""
    y, x = np.mgrid[0:TALL, 0:WIDE]
    r = (np.abs((x - center[0]) / size[0]) ** 3 + np.abs((y - center[1]) / size[1]) ** 3) ** (1 / 3)
    force = np.clip((1.12 - r) / 0.24, 0, 1)
    floor = (y >= TOP) & (y < BOTTOM) & (x >= LEFT) & (x < RIGHT)
    canvas.value[floor & (force > stipple((TALL, WIDE)))] -= by


def calmed(image, share=CALM):
    """Um móvel com parte da viveza a menos: nada aqui se usa."""
    return receded(image, PAPER, share)


def _put(image, model, at, size, foot, pitch=sdf.PITCH, yaw=0.0, calm=CALM):
    """Cola um móvel com o pé dele em at."""
    layer = calmed(sdf.render(model, size, foot, yaw=yaw, pitch=pitch), calm)
    top, left = at[1] - foot[1], at[0] - foot[0]
    part = image[top : top + size[1], left : left + size[0]]
    part[:] = fx.over(part, layer[: part.shape[0], : part.shape[1]])


def room():
    canvas = Canvas()
    _floor(canvas)
    _sunlight(canvas)
    _walls(canvas)
    _rug(canvas)
    _window(canvas)
    for center, size, much in SHADES:
        _shade(canvas, center, size, much)
    image = canvas.image()
    _hang(image, DIPLOMA, 555, 58, "wood")
    _hang(image, MOUNTAINS, 634, 47, "wood")
    # A chaminé some por trás da viga.
    high = TOP - BACK
    beam = image[: high + 11].copy()
    for model, at, size, foot, look in FURNITURE:
        _put(image, model(), at, size, foot, **look)
    image[: high + 11] = beam
    _hang(image, FRIENDS, 480, 52, "gold")
    return image


HIGH = {"pitch": np.radians(44)}
# As sombras no piso: o meio, o tamanho e quanto escurecem.
SHADES = (
    ((244, 142), (58, 56), 1.1), ((356, 116), (26, 12), 1.1), ((480, 112), (58, 14), 1.1), ((640, 114), (68, 14), 1.1),
    ((740, 118), (20, 10), 1.1), ((720, 256), (42, 18), 1.1), ((654, 278), (28, 14), 1.1), ((216, 282), (24, 12), 1.1),
    ((234, 322), (44, 16), 0.8), ((342, 256), (30, 9), 0.9), ((606, 340), (36, 10), 0.9), ((714, 394), (32, 10), 0.9),
)  # fmt: skip
# A célula e o pé dos brinquedos, e quanto da viveza eles perdem.
TOY, TOY_FOOT, TOY_CALM = (96, 84), (48, 66), 0.16
BED = (furniture.bed, (244, 90), (114, 168), (57, 54), HIGH)
SIDEBOARD = (furniture.sideboard, (640, 110), (126, 84), (63, 69), {"pitch": np.radians(33)})
# Do fundo para a frente: o móvel, onde fica o pé, a célula, o pé nela e a câmera.
FURNITURE = (
    (furniture.hearth, (480, 108), (108, 138), (54, 108), {}),
    SIDEBOARD,
    (furniture.stand, (356, 116), (60, 84), (30, 72), {}),
    (furniture.corner_plant, (740, 116), (60, 72), (30, 60), {}),
    BED,
    (furniture.armchair, (720, 252), (78, 78), (39, 66), {"yaw": -34, "pitch": np.radians(30)}),
    (furniture.ottoman, (654, 274), (54, 48), (27, 36), {"yaw": -34, "pitch": np.radians(30)}),
    (furniture.sack, (216, 280), (48, 60), (24, 48), {}),
    (furniture.bowls, (234, 320), (84, 42), (42, 26), {"pitch": np.radians(40)}),
    # Os brinquedos de chefe pelo chão, mais vivos que os móveis: o segredo é reparar neles.
    (toys.crab, (342, 252), TOY, TOY_FOOT, {"calm": TOY_CALM}),
    (toys.panther, (606, 336), TOY, TOY_FOOT, {"yaw": -65, "calm": TOY_CALM}),
    (toys.gorilla, (714, 390), TOY, TOY_FOOT, {"calm": TOY_CALM}),
)
