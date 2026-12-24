"""Os cães de guarda: rottweiler de pedra, de gelo e de verdade, o mastim da
coleira de espinhos e o Cérbero. O mesmo corpo, com outro material e outra
quantidade de cabeças. Todo ponto do esqueleto fica no espaço do mundo, para as
patas ficarem plantadas no chão em qualquer pose."""

import math

import numpy as np

from ..sdf import Material
from .common import claws, crack, cracked, eyes, figure, fur, joint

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

STONE = cracked("iron", 0.08, contrast=1.1, drop=0.4)
ICE = cracked("ice", 0.02, 0.8, drop=-0.24, contrast=1.1)
ICICLE = Material("ice", gloss=0.9, shift=0.14)
# A armadura do Cérbero é clara, para se ver de longe no pelo preto.
ARMOR = Material("slate", shift=0.2, gloss=0.35)
ARMOR_CRACK = {"k": "#17151f", "w": "#f6fcff"}
BLACK = fur("iron", -0.32, 0.04, 0.9)
TAN = fur("orange", -0.1, 0.03, 0.9)
FAWN = fur("gold", -0.22, 0.03, 0.72)
CREAM = fur("tan", 0.12, 0.03, 0.8)
MASK = Material("coat", shift=0.06, contrast=0.8)


class Coat:
    """Os materiais de um cão e a cor do olho. Uma casca leva a cor das rachaduras, e a
    de gelo, pingentes."""

    def __init__(self, body, points, chest, muzzle, eye=None, tail=False, folded=True):
        self.body, self.points, self.chest, self.muzzle = body, points, chest, muzzle
        self.eye, self.tail, self.folded = eye or {}, tail, folded
        self.nose, self.cracks, self.icicles = NOSE, None, False

    @classmethod
    def shell(cls, material, eye, cracks, icicles=False):
        """O cão inteiro num material só."""
        coat = cls(material, material, material, material, eye)
        coat.nose, coat.cracks, coat.icicles = material, cracks, icicles
        return coat


COATS = {
    "stone": Coat.shell(STONE, {"y": "#ecfaff", "k": "#282736"}, {"k": "#17151f", "w": "#c9d9ea"}),
    "ice": Coat.shell(ICE, {"y": "#ffffff", "k": "#1f3a72"}, {"k": "#5a93c8", "w": "#ffffff"}, icicles=True),
    "rottweiler": Coat(BLACK, TAN, TAN, TAN),
    "mastiff": Coat(FAWN, CREAM, CREAM, MASK, tail=True),
    "cerberus": Coat(BLACK, TAN, TAN, TAN, {"y": "#f27057"}, tail=True, folded=False),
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
                m.box((side * 1.0, -5.4, 0.6), (3.0, 7.6, 6.0), coat.muzzle if coat.muzzle is MASK else coat.body, round=2.6, blend=1)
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
    eyes(m, 7.8, 3.8, 13.4, mood, coat.eye, spread=0.36, depth=10)
    if coat.icicles:
        chin = -16.6 - mouth * 1.9
        _drip(m, [(-4.6, chin, 11.0), (4.6, chin, 11.0), (-2.6, chin - 0.6, 17.6), (3.0, chin - 0.6, 18.6)], (6.0, 7.6, 8.4, 5.4))


def _drip(m, places, lengths):
    """Pingentes de gelo pendurados."""
    for (x, y, z), length in zip(places, lengths):
        m.limb((x, y + 2.0, z), (x, y - length, z), 2.0, 0.4, ICICLE)


def _foot(m, coat, at, turned=0.0):
    at = np.array(at, float)
    m.ball(at + np.array([0, 4.2, 3.0]), (7.4, 5.0, 9.4), coat.points, blend=2)
    for k in (-1, 0, 1):
        m.ball(at + np.array([k * 4.4 + turned, 3.2, 10.0 - abs(k) * 1.6]), (2.9, 3.1, 3.8), coat.points, blend=0.6)
    claws(m, at + np.array([turned, 2.0, 12.4]), (0, -0.25, 1), (1, 0, 0), CLAW, count=3, gap=4.4, reach=3.6, r=1.2, fan=1.05)


def _front_leg(m, coat, shoulder, paw, armor):
    side = np.sign(shoulder[0])
    wrist = np.array(paw, float) + np.array([0, 7.0, -1.0])
    elbow, wrist = joint(shoulder, wrist, 23.0, 21.0, (side * 0.25, 0.1, -1.0))
    m.limb(shoulder, elbow, 12.0, 9.0, coat.body, blend=4)
    middle = elbow * 0.55 + wrist * 0.45
    m.limb(elbow, middle, 8.6, 7.0, coat.body, blend=2)
    m.limb(middle, wrist, 7.0, 6.2, coat.points, blend=1)
    _foot(m, coat, wrist - np.array([0, 7.0, -1.0]))
    if armor:
        m.limb(middle + np.array([0, 2.0, 1.4]), wrist + np.array([0, 2.0, 1.4]), 8.6, 7.6, ARMOR)
        m.ball(middle + np.array([0, 2.4, 1.4]), (9.6, 3.4, 9.6), ARMOR)


def _back_leg(m, coat, hip, paw, armor):
    side = np.sign(hip[0])
    paw = np.array(paw, float)
    heel = paw + np.array([0, 15.0, -9.0])
    knee, heel = joint(hip, heel, 22.0, 20.0, (side * 0.3, 0.1, 1.0))
    m.limb(hip, knee, 15.0, 9.4, coat.body, blend=5)
    m.limb(knee, heel, 8.6, 5.6, coat.body, blend=2)
    m.limb(heel, heel - np.array([0, 9.0, -6.0]), 5.4, 5.8, coat.points, blend=1.5)
    if armor:
        m.limb(knee * 0.35 + heel * 0.65, heel, 8.0, 7.2, ARMOR)
    _foot(m, coat, heel - np.array([0, 15.0, -9.0]))


def _pose(clip, t, wave):
    """Garupa, peito, cabeça (a partir do peito), patas e humor de cada pose.
    As patas vão na ordem frente esquerda, frente direita, trás esquerda e trás
    direita."""
    turn = t * TAU
    p = {
        "rump": np.array([0, 48.0, -32.0]),
        "chest": np.array([0, 50.0, 17.0]),
        "head": np.array([0, 28.0, 30.0]),
        "paws": [(-15.0, 0, 22.0), (15.0, 0, 22.0), (-13.0, 0, -36.0), (13.0, 0, -36.0)],
        "mood": "fierce",
        "mouth": 0.0,
        "nod": 0.0,
        # Do começo do rabo, o meio e a ponta.
        "tail": [(wave * 2.5, 13.0, -24.0), (wave * 5.0, 22.0, -34.0)],
    }
    if clip == "walk":
        for i, phase in enumerate((0.0, 0.5, 0.5, 0.0)):
            a = turn + phase * TAU
            x, _y, z = p["paws"][i]
            p["paws"][i] = (x, max(0.0, math.cos(a)) * 9.0, z + math.sin(a) * 13.0)
        p["chest"][1] += abs(math.cos(turn)) * 2.0
        p["rump"][1] += abs(math.sin(turn)) * 2.0
        p["head"][1] -= abs(math.cos(turn)) * 1.4
        p["mouth"] = 0.7
    elif clip == "slam_windup":
        # Empinado nas patas de trás.
        p.update(rump=np.array([0, 41.0, -22.0]), chest=np.array([0, 80.0, 6.0]), head=np.array([0, 33.0, 15.0]), mouth=2.2, nod=4.0)
        p["paws"] = [(-20.0, 84.0 + wave * 3, 38.0), (20.0, 72.0 - wave * 3, 42.0), (-16.0, 0, -30.0), (16.0, 0, -30.0)]
    elif clip == "slam":
        p.update(rump=np.array([0, 54.0, -28.0]), chest=np.array([0, 34.0, 20.0]), head=np.array([0, 20.0, 31.0]), mouth=2.6, nod=-4.0)
        p["paws"] = [(-27.0, 0, 34.0), (27.0, 0, 34.0), (-15.0, 0, -36.0), (15.0, 0, -36.0)]
    elif clip == "charge_windup":
        p.update(rump=np.array([0, 46.0, -38.0]), chest=np.array([0, 34.0 + wave, 10.0]), head=np.array([0, 17.0, 32.0]), mouth=1.8 + wave * 0.4)
        p["paws"] = [(-19.0, 0, 34.0), (19.0, 0, 26.0), (-15.0, 0, -42.0), (15.0, 0, -36.0)]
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
    elif clip == "recover":
        p.update(head=np.array([0, 8.0 + wave * 1.4, 32.0]), mood="drowsy", mouth=2.0 + wave * 0.6, nod=14.0)
        p["chest"][1], p["rump"][1] = 45.0 + wave, 45.0
        p["paws"] = [(-20.0, 0, 24.0), (20.0, 0, 20.0), (-17.0, 0, -36.0), (17.0, 0, -32.0)]
    elif clip == "stunned":
        p.update(rump=np.array([0, 21.0, -30.0]), chest=np.array([0, 22.0, 15.0]), head=np.array([0, 3.0 + wave, 33.0]), mood="spiral", mouth=1.4, nod=10.0)
        p["paws"] = [(-27.0, 0, 38.0), (27.0, 0, 38.0), (-29.0, 0, -20.0), (29.0, 0, -20.0)]
    elif clip == "sit":
        # Sentado, de peito erguido, como a estátua que guarda uma porta.
        p.update(rump=np.array([0, 20.0, -20.0]), chest=np.array([0, 50.0, 6.0]), head=np.array([0, 32.0, 20.0]), mood="asleep", nod=2.0)
        p["paws"] = [(-11.0, 0, 20.0), (11.0, 0, 20.0), (-23.0, 0, 6.0), (23.0, 0, 6.0)]
    elif clip == "asleep":
        # Deitado, com o queixo entre as patas. Só o corpo respira.
        p.update(rump=np.array([0, 19.0 + wave * 0.8, -32.0]), chest=np.array([0, 19.0 + wave * 1.6, 8.0]), head=np.array([0, -2.0, 34.0]), mood="asleep", nod=-10.0)
        p["paws"] = [(-23.0, 0, 34.0), (23.0, 0, 34.0), (-27.0, 0, -14.0), (27.0, 0, -14.0)]
        p["tail"] = [(-13.0, -7.0, -22.0), (-28.0, -14.0, -13.0)]
    elif clip == "reel":
        # O golpe que o derrota: o peito sobe, e a cabeça vai para trás.
        p.update(rump=np.array([0, 42.0, -34.0]), chest=np.array([0, 62.0, 6.0]), head=np.array([0, 35.0, 15.0]), mood="pain", mouth=2.4, nod=-22.0)
        p["paws"] = [(-23.0, 18.0, 32.0), (23.0, 27.0, 29.0), (-18.0, 0, -34.0), (18.0, 0, -40.0)]
    elif clip == "fallen":
        # De bruços, de patas abertas, com o queixo no chão.
        p.update(rump=np.array([0, 16.0, -30.0]), chest=np.array([0, 17.0, 13.0]), head=np.array([0, 0.0, 32.0]), mood="spiral", mouth=1.0, nod=-12.0)
        p["paws"] = [(-37.0, 0, 30.0), (37.0, 0, 24.0), (-35.0, 0, -24.0), (35.0, 0, -30.0)]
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
    along = chest - rump
    along /= np.linalg.norm(along)
    pitch = -math.degrees(math.asin(along[1]))
    for i, paw in enumerate(p["paws"]):
        side = -1 if i % 2 == 0 else 1
        if i < 2:
            _front_leg(m, coat, chest + np.array([side * 15.0, -3.0, 2.0]), paw, armor)
        else:
            _back_leg(m, coat, rump + np.array([side * 11.0, -2.0, -1.0]), paw, armor)
    # Tronco: garupa, lombo mais fino e peito fundo.
    m.ball(rump, (17.4, 16.4, 18.0), coat.body, rot=(pitch, 0, 0))
    waist = rump * 0.5 + chest * 0.5 + np.array([0, 1.6, 0])
    m.limb(rump, waist, 15.6, 14.0, coat.body, blend=6)
    m.limb(waist, chest, 14.6, 18.4, coat.body, blend=6)
    m.ball(chest, (21.0, 20.0, 19.0), coat.body, rot=(pitch, 0, 0), blend=5)
    with m.push(tuple(chest), (pitch, 0, 0)):
        for side in (-1, 1):
            m.ball((side * 14.6, -1.0, 3.0), (10.0, 16.0, 13.0), coat.body, rot=(12, 0, 0), blend=3)
        m.ball((0, -6.0, 13.0), (12.0, 11.0, 8.0), coat.chest, blend=2)
        if ember:
            m.ball((0, -5.0, 19.0), (8.6, 9.6, 4.6), GLOW)
            m.ball((0, -4.0, 22.0), (4.6, 5.4, 3.0), CORE)
            for side in (-1, 1):
                for a, b in (((6, 2, 20), (16, 11, 12)), ((6, -10, 19), (14, -16, 12)), ((8, -4, 20), (19, -4, 13))):
                    m.limb((side * a[0], a[1], a[2]), (side * b[0], b[1], b[2]), 1.7, 0.8, GLOW)
    with m.push(tuple(rump), (pitch, 0, 0)):
        if coat.tail:
            middle, tip = p["tail"]
            m.limb((0, 10.0, -12.0), middle, 4.6, 3.4, coat.body, blend=2)
            m.limb(middle, tip, 3.4, 1.6, coat.body, blend=2)
        else:
            m.limb((0, 11.0, -12.0), (wave * 1.4, 17.0, -18.0), 4.6, 3.6, coat.body, blend=2)
    if armor:
        _armor(m, rump, chest, pitch)
    if coat.cracks:
        _body_cracks(m, coat.cracks, rump, waist, chest, pitch)
    if coat.icicles:
        belly = [waist + np.array([x, -12.6, z]) for x, z in ((-7.0, -10.0), (6.0, -7.0), (-3.0, -1.0), (8.0, 3.0), (-8.0, 6.0), (2.0, 11.0))]
        _drip(m, belly, (8.0, 11.0, 13.0, 8.0, 10.0, 7.0))
    # A cabeça do meio por último, na frente das outras.
    spots = [(0.0, 0.0)] if heads == 1 else [(-1.0, -34.0), (1.0, 34.0), (0.0, 0.0)]
    for lane, yaw in spots:
        sway = math.sin(turn + lane * 1.9) * (1.6 if clip != "charge" else 0.6)
        top = chest + p["head"] + np.array([lane * 33.0, sway * 0.6 + (9.0 if heads == 3 and not lane else 0.0), -abs(lane) * 8.0])
        base = chest + along * 9.0 + np.array([lane * 11.0, 8.0, 0])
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


def _armor(m, rump, chest, pitch):
    """Armadura de placas de pedra com espigões: peito, ombros, lombo e ancas, rachada
    como a parede que a bomba abre."""
    with m.push(tuple(rump * 0.5 + chest * 0.5 + np.array([0, 4.0, 0])), (pitch, 0, 0)):
        m.stone((0, 0, 0), (21.0, 18.0, 20.0), ARMOR)
        for side in (-1, 1):
            crack(m, "wide", (side * 19.0, 4.0, 0.0), (side, 0.3, 0), ARMOR_CRACK, side > 0)
        for z in (-24.0, -11.0, 2.0, 15.0):
            m.cylinder((0, 19.0 - abs(z + 4.0) * 0.12, z), 5.4, 7.6, ARMOR, rot=(-16, 0, 0), top=0.5, round=0.4)
    with m.push(tuple(rump), (pitch, 0, 0)):
        for side in (-1, 1):
            m.stone((side * 15.6, 2.0, 0.0), (14.0, 16.4, 16.4), ARMOR, rot=(0, side * 90, 0))
            crack(m, "middle", (side * 28.4, 2.0, 1.0), (side, 0.1, 0), ARMOR_CRACK, side < 0)
    with m.push(tuple(chest), (pitch, 0, 0)):
        m.stone((0, -4.0, 13.4), (19.0, 17.0, 11.0), ARMOR)
        crack(m, "middle", (-4.0, -4.0, 22.8), (-0.1, 0, 1), ARMOR_CRACK)
        for side in (-1, 1):
            m.stone((side * 18.0, 3.0, 1.0), (14.6, 17.0, 16.4), ARMOR, rot=(0, side * 90, 0))
            m.cylinder((side * 26.0, 17.0, -2.0), 5.0, 7.4, ARMOR, rot=(-14, 0, side * -34), top=0.5, round=0.4)
            crack(m, "middle", (side * 31.0, 3.0, 1.0), (side, 0.2, 0.1), ARMOR_CRACK, side > 0)


def _body_cracks(m, colors, rump, waist, chest, pitch):
    """As rachaduras do corpo, que dizem qual ferramenta quebra a casca."""
    with m.push(tuple(rump), (pitch, 0, 0)):
        crack(m, "wide", (2.0, 15.4, 0.0), (0, 1, 0), colors)
        for side in (-1, 1):
            crack(m, "tall", (side * 25.0, 1.0, 2.0), (side, 0.1, 0), colors, side < 0)
    for side in (-1, 1):
        crack(m, "wide", tuple(waist + np.array([side * 14.6, 4.0, 4.0])), (side, 0.3, 0), colors, side > 0)
    with m.push(tuple(chest), (pitch, 0, 0)):
        crack(m, "tall", (-5.0, -4.0, 20.6), (-0.2, 0.1, 1), colors)
        for side in (-1, 1):
            crack(m, "tall", (side * 24.6, 6.0, 4.0), (side, 0.2, 0.1), colors, side > 0)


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
