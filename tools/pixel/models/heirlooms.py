"""O que cada reino deixou encostado na parede: o aquário e o arranhador do castelo dos
gatos, o túmulo e o altar da pedra, a fonte e a coruja das ruínas, a forja do castelo
final. Peças grandes, como as de furniture.py. t, de 0 a 1, é o ponto do laço das que se
mexem, e as que têm um quadro ou um vidro recebem o desenho dele depois de prontas."""

import math

import numpy as np

from .. import palette, sdf
from ..sdf import Material, Model
from ..world import layout
from . import giorgino
from .critters import FLAMES, PINK
from .furnishings import PAW, SMALL_PAW, blaze, bricks
from .furniture import HOLLOW, aged, ivy, plinth, sitting_hound
from .props import BONE, DARK_IRON, DARK_WOOD, GOLD, IRON, RED, ROPE, STEEL, WAX, grain, rock

TAU = math.tau
VELVET = Material("purple", shift=-0.04)
# O lugar do vidro ou da tela de um quadro: uma cor que nenhuma peça usa, trocada depois.
GLASS = Material("magenta", glow=0.0)
BRIM = Material("magenta", glow=0.99)


def lit_candle(m, at, tall, t, seed=0.0, r=2.0):
    """Vela acesa de pé em at. seed desencontra as chamas."""
    x, y, z = at
    m.cylinder((x, y + tall / 2, z), r, tall / 2, WAX, round=0.5)
    m.ball((x + r * 0.7, y + tall * 0.72, z + r * 0.5), (0.9, 1.9, 0.9), WAX)
    flick = math.sin(TAU * (t + seed)) * 0.7
    high = 6.6 + 0.9 * math.sin(TAU * (2 * t + seed * 1.7))
    m.limb((x, y + tall + 1.2, z), (x + flick, y + tall + high, z), 1.9, 0.5, FLAMES[1])
    m.ball((x, y + tall + 1.7, z + 1.5), (1.0, 1.6, 0.9), FLAMES[2])


def _grass(m, at, high=9.0, reach=6.0):
    """Moita de capim em leque ao pé da peça, como a do chão (props.grass_tuft), mas menor."""
    x, y, z = at
    for row, (count, wide, tall, tone) in enumerate(((4, 0.8, 1.0, -0.06), (5, 1.0, 0.66, 0.10))):
        for i in range(count):
            u = i / (count - 1) * 2 - 1
            up = high * tall * (1 - 0.42 * u * u) * (1.0 if (i + row) % 2 else 0.8)
            root = (x + u * reach * wide * 0.35, y, z + row * 2.0)
            m.limb(root, (x + u * reach * wide, y + up, z + row * 2.0 + 1.0), 1.6, 0.5, Material("green", shift=tone))


# -------------------------------------------------------------- castelo


def _sisal(local, _model, _part):
    """Corda enrolada na coluna, com os fiapos que as unhas soltaram."""
    x, y, z = local.T
    around = np.arctan2(x, z)
    seam = (y + around * 0.5 + 200.0) % 3.3 < 1.0
    frayed = np.sin(around * 4.0 + y * 1.1) * np.sin(y * 0.37 + 1.0) > 0.70
    return {}, (np.where(seam, -0.24, 0.0) + np.where(frayed, 0.16, 0.0)).astype(np.float32)


def scratching_post(t=0.0):
    """Arranhador real: as colunas de corda, a almofada do meio, a cama de veludo com
    orelhas no alto e o ratinho de pano que balança."""
    m = Model()
    rope = Material("tan", shift=0.02, paint=_sisal)
    m.box((0, 2.4, 0), (21.0, 2.4, 11.0), grain("wood", -0.12, axis=0), round=0.8)
    m.box((0, 5.2, 0), (21.6, 0.9, 11.4), GOLD, round=0.4)
    m.box((0, 6.8, 0), (19.0, 1.4, 9.6), VELVET, round=1.2)
    m.cylinder((-5.0, 31.0, -2), 5.2, 24.0, rope)
    m.cylinder((11.4, 19.0, 1), 4.6, 12.0, rope)
    for x, y, z, r in ((-5.0, 9.0, -2, 6.2), (11.4, 8.8, 1, 5.6), (11.4, 30.4, 1, 5.4)):
        m.ring((x, y, z), r - 1.0, 1.2, GOLD)
    m.cylinder((11.4, 32.6, 1), 10.0, 1.2, GOLD, round=0.6)
    m.ball((11.4, 35.4, 1), (10.0, 3.0, 9.0), RED)
    # A cama: o encosto tem a forma da cabeça de um gato.
    m.cylinder((-5.0, 55.4, -2), 12.4, 1.4, GOLD, round=0.6)
    m.ball((-5.0, 60.4, -8.4), (11.4, 8.0, 2.6), RED)
    for side in (-1, 1):
        m.limb((-5.0 + side * 7.4, 62.4, -8.4), (-5.0 + side * 10.4, 70.6, -8.8), 4.0, 0.8, RED, blend=1)
        m.limb((-5.0 + side * 7.6, 63.0, -6.0), (-5.0 + side * 9.6, 68.4, -7.0), 1.8, 0.5, GOLD)
    m.cylinder((-5.0, 58.4, -2), 11.6, 2.0, VELVET, round=1.8)
    m.ball((-5.0, 60.0, -1), (9.4, 2.2, 8.0), Material("purple", shift=0.12))
    # O ratinho pendurado.
    swing = math.sin(TAU * t) * 0.26
    root = np.array([-16.6, 54.0, 3.0])
    way = np.array([math.sin(swing), -math.cos(swing), 0.0])
    mouse = root + way * 17.0
    felt = Material("iron", shift=0.22)
    m.limb(root, mouse, 0.6, 0.6, Material("bone", shift=0.05))
    m.ball(mouse + way * 3.4, (2.9, 4.2, 2.7), felt)
    for side in (-1, 1):
        m.ball(mouse + way * 5.2 + np.array([side * 2.4, 1.2, 0.8]), (1.6, 1.6, 0.8), PINK)
    m.ball(mouse + way * 7.6 + np.array([0, 0, 0.8]), 0.9, HOLLOW)
    return m


def _linen(local, _model, _part):
    """Toalha branca com as dobras do pano."""
    x, y = local[:, 0], local[:, 1]
    fold = np.sin(x * 0.82 + np.sin(y * 0.16) * 0.8)
    return {}, np.where(fold < -0.62, -0.20, np.where(fold > 0.75, 0.05, 0.0)).astype(np.float32)


def laid_table(t=0.0):
    """Mesa posta para um só: o peixe na travessa de prata, as frutas e o castiçal aceso."""
    m = Model()
    cloth = Material("bone", shift=0.02, contrast=0.7, paint=_linen)
    for side in (-1, 1):
        m.ball((side * 23.0, 1.8, 7.0), (2.8, 2.0, 2.8), GOLD)
    m.box((0, 14.6, 0), (26.4, 12.0, 11.0), cloth, round=2.6)
    m.box((0, 4.0, 0), (27.0, 1.2, 11.8), GOLD, round=0.6)
    m.box((0, 26.8, 0), (28.0, 1.5, 12.6), Material("bone", shift=0.06, contrast=0.7), round=1.3)
    # O caminho de mesa, com a franja.
    m.box((0, 28.2, 0), (8.6, 0.5, 13.0), RED, round=0.3)
    m.box((0, 19.6, 12.6), (8.6, 8.4, 0.7), Material("red", shift=-0.04), round=0.4)
    for i in range(6):
        m.limb((-7.4 + 2.96 * i, 11.0, 12.8), (-7.4 + 2.96 * i, 8.0, 12.8), 1.1, 0.8, GOLD)
    m.stamp((0, 20.0, 13.4), ["..g.g..", "g.g.g.g", "g.....g", "..ggg..", ".ggggg.", ".gg.gg."], {"g": palette.RAMPS["gold"][3]}, depth=7)
    # O castiçal de três braços.
    m.cylinder((0, 30.2, -4), 5.0, 1.4, GOLD, top=2.4, round=0.4)
    m.limb((0, 31.0, -4), (0, 46.0, -4), 1.5, 1.4, GOLD)
    m.ball((0, 37.6, -4), 2.3, GOLD)
    for side in (-1, 1):
        m.limb((0, 38.0, -4), (side * 6.6, 38.6, -4), 1.3, 1.3, GOLD, blend=1)
        m.limb((side * 6.6, 38.6, -4), (side * 9.6, 44.0, -4), 1.3, 1.3, GOLD, blend=1)
    for x, y, seed in ((-9.6, 44.6, 0.0), (0, 47.0, 0.37), (9.6, 44.6, 0.71)):
        m.cylinder((x, y, -4), 2.4, 1.0, GOLD, top=3.4, round=0.4)
        lit_candle(m, (x, y + 0.8, -4), 8.0, t, seed)
    # O peixe na travessa.
    m.ball((-17.8, 29.4, 3.4), (10.2, 1.7, 8.6), Material("steel", gloss=0.7, shift=-0.12))
    trout = Material("orange", gloss=0.5, shift=-0.08)
    with m.push((-18.4, 32.6, 3.6), (0, 0, 4)):
        m.ball((0, 0, 0), (6.6, 3.4, 3.6), trout)
        m.limb((0.6, 2.0, 0), (2.4, 5.4, -0.6), 1.6, 0.6, trout, blend=1)
        for rise in (-1, 1):
            m.limb((5.4, 0, 0), (9.4, rise * 3.6, 0), 1.6, 0.9, trout, blend=1)
        m.ball((-3.8, 1.0, 3.0), 0.9, HOLLOW)
    m.ball((-14.4, 31.0, 9.4), (2.4, 1.0, 1.7), Material("gold", shift=0.24))
    m.ball((-21.6, 31.0, 9.8), (2.4, 1.0, 1.7), Material("green", shift=0.14))
    # As frutas na taça larga e o cálice.
    m.cylinder((18.6, 31.6, -1), 2.4, 3.0, GOLD, top=7.4, round=0.5)
    for x, y, z, r, ramp, shift in (
        (14.6, 36.0, 0.6, 3.4, "red", 0.06), (21.6, 36.2, 0.0, 3.5, "green", 0.14), (18.0, 38.0, -2.6, 3.4, "orange", 0.06),
        (18.0, 35.6, 4.0, 2.4, "purple", 0.10), (20.6, 34.4, 5.0, 2.2, "purple", 0.02), (16.0, 34.2, 5.2, 2.2, "purple", 0.02),
    ):
        m.ball((x, y, z), r, Material(ramp, gloss=0.6, shift=shift))
    m.cylinder((9.6, 29.6, 7.4), 2.2, 0.8, GOLD, round=0.3)
    m.limb((9.6, 30.0, 7.4), (9.6, 33.0, 7.4), 0.8, 0.8, GOLD)
    m.cylinder((9.6, 35.4, 7.4), 1.7, 2.4, GOLD, top=2.9, round=0.4)
    return m


def aquarium(_t=0.0):
    """Aquário de moldura dourada num móvel de madeira escura. A água e os peixes entram
    depois, no lugar do vidro (swim)."""
    m = Model()
    case, panel = grain("wood", -0.14), grain("wood", -0.02, axis=0)
    for side in (-1, 1):
        m.ball((side * 31.0, 2.0, 6.4), (3.6, 2.4, 3.6), GOLD)
    m.box((0, 11.4, 0), (33.6, 8.6, 9.4), case, round=0.8)
    m.box((0, 3.6, 0), (35.0, 1.2, 10.4), GOLD, round=0.5)
    for side in (-1, 1):
        m.box((side * 22.0, 11.8, 9.4), (9.4, 5.4, 0.9), panel, round=0.5)
        m.ball((side * 13.8, 11.8, 10.6), 1.2, GOLD)
    # A concha no meio do móvel.
    for i in range(5):
        a = math.radians(-60 + 30 * i)
        m.limb((0, 7.6, 10.0), (math.sin(a) * 7.4, 8.0 + math.cos(a) * 8.4, 10.0), 1.0, 2.0, GOLD)
    m.box((0, 21.6, 0), (36.4, 1.9, 11.8), GOLD, round=0.8)
    m.box((0, 40.0, 0), (33.4, 17.0, 10.2), GLASS)
    m.box((0, 57.4, -0.4), (32.0, 0.8, 9.4), BRIM)
    for side in (-1, 1):
        m.limb((side * 34.0, 23.0, 10.4), (side * 34.0, 58.4, 10.4), 1.4, 1.4, GOLD)
        m.box((side * 34.4, 58.6, 0), (1.5, 1.5, 11.6), GOLD, round=0.6)
        m.ball((side * 34.4, 61.4, 10.6), 2.2, GOLD)
    m.box((0, 58.6, 10.8), (35.4, 1.5, 1.3), GOLD, round=0.6)
    m.box((0, 58.6, -10.8), (35.4, 1.5, 1.3), Material("gold", shift=-0.2), round=0.6)
    return m


def _marked(image, *tones):
    """Os pontos que ainda têm a cor do vidro, nesses tons da rampa dele, e a caixa que os
    contém: de cima a baixo e da esquerda à direita."""
    ramp = np.array(palette.ramp(GLASS.ramp))
    place = (image[..., None, :3] == ramp[list(tones)]).all(-1).any(-1) & (image[..., 3] > 0)
    rows, columns = np.nonzero(place)
    return place, rows.min(), rows.max() + 1, columns.min(), columns.max() + 1


KOI = {
    # Cada peixe olha para a direita, com a cauda aberta e com a cauda fechada.
    "big": (
        ["......dd......", "oo...oooo.....", "ooo.oooooooo..", ".oooolllooooo.", "..oollllllokoo", ".oooolllloooo.", "ooo.oolllooo..", "oo....do......"],
        ["......dd......", ".o...oooo.....", ".oo.oooooooo..", "..ooolllooooo.", "..oollllllokoo", "..ooolllloooo.", ".oo.oolllooo..", ".o....do......"],
    ),
    "small": (
        ["o..oo...", "oooollo.", ".oollkoo", "oooollo.", "o..oo..."],
        ["...oo...", ".ooollo.", ".oollkoo", ".ooollo.", "...oo..."],
    ),
}
TURNING = {"big": ["..oo..", ".oooo.", ".okko.", ".olloo", ".oooo.", "..do.."], "small": [".oo.", "okko", "oool", ".oo."]}


def swim(image, t):
    """A água, as plantas, os peixes e as bolhas do aquário, no lugar do vidro."""
    place, top, bottom, left, right = _marked(image, 0)
    h, w = bottom - top, right - left
    y, x = np.mgrid[0:h, 0:w]
    water, sand, green = (np.array(palette.ramp(name), np.uint8) for name in ("water", "tan", "green"))
    turn = TAU * t
    # A luz desce em faixas que ondulam.
    depth = y + np.sin(x * 0.21 + turn) * 1.3 + np.sin(x * 0.47 - turn) * 0.8
    tone = np.where(depth < 2.4, 5, np.where(depth < 8.5, 4, np.where(depth < 19.0, 3, 2)))
    beam = np.sin((x + y * 0.55) * 0.23 + np.sin(turn) * 0.5) > 0.80
    tone = np.where(beam & (depth > 2.4) & (depth < 21.0), tone + 1, tone)
    scene = water[tone]

    def dot(row, column, color):
        if 0 <= row < h and 0 <= column < w:
            scene[row, column] = color

    def weed(root, tall, shift, phase):
        for i in range(tall):
            sway = math.sin(turn + phase - i * 0.32) * 1.9 * i / tall
            column = int(round(root + sway))
            dot(h - 4 - i, column, green[3 + shift])
            dot(h - 4 - i, column + 1, green[2 + shift])
            if i % 3 == 1 and i < tall - 1:
                dot(h - 5 - i, column - 1 if i % 2 else column + 2, green[4 + shift])

    # O castelinho no fundo, menor que o peixe.
    towers = ["n.n.n", "nnnnn", ".nmn.", ".nmn.", "nnnnnn.n.n", "nnmnnnnnnn", "nmmmnnnnmn", "nmmmnnnnmn", "nmmmnnnnnn"]
    pinks = np.array(palette.ramp("purple"), np.uint8)
    for j, row in enumerate(towers):
        for i, letter in enumerate(row):
            if letter != ".":
                dot(h - 3 - len(towers) + j, int(w * 0.60) + i, pinks[3 if letter == "n" and i % 5 else 4 if letter == "n" else 0])
    for root, tall, shift, phase in ((3, 17, 0, 0.0), (7, 11, 1, 1.1), (int(w * 0.44), 9, 0, 2.0), (w - 8, 15, 0, 0.7), (w - 5, 10, 1, 2.6)):
        weed(root, tall, shift, phase)
    # O areão ondulado.
    floor = h - 4 + np.round(np.sin(np.arange(w) * 0.33) * 0.9).astype(int)
    bed = y >= floor
    scene[bed] = sand[3]
    scene[y == floor] = sand[4]
    scene[bed & ((x * 7 + y * 11) % 13 == 0)] = sand[2]
    # As bolhas sobem da areia em duas filas.
    for root, count, phase in ((int(w * 0.30), 3, 0.0), (int(w * 0.86), 2, 0.4)):
        for i in range(count):
            rise = (t + i / count + phase) % 1.0
            dot(int(h - 6 - rise * (h - 9)), int(round(root + math.sin(rise * 9.0 + phase) * 1.4)), water[6])
    # Os peixes vão e voltam, e de frente são mais estreitos.
    for kind, ramp, middle, reach, row, laps, phase in (
        ("small", "gold", 0.62, 0.24, 0.24, 1, 0.55), ("big", "orange", 0.42, 0.27, 0.40, 1, 0.0), ("small", "red", 0.40, 0.26, 0.66, 1, 0.30),
    ):
        colors = palette.ramp(ramp)
        skin = {"o": colors[3], "l": colors[4], "d": colors[2], "k": palette.rgb(palette.INK)}
        a = TAU * (laps * t + phase)
        way, at = math.cos(a), middle + reach * math.sin(a)
        rows = TURNING[kind] if abs(way) < 0.20 else KOI[kind][int(t * 16 + phase * 7) % 2]
        across, down = len(rows[0]), len(rows)
        corner = int(round(w * at - across / 2)), int(round(h * row + math.sin(a * 2) * 1.2 - down / 2))
        for j, line in enumerate(rows):
            for i, letter in enumerate(line if way > 0 else line[::-1]):
                if letter != ".":
                    dot(corner[1] + j, corner[0] + i, skin[letter])
    # O reflexo no vidro.
    for start, wide in ((9, 3), (15, 1)):
        shine = (x + y >= start) & (x + y < start + wide) & (y < h - 6)
        scene[shine] = water[np.clip(tone + 1, 0, 6)][shine]
    image = image.copy()
    image[place, :3] = scene[tuple(np.nonzero(place) - np.array([[top], [left]]))]
    # A flor da água, vista pelo alto aberto, com a sombra da moldura na beira.
    lid = _marked(image, 5)[0]
    y, x = np.mgrid[0 : image.shape[0], 0 : image.shape[1]]
    glint = np.sin(x * 0.42 + y * 1.3 + turn) + np.sin(x * 0.19 - turn) > 0.75
    image[lid, :3] = np.where(glint[lid, None], water[6], water[4])
    image[_marked(image, 1, 2, 3, 4)[0], :3] = water[3]
    return image


def _forelock(local, _model, _part):
    """As três riscas da testa e as duas de cada bochecha."""
    x, y, _z = local.T
    mark = (np.abs(np.abs(x) % 5.2 - 2.6) < 0.8) & (np.abs(x) < 8.6) & (y > 3.8)
    cheek = (np.abs((y + 20.0) % 4.4 - 2.2) < 0.8) & (np.abs(x) > 10.0) & (y < 1.0)
    return {}, np.where(mark | cheek, -0.26, 0.0).astype(np.float32)


HAUGHTY = {-1: ["kkkkk.", ".gkgkk", "..gg.."], 1: [".kkkkk", "kkgkg.", "..gg.."]}


def _sitter(m):
    """O rei dos gatos posando: a cabeça de olhos meio fechados sobre a gola de arminho."""
    face = Material("fur", shift=-0.06, paint=_forelock)
    plain = Material("fur", shift=-0.06)
    m.ball((0, -19.0, -4.0), (18.0, 13.0, 8.0), Material("red", shift=-0.10))
    ermine = Material("bone", shift=0.08)
    for i in range(9):
        a = math.pi * (i / 8 - 0.5) * 1.05
        m.ball((math.sin(a) * 13.0, -9.6 - math.cos(a) * 4.4, 3.0), (3.6, 3.4, 3.2), ermine)
    for i in range(1, 8, 2):
        a = math.pi * (i / 8 - 0.5) * 1.05
        m.stamp((math.sin(a) * 13.4, -10.6 - math.cos(a) * 4.8, 6.2), ["k", "k"], {"k": palette.INK}, depth=8)
    m.ball((0, 0, 0), (14.0, 11.6, 11.0), face)
    for side in (-1, 1):
        m.ball((side * 3.8, -4.4, 9.0), (4.6, 3.5, 3.2), Material("fur", shift=0.10))
        with m.push((side * 9.0, 8.0, -0.6), (0, 0, side * -14)):
            m.cylinder((0, 3.8, 0), 5.4, 5.8, plain, top=0.8, round=0.7, blend=2)
            m.cylinder((0, 3.2, 1.8), 3.2, 4.2, PINK, top=0.5, round=0.4)
        m.stamp((side * 6.0, 0.8, 9.8), HAUGHTY[side], {"k": palette.INK, "g": palette.RAMPS["gold"][3]}, (side * 0.3, 0, 1), depth=7)
    m.ball((0, -2.0, 11.8), (1.9, 1.4, 1.1), PINK)
    m.stamp((0, -5.0, 12.0), ["..k..", ".k.k."], {"k": palette.RAMPS["fur"][0]}, depth=7)


def royal_portrait(t=0.0):
    """Aparador de mármore com o retrato do rei dos gatos em cima e velas dos dois lados. A
    tela entra depois (painted)."""
    m = Model()
    case, panel = grain("wood", -0.16), grain("wood", -0.04, axis=0)
    marble = Material("castle_wall", shift=0.34)
    for side in (-1, 1):
        m.ball((side * 32.0, 2.0, 5.4), (3.2, 2.4, 3.2), GOLD)
    m.box((0, 10.8, 0), (34.0, 8.4, 8.4), case, round=0.8)
    m.box((0, 3.4, 0), (35.0, 1.1, 9.4), GOLD, round=0.5)
    for x in (-22.6, 0.0, 22.6):
        m.box((x, 11.4, 8.6), (9.4, 5.0, 0.8), panel, round=0.5)
        m.box((x, 11.4, 9.4), (6.4, 2.4, 0.5), Material("wine", shift=0.0), round=0.4)
        m.ball((x, 11.4, 10.2), 1.3, GOLD)
    m.box((0, 20.6, 0.4), (37.0, 1.7, 10.6), marble, round=0.8)
    # A moldura, com a coroa no alto e os cantos torneados.
    m.box((0, 46.4, -6.4), (18.6, 21.4, 1.2), GLASS)
    for side in (-1, 1):
        m.box((side * 18.6, 46.4, -5), (2.7, 22.6, 2.4), GOLD, round=1.0)
        m.box((side * 15.6, 46.4, -4.4), (0.8, 20.0, 1.4), Material("gold", shift=-0.26), round=0.3)
        for y in (24.6, 68.0):
            m.ball((side * 18.6, y, -3.8), 3.5, GOLD)
    for y in (24.6, 68.0):
        m.box((0, y, -5), (18.6, 2.5, 2.4), GOLD, round=1.0)
    for x, tall in ((-4.6, 2.6), (0, 4.4), (4.6, 2.6)):
        m.limb((x, 69.0, -4), (x, 69.4 + tall * 0.5, -4), 2.2, 1.0, GOLD)
    for side in (-1, 1):
        for x, tall, seed in ((31.4, 13.0, 0.0), (25.4, 9.0, 0.45)):
            z = 0.0 if x > 28 else 5.0
            m.cylinder((side * x, 23.4, z), 3.3, 1.2, GOLD, top=2.2, round=0.4)
            lit_candle(m, (side * x, 24.4, z), tall, t, seed + side * 0.13, 1.9)
    return m


def painted(image, _t=0.0):
    """O retrato do rei dos gatos na moldura do aparador, com o fundo de óleo escuro."""
    place, top, bottom, left, right = _marked(image, 0, 1, 2)
    h, w = bottom - top, right - left
    y, x = np.mgrid[0:h, 0:w]
    oils = np.array(palette.ramp("teal"), np.uint8)
    halo = np.hypot((x - w * 0.42) / w, (y - h * 0.36) / h) + np.sin(x * 0.9 + y * 0.5) * 0.02
    canvas = oils[np.where(halo < 0.30, 1, 0)]
    m = Model()
    m.push(scale=0.92)
    _sitter(m)
    m.cylinder((0, 11.4, 1.0), 6.8, 1.8, GOLD, round=0.5)
    m.ball((0, 14.6, -0.6), (5.8, 4.0, 5.0), Material("red", shift=-0.06))
    for i in range(5):
        a = math.pi * (i / 4 - 0.5)
        m.limb((math.sin(a) * 6.4, 12.4, 1.0 + math.cos(a) * 6.0), (math.sin(a) * 8.0, 19.0 - abs(i - 2) * 0.9, 1.0 + math.cos(a) * 6.6), 1.7, 0.9, GOLD)
    king = sdf.render(m, (w, h), (w / 2, h * 0.57), pitch=0.10)
    canvas = np.where(king[..., 3:] > 0, king[..., :3], canvas)
    # A sombra da moldura na tela.
    image = image.copy()
    image[place, :3] = canvas[tuple(np.nonzero(place) - np.array([[top], [left]]))]
    return image


def duchess():
    """Retrato oval de uma duquesa gata, de chapéu de pluma e colar de pérolas."""
    m = Model()
    m.ball((0, 20.0, -2.6), (13.4, 17.6, 1.4), Material("teal", shift=-0.30, contrast=0.4))
    with m.push((0, 20.4, -1.6), scale=0.60):
        fur = Material("fur", shift=-0.02)
        m.ball((0, -20.0, -3.0), (17.0, 13.0, 6.0), Material("magenta", shift=-0.22))
        m.ball((0, 0, 0), (13.0, 10.8, 9.0), fur)
        for side in (-1, 1):
            m.ball((side * 3.6, -4.4, 7.4), (4.4, 3.4, 3.0), Material("fur", shift=0.14))
            m.limb((side * 8.6, 6.0, 0), (side * 12.0, 17.0, 0), 4.6, 1.0, fur, blend=1)
            eye = ["kk", "gk"] if side < 0 else ["kk", "kg"]
            m.stamp((side * 5.4, 1.6, 7.6), eye, {"k": palette.INK, "g": palette.RAMPS["teal"][3]}, (side * 0.2, 0, 1), depth=7)
        m.ball((0, -1.8, 10.0), (1.9, 1.5, 1.0), PINK)
        m.ball((-1.0, 11.0, 1.0), (15.0, 3.0, 8.0), Material("purple", shift=-0.02), rot=(0, 0, 10))
        m.ball((-0.6, 14.6, 0), (8.4, 5.4, 6.0), Material("purple", shift=0.06), rot=(0, 0, 10))
        m.limb((5.0, 14.0, 5.0), (13.0, 21.0, 4.0), 2.6, 2.4, Material("bone", shift=0.10), blend=1)
        m.limb((13.0, 21.0, 4.0), (19.0, 15.0, 4.0), 2.4, 1.0, Material("bone", shift=0.10), blend=1)
        for i in range(7):
            a = math.pi * (i / 6 - 0.5) * 0.9
            m.ball((math.sin(a) * 11.0, -10.6 - math.cos(a) * 4.4, 5.0), 2.1, Material("bone", gloss=0.8, shift=0.16))
    for i in range(28):
        a, b = TAU * i / 28, TAU * (i + 1) / 28
        m.limb((math.cos(a) * 13.0, 20.0 + math.sin(a) * 17.2, 0), (math.cos(b) * 13.0, 20.0 + math.sin(b) * 17.2, 0), 2.4, 2.4, GOLD)
    for x, y, r in ((0, 38.0, 2.8), (-3.4, 37.0, 2.0), (3.4, 37.0, 2.0), (0, 2.2, 2.6)):
        m.ball((x, y, 1.6), r, GOLD)
    return m


def _woven(ramp, half_width, shift, trim="gold"):
    """Tapeçaria: o pano com dobras e a barra tecida em dentes."""

    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        folds = np.sin(x * 0.66 + 0.6) * 0.12
        inner = half_width - 4.2
        teeth = (np.abs(x) > inner) & (np.abs(x) < inner + 2.6 - 1.7 * np.abs((y + 100.0) % 5.0 - 2.5) / 2.5 * 1.4)
        line = np.abs(np.abs(x) - half_width + 0.9) < 0.9
        thread = teeth | line
        return {trim: thread}, (folds + np.where(thread, 0.22, 0.0)).astype(np.float32)

    return Material(ramp, paint=paint, contrast=0.7, shift=shift)


FISH = ["..ggg....g", ".ggggg..gg", "gg.ggggggg", ".ggggg..gg", "..ggg....g"]


def fish_tapestry():
    """Tapeçaria azul com os três peixes do brasão dos gatos."""
    m = Model()
    m.limb((-14.4, 45, 2), (14.4, 45, 2), 1.7, 1.7, GOLD)
    for side in (-1, 1):
        m.ball((side * 15.4, 45, 2), 2.4, GOLD)
    cloth = _woven("blue", 12.6, -0.26)
    m.box((0, 26.0, 1), (12.6, 18.2, 0.9), cloth, round=0.4)
    for i, x in enumerate((-8.4, 0.0, 8.4)):
        for step in range(5):
            m.box((x, 7.4 - step, 1), (4.2 - step * 0.8, 0.7, 0.9), cloth)
        m.ball((x, 2.0, 1.6), 1.6, GOLD)
    for i, y in enumerate((36.0, 26.4, 16.8)):
        m.stamp((0, y, 2.0), FISH, {"g": palette.RAMPS["gold"][3 + (i == 0)]}, depth=6, flip=i % 2 == 1)
    return m


# --------------------------------------------------------------- pedra


def well(t=0.0):
    """Poço de pedra com telhado de tábuas. O balde balança na corda e pinga."""
    m = Model()
    curb = aged("stone_wall", 0.14, "green", 0.0, 1.2)
    m.cylinder((0, 8.2, 0), 20.4, 8.2, bricks("stone_wall", 0.08, 26.0, 5.6, curved=True), round=0.8)
    m.cylinder((0, 1.4, 0), 21.6, 1.6, aged("stone_wall", 0.02, "green", 4.0, 1.2), round=0.6)
    m.cylinder((0, 17.4, 0), 22.0, 1.8, curb, round=0.8)
    m.cylinder((0, 18.9, 0), 17.2, 0.5, HOLLOW)
    m.ball((3.0, 18.9, 3.0), (9.0, 0.8, 5.4), Material("blue", shift=-0.24, contrast=0.4))
    post = grain("wood", -0.10)
    for side in (-1, 1):
        m.box((side * 19.4, 35.0, -1), (2.2, 18.0, 2.6), post, round=0.6)
        m.limb((side * 19.0, 44.0, 0), (side * 12.0, 52.0, 0), 1.6, 1.6, post)
    # O sarilho, com a corda enrolada e a manivela.
    m.limb((-20.0, 43.0, 0), (22.0, 43.0, 0), 1.7, 1.7, grain("wood", 0.04, axis=0))
    coil = Material("tan", shift=-0.02, paint=lambda p, _m, _i: ({}, np.where(p[:, 1] % 2.4 < 0.8, -0.2, 0.0).astype(np.float32)))
    m.cylinder((0, 43.0, 0), 3.6, 5.4, coil, rot=(0, 0, 90), round=0.6)
    m.limb((23.0, 43.0, 0), (23.0, 36.0, 3), 1.2, 1.2, IRON)
    m.limb((23.0, 36.0, 3), (26.0, 36.0, 3), 1.5, 1.5, grain("wood", 0.12, axis=0))

    def boards(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        row = np.floor((z + 60.0) / 5.6)
        seam = ((z + 60.0) % 5.6 < 1.3) | ((x + row * 4.7 + 90.0) % 9.4 < 1.0)
        tone = np.sin(np.floor((x + row * 4.7 + 90.0) / 9.4) * 2.1 + row * 1.7) * 0.06
        return {}, np.where(seam, -0.22, tone).astype(np.float32)

    m.box((0, 58.4, 5.0), (27.0, 1.5, 11.0), Material("wood", shift=-0.20, paint=boards), rot=(38, 0, 0), round=0.6)
    m.box((0, 58.4, -9.0), (27.0, 1.5, 11.0), DARK_WOOD, rot=(-38, 0, 0), round=0.6)
    m.limb((-27.4, 65.4, -2), (27.4, 65.4, -2), 2.1, 2.1, grain("wood", -0.10, axis=0))
    # O balde.
    swing = math.sin(TAU * t) * 0.09
    way = np.array([math.sin(swing), -math.cos(swing), 0.0])
    root = np.array([0, 40.0, 3.6])
    knot = root + way * 3.4
    m.limb(root, knot, 0.8, 0.8, ROPE)
    with m.push(tuple(root + way * 12.6), (0, 0, math.degrees(swing))):
        for side in (-1, 1):
            m.limb((0, 9.2, 0), (side * 5.2, 3.6, 0), 0.8, 0.8, IRON)
        m.cylinder((0, 0, 0), 4.6, 4.4, grain("wood", 0.08), top=5.8, round=0.6)
        m.cylinder((0, 4.4, 0), 4.6, 0.4, Material("blue", shift=0.10, gloss=0.6))
        for y, r in ((-2.4, 5.0), (2.6, 5.7)):
            m.ring((0, y, 0), r, 0.8, IRON)
    fall = (t * 2) % 1.0
    if fall < 0.7:
        m.ball((2.0, 17.6 - 9.0 * fall**2 + 1.0, 8.4), (0.9, 1.3, 0.9), Material("frost", shift=0.2))
    ivy(m, ((-15.0, 17, 14), (13.4, 16, 9)), 21.0)
    _grass(m, (-19, 0, 12))
    return m


def colossus_paw():
    """O que sobrou de um cão colossal: a pata no pedestal, a perna partida no meio, ainda
    com a argola e a medalha de ouro."""
    m = Model()
    base = plinth(m, 25.0, aged("stone_wall", -0.04, "green", 4.0, 0.6), 10.0)
    stone = aged("stone_wall", 0.12, seed=2.2)
    crease = Material("stone_wall", shift=-0.40, contrast=0.4)

    def cracked(local, model, part):
        """A racha que desce da quebra, em ziguezague."""
        names, tone = stone.paint(local, model, part)
        x, y, z = local.T
        way = 2.0 + np.abs((y / 5.0) % 2 - 1) * 3.6
        return names, np.where((np.abs(x - way) < 0.9) & (z > 0), -0.36, tone).astype(np.float32)

    m.push((0, base, -2.0))
    m.cylinder((0, 24.0, -4.0), 11.4, 14.6, Material("stone_wall", shift=0.12, paint=cracked), rot=(0, 0, -6), top=10.4, round=0.8)
    # A quebra desce da esquerda para a direita, em lascas.
    for x, z, half, top, lean in (
        (-6.6, -8.4, 3.6, 49.0, 7),
        (-1.0, -9.6, 3.4, 45.4, 3),
        (4.4, -9.0, 3.2, 42.4, -4),
        (-5.4, -1.8, 3.8, 42.8, 5),
        (1.6, -0.6, 3.6, 39.6, -3),
    ):
        m.box((x, top - 6.0, z), (half, 6.0, 4.4), Material("stone_wall", shift=0.10), rot=(-8, 0, lean), round=0.7)
    m.ball((0, 12.0, -3.0), (17.0, 12.0, 9.0), stone, blend=5)
    ink = palette.RAMPS["stone_wall"]
    for x, z, r in ((-15.6, 4.0, 6.6), (-5.6, 8.0, 7.2), (5.6, 8.0, 7.2), (15.6, 4.0, 6.6)):
        m.limb((x * 0.72, 11.0, z - 6.0), (x, r * 0.92, z), r * 0.86, r, aged("stone_wall", 0.17, seed=x))
        m.stamp((x * 1.02, 3.4, z + r * 0.94), [".oo.", "okkk", "okkk", ".kk."], {"o": ink[5], "k": ink[0]}, depth=8)
    for x, z in ((-10.8, 11.6), (0.0, 14.4), (10.8, 11.6)):
        m.limb((x * 0.8, 13.0, z - 3.6), (x, 1.4, z), 0.8, 1.1, crease)
    m.ring((0, 24.0, -4.0), 12.0, 2.0, Material("gold", gloss=0.5, shift=-0.10), rot=(6, 0, 0))
    m.ball((0, 19.0, 9.6), (3.6, 3.8, 1.6), GOLD)
    m.pop()
    rock(m, (26.4, 0, 12), 4.6, Material("stone_wall", shift=0.08), 7)
    _grass(m, (-25, 0, 12))
    return m


def _arch(m, middle, radius, half, depth, material, stones=13, start=0.0, end=180.0):
    """Arco de aduelas, uma clara e uma escura, em volta de middle."""
    x, y, z = middle
    tones = (material, Material(material.ramp, shift=material.shift - 0.08, paint=material.paint))
    for i in range(stones):
        a = math.radians(start + (end - start) * (i + 0.5) / stones)
        wide = radius * math.radians(abs(end - start)) / stones / 2 + 0.25
        m.box((x + math.cos(a) * radius, y + math.sin(a) * radius, z), (half, wide, depth), tones[i % 2], rot=(0, 0, math.degrees(a)), round=0.7)


def knight_tomb():
    """Túmulo de um cavaleiro cachorro: ele deitado com a espada no peito, o amigo menor
    sentado aos pés, e alguém ainda traz flores."""
    m = Model()
    dark = aged("stone_wall", -0.10, seed=3.0)
    stone = aged("stone_wall", 0.06, "green", 3.0, 4.4)
    pale = aged("stone_wall", 0.22, seed=0.4)
    # O nicho em arco na parede, com as armas dele no fundo.
    m.box((0, 32.0, -10), (28.0, 10.0, 1.6), dark)
    with m.push((0, 38.0, -10), (90, 0, 0)):
        m.cylinder((0, 0, 0), 27.0, 1.6, dark)
    for side in (-1, 1):
        m.box((side * 31.0, 26.0, -7.4), (4.4, 12.4, 4.0), stone, round=0.8)
        m.box((side * 31.0, 38.0, -6.8), (5.6, 1.6, 5.0), pale, round=0.6)
    _arch(m, (0, 38.0, -7.6), 27.0, 4.0, 3.4, aged("stone_wall", 0.12, seed=1.0))
    m.box((0, 65.4, -6.6), (4.4, 4.4, 4.2), pale, round=0.8)
    for side in (-1, 1):
        m.limb((side * -12.4, 38.0, -7), (side * 11.0, 58.0, -7), 1.3, 1.0, STEEL)
        m.box((side * -8.4, 41.4, -7), (4.0, 1.0, 1.2), GOLD, rot=(0, 0, side * 42), round=0.4)
    m.ball((0, 48.6, -6.4), (9.0, 10.0, 3.0), Material("wine", shift=0.06, gloss=0.3))
    m.stamp((0, 49.0, -3.2), PAW, {"g": palette.RAMPS["gold"][3]}, depth=7)
    # A arca, com três painéis de osso e pata.
    m.push((0, 0, 3.4))
    m.box((0, 2.0, 0), (37.4, 2.0, 12.6), stone, round=0.8)
    m.box((0, 11.4, 0), (34.0, 8.6, 10.4), aged("stone_wall", 0.02, seed=2.0), round=0.7)
    ink = palette.RAMPS["stone_wall"]
    for x in (-22.4, 0.0, 22.4):
        m.box((x, 11.4, 10.6), (8.6, 5.8, 0.8), aged("stone_wall", -0.12, seed=5.0), round=0.6)
    for x in (-34.0, -11.2, 11.2, 34.0):
        m.box((x, 11.4, 10.4), (1.9, 8.4, 1.7), pale, round=0.6)
    m.stamp((0, 11.4, 11.6), SMALL_PAW, {"g": ink[5]}, depth=6)
    for side in (-1, 1):
        m.stamp((side * 22.4, 11.4, 11.6), ["oo.....oo", "ooooooooo", "ooooooooo", "oo.....oo"], {"o": ink[5]}, depth=6)
    m.box((0, 21.6, 0), (37.0, 1.8, 12.4), pale, round=0.8)
    # O cavaleiro, de lado, dormindo na almofada, com o queixo no peito.
    m.push((0, 23.0, 2.0))
    m.box((-25.0, 2.4, -1), (8.0, 2.6, 6.8), Material("wine", shift=0.06), rot=(0, 0, 8), round=2.0)
    m.ball((-24.0, 11.0, 0), (7.4, 6.6, 6.0), pale)
    m.limb((-19.4, 10.4, 0.6), (-13.4, 12.0, 0.6), 4.0, 3.0, pale, blend=2)
    m.ball((-11.0, 14.0, 1.2), (1.8, 1.7, 1.8), Material("stone_wall", shift=-0.12))
    m.limb((-27.0, 14.6, 3.4), (-30.4, 5.4, 4.4), 3.0, 2.6, aged("stone_wall", 0.10))
    m.stamp((-19.8, 12.8, 5.4), ["k..k", ".kk."], {"k": ink[0]}, depth=8)
    m.limb((-15.0, 4.6, 0), (2.0, 4.6, 0), 6.6, 6.0, pale, blend=2)
    m.limb((2.0, 4.6, 1.6), (18.0, 4.4, 1.6), 5.0, 4.0, pale, blend=2)
    m.ball((-15.0, 6.4, 4.6), (4.4, 4.0, 3.8), pale, blend=1)
    m.limb((18.6, 3.0, 1.6), (19.6, 8.6, 1.6), 3.0, 2.6, pale, blend=1)
    # A espada no peito, com a pata em cima.
    blade = Material("steel", shift=-0.06, contrast=0.8)
    m.box((4.6, 11.4, 5.0), (9.4, 1.4, 1.0), blade, round=0.4)
    m.limb((13.6, 11.4, 5.0), (17.8, 11.4, 5.0), 1.5, 0.3, blade)
    m.box((-5.4, 11.4, 5.0), (1.2, 3.4, 1.6), GOLD, round=0.5)
    m.limb((-6.4, 11.4, 5.0), (-10.4, 10.6, 5.0), 1.3, 1.2, RED)
    m.ball((-11.4, 10.4, 5.0), 1.7, GOLD)
    m.limb((-15.0, 6.4, 5.4), (-8.0, 10.0, 6.4), 2.8, 2.6, pale, blend=1)
    m.pop()
    with m.push((29.0, 23.0, 1.0), scale=0.40):
        sitting_hound(m, pale, ["k"])
    m.pop()
    # As flores deixadas no chão.
    for x, z, lean in ((-30.0, 18.0, -3.0), (-26.4, 19.4, 0.6), (-23.0, 18.4, 3.4)):
        m.limb((-26.4, 0.6, 18.6), (x + lean * 0.4, 6.6, z), 0.8, 0.7, Material("green", shift=0.0))
    for x, y, z, ramp in ((-31.0, 7.4, 18.0, "red"), (-26.6, 9.0, 18.6, "bone"), (-22.0, 7.2, 18.6, "red")):
        m.ball((x, y, z), 2.3, Material(ramp, shift=0.10))
    return m


def candle_altar(t=0.0):
    """Altar de degraus coberto de velas, com o cãozinho de pedra e a auréola de ouro."""
    m = Model()
    stone = aged("stone_wall", 0.06, "green", 2.0, 2.6)
    pale = aged("stone_wall", 0.18, seed=1.4)
    for half, y, tall, z, deep in ((37.0, 4.6, 4.6, 2.0, 14.0), (28.4, 13.6, 4.8, -2.6, 9.6), (18.4, 22.6, 4.8, -6.0, 6.0)):
        m.box((0, y, z), (half, tall, deep), stone, round=0.7)
        m.box((0, y + tall, z), (half + 1.0, 1.1, deep + 1.0), pale, round=0.6)
    # O pano que desce pelos degraus.
    cloth = Material("blue", shift=-0.30, contrast=0.6)
    for y, z, tall in ((23.6, 1.0, 4.6), (14.6, 7.8, 4.6), (6.0, 16.8, 4.4)):
        m.box((0, y, z), (7.0, tall, 0.7), cloth, round=0.3)
        for side in (-1, 1):
            m.box((side * 6.4, y, z + 0.3), (0.9, tall, 0.7), GOLD, round=0.3)
    for y, z, deep in ((28.8, -5.0, 6.4), (19.8, 4.2, 4.2), (10.6, 12.2, 5.4)):
        m.box((0, y, z), (7.0, 0.6, deep), cloth, round=0.3)
    m.stamp((0, 6.4, 18.0), SMALL_PAW, {"g": palette.RAMPS["gold"][3]}, depth=6)
    # O cãozinho e a auréola.
    with m.push((0, 28.6, -6.0), scale=0.62):
        sitting_hound(m, pale, ["kk"])
    m.ring((0, 51.6, -10.0), 13.0, 1.5, Material("gold", gloss=0.6, shift=-0.02), rot=(90, 0, 0))
    for i in range(9):
        a = math.pi * (i / 8 * 1.24 - 0.12)
        way, far = np.array([math.cos(a), math.sin(a), 0.0]), 17.6 - i % 2 * 1.4
        m.limb(np.array([0, 51.6, -10.0]) + way * 14.0, np.array([0, 51.6, -10.0]) + way * far, 1.3, 0.6, GOLD)
    # As velas, das compridas de trás às curtas da frente.
    for i, (x, y, z, tall, r) in enumerate((
        (-14.4, 28.4, -7.0, 13.0, 2.0), (14.4, 28.4, -7.0, 10.0, 2.0), (-24.6, 19.4, -4.0, 14.0, 2.2), (-17.6, 19.4, 2.4, 7.0, 1.9),
        (24.4, 19.4, -4.0, 11.0, 2.2), (18.0, 19.4, 2.6, 8.6, 1.9), (12.0, 19.4, 3.4, 4.4, 1.9), (-33.0, 10.0, 2.0, 12.0, 2.2),
        (-26.4, 10.0, 9.4, 6.0, 2.1), (-14.0, 10.0, 11.4, 5.0, 2.0), (33.0, 10.0, 1.0, 9.0, 2.2), (27.0, 10.0, 9.0, 10.0, 2.0),
        (17.4, 10.0, 11.6, 4.0, 2.2),
    )):
        m.ball((x, y + 0.4, z), (r * 2.0, 1.1, r * 1.8), WAX)
        lit_candle(m, (x, y, z), tall, t, i * 0.317 % 1.0, r)
    # A cera que escorre da beira.
    for x, y, z, drop in ((-26.6, 9.2, 17.0, 5.0), (-23.6, 9.2, 17.0, 2.6), (17.4, 9.2, 17.0, 4.0), (-17.4, 18.4, 8.0, 3.6), (18.4, 18.4, 8.0, 4.6)):
        m.limb((x, y, z), (x, y - drop, z), 1.3, 0.9, WAX)
    return m


def bone_tapestry():
    """Tapeçaria desbotada com o osso dos cães, roída na barra."""
    m = Model()
    m.limb((-14.0, 45, 2), (14.0, 45, 2), 1.6, 1.6, grain("wood", 0.0, axis=1))
    for side in (-1, 1):
        m.ball((side * 14.6, 45, 2), 2.2, IRON)
    cloth = _woven("slate", 12.0, -0.20, "bone")
    m.box((0, 28.0, 1), (12.0, 16.2, 0.9), cloth, round=0.4)
    # A barra, cada pedaço comido de um jeito.
    for i, cut in enumerate((3.0, 6.4, 8.0, 5.0, 1.0, 2.6, 7.0, 4.0)):
        m.box((-10.5 + 3.0 * i, 12.4 - cut / 2, 1), (1.6, cut / 2 + 0.8, 0.9), cloth)
    knuckles = [".bb......bb.", "bbb......bbb", "bbbbbbbbbbbb", "bbbbbbbbbbbb", "bbb......bbb", ".bb......bb."]
    m.stamp((0, 30.0, 2.0), knuckles, {"b": palette.RAMPS["bone"][3]}, depth=6)
    return m


def hound_medallion():
    """Medalhão de pedra com o rosto do primeiro guarda, rodeado de louros."""
    m = Model()
    stone, pale = aged("stone_wall", 0.10, seed=1.2), aged("stone_wall", 0.20, seed=2.6)
    with m.push((0, 18.0, -1.4), (90, 0, 0)):
        m.cylinder((0, 0, 0), 15.4, 1.6, stone, round=0.8)
        m.cylinder((0, 1.4, 0), 12.4, 0.8, aged("stone_wall", -0.22, seed=4.0))
    for i in range(16):
        a = TAU * i / 16
        m.ball((math.cos(a) * 13.8, 18.0 + math.sin(a) * 13.8, 0.8), (2.0, 3.2, 1.2), pale, rot=(0, 0, math.degrees(a) + 24))
    with m.push((0, 17.0, 0.6), scale=0.74):
        m.ball((0, 1.0, 0), (10.4, 10.0, 5.4), pale)
        m.ball((0, -3.6, 4.6), (6.4, 5.4, 4.6), pale, blend=3)
        m.ball((0, -1.4, 9.2), (2.7, 2.0, 1.4), Material("stone_wall", shift=-0.20))
        for side in (-1, 1):
            m.limb((side * 7.6, 8.0, 0), (side * 12.0, 5.4, 0.6), 3.6, 3.0, pale, blend=2)
            m.limb((side * 12.0, 5.4, 0.6), (side * 12.8, -4.0, 1.4), 3.0, 2.0, pale, blend=2)
            m.stamp((side * 4.6, 3.0, 5.4), ["kk", "kk"], {"k": palette.RAMPS["stone_wall"][1]}, (side * 0.2, 0, 1), depth=7)
    return m


# --------------------------------------------------------------- ruínas


def _nester(m, at, t):
    """Passarinho azul no ninho. Ele olha para um lado, dá um pulinho e olha para o outro."""
    x, y, z = at
    phase = (t * 2) % 1.0
    way = -1 if t < 0.5 else 1
    hop = math.sin(math.pi * min(1.0, phase / 0.22)) * 2.4
    peek = 0.8 * math.sin(TAU * phase * 2) if phase > 0.4 else 0.0
    feather, belly = Material("blue", shift=0.04), Material("orange", shift=0.10)
    with m.push((x, y + hop, z)):
        m.ball((0, 3.0, 0), (6.6, 5.4, 5.4), feather)
        m.ball((way * 1.4, 2.6, 2.6), (4.6, 4.4, 3.6), belly)
        m.limb((-way * 4.0, 4.4, -1), (-way * 10.0, 9.0, -2), 2.2, 1.4, Material("blue", shift=-0.08), blend=1)
        m.ball((way * 1.6, 8.6 + peek, 0.6), (5.0, 4.6, 4.6), feather, blend=1)
        m.ball((way * 3.2, 7.4 + peek, 2.6), (2.6, 2.2, 2.4), belly)
        m.limb((way * 5.6, 8.4 + peek, 1.6), (way * 9.0, 8.0 + peek, 1.8), 1.7, 0.5, Material("gold", shift=0.10))
        m.ball((way * 3.0, 9.6 + peek, 4.4), 1.1, HOLLOW)
        m.limb((-way * 0.6, 4.6, 4.2), (-way * 5.4, 3.0, 4.4), 2.2, 1.0, Material("blue", shift=-0.10))


def nested_cat(t=0.0):
    """Busto de um general gato. Um passarinho fez o ninho na cabeça dele."""
    m = Model()
    stone = aged("moss_floor", 0.10, "green", 0.0, 1.7)
    base = plinth(m, 17.0, aged("moss_floor", -0.04, "green", 5.0, 2.3), 13.0)
    m.stamp((0, 5.6, 12.4), ["kk.kkk.kk.kkk", ".............", "k.kkk.kkk.k.k"], {"k": palette.RAMPS["moss_floor"][1]}, depth=6)
    m.push((0, base, -1))
    m.cylinder((0, 3.0, 0), 8.4, 3.0, stone, top=6.4, round=0.8)
    # O peito, com a couraça e as ombreiras.
    m.ball((0, 14.4, 0), (15.4, 9.4, 8.0), stone, blend=2)
    for side in (-1, 1):
        m.ball((side * 14.4, 16.4, 0.6), (5.4, 5.0, 6.0), stone, blend=1)
        m.ball((side * 15.0, 19.4, 1.0), (4.8, 1.7, 5.4), Material("gold", shift=-0.10))
    m.ball((0, 13.4, 7.4), (2.6, 2.8, 1.6), Material("gold", shift=-0.14))
    m.limb((-11.4, 20.0, 5.0), (0, 14.4, 8.0), 1.2, 1.2, Material("gold", shift=-0.22))
    m.limb((11.4, 20.0, 5.0), (0, 14.4, 8.0), 1.2, 1.2, Material("gold", shift=-0.22))
    m.limb((0, 18.0, 0), (0, 26.0, 1), 6.0, 5.4, stone, blend=3)
    with m.push((0, 31.4, 2.0)):
        m.ball((0, 0, 0), (12.0, 9.4, 9.0), stone, blend=2)
        for side in (-1, 1):
            m.ball((side * 3.4, -3.2, 7.4), (3.9, 2.9, 3.0), stone, blend=1.5)
            m.limb((side * 9.0, 4.0, -1), (side * 14.6, 14.0, -2), 4.6, 1.0, stone, blend=2)
        m.ball((0, -1.4, 10.4), (1.6, 1.2, 1.0), Material("moss_wall", shift=-0.24))
        ink = {"k": palette.RAMPS["moss_wall"][0]}
        m.stamp((-5.4, 1.4, 8.4), ["kk...", ".kkkk", "..kk."], ink, (-0.3, 0, 1), depth=7)
        m.stamp((5.4, 1.4, 8.4), ["...kk", "kkkk.", ".kk.."], ink, (0.3, 0, 1), depth=7)
        m.stamp((0, -4.8, 10.4), ["k.k.k", ".k.k."], ink, depth=7)
    # O ninho.
    twig = grain("brown", 0.10, scale=1.3)
    for i in range(20):
        a = TAU * i / 20
        b = a + 0.7 + 0.2 * math.sin(i * 2.7)
        r, y = 10.6 + math.sin(i * 1.9) * 0.8, 39.0 + (i * 5 % 7) * 0.62
        start = (math.cos(a) * r, y, 1.0 + math.sin(a) * r * 0.8)
        end = (math.cos(b) * (r + 0.6), y + 1.0, 1.0 + math.sin(b) * r * 0.8)
        m.limb(start, end, 1.5, 1.1, twig if i % 3 else Material("leaf_dry", shift=-0.06))
    m.cylinder((0, 40.6, 1.0), 9.2, 1.6, Material("brown", shift=-0.24))
    _nester(m, (0, 41.4, 1.0), t)
    m.pop()
    ivy(m, ((-15.0, 26, 22), (14.0, 14, 9)), 13.0)
    _grass(m, (15, 0, 12))
    return m


def _bark(local, _model, _part):
    """Casca velha, com sulcos ao longo do tronco."""
    x, y, z = local.T
    around = np.arctan2(x, z)
    groove = np.sin(around * 7.0 + np.sin(y * 0.22 + around) * 1.3)
    knot = np.sin(y * 0.7 + around * 2.0) * np.sin(around * 3.0 + 1.0) > 0.86
    return {}, (np.where(groove < -0.55, -0.20, 0.0) - np.where(knot, 0.16, 0.0)).astype(np.float32)


def _toadstool(m, at, size, t, seed, lean=0.0):
    """Cogumelo de luz: o pé claro, o chapéu aceso e as pintas. O brilho sobe e desce."""
    pulse = 0.07 * math.sin(TAU * (t + seed))
    with m.push(at, (0, 0, lean), size):
        m.limb((0, -2.0, 0), (0, 6.4, 0), 1.9, 1.5, Material("bone", shift=0.02))
        m.ball((0, 7.2, 0), (6.0, 4.0, 5.6), Material("teal", glow=0.60 + pulse, contrast=0.6))
        m.ball((-1.4, 8.6, 1.2), (3.6, 2.4, 3.4), Material("teal", glow=0.78 + pulse))
        m.ball((0, 5.4, 0.6), (5.0, 1.0, 4.8), Material("teal", glow=0.30 + pulse))
        for x, y, z in ((-3.4, 8.6, 3.6), (1.4, 10.2, 2.4), (3.6, 8.0, 3.4)):
            m.ball((x, y, z), 0.9, Material("teal", glow=0.96))


def mushroom_log(t=0.0):
    """Tronco caído, oco numa ponta, com uma família de cogumelos que brilham."""
    m = Model()
    bark = Material("brown", shift=0.02, paint=_bark)
    m.push((0, 11.6, 0), (0, 0, 93))
    m.cylinder((0, 0, 0), 11.0, 27.0, bark, top=9.4, round=1.6)
    m.pop()

    def rings(local, _model, _part):
        r = np.hypot(local[:, 0], local[:, 2])
        return {}, np.where(np.abs(r % 2.9 - 1.4) < 0.5, -0.16, 0.0).astype(np.float32)

    # A ponta da esquerda, serrada, virada um pouco para quem olha.
    with m.push((-27.0, 12.4, 1.0), (0, 24, 93)):
        m.cylinder((0, 0.6, 0), 11.4, 1.8, bark, round=0.8)
        m.cylinder((0, 2.4, 0), 9.4, 0.6, Material("tan", shift=0.04, paint=rings))
        m.cylinder((0.6, 3.0, 0.4), 4.6, 0.6, HOLLOW)
    m.limb((8.0, 19.0, 0), (13.0, 30.0, -3), 3.4, 2.4, bark, blend=2)
    m.limb((13.0, 30.0, -3), (18.0, 34.0, -4), 2.4, 1.0, bark, blend=1)
    moss = Material("green", shift=-0.04)
    for x, y, z, r in ((-12, 21.6, 3, 6.4), (-4, 22.4, 1, 5.4), (17, 20.4, 3, 6.0), (24, 18.4, 4, 4.6)):
        m.ball((x, y, z), (r, 2.2, r * 0.8), moss, blend=1.5)
    for x, z, size, seed, lean in ((-15.4, 3.0, 1.0, 0.0, 6), (-6.4, 5.4, 1.42, 0.2, -4), (1.6, 2.0, 0.92, 0.55, -10), (21.4, 3.0, 1.16, 0.4, -8)):
        _toadstool(m, (x, 22.4 if x < 10 else 20.4, z), size, t, seed, lean)
    # Orelhas-de-pau na frente do tronco.
    for x, y, r, seed in ((-13.0, 13.4, 4.4, 0.7), (-7.0, 9.4, 3.6, 0.8), (14.0, 12.0, 4.6, 0.1), (20.4, 8.6, 3.4, 0.3)):
        m.ball((x, y, 11.0), (r, 1.4, 3.4), Material("teal", glow=0.62 + 0.07 * math.sin(TAU * (t + seed))))
        m.ball((x, y - 1.2, 10.6), (r * 0.8, 0.8, 2.6), Material("teal", glow=0.26))
    _grass(m, (-28, 0, 11), 10.0)
    _grass(m, (27, 0, 11), 11.0, 7.0)
    return m


def spores(image, t):
    """Os esporos que sobem dos cogumelos, sem contorno, cada vez mais apagados."""
    image = image.copy()
    h, w = image.shape[:2]
    glow = np.array(palette.ramp("teal"), np.uint8)
    for i in range(7):
        rise = (t + i / 7) % 1.0
        x = int(round(w * (0.16 + 0.115 * i) + math.sin(TAU * (rise + i * 0.3)) * 2.2))
        y = int(round(h * 0.42 - rise * 24.0))
        if y >= 1 and image[y, x, 3] == 0:
            image[y, x] = (*glow[5 if rise < 0.45 else 4 if rise < 0.75 else 3], 255)
    return image


def mossy_fountain(t=0.0):
    """Fonte de três pratos tomada pelo musgo. A água ainda desce, e nasceram lótus nela."""
    m = Model()
    stone = aged("moss_floor", 0.10, "green", 0.0, 3.1)
    low = aged("moss_floor", 0.02, "green", 6.0, 1.2)
    pale = aged("moss_floor", 0.20, seed=2.0)
    moss = [Material("green", shift=shift) for shift in (-0.18, -0.06, 0.06)]

    def falling(local, _model, _part):
        band = np.sin((local[:, 1] * 0.46 + t * TAU * 2) + np.sin(local[:, 0] * 1.6) * 0.9)
        return {}, np.where(band > 0.45, 0.22, np.where(band < -0.7, -0.10, 0.0)).astype(np.float32)

    def rippled(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        ring = np.maximum(np.sin(np.hypot(np.abs(x) - 11.0, z - 5.0) * 1.05 - t * TAU * 2), np.sin(np.hypot(x, z - 7.0) * 1.05 - t * TAU * 2 + 2.0))
        return {}, np.where(ring > 0.86, 0.22, 0.0).astype(np.float32)

    stream = Material("frost", shift=0.08, contrast=0.5, paint=falling)
    # O tanque, de pedras em volta de uma oval, com uma delas caída.
    for i in range(22):
        a = TAU * i / 22
        turn = math.degrees(math.atan2(math.cos(a) / 33, math.sin(a) / 13))
        high = 6.2 + (0.5 if i % 3 else -0.3)
        m.box((math.cos(a) * 33.0, high, math.sin(a) * 13.0), (5.2, high, 2.4), low if i % 2 else aged("moss_floor", 0.07, "green", 4.0, 0.3), rot=(0, turn, 0), round=0.8)
        m.box((math.cos(a) * 33.4, 13.2, math.sin(a) * 13.4), (5.0, 1.3, 3.2), pale if i % 2 else stone, rot=(0, turn, 0), round=0.7)
    m.ball((0, 11.0, 0), (31.4, 1.2, 11.8), Material("water", shift=-0.06, contrast=0.6, paint=rippled))
    # A coluna, o prato do meio e o do alto.
    m.cylinder((0, 20.0, -1), 6.4, 10.0, stone, top=5.0)
    m.cylinder((0, 31.6, -1), 6.0, 3.0, stone, top=17.6, round=0.6)
    m.cylinder((0, 35.4, -1), 19.0, 1.5, pale, round=0.7)
    m.cylinder((0, 36.6, -1), 16.4, 0.6, Material("water", shift=0.06, contrast=0.6))
    m.cylinder((0, 41.0, -1), 4.4, 5.0, stone, top=3.6)
    m.cylinder((0, 47.0, -1), 4.0, 2.0, stone, top=10.0, round=0.5)
    m.cylinder((0, 49.6, -1), 11.4, 1.2, pale, round=0.6)
    # O gatinho de pedra no alto, com o peixe na boca.
    with m.push((0, 50.6, -1.4)):
        m.ball((0, 4.0, -0.8), (6.4, 5.2, 5.0), stone)
        for side in (-1, 1):
            m.limb((side * 2.8, 4.0, 3.0), (side * 2.8, 0.8, 4.8), 1.9, 2.0, pale, blend=0.4)
            m.limb((side * 4.4, 15.0, 1.0), (side * 6.6, 21.0, 0.6), 2.5, 0.4, pale, blend=1)
            m.stamp((side * 3.7, 13.0, 6.0), ["k..k", ".kk."], {"k": palette.RAMPS["moss_wall"][0]}, (side * 0.2, 0, 1), depth=9)
        m.ball((0, 12.4, 1.6), (8.2, 5.2, 5.4), pale)
        m.stamp((0, 9.0, 8.0), ["f..fff.", "fffffkf", "f..fff."], {"f": palette.RAMPS["orange"][3], "k": palette.INK}, depth=9)
    # Os fios de água: dois do alto e três do meio.
    for side in (-1, 1):
        m.limb((side * 7.6, 49.4, 8.0), (side * 8.6, 37.0, 11.0), 1.3, 1.7, stream)
        m.limb((side * 13.0, 35.0, 12.6), (side * 14.6, 11.6, 15.4), 1.6, 2.2, stream)
    m.limb((0, 35.0, 17.6), (0, 11.6, 20.0), 1.8, 2.6, stream)
    for x, z in ((-14.6, 15.0), (14.6, 15.0), (0, 19.4)):
        splash = 0.5 + 0.5 * math.sin(TAU * (2 * t + x * 0.1))
        m.ball((x, 11.8, z + 1.0), (3.4 + splash, 1.3, 1.8), Material("frost", shift=0.26, contrast=0.4))
    # O musgo nos pratos, os cipós que pendem deles e as folhas na água.
    cushions = (
        (-13.0, 36.6, 8.0, 6.4),
        (-6.0, 36.8, 13.0, 4.4),
        (14.0, 36.4, 6.0, 4.6),
        (-8.6, 50.4, 4.0, 4.0),
        (-31.0, 14.6, 6.0, 5.6),
        (-24.0, 14.8, 10.6, 5.0),
        (29.0, 14.6, 7.4, 5.0),
    )
    for i, (x, y, z, wide) in enumerate(cushions):
        m.ball((x, y, z), (wide, 1.7, wide * 0.6), moss[i % 3], blend=1)
    ivy(m, ((-17.0, 35, 15), (9.0, 35, 9), (-10.4, 49, 8), (18.0, 35, 12), (-33.0, 13, 11)), 17.0)
    for x, z, wide in ((-21.0, 5.0, 4.0), (22.4, 6.0, 4.4), (7.4, 11.0, 3.2)):
        m.ball((x, 12.4, z), (wide, 0.7, wide * 0.8), moss[2])
    # A flor em cima de uma delas.
    for i in range(5):
        a = math.pi * i / 4
        m.limb((22.4, 12.6, 6.0), (22.4 + math.cos(a) * 3.4, 15.6 + math.sin(a) * 1.8, 7.0), 1.3, 0.9, Material("pink", shift=0.10))
    m.ball((22.4, 14.4, 8.0), 1.1, GOLD)
    _grass(m, (-33, 0, 12), 11.0)
    _grass(m, (33, 0, 12), 10.0)
    return m


def owl_tree(t=0.0):
    """Árvore que nasceu na parede, com uma coruja no oco. Ela pisca e olha para os lados,
    e uma folha cai da copa."""
    m = Model()
    m.hole = 200.0
    bark = Material("brown", shift=0.04, paint=_bark)
    m.limb((0, 4.0, -3), (-1.0, 32.0, -3), 17.0, 14.0, bark, blend=2)
    m.limb((-1.0, 32.0, -3), (1.0, 46.0, -6), 14.0, 11.0, bark, blend=2)
    for path, thick in (
        (((-8, 10, 2), (-20, 5, 6), (-33, 0, 8)), 6.0), (((9, 10, 2), (22, 4, 5), (35, 0, 6)), 5.6),
        (((-4, 8, 8), (-9, 3, 13), (-15, -1, 17)), 5.0), (((5, 8, 8), (11, 3, 13), (15, -1, 18)), 4.6),
    ):
        for i, (a, b) in enumerate(zip(path, path[1:])):
            m.limb(a, b, thick * (1 - 0.3 * i), thick * (0.7 - 0.3 * i), bark, blend=2.5)
    m.limb((-6, 42, -4), (-25, 52, -5), 5.4, 3.4, bark, blend=2)
    m.limb((7, 43, -4), (26, 51, -5), 5.0, 3.0, bark, blend=2)
    # O oco escuro, com a beira grossa.
    m.ball((0, 27.6, 11.4), (11.0, 13.0, 1.6), HOLLOW)
    for i in range(18):
        a, b = TAU * i / 18, TAU * (i + 1) / 18
        spot = lambda c: (math.cos(c) * 11.4, 27.6 + math.sin(c) * 13.4, 12.2 - abs(math.cos(c)) * 3.4)
        m.limb(spot(a), spot(b), 2.2, 2.2, Material("brown", shift=0.14))
    # A coruja: olha para a esquerda, para a frente e para a direita, e pisca três vezes.
    look = max(-1.0, min(1.0, math.sin(TAU * t) * 1.6))
    shut = min(abs(t - 0.02), abs(t - 0.52), abs(t - 0.60)) < 0.022
    down = Material("tan", shift=0.06)
    speckle = lambda p, _m, _i: ({}, np.where(np.sin(p[:, 0] * 1.9) * np.sin(p[:, 1] * 1.6 + 0.8) > 0.42, -0.26, 0.0).astype(np.float32))
    spots = Material("bone", shift=-0.04, paint=speckle)
    with m.push((0, 24.4, 13.0)):
        m.ball((0, -3.0, 0), (7.4, 7.6, 3.0), down)
        m.ball((0, -3.6, 2.0), (4.8, 6.0, 2.4), spots)
        m.ball((look * 0.7, 6.4, 1.0), (7.8, 6.0, 3.8), down)
        for side in (-1, 1):
            x = side * 3.3 + look * 1.7
            m.limb((side * 5.0 + look * 0.7, 10.0, 0), (side * 7.4 + look * 0.7, 14.4, -0.4), 1.8, 0.6, Material("tan", shift=-0.12), blend=1)
            m.ball((x, 6.6, 3.8), (3.7, 3.9, 1.5), Material("bone", shift=0.08, contrast=0.6))
            rows = ["....", "kkkk", ".kk.", "...."] if shut else [".gg.", "gkkg", "gkkg", ".gg."]
            m.stamp((x, 6.6, 6.0), rows, {"k": palette.INK, "g": palette.RAMPS["gold"][4]}, depth=9)
        m.limb((look * 2.0, 5.6, 5.4), (look * 2.0, 2.8, 5.8), 1.4, 0.5, Material("orange", shift=0.08))
        for side in (-1, 1):
            m.ball((side * 2.6, -9.0, 3.4), (2.0, 1.2, 1.4), Material("orange", shift=0.0))
    # A copa, em tufos do fundo escuro à frente clara, com o tronco escondido atrás deles.
    leaves = lambda p, _m, _i: ({}, (np.sin(p[:, 0] * 1.35 + p[:, 1] * 0.9) * np.sin(p[:, 1] * 1.6 - p[:, 0] * 0.5) * 0.24).astype(np.float32))
    for i, (x, y, z, size) in enumerate((
        (-31, 55, -9, 8.0), (-19, 61, -9, 9.4), (-5, 63, -9, 9.0), (9, 62.4, -9, 9.0), (22, 60, -9, 9.0), (32, 54, -9, 7.0),
        (-34, 49, -3, 5.6), (-24, 55, -2, 7.6), (-11, 58, -2, 7.6), (3, 58, -2, 7.4), (16, 57, -2, 7.4), (28, 53, -2, 7.0),
        (-29, 47, 4, 5.4), (-18, 50.6, 6, 6.4), (-6, 53, 8, 6.4), (7, 52.6, 8, 6.4), (19, 50, 6, 6.0), (30, 46.4, 3, 4.8),
    )):
        tone = -0.30 if i < 6 else -0.20 if i < 12 else -0.10
        blown = 0.6 * math.sin(TAU * (t + x * 0.02))
        m.ball((x + blown, y, z), (size, size * 0.74, size * 0.7), Material("green", shift=tone, paint=leaves), blend=1.4)
    ivy(m, ((-16.0, 46, 18), (15.0, 45, 12)), 12.0)
    # A folha que cai, os cogumelos e o capim do pé.
    if t < 0.8:
        fall = t / 0.8
        m.ball((-26.0 + math.sin(fall * 11.0) * 4.0, 46.0 - fall * 44.0, 12.0), (1.9, 1.0, 1.2), Material("green", shift=0.16), rot=(0, 0, math.sin(fall * 11.0) * 50))
    for x, y, z, size in ((20, 2, 17, 0.9), (26, 1.0, 15, 0.7)):
        with m.push((x, y, z), scale=size):
            m.limb((0, -3, 0), (0, 5, 0), 1.7, 1.4, Material("bone", shift=0.04))
            m.ball((0, 6.0, 0), (5.0, 3.2, 4.6), Material("orange", gloss=0.3, shift=0.04))
            m.ball((-1.6, 7.6, 3.0), 1.0, Material("bone", shift=0.2))
    _grass(m, (-25, 0, 14), 10.0)
    return m


def hanging_vines():
    """Trepadeira que desce pela parede em cinco fios, com florzinhas claras."""
    m = Model()
    for i in range(26):
        x = -16.0 + i * 1.28
        y = 45.4 + math.sin(i * 2.3) * 1.9 - abs(x) * 0.10
        lean = math.sin(i * 1.3) * 2.6
        m.limb((x, y, 0.4 + i % 3), (x + lean, y - 4.4 + math.cos(i * 1.9), 1.6 + i % 3), 2.2, 0.8, Material("green", shift=(-0.26, -0.14, -0.04)[i * 2 % 3]))
    for i, (x, drop) in enumerate(((-13.4, 24.0), (-7.4, 38.0), (-0.6, 29.0), (6.4, 41.0), (13.0, 26.0))):
        spot = lambda k: (x + math.sin(k * 0.55 + i * 1.7) * 1.7, 45.0 - k * 2.0, 0.6)
        steps = int(drop / 2.0)
        for k in range(steps):
            m.limb(spot(k), spot(k + 1), 0.9, 0.7, Material("brown", shift=-0.16))
        for k in range(1, steps + 1):
            side = 1 if (k + i) % 2 else -1
            a = np.array(spot(k))
            size = 1.0 - 0.45 * k / steps
            tone = (-0.20, -0.08, 0.04)[(k * 2 + i) % 3]
            m.limb(a, a + np.array([side * 3.6 * size, -2.6 * size, 1.4]), 1.7 * size + 0.5, 0.6, Material("green", shift=tone))
        for k in ((3, 9), (5, 13), (7, 11), (4, 15), (6, 10))[i]:
            if k < steps:
                x0, y0, z0 = spot(k)
                m.stamp((x0, y0, z0 + 2.6), [".p.", "pyp", ".p."], {"p": palette.RAMPS["bone"][4], "y": palette.RAMPS["gold"][3]}, depth=8)
    return m


# ------------------------------------------------------- castelo final


def _cat_helm(m, at, size=1.0, plume=False, metal=STEEL):
    """Elmo de gato, com o lugar das orelhas e a fresta dos olhos."""
    with m.push(at, scale=size):
        m.ball((0, 7.6, 0), (8.2, 8.0, 7.6), metal)
        m.cylinder((0, 1.8, 0), 8.0, 1.8, metal, top=7.6, round=0.6)
        m.ring((0, 1.2, 0), 7.6, 1.0, Material("gold", gloss=0.5, shift=-0.08))
        for side in (-1, 1):
            m.limb((side * 5.0, 12.0, 0), (side * 7.6, 19.6, -0.6), 3.4, 0.6, metal, blend=1)
            m.box((side * 3.6, 7.0, 6.4), (2.5, 1.2, 1.6), HOLLOW, rot=(0, 0, side * 12), round=0.4)
        m.limb((0, 14.0, 4.2), (0, 3.0, 7.8), 1.0, 1.2, Material("gold", gloss=0.5, shift=-0.04))
        if plume:
            m.limb((0, 15.0, -1), (0, 20.6, -3), 2.0, 3.4, RED)
            m.limb((0, 20.6, -3), (3.6, 17.0, -8), 3.4, 2.0, RED, blend=2)


def helm_rack():
    """Prateleira de elmos da guarda, um para cada tamanho de cabeça, com os escudos
    encostados embaixo."""
    m = Model()
    wood = grain("wood", -0.12, axis=0)
    m.box((0, 25.0, -8.4), (28.0, 22.0, 1.0), Material("wood", shift=-0.30))
    for side in (-1, 1):
        m.box((side * 29.4, 24.6, -2), (2.6, 24.6, 7.6), grain("wood", -0.10), round=0.6)
        m.ball((side * 29.4, 50.6, -2), (2.9, 2.4, 2.9), GOLD)
        m.box((side * 29.4, 1.8, -1), (3.8, 1.8, 9.4), DARK_WOOD, round=0.6)
    for y in (23.0, 44.0):
        m.box((0, y, -1.6), (28.4, 1.6, 8.4), wood, round=0.5)
        m.box((0, y - 0.4, 6.8), (28.0, 1.0, 0.8), Material("gold", shift=-0.16), round=0.3)
    _cat_helm(m, (-18.4, 45.4, 0), 0.86)
    _cat_helm(m, (0, 45.4, 0), 1.0, True)
    _cat_helm(m, (18.4, 45.4, 0), 0.76, metal=Material("iron", gloss=0.5, shift=0.06))
    _cat_helm(m, (-19.0, 24.4, 0), 0.72, metal=Material("iron", gloss=0.5, shift=0.06))
    _cat_helm(m, (-5.0, 24.4, 0), 0.80)
    # Um par de manoplas de aço na mesma prateleira.
    for x, lean in ((9.4, -8), (18.6, 10)):
        with m.push((x, 24.6, 1.0), (0, 0, lean)):
            m.cylinder((0, 3.0, 0), 3.8, 3.0, STEEL, top=2.8, round=0.5)
            m.ring((0, 1.0, 0), 3.6, 0.8, GOLD)
            m.ball((0, 8.6, 0), (3.8, 3.6, 3.2), STEEL, blend=1)
            for i in (-1, 0, 1):
                m.limb((i * 2.3, 10.4, 0.6), (i * 2.6, 13.4, 1.0), 1.3, 0.9, STEEL)
    # Os escudos no chão.
    for x, r, first, second in ((-14.0, 9.6, "red", "steel"), (10.6, 9.0, "wine", "gold")):

        def quarters(local, _model, _part, first=first, second=second):
            x, z = local[:, 0], local[:, 2]
            split = (x > 0) == (z > 0)
            band = (np.abs(x) < 1.1) | (np.abs(z) < 1.1)
            return {second: split & ~band, "gold": band}, np.where(band, 0.0, np.where(split, -0.06, 0.0)).astype(np.float32)

        with m.push((x, r + 0.8, 7.0), (78, 0, 0)):
            m.cylinder((0, 0, 0), r, 1.4, Material("iron", gloss=0.4, shift=0.06), round=0.9)
            m.ball((0, 0.8, 0), (r - 1.8, 2.4, r - 1.8), Material(first, shift=0.0, paint=quarters))
            m.ball((0, 3.0, 0), 1.9, GOLD)
    return m


def iron_cage():
    """Gaiola de ferro à espera do Giorgino: a tigela, a palha e um osso já roído."""
    m = Model()
    iron = Material("iron", gloss=0.4, shift=0.02)
    base = plinth(m, 21.0, aged("keep_wall", 0.0, seed=1.0), 8.0, Material("gold", shift=-0.18))
    m.push((0, base, -0.6))
    m.cylinder((0, 1.6, 0), 18.0, 1.6, iron, round=0.7)
    m.cylinder((0, 3.4, 0), 15.8, 0.8, Material("tan", shift=-0.10, paint=lambda p, _m, _i: ({}, (np.sin(p[:, 0] * 2.1 + p[:, 2] * 1.3) * 0.16).astype(np.float32))))
    # A tigela vazia e o osso, cada um num vão das grades.
    m.cylinder((-4.0, 5.8, 7.0), 5.6, 2.2, Material("red", shift=0.02), top=4.6, round=0.6)
    m.cylinder((-4.0, 8.0, 7.0), 3.8, 0.4, Material("red", shift=-0.32))
    with m.push((9.4, 12.0, 6.0), (0, 0, 6)):
        m.limb((0, -4.0, 0), (0, 4.0, 0), 1.9, 1.9, BONE)
        for end in (-1, 1):
            for side in (-1, 1):
                m.ball((side * 1.9, end * 5.4, 0), 2.2, BONE, blend=0.6)
    # As grades: as de trás escuras, e as da frente abertas no meio.
    for i in range(10):
        a = TAU * (i + 0.5) / 10 + math.pi / 2
        x, z = math.cos(a) * 16.8, math.sin(a) * 16.8
        bar = iron if z > 0 else Material("iron", shift=-0.26)
        m.limb((x, 2.0, z), (x, 38.0, z), 1.05, 1.05, bar)
        for k in range(5):
            u, v = math.pi / 2 * k / 5, math.pi / 2 * (k + 1) / 5
            m.limb((x * math.cos(u), 38.0 + 13.0 * math.sin(u), z * math.cos(u)), (x * math.cos(v), 38.0 + 13.0 * math.sin(v), z * math.cos(v)), 1.05, 1.05, bar)
    m.ring((0, 26.0, 0), 16.8, 1.2, iron)
    m.ring((0, 38.0, 0), 16.8, 1.4, Material("gold", shift=-0.18))
    m.cylinder((0, 51.6, 0), 3.4, 1.4, iron, round=0.6)
    m.ring((0, 56.0, 0), 2.8, 1.1, iron, rot=(90, 0, 0))
    # A plaquinha diz para quem é.
    m.box((0, 27.0, 18.0), (9.0, 7.0, 0.8), GOLD, round=0.6)
    m.box((0, 27.0, 18.6), (7.6, 5.6, 0.6), Material("paper", shift=0.06, contrast=0.5))
    face = ["........kk.", ".kkkwkkkkk.", "kkkkwkkkk..", "kkbkwkbkk..", "k.kwwwkk...", "..wwkww....", "...www....."]
    m.stamp((0, 27.0, 19.4), face, {"k": palette.INK, "w": palette.RAMPS["fur"][5], "b": palette.RAMPS["brown"][3]}, depth=8)
    m.pop()
    return m


def _breath(t):
    """O fole do laço: quanto está aberto e a força do sopro."""
    ease = lambda u: u * u * (3 - 2 * u)
    if t < 0.62:
        return ease(t / 0.62), 0.0
    shut = min(1.0, (t - 0.62) / 0.20)
    return 1.0 - ease(shut), math.sin(math.pi * min(1.0, (t - 0.62) / 0.34))


def forge(t=0.0):
    """Forja do castelo: o fole respira, a brasa acende e a espada nova esquenta."""
    m = Model()
    wide, puff = _breath(t)
    rim = aged("keep_floor", 0.14, seed=1.0)
    m.box((-9, 11.0, -1), (26.0, 11.0, 10.4), bricks("keep_wall", 0.02, 9.0, 5.4), round=0.8)
    m.box((-9, 1.6, -1), (27.6, 1.6, 12.0), aged("keep_floor", 0.02, seed=2.0), round=0.7)
    m.box((-9, 22.4, -1), (28.0, 1.8, 12.6), rim, round=0.7)

    def coals(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        lump = np.sin(x * 1.25 + np.sin(z * 0.9)) * np.sin(z * 1.35 + x * 0.35)
        return {}, np.where(lump > 0.30, 0.26, np.where(lump < -0.30, -0.24, 0.0)).astype(np.float32)

    m.ball((-9, 24.0, 0), (20.0, 3.4, 8.8), Material("fire", glow=0.36 + 0.14 * puff, paint=coals))
    blaze(m, (-12.0, 25.0, -2.0), 9.0, 12.0 + 7.0 * puff, t)
    # A espada na brasa, vermelha na ponta.
    hot = lambda p, _m, _i: ({"fire": p[:, 1] < -1.0}, np.where(p[:, 1] < -1.0, 0.24, 0.0).astype(np.float32))
    with m.push((3.0, 28.4, 7.0), (0, 0, -62)):
        m.box((0, -2.0, 0), (2.2, 9.0, 0.9), Material("steel", gloss=0.6, paint=hot), round=0.5)
        m.box((0, 7.6, 0), (4.6, 1.1, 1.4), GOLD, round=0.5)
        m.limb((0, 8.6, 0), (0, 13.0, 0), 1.4, 1.3, Material("wine", shift=0.04))
        m.ball((0, 14.4, 0), 1.9, GOLD)
    # A coifa de chapa, que afina até a chaminé.
    plate = lambda tone: Material("iron", gloss=0.3, shift=tone)
    for side in (-1, 1):
        m.limb((-9 + side * 24.0, 23.0, 6.0), (-9 + side * 24.0, 46.0, 6.0), 1.6, 1.6, DARK_IRON)
    for i in range(7):
        u = i / 3 - 1
        m.limb((-9 + u * 19.6, 50.0, -3 + 2.0 * (1 - u * u)), (-9 + u * 5.4, 66.0, -5), 6.4, 4.4, plate(0.0), blend=2.0)
    m.box((-9, 47.0, -2), (27.0, 1.8, 11.0), Material("gold", shift=-0.18), round=0.6)
    m.box((-9, 69.0, -5), (9.4, 1.6, 6.0), Material("gold", shift=-0.18), round=0.5)
    m.box((-9, 71.0, -5.6), (7.4, 2.6, 4.6), plate(-0.10), round=0.4)
    m.stamp((-9, 57.0, 5.0), ["g..g..g", "gg.g.gg", "ggggggg", "ggggggg"], {"g": palette.RAMPS["gold"][3]}, depth=9)
    # O fole no cavalete, com o bico apontado para a brasa.
    timber, hide = grain("wood", 0.0, axis=0), Material("red", shift=-0.10)
    for z in (-5.0, 6.0):
        m.limb((22.0, 0, z), (28.0, 25.0, z * 0.4), 1.7, 1.5, DARK_WOOD)
        m.limb((35.0, 0, z), (30.0, 25.0, z * 0.4), 1.7, 1.5, DARK_WOOD)
    m.limb((19.6, 28.0, 1.0), (10.0, 26.0, 1.0), 2.2, 1.2, DARK_IRON)
    # As duas tábuas, com três dobras de couro entre elas.
    gape = 9.0 + 17.0 * wide
    for step in range(5):
        with m.push((19.0, 28.0, 1.0), (0, 0, -4.0 + gape * step / 4)):
            if step in (0, 4):
                m.box((9.4, 0, 0), (9.6, 0.9, 7.4), timber, round=0.8)
            else:
                m.box((8.8, 0, 0), (8.4, 1.9, 6.0), hide if step % 2 else Material("wine"), round=0.8)
            if step == 4:
                m.limb((17.0, 0.6, 0), (20.4, 2.0, 0), 1.6, 1.5, GOLD)
    # A bigorna no cepo, com o martelo em cima.
    m.push((-24.0, 0, 18.0))
    m.cylinder((0, 5.0, 0), 7.0, 5.0, grain("brown", -0.04), top=6.4, round=0.6)
    m.ring((0, 7.4, 0), 6.6, 0.8, DARK_IRON)
    anvil = Material("iron", gloss=0.6, shift=0.12)
    m.box((0, 11.2, 0), (5.4, 1.3, 3.4), anvil, round=0.6)
    m.box((0, 14.0, 0), (3.0, 2.4, 2.4), anvil, round=0.8)
    m.box((1.4, 18.0, 0), (7.4, 2.2, 3.6), anvil, round=0.7)
    m.limb((-5.0, 18.4, 0), (-12.4, 19.4, 0), 2.2, 0.6, anvil, blend=1)
    m.limb((-1.0, 21.6, 1.0), (9.4, 21.4, 2.4), 1.1, 1.1, grain("wood", 0.08, axis=0))
    m.box((-2.0, 22.4, 0.8), (2.2, 2.2, 3.0), STEEL, round=0.6)
    m.pop()
    # O elmo que acabou de sair da bigorna.
    _cat_helm(m, (28.0, 0, 13.0), 0.94)
    return m


def sparks(image, t):
    """As faíscas que saltam da brasa quando o fole sopra, sem contorno."""
    image = image.copy()
    h, w = image.shape[:2]
    fire = np.array(palette.ramp("fire"), np.uint8)
    for i in range(9):
        age = ((t - 0.66 - (i * 0.37 % 1.0) * 0.16) % 1.0) / 0.34
        if age >= 1.0:
            continue
        way = math.sin(i * 2.4)
        x = int(round(w * 0.36 + way * (5.0 + 17.0 * age)))
        y = int(round(h - 39.0 - (30.0 - 6.0 * abs(way)) * age + 19.0 * age * age))
        if 0 <= x < w and 0 <= y < h:
            image[y, x] = (*fire[5 if age < 0.4 else 4 if age < 0.75 else 3], 255)
    return image


def keep_poster():
    """O cartaz de procurado: a cara do Giorgino e três peixes de recompensa, presos na
    parede com um punhal."""
    m = Model()

    def stained(local, _model, _part):
        x, y = local[:, 0], local[:, 1]
        edge = np.maximum(np.abs(x) / 13.4, np.abs(y) / 18.0)
        blot = np.sin(x * 0.5 + 1.0) * np.sin(y * 0.36 + 0.4) > 0.72
        return {}, (np.where(edge > 0.90, -0.16, 0.0) - np.where(blot, 0.09, 0.0)).astype(np.float32)

    paper = Material("paper", shift=0.04, contrast=0.6, paint=stained)
    m.box((0, 17.6, 0), (13.4, 15.8, 0.8), paper, rot=(0, 0, -3), round=0.4)
    m.limb((-14.2, 32.8, 0.8), (12.6, 34.2, 0.8), 1.4, 1.4, Material("paper", shift=-0.04))
    m.limb((-12.6, 1.6, 0.8), (13.8, 2.4, 0.8), 1.4, 1.4, Material("paper", shift=-0.04))
    ink = {"k": palette.RAMPS["brown"][0]}
    m.stamp((-0.4, 29.4, 1.2), ["kkk.kk.kkkk.kk.kkk", "kkk.kk.kkkk.kk.kkk"], ink, depth=8)
    with m.push((1.0, 17.0, 0.4), scale=0.53):
        giorgino.head(m, (0, 0, 0), eyes=giorgino.TINY, freckled=False)
    # A recompensa: um peixe.
    m.stamp((0.6, 6.0, 1.2), FISH, {"g": palette.RAMPS["orange"][2]}, depth=8)
    for side in (-1, 1):
        m.stamp((0.6 + side * 9.4, 6.0, 1.2), ["kk", "..", "kk"], ink, depth=8)
    # O punhal, cravado no alto.
    m.limb((2.0, 31.0, 1.0), (5.4, 34.8, 6.0), 1.3, 1.9, STEEL)
    m.limb((2.6, 37.2, 6.4), (8.6, 33.2, 6.4), 1.3, 1.3, GOLD)
    m.limb((5.8, 35.4, 6.6), (8.6, 39.0, 8.0), 1.6, 1.5, RED)
    m.ball((9.2, 39.8, 8.4), 2.0, GOLD)
    return m


def war_map(t=0.0):
    """O mapa do reino esticado entre duas lanças, com velas no chão. O desenho dele entra
    depois (charted)."""
    m = Model()
    for side in (-1, 1):
        x = side * 34.0
        m.cylinder((x, 1.8, -2), 5.0, 1.8, DARK_IRON, top=3.4, round=0.6)
        m.limb((x, 2.0, -2), (x, 62.0, -2), 1.7, 1.6, grain("wood", -0.10))
        m.limb((x, 62.0, -2), (x, 73.0, -2), 2.8, 0.5, STEEL)
        m.ring((x, 61.4, -2), 1.8, 1.1, GOLD)
        m.limb((x, 59.6, -1), (x + side * 0.6, 52.0, 0), 2.2, 1.0, RED)
    m.limb((-34.0, 57.4, -1), (34.0, 57.4, -1), 1.5, 1.5, grain("wood", 0.02, axis=0))
    skin = Material("paper", shift=0.0, contrast=0.6)
    m.box((0, 36.0, 0), (31.0, 19.4, 0.8), skin, round=0.4)
    m.box((0, 36.0, 0.4), (28.6, 17.0, 0.8), GLASS)
    for x in (-24.0, -8.0, 8.0, 24.0):
        m.ring((x, 56.8, 0.2), 1.6, 0.9, ROPE, rot=(0, 0, 90))
    for side in (-1, 1):
        m.limb((side * 30.4, 17.4, 0), (side * 33.8, 12.0, -2), 0.8, 0.8, ROPE)
    # Os rolos dos outros mapas e as velas de campanha, coladas na própria cera.
    roll = Material("paper", shift=-0.02)
    for x, y, z, lean in ((-15.0, 3.0, 10.0, 6), (-12.0, 3.0, 16.0, -5), (-13.4, 7.4, 12.6, 2)):
        with m.push((x, y, z), (0, lean, 90)):
            m.cylinder((0, 0, 0), 2.8, 11.0, roll)
            m.cylinder((0, 0, 0), 3.2, 1.2, RED)
            for end in (-1, 1):
                m.cylinder((0, end * 11.0, 0), 1.4, 0.4, HOLLOW)
    for x, z, tall, seed in ((9.0, 10.0, 9.0, 0.0), (15.4, 13.0, 5.0, 0.4), (21.6, 9.0, 12.0, 0.7)):
        m.ball((x, 0.6, z), (5.0, 1.2, 4.0), WAX)
        lit_candle(m, (x, 0.4, z), tall, t, seed, 2.3)
    return m


# As manchas do mapa de guerra: os reinos do planalto, em casas do mundo de chegada.
STAINS = (("ice", 34.0, 3.8, 5.6, 2.9), ("slate", 25.0, 3.8, 3.8, 2.1), ("tan", 15.0, 4.0, 3.8, 2.1), ("purple", 6.0, 4.2, 3.0, 1.9))


def charted(image, t):
    """O mundo de chegada em miniatura, com o rio, a ponte, o lago e um alfinete em cada
    dungeon. O começo do caminho do Giorgino está marcado a sangue."""
    place, top, bottom, left, right = _marked(image, 0, 1, 2)
    h, w = bottom - top, right - left
    y, x = np.mgrid[0:h, 0:w]
    column, row = (x + 0.5) * layout.WIDTH / w, (y + 0.5) * layout.HEIGHT / h
    letters = np.array([list(line) for line in layout.MAP])
    ground = letters[np.minimum(row.astype(int), layout.HEIGHT - 1), np.minimum(column.astype(int), layout.WIDTH - 1)]
    paper, ink, sea = (np.array(palette.ramp(name), np.uint8) for name in ("paper", "brown", "teal"))
    # A luz das velas sobe pelo mapa e respira.
    near = np.hypot((x - w * 0.72) / w, (y - h * 1.1) / h) + 0.03 * math.sin(TAU * t) + 0.015 * math.sin(TAU * 3 * t)
    lit = np.where(near < 0.42, 5, np.where(near < 1.02, 4, 3))
    scene = paper[lit]
    for name, middle, line, wide, tall in STAINS:
        spot = ((column - middle) / wide) ** 2 + ((row - line) / tall) ** 2 < 1 + 0.16 * np.sin(x * 1.7 + y * 2.3)
        scene[spot] = np.array(palette.ramp(name), np.uint8)[np.minimum(lit[spot], 4)]
    water = ground == "~"
    scene[water] = sea[np.clip(lit[water] - 2, 0, 5)]
    shore = water & ~sdf.move(water, 1)
    scene[shore] = ink[1]
    road = np.isin(ground, list(",@S")) & ((x + y) % 3 != 0)
    scene[road] = ink[3]
    cliff = np.abs(row - (layout.CLIFF_ROW + 0.8)) < 0.62
    stairs = (column > layout.STAIR[0]) & (column < layout.STAIR[1])
    scene[cliff & ~stairs] = ink[2]
    scene[(np.abs(row - (layout.CLIFF_ROW + 1.8)) < 0.5) & (x % 3 == 0) & ~stairs] = ink[2]

    def dot(line, across, color):
        if 0 <= line < h and 0 <= across < w:
            scene[line, across] = color

    # As árvores da mata, a tinta.
    for line in range(2, h - 1, 3):
        for across in range(1 + line % 2 * 2, w - 1, 4):
            if ground[line, across] == "#" and not cliff[line, across]:
                for down, over in ((0, 0), (1, -1), (1, 1), (1, 0)):
                    dot(line + down, across + over, ink[2] if (down, over) != (1, 0) else ink[3])
    spot = lambda over, down: (int(down * h / layout.HEIGHT), int(over * w / layout.WIDTH))
    red = np.array(palette.ramp("red"), np.uint8)
    for door, (over, down) in layout.entrances().items():
        if door == layout.HOME:
            continue
        line, across = spot(over, down)
        for up in range(5):
            dot(line - up, across, ink[0])
        for up, long in ((4, 3), (3, 3), (2, 2)):
            for i in range(1, long + 1):
                dot(line - up, across + i, red[4 if up == 4 else 3])
    line, across = spot(19.5, 23.5)
    for a in range(20):
        dot(int(round(line + math.sin(TAU * a / 20) * 3)), int(round(across + math.cos(TAU * a / 20) * 4.4)), red[2])
    for down, over in ((0, 0), (-1, -1), (-1, 1), (0, 1), (0, -1), (1, 0)):
        dot(line + down, across + over, ink[0])
    image = image.copy()
    image[place, :3] = scene[tuple(np.nonzero(place) - np.array([[top], [left]]))]
    return image


def fossil():
    """Laje de pedra com o peixe de outra era, só em espinha, e o musgo em volta."""
    m = Model()
    slab, bone_ = aged("moss_floor", 0.10, "green", 3.0, 0.6), Material("bone", shift=-0.02)
    with m.push((0, 17.0, -1.6)):
        for x, y, wide, tall, lean in ((0, 0, 19.0, 11.4, 0), (-13.0, -1.0, 7.4, 9.6, 8), (13.4, 1.0, 7.0, 9.4, -7), (4.0, 7.0, 9.0, 5.4, 4)):
            m.box((x, y, 0), (wide, tall, 1.6), slab, rot=(0, 0, lean), round=1.2)
        m.ball((0.6, -0.4, 1.4), (18.0, 8.6, 0.9), aged("moss_floor", -0.18, seed=2.0))
    spine = lambda u: (-9.0 + 20.0 * u, 16.4 + math.sin(u * 3.0) * 1.6, 0.8)
    for i in range(8):
        m.limb(spine(i / 8), spine((i + 1) / 8), 1.0, 0.8, bone_)
    for i in range(1, 7):
        x, y, z = spine(i / 7.4)
        tall = 5.6 * math.sin(math.pi * (0.16 + 0.72 * i / 7))
        for side in (-1, 1):
            m.limb((x, y, z), (x + 1.8, y + side * tall, z + 0.4), 0.8, 0.6, bone_)
    m.ball((-12.0, 16.6, 0.6), (5.0, 4.4, 1.6), bone_)
    m.limb((-14.6, 15.0, 1.0), (-17.4, 14.6, 1.0), 1.7, 0.8, bone_, blend=1)
    m.ball((-12.6, 17.6, 2.0), (1.5, 1.4, 0.8), HOLLOW)
    for side in (-1, 1):
        m.limb((10.6, 16.6, 0.8), (16.4, 16.6 + side * 5.4, 0.8), 1.0, 0.8, bone_)
        m.limb((10.6, 16.6, 0.8), (17.0, 16.6 + side * 2.0, 0.8), 0.8, 0.6, bone_)
    moss = [Material("green", shift=shift) for shift in (-0.24, -0.12, 0.0)]
    for i, (x, y, r) in enumerate(((-18.4, 25.0, 3.4), (-13.6, 27.6, 3.8), (-8.0, 28.4, 2.8), (17.4, 8.6, 3.0), (12.6, 6.4, 3.4), (20.4, 12.4, 2.2))):
        m.ball((x, y, 0.6), (r, r * 0.7, 1.4), moss[i % 3], blend=1)
    for i, x in enumerate((-19.0, -15.4, -10.6)):
        for k in range(3 + i % 2):
            m.ball((x + math.sin(k + i) * 0.8, 23.4 - k * 2.6 + i, 1.0), (1.6 - k * 0.2, 1.5, 0.9), moss[(k + i) % 3])
    return m
