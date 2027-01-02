"""O gorila, chefe das ruínas: velho, de costas prateadas e cara escura. Num braço ficou preso o anel
de uma coluna, e no outro, um cipó. As poses dele estão em gorilla_acts.py."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .common import aim, figure, fur, joint, weathered
from .critters import coconut

TAU = math.tau
INK = "#120d18"
# As cores do olho, com o brilho e a sombra dele. De olho fechado, só o risco da pálpebra.
AMBER = {"y": "#ffcf52", "o": "#ff942a", "k": INK}
LID = {"l": "#c49460"}
STRAINED = {"k": "#fbd45e"}


class Hide:
    """Os materiais dele: o pelo dos braços e da cabeça, o do tronco, o das pernas e o da ponta das
    mechas, a pele das mãos, a mais clara do focinho e a da testa. eyes são as cores do olho."""

    def __init__(self, coat, trunk, shade, tip, skin, light, brow, eyes=AMBER):
        self.coat, self.trunk, self.shade, self.tip = coat, trunk, shade, tip
        self.skin, self.light, self.brow, self.eyes = skin, light, brow, eyes

    @classmethod
    def idol(cls, stone, pale, dark):
        """Ele inteiro em pedra."""
        eyes = {"y": palette.RAMPS["gold"][4], "o": palette.RAMPS["gold"][2], "k": palette.RAMPS["moss_wall"][0]}
        return cls(stone, stone, stone, pale, stone, pale, dark, eyes)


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
    # A pálpebra a meio, de quem está sem fôlego ou acaba de acordar.
    "drowsy": ("kkkkkkkk", ".llllllk", ".oykkylk", "..ooooo."),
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
    colors = {"asleep": LID, "drowsy": hide.eyes | {"l": "#70493b"}, "pain": STRAINED}.get(mood, hide.eyes)
    for s in (-1, 1):
        m.stamp((s * 8.2, 2.6, 19.4), STARES[mood], colors, normal=(s * 0.2, 0.10, 1), depth=12, flip=s > 0)


def _maw(m, mood, mouth):
    """A boca aberta. Com sono, as presas não aparecem, e cansado, a língua cai para fora."""
    m.ball((0, -14.6 - mouth * 2.2, 17.4), (11.0, 2.8 + mouth * 3.8, 7.4), MOUTH)
    m.ball((0, -18.4 - mouth * 3.4, 18.4), (6.4, 2.0, 5.6), TONGUE)
    if mood == "drowsy" and mouth > 0.4:
        m.limb((0, -17.0 - mouth * 3.4, 22.0), (0, -25.0 - mouth * 5.0, 24.0), 4.8, 4.0, TONGUE)
    if mood in ("asleep", "drowsy"):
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


def palm(m, hide, at, side, turn=(0, 0, 0), curl=0.0):
    """A mão aberta: a palma olha para +z e os dedos apontam para +y. curl é o quanto eles se
    fecham."""
    with m.push(at, turn):
        m.ball((0, 0, 0), (10.4, 9.6, 5.6), hide.skin)
        for i in range(4):
            x = (i - 1.5) * 5.4
            m.limb((x, 6.0, 0), (x * 1.18, 16.0 - abs(i - 1.5) * 1.4 - curl * 3.0, 1.0 + curl * 9.0), 3.0, 2.5, hide.light)
        m.limb((side * -8.0, -1.0, 2.0), (side * -15.0, 6.0, 4.0 + curl * 6.0), 3.2, 2.6, hide.light)


def _shag(m, hide, a, b, r, count, long=9.0, phase=0.0):
    """Mechas compridas em volta de um membro, que caem para a ponta dele."""
    a, b = np.array(a, float), np.array(b, float)
    way, out, other = _around(a, b)
    for i in range(count):
        spin = (i * 0.381966 + phase) * TAU
        n = out * math.cos(spin) + other * math.sin(spin)
        root = a + (b - a) * (i + 0.5) / count + n * r * 0.7
        tip = root + n * 5.0 + way * long * 0.7 - np.array([0, long * 0.5, 0])
        m.limb(root, tip, 4.6, 0.6, hide.coat if i % 3 else hide.tip, blend=1.5)


def _around(a, b):
    """A direção de a para b e as duas que cruzam com ela."""
    way = (b - a) / np.linalg.norm(b - a)
    out = np.cross(way, [0.0, 0.0, 1.0])
    out /= np.linalg.norm(out)
    return way, out, np.cross(way, out)


def _vine(m, a, b, r=14.6, turns=2.6, leaves=5):
    """Um cipó com folhas enrolado num membro."""
    way, out, other = _around(a, b)
    count = int(turns * 9)
    spins = np.linspace(0.0, turns, count + 1)[:, None] * TAU
    points = a + (b - a) * np.linspace(0.0, 1.0, count + 1)[:, None] + (out * np.cos(spins) + other * np.sin(spins)) * r
    for p, q in zip(points, points[1:]):
        m.limb(p, q, 1.9, 1.9, VINE)
    for i in range(leaves):
        p = points[int((i + 0.6) / leaves * count)]
        off = p - a - way * np.dot(p - a, way)
        off /= np.linalg.norm(off)
        # Uma folha comprida, larga no meio e fina na ponta, com a dobra da nervura.
        with m.push(p, aim(off * 0.7 + way * (0.7 if i % 2 else -0.7), off)):
            for s in (-1, 1):
                m.ball((s * 1.76, 0, 5.0), (2.64, 1.4, 5.2), LEAF_DARK if (s > 0) != (i % 2 == 1) else LEAF, rot=(0, -s * 6, s * 24))


def _cuff(m, a, b):
    """O anel de uma coluna, com os dois frisos, preso no meio de um membro."""
    way = _around(a, b)[0]
    with m.push(a + (b - a) * 0.72, aim(np.cross(way, [0.0, 0.3, 1.0]), way)):
        m.cylinder((0, 0, 0), 18.0, 7.0, STONE, round=1.6)
        for high in (-5.0, 5.0):
            m.cylinder((0, high, 0), 19.6, 1.8, STONE, round=0.8)


def gorilla(pose, hide=FLESH):
    """O corpo dele numa pose (ver gorilla_acts.Pose)."""
    m = figure()
    hips, chest = np.array(pose.hips, float), np.array(pose.chest, float)
    m.ball(hips, (22.0, 19.0, 20.0), hide.trunk)
    m.ball(hips * 0.45 + chest * 0.55, (27.0, 23.0, 23.0), hide.trunk, blend=8)
    with m.push(chest, pose.lean):
        full = 1.0 + 0.05 * pose.breath
        m.ball((0, 0, 0), (33.0 * full, 26.0 * full, 24.0 * full), hide.trunk, blend=8)
        m.ball((0, 5.0, -10.0), (27.0, 21.0, 17.0), hide.trunk, blend=6)
        # A nuca grossa, que sobe das costas até a crista.
        m.ball((0, 15.0, -4.0), (20.0, 14.0, 17.0), hide.trunk, blend=8)
        for s in (-1, 1):
            m.ball((s * 31.0, 7.0, 1.0), (17.0, 16.0, 16.0), hide.coat, blend=5)
            m.ball((s * 12.0, 1.0, 15.0 * full), (14.0, 13.0, 10.0), hide.coat, blend=3)
        trunk = m.here()
    for i, s in enumerate((-1, 1)):
        _arm(m, hide, pose, i, trunk.at + trunk.turn @ (s * 33.0, 4.0, 2.0))
        _leg(m, hide, pose, i, hips + (s * 13.0, -4.0, 3.0))
    with m.push(pose.head, pose.face):
        head(m, hide, pose.mood, pose.mouth)
    if pose.rock:
        chunk(m, pose.rock, (0, 24, 0))
        # O que ainda está enterrado no piso não aparece.
        m.hole = 0.0
    if 0.0 < pose.crumbs < 1.0:
        _crumbs(m, pose.crumbs)
    return m


def _crumbs(m, t):
    """As lascas que saltam do piso quando ele arranca a pedra."""
    for i in range(7):
        way, far = i * 2.4 + 0.4, 18.0 + (8.0 + i * 5 % 13) * (0.4 + t)
        high = (26.0 + i * 7 % 18) * 4 * t * (1 - t)
        m.stone((math.cos(way) * far, high + 2.0, 46.0 + math.sin(way) * far * 0.8), (4.6, 3.4, 4.0), SPLIT, (i * 50, i * 80, 0))


def _arm(m, hide, pose, i, shoulder):
    s, (at, kind, facing, up) = (-1, 1)[i], pose.hands[i]
    far = min(pose.stretch, max(1.0, float(np.linalg.norm(at - shoulder)) / 56.0))
    elbow, wrist = joint(shoulder, at, 27.0 * far, 29.0 * far, pose.elbows[i])
    way = _around(elbow, wrist)[0]
    middle, turn = wrist + way * 7.0, aim(facing, up)
    if kind != "fist":
        # O pelo acaba antes, senão cobre a palma.
        wrist = wrist - way * 8.0
    m.limb(shoulder, elbow, 14.0, 11.5, hide.coat, blend=4)
    m.limb(elbow, wrist, 11.5, 14.5 if kind == "fist" else 12.5, hide.coat, blend=4)
    _shag(m, hide, shoulder, elbow, 14.0, 9, 11.0, 0.31 * i)
    _shag(m, hide, elbow, wrist, 12.5, 11, phase=0.13 * i)
    if kind == "fist":
        fist(m, hide, middle, s, turn)
    else:
        palm(m, hide, middle, s, turn, curl=float(kind == "cup"))
    if kind == "cup":
        for x, y, z in ((-9.0, 2.0, 11.0), (9.0, 4.0, 12.0), (0.0, 15.0, 14.0)):
            coconut(m, middle + turn @ (x, y, z))
    # Num braço, o anel de coluna. No outro, o cipó.
    if i:
        _vine(m, elbow * 0.85 + wrist * 0.15, elbow * 0.08 + wrist * 0.92)
    else:
        _cuff(m, elbow, wrist)


def _leg(m, hide, pose, i, hip):
    """Perna curta, de joelho aberto, e o pé, que tem polegar."""
    s, foot = (-1, 1)[i], np.array(pose.feet[i], float)
    knee, ankle = joint(hip, foot + (0, 7.0, -3.0), 17.0, 16.0, pose.knees[i])
    m.limb(hip, knee, 14.5, 11.5, hide.shade, blend=4)
    m.limb(knee, ankle, 11.0, 9.0, hide.shade, blend=3)
    with m.push(foot, (pose.toes, s * 18.0, 0)):
        m.ball((0, 4.6, 3.0), (8.6, 5.2, 12.0), hide.skin)
        m.ball((0, 1.6, 4.0), (6.4, 3.4, 9.6), hide.light)
        for j in range(4):
            x = j - 1.5
            m.limb((x * 4.2, 4.0, 11.0), (x * 4.6, 3.0, 16.0 - abs(x)), 2.6, 2.3, hide.light)
        m.limb((-s * 7.0, 4.0, 4.0), (-s * 12.0, 3.0, 9.0), 2.8, 2.4, hide.light)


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
