"""Os cães de guarda: rottweiler de pedra, de gelo e de verdade, o mastim da
coleira de espinhos e o Cérbero. O mesmo corpo, com outro material e outra
quantidade de cabeças. Todo ponto do esqueleto fica no espaço do mundo, para as
patas ficarem plantadas no chão em qualquer pose."""

import math

import numpy as np

from ..sdf import Material, along
from .common import chip, claws, crack, cracked, eyes, figure, fur, joint, weathered

TAU = math.tau
MOUTH = Material("red", shift=-0.18, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.16)
NOSE = Material("nose", gloss=0.9)
GOLD = Material("gold", gloss=0.7, shift=0.03)
STEEL = Material("steel", gloss=0.8, shift=0.02)
GLOW = Material("fire", glow=0.72)
CORE = Material("fire", glow=0.92)
COLLAR = Material("red", shift=0.04, gloss=0.3)
IRON_COLLAR = Material("iron", gloss=0.4, shift=0.0)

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
TAN = fur("orange", -0.1, 0.03, 0.9)
FAWN = fur("gold", -0.22, 0.03, 0.72)
CREAM = fur("tan", 0.12, 0.03, 0.8)
MASK = Material("coat", shift=0.06, contrast=0.8)


class Coat:
    """Os materiais de um cão e a cor do olho. Uma casca leva a cor das rachaduras. A de
    gelo tem pingentes, e a de cimento, lascas."""

    def __init__(self, body, points, chest, muzzle, eye=None, folded=True):
        self.body, self.points, self.chest, self.muzzle = body, points, chest, muzzle
        self.eye, self.folded = eye or {}, folded
        self.nose, self.cracks, self.icicles, self.chips = NOSE, None, False, None

    @classmethod
    def shell(cls, material, eye, cracks, icicles=False, chips=None):
        """O cão inteiro num material só."""
        coat = cls(material, material, material, material, eye)
        coat.nose, coat.cracks, coat.icicles, coat.chips = material, cracks, icicles, chips
        return coat


COATS = {
    "stone": Coat.shell(STONE, {"y": "#ecfaff", "k": "#1e1c23"}, {"k": "#17151f", "w": "#d4d1ca"}, chips=STONE_CHIP),
    "ice": Coat.shell(ICE, {"y": "#ffffff", "k": "#1f3a72"}, {"k": "#5a93c8", "w": "#ffffff"}, icicles=True),
    "rottweiler": Coat(BLACK, TAN, TAN, TAN),
    "mastiff": Coat(FAWN, CREAM, CREAM, MASK),
    "cerberus": Coat(BLACK, TAN, TAN, TAN, {"y": "#f27057"}, folded=False),
}

# O mastim e o Cérbero são maiores que as sentinelas.
SCALE = {"mastiff": 1.12, "cerberus": 1.1}


def head(m, coat, mood, mouth, ears=0.0):
    """Cabeça larga, de focinho quadrado e beiço caído. Olha para +z."""
    m.ball((0, 0, 0), (17.0, 14.4, 15.4), coat.body)
    for side in (-1, 1):
        # Bochecha musculosa, sobrancelha e orelha.
        m.ball((side * 10.4, -5.0, 5.0), (7.6, 8.4, 8.4), coat.body, blend=3)
        m.limb((side * 2.6, 7.0, 13.4), (side * 10.6, 8.4, 9.0), 3.0, 2.2, coat.body, blend=2)
        m.ball((side * 5.4, 9.0, 13.0), (2.7, 1.7, 2.0), coat.points)
        if coat.folded:
            with m.push((side * 13.4, 9.4, -3.0), (18, side * 12, side * (24 + ears))):
                # A estátua perdeu a ponta de uma orelha.
                short = 3.0 if coat.chips and side > 0 else 0.0
                m.box((side * 1.0, -5.4 + short, 0.6), (3.0, 7.6 - short, 6.0), coat.muzzle if coat.muzzle is MASK else coat.body, round=2.6, blend=1)
        else:
            with m.push((side * 9.4, 12.0, -3.0), (-8, side * 14, side * (-12 - ears))):
                m.cylinder((0, 6.0, 0), 5.8, 9.0, coat.body, top=0.6, round=0.6, blend=2)
                m.cylinder((0, 5.0, 2.1), 3.6, 6.6, coat.points, top=0.4, round=0.4)
        m.ball((side * 5.4, -6.2, 15.8), (6.0, 6.0, 8.6), coat.muzzle, blend=2)
    m.box((0, -3.6, 17.4), (7.8, 5.6, 9.4), coat.muzzle, round=4.4, blend=3)
    m.limb((0, 2.4, 11.0), (0, 0.6, 22.0), 5.0, 4.0, coat.body, blend=2)
    m.ball((0, 0.4, 26.4), (4.8, 3.5, 3.0), coat.nose)
    if mouth:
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
        _drip(m, [(-4.6, chin, 11.0), (4.6, chin, 11.0), (-2.6, chin - 0.6, 17.6), (3.0, chin - 0.6, 18.6)], (6.0, 7.6, 8.4, 5.4))


def _tail(m, coat, root, middle, tip):
    """Rabo grosso na raiz e em curva, como um sabre."""
    points = [root * (1 - k) ** 2 + middle * 2 * k * (1 - k) + tip * k**2 for k in np.linspace(0, 1, 5)]
    for a, b, wide in zip(points, points[1:], (5.4, 4.7, 3.9, 3.0)):
        m.limb(a, b, wide, wide - 0.8, coat.body, blend=2)


def _drip(m, places, lengths):
    """Pingentes de gelo pendurados."""
    for (x, y, z), length in zip(places, lengths):
        m.limb((x, y + 2.0, z), (x, y - length, z), 2.0, 0.4, ICICLE)


def _foot(m, coat, joint_at, bend, k=1.0):
    """A pata, que gira no punho: com bend, os dedos apontam para baixo. Só os dedos e a
    almofada pisam, e joint_at fica acima deles."""
    with m.push(tuple(joint_at), (bend, 0, 0), k), m.push((0, -7.0, 1.0)):
        m.ball((0, 4.2, 2.4), (6.8, 4.8, 7.4), coat.points, blend=2)
        for side in (-1, 0, 1):
            m.ball((side * 4.4, 3.2, 8.4 - abs(side) * 1.6), (2.9, 3.2, 3.8), coat.points, blend=0.6)
        claws(m, (0, 2.0, 10.8), (0, -0.25, 1), (1, 0, 0), CLAW, count=3, gap=4.4, reach=3.6, r=1.2, fan=1.05)


def _front_leg(m, coat, shoulder, paw, bend, back, armor):
    """back é para onde o cotovelo dobra: o rumo da garupa."""
    side = np.sign(shoulder[0])
    wrist = np.array(paw, float) + np.array([0, 7.0, -1.0])
    elbow, wrist = joint(shoulder, wrist, 23.0, 21.0, back + np.array([side * 0.25, 0.1, 0]))
    m.limb(shoulder, elbow, 12.0, 9.0, coat.body, blend=4)
    middle = elbow * 0.55 + wrist * 0.45
    m.limb(elbow, middle, 8.6, 6.8, coat.body, blend=2)
    m.limb(middle, wrist, 6.8, 6.0, coat.points, blend=1)
    _foot(m, coat, wrist, bend)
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


def _pose(clip, t, wave):
    """Garupa, peito, cabeça (a partir do peito), patas e humor de cada pose.
    As patas vão na ordem frente esquerda, frente direita, trás esquerda e trás
    direita."""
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
        "nod": 0.0,
        # Do começo do rabo, o meio e a ponta, a partir da garupa. Erguido e jogado para o
        # lado, para se ler também de costas.
        "tail": [(5.0 + wave * 1.4, 22.0, -34.0), (14.0 + wave * 3.0, 38.0, -22.0)],
    }
    if clip == "walk":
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
        p.update(rump=np.array([0, 54.0, -28.0]), chest=np.array([0, 34.0, 20.0]), head=np.array([0, 20.0, 31.0]), mouth=2.6, nod=-4.0)
        p["paws"] = [(-27.0, 0, 34.0), (27.0, 0, 34.0), (-16.0, 0, -36.0), (16.0, 0, -36.0)]
        p["hocks"] = [76.0, 76.0]
    elif clip == "charge_windup":
        p.update(rump=np.array([0, 46.0, -38.0]), chest=np.array([0, 34.0 + wave, 10.0]), head=np.array([0, 17.0, 32.0]), mouth=1.8 + wave * 0.4)
        p["paws"] = [(-19.0, 0, 34.0), (19.0, 0, 26.0), (-16.0, 0, -42.0), (16.0, 0, -36.0)]
        p["hocks"] = [58.0, 58.0]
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
    elif clip == "recover":
        p.update(head=np.array([0, 8.0 + wave * 1.4, 32.0]), mood="drowsy", mouth=2.0 + wave * 0.6, nod=14.0)
        p["chest"][1], p["rump"][1] = 45.0 + wave, 45.0
        p["paws"] = [(-20.0, 0, 24.0), (20.0, 0, 20.0), (-18.0, 0, -36.0), (18.0, 0, -32.0)]
        p["tail"] = [(9.0, 9.0, -36.0), (20.0 + wave * 2.0, -8.0, -34.0)]
    elif clip == "stunned":
        p.update(rump=np.array([0, 21.0, -30.0]), chest=np.array([0, 22.0, 15.0]), head=np.array([0, 3.0 + wave, 33.0]), mood="spiral", mouth=1.4, nod=10.0)
        p["paws"] = [(-27.0, 0, 38.0), (27.0, 0, 38.0), (-29.0, 0, -12.0), (29.0, 0, -12.0)]
        p["hocks"] = [4.0, 4.0]
        p["tail"] = [(10.0, -6.0, -30.0), (24.0 + wave * 2.0, -15.0, -34.0)]
    elif clip == "sit":
        # Sentado, de peito erguido, como a estátua que guarda uma porta.
        p.update(rump=np.array([0, 20.0, -20.0]), chest=np.array([0, 50.0, 6.0]), head=np.array([0, 32.0, 20.0]), mood="asleep", nod=2.0)
        p["paws"] = [(-11.0, 0, 20.0), (11.0, 0, 20.0), (-23.0, 0, 6.0), (23.0, 0, 6.0)]
        p["hocks"] = [4.0, 4.0]
        p["tail"] = [(-12.0, -13.0, -22.0), (-30.0, -15.0, -12.0)]
    elif clip == "asleep":
        # Deitado, com o queixo entre as patas. Só o corpo respira.
        p.update(rump=np.array([0, 19.0 + wave * 0.8, -32.0]), chest=np.array([0, 19.0 + wave * 1.6, 8.0]), head=np.array([0, -2.0, 34.0]), mood="asleep", nod=-10.0)
        p["paws"] = [(-23.0, 0, 34.0), (23.0, 0, 34.0), (-27.0, 0, -8.0), (27.0, 0, -8.0)]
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


def hound(clip, t, looks="rottweiler", heads=1, collar="red", armor=False, ember=False):
    """Cão de guarda enorme, de quatro, com uma ou três cabeças. armor veste as placas
    de pedra, e ember mostra a brasa do peito."""
    turn = t * TAU
    wave = math.sin(turn)
    coat = COATS[looks]
    p = _pose(clip, t, wave)
    rump, chest = p["rump"], p["chest"]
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
            _front_leg(m, coat, shoulder, paw, p["bend"][i], -ahead, armor)
        else:
            hip = rump + np.array([side * 11.0, 0, 0]) - up * 2.0 - ahead
            _back_leg(m, coat, hip, paw, p["hocks"][i - 2], p["bend"][i], armor)
    # Garupa numa massa só, em cunha, que se emenda nas coxas sem vinco.
    with m.push(tuple(rump), (pitch, 0, 0)):
        m.ball((0, 0, 0), (15.6, 16.4, 18.0), coat.body, blend=8)
        m.ball((0, -5.0, -7.0 + reared * 6.0), (14.0, 13.0, 11.0), coat.body, blend=9)
    # Lombo: largo de cima e fino de lado, com o ventre recolhido, e a linha da coluna.
    waist = rump * 0.5 + chest * 0.5 + up * 4.4
    for side in (-1, 1):
        x = np.array([side * 4.6, 0, 0])
        m.limb(rump + x + up * 1.6, waist + x, 13.0, 11.0, coat.body, blend=7)
        m.limb(waist + x, chest + x * 0.7, 11.4, 16.6, coat.body, blend=7)
    m.limb(rump + up * 11.0 - ahead * 6.0, waist + up * 7.4, 5.2, 5.0, coat.body, blend=5)
    m.limb(waist + up * 7.4, chest + up * 14.6 - ahead * 4.0, 5.0, 7.0, coat.body, blend=5)
    with m.push(tuple(chest), (pitch, 0, 0)):
        # Peito fundo, de quilha.
        m.ball((0, -2.0, 0), (20.6 - reared * 2.0, 22.0, 19.0), coat.body, blend=6)
        for side in (-1, 1):
            m.ball((side * (14.6 - reared * 3.4), -2.0, 3.0), (10.0, 17.0, 13.0), coat.body, rot=(12, 0, 0), blend=4)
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
    spots = [(0.0, 0.0)] if heads == 1 else [(-1.0, -34.0), (1.0, 34.0), (0.0, 0.0)]
    for lane, yaw in spots:
        sway = math.sin(turn + lane * 1.9) * (1.6 if clip != "charge" else 0.6)
        top = chest + p["head"] + np.array([lane * 33.0, sway * 0.6 + (9.0 if heads == 3 and not lane else 0.0), -abs(lane) * 8.0])
        base = chest + ahead * 9.0 + np.array([lane * 11.0, 8.0, 0])
        throat = top + np.array([0, -4.0, -6.0])
        m.limb(base, throat, 17.0 if heads == 1 else 14.0, 14.4 if heads == 1 else 11.6, coat.body, blend=5)
        if collar:
            # Com três cabeças, mais embaixo, para os focinhos não a cobrirem.
            up = 0.56 if heads == 1 else 0.3
            _collar(m, collar, coat, base * (1 - up) + throat * up, throat - base, 16.4 if heads == 1 else 14.6)
        with m.push(tuple(top), (p["nod"] + sway, yaw * 0.9, sway * 1.2), 1.0 if heads == 1 else 0.98):
            head(m, coat, p["mood"], p["mouth"] if not lane else p["mouth"] * 0.6)
    m.pop()
    return m


def _armor(m, rump, chest, pitch, reared):
    """Armadura de placas de pedra com espigões: peito, ombros, lombo e garupa, rachada
    como a parede que a bomba abre. O ventre fica de fora."""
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
    band, tag = {"red": (COLLAR, GOLD), "carved": (coat.body, coat.body), "spiked": (IRON_COLLAR, None)}[kind]
    with m.push(tuple(at), (0, yaw, 0)), m.push(rot=(tilt, 0, 0)):
        m.cylinder((0, 0, 0), radius + 1.0, 3.4, band, round=1.2)
        if tag:
            m.ball((0, -2.0, radius + 2.6), 3.6, tag)
            return
        for i in range(10):
            a = i / 10 * TAU
            d = np.array([math.sin(a), 0, math.cos(a)])
            m.limb(d * radius, d * (radius + 9.4), 2.8, 0.5, STEEL)
