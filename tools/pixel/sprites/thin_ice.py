"""O gelo do chão que racha no primeiro pulo e quebra no segundo (ice_hole), e o bloco em que o
Giorgino sai congelado da água (iced).

ice_hole é de uma casa e fica por cima de qualquer chão de gelo, o do lago e o das tábuas do moinho.
Por isso ela não traz a chapa, só o que muda nela: as frestas e os cacos inclinados e, no fim, o
buraco com a água.

A rachadura tem de se ver de longe, porque é o aviso. O gelo já tem rachaduras finas de enfeite, de
um ponto de largura, e a diferença está no miolo moído, que fica branco, e nas frestas largas que
saem dele.
"""

import functools
import math

import numpy as np
from PIL import Image, ImageDraw

from .. import fx, palette, sdf
from ..ground import T, Rng
from ..models import ice
from ..sdf import Material, Model
from ..sheet import Sheet

CELL, FOOT = (T, T), (T // 2, T // 2)
WATER = palette.ramp("water")
# As três rachaduras, a estrela em que a placa se parte e a boca do buraco. Todas escolhidas olhando.
SEEDS, BROKEN, MOUTH = (14, 4, 12), 3, 93
# Os nós de uma fresta, do miolo à ponta: a distância, em pixels, quanto ela varia e quanto a fresta
# entorta ali.
KNOTS = ((2.8, 0.2, 0.35), (8.8, 0.22, 0.28), (15.0, 0.14, 0.22), (19.0, 0.06, 0.16), (23.0, 0.08, 0.10))
# A grossura dela depois dos cacos do miolo, de um nó ao seguinte, e o comprimento de um ramo.
THICK, FORK = (2, 1, 1), 8.0
# Até que nó a rachadura já chegou em cada quadro.
SPREAD = (0.6, 1.6, 3.0, 4.0)
CRACK_TICKS = 2
# O buraco: os cantos da boca dele, a meia largura, em pixels, e quanto ela puxa para o quadrado da
# casa. A cada tantos cantos, um dente de gelo entra na água.
CORNERS, HALF, SQUARE, TOOTH = 17, 21.4, 2.9, 3
# A grossura do gelo, que só se vê na parede do fundo e muda de um lance da boca ao outro.
DEEP = (5, 4, 6, 4, 5, 3)
# O que acontece com um caco a cada quadro desde que ele se soltou: quanto encolheu, quanto virou de
# lado, quanto foi para o meio, quanto desceu, em pixels, e quanto a água já o cobre.
SINKING = ((0.94, 0.88, 0.78, 0.66, 0.52, 0.40), (0.0, 0.10, 0.24, 0.36, 0.44, 0.50), (0.0, 0.05, 0.12, 0.20, 0.27, 0.32), (0, 1, 2, 3, 4, 5), (0.0, 0.0, 0.25, 0.5, 0.72, 0.88))
# O raio do anel de espuma em cada quadro, e o tom dele.
FOAM = ((8.0, 6), (12.0, 6), (15.5, 5), (18.5, 4), (9.0, 4), (14.0, 3))
# As faixas mais claras da água: a linha, de onde a onde, a partir do meio, e o tom.
RIPPLES = ((21, 1, 9, 1), (22, -3, 6, 1), (28, -10, 4, 1), (29, -13, 8, 1), (30, -8, 1, 1), (35, -4, 10, 1), (36, -9, 13, 1), (37, -5, 5, 1), (29, -7, -2, 2), (36, 2, 7, 2))
BREAK_TICKS = 2
RIME, SHARD = Material("ice", shift=0.16, contrast=0.8), Material("ice", shift=0.06, gloss=0.6, contrast=1.1)


def items():
    sheet = Sheet("ice_hole", CELL, FOOT, trim=False, loose=True)
    for i, seed in enumerate(SEEDS):
        sheet.clip(f"crack_{i}", [functools.partial(_cracked, seed, reach) for reach in SPREAD], CRACK_TICKS, False)
    sheet.clip("break", [functools.partial(_broken, step) for step in range(len(FOAM) + 1)], BREAK_TICKS, False)
    iced = Sheet("iced", BLOCK_CELL, BLOCK_FOOT)
    iced.clip("freeze", [functools.partial(_closing, share) for share in CLOSING], ICE_TICKS, False)
    iced.clip("thaw", [_split, *(functools.partial(_burst, step / BURSTING) for step in range(1, BURSTING + 1))], ICE_TICKS, False)
    return [sheet, iced]


@functools.cache
def _star(seed):
    """Os nós das frestas, por volta e por fresta, com o rumo de cada uma."""
    rng = Rng(seed)
    count = 6 + seed % 2
    turns = (np.arange(count) + rng.uniform(-0.26, 0.26, count)) * math.tau / count + rng.uniform(0, math.tau)
    middle, knots = T / 2 + rng.uniform(-1.5, 1.5, 2), []
    for far, loose, sway in KNOTS:
        reach, bent = far * rng.uniform(1 - loose, 1 + loose, count), turns + rng.uniform(-sway, sway, count)
        knots.append(np.clip(middle + np.stack([np.cos(bent), np.sin(bent)], 1) * reach[:, None], 0, T - 1))
    return np.array(knots), turns


class _Page:
    """Uma máscara de uma casa em que se riscam traços e se enchem cacos."""

    def __init__(self):
        self.page = Image.new("L", (T, T))
        self.pen = ImageDraw.Draw(self.page)

    def line(self, a, b, wide):
        self.pen.line([*np.round(a), *np.round(b)], fill=255, width=wide)

    def plate(self, points):
        self.pen.polygon([tuple(np.round(point)) for point in points], fill=255)
        return self

    @property
    def mask(self):
        return np.asarray(self.page) > 0


def _put(image, mask, color, alpha=255):
    image[mask] = (*color, alpha)


def _under(mask, right=0):
    """A máscara um pixel abaixo, sem dar a volta na casa."""
    out = np.zeros_like(mask)
    out[1:, right:] = mask[:-1, : T - right]
    return out


def _grown(mask):
    """A máscara com um pixel a mais de cada lado."""
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def _cracked(seed, reach):
    """A rachadura que já chegou ao nó reach, contado do miolo para as pontas."""
    (knots, turns), rng = _star(seed), Rng(seed + 50)
    count = len(turns)
    near, far = rng.permutation(count), rng.permutation(count)
    image = np.zeros((T, T, 4), np.uint8)
    # O miolo se abre com a rachadura.
    ring = knots[0] + (knots[1] - knots[0]) * min(1.0, reach)
    lines, joints = _Page(), _Page()
    for i in range(count):
        j = (i + 1) % count
        for a in range(1, len(KNOTS) - 1):
            share = np.clip(reach - a, 0, 1)
            if share:
                lines.line(knots[a, i], knots[a, i] + (knots[a + 1, i] - knots[a, i]) * share, THICK[a - 1])
        if reach >= 2:
            # Os cacos de fora ainda são a chapa, só que inclinada para um lado ou para o outro.
            plate = _Page().plate([knots[1, i], knots[2, i], knots[2, j], knots[1, j]]).mask
            _put(image, plate, *((WATER[6], 120), (WATER[0], 90), (WATER[6], 70), (WATER[0], 50))[far[i] % 4])
            if far[i] % 4 != 3:
                lines.line(knots[2, i], knots[2, j], 1)
        if reach >= 3 and near[i] % 2:
            turn = turns[i] + (0.75 if near[i] % 4 == 1 else -0.75)
            lines.line(knots[2, i], np.clip(knots[2, i] + np.array([math.cos(turn), math.sin(turn)]) * FORK, 0, T - 1), 1)
        lines.line(ring[i], ring[j], 1)
        if near[i] % 2:
            joints.line(knots[0, i], knots[0, i] + (ring[i] - knots[0, i]) * (0.95 if near[i] % 4 == 1 else 0.6), 1)
    white = lines.mask
    _put(image, _under(white) | _under(white, 1), WATER[0])
    # Os de dentro ficaram turvos, em volta de um furo por onde já se vê a água.
    for i in range(count):
        j = (i + 1) % count
        _put(image, _Page().plate([knots[0, i], ring[i], ring[j], knots[0, j]]).mask, WATER[(6, 5, 5, 4)[far[i] % 4]])
    _put(image, white, WATER[6])
    _put(image, joints.mask | _Page().plate(knots[0]).mask, WATER[0])
    return image


@functools.cache
def _mouth():
    """Os cantos da boca do buraco, em volta do meio da casa, e o rumo de cada um."""
    rng = Rng(MOUTH)
    turns = (np.arange(CORNERS) + rng.uniform(-0.30, 0.30, CORNERS)) * math.tau / CORNERS
    way = np.stack([np.cos(turns), np.sin(turns)], 1)
    reach = HALF / (np.abs(way) ** SQUARE).sum(1) ** (1 / SQUARE)
    bitten = np.where(np.arange(CORNERS) % TOOTH, rng.uniform(0.0, 0.07, CORNERS), rng.uniform(0.12, 0.26, CORNERS))
    return T / 2 + way * (reach * (1 - bitten))[:, None], turns


def _edge(corners, turn):
    """Onde a boca do buraco cruza este rumo."""
    way = np.array([math.cos(turn), math.sin(turn)])
    for a, b in zip(corners - T / 2, np.roll(corners, -1, 0) - T / 2):
        both = np.array([way, a - b]).T
        if abs(np.linalg.det(both)) > 1e-6:
            far, share = np.linalg.solve(both, a)
            if far > 0 and 0 <= share <= 1:
                return T / 2 + way * far
    raise ValueError(turn)


def _hollow():
    """O buraco aberto: a quina em volta, a parede do gelo no fundo e a água escura. Devolve o desenho e
    onde há água."""
    image = np.zeros((T, T, 4), np.uint8)
    corners, turns = _mouth()
    hole = _Page().plate(corners).mask
    # As rachaduras que ficaram na chapa: saem do pé de cada dente, uma para cada lado.
    lines = _Page()
    for i in range(1, CORNERS, TOOTH):
        turn = turns[i] + (0.5 if i % 2 else -0.4)
        lines.line(corners[i], corners[i] + np.array([math.cos(turn), math.sin(turn)]) * (7 if i % 2 else 4), 1)
    _put(image, _under(lines.mask), WATER[1])
    _put(image, lines.mask, WATER[6])
    rim = _grown(hole) & ~hole
    _put(image, rim, WATER[6])
    _put(image, rim & _under(hole), WATER[5])
    _put(image, hole, WATER[0])
    # A parede: cada lance da boca tem a sua grossura e pega a luz de um jeito.
    y, x = np.mgrid[0:T, 0:T] + 0.5
    lance = (np.arctan2(y - T / 2, x - T / 2)[..., None] > np.arctan2(*(corners - T / 2).T[::-1])).sum(-1)
    depth = np.zeros((T, T), int)
    for step in range(1, max(DEEP) + 1):
        depth[step:] += hole[:-step]
    left = np.array(DEEP)[lance % len(DEEP)] - 1 - depth
    face = hole & (left >= 0)
    for since, tone in enumerate((2, 3, 4, 4, 4, 4)):
        _put(image, face & (left == since), WATER[tone])
    _put(image, face & (left > 1) & (lance % 2 == 1), WATER[5])
    water = hole & ~face
    # A água: funda junto da parede e um pouco mais clara para a frente, em faixas deitadas.
    for row, start, end, tone in RIPPLES:
        band = np.zeros((T, T), bool)
        band[row, T // 2 + start : T // 2 + end] = True
        _put(image, band & water, WATER[tone])
    # Nenhuma fresta chega à beirada da casa, para não parecer cortada nela.
    image[:, [0, -1]] = image[[0, -1]] = 0
    return image, water


def _pieces():
    """Os cacos de fora: entre duas frestas, da beira do miolo até a boca do buraco. Os maiores se
    partem ao meio."""
    knots, turns = _star(BROKEN)
    corners, around = _mouth()
    pieces = []
    for i in range(len(turns)):
        j = (i + 1) % len(turns)
        start, wide = turns[i], (turns[j] - turns[i]) % math.tau
        since = (around - start) % math.tau
        rim = [_edge(corners, start), *(corners[n] for n in np.argsort(since) if since[n] < wide), _edge(corners, start + wide)]
        a, b = knots[1, i], knots[1, j]
        if wide < 0.95:
            pieces.append(np.array([a, *rim, b]))
        else:
            middle, cut = (a + b) / 2, len(rim) // 2
            pieces += [np.array([a, *rim[: cut + 1], middle]), np.array([middle, *rim[cut:], b])]
    return pieces


def _broken(step):
    """A placa partida: os cacos se soltam um depois do outro, viram para dentro e afundam, com um
    anel de espuma que corre até a beira. No fim fica só a água."""
    image, water = _hollow()
    hole = _Page().plate(_mouth()[0]).mask
    y, x = np.mgrid[0:T, 0:T] + 0.5
    for i, piece in enumerate(_pieces() if step < len(FOAM) else ()):
        since = step - (0.0, 0.8, 0.3, 1.1)[i % 4]
        if since >= 5:
            continue
        size, turned, pull, drop, wet = (np.interp(since, range(6), steps) for steps in SINKING)
        middle = piece.mean(0)
        way = (T / 2 - middle) / np.hypot(*(T / 2 - middle))
        off = (piece - middle) * size
        off -= np.outer(off @ way, way) * turned
        mask = _Page().plate(middle + off + (T / 2 - middle) * pull + (0, drop)).mask & (hole if since < 0.5 else water)
        tone = (4, 5, 4, 3)[i % 4]
        side = (_under(mask) | _under(_under(mask))) & hole & ~mask
        top = mask.copy()
        top[1:] &= ~mask[:-1]
        # Quanto mais fundo, mais perto da cor da água.
        for part, light in ((side, 2), (mask, tone), (top, 6)):
            _put(image, part, WATER[round(1 + (light - 1) * (1 - wet))])
    if step < len(FOAM):
        far, tone = FOAM[step]
        away, around = np.hypot(x - T / 2, (y - T / 2 - 1) / 0.86), np.arctan2(y - T / 2, x - T / 2)
        gone = np.sin(around * 3 + step * 1.3) + 0.6 * np.sin(around * 7 + step) > 0.25
        _put(image, (np.abs(away - far) < 0.7) & gone & water, WATER[tone])
    return image


# ------------------------------------------------------------------ o Giorgino congelado

BLOCK_CELL, BLOCK_FOOT = (222, 186), (111, 132)
# Metade do bloco e o meio dele no chão: o corpo cabe inteiro em qualquer dos quatro lados.
BLOCK, GROUND = (37.0, 37.0, 20.0), (1.5, 0.0, 21.0)
# O gelo que escorreu e se juntou no pé: o lugar, a partir do meio do bloco, metade dele e o giro.
SKIRT = (((-30, 3, 12), (13, 8, 10), 20), ((31, 3, 11), (12, 7, 9), 140))
# Quanto cada tom do gelo esconde do que está dentro, do mais escuro ao mais claro.
CLOUDY = np.array((150, 138, 138, 150, 205, 246))
# Até onde o gelo já subiu em cada quadro em que se fecha, e o tamanho das pontas da frente dele.
CLOSING, POINTS = (0.36, 0.74, 1.0), 13.0
# Os cacos do estouro, em colunas e fileiras, a gravidade, em pixels, e os ticks de cada quadro.
COLUMNS, ROWS, FALL, BURSTING, ICE_TICKS = 5, 3, 118.0, 6, 2


@functools.cache
def _block():
    """O bloco inteiro, com o miolo meio transparente, que deixa ver o corpo, e as quinas foscas."""
    m = Model()
    x, y, z = GROUND
    skin = ice.cube(BLOCK, "ice", -0.03, 0.6, 0.8, frost=0.16, creep=5.0)
    m.box((x, y + BLOCK[1], z), BLOCK, skin, rot=(0, -9, 0), round=6.0)
    for at, half, turn in SKIRT:
        m.stone((x + at[0], y + at[1], z + at[2]), half, RIME, (0, turn, 0))
    image = sdf.render(m, BLOCK_CELL, BLOCK_FOOT)
    solid, line = image[..., 3] > 0, (image[..., :3] == palette.rgb(palette.INK)).all(-1)
    tone = np.abs(image[..., None, :3].astype(int) - palette.ramp("ice")).sum(-1).argmin(-1)
    image[..., 3] = np.where(solid, np.where(line, 255, CLOUDY[tone]), 0)
    return image


def _closing(share):
    """O gelo que sobe do chão e se fecha, com a frente em pontas."""
    whole = _block()
    if share == 1.0:
        return whole
    y, x = np.mgrid[0 : BLOCK_CELL[1], 0 : BLOCK_CELL[0]]
    rows = np.nonzero(whole[..., 3].any(1))[0]
    peaks = np.abs((x / 17.0) % 1 - 0.5) * 2 * (0.55 + 0.45 * np.sin(np.floor(x / 17.0) * 2.4))
    front = rows[-1] - (rows[-1] - rows[0]) * share - POINTS * peaks
    image = whole.copy()
    image[(y < front) & (whole[..., 3] > 0)] = 0
    solid = image[..., 3] > 0
    image[solid & (y < front + 3)] = (*palette.ramp("ice")[5], 255)
    image[_grown(solid) & ~solid & (y < front + 1)] = (*palette.rgb(palette.INK), 255)
    return image


def _split():
    """O bloco já todo rachado, um instante antes de estourar."""
    image, rng = _block().copy(), Rng(8)
    solid = image[..., 3] > 0
    page = Image.new("L", BLOCK_CELL)
    pen = ImageDraw.Draw(page)
    middle = np.array(BLOCK_FOOT) + (2, -26)
    for turn in np.arange(9) * math.tau / 9 + rng.uniform(-0.25, 0.25, 9):
        at = middle
        for reach, wide in ((14, 3), (18, 2), (30, 2)):
            turn += rng.uniform(-0.35, 0.35)
            to = at + np.array([math.cos(turn), math.sin(turn)]) * reach
            pen.line([*np.round(at), *np.round(to)], fill=255, width=wide)
            at = to
    lines = np.asarray(page) > 0
    shade = np.roll(lines, (1, 1), (0, 1)) & ~lines & solid
    image[shade] = (*palette.ramp("ice")[1], 255)
    image[lines & solid] = (*palette.ramp("ice")[5], 255)
    return image


def _burst(t):
    """Os cacos no ar com t do estouro. Eles saltam para fora, caem e somem encolhendo."""
    rng, m = Rng(21), Model()
    for i in range(COLUMNS * ROWS):
        column, row = i % COLUMNS, i // COLUMNS
        x = (column / (COLUMNS - 1) - 0.5) * 2 * BLOCK[0] * 0.8 + rng.uniform(-4, 4)
        y = 12.0 + row * 24.0 + rng.uniform(-5, 5)
        flung, up = x * rng.uniform(1.0, 1.7) + rng.uniform(-14, 14), rng.uniform(26, 78)
        size = rng.uniform(0.8, 1.2) * (1 - 0.78 * t**1.6)
        spin, start = rng.uniform(-260, 260, 3), rng.uniform(0, 360, 3)
        high = max(2.0, y + up * t - FALL * t * t)
        at, turned = (GROUND[0] + x + flung * t, high, GROUND[2] + rng.uniform(-8, 8)), tuple(start + spin * t)
        # A cada três, um pedaço grosso e duas pontas: só de pedaços, parecia pedra ou bola de neve.
        if i % 3:
            m.cylinder(at, 5.4 * size, 9.5 * size, SHARD, turned, top=0.3)
        else:
            m.stone(at, np.array([12.0, 7.0, 9.0]) * size, SHARD, turned)
    shards = sdf.render(m, BLOCK_CELL, BLOCK_FOOT)
    mist = fx.puff(BLOCK_CELL, min(1.0, 0.22 + 0.78 * t), 6, "ice", count=9, spread=0.40, big=0.10, low=0.62, center=(BLOCK_FOOT[0] + 2, BLOCK_FOOT[1] - 20))
    return fx.over(mist, shards)
