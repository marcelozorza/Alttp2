"""Os portões trancados: um arco de pedra, da parede de cada dungeon, e duas folhas que
correm para dentro dela. O portão é um objeto em pé nos dois sentidos. De frente a câmera é
a dos outros modelos, e a alvenaria do tema fecha o espaço entre o arco e o topo da parede
(portal). Numa passagem lateral ele aparece quase de quina, com o fundo do chão na medida do
mapa, e por isso tem a mesma perspectiva dos pilares e de quem anda ali. Depois de aberto, o
de lado é só um vão, com a soleira no chão (sill).

As medidas são em pixels da imagem, e View as leva para o modelo.
"""

import math
from functools import lru_cache
from typing import NamedTuple

import numpy as np
from scipy import ndimage

from .. import fx, palette, sdf, sides
from ..ground import per_label
from ..masonry import CAP, INK, cap_texture, colored, finish_face, masonry, tones
from ..sdf import PITCH, Material, Model
from ..themes import THEMES
from .props import grain

SIN, COS = math.sin(PITCH), math.cos(PITCH)
IRON = Material("iron", gloss=0.35, shift=0.02)
DARK_IRON = Material("iron", shift=-0.12)
GOLD = Material("gold", gloss=0.7, shift=0.03)
BRASS = Material("gold", gloss=0.4, shift=-0.10)
SKULL_GOLD = Material("gold", gloss=0.8, shift=0.10)
HOLLOW = Material("nose", shift=-0.4, contrast=0.1)
RED_EYE = Material("red", glow=0.72)
GEM = Material("red", gloss=0.9, shift=0.10)
KEYHOLE = [".kkk.", "kkkkk", "kkkkk", ".kkk.", ".kkk.", "kkkkk", "kkkkk"]
BLACK = {"k": "#120d18"}

T = 48
SIDES = ("front", "west", "east")
# O quadro de todas as peças e onde fica nele o meio da área fechada: de frente, no pé dela,
# e de lado, no centro.
CELL, FOOT = (132, 207), (66, 147)
# Altura do arco na ponta do vão e no meio, e a grossura dele.
SPRING, PEAK, THICK = 43.0, 69.0, 9.0
# Quanto de cada folha já entrou na parede, de um vão de duas casas, em cada quadro.
GONE = (0, 5, 14, 25, 35, 42, 46)
# Quanto o portão de lado, de duas casas, anda de uma ponta à outra. A ponta do norte fica
# na beira da sala, e a do sul passa um pouco da área fechada, para o lado de fora.
SLANT = 60.0
# Para onde vai a sombra no chão, por pixel de altura, e a força dela.
SHADE, SHADE_ALPHA = (0.34, 0.20), 74
# A alvenaria do portão da frente: quanto ela passa do vão, a que altura começa e a do topo.
# A beira do topo é a de uma parede fina, vista do outro lado.
SHOULDER, BELT, CROWN = 12, 36, 96
BRINK = (INK, 3, 3, 2, 1, 1)
# O que sobra do portão de lado aberto: metade da largura da laje e onde ela se parte, de 0 a 1,
# metade da largura da fresta, por dentro, e quanto ela começa abaixo do topo da parede.
SILL, SEAMS, SLOT, SLOT_TOP = 15, (0.36, 0.70), 5, 3


def up(pixels):
    return pixels / COS


def deep(pixels):
    return pixels / SIN


class View(NamedTuple):
    """De onde se olha o portão. along e up dizem quanto um pixel ao longo dele e um de
    altura medem no modelo, body, a grossura do arco, e light, quanto a madeira clareia:
    o portão do oeste dá as costas para a luz."""

    pitch: float
    yaw: float
    along: float
    up: float
    body: float
    light: float


def _slant(tiles):
    return SLANT * (tiles + 2) / 4


def view_of(side, tiles):
    """Um portão na parede do norte, na do oeste ou na do leste da sala."""
    if side == "front":
        return View(PITCH, 0.0, 1.0, 1 / COS, 6.0, 0.0)
    pitch = math.radians(45)
    far, slant = tiles * T / math.sin(pitch), _slant(tiles)
    turn, light = (1, 0.25) if side == "west" else (-1, 0.14)
    return View(pitch, turn * math.degrees(math.atan2(far, slant)), math.hypot(slant, far) / (tiles * T), 1 / math.cos(pitch), 3.8, light)


def _middle(side, tiles):
    """A coluna do quadro em que fica o meio do portão."""
    aside = max(0, _slant(tiles) - T) / 2
    return FOOT[0] + {"front": 0, "west": -aside, "east": aside}[side]


class Gate:
    """As peças de um portão num modelo só."""

    def __init__(self, side, tiles):
        self.view = view_of(side, tiles)
        self.front = side == "front"
        self.half = tiles * T / 2
        self.model = Model()
        self.model.push(rot=(0, self.view.yaw, 0))

    def rise(self, x):
        """A altura do vão a x pixels do meio: um arco baixo, com uma ponta de leve."""
        u = min(1.0, abs(x) / self.half)
        return SPRING + (PEAK - SPRING) * (0.34 * (1 - u) + 0.66 * math.sqrt(1 - u * u))

    def box(self, x, y, z, half, material, round=1.0, turn=0.0):
        """Caixa com o meio em x ao longo do portão e y do chão. A grossura já é do modelo."""
        A, U = self.view.along, self.view.up
        self.model.box((x * A, y * U, z), (half[0] * A, half[1] * U, half[2]), material, rot=(0, 0, turn), round=round)

    # --------------------------------------------------------------- o arco

    def arch(self, theme, boss):
        spec = THEMES[theme]
        ramp, face = spec["w"], spec["face"]
        wide = THICK / 2
        # De lado o batente fica dentro do vão, para não tapar a parede do fundo.
        x = self.half + (wide + 0.5 if self.front else 1.0 - wide)
        trim = GOLD if boss else Material(ramp, shift=0.13)
        for s in (-1, 1):
            self._jamb(s * x, wide, ramp, face)
            for y, high in ((3.0, 3.0), (SPRING - 1.6, 2.4)):
                self.box(s * x, y, 0, (wide + 2, high, self.view.body + 1.5), trim)
        self._curve(ramp, face, boss)
        self._keystone(trim, boss)
        return self.model

    def _jamb(self, x, wide, ramp, face):
        body = self.view.body
        if face == "planks":
            self.box(x, SPRING / 2, 0, (wide + 0.3, SPRING / 2, body), grain(ramp, shift=0.06, axis=1))
            return
        rows = 3
        tall = (SPRING - 10) / rows
        for i in range(rows):
            middle = 6 + (i + 0.5) * tall
            if face == "rock":
                A, U = self.view.along, self.view.up
                stone = Material(ramp, shift=0.06)
                half = (wide + 2.2) * A, tall * 0.70 * U, (wide + 2.2) * A
                self.model.stone((x * A, middle * U, 0), half, stone, rot=(0, 80 * i + 25, 0))
            else:
                self.box(x, middle, -0.6 * (i % 2), (wide + 0.5, tall / 2 - 0.4, body), Material(ramp, shift=0.06), round=1.2)

    def _stretch(self):
        """A curva de um lado do arco, da imposta à ponta, e o quanto se andou nela."""
        A, U = self.view.along, self.view.up
        xs = np.linspace(self.half, 0, 400)
        curve = np.array([(x * A, self.rise(x) * U) for x in xs])
        return curve, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(curve, axis=0).T))])

    def _curve(self, ramp, face, boss):
        """As pedras do arco, em pedaços iguais da curva, ou as vigas dele."""
        curve, long = self._stretch()
        high = THICK * self.view.up * COS / 2
        count = 2 if face == "planks" else round(5 * self.half / T) + (self.half < T)
        marks = np.linspace(0, long[-1] - 5.0 * self.view.along, count + 1)
        at = [np.array([np.interp(mark, long, curve[:, i]) for i in (0, 1)]) for mark in marks]
        for i, (a, b) in enumerate(zip(at, at[1:])):
            run = b - a
            length = np.linalg.norm(run)
            out = np.array([run[1], -run[0]]) / length
            turn = math.degrees(math.atan2(run[1], -run[0]))
            spot = (a + b) / 2 + out * high
            for s in (-1, 1):
                self._voussoir(s, spot, length / 2, high, turn, i, ramp, face)
                if boss and (i % 2 == 1 or count < 4):
                    self._spike(s, spot + out * high, out)

    def _voussoir(self, s, spot, half, high, turn, i, ramp, face):
        at, rot, body = (s * spot[0], spot[1], -0.6 * (i % 2)), (0, 0, -s * turn), self.view.body
        if face == "rock":
            long = half * (1.32 if self.front else 1.5)
            self.model.stone(at, (long, high * 1.32, high * 1.32), Material(ramp, shift=0.07), rot=(70 * i, 0, -s * turn))
        elif face == "planks":
            self.model.box(at, (half + 1.6, high, body), grain(ramp, shift=0.07, axis=0), rot=rot, round=1.0)
        else:
            self.model.box(at, (half + 0.4, high, body), Material(ramp, shift=0.06), rot=rot, round=1.2)

    def _spike(self, s, at, out):
        """Espinho de ouro do portão do chefe, apontado para fora do arco."""
        tilt = math.degrees(math.atan2(out[0], out[1]))
        size = self.view.up * COS
        spot = at + out * 3.4 * size
        self.model.cylinder((s * spot[0], spot[1], 0), 3.6, 4.6 * size, GOLD, rot=(0, 0, -s * tilt), top=0.5, round=0.4)

    def _keystone(self, trim, boss):
        high = THICK * COS / 2
        self.box(0, PEAK + high + 0.4, 0.8, (5.6, high + 2.4, self.view.body + 1), trim, round=1.4)
        if boss:
            A, U = self.view.along, self.view.up
            self.model.ball((0, (PEAK + high + 0.4) * U, self.view.body + 1.6), (3.4 * A, 4.0 * U, 2.6), GEM)
            self.model.cylinder((0, (PEAK + 2 * high + 6.4) * U, 0.8), 4.4, 5.0 * U, GOLD, top=0.5, round=0.4)

    # ------------------------------------------------------------- as folhas

    def leaves(self, boss, gone):
        """As duas folhas, com gone pixels de cada uma já dentro da parede. O que passou da
        parede ou do arco não aparece, e o próprio arco faz sombra nelas."""
        ramp, shift = ("red", -0.06) if boss else ("wood", 0.0)
        woods = [grain(ramp, shift=shift + tone + self.view.light, axis=1) for tone in (0.02, -0.05)]
        count = round(self.half / 12)
        step = self.half / count
        for s in (-1, 1):
            for i in range(count):
                high = self.rise((i + 0.35) * step) + 3
                self.box(s * ((i + 0.5) * step + gone), high / 2, -1, (step / 2 - 0.35, high / 2, 2.6), woods[i % 2], round=1.1)
            self._straps(s, gone, boss)
            seam = self.rise(0) / 2
            self.box(s * (1.2 + gone), 1 + seam, 0.6, (1.3, seam, 2.4), BRASS if boss else DARK_IRON, round=0.5)
            if boss:
                self._skull(s, gone)
            else:
                self._ring(s, 13.0 + gone, 23.0, IRON)
        if not boss and not gone:
            self._lock()
        self.arch("castle", False)
        self.model.ghosts = [m for m in self.model.materials if m.ramp == THEMES["castle"]["w"]]
        self.model.window = self._opening
        return self.model

    def _opening(self, points):
        """Os pontos que não entraram na parede nem no arco. De lado, o relevo das folhas
        também não aparece depois do batente do norte."""
        local = points @ self.model.nodes[1].turn
        x, y = local[..., 0] / self.view.along, local[..., 1] / self.view.up
        u = np.minimum(1.0, np.abs(x) / self.half)
        rise = SPRING + (PEAK - SPRING) * (0.34 * (1 - u) + 0.66 * np.sqrt(1 - u * u))
        inside = y < rise + 4
        if self.front:
            return inside & (np.abs(x) < self.half + 3)
        slope = math.tan(math.radians(self.view.yaw))
        seen = (local[..., 0] + local[..., 2] * slope) / self.view.along
        return inside & (np.abs(x) < self.half - 4) & (math.copysign(1, slope) * seen < self.half + 6)

    def _straps(self, s, gone, boss):
        """Cintas de ferro, da parede quase até a emenda, com a ponta em lança."""
        band = BRASS if boss else IRON
        A, U = self.view.along, self.view.up
        size = U * COS
        near = 13.0 if self.half >= T else 8.0
        for y in (12.0, 38.0):
            self.box(s * ((near + self.half) / 2 + gone), y, 1.4, ((self.half - near) / 2, 2.5, 1.7), band, round=0.8)
            self.model.ball((s * (near + gone) * A, y * U, 1.4), (4.6 * A, 4.4 * size, 1.9), band)
            for x in np.arange(self.half - 5, near + 3, -12):
                self.model.ball((s * (x + gone) * A, y * U, 3.0), 1.5 * size**0.5, GOLD)

    def _ring(self, s, x, y, metal):
        if self.half < T:
            return
        A, U = self.view.along, self.view.up
        self.model.ring((s * x * A, y * U, 3.0), 4.8 * U * COS, 1.25, metal, rot=(90, 0, 0))
        self.model.ball((s * x * A, (y + 5) * U, 2.6), (2.2, 2.0, 1.8), metal)

    def _lock(self):
        """A fechadura de ouro na emenda. De lado ela é grossa e se vira para quem joga."""
        size = self.view.up * COS
        with self.model.push((0, 24.5 * self.view.up, 2.4 if self.front else 5.0), (0, -self.view.yaw * 0.42, 0)):
            self.model.box((0, 0, 0), (8.0 * size, 9.2 * size, 2.6 if self.front else 4.5), GOLD, round=2.4)
            self.model.stamp((0, 0, 4 if self.front else 5), KEYHOLE, BLACK, depth=9)

    def _skull(self, s, gone):
        """Meia caveira de ouro, presa na folha de cada lado: ela se parte quando o portão
        abre. De lado, ela também se vira para quem joga."""
        size = 1.08 * self.view.up * COS
        spot = (s * gone * self.view.along, 31.0 * self.view.up, 2.6)
        with self.model.push(spot, (0, -self.view.yaw * 0.30, 0), size):
            m = self.model
            m.ball((0, 3.4, 0), (14.0, 12.4, 6.6), SKULL_GOLD, half=s)
            m.box((s * 4.2, -8.4, 0.6), (4.2, 5.2, 4.8), SKULL_GOLD, round=1.2, blend=2.0)
            m.ball((s * 9.4, -3.0, 2.0), (4.6, 3.4, 4.0), SKULL_GOLD, blend=2.0)
            m.ball((s * 5.7, 1.2, 6.2), (4.1, 4.5, 2.2), HOLLOW)
            m.ball((s * 5.7, 1.0, 8.0), (1.3, 1.3, 0.9), RED_EYE)
            m.ball((0, -4.4, 6.4), (1.7, 2.2, 1.6), HOLLOW, half=s)
            for x in (1.6, 4.8):
                m.box((s * x, -11.0, 5.2), (0.6, 2.8, 0.9), HOLLOW)


# --------------------------------------------------------------- os desenhos


@lru_cache(maxsize=None)
def frame(theme, boss, side, tiles):
    """O arco de um tema, sem as folhas. O da frente vem dentro da parede dele."""
    gate = Gate(side, tiles)
    arch = sdf.render(gate.arch(theme, boss), CELL, (_middle(side, tiles), FOOT[1]), pitch=gate.view.pitch)
    return fx.over(portal(gate, THEMES[theme]), arch) if side == "front" else arch


def portal(gate, spec):
    """A parede em volta do arco da frente, uma casa mais alta que a comum, com o topo por
    cima. Sem ela, o arco aberto era um aro solto sobre o chão da sala de trás."""
    ramp, wide = spec["w"], round(gate.half) + SHOULDER
    face = finish_face(masonry(spec, spec["seed"] + 211)[0], ramp)
    top = np.concatenate([cap_texture(ramp, spec["seed"] + 30, spec["cap"], spec.get("top", 0.23))[:CAP, : 4 * T], face])
    index = tones(top, ramp)[:, 2 * T - wide : 2 * T + wide]
    for row, tone in enumerate(BRINK + (3, 4, 5, 4, INK)):
        index[row + CAP + 1 - len(BRINK) - 5] = tone
    for row in range(CAP + 1, CAP + 4):
        index[row] = np.maximum(0, index[row] - (2 if row == CAP + 1 else 1))
    index[:, 0] = index[:, -1] = INK
    index[1:, 1] = np.minimum(6, index[1:, 1] + 1)
    index[1:, -2] = np.maximum(0, index[1:, -2] - 1)
    y, x = np.mgrid[0 : CROWN - BELT, -wide:wide] + 0.5
    hollow = (CROWN - y < np.vectorize(gate.rise)(x) + THICK / 2) & (np.abs(x) < gate.half + THICK / 2)
    out = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    wall = colored(index, ramp)
    wall[hollow] = 0
    out[FOOT[1] - CROWN : FOOT[1] - BELT, FOOT[0] - wide : FOOT[0] + wide] = wall
    return out


def sill(theme, tiles):
    """O que fica do portão de lado aberto, rente ao chão: uma laje da pedra do piso com o trilho
    das folhas e, na face da parede do norte, a fresta em que uma delas entrou. A da outra está
    atrás do topo da parede do sul. Nada cruza o vão pelo alto."""
    spec = THEMES[theme]
    long = tiles * T
    out = np.zeros((CELL[1], CELL[0], 4), np.uint8)
    top, middle = FOOT[1] - long // 2, FOOT[0]
    out[top : top + long, middle - SILL : middle + SILL] = colored(_slab(spec, long), spec["f"])
    out[top - sides.FRONT + SLOT_TOP : top, middle - SLOT - 1 : middle + SLOT + 1] = _slot(spec)
    return out


def _slab(spec, long):
    """A laje, em três pedras que não casam com as do piso, na sombra da parede do norte."""
    y, x = np.mgrid[0:long, 0 : 2 * SILL]
    cuts = [round(long * seam) for seam in SEAMS]
    index = 3 - spec.get("dim", 0) // 2 + per_label(np.searchsorted(cuts, y, side="right"), spec["seed"] + 5, -0.7, 0.7)
    index = np.round(index).astype(int) - (y < 6) - (y < 16)
    index = index + (x == 1) - (x == 2 * SILL - 2) + np.isin(y - 1, cuts) - 2 * np.isin(y, cuts)
    # O trilho é um sulco, com a quina da direita na luz.
    index = np.where(x == SILL - 2, index - 1, np.where(x == SILL + 1, index + 1, index))
    index = np.where((x == 0) | (x == 2 * SILL - 1) | (y == long - 1), 0, np.clip(index, 0, 6))
    return np.where((x == SILL - 1) | (x == SILL), INK, index)


def _slot(spec):
    """A fresta, com a beira da folha no fundo dela: a madeira, na sombra, e as duas cintas."""
    y, x = np.mgrid[0 : sides.FRONT - SLOT_TOP, 0 : 2 * SLOT + 2]
    image = colored(np.where(x == 2 * SLOT + 1, 5, INK), spec["w"])
    leaf = (x > 2) & (x < 2 * SLOT) & (y > 2)
    for ramp, here in (("wood", leaf), ("iron", leaf & np.isin(y // 3, (3, 8)))):
        image[here, :3] = np.array(palette.ramp(ramp), np.uint8)[np.where(x < SLOT + 2, 2, 1) - (y < 6)][here]
    return image


@lru_cache(maxsize=None)
def leaves(boss, side, tiles, step):
    """As folhas em cada quadro da abertura."""
    gate = Gate(side, tiles)
    model = gate.leaves(boss, GONE[step] * tiles / 2)
    return sdf.render(model, CELL, (_middle(side, tiles), FOOT[1]), pitch=gate.view.pitch)


def half_of(draw, side, tiles, north):
    """A metade de um portão de lado que fica ao norte, ou a do sul. Cada uma é um objeto
    na camada dos personagens, porque quem atravessa passa entre elas."""
    out = draw().copy()
    right = (side == "west") == north
    middle = int(_middle(side, tiles))
    out[:, :middle] *= not right
    out[:, middle:] *= right
    return out


def _cast(solid, alpha=SHADE_ALPHA):
    """Uma sombra no chão, em dois degraus: o miolo e a beira."""
    core = ndimage.binary_erosion(solid, np.ones((5, 5)), border_value=1)
    out = np.zeros((*solid.shape, 4), np.uint8)
    out[solid] = (*palette.rgb(palette.INK), alpha // 2)
    out[core] = (*palette.rgb(palette.INK), alpha)
    return out


def shadow(side, tiles):
    """A sombra de um portão de lado fechado no chão, com a forma dele."""
    gate = Gate(side, tiles)
    turn = 1 if side == "west" else -1
    lean = turn * _slant(tiles) / (tiles * T)
    y, x = np.mgrid[0 : CELL[1], 0 : CELL[0]] + 0.5
    x, y = x - _middle(side, tiles), y - FOOT[1]
    # Um ponto do portão fica a along do meio, para o norte, e a high do chão.
    high = (x + lean * y) / (SHADE[0] + lean * SHADE[1])
    along = np.abs(high * SHADE[1] - y)
    rise = np.vectorize(gate.rise)(np.minimum(along, gate.half))
    return _cast((high >= 0) & (high < rise + THICK) & (along < gate.half + 1))


def portal_shadow(tiles, shut):
    """A do portão da frente, a partir do pé: a da parede inteira ou, aberto, a do vão."""
    gate = Gate("front", tiles)
    y, x = np.mgrid[0 : CELL[1], 0 : CELL[0]] + 0.5
    x, y = x - FOOT[0], y - FOOT[1]
    high = y / SHADE[1]
    x = x - high * SHADE[0]
    rise = np.vectorize(gate.rise)(np.minimum(np.abs(x), gate.half))
    solid = (high >= 0) & (high < CROWN) & (np.abs(x) < gate.half + SHOULDER)
    return _cast(solid if shut else solid & ((high > rise) | (np.abs(x) > gate.half)))
