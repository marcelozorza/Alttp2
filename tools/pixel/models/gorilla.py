"""O gorila, chefe das ruínas: velho, de costas prateadas e cara escura, com a mata crescida nos
ombros e nas costas. Num braço ficou preso o anel de uma coluna, e no outro, um cipó."""

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .common import fur, weathered

INK = "#120d18"
# As cores do olho, com o brilho e a sombra dele. De olho fechado, só o risco da pálpebra.
AMBER = {"y": "#ffcf52", "o": "#ff942a", "k": INK}
LID = {"l": "#c49460"}
STRAINED = {"k": "#fbd45e"}


class Hide:
    """Os materiais dele: o pelo dos braços e da cabeça, o do tronco, o das pernas e o da ponta das
    mechas, a pele das mãos, a mais clara do focinho e a da testa. eyes são as cores do olho, e
    beast diz se ele é de carne: o ídolo de pedra não leva mata nem presas."""

    def __init__(self, coat, trunk, shade, tip, skin, light, brow, eyes=None, beast=True):
        self.coat, self.trunk, self.shade, self.tip = coat, trunk, shade, tip
        self.skin, self.light, self.brow = skin, light, brow
        self.eyes, self.beast = eyes or AMBER, beast

    @classmethod
    def idol(cls, stone, pale, dark):
        """Ele inteiro em pedra."""
        eyes = {"y": palette.RAMPS["gold"][4], "o": palette.RAMPS["gold"][2], "k": palette.RAMPS["moss_wall"][0]}
        return cls(stone, stone, stone, pale, stone, pale, dark, eyes, beast=False)


def _saddled(ramp, shift, silver):
    """O pelo do tronco: mechas, e o dorso prateado do gorila velho, de borda desfiada."""

    def paint(local, point, _part):
        x, y, z = local.T
        around = np.arctan2(x, z)
        tuft = np.sin(around * 7 + np.sin(y * 0.30) * 1.2) * np.sin(y * 0.42 + np.sin(around * 3) * 1.4)
        px, py, pz = point.T
        jag = np.sin(px * 0.55) * 2.4 + np.sin(px * 1.7 + py * 0.3) * 1.8 + tuft * 3.0
        behind = (-pz - 9.0 - np.abs(px) * 0.16) / 7.0
        above = (py - 34.0 + jag) / 9.0
        return {}, (tuft * 0.06 + np.clip(np.minimum(behind, above), 0.0, 1.0) * silver).astype(np.float32)

    return Material(ramp, gloss=0.05, shift=shift, paint=paint, contrast=1.12)


FLESH = Hide(
    fur("iron", -0.13, 0.06, 1.12, 0.05),
    _saddled("iron", -0.13, 0.36),
    fur("iron", -0.21, 0.05, 1.0),
    Material("iron", shift=-0.01, contrast=1.1),
    Material("coat", shift=-0.22, gloss=0.2, contrast=1.0),
    Material("coat", shift=-0.08, gloss=0.2, contrast=0.95),
    Material("coat", shift=-0.20, gloss=0.2, contrast=1.1),
)
MOUTH = Material("red", shift=-0.2, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)


def _clumps(_local, point, _part):
    x, y, z = point.T
    clump = np.sin(x * 0.75 + np.sin(z * 0.6) * 1.4) * np.sin(z * 0.8 + np.sin(y * 0.7) * 1.2)
    return {}, (clump * 0.11).astype(np.float32)


MOSS = Material("green", shift=-0.17, contrast=1.05, paint=_clumps)
LEAF = Material("grass", shift=-0.04, contrast=1.1)
LEAF_DARK = Material("grass", shift=-0.20, contrast=1.1)
VINE = Material("green", shift=-0.14)
STONE = weathered("moss_floor", 0.16, contrast=1.05, pores="moss_wall", cracks=0.3, moss="green")
# A pedra por dentro, que só aparece quando ela se parte.
SPLIT = Material("moss_floor", shift=0.14, contrast=1.25)

STARES = {
    "stern": ("kkk......", "kkkkkk...", ".kyyykkkk", ".oykkyykk", "..oykyyk.", "...ooo..."),
    "asleep": ("l......l", "ll....ll", ".llllll."),
    "pain": ("kkk....", "..kkk..", "....kkk", "..kkk..", "kkk...."),
}


def head(m, hide, mood, mouth):
    """Olha para +z, com a origem no meio do crânio. mouth é quanto a boca abre, de 0 a 1."""
    m.ball((0, 1, -2), (20.0, 19.0, 19.0), hide.coat)
    # A crista alta do gorila velho e as bochechas de pelo comprido.
    m.ball((0, 17.0, -6.0), (11.5, 11.5, 14.0), hide.coat, blend=7)
    for s in (-1, 1):
        m.ball((s * 15.0, -7.0, 0.0), (9.0, 12.5, 10.0), hide.coat, blend=4)
        m.ball((s * 20.6, 1.0, -3.0), (3.4, 5.2, 4.0), hide.skin)
        for k in range(3):
            root, tip = (s * (15.0 + k), -8.0 - k * 4.0, 2.0), (s * (24.0 - k * 2.4), -13.0 - k * 5.0, 4.0)
            m.limb(root, tip, 4.0, 0.6, hide.tip if k == 1 else hide.coat, blend=1.5)
    # A cara nua: a testa em barra, funda por baixo, e o focinho largo.
    m.ball((0, 1.0, 10.0), (15.0, 12.0, 9.4), hide.skin)
    m.limb((-8.0, 9.6, 17.4), (8.0, 9.6, 17.4), 4.8, 4.8, hide.brow, blend=1.5)
    for s in (-1, 1):
        m.limb((s * 8.0, 9.6, 17.4), (s * 15.6, 5.4, 11.4), 4.8, 3.4, hide.brow, blend=2)
        m.ball((s * 12.0, -4.0, 13.0), (4.6, 4.0, 4.0), hide.light, blend=2)
    m.ball((0, -9.0, 14.0), (14.6, 9.4, 10.6), hide.light, blend=2.5)
    m.limb((0, 5.0, 18.0), (0, -3.0, 23.0), 3.2, 4.2, hide.light, blend=2)
    if mouth:
        _maw(m, mood, mouth)
    m.ball((0, -17.0 - mouth * 6.0, 11.6), (12.8, 5.6, 10.4), hide.light, blend=2)
    # As narinas, largas, em coração.
    for s in (-1, 1):
        m.ball((s * 5.0, -4.4, 22.6), (5.0, 4.0, 3.6), hide.light, blend=1.5)
        m.stamp((s * 4.6, -5.4, 26.0), (".kk.", "kkkk", "kkk."), hide.eyes, normal=(s * 0.2, -0.2, 1), depth=9, flip=s > 0)
    if not mouth:
        m.stamp((0, -13.4, 24.4), ("..kkkkkkkkkkkkk..", "kkk...........kkk", "k...............k"), hide.eyes, normal=(0, 0, 1), depth=9)
    colors = {"asleep": LID, "pain": STRAINED}.get(mood, hide.eyes)
    for s in (-1, 1):
        m.stamp((s * 8.2, 2.6, 19.4), STARES[mood], colors, normal=(s * 0.2, 0.10, 1), depth=12, flip=s > 0)


def _maw(m, mood, mouth):
    """A boca aberta. Dormindo, as presas não aparecem."""
    m.ball((0, -14.6 - mouth * 2.2, 17.4), (11.0, 2.8 + mouth * 3.8, 7.4), MOUTH)
    m.ball((0, -18.4 - mouth * 3.4, 18.4), (6.4, 2.0, 5.6), TONGUE)
    if mood == "asleep":
        return
    bare = min(1.0, mouth * 1.4)
    for s in (-1, 1):
        m.limb((s * 7.0, -12.6, 23.6), (s * 6.8, -14.0 - 6.0 * bare, 24.0), 2.4, 0.7, FANG)
        low = -18.0 - mouth * 4.0
        m.limb((s * 6.2, low - 2.0 - mouth * 0.6, 21.6), (s * 6.2, low + 4.0 * bare, 22.6), 2.0, 0.7, FANG)


def fist(m, hide, at, side, turn=(0, 0, 0)):
    """A mão fechada, apoiada nos nós dos dedos."""
    with m.push(at, turn):
        m.ball((0, 1.0, 0), (10.0, 9.0, 10.0), hide.skin)
        for i in range(4):
            x = (i - 1.5) * 4.8
            m.limb((x, 1.0, 7.0), (x, -6.0, 7.4), 3.0, 2.8, hide.light)
        m.limb((-side * 8.0, 3.0, 3.0), (-side * 6.0, -3.0, 9.0), 3.0, 2.6, hide.light)


def chunk(m, at=(0, 0, 0), turn=(0, 0, 0)):
    """O pedaço de ruína que ele atira: uma pedra lascada, com uma ponta de laje e musgo em cima."""
    with m.push(at, turn):
        m.stone((0, 0, 0), (25.0, 19.0, 22.0), STONE)
        m.box((4.0, 15.0, 2.0), (15.0, 7.0, 12.0), STONE, rot=(6, 20, 8), round=1.2)
        for x, z in ((-9, 4), (3, 10), (12, -3), (-2, -8)):
            m.ball((x, 19.0 - abs(x) * 0.3, z), (6.5, 3.6, 6.0), MOSS, blend=2)


# Os cacos em que ele se parte: de onde sai cada um, a partir do meio, e o tamanho.
SHARDS = (
    ((-14, 9, 4), 11), ((3, 13, -3), 12), ((15, 8, 3), 11), ((-16, -4, 6), 12), ((0, 0, 11), 13), ((17, -5, 6), 11),
    ((-7, -10, 10), 10), ((9, -11, 10), 9), ((-4, 5, -12), 10), ((11, 2, -11), 10),
)  # fmt: skip


def crumbled(t):
    """Partido no chão: os cacos se abrem, pulam, assentam e encolhem. t vai de 0 a 1."""
    rng = np.random.default_rng(11)
    m = Model()
    m.hole = 0.0
    size = 1.0 if t < 0.62 else (1.0 - (t - 0.62) / 0.42) ** 0.6
    for i, (start, wide) in enumerate(SHARDS):
        half = np.array([wide * 1.08, wide * rng.uniform(0.56, 0.80), wide * rng.uniform(0.66, 0.92)]) * size
        far = np.array(start) * (1.0 + 2.5 * (1 - (1 - min(1.0, t * 1.5)) ** 2))
        hop = 20.0 + start[1] + (92.0 + 26.0 * rng.uniform(-1, 1)) * t - 230.0 * t * t
        spin = rng.uniform(-260, 260, 3) * min(t, 0.62) + i * 47.0
        at = (far[0], max(hop, half[1] * 0.75), far[2])
        with m.push(at, tuple(spin)):
            m.stone((0, 0, 0), tuple(half), SPLIT)
            if i % 3 == 0:
                m.ball((0, half[1] * 0.8, 0), half * (0.6, 0.35, 0.6), MOSS, blend=2)
    return m
