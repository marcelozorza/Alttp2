"""A toupeira da mina, de capacete com lanterna e broca no focinho. Debaixo da terra só o
capacete dela aparece. Ela sai até a cintura para dar a patada, e só a pedra do teto a põe
inteira para fora, de barriga para cima."""

import math
from typing import NamedTuple

import numpy as np

from .. import sdf
from ..palette import INK
from ..sdf import Material
from ..snap import Snap, tremble, whirl
from ..tween import mixed, posed
from .common import arm, eyes, figure, fur, reached, screen_way, seen_at

TAU = math.tau
SIZE = 1.24
CLAW = Material("bone", shift=0.2)
GOLD = Material("gold", gloss=0.7, shift=0.03)
IRON = Material("iron", gloss=0.5, shift=0.06)
MOLE = fur("castle_wall", -0.12, 0.05, 0.9)
MOLE_BELLY = fur("castle_wall", 0.02, 0.05, 0.8)
PIT = Material("mine_wall", shift=-0.4, contrast=0.2)
MOLE_EYE = ["kkkkkk", "krrrrk", "krwrrk", "krrrrk", ".kkkk."]
MOLE_SKIN = Material("pink", shift=0.04)
HELMET = Material("gold", gloss=0.8, shift=0.05)
UNLIT = Material("tan", shift=-0.2, gloss=0.6)
LAMP = Material("bone", glow=0.95)
SPARKS = Material("fire", glow=0.80), Material("fire", glow=0.60)


def _spiral(hot):
    def paint(local, _model, _part):
        x, y, z = local.T
        groove = (np.arctan2(x, z) / TAU * 5.0 + y * 0.9) % 5.0 < 1.7
        return {}, np.where(groove, -0.22, 0.04).astype(np.float32)

    return Material("fire" if hot else "steel", shift=0.06, gloss=0.8, paint=paint)


DRILL, HOT_DRILL = _spiral(False), _spiral(True)
DIRT = Material("mine_wall", shift=0.12, contrast=1.1)
CRUST = Material("mine_floor", shift=0.16, contrast=1.1)
# Raio do buraco por onde ela entra e sai.
HOLE = 31.0
# O meio do corpo dela em pé, em que ela gira quando sai do chão.
WAIST = 30.0
# De barriga para cima: a altura do meio do corpo, o tanto que a barriga olha para a câmera e o
# giro que põe a cabeça para a esquerda.
LYING, FACE_UP, HEAD_LEFT = 19.0, -52.0, 90.0
# A profundidade em que só o capacete fica de fora, e a de quando ela sai até a cintura.
BURIED, RISEN = 54.0, 22.0
# A volta da patada, medida na tela: o meio dela, a partir do pé, até onde as garras vão para os
# lados e para baixo, e o caminho delas, em graus a partir da frente, no sentido do relógio.
SWING, REACH = (0.0, -12.0), (69.0, 57.0)
SWEEP = (-128.0, 88.0)
# Do meio da mão à ponta das garras.
CLAWS = 21.0
# O golpe em quem fica colado nela, de costas no chão (ver snap.py): as duas mãos riscam em volta,
# uma para cada lado. No aviso, o quanto uma garra já correu na outra em cada quadro, no compasso
# do som dele (mole_snap_warn, em tools/sfx.py).
RAKE = Snap(-15.0, (108.0, 84.0), whirl)
WHETTED = (0.0, 0.4, 0.8, 1.0, 0.0, 0.4, 0.8, 1.0, 1.0, 1.0)


def drill(m, at, rot, length, hot, spin):
    with m.push(at, rot):
        m.cylinder((0, length / 2, 0), 6.4, length / 2, HOT_DRILL if hot else DRILL, top=0.7, rot=(0, spin, 0), round=0.4)
        m.ring((0, 0.6, 0), 6.2, 1.8, GOLD)


# ------------------------------------------------------------------ a terra


def _slab(m, size, material, rng):
    """Placa de chão quebrada, mais larga que alta."""
    m.stone((0, 0, 0), (size * 1.2, size * 0.5, size), material, (rng.uniform(-12, 12), rng.uniform(0, 360), 0))


def _rim(m, rise, seed=5):
    """A beira do buraco: placas erguidas para fora, com terra entre elas."""
    rng = np.random.default_rng(seed)
    for i in range(12):
        a = (i + rng.uniform(-0.25, 0.25)) / 12 * TAU
        far, size = HOLE + rng.uniform(3.0, 6.5), rng.uniform(6.0, 9.0)
        with m.push((math.sin(a) * far, -9.0 + rise * rng.uniform(9.5, 12.5), math.cos(a) * far), (0, math.degrees(a), 0)):
            with m.push(rot=(-rng.uniform(16, 44) * rise, 0, rng.uniform(-14, 14))):
                _slab(m, size, CRUST if i % 3 else DIRT, rng)
        a += rng.uniform(0.2, 0.3)
        far = HOLE + rng.uniform(4.0, 13.0)
        m.ball((math.sin(a) * far, -4.0 + rise * 4.6, math.cos(a) * far), rng.uniform(2.4, 4.4), DIRT)


def _pit(m, rise):
    """O buraco: a parede de terra do fundo e o escuro lá embaixo."""
    m.hole = HOLE * SIZE
    m.ring((0, -8.0, 0), HOLE + 5.0, 8.0, DIRT)
    m.cylinder((0, -15.0, 0), HOLE + 3.0, 1.0, PIT)
    _rim(m, rise)


def _heap(m, wide, high, t, seed=9):
    """Monte de terra que ferve: as placas nascem no alto, escorregam pelo
    lado e somem no chão. O fim emenda no começo."""
    rng = np.random.default_rng(seed)
    deep = wide * 0.80
    m.ball((0, 0, 0), (wide * 0.92, high * 0.92, deep * 0.92), DIRT)
    columns, rows = 11, 3
    for column in range(columns):
        turn = (column + rng.uniform(-0.2, 0.2)) / columns * TAU
        phase, size, twist, shape = rng.uniform(0, 1), rng.uniform(7.0, 10.0), rng.uniform(-14, 14), rng.integers(1000)
        for row in range(rows):
            # Cada placa anda até o lugar da seguinte, que é igual a ela.
            along = (row + (phase + t) % 1.0) / rows
            slope = math.radians(12 + 92 * along)
            at = (wide * math.sin(slope) * math.sin(turn), high * math.cos(slope), deep * math.sin(slope) * math.cos(turn))
            with m.push(at, (math.degrees(slope), math.degrees(turn), 0)), m.push(rot=(twist, twist * 3, twist)):
                _slab(m, size * min(1.0, along * 5.0), CRUST if column % 3 else DIRT, np.random.default_rng(shape))


def furrow(seed, t):
    """Terra revirada por onde o monte passou, que afunda até sumir."""
    rng = np.random.default_rng(seed)
    m = figure(SIZE)
    m.hole = 0.0
    for i in range(10):
        a, far = i * 2.4, math.sqrt((i + 0.5) / 10)
        size = rng.uniform(3.2, 6.0)
        # O que está na beira afunda primeiro.
        low = size * (0.35 - 1.5 * max(0.0, t * 1.5 - 0.5 * (1 - far)))
        with m.push((math.cos(a) * far * 17.0, low, math.sin(a) * far * 12.0), tuple(rng.uniform(-24, 24, 3))):
            _slab(m, size, CRUST if i % 3 else DIRT, rng)
    m.pop()
    return m


# ------------------------------------------------------------------ o corpo


def _helmet(m, lit=True):
    """Capacete de mina com a lanterna na frente."""
    m.ball((0, 2.6, 0), (16.4, 12.0, 15.6), HELMET)
    m.cylinder((0, 0, 0.8), 18.4, 1.5, HELMET, round=1.3)
    crest = ((0, 8.6, -13.6), (0, 13.8, -6.4), (0, 14.8, 1.6), (0, 12.4, 8.6))
    for a, b in zip(crest, crest[1:]):
        m.limb(a, b, 2.6, 2.6, HELMET, blend=1.5)
    m.cylinder((0, 7.0, 14.0), 5.4, 2.6, IRON, rot=(84, 0, 0), round=0.8)
    m.cylinder((0, 7.2, 16.4), 3.9, 1.0, LAMP if lit else UNLIT, rot=(84, 0, 0))


def _head(m, mood, hot=False, spin=0.0, aim=116.0, lit=True):
    m.ball((0, -1.0, 2.0), (16.0, 12.4, 13.0), MOLE, blend=4)
    m.ball((0, -5.0, 12.4), (8.6, 6.2, 6.6), MOLE_SKIN, blend=1)
    drill(m, (0, -6.0, 17.0), (aim, 0, 0), 25.0, hot, spin)
    for side in (-1, 1):
        m.limb((side * 3.0, 4.6, 13.4), (side * 12.0, 6.0, 9.0), 2.6, 1.8, MOLE, blend=1.5)
    if mood == "glare":
        for side in (-1, 1):
            m.stamp((side * 8.4, 0.4, 13.4), MOLE_EYE, {"k": INK, "r": "#d43d40", "w": "#ffae86"}, (side * 0.4, 0.05, 1), depth=9)
    else:
        eyes(m, 8.4, 0.4, 13.4, mood, {"k": "#f27057"}, spread=0.4, depth=9)
    with m.push((0, 9.6, -2.0), (-14, 0, 0)):
        _helmet(m, lit)


def _hand(m, at, turn, size=1.0):
    """Mão de pá: palma chata, quatro dedos e uma garra em cada um. Os dedos apontam para o y de
    turn."""
    with m.push(at, turn):
        m.ball((0, 0, 2.0), (10.4, 8.4, 5.0), MOLE_SKIN)
        for k in (-1.5, -0.5, 0.5, 1.5):
            tip = np.array([k * 5.4, size * (8.6 - abs(k) * 1.4), 4.4])
            m.limb((k * 4.0, 0, 3.4), tip, 2.9, 2.7, MOLE_SKIN, blend=0.7)
            m.limb(tip + (0, size * 1.4, 0.6), tip + (k * 0.9, size * 9.0, 2.4), 2.1, 0.5, CLAW)


def _feet_down(m):
    for side in (-1, 1):
        m.limb((side * 11.0, 14.0, 0), (side * 13.0, 6.0, 0), 7.4, 5.6, MOLE, blend=2)
        m.ball((side * 13.4, 3.4, 5.0), (7.0, 3.4, 9.0), MOLE_SKIN)
        for k in (-1, 0, 1):
            m.limb((side * 13.4 + k * 4.0, 3.0, 12.0), (side * 13.4 + k * 4.6, 1.6, 16.0), 1.6, 0.5, CLAW)


def _feet_up(m, kick):
    """As pernas para a frente dela, que são o alto quando ela está de costas."""
    for side, swing in zip((-1, 1), kick):
        m.limb((side * 12.0, 13.0, 6.0), (side * 16.0, 9.0 + swing, 21.0), 7.4, 5.6, MOLE, blend=2)
        with m.push((side * 16.6, 8.0 + swing * 1.2, 25.0), (-20.0 + swing * 2.0, 0, 0)):
            m.ball((0, 0, 0), (6.6, 8.6, 4.0), MOLE_SKIN)
            for k in (-1, 0, 1):
                m.limb((k * 3.8, 7.0, 0.6), (k * 4.4, 11.6, 1.6), 1.6, 0.5, CLAW)


# Os braços dela são curtos: do ombro ao punho, e do punho ao meio da mão.
UPPER, LOWER, PALM = 17.0, 16.0, 5.0


def _fingers(turn, size=1.0):
    """Para onde os dedos e a palma apontam na mão girada assim, e o tamanho dela."""
    turn = turn if np.ndim(turn) == 2 else sdf.rotation(*turn)
    return tuple(turn[:, 1]), tuple(turn[:, 2]), size


# Os dedos para cima e para baixo.
UPWARD, DOWNWARD = _fingers((0, 0, 0)), _fingers((0, 0, 180), 0.8)
# A mão que se apoia na terra, com as garras para a frente.
GRASPING = _fingers((108, 0, 0))


def _begging(sway=0.0):
    """A mão aberta de quem está de costas: os dedos para o alto da tela e a palma para a câmera.
    sway é o quanto ela se deita, em graus."""
    return _fingers((0, -28.0, -90.0 + sway))


class Pose(NamedTuple):
    """Como ela está, em números, para as passagens dobrarem os braços de novo (tween.posed).

    at, up e turn são os do corpo inteiro: onde ele está, para onde a barriga olha e para onde a
    cabeça aponta, em graus, em volta do ponto que fica a waist do pé. hands é onde estão a mão da
    esquerda da tela e a da direita, a partir do pé, no giro do tronco, e fingers, para onde os
    dedos e a palma de cada uma apontam e o tamanho dela. Com kick, as pernas vão para a frente.
    lean e roll inclinam o tronco, twist o vira por cima das pernas, e face e look são os giros do
    rosto nele. long é até quantas vezes um braço se alonga, e sparks, as faíscas das garras, no
    quadro delas."""

    hands: tuple
    fingers: tuple = (DOWNWARD, DOWNWARD)
    at: tuple = (0.0, 0.0, 0.0)
    up: float = 0.0
    turn: float = 0.0
    waist: float = 0.0
    kick: tuple | None = None
    long: float = 1.12
    lean: float = 0.0
    roll: float = 0.0
    twist: float = 0.0
    face: float = 0.0
    look: float = 0.0
    mood: str = "glare"
    hot: bool = False
    lit: bool = True
    spin: float = 0.0
    sparks: int | None = None


def _torso(p):
    """O giro do tronco dela na pose p e o lugar da cintura, em volta da qual ele gira."""
    around = sdf.rotation(p.up) @ sdf.rotation(0, 0, p.turn)
    return around @ sdf.rotation(p.lean, 0, p.roll) @ sdf.rotation(0, p.twist, 0), np.array(p.at) + around @ np.array([0, 16.0 - p.waist, 0])


def _shoulder(side):
    return np.array([side * 17.0, 25.0, 1.0])


def _held(p, yaw, *hands):
    """A pose p com os punhos nos lugares que a câmera em yaw mostra. De cada um, x e y na tela, a
    altura em que ele estaria, para onde os dedos e a palma apontam no modelo, e o tamanho da mão.
    O braço não estica: o punho vem para mais perto da câmera, ou para mais longe, até ele alcançar."""
    turn, waist = _torso(p)
    places, fingers = [], []
    for side, (x, y, high, ahead, palm, size) in zip((-1, 1), hands):
        ahead = np.array(ahead) / np.linalg.norm(ahead)
        wrist = reached(seen_at(x, y, high, yaw) / SIZE, yaw, waist + turn @ _shoulder(side), (UPPER + LOWER) * 1.06)
        places.append(tuple(turn.T @ (wrist + ahead * PALM * size - waist) + (0, 16.0, 0)))
        fingers.append((tuple(turn.T @ ahead), tuple(turn.T @ np.array(palm, float)), size))
    return p._replace(hands=tuple(places), fingers=tuple(fingers))


def _body(m, p):
    """O corpo na pose p. A mão vai na ponta do braço, que não passa do comprimento dele."""
    _feet_up(m, p.kick) if p.kick else _feet_down(m)
    with m.push((0, 16.0, 0), (p.lean, 0, p.roll)):
        m.ball((0, 11.0, 0), (24.0, 22.0, 19.0), MOLE)
        m.ball((0, 9.0, 11.0), (14.0, 14.0, 10.0), MOLE_BELLY, blend=2)
        with m.push(rot=(0, p.twist, 0)):
            m.ball((0, 30.0, 1.0), (17.0, 15.0, 14.6), MOLE, blend=8)
            for hand, (ahead, palm, size), side in zip(p.hands, p.fingers, (-1, 1)):
                y = np.array(ahead) / np.linalg.norm(ahead)
                z = palm - y * float(y @ palm)
                z /= np.linalg.norm(z)
                shoulder, wrist = _shoulder(side), np.array(hand) - (0, 16.0, 0) - y * PALM * size
                far = min(p.long, max(1.0, float(np.linalg.norm(wrist - shoulder)) / (UPPER + LOWER)))
                end = arm(m, shoulder, wrist, UPPER * far, LOWER * far, 9.0, MOLE, (side * 0.7, -1.0, -0.2), r2=6.2, blend=4.0)
                _hand(m, end + y * PALM * size, np.stack([np.cross(y, z), y, z], axis=1), size)
            with m.push((0, 35.0, 5.0), (-p.lean * 0.8 - 6.0 + p.look, p.face, 0)):
                _head(m, p.mood, p.hot, p.spin, lit=p.lit)


def _place(m, p):
    """Põe o corpo inteiro no lugar e no giro dele."""
    with m.push(p.at, (p.up, 0, 0)), m.push(rot=(0, 0, p.turn)), m.push((0, -p.waist, 0)):
        _body(m, p)
    if p.sparks is not None:
        _sparkling(m, p.sparks)


def _alone(p):
    """O modelo dela na pose p, sem nada em volta."""
    m = figure(SIZE)
    _place(m, p)
    m.pop()
    return m


def _stage(t, *steps):
    """Os valores do momento t. Cada passo traz o momento dele e os valores."""
    moments = [step[0] for step in steps]
    return [float(np.interp(t, moments, values)) for values in zip(*(step[1:] for step in steps))]


# ------------------------------------------------------------------ as poses


def mole(clip, t):
    """Ela na sequência clip, no momento t."""
    if clip in POSES:
        return posed(_alone, POSES[clip](t))
    m = figure(SIZE)
    {"sink": _sink, "flung": _flung, "roll": _roll}[clip](m, t)
    m.pop()
    return m


def swipe(t, yaw):
    """A patada, que depende de onde a câmera a vê: as garras passam por onde a tela mostra."""
    m = figure(SIZE)
    _swipe(m, t, yaw)
    m.pop()
    return m


def _idle(t):
    wave = math.sin(t * TAU)
    return Pose(((-27.0, 20.0 + wave, 12.0), (27.0, 20.0 + wave, 12.0)), lean=4.0, spin=t * 360.0)


def _rest(t):
    """Dorme sentada, com o queixo no peito, a broca no chão e a lanterna apagada. As mãos se
    apoiam na linha em que os pés vão ficar quando ela se levantar, para a sombra servir aos dois."""
    wave = math.sin(t * TAU)
    hands = (-25.0, 11.0, 15.0), (23.0, 11.0, 17.0)
    return Pose(hands, at=(0, -5.0 - wave * 0.8, -33.0), lean=16.0 + wave * 1.2, roll=5.0, look=17.0, mood="asleep", lit=False)


def _sink(m, t):
    """De pé, ela gira como a broca e desce até sumir."""
    reach, depth = _stage(t, (0, 27, 0), (0.2, 25, 14), (0.5, 24, 43), (1, 6, 92))
    spin = np.interp(t, (0, 1 / 3, 1), (0, 360, 720))
    _pit(m, np.interp(t, (0, 0.3), (0.6, 1.0)))
    if t > 0.55:
        _heap(m, 30.0, 17.0 * (t - 0.55) / 0.45, 0.0)
    with m.push((0, -depth, 0), (0, spin, 0)):
        _body(m, Pose(((-reach, 76.0, 4.0), (reach, 76.0, 4.0)), (UPWARD, UPWARD), lean=6.0, spin=t * 360.0))


def swing(t, yaw):
    """O ângulo das garras na tela, em graus no sentido do relógio a partir da direita, e o quanto
    da volta já passou, de 0 a 1."""
    done = float(np.interp(t, (0.36, 0.44, 0.56, 0.67, 0.78), (0.0, 0.16, 0.62, 0.94, 1.0)))
    return {0.0: 90.0, 180.0: 270.0}.get(yaw, 0.0) + SWEEP[0] + (SWEEP[1] - SWEEP[0]) * done, done


def _swipe(m, t, yaw):
    """Sai até a cintura com a pata armada atrás, varre a frente dela de um lado ao outro e
    abaixa. Começa e acaba só com o capacete de fora."""
    depth, high, armed = _stage(
        t,
        (0, BURIED, 8, 0),
        (0.12, 40, 20, 0.5),
        (0.3, RISEN, 30, 1),
        (0.44, RISEN, 22, 1),
        (0.56, RISEN, 12, 1),
        (0.8, RISEN + 1, 12, 1),
        (0.9, 38, 10, 0.6),
        (1, BURIED, 8, 0),
    )
    angle, done = swing(t, yaw)
    # O tronco vira e pende para o lado da pata, e o rosto fica um pouco atrás dele.
    twist = (40.0 - 108.0 * done) * armed
    p = Pose(
        ((-24.0, depth + 8.0, 18.0), (24.0, 34.0, 14.0)),
        (GRASPING, GRASPING),
        at=(0, -depth, 0),
        lean=(5.0 + 8.0 * math.sin(done * math.pi)) * armed,
        roll=14.0 * max(0.0, done - 0.3) * armed,
        twist=twist,
        face=max(0.0, -twist - 20.0) * 0.55,
        look=4.0,
        hot=0.0 < done < 1.0,
        spin=t * 720.0,
        # Rente ao chão, por fora da beira do buraco, ele vai mais longe do que a tela mostra.
        long=3.0,
    )
    # Os dedos seguem o braço, com a palma para o chão.
    way = math.radians(angle)
    x, y = SWING[0] + (REACH[0] - CLAWS) * math.cos(way), SWING[1] + (REACH[1] - CLAWS) * math.sin(way)
    turn, waist = _torso(p)
    hand = turn.T @ (seen_at(x, y, high, yaw) / SIZE - waist)
    ahead = hand - _shoulder(1)
    _pit(m, 1.0)
    _place(m, p._replace(hands=(p.hands[0], mixed(p.hands[1], tuple(hand + (0, 16.0, 0)), armed)), fingers=(GRASPING, ((ahead[0], 0.0, ahead[2]), (0, -1.0, 0), 1.1))))


def _lying(hands, kick, fingers, high=0.0, flat=0.0, up=FACE_UP, turn=HEAD_LEFT, **more):
    """O corpo que saiu do chão, a partir do meio dele: high é a altura acima do repouso, up, para
    onde a barriga olha, e turn, para onde a cabeça aponta. flat é o quanto ele achata."""
    return Pose(hands, fingers, at=(0, LYING + high - flat * 5.0, 0), up=up, turn=turn, waist=WAIST, kick=kick, **more)


def _paddling(t, reach=1.0):
    """As patas que batem no ar, cada uma no seu tempo: onde estão as mãos, o balanço das pernas e
    para onde apontam os dedos."""
    a, b, c, d = (math.sin((t + share) * TAU) for share in (0.0, 0.45, 0.25, 0.75))
    hands = ((-25.0 - 3.0 * a, 33.0 + 6.0 * a, 32.0 * reach), (26.0 + 4.0 * b, 42.0 + 7.0 * b, 25.0 * reach))
    return hands, (4.0 * c, 4.0 * d), tuple(_begging(22.0 * wave) for wave in (a, b))


def _belly(t):
    """De barriga para cima, inteira fora da terra, sem conseguir se virar."""
    rock = math.sin(t * TAU)
    return _lying(*_paddling(t), up=FACE_UP + rock * 4.0, look=10.0 + rock * 3.0, mood="spiral")


def _shown(way):
    """Para onde apontam os dedos que a tela mostra a way graus, e a palma virada para a câmera."""
    way = math.radians(way)
    return screen_way(math.cos(way), math.sin(way), 0.0), np.cross(screen_way(1.0, 0.0, 0.0), screen_way(0.0, -1.0, 0.0))


def _whet(t):
    """Ainda de costas, ela se encolhe, volta a olhar e afia uma garra na outra, duas vezes, por cima
    da barriga."""
    k = round(t * (len(WHETTED) - 1))
    slid = 12.0 * WHETTED[k]
    shake = tremble(t) * 1.2 if k > 7 else 0.0
    p = _lying((), (3.0, -9.0), (), up=FACE_UP + 8.0, turn=HEAD_LEFT + 10.0, look=-8.0, spin=t * 720.0, sparks=k if k < 8 and WHETTED[k] > 0.0 else None)
    # As garras se cruzam: as de uma mão ficam em pé, e as da outra correm por elas.
    return _held(p, 0.0, (7.0, -32.0 + shake, 60.0, *_shown(282.0), 1.5), (-38.0 + slid, -72.0, 60.0, *_shown(14.0), 1.5))


def _sparkling(m, k):
    """As faíscas do quadro k saltam para a direita, para onde a garra corre."""
    at = seen_at(14.0, -62.0, 110.0, 0.0) / SIZE
    for i in range(6):
        way, far = math.radians(-92.0 + i * 31.0 + k * 9.0), 7.0 + (i * 5 + k * 3) % 9
        ahead = screen_way(math.cos(way), math.sin(way), 0.0)
        m.limb(at + ahead * far, at + ahead * (far + 4.0), 1.2, 0.6, SPARKS[i % 2])


def _rake(t):
    """Ela gira nas costas, com um braço esticado para cada lado e as garras rente ao chão."""
    angles, _clockwise = RAKE.swing(t, 0.0)
    p = _lying((), (-4.0, -4.0), (), turn=HEAD_LEFT - 8.0 - 62.0 * t, look=-6.0, hot=True, spin=t * 720.0)
    # O meio dos ombros fica no meio da volta.
    turn, waist = _torso(p)
    off = seen_at(0.0, RAKE.middle, 20.0, 0.0) / SIZE - (waist + turn @ np.array([0, 25.0, 1.0]))
    p = p._replace(at=(p.at[0] + off[0], p.at[1], p.at[2] + off[2]))
    hands = []
    for angle in angles:
        way = math.radians(angle)
        x, y = (RAKE.reach[0] - CLAWS * 2.6) * math.cos(way), (RAKE.reach[1] - CLAWS * 2.2) * math.sin(way) + RAKE.middle
        hands.append((x, y, 20.0, *_shown(math.degrees(math.atan2(math.sin(way) * RAKE.reach[1], math.cos(way) * RAKE.reach[0]))), 1.7))
    return _held(p, 0.0, *hands)


def _flung(m, t):
    """A pedra a acertou na cabeça: ela salta da terra, gira no ar e cai de costas."""
    high, up, turn, flat = _stage(
        t,
        (0, -6, 0, 0, 0.6),
        (0.17, 34, 6, 22, 0),
        (0.34, 58, 0, 48, 0),
        (0.5, 64, -18, 72, 0),
        (0.67, 48, -38, 86, 0),
        (0.84, 6, FACE_UP, HEAD_LEFT, 0.6),
        (1, 7, FACE_UP - 4, HEAD_LEFT, 0),
    )
    landed = t > 0.75
    if t < 0.3:
        _pit(m, 1.0)
    spread = ((-40.0, 62.0, 6.0), (40.0, 62.0, 6.0)), (-3.0, 5.0), (UPWARD, UPWARD)
    limbs = _paddling(0.1, 1.15) if landed else spread
    _place(m, _lying(*limbs, high, flat, up, turn, look=4.0 if landed else -16.0, mood="spiral" if landed else "pain"))


def _roll(m, t):
    """Volta a si: junta as patas, vira de bruços e mergulha de cabeça na terra."""
    high, up, turn = _stage(
        t,
        (0, 0, FACE_UP - 10, HEAD_LEFT),
        (0.14, 5, -20, HEAD_LEFT),
        (0.28, 8, 35, 92),
        (0.42, 14, 60, 104),
        (0.56, 34, 30, 150),
        (0.7, 18, 8, 176),
        (0.84, -22, 4, 180),
        (1, -70, 0, 180),
    )
    if t > 0.5:
        _pit(m, np.interp(t, (0.5, 0.7), (0.5, 1.0)))
        if t > 0.8:
            _heap(m, 30.0, 17.0 * (t - 0.8) / 0.2, 0.0)
    tucked = ((-20.0, 34.0, 26.0), (22.0, 36.0, 22.0)), (6.0, 6.0), (_begging(), _begging())
    diving = ((-15.0, 74.0, 6.0), (15.0, 74.0, 6.0)), (-4.0 + 9.0 * math.sin(t * 40.0), -4.0 - 9.0 * math.sin(t * 40.0)), (UPWARD, UPWARD)
    _place(m, _lying(*(tucked if t < 0.35 else diving), high, up=up, turn=turn, mood="glare" if t > 0.1 else "spiral", hot=t > 0.5, spin=t * 1440.0))


def _reel(_t):
    """O último golpe, já de costas: as quatro patas se esticam para o alto."""
    limbs = ((-20.0, 34.0, 40.0), (30.0, 42.0, 30.0)), (8.0, 8.0), (_begging(-8.0), _begging(-8.0))
    return _lying(*limbs, high=5.0, up=FACE_UP - 8.0, look=-10.0, mood="pain")


def _fallen(_t):
    """As patas caem para os lados, e a lanterna se apaga."""
    limbs = ((-42.0, 30.0, 2.0), (42.0, 34.0, 2.0)), (0.0, -3.0), (DOWNWARD, UPWARD)
    return _lying(*limbs, flat=0.4, look=-6.0, mood="spiral", lit=False)


# O que é só ela, contado em números.
POSES = {"idle": _idle, "rest": _rest, "belly": _belly, "snap_windup": _whet, "snap": _rake, "reel": _reel, "fallen": _fallen}


# ------------------------------------------------------------------ debaixo da terra


def _clods(m, t, count=7):
    """Os torrões que ela joga para trás enquanto corre."""
    for i in range(count):
        share = (t + i / count) % 1.0
        side = math.sin(i * 2.6) * (10.0 + 16.0 * share)
        high = 7.0 + 62.0 * share * (1.0 - share)
        m.ball((side, high, -12.0 - 26.0 * share), 3.4 * (1.0 - 0.6 * share), DIRT if i % 2 else CRUST)


def mound(clip, t):
    """O monte que corre debaixo do chão, com o capacete aceso de fora: é tudo o que se vê dela.
    No aviso, ela para e sobe até os olhos, com as garras na beira do buraco."""
    m = figure(SIZE)
    m.hole = 0.0
    if clip == "warn":
        shake = math.sin(t * TAU * 2.0) * 0.8
        _heap(m, 33.0, 9.0, t)
        with m.push((shake, 20.0, 3.0), (6.0, 0, 0)):
            _head(m, "glare", aim=150.0)
        for side in (-1, 1):
            _hand(m, (side * 26.0 + shake, 9.0, 13.0), (112, side * 16, 0), 0.9)
    else:
        bob = math.sin(t * TAU) * 0.9
        _heap(m, 28.0, 14.0, t)
        _clods(m, t)
        with m.push((0, 13.0 + bob, 1.0), (8.0 + bob * 2.0, 0, 0)):
            _helmet(m)
    m.pop()
    return m
