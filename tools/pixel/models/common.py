"""Peças que vários bichos usam: olhos carimbados, braços, pernas e passo."""

import math

import numpy as np
from scipy.spatial import cKDTree

from ..sdf import PITCH, Material, Model, rotation

K, W = "#120d18", "#ffffff"
EYES = {
    "dot": ["kkk", "kwk", "kkk", "kkk"],
    "calm": ["kkk", "wkk", "kkk"],
    "angry_l": ["kk...", ".kkk.", ".wkk.", ".kkk."],
    "angry_r": ["...kk", ".kkk.", ".wkk.", ".kkk."],
    # Olho aceso, para lobo, cobra, morcego e chefes.
    "glare_l": ["kk...", "ykkk.", "yyky.", ".yyy."],
    "glare_r": ["...kk", ".kkky", ".ykyy", ".yyy."],
    "shut": ["kkkk"],
    "hurt_l": ["kk..", "..kk", "kk.."],
    "hurt_r": ["..kk", "kk..", "..kk"],
    "dizzy": [".kkk.", "k...k", "k.k.k", "k..kk", ".kk.."],
    "tired": ["kkkk", ".kk."],
    # Os mesmos olhos para cabeça grande.
    "round": [".kkk.", "kwwkk", "kwkkk", "kkkkk", ".kkk."],
    "cross_l": ["kk....", "kkkkk.", ".wwkk.", ".wkkk.", "..kk.."],
    "cross_r": ["....kk", ".kkkkk", ".kwwk.", ".kwkk.", "..kk.."],
    "fierce_l": ["kk....", "kkkk..", "ykykk.", "yykkk.", ".yyy.."],
    "fierce_r": ["....kk", "..kkkk", ".kkyky", ".kkkyy", "..yyy."],
    "grumpy_l": ["kk.....", ".kkkk..", "...kkk.", ".kwk...", ".kkk...", ".kkk..."],
    "grumpy_r": [".....kk", "..kkkk.", ".kkk...", "...kwk.", "...kkk.", "...kkk."],
    "squint_l": ["kk....", ".kkk..", "...kkk", ".kkk..", "kk...."],
    "squint_r": ["....kk", "..kkk.", "kkk...", "..kkk.", "....kk"],
    "spiral": [".kkkkk.", "k.....k", "k.kkk.k", "k.k.k.k", "k.k..k.", "k..kk..", ".k....."],
    "drowsy": ["kkkkk", "kkkkk", ".yky."],
    # Pálpebra pela metade, caída para fora, de quem está sem fôlego.
    "weary_l": ["...kkk", ".kklll", "klllll", "kkkkkk", ".kykyk", "..yyy."],
    "weary_r": ["kkk...", "lllkk.", "lllllk", "kkkkkk", "kykyk.", ".yyy.."],
    # Um olho só aberto, de quem dorme de guarda.
    "wary_l": ["kkk...", "kyykkk", "yywkyy", "yykkyy", ".yyyy."],
    "wary_r": ["k....k", "kk..kk", ".kkkk."],
    "asleep_l": ["k....k", "kk..kk", ".kkkk."],
    "asleep_r": ["k....k", "kk..kk", ".kkkk."],
    "pain_l": ["kk...", ".kkk.", "...kk", ".kkk.", "kk..."],
    "pain_r": ["...kk", ".kkk.", "kk...", ".kkk.", "...kk"],
}
EYE_COLORS = {"k": K, "w": W, "y": "#fbd45e", "l": "#5d5f7a"}


def eyes(m, x, y, z, mood="dot", colors=None, spread=0.3, rise=0.05, depth=7):
    """Um par de olhos. mood pode ter um desenho para cada lado."""
    colors = dict(EYE_COLORS, **(colors or {}))
    left = EYES.get(mood + "_l") or EYES[mood]
    right = EYES.get(mood + "_r") or EYES[mood]
    m.stamp((-x, y, z), left, colors, (-spread, rise, 1), depth=depth)
    m.stamp((x, y, z), right, colors, (spread, rise, 1), depth=depth)


def moment(t, *values):
    """O valor em t entre os que se seguem a intervalos iguais, de 0 a 1."""
    return float(np.interp(t * (len(values) - 1), range(len(values)), values))


def squash(t):
    """A pancada no chão, com t de 0 a 1: quanto o corpo está amassado. Cheio no choque,
    negativo no rebote, zero ao assentar."""
    return moment(t, 1.0, 0.55, -0.75, -0.25, 0.15, 0.0)


def flap(t):
    """O que pende do corpo (capa, orelha, bochecha) na mesma pancada: sobe com o rebote e
    chega embaixo por último."""
    return moment(t, 0.0, 0.5, 1.0, 0.75, 0.25, 0.0)


def joint(a, b, upper, lower, pole):
    """Cotovelo ou joelho entre a e b, dobrado para pole. Devolve a dobra e a
    ponta, puxada para o alcance."""
    a, b = np.array(a, float), np.array(b, float)
    span = b - a
    length = max(1e-6, float(np.linalg.norm(span)))
    reach = min(length, (upper + lower) * 0.999)
    along = span / length
    b = a + along * reach
    near = (upper**2 - lower**2 + reach**2) / (2 * reach)
    out = np.array(pole, float) - along * float(np.dot(pole, along))
    out /= max(1e-6, float(np.linalg.norm(out)))
    return a + along * near + out * math.sqrt(max(0.0, upper**2 - near**2)), b


def arm(m, shoulder, hand, upper, lower, r, material, pole=(0, -1, -0.5), r2=None, hand_r=None, paw=None, blend=2.0):
    bend, end = joint(shoulder, hand, upper, lower, pole)
    r2 = r2 or r * 0.85
    m.limb(shoulder, bend, r, (r + r2) / 2, material, blend=blend)
    m.limb(bend, end, (r + r2) / 2, r2, material, blend=blend)
    if hand_r:
        m.ball(end, hand_r, paw or material, blend=0 if paw else blend)
    return end


def leg(m, hip, foot, r, material, paw=None, r2=None, foot_size=None, bend=2.4, blend=2.0):
    """Perna com o pé apontado para a frente."""
    r2 = r2 or r * 0.85
    hip, foot = np.array(hip, float), np.array(foot, float)
    middle = (hip + foot) / 2 + np.array([0, 0, bend])
    m.limb(hip, middle, r, (r + r2) / 2, material, blend=blend)
    m.limb(middle, foot, (r + r2) / 2, r2, material, blend=blend)
    size = foot_size or (r * 1.05, r * 0.75, r * 1.45)
    m.ball((foot[0], size[1] + foot[1] - r2 * 0.8, foot[2] + size[2] * 0.45), size, paw or material, blend=0 if paw else 1.5)


def beast_leg(m, side, hip, foot, hide, paw, toe, claw, r=11.0, upper=19.0, lower=17.0, heel=(12.0, -7.0)):
    """Perna de fera: joelho para a frente, calcanhar no ar e dedos no chão."""
    k = r / 11.0
    hip, foot = np.array(hip, float), np.array(foot, float)
    knee, ankle = joint(hip, foot + np.array([0, *heel]), upper, lower, (side * 0.45, 0.2, 1.0))
    m.limb(hip, knee, r, 7.6 * k, hide, blend=3)
    m.limb(knee, ankle, 7.4 * k, 4.8 * k, hide, blend=3)
    m.limb(ankle, foot + np.array([0, 4.0 * k, 0]), 4.8 * k, 5.2 * k, paw, blend=2)
    m.ball(foot + np.array([0, 3.6, 3.0]) * k, (7.4 * k, 4.6 * k, 8.6 * k), paw, blend=2)
    for i in (-1, 0, 1):
        m.ball(foot + np.array([i * 4.2, 2.8, 10.0 - abs(i) * 1.4]) * k, (2.7 * k, 2.6 * k, 3.4 * k), toe)
        m.limb(foot + np.array([i * 4.4, 2.2, 12.4 - abs(i) * 1.4]) * k, foot + np.array([i * 4.8, 1.0, 15.4 - abs(i)]) * k, 1.2, 0.5, claw)


def gait(t, stride=8.0, lift=3.0):
    """Passo de dois pés: (z, altura) do esquerdo e do direito e o balanço."""
    turn = t * math.tau
    s, c = math.sin(turn), math.cos(turn)
    left = (s * stride, max(0.0, c) * lift)
    right = (-s * stride, max(0.0, -c) * lift)
    return left, right, abs(c), s


def footfall(t, stride, lift):
    """Um pé que não escorrega: na metade da passada em que está no chão ele recua por igual,
    como o chão passa, e na outra volta pelo alto. Devolve (z, altura)."""
    t %= 1.0
    z = 2.0 - 4.0 * t if 0.25 < t < 0.75 else math.sin(t * math.tau)
    return z * stride, max(0.0, math.cos(t * math.tau)) * lift


def tread(t, stride, lift):
    """O mesmo que gait, com pés que não escorregam."""
    turn = t * math.tau
    return footfall(t, stride, lift), footfall(t + 0.5, stride, lift), abs(math.cos(turn)), math.sin(turn)


def stripes(ramp, scale=0.7, gate=0.5, drop=0.26, shift=0.0, axis=1, wobble=1.0, contrast=1.0, phase=0.0):
    """Pelo rajado: faixas escuras cruzando um eixo da peça."""

    def paint(local, _model, _part):
        a = local[:, axis]
        b = local[:, (axis + 1) % 3]
        c = local[:, (axis + 2) % 3]
        wave = np.sin(a * scale + np.sin(b * 0.35 + c * 0.2) * wobble + phase)
        return {}, np.where(wave > gate, -drop, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint, contrast=contrast)


def fur(ramp, shift=0.0, amount=0.07, contrast=1.0, gloss=0.0):
    """Pelo: mechas que quebram a borda entre um tom e outro."""

    def paint(local, _model, _part):
        x, y, z = local.T
        a = np.arctan2(x, z)
        tuft = np.sin(a * 7 + np.sin(y * 0.30) * 1.2) * np.sin(y * 0.42 + np.sin(a * 3) * 1.4)
        return {}, (tuft * amount).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint, contrast=contrast, gloss=gloss)


_CELLS = np.random.default_rng(5).uniform(0.0, 120.0, (90, 3)).astype(np.float32)
_NEAR = cKDTree(_CELLS)


def cracked(ramp, shift, gloss=0.2, width=1.5, drop=0.3, contrast=1.0):
    """Pedra ou gelo com rachaduras: a divisa entre células sorteadas, só em
    parte da peça. Seguem a peça, sem escorregar com o passo."""

    def paint(local, _model, part):
        spot = (local + part[:, None] * np.array([31.0, 17.0, 23.0], np.float32) + 600.0) % 120.0
        first = np.full(len(spot), 1e9, np.float32)
        second = first.copy()
        for cell in _CELLS:
            d = np.sqrt(((spot - cell) ** 2).sum(axis=1))
            second = np.minimum(second, np.maximum(d, first))
            first = np.minimum(first, d)
        some = np.sin(spot[:, 0] * 0.11 + spot[:, 2] * 0.07) + np.sin(spot[:, 1] * 0.13) > -0.5
        return {}, np.where((second - first < width) & some, -drop, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, gloss=gloss, paint=paint, contrast=contrast)


def weathered(ramp, shift, contrast=0.92, pores="iron", cracks=0.0, moss=None):
    """Cimento ou pedra velha, sem brilho: cada pedaço entre duas rachaduras num tom, um
    dente em cada encontro delas e poros soltos. cracks é o quanto a fenda escurece, e
    moss, a rampa do musgo que cresce no alto da peça."""

    def paint(local, _model, part):
        own = part[:, None] * np.array([31.0, 17.0, 23.0], np.float32)
        spot = (local + own + 600.0) % 120.0
        far, cell = _NEAR.query(spot, 3)
        first, second, third = far.T
        some = np.sin(spot[:, 0] * 0.11 + spot[:, 2] * 0.07) + np.sin(spot[:, 1] * 0.13) > -0.5
        tone = np.sin(cell[:, 0] * 2.4) * 0.05
        if cracks:
            tone -= np.where((second - first < 1.5) & some, cracks, 0.0)
        tone -= np.where(third - first < 3.4, 0.2, 0.0)
        # Um poro em parte dos cubos de 6 de lado, fora do meio dele.
        cube = np.floor((local + own) / 6.0)
        luck = np.modf(np.abs(np.sin(cube @ np.array([[127.1, 269.5, 419.2], [311.7, 183.3, 371.9], [74.7, 246.1, 124.6]]))) * 43758.5453)[0]
        hole = np.linalg.norm((local + own) / 6.0 - cube - 0.25 - luck * 0.5, axis=1) * 6.0
        pit = (hole < 1.15) & (luck[:, 0] < 0.62)
        tone -= np.where(pit, 0.24, 0.0)
        other = {pores: pit}
        if moss:
            x, y, z = (local + own).T
            damp = np.sin(x * 0.31 + np.sin(z * 0.23) * 1.7) + np.sin(z * 0.37 + np.sin(y * 0.29) * 1.3) + local[:, 1] * 0.16
            other[moss] = damp > 3.1
        return other, tone.astype(np.float32)

    return Material(ramp, shift=shift, paint=paint, contrast=contrast)


def _split(size, *paths):
    """Uma rachadura em pixels, a partir do caminho dela e dos galhos: k é a fenda, mais
    larga no meio do caminho, e w, a beira da direita, que pega luz."""
    width, height = size
    dark = np.zeros((height + 1, width + 2), bool)
    for path in paths:
        steps = [np.linspace(a, b, 24) for a, b in zip(np.array(path[:-1], float), np.array(path[1:], float))]
        points = np.concatenate(steps)
        for i, (x, y) in enumerate(np.round(points).astype(int)):
            dark[y, x] = True
            if 0.15 < i / len(points) < 0.7 and path is paths[0]:
                dark[y, x + 1] = True
    light = np.roll(dark, 1, axis=1) & ~dark
    return tuple("".join("k" if d else "w" if w else "." for d, w in zip(*row)) for row in zip(dark, light))


CRACKS = {
    "tall": _split((18, 34), ((9, 0), (6, 5), (10, 10), (7, 16), (12, 21), (9, 27), (11, 33)), ((10, 10), (15, 13), (16, 18)), ((7, 16), (2, 19), (0, 24))),
    "wide": _split((37, 16), ((0, 4), (6, 7), (11, 4), (18, 9), (24, 7), (30, 11), (35, 10)), ((11, 4), (14, 0)), ((18, 9), (16, 15)), ((24, 7), (28, 2))),
    "middle": _split((15, 24), ((8, 0), (5, 4), (9, 9), (6, 14), (9, 19), (7, 23)), ((9, 9), (13, 12), (14, 16)), ((6, 14), (2, 17), (0, 21))),
    "short": _split((12, 18), ((5, 0), (3, 4), (7, 8), (5, 12), (6, 17)), ((7, 8), (11, 11)), ((3, 4), (0, 7))),
    "tiny": _split((10, 11), ((3, 0), (5, 3), (3, 6), (5, 10)), ((5, 3), (8, 5))),
}


def crack(m, kind, at, normal, colors, flip=False):
    """Uma rachadura funda na superfície da peça, como as da parede que a bomba abre."""
    m.stamp(at, CRACKS[kind], colors, normal=normal, depth=9, flip=flip)


CHIPS = {
    # A luz vem do alto e da esquerda: numa quina lascada, escurece esse lado e acende o outro.
    "big": (".kkkk..", "kkkkww.", "kkkwwww", "kkwwww.", ".wwww.."),
    "small": (".kkk.", "kkwww", "kwww.", ".ww.."),
}


def chip(m, kind, at, normal, colors, flip=False):
    """Uma lasca que se soltou da peça."""
    m.stamp(at, CHIPS[kind], colors, normal=normal, depth=6, flip=flip)


def inside(point, at, rot):
    """O ponto do mundo visto de dentro de push(at, rot)."""
    return rotation(*rot).T @ (np.array(point, float) - np.array(at, float))


def claws(m, at, toward, across, material, count=4, gap=2.8, reach=8.0, r=1.9, fan=1.35):
    """Garras em leque a partir de at, apontadas para toward."""
    at, toward, across = (np.array(v, float) for v in (at, toward, across))
    toward, across = toward / np.linalg.norm(toward), across / np.linalg.norm(across)
    for i in range(count):
        k = (i - (count - 1) / 2) * gap
        m.limb(at + across * k, at + across * k * fan + toward * (reach - abs(k) * 0.3), r, 0.5, material)


def aim(way, up):
    """Giro que aponta z para way e deixa y do lado de up."""
    z = np.array(way, float) / np.linalg.norm(way)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def seen_at(x, y, high, yaw):
    """O ponto do modelo, a high do chão, que a câmera em yaw mostra x para a direita e y para
    baixo do pé dele."""
    return rotation(0, yaw, 0).T @ np.array([x, high, (y + high * math.cos(PITCH)) / math.sin(PITCH)])


def reached(spot, yaw, start, long):
    """O ponto a long de start que a câmera em yaw mostra no mesmo lugar que spot, o mais perto de
    spot que houver: quem aponta para um lugar da tela alcança o lugar sem se esticar. Se nenhum
    chega, devolve o menos longe."""
    sight = rotation(0, yaw, 0).T @ np.array([0, math.sin(PITCH), math.cos(PITCH)])
    off = spot - start
    middle = float(off @ sight)
    spare = math.sqrt(max(0.0, middle**2 - float(off @ off) + long**2))
    return spot + sight * min(spare - middle, -spare - middle, key=abs)


def screen_way(x, y, yaw):
    """A direção do modelo, deitada no plano da tela, que a câmera em yaw mostra indo x para a
    direita e y para baixo."""
    return rotation(0, yaw, 0).T @ np.array([x, -y * math.cos(PITCH), y * math.sin(PITCH)])


def figure(scale=1.0):
    """O modelo de um corpo, no tamanho dele."""
    m = Model()
    m.body = True
    m.push(scale=scale)
    return m
