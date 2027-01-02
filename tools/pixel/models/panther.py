"""A pantera, chefe do canil. Protegida, ela se eriça: o pelo fica em pontas do pescoço ao
rabo, e os olhos, em brasa. Com o frisbee preso na parede ela segue atacando, mas de pelo
baixo, com as orelhas em pé e as pupilas abertas no verde dele, e aí apanha. As pernas são as
dos cães de hound.py, e o resto do corpo, de gato: comprido, baixo, de cabeça curta e rabo
longo."""

import math
from functools import partial

import numpy as np

from ..sdf import Material
from ..snap import Snap, sweep, tremble
from ..tween import posed
from .common import aim, figure, fur, joint, moment, reached, rotation, screen_way, seen_at
from .hound import FANG, TONGUE, Coat, _back_leg, _front_leg

TAU = math.tau
SCALE = 1.18


def _rosettes(tufts, rings, local, _model, part):
    """As rosetas da onça no pelo preto, que só se veem de perto: anéis falhados, um tom
    abaixo do pelo, em cima das mechas. tufts e rings são quanto umas e outros pesam."""
    x, y, z = local.T
    a = np.arctan2(x, z)
    tuft = np.sin(a * 7 + np.sin(y * 0.30) * 1.2) * np.sin(y * 0.42 + np.sin(a * 3) * 1.4) * tufts
    spot = local + part[:, None] * np.array([5.0, 3.0, 7.0], np.float32)
    row = np.floor(spot[:, 2] / 9.0)
    u, v = (spot[:, 1] / 9.0 + row * 0.5) % 1.0 - 0.5, spot[:, 2] / 9.0 % 1.0 - 0.5
    far = np.hypot(u, v)
    ring = (far > 0.22) & (far < 0.40) & (np.sin(np.arctan2(v, u) * 3 + row) > -0.55)
    return {}, np.where(ring, -rings, tuft).astype(np.float32)


def _silky(value, _normal, _lit, toward, _point):
    """A luz deitada no pelo liso: uma faixa clara contínua no alto do corpo."""
    return {}, value + 0.09 * np.clip((toward[:, 1] - 0.55) / 0.3, 0.0, 1.0)


RAMP, DARK, EDGE, SHINE = "stone_wall", -0.34, 1.15, 0.22
NIGHT = Material(RAMP, shift=DARK, paint=partial(_rosettes, 0.03, 0.12), contrast=EDGE, gloss=SHINE)
PLAIN = fur(RAMP, DARK, 0.03, EDGE, SHINE)
# O mesmo pelo, baixo: liso, quase sem mechas, e a luz corre inteira pelo lombo.
SILK = Material(RAMP, shift=DARK, paint=partial(_rosettes, 0.01, 0.07), contrast=1.24, gloss=0.14, sheen=_silky)
SLEEK = fur(RAMP, DARK, 0.01, 1.24, 0.14)
SHADE = fur(RAMP, DARK - 0.08, 0.03, 0.9)
MUZZLE = fur(RAMP, DARK + 0.06, 0.02, 0.9)
TUFT = Material(RAMP, shift=DARK + 0.06, contrast=1.2)
TIP = Material(RAMP, shift=DARK + 0.26, contrast=1.1)
INNER = Material("wine", shift=-0.22)
PAD = Material("wine", shift=0.10)
NOSE = Material("pink", shift=-0.16, gloss=0.6)
MOUTH = Material("red", shift=-0.18, contrast=0.3)
WHISKER = Material("steel", shift=0.24, contrast=0.4)

# O pelo do corpo, o da cabeça e do rabo e os das pernas: eriçado e baixo.
BRISTLED = NIGHT, PLAIN, Coat(NIGHT, SHADE, NIGHT, SHADE)
SMOOTH = SILK, SLEEK, Coat(SILK, SHADE, SILK, SHADE)

# Os olhos: a fenda em brasa, a pupila aberta no verde do frisbee, a pálpebra e a tontura.
# No pelo preto, o risco de quem dorme é claro.
STARES = {
    "fierce": (("kk.......", "kkkk.....", "kyykkkk..", "kyyykykk.", ".oyyykyyk", "..oooyyk.", "....kkk.."), {"y": "#ffcf52", "o": "#ff942a"}),
    "wide": (("..LLLL..", ".LkkkkL.", "LkwwkkkL", "gkwwkkkg", "gkkkkkkg", "gkkkkwkg", ".gkkkkg.", "..gggg.."), {"g": "#62ab4a", "L": "#9ed05a", "w": "#ffffff"}),
    "asleep": (("l....l", "ll..ll", ".llll."), {"l": "#606786"}),
    "spiral": ((".lllll.", "l.....l", "l.lll.l", "l.l.l.l", "l.l..l.", "l..ll..", ".l....."), {"l": "#97abc9"}),
    "pain": (("ll...", ".lll.", "...ll", ".lll.", "ll..."), {"l": "#97abc9"}),
}


def _eyes(m, mood):
    rows, colors = STARES[mood]
    colors = {"k": "#120d18", **colors}
    for side in (-1, 1):
        m.stamp((side * 7.4, 2.2, 13.0), rows, colors, normal=(side * 0.34, 0.08, 1), depth=11, flip=side > 0)


def _head(m, plain, mood, mouth, wild, tongue):
    """Cabeça de gato grande: larga, de focinho curto e orelha redonda. Olha para +z."""
    m.ball((0, 0, 0), (17.0, 13.6, 14.6), plain)
    gape = mouth * 2.0
    for side in (-1, 1):
        m.ball((side * 10.0, -4.6, 4.6), (7.6, 7.0, 7.6), plain, blend=3)
        m.limb((side * 2.2, 6.6, 12.4), (side * 11.0, 8.0, 8.0), 2.8, 2.0, plain, blend=2)
        # Brava, a orelha se deita para trás. Curiosa, fica em pé e virada para a frente.
        with m.push((side * 12.0, 9.6, -2.0), (-34 * wild, side * (10 + 20 * wild), side * (-20 - 30 * wild))):
            m.cylinder((0, 3.0, 0), 7.2, 5.6, plain, top=0.56, round=2.6, blend=2)
            m.cylinder((0, 2.6, 2.8), 4.4, 4.0, INNER, top=0.5, round=1.2)
        m.ball((side * 4.4, -5.4, 14.2), (5.8, 4.6, 6.2), MUZZLE, blend=2)
        for lift in (0.0, 2.6):
            m.limb((side * 7.6, -5.4 + lift * 0.6, 17.0), (side * 21.0, -7.6 + lift * 2.4, 13.0), 0.8, 0.5, WHISKER)
    m.limb((0, 4.0, 11.0), (0, -0.6, 19.0), 4.8, 3.4, plain, blend=2)
    m.ball((0, -1.8, 20.0), (3.6, 2.5, 2.2), NOSE)
    if mouth:
        m.ball((0, -9.4 - gape * 0.4, 12.6), (6.8, 2.4 + gape * 0.6, 7.4), MOUTH)
        m.ball((0, -10.6 - gape * 0.7, 13.6), (3.8, 1.5, 6.0), TONGUE)
        for side in (-1, 1):
            m.limb((side * 4.6, -8.0, 18.0), (side * 4.4, -14.4, 18.4), 1.9, 0.5, FANG)
            m.limb((side * 4.2, -11.0 - gape, 16.4), (side * 4.4, -7.0 - gape, 17.2), 1.5, 0.5, FANG)
    m.limb((0, -11.4 - gape, 5.0), (0, -11.0 - gape, 14.0), 6.0, 4.2, MUZZLE, blend=2)
    if tongue:
        m.ball((0, -9.0, 18.6), (2.4, 2.6, 1.6), TONGUE)
    _eyes(m, mood)


def _spikes(m, points, ups, lengths, wild, thick=6.0, aside=(0.0,)):
    """Mechas em pé ao longo de uma linha: escuras na raiz e claras na ponta. Lisas, elas se
    recolhem para dentro do corpo."""
    for i, (at, up, long) in enumerate(zip(points, ups, lengths)):
        for x in aside:
            out = np.array([x + (0.16 if i % 2 else -0.16), 0, 0]) + up
            out /= np.linalg.norm(out)
            root = at + np.array([x * 9.0, -abs(x) * 5.0, 0]) - out * (10.0 - 7.0 * wild)
            tip = root + out * (2.0 + (long - abs(x) * 3.0 + 3.0) * wild)
            split, wide = root * 0.42 + tip * 0.58, thick * (0.4 + 0.6 * wild)
            m.limb(root, split, wide, wide * 0.52, TUFT, blend=1.5)
            m.limb(split, tip, wide * 0.5, 0.4, TIP)


def _tail(m, plain, points, wild):
    """Rabo comprido, que incha como uma escova quando ela se eriça."""
    points = [np.array(point, float) for point in points]
    line = [_curve(points, k) for k in np.linspace(0, 1, 11)]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        slim, full = 4.7 - i * 0.12, 3.6 + 3.6 * math.sin((i + 2) / 12 * math.pi)
        m.limb(a, b, slim + (full - slim) * wild, slim - 0.1 + (full - slim) * wild, plain, blend=2)
    for i in range(1, 11):
        a, b = line[i - 1], line[i]
        way = (b - a) / np.linalg.norm(b - a)
        side = np.cross(way, [0.3, 0.2, 1.0])
        side /= np.linalg.norm(side)
        for spin in range(4):
            turn = (i * 0.125 + spin / 4) * TAU
            out = side * math.cos(turn) + np.cross(way, side) * math.sin(turn) + way * 1.1
            m.limb(b, b + out * (0.5 + 10.1 * wild), 2.4 + 2.0 * wild, 0.4, TUFT, blend=1)


def _curve(points, k):
    """Um ponto na curva que passa perto de todos (Bézier)."""
    points = list(points)
    while len(points) > 1:
        points = [a * (1 - k) + b * k for a, b in zip(points, points[1:])]
    return points[0]


# O trote. Quanto o chão passa numa volta dele, em unidades do modelo, e a parte da
# volta em que cada pata o toca. As patas andam aos pares, em diagonal, meia volta um par
# depois do outro: com menos de meia volta no chão, sobra um instante com as quatro no ar.
TROT_GROUND = 70.0
TROT_STANCE = 0.4


def _trot_paw(t):
    """Uma pata no trote, que toca o chão em t = 0: onde ela está, da frente para trás, e a
    altura. No chão, recua por igual com ele, sem escorregar. No ar, passa do ponto atrás e na
    frente, e chega ao chão já recuando."""
    t %= 1.0
    far = TROT_GROUND * TROT_STANCE / 2
    if t < TROT_STANCE:
        return far - TROT_GROUND * t, 0.0
    k = (t - TROT_STANCE) / (1.0 - TROT_STANCE)
    pull = -TROT_GROUND * (1.0 - TROT_STANCE)
    way = far * (6 * k**2 - 4 * k**3 - 1) + pull * (2 * k**3 - 3 * k**2 + k)
    return way, math.sin(math.pi * k**0.75)


def _pose(clip, t, wave, yaw):
    turn = t * TAU
    p = {
        "rump": np.array([0, 42.0, -38.0]),
        "chest": np.array([0, 41.0, 18.0]),
        "head": np.array([0, 13.0, 33.0]),
        "paws": [(-14.0, 0, 24.0), (14.0, 0, 24.0), (-13.0, 0, -42.0), (13.0, 0, -42.0)],
        "bend": [0.0] * 4,
        "hocks": [64.0, 64.0],
        "arch": 0.0,
        "mood": "fierce",
        "mouth": 0.5,
        "nod": 4.0,
        "turn": 0.0,
        "roll": 0.0,
        "wild": 1.0,
        "tongue": False,
        # A pata que se arma, com as garras de fora, e como ela está: para onde os dedos apontam,
        # para onde fica o dorso dela, o tamanho e quanto das garras saiu.
        "lifted": None,
        "claws": ((0, 0, 1.0), (0, 1.0, 0), 1.0, 0.0),
        # Quantos graus a frente do corpo gira em volta da garupa.
        "swing": 0.0,
        "blades": (0.0, 0.0),
        "tail": [(0.0, 4.0, -26.0), (3.0 + wave * 3.0, -8.0, -54.0), (8.0 + wave * 5.0, 30.0, -74.0), (12.0 + wave * 7.0, 36.0, -50.0)],
    }
    if clip == "walk":
        rise, late = (math.cos((t - 0.45 - k / 12) * 2 * TAU) for k in (0, 1))
        p["chest"] = np.array([math.sin(turn) * 1.6, 40.0 + rise * 1.8, 18.0])
        p["rump"] = np.array([-math.sin(turn) * 1.8, 42.0 + late * 1.8, -38.0])
        p["head"] = np.array([0, 12.0 - rise * 1.6, 34.0])
        p["paws"] = []
        for i, phase in enumerate((0.0, 0.5, 0.5, 0.0)):
            way, high = _trot_paw(t + phase)
            side, ahead = -1 if i % 2 == 0 else 1, way / 18.0
            p["paws"].append((side * 11.0, high * (12.0 if i < 2 else 10.0), (23.0 if i < 2 else -41.0) + way))
            p["bend"][i] = high * (46.0 if i < 2 else 34.0) - max(0.0, ahead) * high * 30.0
            if i > 1:
                p["hocks"][i - 2] = 72.0 - ahead * 26.0
        p["blades"] = (math.cos(turn), -math.cos(turn))
    elif clip == "charge_windup":
        # A gata que vai dar o bote: o peito rente ao chão, a garupa mais alta e o rebolado de
        # quem acerta as patas de trás.
        p.update(rump=np.array([wave * 4.6, 36.0, -36.0]), chest=np.array([-wave * 1.2, 23.0, 16.0]), head=np.array([0, 9.0, 32.0]), mouth=1.0, nod=0.0)
        p["paws"] = [(-17.0, 0, 38.0), (17.0, 0, 33.0), (-14.0, max(0.0, wave) * 4.0, -40.0), (14.0, max(0.0, -wave) * 4.0, -36.0)]
        p["hocks"] = [42.0, 42.0]
        p["blades"] = (1.4, 1.4)
        p["tail"] = [(2.0, -6.0, -24.0), (4.0, -26.0, -50.0), (4.0 - wave * 9.0, -26.0, -76.0), (2.0 - wave * 16.0, 0.0, -82.0)]
    elif clip == "charge":
        # O galope de gato: ela se dobra ao meio, com as costas em arco, e se estica no ar.
        reach = math.cos(turn)
        p["rump"], p["chest"] = np.array([0, 37.0 + reach * 3.0 - wave * 5.0, -32.0 - reach * 6.0]), np.array([0, 38.0 + reach * 3.0 + wave * 5.0, 15.0 + reach * 6.0])
        p.update(arch=-1.0 - reach * 7.0, head=np.array([0, 9.0 - wave * 2.0, 34.0]), mouth=1.4)
        p["paws"] = []
        for i, late in enumerate((0.0, 0.4, 0.2, -0.25)):
            r = math.cos(turn + late)
            side = -1 if i % 2 == 0 else 1
            low = max(0.0, r) * 14.0 + 5.0 * (1 - abs(r))
            p["paws"].append((side * 11.0, low, (22.0 + r * 38.0) if i < 2 else (-28.0 - r * 40.0)))
            p["bend"][i] = 14.0 - r * 26.0 if i < 2 else 26.0 + r * 40.0
            if i > 1:
                p["hocks"][i - 2] = 88.0 + r * 46.0
        p["tail"] = [(0.0, 6.0, -24.0), (0.0, 12.0 - wave * 4.0, -46.0), (3.0, 4.0 - wave * 9.0, -64.0), (4.0, 14.0 - wave * 12.0, -74.0)]
    elif clip == "recover":
        # A parede não a cansa: ela se firma nas quatro patas e sacode a cabeça, ainda eriçada.
        shake = math.sin(turn * 2)
        p.update(rump=np.array([0, 40.0, -38.0]), chest=np.array([-shake * 1.6, 33.0, 12.0]), head=np.array([shake * 3.0, 15.0, 32.0]), turn=shake * 20.0, roll=-shake * 14.0, mouth=0.7, nod=8.0)
        p["paws"] = [(-20.0, 0, 34.0), (20.0, 0, 30.0), (-17.0, 0, -44.0), (17.0, 0, -40.0)]
        p["tail"] = [(0.0, 6.0, -26.0), (-6.0 * shake, 4.0, -54.0), (-14.0 * shake, 34.0, -66.0), (-18.0 * shake, 44.0, -46.0)]
    elif clip == "asleep":
        # Deitada, com o queixo nas patas e o rabo em volta. Só o corpo respira.
        p.update(rump=np.array([0, 18.0 + wave * 0.7, -30.0]), chest=np.array([0, 18.0 + wave * 1.4, 8.0]), head=np.array([0, -1.0, 31.0]), mood="asleep", mouth=0.0, nod=-8.0, wild=0.0, blades=(-3.0, -3.0))
        p["paws"] = [(-14.0, 0, 36.0), (14.0, 0, 36.0), (-26.0, 0, -8.0), (26.0, 0, -8.0)]
        p["hocks"] = [4.0, 4.0]
        p["tail"] = [(14.0, -11.0, -26.0), (52.0, -14.0, -30.0), (50.0, -14.0, 24.0), (26.0, -13.0, 48.0)]
    elif clip == "rouse":
        _rouse(p, t)
    elif clip in ("snap_windup", "snap"):
        _swat(p, clip, t, yaw)
    elif clip == "reel":
        # O golpe que a derrota: o peito sobe, a cabeça vai para trás e o pelo dá um pulo.
        p.update(rump=np.array([0, 34.0, -32.0]), chest=np.array([0, 56.0, 4.0]), head=np.array([0, 30.0, 14.0]), mood="pain", mouth=1.8, nod=-22.0, wild=0.45)
        p["paws"] = [(-21.0, 18.0, 30.0), (21.0, 27.0, 27.0), (-17.0, 0, -32.0), (17.0, 0, -38.0)]
        p["bend"] = [36.0, 48.0, 0.0, 0.0]
        p["tail"] = [(4.0, 6.0, -26.0), (10.0, 24.0, -48.0), (24.0, 44.0, -44.0), (34.0, 40.0, -26.0)]
    elif clip == "fallen":
        # De bruços, de patas abertas, com o queixo no chão.
        p.update(rump=np.array([0, 16.0, -30.0]), chest=np.array([0, 16.0, 12.0]), head=np.array([0, 0.0, 30.0]), mood="spiral", mouth=0.8, nod=-12.0, wild=0.0, blades=(-3.0, -3.0))
        p["paws"] = [(-36.0, 0, 28.0), (36.0, 0, 22.0), (-34.0, 0, -18.0), (34.0, 0, -24.0)]
        p["hocks"] = [2.0, 2.0]
        p["tail"] = [(6.0, -9.0, -28.0), (12.0, -13.0, -52.0), (34.0, -13.0, -58.0), (48.0, -13.0, -40.0)]
    return p


# O despertar, em momentos iguais: deitada, ergue a cabeça, espreguiça, levanta, se eriça e ruge.
WAKING = {
    "rump": ((0, 18, -30), (0, 18, -30), (0, 40, -36), (0, 48, -40), (0, 42, -38), (0, 44, -34), (0, 42, -38)),
    "chest": ((0, 18, 8), (0, 21, 8), (0, 18, 4), (0, 17, 2), (0, 38, 16), (0, 46, 12), (0, 41, 18)),
    "head": ((0, -1, 31), (0, 17, 25), (0, 10, 30), (0, 13, 30), (0, 14, 32), (0, 18, 31), (0, 12, 34)),
    "nod": (-8, -2, -12, -20, 0, -10, 4),
    # Um valor por quadro: o bocejo e, no fim, o rugido, na hora do som dele.
    "mouth": (0.0, 0.0, 0.0, 0.3, 1.2, 2.5, 2.6, 1.2, 0.2, 0.3, 0.8, 1.9, 2.9, 2.9),
    "wild": (0.0, 0.0, 0.0, 0.0, 0.25, 1.22, 1.0),
    "arch": (0, 0, -3, -5, 0, 9, 0),
    "hocks": (4, 4, 60, 80, 66, 76, 64),
}
WAKING_PAWS = (
    ((14, 0, 36), (14, 0, 36), (14, 0, 42), (14, 0, 44), (13, 0, 30), (15, 0, 24), (14, 0, 24)),
    ((26, 0, -8), (26, 0, -10), (16, 0, -36), (13, 0, -42), (13, 0, -42), (14, 0, -40), (13, 0, -42)),
)
WAKING_TAIL = (
    ((14, -11, -26), (10, -8, -28), (2, 4, -28), (0, 10, -24), (0, 6, -26), (0, 8, -24), (0, 4, -26)),
    ((52, -14, -30), (40, -10, -40), (8, 24, -44), (4, 38, -34), (4, 20, -50), (3, 26, -44), (3, -8, -54)),
    ((50, -14, 24), (52, -10, -8), (22, 44, -40), (12, 58, -40), (10, 40, -58), (8, 52, -50), (8, 30, -74)),
    ((26, -13, 48), (52, -8, 20), (34, 46, -20), (20, 66, -24), (14, 52, -40), (12, 66, -34), (12, 36, -50)),
)


def _rouse(p, t):
    """Ela acorda sem pressa e só depois se eriça toda, com um rugido."""

    def at(keys):
        return np.array([moment(t, *axis) for axis in zip(*keys)], float)

    for part, keys in WAKING.items():
        if part in ("rump", "chest", "head"):
            p[part] = at(keys)
        elif part != "hocks":
            p[part] = moment(t, *keys)
    p["hocks"], p["blades"] = [moment(t, *WAKING["hocks"])] * 2, [moment(t, -3, -2, 0, 0, 0, 0, 0)] * 2
    front, back = (at(keys) for keys in WAKING_PAWS)
    p["paws"] = [tuple(paw * (side, 1, 1)) for paw in (front, back) for side in (-1, 1)]
    p["tail"] = [tuple(at(keys)) for keys in WAKING_TAIL]
    p["mood"] = "asleep" if t < 0.10 or 0.42 < t < 0.60 else "fierce"


# A patada em quem fica colado nela (ver snap.py).
SWAT = Snap(-15.0, (108.0, 84.0), sweep)


def _swat(p, clip, t, yaw):
    """A pata do lado direito da tela se arma no alto, com as garras de fora, e varre em volta. A
    perna tem o comprimento de sempre: no aviso o peito se ergue, e no golpe a frente do corpo desce
    e gira com ela em volta da garupa, para a pata chegar ao rastro."""
    lifted, side = (1, 1.0) if yaw < 45.0 else (0, -1.0)
    p["lifted"] = lifted
    if clip == "snap_windup":
        # Sentada para trás, com o peito erguido e a cara para quem está colado nela.
        shake = tremble(t) * 1.6
        p.update(rump=np.array([0, 30.0, -32.0]), chest=np.array([-side * 3.0, 53.0, 4.0]), head=np.array([-side * 9.0, 12.0, 28.0]), mouth=1.9, nod=-4.0)
        p["paws"] = [(-16.0, 0, 21.0), (16.0, 0, 21.0), (-17.0, 0, -30.0), (17.0, 0, -30.0)]
        p["hocks"] = [44.0, 44.0]
        # As garras saltam da pata no segundo quadro, com o som delas.
        out = 1.0 if t > 0 else 0.3
        if 45.0 < yaw < 135.0:
            p["head"][1] = 8.0
            p["paws"][lifted] = (side * 13.0, 92.0 + shake, 29.0)
            p["claws"] = (0, 1.0, 0.3), (1.0, 0.2, -0.5), 1.5, out
        else:
            p["paws"][lifted] = (side * 31.0, 91.0 + shake, 12.0)
            p["claws"] = (side * 0.35, 1.0, 0), (0, 0.2, -1.0), 1.5, out
        p["tail"] = [(0.0, 8.0, -26.0), (-4.0, 26.0, -46.0), (-10.0, 48.0, -50.0), (-16.0, 58.0, -32.0)]
        return
    way = math.radians(SWAT.swing(t, yaw)[0][0])
    along = np.array([math.cos(way), math.sin(way)])
    reach = np.array(SWAT.reach) * along - along * 24.0
    spot = seen_at(reach[0], reach[1] + SWAT.middle, 10.0, yaw) / SCALE
    rump = np.array([0, 37.0, -30.0])
    swing = 0.75 * math.degrees(math.atan2(spot[0] - rump[0], spot[2] - rump[2]))
    turned = rotation(0, swing, 0)
    chest = rump + turned @ np.array([0, -11.0, 60.0])
    p.update(rump=rump, chest=chest, head=turned @ np.array([0, 10.0, 31.0]), turn=swing, swing=swing, mouth=1.4, nod=4.0)
    planted = chest * (1, 0, 1) + turned @ np.array([-side * 16.0, 0, 8.0])
    p["paws"] = [tuple(planted)] * 2 + [(-18.0, 0, -44.0), (18.0, 0, -40.0)]
    p["paws"][lifted] = tuple(reached(spot, yaw, _shoulder(p, side), 47.0))
    p["hocks"] = [74.0, 74.0]
    ahead = screen_way(-along[1], along[0], yaw) * (1.0 if yaw < 90.0 else -1.0)
    p["claws"] = tuple(screen_way(*along, yaw)), tuple((0, 1.0, 0) - ahead * 0.7), 1.4, 1.0
    p["tail"] = [(0.0, 6.0, -26.0), (8.0 * side, 6.0, -52.0), (26.0 * side, 14.0, -66.0), (44.0 * side, 26.0, -56.0)]


def _axes(p):
    """O rumo do corpo, da garupa ao peito, e o alto dele."""
    ahead = p["chest"] - p["rump"]
    ahead /= np.linalg.norm(ahead)
    return ahead, np.array([0, ahead[2], -ahead[1]])


def _shoulder(p, side):
    """De onde a pata da frente desse lado sai."""
    ahead, up = _axes(p)
    across = rotation(0, p["swing"], 0) @ np.array([side * (13.0 - max(0.0, ahead[1]) * 3.0), 0, 0])
    return p["chest"] + across - up * 3.0 + ahead * 2.0


def _talons(m, coat, shoulder, hand, way, back, size, out):
    """A perna que se arma. out é quanto das garras saiu."""
    long = min(1.1, max(1.0, float(np.linalg.norm(hand - shoulder)) / 43.0))
    side = np.sign(shoulder[0])
    elbow, wrist = joint(shoulder, hand, 23.0 * long, 21.0 * long, (side * 1.0, -0.5, -0.4))
    m.limb(shoulder, elbow, 12.0, 9.0, coat.body, blend=4)
    m.limb(elbow, wrist, 8.8, 7.0, coat.body, blend=2)
    with m.push(tuple(wrist), aim(way, back), size):
        m.ball((0, 0, 3.0), (7.8, 5.2, 7.4), coat.body, blend=2)
        m.ball((0, -3.4, 2.6), (4.4, 2.8, 3.6), PAD)
        for k in (-1.5, -0.5, 0.5, 1.5):
            toe = np.array([k * 4.4, 0.2, 10.6 - abs(k) * 1.5])
            m.limb((k * 3.0, 0, 4.4), toe, 3.3, 3.1, coat.points, blend=0.8)
            m.ball(toe + (0, -2.4, 0.2), (1.9, 1.5, 2.1), PAD)
            # A garra sai do alto do dedo e se curva para o lado da palma.
            root = toe + (k * 0.2, 0.8, 1.6)
            bend = root + np.array([k * 1.0, 0.8, 4.6]) * out
            m.limb(root, bend, 1.9, 1.5, FANG)
            m.limb(bend, root + np.array([k * 1.4, -2.6, 9.0]) * out, 1.5, 0.4, FANG)


# Quanto a cabeça dela se ergue para olhar, em cada ação, com o pelo baixo.
PERKED = {"walk": (0.0, 4.0, -1.0), "recover": (0.0, 3.0, -1.0)}


def _soothe(p, clip, calm):
    """O frisbee preso a distrai, mas não a para: são as mesmas ações, de pelo baixo e com a
    pupila aberta no verde dele. No meio do caminho ela pisca. Andando, esquece a ponta da
    língua de fora, e só mostra os dentes no bote, que machuca do mesmo jeito. Quem já não
    está em brasa, como a que leva o último golpe, fica como está."""
    if p["mood"] != "fierce":
        return
    p["wild"], p["mood"] = 1.0 - calm, "wide" if calm == 1.0 else "asleep"
    if clip in PERKED:
        p["head"] = p["head"] + np.array(PERKED[clip]) * calm
        p["mouth"], p["tongue"] = 0.0, True


def panther(clip, t, calm=0.0, yaw=0.0):
    """calm é quanto o pelo dela baixou: 0 eriçada, 1 lisa. yaw é de onde a câmera a vê na patada."""
    p = _pose(clip, t, math.sin(t * TAU), yaw)
    if calm:
        _soothe(p, clip, calm)
    return posed(partial(_panther, calm=calm), p)


def _panther(p, calm):
    """Ela montada na pose p."""
    night, plain, coat = SMOOTH if calm == 1.0 else BRISTLED
    wild = p["wild"]
    rump, chest = p["rump"], p["chest"]
    m = figure(SCALE)
    ahead, up = _axes(p)
    reared = max(0.0, ahead[1])
    pitch = -math.degrees(math.asin(ahead[1]))
    for i, paw in enumerate(p["paws"]):
        side = -1 if i % 2 == 0 else 1
        if i < 2:
            shoulder = _shoulder(p, side)
            if p["lifted"] == i:
                _talons(m, coat, shoulder, np.array(paw), *p["claws"])
            else:
                _front_leg(m, coat, shoulder, paw, p["bend"][i], -ahead, 0.0, False)
        else:
            hip = rump + np.array([side * 10.0, 0, 0]) - up * 2.0 - ahead
            _back_leg(m, coat, hip, paw, p["hocks"][i - 2], p["bend"][i], False)
    with m.push(tuple(rump), (pitch, 0, 0)):
        m.ball((0, 0, 0), (14.6, 15.0, 18.0), night, blend=8)
        m.ball((0, -4.0, -7.0 + reared * 6.0), (13.0, 12.0, 11.0), night, blend=9)
    waist = rump * 0.5 + chest * 0.5 + up * (3.0 + p["arch"])
    for side in (-1, 1):
        x = np.array([side * 4.0, 0, 0])
        m.limb(rump + x + up * 1.0, waist + x, 12.6, 11.0, night, blend=7)
        m.limb(waist + x, chest + x * 0.7, 11.2, 15.0, night, blend=7)
    with m.push(tuple(chest), (pitch, 0, 0)):
        m.ball((0, -1.0, 0), (18.6 - reared * 2.0, 19.0, 18.0), night, blend=6)
        for side, blade in zip((-1, 1), p["blades"]):
            m.ball((side * (13.0 - reared * 3.0), -1.0, 3.0), (9.4, 16.0, 12.4), night, rot=(12, 0, 0), blend=4)
            # A pá do ombro de quem anda abaixado, que sobe com a pata no chão. Sem as pontas
            # do pelo em volta, ela tem de ser só um relevo.
            m.limb((side * 8.6, 6.0, 0.0), (side * 7.0, 17.4 - calm * 3.4 + blade * (2.6 - calm) - reared * 9.0, -4.0), 6.4 + calm, 4.4 + calm * 3.0, night, blend=4 + calm * 4)
    nape = chest + up * 15.0 + ahead * 6.0
    spine = [nape, chest + up * 17.0 - ahead * 6.0, waist + up * 11.0 + ahead * 9.0, waist + up * 10.4 - ahead * 4.0, rump + up * 14.0 + ahead * 5.0, rump + up * 13.0 - ahead * 8.0]
    line = [_along(spine, k) for k in np.linspace(0, 1, 7)]
    lean = up * 1.0 - ahead * 0.75
    _spikes(m, line, [lean] * 7, (19, 22, 21, 19, 18, 18, 15), wild, aside=(-0.9, 0.9, 0.0))
    root = rump + up * 7.0 - ahead * 14.0
    _tail(m, plain, [root, *(rump + np.array(spot) for spot in p["tail"])], wild)
    top = chest + p["head"]
    base = chest + ahead * 8.0 + np.array([0, 4.0, 0])
    throat = top + np.array([0, -3.0, -7.0])
    m.limb(base, throat, 15.4, 12.6, night, blend=5)
    way = (throat - base) / np.linalg.norm(throat - base)
    ruff = base * 0.36 + throat * 0.64
    for i in range(11):
        # A juba curta de quem se eriça, em volta do pescoço.
        a = i / 11 * TAU
        side = np.array([math.cos(a), 0, 0]) + np.cross([1.0, 0, 0], way) * math.sin(a)
        out = side - way * 0.7
        near = ruff + side * (4.0 + 5.0 * wild)
        m.limb(near, near + out * (2.0 + 13.0 * wild), 3.0 + 3.0 * wild, 0.4, TUFT, blend=1.5)
    with m.push(tuple(top), (p["nod"], p["turn"], p["roll"]), 1.08):
        _head(m, plain, p["mood"], p["mouth"], wild, p["tongue"])
    m.pop()
    return m


def _along(points, k):
    """O ponto a uma parte k do caminho reto entre os pontos."""
    spot = k * (len(points) - 1)
    i = min(int(spot), len(points) - 2)
    return points[i] * (1 - (spot - i)) + points[i + 1] * (spot - i)
