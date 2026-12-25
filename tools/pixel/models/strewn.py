"""O que ficou largado pelo chão de cada dungeon, junto das paredes. São peças baixas, gastas ou
meio enterradas: nenhuma pode parecer coisa que se pega, se quebra, se empurra ou se aciona."""

import math

import numpy as np

from .. import palette
from ..sdf import Material, Model
from .props import GOLD, ROPE, grain, rock

FLOUR = Material("bone", shift=0.16, contrast=0.8)


def _line(m, points, r0, r1, material, blend=0.0):
    """Fio que passa pelos pontos e afina de r0 a r1."""
    last = max(1, len(points) - 1)
    for i, (a, b) in enumerate(zip(points, points[1:])):
        m.limb(a, b, r0 + (r1 - r0) * i / last, r0 + (r1 - r0) * (i + 1) / last, material, blend)


# ------------------------------------------------------------------ moinho


def sieve():
    """Peneira de farinha, caída de lado em cima do monte que ela peneirou."""

    def mesh(local, _model, _part):
        x, z = local[:, 0], local[:, 2]
        thread = ((x + 60) % 3.0 < 1.0) | ((z + 60) % 3.0 < 1.0)
        dust = np.hypot(x + 2.4, z - 3.0) + 0.9 * np.sin(x * 1.7 + z) < 5.0
        return {"bone": dust}, np.where(dust, 0.30, np.where(thread, 0.16, -0.20)).astype(np.float32)

    m = Model()
    m.ball((2, 0.6, 3), (15.5, 2.0, 7.6), FLOUR)
    m.ball((5, 1.6, -2), (9.0, 4.6, 5.0), FLOUR, blend=3)
    with m.push((-1, 9.2, 1), (38, 0, 9)):
        m.cylinder((0, 0.4, 0), 11.4, 0.6, Material("tan", contrast=0.4, paint=mesh))
        m.ring((0, 0.8, 0), 12.2, 2.0, grain("wood", 0.04, axis=1))
        m.ring((0, -1.4, 0), 12.2, 1.9, grain("wood", -0.10, axis=1))
    return m


def fallen_sheaf():
    """Feixe de trigo que tombou, ainda amarrado: a palha curta de um lado e as espigas, em
    leque, do outro."""
    m = Model()
    draw = np.random.default_rng(8)
    straw = [Material("leaf_dry", shift=shift) for shift in (-0.26, -0.15, -0.05)]
    ear = [Material("gold", shift=shift) for shift in (-0.22, -0.10, 0.0)]
    with m.push((-3, 2.6, 0), (0, 12, 0)):
        for i in range(15):
            # De trás para a frente, com o meio do feixe mais alto.
            u = i / 14 * 2 - 1
            up = 3.4 * math.sqrt(max(0.0, 1 - u * u)) * draw.uniform(0.4, 1.0)
            tone = i % 3
            foot = (-17.0 + draw.uniform(-2.0, 2.0), up * 0.9, u * 7.0)
            waist = (-6.0, up * 0.7 + 1.0, u * 3.0)
            top = (8.0 + draw.uniform(-3, 3) - 3 * u * u, up * 1.1 + 0.6, u * 9.0)
            m.limb(foot, waist, 1.3, 1.2, straw[tone])
            m.limb(waist, top, 1.2, 0.8, straw[tone])
            tip = (top[0] + 9.0 - 2.4 * u * u, top[1] + 0.6, u * 14.0)
            m.limb(top, tip, 2.0, 0.7, ear[(i * 2) % 3])
        m.ring((-6.0, 1.4, 0), 3.8, 1.6, ROPE, rot=(0, 0, 90))
        m.limb((-6.0, 1.6, 4.4), (-9.0, -0.6, 8.6), 0.9, 0.7, ROPE)
    return m


def flour_shovel():
    """Pá de padeiro largada no chão, com um punhado de farinha na lâmina."""
    m = Model()
    with m.push((0, 1.4, 0), (0, -17, 0)):
        m.limb((-24, 0.6, 0), (4, 0.6, 0), 1.7, 1.7, grain("wood", 0.02, axis=1))
        m.ball((-24, 0.6, 0), 2.3, grain("wood", 0.06, axis=0))
        m.box((12.6, 0, 0), (9.4, 1.0, 7.6), grain("wood", 0.10, axis=0), round=0.9)
        m.box((12.6, 1.4, 7.2), (8.6, 1.3, 0.9), grain("wood", 0.0, axis=0), round=0.6)
        m.box((12.6, 1.4, -7.2), (8.6, 1.3, 0.9), grain("wood", 0.0, axis=0), round=0.6)
        m.ball((13.6, 1.6, 0), (6.4, 4.6, 5.0), FLOUR)
        m.ball((17.6, 0.8, 2.4), (5.6, 2.2, 3.4), FLOUR, blend=2)
    m.ball((21, 0.0, 12), (6.0, 1.0, 2.6), FLOUR)
    return m


# ------------------------------------------------------------------- pedra


def old_helm():
    """Elmo de um cavaleiro de outro tempo, de viseira em T e penacho murcho e desbotado,
    assentado numa fresta do piso. Vermelho, o penacho parecia coisa de pegar."""
    m = Model()
    rust = Material("iron", shift=-0.06, contrast=0.9, paint=_rusty)
    slit = Material("iron", shift=-0.55, contrast=0.3)
    with m.push((0, 0, 0), (-10, -24, 12)):
        m.ball((0, 7.4, 0), (9.2, 9.0, 9.2), rust)
        m.box((0, 1.4, 0), (8.8, 5.6, 8.6), rust, round=4.0)
        m.box((0, 6.0, 8.2), (6.2, 1.3, 2.2), slit, round=0.5)
        m.box((0, 1.6, 8.6), (1.3, 4.6, 2.0), slit, round=0.4)
        m.limb((0, 16.4, -2.0), (0, 9.4, 9.0), 1.3, 1.3, Material("iron", shift=0.08))
        plume = [(0.6, 16.0, -1.6), (5.0, 19.0, -2.4), (9.6, 17.2, -2.8), (12.8, 12.0, -2.8)]
        for i, r in enumerate((2.3, 2.6, 1.6)):
            m.limb(plume[i], plume[i + 1], 2.0 + 0.3 * i, r, Material("slate", shift=-0.14 - 0.03 * i))
    m.hole = 0.0
    return m


def _rusty(local, _model, _part):
    x, y, z = local.T
    rust = np.sin(x * 0.62 + 1.4) * np.sin(y * 0.55 + z * 0.3) + 0.3 * np.sin(x * 2.1 + y) > 0.52
    return {"brown": rust}, np.where(rust, -0.04, 0.0).astype(np.float32)


# ------------------------------------------------------------------ ruínas


def root_loop():
    """Raiz velha que levantou a laje: sai de uma fresta, faz um arco e volta para baixo."""
    m = Model()
    bark = Material("brown", shift=-0.02)
    moss = Material("green", shift=-0.02)
    arc = [(-17 + 34 * i / 12, 8.6 * math.sin(math.pi * i / 12) - 1.4, 2.4 * math.sin(i * 0.9)) for i in range(13)]
    _line(m, arc, 3.4, 2.1, bark, blend=1.0)
    low = [(-6 + 25 * i / 8, 4.2 * math.sin(math.pi * i / 8) - 1.4, 7.0 + 2.0 * math.sin(i)) for i in range(9)]
    _line(m, low, 2.0, 1.2, bark, blend=1.0)
    for x, y, z, r in ((-8, 7.4, 1.0, 3.0), (-3, 9.0, 0.0, 2.6), (3, 8.6, 0.6, 2.0)):
        m.ball((x, y, z), (r, r * 0.55, r * 0.9), moss, blend=1.0)
    for x, y, z, way in ((8.6, 6.0, 1.0, 1), (11.0, 5.0, 1.6, -1), (-13.0, 4.0, 2.0, -1)):
        m.limb((x, y, z), (x + way * 2.0, y + 5.0, z), 0.7, 0.6, moss)
        m.ball((x + way * 3.0, y + 6.0, z + 0.4), (2.4, 1.5, 1.2), Material("green", shift=0.12), rot=(0, 0, way * 28))
    m.hole = 0.0
    return m


def idol_shard():
    """A cabeça de um ídolo de gato que caiu do alto, enterrada até os bigodes e com musgo."""
    m = Model()
    stone = Material("moss_floor", shift=0.06, contrast=0.9)
    moss = Material("green", shift=-0.18, contrast=0.8)
    ink = {"k": palette.RAMPS["moss_floor"][0], "d": palette.RAMPS["moss_floor"][1]}
    with m.push((-2, 0.4, 0), (0, 0, -14)):
        m.ball((0, 5.0, 0), (11.4, 9.0, 8.4), stone)
        for side, tall in ((-1, 20.0), (1, 15.0)):
            # Uma das orelhas se quebrou.
            m.limb((side * 6.6, 9.6, 0), (side * 9.4, tall, 0), 4.4, 0.9 if side < 0 else 3.2, stone, blend=1)
            m.limb((side * 7.0, 10.6, 2.6), (side * 8.8, tall - 3.6, 1.6), 1.8, 0.5, Material("moss_floor", shift=-0.24))
        for side in (-1, 1):
            m.stamp((side * 4.8, 7.4, 8.4), ["k..k", ".kk."], ink, (side * 0.3, 0.1, 1), depth=8)
        m.stamp((0, 4.0, 8.6), ["kkk", ".k.", "k.k"], ink, (0, 0.1, 1), depth=8)
        m.ball((8.6, 14.0, 0.6), (4.2, 2.4, 4.0), moss, blend=1)
        m.ball((10.6, 8.0, 1.6), (2.4, 5.0, 4.4), moss, blend=1)
    rock(m, (16, 0, 5), 3.4, stone, 23)
    m.hole = 0.0
    return m


# ------------------------------------------------------------------- canil


def _print(local, _model, _part):
    """A folha impressa: o título, a fotografia de um cachorro e as colunas de texto."""
    x, z = local[:, 0], local[:, 2]
    head = (z < -5.4) & (z > -8.6) & (np.abs(x) < 11.0) & ((x + 40) % 3.2 < 2.2)
    photo = (x > -11.0) & (x < -1.0) & (z > -3.6) & (z < 5.4)
    dog = photo & ((np.hypot(x + 6.0, z - 2.6) < 2.8) | (np.hypot(x + 8.6, z + 0.6) < 1.3) | (np.hypot(x + 3.4, z + 0.6) < 1.3))
    text = (((z + 60) % 2.6) < 1.1) & (((x > 1.6) & (x < 11.4) & (z > -3.6)) | ((z > 6.6) & (z < 9.6) & (np.abs(x) < 11.0)))
    fold = np.abs(x - 0.2) < 0.7
    tone = np.where(head, -0.52, np.where(dog, -0.50, np.where(photo, -0.22, np.where(text, -0.24, np.where(fold, -0.12, 0.0)))))
    return {"iron": head | dog}, tone.astype(np.float32)


def newspaper():
    """O jornal que forra o chão do canil, com o canto roído."""
    m = Model()
    sheet = Material("paper", shift=-0.12, contrast=0.6, paint=_print)
    with m.push((0, 0.8, 0), (0, 13, 0)):
        m.box((0, 0, 0), (13.4, 0.5, 10.8), sheet)
        # A folha de baixo, torta, e o canto dobrado.
        m.box((3.0, -0.4, 1.6), (13.0, 0.4, 10.6), Material("paper", shift=-0.26, contrast=0.6), rot=(0, -11, 0))
        m.limb((-12.4, 0.8, 9.6), (-7.0, 0.8, 11.4), 1.2, 0.8, Material("paper", shift=-0.04))
    return m


# As dentadas que comeram o calcanhar do chinelo: lado, comprimento e raio, no plano da sola.
BITES = ((6.2, -11.0, 4.4), (4.0, -7.4, 2.2), (1.6, -10.4, 2.0), (1.4, -13.8, 2.4))


def slipper():
    """Chinelo de dedo largado no canil, com o calcanhar roído. Fechado e de lado, ele parecia
    uma broxa ou uma garrafa. Sem cor viva, que o faria parecer coisa de pegar."""
    m = Model()
    strap = Material("slate", shift=-0.12)
    with m.push((0, 0, 0), (0, -44, 0), 1.16):
        # A palmilha gasta por cima da sola, na mesma forma de pé.
        for inset, y, material in ((0.0, 0.9, Material("slate", shift=-0.20)), (1.1, 2.0, Material("clay", shift=0.05, contrast=0.6))):
            m.ball((0.4, y, 6.4), (6.9 - inset, 1.1, 8.2 - inset), material, blend=3)
            m.ball((-0.2, y, -7.8), (5.4 - inset, 1.1, 6.6 - inset), material, blend=3)
            m.box((0, y, -1.0), (4.9 - inset, 0.9, 6.0), material, round=0.8, blend=3)
        for side in (-1, 1):
            _line(m, [(0.3, 2.8, 9.6), (side * 3.8, 4.4, 4.0), (side * 6.2, 2.0, -2.4)], 1.2, 1.5, strap)
        foot = m.here()

    def whole(points):
        x, _y, z = np.moveaxis(points @ foot.turn / foot.scale, -1, 0)
        return np.all([np.hypot(x - side, z - along) > radius for side, along, radius in BITES], axis=0)

    m.window = whole
    return m


# -------------------------------------------------------------------- mina


def rope_coil():
    """Rolo de corda velha deitado no chão, com a ponta solta. Na cor da terra: clara, ela
    parecia coisa de pegar."""
    m = Model()
    for i, r in enumerate((3.4, 8.0, 12.6)):
        m.ring((0, 1.8, 0), r, 2.1, Material("mine_wall", shift=-0.20 - 0.02 * i, paint=_twist(8 + 6 * i)))
    _line(m, [(11.6, 1.8, 3.0), (16.6, 1.6, 6.4), (21.0, 1.4, 4.4), (24.2, 1.4, 7.0)], 2.0, 1.7, Material("mine_wall", shift=-0.22))
    return m


def _twist(strands):
    """Os fios torcidos de uma volta de corda."""

    def paint(local, _model, _part):
        around = np.arctan2(local[:, 2], local[:, 0]) * strands + np.hypot(local[:, 0], local[:, 2]) * 1.4
        return {}, np.where(np.sin(around) > 0.35, -0.28, 0.0).astype(np.float32)

    return paint


def scree():
    """Cascalho que caiu do teto: lascas baixas, espalhadas."""
    m = Model()
    stone = Material("mine_wall", shift=0.02)
    for i, (x, z, size) in enumerate(((-12, 1, 4.6), (-4, -3, 5.6), (4.6, 2.4, 4.2), (12, -1, 3.4), (-7, 7, 2.6), (15.6, 5, 2.2), (0.4, 8, 2.0))):
        rock(m, (x, 0, z), size, stone, 31 + i)
    return m


# ------------------------------------------------------------------- torre


def star_string(wind=None):
    """Cordão de estrelas de ouro entre dois pregos. wind, de 0 a 1, balança uma depois da
    outra."""
    m = Model()
    drop = lambda x: 27.4 - 5.4 * (1 - (x / 21.5) ** 2)
    spots = [-21.5 + 43.0 * i / 10 for i in range(11)]
    _line(m, [(x, drop(x), 0) for x in spots], 0.8, 0.8, Material("blue", shift=0.02))
    for x in (-21.5, 21.5):
        m.ball((x, 27.6, 0.4), 1.7, GOLD)
    for order, (x, long, size) in enumerate(((-16.0, 7.6, 4.2), (-8.6, 2.6, 3.2), (0.0, 8.4, 5.6), (8.6, 2.6, 3.2), (16.0, 7.6, 4.2))):
        blown = 0.0 if wind is None else math.sin(math.tau * (wind + 0.21 * order)) * 7.0
        with m.push((x, drop(x), 0.4), (0, 0, blown)):
            m.limb((0, 0, 0), (0, -long, 0), 0.6, 0.6, Material("blue", shift=0.10))
            _star(m, (0, -long - size * 0.9, 0.6), size)
    return m


def _star(m, at, size):
    x, y, z = at
    gold = Material("gold", gloss=0.6, shift=0.10)
    for i in range(5):
        a = math.pi / 2 + math.tau * i / 5
        m.limb((x, y, z), (x + math.cos(a) * size, y + math.sin(a) * size, z), size * 0.46, 0.5, gold, blend=0.6)


def laurel_wreath():
    """Guirlanda de louro com frutinhas de ouro e um laço de fita."""
    m = Model()
    leaf = [Material("green", shift=shift) for shift in (-0.10, 0.02, 0.12)]
    cx, cy, radius = 0.0, 19.6, 10.4
    m.ring((cx, cy, 0), radius, 1.3, Material("green", shift=-0.2), rot=(90, 0, 0))
    for side in (-1, 1):
        for i in range(9):
            # As folhas nascem no laço e sobem pelos dois lados até o alto.
            a = -math.pi / 2 + side * (0.28 + i * 0.335)
            tangent = a + side * math.pi / 2
            for row, (out, lean) in enumerate(((1.0, 0.62), (-1.0, 0.50))):
                angle = tangent - side * out * lean
                x, y = cx + math.cos(a) * radius, cy + math.sin(a) * radius
                tip = (x + math.cos(angle) * 6.4, y + math.sin(angle) * 6.4, 1.0 + row * 0.4)
                middle = ((x + tip[0]) / 2, (y + tip[1]) / 2, 1.4)
                m.limb((x, y, 0.8), middle, 0.8, 1.9, leaf[(i + row) % 3], blend=0.4)
                m.limb(middle, tip, 1.9, 0.4, leaf[(i + row) % 3], blend=0.4)
            if i % 3 == 1:
                m.ball((cx + math.cos(a) * (radius + 0.4), cy + math.sin(a) * (radius + 0.4), 3.2), 1.6, GOLD)
    ribbon = Material("purple", shift=0.10)
    for side in (-1, 1):
        m.limb((0, 9.0, 3.0), (side * 6.4, 11.8, 3.0), 1.4, 2.9, ribbon, blend=0.6)
        m.ball((side * 5.6, 11.4, 4.6), (1.7, 1.3, 1.6), Material("purple", shift=-0.16))
        _line(m, [(side * 0.6, 8.6, 3.0), (side * 3.4, 5.4, 3.0), (side * 4.0, 1.6, 2.8)], 1.5, 2.2, ribbon)
    m.ball((0, 9.4, 4.2), (2.3, 2.1, 1.8), Material("purple", shift=0.22))
    return m
