"""Os cães de guarda: rottweiler de pedra, de gelo e de verdade, e o Cérbero. O
mesmo corpo, com outro material e outra quantidade de cabeças. Todo ponto do
esqueleto fica no espaço do mundo, para as patas ficarem plantadas no chão em
qualquer pose. A pantera (panther.py) anda com as pernas deles."""

import math

import numpy as np

from ..sdf import Material, along, rotation
from ..snap import Snap, sweep, tremble
from .common import chip, claws, crack, cracked, eyes, figure, flap, fur, joint, moment, squash, weathered

TAU = math.tau
MOUTH = Material("red", shift=-0.18, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.16)
NOSE = Material("nose", gloss=0.9)
GOLD = Material("gold", gloss=0.7, shift=0.03)
GLOW = Material("fire", glow=0.72)
CORE = Material("fire", glow=0.92)
# A brasa que vaza pela espinha do Cérbero: o fio aceso e a beira dele, mais frios quanto
# mais longe do peito.
SEAMS = [tuple(Material("fire", glow=glow) for glow in pair) for pair in ((0.72, 0.25), (0.58, 0.25), (0.42, 0.10), (0.25, 0.10))]
COLLAR = Material("red", shift=0.04, gloss=0.3)
# Onde a queixada gira, na cabeça.
HINGE = np.array([0.0, -8.6, 3.0])

# A Sentinela é de cimento: cinza sem cor, fosco e cheio de poros. As placas do Cérbero
# saíram das ruínas onde ele mora: são claras, para se ver de longe no pelo preto, e as
# de cima criaram musgo.
STONE = weathered("cement", 0.0, cracks=0.3)
STONE_CHIP = {"k": "#36343b", "w": "#d4d1ca"}
ICE = cracked("ice", 0.02, 0.8, drop=-0.24, contrast=1.1)
ICICLE = Material("ice", gloss=0.9, shift=0.14)
ARMOR = weathered("moss_floor", 0.23, contrast=1.0, pores="moss_wall")
MOSSY = weathered("moss_floor", 0.23, contrast=1.0, pores="moss_wall", moss="moss_wall")
ARMOR_CRACK = {"k": "#1f2c30", "w": "#f5edcf"}
ARMOR_CHIP = {"k": "#43564f", "w": "#f5edcf"}
BLACK = fur("iron", -0.32, 0.04, 0.9)


def _edged(value, normal, _lit, toward, _point):
    """Visto de costas, o pelo preto ganha uma borda fria do lado da luz, que separa as três
    nucas, as orelhas e os ombros. O lado de que se olha sai das duas normais, a da tela e
    a do modelo. De frente e de lado, nada muda."""
    behind = -np.linalg.lstsq(normal, toward, rcond=None)[0][2, 2]
    if behind < 0.3:
        return {}, value
    edge = np.clip(normal @ np.array([-0.80, 0.60, 0.0], np.float32), 0.0, 1.0) * (1.0 - normal[:, 2])
    # O lombo deitado se vê de raspão inteiro, e não é borda.
    near = (edge > 0.34) & (toward[:, 1] < 0.45)
    return {"steel": near}, np.where(near, np.where(edge > 0.46, 0.58, 0.42), value).astype(np.float32)


# O mesmo pelo, para quem tem três cabeças pretas uma na frente da outra.
BLACK_EDGED = Material("iron", shift=-0.32, paint=BLACK.paint, contrast=0.9, sheen=_edged)
TAN = fur("orange", -0.1, 0.03, 0.9)


class Coat:
    """Os materiais de um cão e a cor do olho. Uma casca leva a cor das rachaduras. A de
    gelo tem pingentes, e a de cimento, lascas. soft é quanto ele é mole, de 0, pedra, a 1,
    bicho: na pancada, a pedra amassa a metade e não balança nada."""

    def __init__(self, body, points, chest, muzzle, eye=None, folded=True, soft=1.0):
        self.body, self.points, self.chest, self.muzzle = body, points, chest, muzzle
        self.eye, self.folded, self.soft = eye or {}, folded, soft
        self.nose, self.cracks, self.icicles, self.chips = NOSE, None, False, None

    @classmethod
    def shell(cls, material, eye, cracks, soft, icicles=False, chips=None):
        """O cão inteiro num material só."""
        coat = cls(material, material, material, material, eye, soft=soft)
        coat.nose, coat.cracks, coat.icicles, coat.chips = material, cracks, icicles, chips
        return coat


COATS = {
    "stone": Coat.shell(STONE, {"y": "#ecfaff", "k": "#1e1c23"}, {"k": "#17151f", "w": "#d4d1ca"}, 0.0, chips=STONE_CHIP),
    "ice": Coat.shell(ICE, {"y": "#ffffff", "k": "#1f3a72"}, {"k": "#5a93c8", "w": "#ffffff"}, 0.7, icicles=True),
    "rottweiler": Coat(BLACK, TAN, TAN, TAN),
    "cerberus": Coat(BLACK_EDGED, TAN, TAN, TAN, {"y": "#f27057"}, folded=False),
}

# O Cérbero é maior que as sentinelas.
SCALE = {"cerberus": 1.1}


def head(m, coat, mood, mouth, press=0.0, hang=0.0, tongue=None, maw=0.0):
    """Cabeça larga, de focinho quadrado e beiço caído. Olha para +z. Na pancada, press é
    quanto ela amassa, e hang, quanto as orelhas, as bochechas e o beiço voam. tongue é
    quanto a língua pende para fora da boca e quanto a ponta dela vai para o lado. maw é a
    boca escancarada, em graus: a queixada gira na junta, no lugar de só descer."""
    m.ball((0, 0, 0), (17.0, 14.4, 15.4), coat.body)
    for side in (-1, 1):
        # Bochecha musculosa, sobrancelha e orelha.
        m.ball((side * (10.4 + hang * 1.6), -5.0 - press + hang * 2.0, 5.0), (7.6, 8.4, 8.4), coat.body, blend=3)
        m.limb((side * 2.6, 7.0, 13.4), (side * 10.6, 8.4, 9.0), 3.0, 2.2, coat.body, blend=2)
        m.ball((side * 5.4, 9.0, 13.0), (2.7, 1.7, 2.0), coat.points)
        if coat.folded:
            # No ar, elas também se deitam para trás.
            with m.push((side * 13.4, 9.4, -3.0), (18 - hang * 30, side * (12 + hang * 36), side * (24 - press * 8 + hang * 86))):
                # A estátua perdeu a ponta de uma orelha.
                short = 3.0 if coat.chips and side > 0 else 0.0
                m.box((side * 1.0, -5.4 + short, 0.6), (3.0, 7.6 - short, 6.0), coat.body, round=2.6, blend=1)
        else:
            # Em pé, elas se deitam para trás no choque e se erguem no rebote.
            with m.push((side * 9.4, 12.0, -3.0), (-8 - press * 24, side * 14, side * (-12 - press * 18))):
                m.cylinder((0, 6.0, 0), 5.8, 9.0, coat.body, top=0.6, round=0.6, blend=2)
                m.cylinder((0, 5.0, 2.1), 3.6, 6.6, coat.points, top=0.4, round=0.4)
        m.ball((side * (5.4 + hang * 1.4), -6.2 + hang * 2.6, 15.8), (6.0, 6.0, 8.6), coat.muzzle, blend=2)
    m.box((0, -3.6, 17.4), (7.8, 5.6, 9.4), coat.muzzle, round=4.4, blend=3)
    m.limb((0, 2.4, 11.0), (0, 0.6, 22.0), 5.0, 4.0, coat.body, blend=2)
    m.ball((0, 0.4, 26.4), (4.8, 3.5, 3.0), coat.nose)
    if maw:
        _maw(m, coat, maw)
    elif tongue:
        _pant(m, coat, mouth * 1.9, *tongue)
    elif mouth:
        gape = mouth * 1.9
        m.ball((0, -10.4 - gape * 0.4, 15.4), (8.0, 2.4 + gape * 0.6, 9.4), MOUTH)
        m.limb((0, -13.0 - gape * 0.9, 6.0), (0, -12.4 - gape, 20.0), 7.0, 5.2, coat.muzzle, blend=2)
        m.ball((0, -11.0 - gape * 0.6, 17.0), (4.4, 1.6, 7.6), TONGUE)
        for side in (-1, 1):
            m.limb((side * 5.6, -9.4, 22.6), (side * 5.4, -14.6, 23.2), 1.8, 0.6, FANG)
            m.limb((side * 5.2, -11.4 - gape, 21.6), (side * 5.4, -7.4 - gape, 22.6), 1.6, 0.5, FANG)
            for z in (19.0, 15.6, 12.2, 8.8):
                m.limb((side * 8.6, -9.6, z), (side * 8.0, -12.6, z), 1.6, 0.8, FANG)
                m.limb((side * 7.4, -11.6 - gape, z - 1.6), (side * 7.8, -9.4 - gape, z - 1.6), 1.4, 0.7, FANG)
    else:
        m.limb((0, -13.0, 6.0), (0, -12.0, 18.6), 7.0, 5.4, coat.muzzle, blend=2)
        m.stamp((0, -10.0, 25.0), ["k....k....k", ".kkkkkkkkk.", "..w.....w.."], {"k": "#120d18", "w": "#fffbec"}, depth=10)
    if coat.cracks:
        crack(m, "short", (-5.0, 13.4, 3.0), (-0.3, 1, 0.4), coat.cracks)
        for side in (-1, 1):
            crack(m, "short", (side * 16.8, -6.0, 3.0), (side, 0, 0.2), coat.cracks, side < 0)
    if coat.chips:
        chip(m, "small", (9.6, 10.6, 8.0), (0.3, 0.6, 1), coat.chips)
        chip(m, "small", (-6.6, -1.6, 24.0), (-0.4, 0.4, 1), coat.chips, True)
        chip(m, "big", (4.0, 12.6, -6.0), (0.1, 1, -0.5), coat.chips)
    eyes(m, 7.8, 3.8, 13.4, mood, coat.eye, spread=0.36, depth=10)
    if coat.icicles:
        chin = -16.6 - mouth * 1.9
        places = [(-4.6, chin, 11.0), (4.6, chin, 11.0), (-2.6, chin - 0.6, 17.6), (3.0, chin - 0.6, 18.6)]
        if maw:
            # Eles pendem da queixada, que girou.
            places = [tuple(HINGE + rotation(maw) @ (np.array(place) - HINGE)) for place in places]
        _drip(m, places, (6.0, 7.6, 8.4, 5.4))


def _maw(m, coat, maw):
    """A boca escancarada de quem vai morder, com as presas de cima e de baixo inteiras."""
    m.ball((0, -9.6, 9.0), (7.6, 3.0 + maw * 0.13, 9.0), MOUTH)
    for side in (-1, 1):
        m.limb((side * 5.6, -8.8, 22.8), (side * 5.2, -17.4, 23.8), 2.5, 0.5, FANG)
        for z in (18.6, 14.8, 11.0):
            m.limb((side * 8.2, -9.4, z), (side * 7.6, -13.4, z), 1.8, 0.7, FANG)
    with m.push(HINGE, (maw, 0, 0)):
        m.limb((0, -4.8, 1.0), (0, -4.2, 16.6), 7.0, 5.2, coat.muzzle, blend=2)
        m.ball((0, -0.8, 11.6), (4.4, 2.0, 8.6), TONGUE)
        for side in (-1, 1):
            m.limb((side * 5.0, -1.4, 18.0), (side * 5.4, 6.4, 19.0), 2.3, 0.5, FANG)
            for z in (13.8, 10.2):
                m.limb((side * 6.8, -1.8, z), (side * 7.2, 2.0, z), 1.7, 0.7, FANG)


def _pant(m, coat, gape, reach, swing):
    """A boca de quem está sem fôlego: o beiço cobre os dentes, o queixo cai e a língua
    passa por cima dele e pende."""
    m.ball((0, -10.4 - gape * 0.5, 13.6), (7.4, 2.4 + gape * 0.7, 8.4), MOUTH)
    m.limb((0, -13.0 - gape * 0.9, 6.0), (0, -12.6 - gape, 14.6), 6.6, 5.0, coat.muzzle, blend=2)
    lip = np.array([0, -9.2 - gape * 0.9, 21.6])
    m.limb((0, -10.0 - gape * 0.6, 12.0), lip, 4.4, 4.2, TONGUE)
    fold = lip + np.array([swing * 0.4, -reach * 0.5, 2.6])
    m.limb(lip, fold, 4.2, 4.0, TONGUE)
    m.limb(fold, lip + np.array([swing, -reach, 2.0]), 4.0, 2.8, TONGUE)


def _tail(m, coat, root, middle, tip):
    """Rabo grosso na raiz e em curva, como um sabre."""
    points = [root * (1 - k) ** 2 + middle * 2 * k * (1 - k) + tip * k**2 for k in np.linspace(0, 1, 5)]
    for a, b, wide in zip(points, points[1:], (5.4, 4.7, 3.9, 3.0)):
        m.limb(a, b, wide, wide - 0.8, coat.body, blend=2)


def _drip(m, places, lengths):
    """Pingentes de gelo pendurados."""
    for (x, y, z), length in zip(places, lengths):
        m.limb((x, y + 2.0, z), (x, y - length, z), 2.0, 0.4, ICICLE)


def _foot(m, coat, joint_at, bend, k=1.0, splay=0.0):
    """A pata, que gira no punho: com bend, os dedos apontam para baixo. Só os dedos e a
    almofada pisam, e joint_at fica acima deles. splay abre os dedos com o peso."""
    with m.push(tuple(joint_at), (bend, 0, 0), k), m.push((0, -7.0, 1.0)):
        m.ball((0, 4.2 - splay * 0.6, 2.4), (6.8 + splay * 1.4, 4.8 - splay * 0.8, 7.4), coat.points, blend=2)
        for side in (-1, 0, 1):
            m.ball((side * (4.4 + splay * 2.4), 3.2 - splay * 0.4, 8.4 - abs(side) * (1.6 + splay)), (2.9, 3.2, 3.8), coat.points, blend=0.6)
        claws(m, (0, 2.0, 10.8), (0, -0.25, 1), (1, 0, 0), CLAW, count=3, gap=4.4 + splay * 2.4, reach=3.6, r=1.2, fan=1.05 + splay * 0.2)


def _front_leg(m, coat, shoulder, paw, bend, back, splay, armor):
    """back é para onde o cotovelo dobra: o rumo da garupa. Com o peso, ele abre."""
    side = np.sign(shoulder[0])
    wrist = np.array(paw, float) + np.array([0, 7.0, -1.0])
    elbow, wrist = joint(shoulder, wrist, 23.0, 21.0, back + np.array([side * (0.25 + splay * 0.6), 0.1, 0]))
    m.limb(shoulder, elbow, 12.0, 9.0, coat.body, blend=4)
    middle = elbow * 0.55 + wrist * 0.45
    m.limb(elbow, middle, 8.6, 6.8, coat.body, blend=2)
    m.limb(middle, wrist, 6.8, 6.0, coat.points, blend=1)
    _foot(m, coat, wrist, bend, splay=splay)
    if armor:
        m.limb(middle + np.array([0, 2.0, 1.4]), wrist + np.array([0, 2.0, 1.4]), 8.6, 7.6, ARMOR)
        cuff = middle + np.array([0, 2.4, 1.4])
        m.limb(cuff, cuff + (wrist - middle) * 0.14, 9.8, 9.2, ARMOR)


def _back_leg(m, coat, hip, paw, hock, bend, armor):
    """Perna de cão: a coxa larga de lado e estreita de frente, o jarrete no alto e só os
    dedos no chão. hock é quanto o osso do pé se ergue: 90 é em pé, e 0, deitado, como
    em quem senta."""
    side = np.sign(hip[0])
    lean = math.radians(hock)
    shin = np.array([0, math.sin(lean), -math.cos(lean)]) * 18.0
    heel = np.array(paw, float) + np.array([0, 6.0, -1.6]) + shin
    # Com o quadril perto do chão, o joelho sobe em vez de ir para a frente.
    low = min(1.0, max(0.0, (34.0 - hip[1]) / 18.0))
    knee, heel = joint(hip, heel, 23.0, 22.0, (side * (0.3 + low * 0.5), 0.1 + low * 0.6, 1.0))
    with m.push(tuple(hip * 0.6 + knee * 0.4), along(knee - hip)):
        m.ball((0, 0, 0), (10.0, 18.0, 13.6), coat.body, blend=7)
    m.limb(hip, knee, 11.0, 7.6, coat.body, blend=5)
    m.limb(knee, heel, 8.0, 4.4, coat.body, blend=3)
    ankle = heel - shin
    m.limb(heel, ankle, 4.5, 4.3, coat.points, blend=1.2)
    if armor:
        m.limb(knee * 0.3 + heel * 0.7, heel * 0.9 + ankle * 0.1, 7.6, 7.0, ARMOR)
    _foot(m, coat, ankle, bend, 0.9)


# A pata que raspa o chão, nos seis quadros de uma volta: onde ela está, da frente para trás, a
# altura e quanto dobra no punho.
PAW_BACK = (9.0, 15.0, 32.0, 42.0, 33.0, 21.0, 9.0)
PAW_LIFT = (0.0, 14.0, 17.0, 2.0, 0.0, 0.0, 0.0)
PAW_BEND = (14.0, 58.0, 36.0, -10.0, 0.0, 8.0, 14.0)
# O que separa as três cabeças do Cérbero: as dos lados ficam mais atrás, e a do meio, mais alta.
LANES = {-1: np.array([-33.0, 0, -8.0]), 0: np.array([0, 9.0, 0]), 1: np.array([33.0, 0, -8.0])}
# Em que quadros do aviso do golpe cada uma bate os queixos (cerberus_snap_warn, em tools/sfx.py).
CLACKS = {-1: (0, 7), 1: (3, 8), 0: (5,)}
# Onde dorme cada cabeça dos lados do Cérbero, com o queixo no chão.
SLEEPER = np.array([4.0, 14.0, 42.0])


def _bites_way(lane, t, yaw):
    """Para onde cada cabeça do Cérbero morde, em graus a partir da frente dele."""
    return lane * 82.0 + (1.0 if yaw > 90.0 else -1.0) * (14.0 + t * 40.0)


def _bites_swing(t, yaw):
    return [90.0 - yaw - _bites_way(lane, t, yaw) for lane in (-1, 0, 1)], yaw < 90.0


# A mordida em quem fica colado neles (ver snap.py).
BITE, BITES = Snap(-15.0, (106.0, 86.0), sweep), Snap(-15.0, (111.0, 86.0), _bites_swing)


def _pose(clip, t, wave, soft, yaw):
    """Garupa, peito, cabeça (a partir do peito), patas e humor de cada pose.
    As patas vão na ordem frente esquerda, frente direita, trás esquerda e trás
    direita. yaw é de onde a câmera o vê, para a mordida, que vira a cabeça para a tela."""
    turn = t * TAU
    p = {
        "rump": np.array([0, 48.0, -32.0]),
        "chest": np.array([0, 50.0, 17.0]),
        "head": np.array([0, 28.0, 30.0]),
        "paws": [(-15.0, 0, 22.0), (15.0, 0, 22.0), (-14.0, 0, -36.0), (14.0, 0, -36.0)],
        # Quanto cada pata dobra no punho, e quanto o osso de cada pé de trás se ergue.
        "bend": [0.0, 0.0, 0.0, 0.0],
        "hocks": [66.0, 66.0],
        "mood": "fierce",
        "mouth": 0.0,
        # A boca escancarada, em graus, e quanto a cabeça incha com ela.
        "maw": 0.0,
        "swell": 1.0,
        "nod": 0.0,
        "roll": 0.0,
        # Para que lado a cabeça se vira, em graus.
        "look": 0.0,
        # Quanto a pancada no chão amassa o corpo, e quanto o que pende dele voa.
        "press": 0.0,
        "hang": 0.0,
        # Quanto as costas sobem quando ele enche o peito, e a língua de fora.
        "heave": 0.0,
        "tongue": None,
        # Com três cabeças, a coleira fica embaixo no pescoço, para os focinhos não a cobrirem.
        "collar": 0.3,
        # O que muda em cada cabeça, para quem tem três.
        "heads": {},
        # Do começo do rabo, o meio e a ponta, a partir da garupa. Erguido e jogado para o
        # lado, para se ler também de costas.
        "tail": [(5.0 + wave * 1.4, 22.0, -34.0), (14.0 + wave * 3.0, 38.0, -22.0)],
    }
    if clip in ("walk", "rouse"):
        turn *= clip == "walk"
        for i, phase in enumerate((0.0, 0.5, 0.5, 0.0)):
            a = turn + phase * TAU
            x, _y, z = p["paws"][i]
            lift, reach = max(0.0, math.cos(a)), math.sin(a)
            p["paws"][i] = (x, lift * 9.0, z + reach * 13.0)
            # No ar, a pata pende. Atrás, o calcanhar sobe antes de ela sair do chão.
            p["bend"][i] = lift * 34.0
            if i > 1:
                p["hocks"][i - 2] = 72.0 - reach * 16.0
        p["chest"][1] += abs(math.cos(turn)) * 2.0
        p["rump"][1] += abs(math.sin(turn)) * 2.0
        p["head"][1] -= abs(math.cos(turn)) * 1.4
        p["mouth"] = 0.7
    elif clip == "slam_windup":
        # Empinado: agachado nas patas de trás, com as da frente penduradas e a cabeça
        # projetada em cima de quem vai apanhar.
        p.update(rump=np.array([0, 42.0, -28.0]), chest=np.array([0, 86.0, 1.0]), head=np.array([0, 29.0, 25.0]), mouth=2.2, nod=8.0)
        p["paws"] = [(-28.0, 90.0 + wave * 3, 32.0), (21.0, 74.0 - wave * 3, 40.0), (-19.0, 0, -24.0), (19.0, 0, -24.0)]
        p["bend"] = [40.0 - wave * 5, 62.0 + wave * 5, 0.0, 0.0]
        p["hocks"] = [62.0, 62.0]
        p["tail"] = [(8.0 + wave * 1.4, -4.0, -40.0), (24.0 + wave * 3.0, 14.0, -40.0)]
    elif clip == "slam":
        # No choque, o peito afunda entre as patas da frente, os dedos se abrem e a boca
        # bate fechada. No rebote, o corpo sobe, a boca se abre e o rabo chicoteia para
        # cima. A pedra, que não cede, treme de um lado para o outro até parar.
        press, hang = squash(t) * (0.5 + soft * 0.5), flap(t) * soft
        dig, loose = max(0.0, press), max(0.0, -press)
        shake = (1.0 - soft) * math.cos(t * 5 * math.pi) * (1.0 - t) * 3.0
        p.update(rump=np.array([shake * 0.6, 54.0 - press * 3.0, -28.0]), chest=np.array([shake, 34.0 - press * 7.0, 20.0 + press * 2.0]))
        p.update(head=np.array([0, 20.0 - press * 3.0, 31.0]), mouth=0.12 if squash(t) > 0.3 else 2.6 + loose * 0.8, nod=-4.0 + press * 12.0)
        heel = loose * soft
        p["paws"] = [(-27.0, heel * 3.0, 34.0), (27.0, heel * 3.0, 34.0), (-16.0, 0, -36.0), (16.0, 0, -36.0)]
        p["bend"] = [heel * 18.0, heel * 18.0, 0.0, 0.0]
        p["hocks"] = [76.0 - dig * 6.0, 76.0 - dig * 6.0]
        p["tail"] = [(5.0, 22.0 - press * 5.0 + hang * 3.0, -34.0), (14.0 + wave * soft * 3.0 - shake * 1.4, 38.0 - press * 9.0 + hang * 7.0, -22.0 - press * 8.0 + hang * 8.0)]
        p["press"], p["hang"] = press, hang
    elif clip == "charge_windup":
        p.update(rump=np.array([0, 46.0, -38.0]), chest=np.array([0, 34.0 + wave, 10.0]), head=np.array([0, 17.0, 32.0]), mouth=1.8 + wave * 0.4)
        p["paws"] = [(-19.0, 0, 34.0), (19.0, 0, 26.0), (-16.0, 0, -42.0), (16.0, 0, -36.0)]
        p["hocks"] = [58.0, 58.0]
    elif clip == "paw":
        # O touro que vai investir: a pata da frente raspa o chão para trás e volta pelo alto.
        # Começa com ela atrás, que é onde a entrada do aviso acaba.
        dig, high = moment(t, *PAW_BACK), moment(t, *PAW_LIFT)
        p.update(rump=np.array([0, 47.0, -38.0]), chest=np.array([1.6, 35.0 + high * 0.24, 9.0 + (dig - 22.0) * 0.12]), head=np.array([-1.6, 14.0 - high * 0.2, 33.0]), mouth=2.0 + wave * 0.4, nod=6.0)
        # De costas, o cotovelo tapava a pata, e a perna parecia um toco: ela raspa mais aberta.
        out = 19.0 + (dig - 9.0) * 0.36 + high * 0.6 if yaw > 90.0 else 19.0
        p["paws"] = [(-out, high, dig), (19.0, 0, 28.0), (-16.0, 0, -42.0), (16.0, 0, -34.0)]
        p["bend"] = [moment(t, *PAW_BEND), 0.0, 0.0, 0.0]
        p["hocks"] = [58.0, 58.0]
    elif clip == "snap_windup":
        # O bote de quem está colado nele: o corpo se encolhe para trás sobre as patas de
        # trás, as da frente se fincam abertas, e a cabeça se arma de lado, escancarada, para
        # a boca aparecer inteira de qualquer lado que ele seja visto.
        look, back = {24.0: (56.0, 1.0), 156.0: (-58.0, 1.0)}.get(yaw, (4.0, 0.0))
        side = math.copysign(back, look)
        p.update(rump=np.array([0, 36.0, -36.0]), chest=np.array([side * 5.0, 50.0, -2.0]))
        shake = tremble(t) * 1.4
        p.update(head=np.array([side * 19.0, 31.0 + shake, 17.0 - back * 3.0 - t * 3.0]), look=look, nod=-20.0 - t * 5.0, maw=64.0 + t * 6.0, swell=1.18)
        p["paws"] = [(-25.0, 0, 30.0), (25.0, 0, 30.0), (-20.0, 0, -34.0), (20.0, 0, -34.0)]
        p["hocks"] = [40.0, 40.0]
        p["tail"] = [(3.0, 12.0, -38.0), (8.0, 10.0, -54.0)]
    elif clip == "snap":
        # O bote: o corpo todo se atira, e as presas batem fechadas.
        look, far = {24.0: (-30.0 - t * 36.0, 40.0), 156.0: (30.0 + t * 34.0, 26.0)}.get(yaw, (0.0, 12.0))
        away = np.array([0, 0, far])
        p.update(rump=np.array([0, 50.0, -28.0]) + away, chest=np.array([0, 42.0, 24.0]) + away)
        p.update(head=np.array([math.sin(math.radians(look)) * 24.0, 6.0, 40.0]), look=look, nod=8.0, mouth=0.12)
        p["paws"] = [(-20.0, 0, 44.0 + far), (22.0, 0, 34.0 + far), (-15.0, 0, -46.0 + far * 0.6), (15.0, 0, -40.0 + far * 0.6)]
        p["bend"] = [0.0, 0.0, 20.0, 20.0]
        p["hocks"] = [84.0, 84.0]
        p["tail"] = [(3.0, 14.0, -36.0), (9.0, 20.0, -50.0)]
    elif clip == "charge":
        # Galope: estica no ar e recolhe as quatro patas sob o corpo.
        reach = math.cos(turn)
        p["rump"][1], p["chest"][1] = 46.0 + reach * 4.0 - wave * 3.0, 48.0 + reach * 4.0 + wave * 3.0
        p.update(head=np.array([0, 20.0, 34.0]), mouth=1.6)
        p["paws"] = []
        for i, late in enumerate((0.0, 0.5, 0.2, -0.3)):
            r = math.cos(turn + late)
            side = -1 if i % 2 == 0 else 1
            low = max(0.0, r) * 15.0 + 4.0 * (1 - abs(r))
            p["paws"].append((side * 13.0, low, (27.0 + r * 28.0) if i < 2 else (-34.0 - r * 30.0)))
            # Esticada para trás, a sola olha para o céu. Recolhida, o punho dobra.
            p["bend"][i] = 14.0 - r * 26.0 if i < 2 else 26.0 + r * 40.0
            if i > 1:
                p["hocks"][i - 2] = 92.0 + r * 44.0
        p["tail"] = [(4.0, 17.0 - wave * 2.0, -36.0), (12.0, 20.0 - wave * 5.0, -47.0)]
    elif clip == "spent":
        # Sem fôlego, que é a hora de bater: ele desaba sobre os cotovelos, a cabeça pende e
        # as costas arfam. A língua balança atrasada.
        late = math.sin(turn - 1.1)
        p.update(rump=np.array([0, 20.0, -28.0]), chest=np.array([0, 31.0 + wave * 2.0, 8.0]), head=np.array([0, 9.0 - wave * 1.4, 29.0]), nod=7.0 + wave * 2.0)
        p.update(mood="weary", mouth=2.0 + wave * 0.5, heave=0.6 + wave * 2.2, tongue=(10.0 + wave * 1.4, late * 2.6))
        p["paws"] = [(-22.0, 0, 34.0), (22.0, 0, 29.0), (-28.0, 0, -8.0), (28.0, 0, -8.0)]
        p["hocks"] = [4.0, 4.0]
        # Estirado atrás, no chão: escondido na coxa, a garupa redonda parecia a de um urso.
        p["tail"] = [(1.0, -15.0, -35.0), (13.0 + late * 1.6, -15.0 + max(0.0, late) * 2.0, -51.0)]
    elif clip == "sit":
        # Sentado, de peito erguido, como a estátua que guarda uma porta.
        p.update(rump=np.array([0, 20.0, -20.0]), chest=np.array([0, 50.0, 6.0]), head=np.array([0, 32.0, 20.0]), mood="asleep", nod=2.0)
        p["paws"] = [(-11.0, 0, 20.0), (11.0, 0, 20.0), (-23.0, 0, 6.0), (23.0, 0, 6.0)]
        p["hocks"] = [4.0, 4.0]
        p["tail"] = [(-12.0, -13.0, -22.0), (-30.0, -15.0, -12.0)]
    elif clip == "guard":
        # Deitado como uma esfinge, com as patas da frente juntas.
        p.update(rump=np.array([0, 19.0, -30.0]), chest=np.array([0, 25.0 + wave * 1.4, 8.0]))
        p["paws"] = [(-14.0, 0, 42.0), (14.0, 0, 42.0), (-27.0, 0, -8.0), (27.0, 0, -8.0)]
        p["hocks"] = [4.0, 4.0]
        p["tail"] = [(-15.0, -7.0, -22.0), (-30.0, -14.0, -13.0)]
    elif clip == "reel":
        # O golpe que o derrota: o peito sobe, e a cabeça vai para trás.
        p.update(rump=np.array([0, 42.0, -34.0]), chest=np.array([0, 62.0, 6.0]), head=np.array([0, 35.0, 15.0]), mood="pain", mouth=2.4, nod=-22.0)
        p["paws"] = [(-23.0, 18.0, 32.0), (23.0, 27.0, 29.0), (-18.0, 0, -34.0), (18.0, 0, -40.0)]
        p["bend"] = [36.0, 48.0, 0.0, 0.0]
        p["tail"] = [(7.0, 6.0, -29.0), (17.0, 14.0, -40.0)]
    elif clip == "fallen":
        # De bruços, de patas abertas, com o queixo no chão.
        p.update(rump=np.array([0, 16.0, -30.0]), chest=np.array([0, 17.0, 13.0]), head=np.array([0, 0.0, 32.0]), mood="spiral", mouth=1.0, nod=-12.0)
        p["paws"] = [(-37.0, 0, 30.0), (37.0, 0, 24.0), (-35.0, 0, -18.0), (35.0, 0, -24.0)]
        p["hocks"] = [2.0, 2.0]
        p["tail"] = [(10.0, -6.0, -29.0), (24.0, -11.0, -36.0)]
    return p


def _three(p, clip, t, wave, yaw):
    """O papel de cada cabeça do Cérbero quando as três não fazem a mesma coisa. head é o
    lugar dela a partir do peito, fora o que as separa."""
    if clip == "spent":
        # A do meio arfa. A da esquerda larga o queixo no chão, ao lado da pata, e a outra
        # cochila: vai caindo e se assusta.
        p["paws"][0] = (-13.0, 0, 36.0)
        # O rabo se recolhe na coxa: com três cabeças, ninguém o toma por urso.
        p["tail"] = [(12.0, -13.0, -24.0), (28.0 + wave * 1.4, -15.0, -20.0)]
        doze = (t / 0.72) ** 2 if t < 0.72 else 0.0
        jolt = 1.0 if t >= 0.72 else 0.0
        p["heads"] = {
            0: {"head": np.array([0, 13.0 - wave * 1.4, 24.0]), "nod": 5.0 + wave * 2.0, "collar": 0.8},
            -1: {"head": np.array([-5.0, 14.0 - p["chest"][1], 34.0]), "mood": "weary", "mouth": 0.0, "nod": -4.0, "roll": 10.0, "tongue": None},
            1: {"head": np.array([4.0, 13.0 - doze * 15.0 + jolt * 3.0, 27.0]), "mood": "round" if jolt else "asleep", "mouth": 0.0, "nod": 2.0 + doze * 18.0 - jolt * 8.0, "roll": -8.0 - doze * 10.0, "tongue": None},
        }
    elif clip == "guard":
        asleep = {"mood": "asleep", "nod": -6.0}
        p["heads"] = {
            0: {"head": np.array([0, 17.0 + wave * 0.6, 22.0]), "mood": "wary", "nod": 3.0},
            -1: {"head": SLEEPER * (-1, 1, 1) - p["chest"], "roll": 7.0, **asleep},
            1: {"head": SLEEPER - p["chest"], "roll": -7.0, **asleep},
        }
    elif clip == "rouse":
        # A do meio sobe primeiro e cutuca a da esquerda, que acorda num susto. A da direita
        # vem por último, no meio de um bocejo.
        lying, rise = _pose("guard", 0.0, 0.0, 1.0, yaw), moment(t, 0.0, 0.05, 0.18, 0.42, 0.74, 1.06, 1.03)
        for part in ("rump", "chest", "paws", "bend", "hocks", "tail"):
            low, high = np.array(lying[part], float), np.array(p[part], float)
            p[part] = low + (high - low) * rise
        place = p["chest"] + p["head"]

        def waking(low, share, **more):
            return {"head": low + (place - low) * share - p["chest"], **more}

        first = np.array([0, 17.0, 22.0]) + lying["chest"] + (0, moment(t, 5.0, 13.0, 15.0, 9.0, 3.0, 0.0, 0.0), 0)
        startled, yawn = "round" if 0.4 < t < 0.6 else "fierce" if t > 0.5 else "asleep", moment(t, 0.0, 0.0, 0.0, 0.3, 1.0, 0.9, 0.2)
        p["heads"] = {
            0: waking(first + (moment(t, 0, 0, -9.0, -4.0, 0, 0, 0), 0, 0), moment(t, 0.0, 0.0, 0.1, 0.4, 0.8, 1.05, 1.0), mood="fierce", mouth=moment(t, 0.0, 0.5, 1.8, 1.2, 0.8, 0.7, 0.7), roll=moment(t, 0, 0, 12.0, 5.0, 0, 0, 0)),
            -1: waking(SLEEPER * (-1, 1, 1), moment(t, 0.0, 0.0, 0.04, 0.55, 1.0, 1.05, 1.0), mood=startled, mouth=moment(t, 0, 0, 0, 0.4, 1.4, 0.9, 0.42), roll=moment(t, 7.0, 7.0, 12.0, -4.0, 0, 0, 0)),
            1: waking(SLEEPER, moment(t, 0.0, 0.0, 0.0, 0.12, 0.45, 0.9, 1.0), mood="fierce" if t > 0.9 else "asleep", mouth=yawn * 3.0, nod=-yawn * 16.0, roll=moment(t, -7.0, -7.0, -7.0, -7.0, -10.0, -4.0, 0)),
        }
    elif clip == "snap_windup":
        # Uma boca escancarada para cada lado, com o corpo encolhido. Uma de cada vez, elas
        # batem os queixos, no compasso do som do aviso.
        shake = tremble(t) * 1.4
        p.update(rump=np.array([0, 36.0, -36.0]), chest=np.array([0, 52.0, -4.0]), swell=1.12)
        p["heads"] = {0: {"head": np.array([0, 34.0 + shake, 16.0 - t * 3.0]), "look": 0.0, "nod": -30.0 - t * 5.0}}
        for side in (-1, 1):
            p["heads"][side] = {"head": np.array([side * 9.0, 20.0 - shake, 12.0]), "look": side * 40.0, "nod": -14.0 - t * 5.0}
        for lane, clacks in CLACKS.items():
            since = min((abs(round(t * 9) - clack), clack - t * 9) for clack in clacks)
            if since[0] < 2:
                p["heads"][lane]["maw"] = 3.0 if since[0] == 0 else 74.0 if since[1] > 0 else 44.0
    elif clip == "snap":
        # As três giram juntas, uma para cada lado, e mordem em fila.
        p.update(rump=np.array([0, 46.0, -30.0]), chest=np.array([0, 40.0, 14.0]), nod=10.0)
        for lane in (-1, 0, 1):
            way = _bites_way(lane, t, yaw)
            place = np.array([math.sin(math.radians(way)) * 56.0, 0, math.cos(math.radians(way)) * 50.0])
            # As que ficam dos lados já olham um pouco para fora.
            p["heads"][lane] = {"head": place - LANES[lane], "look": way - lane * 30.0, "maw": 0.0 if t >= 0.45 * (lane + 1) else 46.0}


def hound(clip, t, looks="rottweiler", heads=1, collar="red", armor=False, ember=False, yaw=0.0):
    """Cão de guarda enorme, de quatro, com uma ou três cabeças. armor veste as placas
    de pedra, e ember mostra a brasa do peito. yaw é de onde a câmera o vê na mordida e na
    patada que raspa o chão."""
    turn = t * TAU
    wave = math.sin(turn)
    coat = COATS[looks]
    p = _pose(clip, t, wave, coat.soft, yaw)
    if heads == 3:
        _three(p, clip, t, wave, yaw)
    rump, chest, press = p["rump"], p["chest"], p["press"]
    m = figure(SCALE.get(looks, 1.0))
    ahead = chest - rump
    ahead /= np.linalg.norm(ahead)
    # Para onde o lombo olha, e quanto o corpo está erguido.
    up, reared = np.array([0, ahead[2], -ahead[1]]), max(0.0, ahead[1])
    pitch = -math.degrees(math.asin(ahead[1]))
    for i, paw in enumerate(p["paws"]):
        side = -1 if i % 2 == 0 else 1
        if i < 2:
            # Empinado, os ombros se fecham e vão para a frente do peito, com as patas.
            shoulder = chest + np.array([side * (15.0 - reared * 3.0), 0, 0]) - up * 3.0 + ahead * 2.0
            _front_leg(m, coat, shoulder, paw, p["bend"][i], -ahead, max(p["press"], -0.4), armor)
        else:
            hip = rump + np.array([side * 11.0, 0, 0]) - up * 2.0 - ahead
            _back_leg(m, coat, hip, paw, p["hocks"][i - 2], p["bend"][i], armor)
    # Garupa numa massa só, em cunha, que se emenda nas coxas sem vinco.
    with m.push(tuple(rump), (pitch, 0, 0)):
        m.ball((0, 0, 0), (15.6, 16.4, 18.0), coat.body, blend=8)
        m.ball((0, -5.0, -7.0 + reared * 6.0), (14.0, 13.0, 11.0), coat.body, blend=9)
    # Lombo: largo de cima e fino de lado, com o ventre recolhido, e a linha da coluna.
    waist = rump * 0.5 + chest * 0.5 + up * (4.4 - press * 2.0 + p["heave"])
    for side in (-1, 1):
        x = np.array([side * 4.6, 0, 0])
        m.limb(rump + x + up * 1.6, waist + x, 13.0, 11.0, coat.body, blend=7)
        m.limb(waist + x, chest + x * 0.7, 11.4, 16.6, coat.body, blend=7)
    m.limb(rump + up * 11.0 - ahead * 6.0, waist + up * 7.4, 5.2, 5.0, coat.body, blend=5)
    m.limb(waist + up * 7.4, chest + up * 14.6 - ahead * 4.0, 5.0, 7.0, coat.body, blend=5)
    with m.push(tuple(chest), (pitch, 0, 0)):
        # Peito fundo, de quilha, que se espalha com o peso.
        m.ball((0, -2.0, 0), (20.6 - reared * 2.0 + press * 1.6, 22.0 - press * 2.0, 19.0), coat.body, blend=6)
        for side in (-1, 1):
            m.ball((side * (14.6 - reared * 3.4 + press * 2.0), -2.0, 3.0), (10.0, 17.0 - press * 1.6, 13.0), coat.body, rot=(12, 0, 0), blend=4)
        m.ball((0, -6.0, 13.0), (12.0, 11.0, 8.0), coat.chest, blend=2)
        if ember:
            m.ball((0, -5.0, 19.0), (8.6, 9.6, 4.6), GLOW)
            m.ball((0, -4.0, 22.0), (4.6, 5.4, 3.0), CORE)
            for side in (-1, 1):
                for a, b in (((6, 2, 20), (16, 11, 12)), ((6, -10, 19), (14, -16, 12)), ((8, -4, 20), (19, -4, 13))):
                    m.limb((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), 1.7, 0.8, GLOW)
    if coat.chest is not coat.body:
        # A mancha do peito desce até o ventre.
        m.limb(chest - up * 17.0 + ahead * 6.0, waist - up * 10.0, 9.6, 7.0, coat.chest, blend=2)
        m.limb(waist - up * 10.0, rump - up * 11.0 + ahead * 6.0, 7.0, 5.6, coat.chest, blend=2)
    if ember:
        # Metade da rachadura gira com o peito, e metade, com a garupa: reta entre os dois,
        # ela afundava no lombo no meio de uma passagem.
        with m.push(tuple(rump), (pitch, 0, 0)):
            _ember_crack(m, ((0, 17.0, 27.0), (0, 16.0, -1.0), (0, 14.0, -12.0)), (0, 1, 0), 2)
        with m.push(tuple(chest), (pitch, 0, 0)):
            _ember_crack(m, ((0, 21.2, -3.0), (0, 20.6, -11.5), (0, 17.0, -24.0)), (0, 1, 0))
            for lane in (-1, 0, 1):
                _ember_crack(m, ((0, 21.2, -3.0), (lane * 7.0, 22.4, 7.0)), (0, 1, 0))
    root = rump + up * 9.0 - ahead * 13.0
    _tail(m, coat, root, *(rump + np.array(spot) for spot in p["tail"]))
    if armor:
        _armor(m, rump, chest, pitch, reared)
    if coat.cracks:
        _body_cracks(m, coat, rump, waist, chest, pitch)
    if coat.icicles:
        belly = [waist + np.array([x, 0, 0]) - up * 11.4 + ahead * z for x, z in ((-7.0, -10.0), (6.0, -7.0), (-3.0, -1.0), (8.0, 3.0), (-8.0, 6.0), (2.0, 11.0))]
        _drip(m, belly, (10.0, 14.0, 17.0, 11.0, 14.0, 9.0))
    # A cabeça do meio por último, na frente das outras.
    spots, crowns = [(0.0, 0.0)] if heads == 1 else [(-1.0, -34.0), (1.0, 34.0), (0.0, 0.0)], []
    for lane, turned in spots:
        own = {**p, **p["heads"].get(lane, {})}
        sway = math.sin(turn + lane * 1.9) * (1.6 if clip != "charge" else 0.6)
        # Na pancada, as cabeças dos lados caem e sobem mais que a do meio.
        top = chest + own["head"] + np.array([0, sway * 0.6 - abs(lane) * press * 2.0, 0]) + (LANES[lane] if heads == 3 else 0.0)
        base = chest + ahead * 9.0 + np.array([lane * 11.0, 8.0, 0])
        throat = top + np.array([0, -4.0, -6.0])
        m.limb(base, throat, 17.0 if heads == 1 else 14.0, 14.4 if heads == 1 else 11.6, coat.body, blend=5)
        if collar:
            high = 0.56 if heads == 1 else own["collar"]
            _collar(m, collar, coat, base * (1 - high) + throat * high, throat - base, 16.4 if heads == 1 else 14.6)
        tilt, size = (own["nod"] + sway, turned * 0.9 + own["look"], sway * 1.2 + own["roll"]), own["swell"] * (1.0 if heads == 1 else 0.98)
        crowns.append((tuple(top), tilt, size, lane > 0))
        with m.push(tuple(top), tilt, size):
            head(m, coat, own["mood"], own["mouth"] if not lane or lane in p["heads"] else own["mouth"] * 0.6, press, p["hang"], own["tongue"], own["maw"])
        if ember:
            # A brasa sobe pelas três nucas, por baixo das coleiras.
            facing = rotation(*tilt)
            way = (throat - base) / np.linalg.norm(throat - base)
            back = up - way * (up @ way)
            back /= np.linalg.norm(back)
            nape = back - facing[:, 2]
            nape /= np.linalg.norm(nape)
            start = chest + up * 22.4 + ahead * 7.0 + np.array([lane * 7.0, 0, 0])
            _ember_crack(m, (start, base * 0.6 + throat * 0.4 + back * 13.6, throat + nape * 13.6, top + facing @ (0, 3.0, -15.6)), nape)
    if armor:
        for crown in crowns:
            _brow_plate(m, *crown)
    m.pop()
    return m


def _ember_crack(m, points, out, cold=0):
    """Uma rachadura em brasa: um fio torto e aceso dentro de uma beira escura, que esfria a
    partir do primeiro ponto. out é para fora do corpo, e cold, quanto ela já esfriou no
    começo."""
    points, out = [np.array(point, float) for point in points], np.array(out, float)
    for i, (a, b) in enumerate(zip(points, points[1:]), cold):
        bend = a * 0.6 + b * 0.4 + np.array([1.8 if i % 2 else -1.8, 0, 0])
        hot, rim = SEAMS[min(i, len(SEAMS) - 1)]
        for c, d in ((a, bend), (bend, b)):
            m.limb(c, d, 1.5, 1.5, rim)
            m.limb(c + out * 0.9, d + out * 0.9, 0.8, 0.8, hot)


def _armor(m, rump, chest, pitch, reared):
    """Armadura de placas de pedra com espigões: peito, ombros, lombo e garupa, rachada
    como a parede que a bomba abre. O ventre fica de fora. As testas são de _brow_plate."""
    with m.push(tuple(rump * 0.5 + chest * 0.5), (pitch, 0, 0)):
        m.stone((0, 8.6, 0), (20.4, 14.4, 25.0), MOSSY)
        for side in (-1, 1):
            crack(m, "wide", (side * 18.4, 9.0, 0.0), (side, 0.3, 0), ARMOR_CRACK, side > 0)
        chip(m, "big", (-5.0, 21.0, 6.0), (0, 1, 0), ARMOR_CHIP)
        for z in (-24.0, -11.0, 2.0, 15.0):
            m.cylinder((0, 23.0 - abs(z + 4.0) * 0.12, z), 5.4, 7.6, ARMOR, rot=(-16, 0, 0), top=0.5, round=0.4)
    with m.push(tuple(rump), (pitch, 0, 0)):
        # Uma placa só em cima da garupa, e uma em cada coxa, presa mais embaixo.
        for side in (-1, 1):
            m.stone((side * 17.6, -6.0, 2.0), (12.6, 13.0, 8.4), ARMOR, rot=(0, side * 90, 0))
            crack(m, "short", (side * 25.6, -5.0, 3.0), (side, 0.1, 0), ARMOR_CRACK, side < 0)
        m.stone((0, 6.6, -2.4), (19.0, 13.0, 18.4), MOSSY, rot=(0, 180, 0))
        crack(m, "middle", (5.0, 13.0, -13.0), (0.1, 1, -0.9), ARMOR_CRACK)
        chip(m, "big", (-9.0, 13.0, -11.0), (-0.3, 1, -0.7), ARMOR_CHIP)
    with m.push(tuple(chest), (pitch, 0, 0)):
        m.stone((0, -4.0, 13.4), (19.0, 17.0, 11.0), ARMOR)
        crack(m, "middle", (-4.0, -4.0, 22.8), (-0.1, 0, 1), ARMOR_CRACK)
        for side in (-1, 1):
            out = side * (18.0 - reared * 3.6)
            m.stone((out, 3.0, 1.0), (14.6, 17.0, 16.4), MOSSY if side < 0 else ARMOR, rot=(0, side * 90, 0))
            m.cylinder((out + side * 8.0, 17.0, -2.0), 5.0, 7.4, ARMOR, rot=(-14, 0, side * -34), top=0.5, round=0.4)
            crack(m, "middle", (out + side * 13.0, 3.0, 1.0), (side, 0.2, 0.1), ARMOR_CRACK, side > 0)
            chip(m, "small", (out + side * 11.0, 13.0, 7.0), (side, 0.7, 0.5), ARMOR_CHIP, side > 0)


def _brow_plate(m, at, tilt, size, flip):
    """A testeira de pedra de cada cabeça, com a tira que desce pelo focinho. De frente, é
    por ela que se vê se ele está de armadura. As pintas das sobrancelhas ficam de fora."""
    side = -1 if flip else 1
    with m.push(at, tilt, size):
        m.stone((0, 9.0, 3.0), (11.6, 7.4, 12.6), ARMOR, rot=(16, 0, 0))
        m.box((0, 6.0, 16.4), (3.0, 2.2, 6.4), ARMOR, rot=(34, 0, 0), round=1.0)
        crack(m, "tiny", (side * 4.0, 13.0, 9.0), (side * 0.1, 0.8, 1), ARMOR_CRACK, flip)


def _body_cracks(m, coat, rump, waist, chest, pitch):
    """As rachaduras do corpo, que dizem qual ferramenta quebra a casca. Passam também
    pelo lombo, para se lerem de costas."""
    colors = coat.cracks
    with m.push(tuple(rump), (pitch, 0, 0)):
        crack(m, "wide", (3.0, 14.0, 2.0), (0, 1, -0.2), colors)
        crack(m, "middle", (-6.0, 1.0, -17.0), (-0.2, 0.3, -1), colors)
        for side in (-1, 1):
            crack(m, "tall", (side * 22.0, -3.0, 4.0), (side, 0.1, 0), colors, side < 0)
        if coat.chips:
            chip(m, "big", (9.0, 9.0, -11.0), (0.4, 0.7, -0.8), coat.chips)
            chip(m, "small", (-19.0, 6.0, 6.0), (-1, 0.4, 0.2), coat.chips, True)
    with m.push(tuple(waist), (pitch, 0, 0)):
        for side in (-1, 1):
            crack(m, "wide", (side * 14.6, 2.0, 4.0), (side, 0.3, 0), colors, side > 0)
        crack(m, "tall", (-4.0, 12.0, 4.0), (-0.1, 1, 0), colors, True)
    with m.push(tuple(chest), (pitch, 0, 0)):
        crack(m, "tall", (-5.0, -4.0, 20.6), (-0.2, 0.1, 1), colors)
        crack(m, "middle", (6.0, 19.0, -4.0), (0.2, 1, -0.2), colors)
        for side in (-1, 1):
            crack(m, "tall", (side * 24.0, 5.0, 4.0), (side, 0.2, 0.1), colors, side > 0)
        if coat.chips:
            chip(m, "big", (-15.0, 14.0, 8.0), (-0.7, 1, 0.4), coat.chips)
            chip(m, "small", (17.0, -10.0, 14.0), (0.6, 0.1, 1), coat.chips)
            chip(m, "small", (-13.0, 16.0, -9.0), (-0.4, 1, -0.4), coat.chips, True)


def _collar(m, kind, coat, at, way, radius):
    """Coleira em volta do pescoço, perpendicular a ele. A da casca é do material dela."""
    way = way / np.linalg.norm(way)
    tilt = math.degrees(math.atan2(math.hypot(way[0], way[2]), way[1]))
    yaw = math.degrees(math.atan2(way[0], way[2]))
    band, tag = {"red": (COLLAR, GOLD), "carved": (coat.body, coat.body)}[kind]
    with m.push(tuple(at), (0, yaw, 0)), m.push(rot=(tilt, 0, 0)):
        m.cylinder((0, 0, 0), radius + 1.0, 3.4, band, round=1.2)
        m.ball((0, -2.0, radius + 2.6), 3.6, tag)
