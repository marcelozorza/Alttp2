"""A peça grande no meio da parede do fundo da sala do chefe, que diz de quem é
aquela sala. Ocupa o vão entre as duas tochas do meio, e o que ficaria pendurado
atrás dela não entra (RoomDecor)."""

import math
from functools import partial

import numpy as np

from .. import glass, palette
from ..sdf import Material, Model
from . import gorilla
from .furniture import HOLLOW, aged, sitting_hound
from .props import BONE, DARK_IRON, GOLD, IRON, SNOW, grain


def _drape(m, x, side, top, foot, half, tie):
    """Cortina de veludo presa por um cordão. side é o lado para onde o cordão a puxa, e
    tie, a altura dele."""
    folds = 9
    for i in range(folds):
        at = (i / (folds - 1) - 0.5) * 2
        out = 1.0 - 2.0 * (i % 2)
        tone = Material("red", shift=-0.16 + 0.05 * (i % 2))
        high = (x + at * half, top, -9 + out)
        waist = (x + side * half * 0.62 + at * half * 0.26, tie, -6 + out * 0.8)
        low = (x + side * half * 0.44 + at * half * 0.62, foot, -7 + out)
        m.limb(high, waist, half * 0.20, half * 0.11, tone, blend=1.0)
        m.limb(waist, low, half * 0.11, half * 0.17, tone, blend=1.0)
    m.ring((x + side * half * 0.62, tie, -6), half * 0.36, 1.7, GOLD, rot=(0, 0, side * 8))
    m.limb((x + side * half * 0.40, tie - 2, 1), (x + side * half * 0.36, tie - 13, 2), 1.5, 2.6, GOLD)


def royal_dais():
    """O trono do Rei de Ferro no alto de três degraus, com o tapete subindo até ele, entre
    duas cortinas."""
    m = Model()
    stone, edge = aged("keep_wall", -0.18), Material("gold", shift=-0.18)
    red, hem = Material("red", shift=-0.30), Material("gold", shift=-0.12)
    for i, (half, front) in enumerate(((104, 30), (88, 20), (72, 10))):
        high = 4.4 * i
        m.box((0, high + 2.2, front - 26), (half, 2.2, 26), stone, round=0.7)
        m.box((0, high + 3.9, front - 0.6), (half, 0.7, 0.9), edge, round=0.3)
        m.box((0, high + 2.6, front - 25), (33, 2.4, 26), red, round=0.6)
        for side in (-1, 1):
            m.box((side * 31.0, high + 2.8, front - 25), (1.4, 2.4, 26), hem, round=0.4)
    for side in (-1, 1):
        _drape(m, side * 63, side, 112, 13, 27, 52)
    with m.push((0, 12.6, -9)):
        _throne(m)
    return m


def _throne(m):
    """Encosto largo, almofada vermelha e a coroa no alto."""
    dark, velvet = Material("gold", shift=-0.24, gloss=0.3), Material("red", shift=-0.12, paint=_tufted)
    m.box((0, 30, -8), (24, 30, 2.6), dark, round=1.6)
    m.box((0, 36, -5.4), (19.4, 20, 1.6), velvet, round=1.4)
    for side in (-1, 1):
        m.limb((side * 24.4, 0, -7), (side * 24.4, 61, -7), 3.2, 3.0, GOLD)
        m.ball((side * 24.4, 65.0, -7), 4.8, GOLD)
        m.box((side * 23.4, 19.4, 3), (3.4, 2.2, 12), GOLD, round=1.0)
        m.limb((side * 23.4, 0, 13), (side * 23.4, 19, 13), 2.8, 2.8, GOLD)
        m.ball((side * 23.4, 20.6, 15), 4.2, GOLD)
    m.box((0, 7.0, 3), (21.4, 5.4, 11.0), dark, round=1.0)
    m.box((0, 13.6, 3.4), (20.4, 2.8, 11.0), Material("red", shift=-0.02), round=2.4)
    m.box((0, 60.4, -7), (18, 2.6, 2.6), GOLD, round=0.8)
    for x, tall in ((-14.4, 8), (-7.4, 11), (0, 15), (7.4, 11), (14.4, 8)):
        m.limb((x, 61, -7), (x, 61 + tall, -7), 3.2, 1.0, GOLD)
        m.ball((x, 62.4 + tall, -7), 2.0, Material("red", gloss=0.9, shift=0.12))


def _tufted(local, _model, _part):
    """Veludo em losangos largos, com um botão de ouro em cada cruzamento."""
    a, b = (local[:, 0] + local[:, 1]) / 13.0, (local[:, 0] - local[:, 1]) / 13.0
    near = np.maximum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    seam = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) < 0.06
    knob = near < 0.13
    return {"gold": knob}, np.where(knob, 0.28, np.where(seam, -0.16, 0.0)).astype(np.float32)


def _torn(way, local, _model, _part):
    """Corda grossa enrolada na coluna. As unhas da pantera a rasgaram em faixas inclinadas, e a
    madeira aparece embaixo. way é o lado para onde os rasgos caem."""
    x, y, z = local.T * np.array([[way], [1.0], [1.0]], np.float32)
    around = np.arctan2(x, z)
    seam = (y + around * 0.8 + 200.0) % 5.0 < 1.5
    # Quatro unhas por golpe, e três golpes, cada um num lado e numa altura.
    cut, lit = np.zeros(len(x), bool), np.zeros(len(x), bool)
    for middle, turn in ((-12.0, -0.42), (9.0, 0.36), (24.0, -0.30)):
        down = y - middle
        claw = (around - turn) * 13.0 + down * 0.30
        inside = (np.abs(claw) < 9.4) & (np.abs(down) < 8.6 - np.abs(claw) * 0.34)
        cut |= inside & (claw % 4.8 < 2.4)
        lit |= inside & (claw % 4.8 > 4.0)
    tone = np.where(seam, -0.22, 0.0) + np.where(lit, 0.16, 0.0)
    return {"brown": cut}, np.where(cut, -0.10, tone).astype(np.float32)


def claw_posts():
    """O canto da pantera: dois postes de arranhar do tamanho dela, com a corda em farrapos. O
    da esquerda tem a cama no alto, com encosto de orelhas, e o da direita, o novelo e o rato de
    pano. O meio é do encaixe do frisbee, que está na parede."""
    m = Model()
    wood = grain("wood", -0.12, axis=0)
    loose = Material("tan", shift=0.06)
    plush, dark = Material("red", shift=-0.10, contrast=0.8), Material("red", shift=-0.24, contrast=0.8)
    for side in (-1, 1):
        x = side * 81.0
        m.box((x, 3.4, 0), (25.0, 3.4, 15.0), wood, round=1.0)
        m.cylinder((x, 40.0, -2), 13.4, 34.0, Material("tan", shift=-0.02, paint=partial(_torn, -side)))
        for y in (8.6, 72.0):
            m.ring((x, y, -2), 13.0, 2.4, DARK_IRON)
        for i, (way, y, long) in enumerate(((-0.9, 30.0, 9.0), (0.7, 52.0, 11.0), (0.2, 27.0, 7.0), (1.2, 34.0, 8.0))):
            out = np.array([math.sin(way) * 13.6, 0, math.cos(way) * 13.6 - 2])
            root = np.array([x, y, 0]) + out
            m.limb(root, root + (side * (2.0 - i), -long, 2.0), 1.2, 0.6, loose)
        m.box((x, 77.0, -2), (21.0, 2.4, 16.0), wood, round=1.0)
    m.ball((-81, 81.6, -1), (19.0, 4.4, 14.0), plush)
    m.ball((-81, 85.0, -13), (17.0, 9.0, 3.6), dark)
    for side in (-1, 1):
        m.limb((-81 + side * 11.0, 88.0, -13), (-81 + side * 15.0, 98.0, -13.6), 5.6, 1.2, dark, blend=2)
    # O novelo, com o fio que desce pela frente do poste.
    m.ball((78.0, 89.6, -1), (11.4, 11.0, 11.4), Material("teal", shift=-0.14, paint=_yarn, contrast=0.8))
    strand = [(84.0, 81.0, 8.0), (72.0, 79.6, 13.6), (68.6, 70.0, 15.0), (70.0, 60.0, 14.6)]
    for a, b in zip(strand, strand[1:]):
        m.limb(a, b, 1.0, 1.0, Material("teal", shift=0.0))
    _toy_mouse(m, (97.0, 74.6, 13.0))
    return m


def _yarn(local, _model, _part):
    """Os fios do novelo, enrolados em três sentidos."""
    x, y, z = local.T
    turn = np.floor(np.arctan2(y, x) * 1.5 + z * 0.10) % 3
    line = np.select([turn == 0, turn == 1], [x + y * 0.3, y - x * 0.4], x - y + z * 0.4)
    return {}, np.where((line + 60.0) % 4.0 < 1.4, -0.20, 0.0).astype(np.float32)


def _toy_mouse(m, at):
    """O rato de pano pendurado pelo rabo, com um remendo."""
    x, y, z = at
    felt = Material("iron", shift=0.16)
    m.limb((x, y, z), (x, y - 19.0, z), 0.9, 0.9, Material("bone", shift=-0.06))
    m.ball((x, y - 28.0, z), (6.6, 9.6, 5.8), felt)
    for side in (-1, 1):
        m.ball((x + side * 5.4, y - 32.0, z + 2.0), (3.8, 3.8, 1.6), Material("pink", shift=-0.18))
        m.ball((x + side * 2.6, y - 35.6, z + 4.4), 1.0, HOLLOW)
    m.ball((x, y - 38.0, z + 2.0), 1.4, Material("pink", shift=-0.06))


# A engrenagem mestra do moinho: dentes e raios da roda grande e das duas pequenas, e o
# raio de cada uma. Os dentes têm o mesmo passo, e a pequena gira o contrário da grande.
TEETH, SPOKES = (32, 8), (8, 4)
GEARS = (80.0, 20.0)


def master_gear(turn=0.0):
    """A roda que move o moinho inteiro, meio enfiada no piso, com um carrete de cada lado.
    turn, de 0 a 1, é o ponto do laço: um raio da roda grande no lugar do vizinho."""
    m = Model()
    # O que passa do chão para baixo fica dentro da fenda, que ninguém vê.
    m.hole = 0.0
    spin = turn * 360.0 / SPOKES[0]
    big, small = GEARS
    m.push((0, 6, -4))
    _cog(m, big, TEETH[0], SPOKES[0], spin, 5.4, plates=True)
    m.pop()
    lift = math.radians(35.0)
    for side in (-1, 1):
        at = side * math.cos(lift) * (big + small), 6 + math.sin(lift) * (big + small), -4
        # Um dente da pequena cai no vão de dois da grande.
        ratio = TEETH[0] / TEETH[1]
        mesh = math.degrees(lift) if side > 0 else 180.0 - math.degrees(lift)
        phase = 180.0 / TEETH[1] + mesh * (1 + ratio) + 180.0
        with m.push(at):
            _cog(m, small, TEETH[1], SPOKES[1], phase - spin * ratio, 3.4)
        m.box((at[0], 30, -14), (5.4, 34, 4.4), grain("wood", -0.20), round=0.8)
    # A soleira tapa o que fica debaixo do piso.
    m.box((0, 5.2, 12), (100, 5.2, 7), grain("wood", -0.14, axis=0), round=1.0)
    for x in (-88, -44, 0, 44, 88):
        m.box((x, 5.4, 12), (4.0, 5.8, 7.8), DARK_IRON, round=0.6)
        m.ball((x, 6.4, 20.0), 1.8, IRON)
    return m


def _cog(m, radius, teeth, spokes, turn, thick, plates=False):
    """Roda dentada de pé, de frente para quem joga. turn são os graus que ela já girou, e
    plates põe a chapa de ferro que prende cada raio no aro."""
    rim, light = Material("wood", shift=-0.12), Material("wood", shift=0.02)
    with m.push(rot=(90 - 4, 0, 0)), m.push(rot=(0, turn, 0)):
        m.ring((0, 0, 0), radius - thick * 1.6, thick, rim)
        m.ring((0, thick * 0.5, 0), radius - thick * 1.6, thick * 0.62, light)
        for i in range(teeth):
            a = math.tau * i / teeth
            m.box((math.cos(a) * radius, 0, math.sin(a) * radius), (thick * 0.95, thick * 0.6, thick * 0.62), Material("wood", shift=0.06), rot=(0, -math.degrees(a), 0), round=0.7)
        for i in range(spokes):
            a = math.tau * i / spokes
            reach = radius - thick * 2.0
            at = lambda far: (math.cos(a) * far, 0, math.sin(a) * far)
            m.box(at(reach / 2), (reach / 2, thick * 0.46, thick * 0.66), grain("wood", -0.02, axis=0), rot=(0, -math.degrees(a), 0), round=0.6)
            if plates:
                m.box(at(radius - thick * 1.6), (thick * 1.5, thick * 1.12, thick * 0.92), DARK_IRON, rot=(0, -math.degrees(a), 0), round=0.7)
        m.cylinder((0, thick * 0.4, 0), radius * 0.20 + 1.6, thick * 0.8, DARK_IRON, round=0.9)
        m.cylinder((0, thick * 1.1, 0), radius * 0.10 + 1.0, thick * 0.5, GOLD, round=0.7)


def great_fountain(flow=0.0):
    """A fonte grande do templo: a água cai da boca de um cão enorme, num tanque guardado
    por outros dois. flow, de 0 a 1, é o ponto do laço em que a água está."""
    m = Model()
    stone, pale = aged("stone_wall", 0.06), aged("stone_wall", 0.16, seed=1.4)
    dark = Material("stone_wall", shift=-0.20)
    # O arco: fundo escuro, colunas e aduelas.
    m.box((0, 38, -12), (40, 38, 3), dark, round=0.6)
    m.cylinder((0, 55, -12), 39, 3, dark, rot=(90, 0, 0), round=0.6)
    for side in (-1, 1):
        m.box((side * 42, 28, -8), (6.4, 28, 6), stone, round=0.8)
        m.box((side * 42, 54.4, -7), (8.0, 2.2, 7), pale, round=0.8)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        lift = 0.10 if i % 2 else 0.0
        wide = 7.4 if i != 4 else 8.4
        m.box((math.cos(a) * 42, 56 + math.sin(a) * 32, -7), (6.2, wide, 5 + (i == 4) * 2.0), aged("stone_wall", 0.04 + lift, seed=i * 1.3), rot=(0, 0, math.degrees(a)), round=1.0)
    _spout(m, (0, 54, -4), 1.62, flow)
    _tank(m, 62, flow)
    for side in (-1, 1):
        with m.push((side * 84, 0, 1), scale=0.98):
            _guardian(m, -side * 14)
    return m


def _running(flow, pitch=0.42):
    """Água que corre para baixo: riscos claros que descem um passo a cada volta do laço."""

    def paint(_local, model, _part):
        band = np.sin(model[:, 1] * pitch + flow * math.tau + np.sin(model[:, 0] * 0.9) * 1.1)
        return {}, np.where(band > 0.45, 0.20, np.where(band < -0.75, -0.10, 0.0)).astype(np.float32)

    return Material("frost", shift=0.10, contrast=0.5, paint=paint)


def _spout(m, at, size, flow):
    """Cabeça de cão de pedra com a água caindo da boca até o tanque."""
    stone = aged("stone_wall", 0.14, seed=2.2)
    with m.push(at, scale=size):
        m.ball((0, 0, 0), (11.4, 10.0, 8.0), stone)
        m.ball((0, 3.4, 4.6), (7.6, 3.6, 3.8), stone, blend=2)
        m.ball((0, -2.6, 7.0), (7.0, 4.6, 6.4), stone, blend=3)
        m.ball((0, 0.6, 12.8), (3.0, 2.2, 1.6), Material("stone_wall", shift=-0.30))
        for side in (-1, 1):
            m.limb((side * 8.0, 6.6, -1.0), (side * 14.6, 5.4, 0.6), 4.0, 3.6, stone, blend=2)
            m.limb((side * 14.6, 5.4, 0.6), (side * 16.8, -5.6, 2.6), 3.6, 2.4, stone, blend=2)
            m.ball((side * 4.8, -3.6, 9.0), (3.4, 3.4, 4.0), stone, blend=1)
            m.stamp((side * 4.6, 2.6, 7.4), ["kkkk", "kwkk", "kkkk"], {"k": palette.RAMPS["stone_wall"][0], "w": palette.RAMPS["frost"][5]}, (side * 0.3, 0, 1), depth=8)
        m.ball((0, -7.4, 7.8), (4.8, 2.6, 3.4), HOLLOW)
        for side in (-1, 1):
            m.limb((side * 3.6, -5.6, 10.8), (side * 3.4, -8.6, 11.0), 1.1, 0.5, BONE)
    x, y, z = at
    water = _running(flow)
    top, front = y - 7.0 * size, z + 9.0 * size
    for i in range(-2, 3):
        lean = i * 1.9
        m.limb((x + lean, top, front), (x + lean * 1.4, top - 7, front + 4), 2.6, 2.8, water)
        m.limb((x + lean * 1.4, top - 7, front + 4), (x + lean * 2.0, 13, front + 6), 2.8, 3.4, water)


def _tank(m, half, flow):
    """Tanque comprido de pontas redondas, com a água agitada debaixo da queda."""
    rim, wall = aged("stone_wall", 0.18, seed=0.7), _mossy(0.02, 1.6, 2.1)
    back, front, high = -2.0, 24.0, 13.0
    deep, middle = (front - back) / 2, (front + back) / 2

    def pool(grow, y, thick, material, soft):
        m.box((0, y, middle), (half - deep, thick, deep + grow), material, round=soft)
        for side in (-1, 1):
            m.cylinder((side * (half - deep), y, middle), deep + grow, thick, material, round=soft)

    pool(-1.0, high / 2 - 1, high / 2 - 1, wall, 0.8)
    pool(1.4, 1.6, 1.6, wall, 0.8)
    pool(1.2, high - 1.6, 2.0, rim, 0.9)

    def rippled(_local, model, _part):
        x, z = model[:, 0], model[:, 2] - 17
        r = np.hypot(x * 0.62, z * 1.5)
        ring = np.sin(r * 0.72 - flow * math.tau)
        return {}, np.where(ring > 0.70, 0.22, np.where(ring < -0.86, -0.08, 0.0)).astype(np.float32)

    pool(-3.4, high - 0.1, 0.9, Material("blue", shift=0.0, contrast=0.6, paint=rippled), 0.3)
    foam = Material("frost", shift=0.34)
    for i in range(9):
        a = i * 2.4 + 0.5
        reach = 5.0 + 7.0 * ((flow + i / 9) % 1.0)
        size = 2.2 * (1.15 - ((flow + i / 9) % 1.0))
        m.ball((math.cos(a) * reach * 1.7, high + 1.2, 16.0 + math.sin(a) * reach * 0.42), size, foam)


def _mossy(shift, height, seed):
    """Pedra com musgo escuro ao pé, que sobe mais nuns pontos do que noutros."""

    def paint(_local, model, _part):
        x, y, z = model.T
        chip = np.sin(x * 0.61 + seed) * np.sin(y * 0.53 + z * 0.4 + seed * 1.7) + 0.4 * np.sin(x * 1.7 + y * 1.3)
        creep = 3.2 * np.sin(x * 0.13 + seed * 3) + 1.8 * np.sin(x * 0.41 + z * 0.3 + seed) + 0.9 * np.sin(x * 1.3 + seed)
        green = y < height + creep
        lit = green & (y > height + creep - 1.4)
        return {"green": green}, np.where(green, np.where(lit, -0.02, -0.20), np.where(chip > 0.92, -0.14, 0.0)).astype(np.float32)

    return Material("stone_wall", shift=shift, paint=paint)


def _guardian(m, turn=0.0):
    """O cão de guarda da fonte no pedestal dele. turn é para onde ele olha."""
    base, top = _mossy(-0.02, 1.4, 1.1), aged("stone_wall", 0.10, seed=0.3)
    m.box((0, 5.4, 0), (17.0, 5.4, 12.0), base, round=0.9)
    m.box((0, 12.0, 0), (18.4, 1.8, 13.4), top, round=0.8)
    with m.push((0, 13.6, -1.0), (0, turn, 0)):
        sitting_hound(m, aged("stone_wall", 0.12, "leaf_dry", 0.0, 0.4))


def _glazed(at, half, tall, figure):
    """O vidro de um vitral de pé com o meio em at."""

    def paint(_local, model, _part):
        ramps, tone, _lead = glass.lancet(model[:, 0] - at[0], model[:, 1] - at[1], half, tall, figure)
        return ramps, ((tone + 0.5) / 6 - 0.5).astype(np.float32)

    return Material("purple", glow=0.5, paint=paint)


def _window(m, x, low, half, high, figure):
    """Vitral de pé: o vidro, a moldura de mármore em ponta e o peitoril."""
    frame = Material("castle_wall", shift=0.10)
    spring, middle = high - half * 1.05, (low + high) / 2
    panes = _glazed((x, middle), half, (high - low) / 2, figure)
    with m.push((x, middle, -12)):
        m.box((0, (spring - high) / 2, 0), (half, (spring - low) / 2, 1.0), panes)
        # O arco em ponta, em fatias que estreitam.
        for i in range(8):
            up = (i + 0.5) / 8
            m.box((0, spring - middle + up * (high - spring), 0), (half * glass.narrow(up), (high - spring) / 16 + 0.1, 1.0), panes)
    for side in (-1, 1):
        m.box((x + side * (half + 2.2), (low + spring) / 2, -10), (2.2, (spring - low) / 2, 3.2), frame, round=0.7)
        last = (x + side * (half + 2.2), spring)
        for i in range(1, 6):
            up = i / 5
            to = (x + side * (half + 2.2) * glass.narrow(up), spring + up * (high - spring + 2.4))
            m.limb((*last, -10), (*to, -10), 2.6, 2.6, frame)
            last = to
    m.box((x, low - 1.6, -8), (half + 6.0, 2.0, 5.0), Material("castle_wall", shift=0.18), round=0.8)


def _marble(shift, seed):
    """Mármore claro com veios tortos."""

    def paint(_local, model, _part):
        x, y, z = model.T
        vein = np.abs(np.sin(x * 0.11 + y * 0.17 + z * 0.09 + 1.6 * np.sin(x * 0.07 - y * 0.12 + seed) + seed))
        return {}, np.where(vein < 0.06, -0.13, 0.0).astype(np.float32)

    return Material("castle_floor", shift=shift, paint=paint)


def _paw_marks(local, _model, _part):
    """As patas que ficaram na poeira do alto do pedestal, de quem saiu andando."""
    x, y, z = local.T
    marks = np.zeros(len(local), bool)
    for at, deep in ((-13, -4), (-9, 5), (9, -5), (13, 4)):
        u, v = (x - at) / 4.4, (z - deep) / 3.6
        marks |= (u / 0.62) ** 2 + ((v + 0.34) / 0.46) ** 2 < 1
        for toe, out in ((-0.80, 0.34), (-0.28, 0.86), (0.28, 0.86), (0.80, 0.34)):
            marks |= np.hypot(u - toe, v - out) < 0.32
    return {}, np.where((y > 1.4) & marks, -0.34, 0.0).astype(np.float32)


def empty_plinth():
    """O pedestal da mansão de onde a estátua do cão desceu, entre os cordões de veludo e
    diante dos vitrais em homenagem a ela."""
    m = Model()
    trim = Material("gold", shift=-0.10, gloss=0.3)
    _window(m, *glass.TRIPTYCH[0])
    for side in (-1, 1):
        x, low, half, high, figure = glass.TRIPTYCH[1]
        _window(m, side * x, low, half, high, figure)
        with m.push((side * 34, 0, -8)):
            _column(m, 80)
        with m.push((side * 78, 0, -8)):
            _column(m, 70)
    # O pedestal, com a placa de ouro e a poeira em volta das patas.
    for low, high, half, deep in ((0, 5, 40, 19), (5, 9, 35, 15)):
        m.box((0, (low + high) / 2, 3), (half, (high - low) / 2, deep), _marble(0.02, low), round=0.8)
    m.box((0, 19, 2), (28, 10, 11), _marble(0.10, 1.7), round=0.8)
    m.box((0, 30.4, 2), (32, 2.0, 14), Material("castle_floor", shift=0.16, paint=_paw_marks), round=0.6)
    m.box((0, 27.6, 2), (30, 1.0, 12.4), trim, round=0.4)
    m.box((0, 18.6, 13.2), (13, 5.4, 0.9), trim, round=0.5)
    m.stamp((0, 18.6, 14.4), ["d...........d", "dd.........dd", ".ddddddddddd.", "dd.........dd", "d...........d"], {"d": palette.RAMPS["gold"][0]}, depth=5)
    for at, size, turn in (((-26, 2.4, 25), 4.0, 20), ((-20, 1.8, 28), 2.4, 60), ((24, 2.0, 27), 3.0, 130), ((30, 1.6, 23), 2.2, 10)):
        m.stone(at, (size, size * 0.7, size * 0.8), _marble(0.12, turn), rot=(0, turn, 0), sits=size * 0.4)
    posts = {side: ((side * 100, 2), (side * 78, 20), (side * 46, 22)) for side in (-1, 1)}
    for side in (-1, 1):
        for x, z in posts[side]:
            _stanchion(m, x, z)
        for a, b in zip(posts[side], posts[side][1:]):
            _rope(m, (a[0], 23.0, a[1]), (b[0], 23.0, b[1]), 7.0)
        # O cordão do meio arrebentou quando ela passou.
        x, z = posts[side][2]
        _rope(m, (x, 23.0, z), (x - side * 5.0, 2.0, z + 1.5), -2.0)
        _rope(m, (x - side * 5.0, 2.0, z + 1.5), (x - side * 13.0, 1.6, z + 4.0), 0.0)
    return m


def _column(m, high):
    """Coluna fina de mármore com base e capitel de ouro."""
    marble, trim = _marble(0.06, high), Material("gold", shift=-0.10, gloss=0.3)
    m.box((0, 3.0, 0), (6.4, 3.0, 5.4), marble, round=0.7)
    m.cylinder((0, high / 2, 0), 4.2, high / 2 - 4, marble, top=3.8, round=0.6)
    m.cylinder((0, 7.4, 0), 5.2, 1.4, trim, round=0.6)
    m.cylinder((0, high - 5.0, 0), 5.0, 1.4, trim, round=0.6)
    m.box((0, high - 1.6, 0), (6.4, 2.2, 5.4), marble, round=0.7)


def _stanchion(m, x, z):
    m.cylinder((x, 1.2, z), 5.0, 1.2, GOLD, top=4.0, round=0.6)
    m.limb((x, 2.0, z), (x, 23.0, z), 1.5, 1.3, GOLD)
    m.ball((x, 26.0, z), 2.7, GOLD)
    m.cylinder((x, 22.6, z), 2.4, 0.8, GOLD, round=0.4)


def _rope(m, a, b, drop):
    """Cordão de veludo de a até b, com drop de barriga."""
    velvet, steps = Material("red", shift=0.0), 7
    spots = [[a[k] + (b[k] - a[k]) * t for k in range(3)] for t in (i / steps for i in range(steps + 1))]
    for i, spot in enumerate(spots):
        spot[1] -= drop * 4 * (i / steps) * (1 - i / steps)
    for start, end in zip(spots, spots[1:]):
        m.limb(start, end, 1.9, 1.9, velvet)


def _old_bone(shift, seed):
    """Osso de muito tempo, com lascas e um pouco de neve por cima."""

    def paint(_local, model, _part):
        x, y, z = model.T
        chip = np.sin(x * 0.47 + seed) * np.sin(y * 0.61 + z * 0.35 + seed * 1.7) + 0.4 * np.sin(x * 1.3 + y * 1.1)
        return {}, np.where(chip > 0.96, -0.15, 0.0).astype(np.float32)

    return Material("bone", shift=shift, paint=paint)


def whale_bones():
    """A ossada de uma baleia meio enterrada na neve: o caranguejo mora na sombra das
    costelas dela."""
    m = Model()
    m.hole = 0.0
    bone, inner = _old_bone(0.06, 0.4), _old_bone(-0.16, 1.9)
    # O espinhaço: um arco que sobe atrás da cabeça e desce até a cauda.
    back = lambda t: (-30 + 112 * t, 66 - 6 * t - 40 * t * t + 14 * math.sin(math.pi * t), -4 - 4 * t)
    count = 20
    for i in range(count):
        x, y, z = back(i / (count - 1))
        size = 5.8 - 2.8 * i / (count - 1)
        m.ball((x, y, z), (size * 0.92, size, size), bone)
        m.limb((x, y, z), (x + size * 0.8, y + size * 2.0, z - 1), size * 0.46, size * 0.22, bone, blend=0.6)
    for i in range(8):
        x, y, z = back((i * 1.75 + 0.9) / (count - 1))
        for near, material in ((-1, inner), (1, bone)):
            lean, wide = 5.0 + i * 0.7, (15.0 - i * 0.8) * near
            last, thick = (x, y - 1, z), 3.0 - i * 0.12
            for k in range(1, 7):
                t = k / 6
                to = (x + lean * math.sin(math.pi * t * 0.8) + (3 if near < 0 else 0), y * (1 - t) - 2 * t, z + wide * math.sin(math.pi * min(1.0, t * 0.92 + 0.02)))
                m.limb(last, to, thick, thick - 0.2, material, blend=0.4)
                last, thick = to, thick - 0.2
    _whale_skull(m, (-56, 29, 1), bone, inner)
    # A cauda, em leque, saindo da neve.
    x, y, z = back(1.0)
    for lift, reach in ((76, 20), (54, 23), (30, 22), (8, 17)):
        a = math.radians(lift)
        m.limb((x, y, z), (x + math.cos(a) * reach, y + math.sin(a) * reach, z - 1), 2.6, 1.3, bone, blend=0.8)
    _drifts(m)
    return m


def _whale_skull(m, at, bone, inner):
    """O crânio deitado, de boca entreaberta para a esquerda, com a neve no alto."""
    with m.push(at):
        m.ball((14, 13, 0), (24, 20, 16), bone, blend=4)
        m.limb((8, 14, 1), (-40, -1, 5), 14.0, 5.0, bone, blend=5)
        m.limb((8, 22, 0), (-30, 9, 4), 6.0, 2.4, bone, blend=3)
        m.limb((18, -4, 6), (-10, -18, 11), 5.4, 5.0, bone, blend=2)
        m.limb((-10, -18, 11), (-44, -15, 9), 5.0, 3.0, bone, blend=2)
        # A órbita, a narina e a sombra da boca.
        m.ball((15, 9, 13.4), (6.6, 6.0, 4.4), HOLLOW)
        m.ball((-14, 11.4, 14.0), (4.4, 2.0, 3.0), HOLLOW, rot=(0, 0, 18))
        m.limb((10, -4, 0), (-34, -10, 2), 6.0, 3.0, inner)
        for i in range(8):
            x = -39 + i * 5.2
            m.limb((x, -5.0 + i * 0.7, 9.0 - i * 0.2), (x - 0.6, -10.6 + i * 0.7, 9.6 - i * 0.2), 1.5, 0.5, Material("bone", shift=0.20))


def _drifts(m):
    """A neve acumulada ao pé dos ossos e no alto deles."""
    low = Material("ice", shift=0.10)
    for x, z, wide, high, deep in (
        (-88, 6, 14, 10, 9), (-70, 12, 20, 12, 12), (-46, 9, 16, 7, 9), (-26, 4, 20, 17, 10), (-20, 14, 13, 7, 9),
        (2, 6, 15, 6, 9), (20, 11, 17, 9, 11), (40, 5, 15, 13, 10), (56, 10, 14, 6, 9), (76, 3, 19, 15, 10), (92, 6, 11, 7, 8),
    ):
        m.ball((x, 0, z), (wide, high, deep), low, blend=2.5)
    for x, y, z, wide in ((-46, 61, -1, 17), (-64, 50, 2, 11), (-25, 72, -4, 7), (-6, 73, -5, 7), (16, 69, -6, 6), (40, 57, -7, 5)):
        m.ball((x, y, z), (wide, 4.2, 7.0), SNOW, blend=3)


def gorilla_idol():
    """O ídolo das ruínas: um gorila de pedra que sai da parede da cintura para cima, partiu a viga
    ao meio e apoia os punhos no degrau. De cada lado, uma tigela com os cocos que lhe davam."""
    m = Model()
    m.hole = 0.0
    stone, pale = _overgrown(0.04, 3.0, 0.9), _overgrown(0.13, 0.0, 2.4)
    for low, high, half, front in ((0, 5, 104, 22), (5, 10, 98, 14)):
        m.box((0, (low + high) / 2, front - 16), (half, (high - low) / 2, 16), stone, round=0.9)
    m.box((0, 32, -13), (92, 22, 2), Material("moss_wall", shift=-0.24), round=0.5)
    for x in (-89, -63, 63, 89):
        with m.push((x, 10, -6)):
            _fluted(m, 38, pale, 7.4)
    for beam, half, slab, wide, lean in ((-70, 33, -73, 28, -2), (71, 32, 78, 24, 3)):
        m.box((beam, 51.6, -7), (half, 4.4, 8), stone, rot=(0, 0, lean), round=0.8)
        m.box((slab, 57.6, -6), (wide, 1.7, 9.4), pale, rot=(0, 0, lean), round=0.7)
    hide = gorilla.Hide.idol(_carved_fur(0.06, 1.6), Material("moss_wall", shift=0.18), Material("moss_wall", shift=0.04))
    m.ball((0, 30, -10), (33, 25, 14), hide.trunk)
    for s in (-1, 1):
        m.ball((s * 31, 40, -7), (16, 15, 13), hide.coat, blend=5)
        m.ball((s * 12, 32, 0), (14, 12, 8), hide.coat, blend=3)
        m.limb((s * 38, 38, -4), (s * 47, 27, 5), 12, 10, hide.coat, blend=4)
        m.limb((s * 47, 27, 5), (s * 42, 20, 10), 10, 10.5, hide.coat, blend=4)
        gorilla.fist(m, hide, (s * 40, 16.6, 12), s)
        with m.push((s * 76, 8, 11), scale=0.64):
            _coconut_bowl(m)
    with m.push((0, 57, 4), (15, 0, 0), scale=1.12):
        gorilla.head(m, hide, "stern", 0.0)
    _hanging_vines(m)
    return m


def _carved_fur(shift, seed):
    """Pedra do ídolo: o pelo em talhos curtos e desencontrados, lascas, e o musgo que assentou na
    cabeça e nos ombros."""

    def paint(_local, model, _part):
        x, y, z = model.T
        chip = np.sin(x * 0.61 + seed) * np.sin(y * 0.53 + z * 0.4 + seed * 1.7) + 0.4 * np.sin(x * 1.7 + y * 1.3)
        ragged = 3.0 * np.sin(x * 0.19 + seed * 3) + 1.8 * np.sin(x * 0.47 + z * 0.3 + seed) + 0.9 * np.sin(x * 1.3 + seed)
        ragged += 2.6 * np.sin(x * 0.9 + z * 0.5 + seed * 5) * np.sin(z * 0.7 + seed)
        green = (np.abs(x + 9.0) < 9.0 + ragged * 0.6) & (y > 78.0 + ragged)
        green |= (np.abs(x) > 24.0) & (y > 47.0 + ragged) & (y < 62.0)
        row = np.floor(y / 7.0)
        cut = (np.abs((x + (row % 2) * 3.5) % 7.0 - 3.5) < 0.8) & (y % 7.0 > 2.6)
        return {"green": green}, np.select([green, cut, chip > 0.98], [-0.26, -0.17, -0.12], 0.0).astype(np.float32)

    return Material("moss_wall", shift=shift, paint=paint)


def _overgrown(shift, height, seed):
    """Pedra das ruínas: lascas, musgo ao pé e manchas dele por cima."""

    def paint(_local, model, _part):
        x, y, z = model.T
        chip = np.sin(x * 0.61 + seed) * np.sin(y * 0.53 + z * 0.4 + seed * 1.7) + 0.4 * np.sin(x * 1.7 + y * 1.3)
        creep = 3.0 * np.sin(x * 0.13 + seed * 3) + 1.8 * np.sin(x * 0.41 + z * 0.3 + seed) + 0.9 * np.sin(x * 1.3 + seed)
        spots = np.sin(x * 0.17 + seed) + np.sin(y * 0.21 + x * 0.09 + seed * 2) + 0.5 * np.sin(x * 0.63 + y * 0.57 + seed)
        green = (y < height + creep) | (spots > 1.75)
        return {"green": green}, np.where(green, -0.28, np.where(chip > 0.92, -0.14, 0.0)).astype(np.float32)

    return Material("moss_wall", shift=shift, paint=paint)


def _fluted(m, high, material, radius):
    """Coluna canelada com base e capitel."""
    m.box((0, 2.2, 0), (radius + 2.6, 2.2, radius + 0.6), material, round=0.8)
    m.cylinder((0, high / 2, 0), radius - 1.8, high / 2 - 3, Material("moss_wall", shift=-0.08), round=0.5)
    for i in range(12):
        a = math.tau * i / 12
        spot = math.cos(a) * (radius - 1.6), math.sin(a) * (radius - 1.6)
        m.limb((spot[0], 5, spot[1]), (spot[0], high - 5, spot[1]), 1.7, 1.6, material)
    m.cylinder((0, high - 4.4, 0), radius + 0.4, 1.4, material, round=0.6)
    m.box((0, high - 1.4, 0), (radius + 2.8, 2.0, radius + 0.8), material, round=0.8)


def _coconut_bowl(m):
    """Tigela larga de pedra, cheia de cocos."""
    rim, body = _overgrown(0.16, 0.0, 3.1), _overgrown(0.02, 2.0, 1.2)
    m.cylinder((0, 2.0, 0), 11.0, 2.0, body, top=9.0, round=0.8)
    m.cylinder((0, 7.6, 0), 11.0, 4.0, body, top=20.0, round=1.0)
    m.cylinder((0, 12.4, 0), 20.6, 1.7, rim, round=0.8)
    m.cylinder((0, 13.2, 0), 17.6, 1.2, Material("moss_wall", shift=-0.40, contrast=0.2), round=0.4)
    for i, (x, y, z, size) in enumerate(((-10, 16.4, -2, 6.6), (3, 16.8, -7, 6.4), (12, 16.2, -1, 6.2), (-3, 17.0, 6, 6.8), (8, 16.4, 8, 6.0), (1, 23.6, 0, 6.4))):
        m.ball((x, y, z), size, Material("tan", shift=-0.20 - 0.10 * (i % 2), contrast=1.1))
        for dx, dy in ((-1.6, 2.2), (1.6, 2.2), (0, -0.4)):
            m.stamp((x + dx, y + dy, z + size), ("k",), {"k": palette.RAMPS["tan"][0]}, normal=(0, 0.2, 1), depth=4)


def _hanging_vines(m):
    """Trepadeira que desce do frontão."""
    leaf, stem = Material("green", shift=0.0), Material("green", shift=-0.24)
    for x, top, long in ((-101, 56, 34), (-76, 53, 18), (-46, 53, 12), (44, 52, 22), (73, 53, 12), (97, 53, 34)):
        last = (x, top, 4)
        for i in range(1, int(long / 5) + 1):
            to = (x + 2.0 * math.sin(i * 1.1 + x), top - i * 5, 4)
            m.limb(last, to, 0.9, 0.8, stem)
            for side in (-1, 1):
                m.ball((to[0] + side * 2.6, to[1] + 1.4 * side, 5.0), (2.4, 1.5, 1.0), leaf, rot=(0, 0, side * 28 + i * 13))
            last = to
    moss = [Material("green", shift=shift) for shift in (-0.34, -0.22, -0.28)]
    for x, y, wide in ((-31, 58.4, 13), (-91, 58.4, 11), (31, 58.4, 10), (84, 55.2, 11)):
        for i in range(7):
            u = (i / 6 - 0.5) * 2
            high = 2.0 + 0.9 * math.sin(i * 2.6 + x)
            m.ball((x + u * wide, y - 0.3, 1.0 + 1.6 * math.sin(i * 1.9 + x)), (wide * 0.26, high, 3.0), moss[i % 3])


# Esta fica presa na parede, porque a sala não tem chão ao pé dela.


def winged_moon(turn=0.0):
    """O relógio de lua da torre, entre as asas da gárgula. turn, de 0 a 1, é o ponto do
    laço: uma estrela da volta no lugar da vizinha."""
    m = Model()
    middle, stars = 41.0, 12
    night = Material("blue", shift=-0.26, contrast=0.3)
    m.cylinder((0, middle, -4), 35, 5, aged("sky_wall", 0.04, seed=1.2), rot=(90, 0, 0), round=1.2)
    m.ring((0, middle, 1), 32.4, 3.0, GOLD, rot=(90, 0, 0))
    m.cylinder((0, middle, 0), 30.4, 1.4, night, rot=(90, 0, 0), round=0.3)
    m.ring((0, middle, 1.2), 20.0, 1.2, Material("gold", shift=-0.16, gloss=0.4), rot=(90, 0, 0))
    for i in range(stars):
        a = math.tau * (i + turn) / stars
        size = 2.7 if i % 3 == 0 else 1.7
        with m.push((math.cos(a) * 25.6, middle + math.sin(a) * 25.6, 2.0), (0, 0, 45 + math.degrees(a))):
            m.box((0, 0, 0), (size, size, 1.2), Material("gold", shift=0.14, gloss=0.6), round=0.4)

    def crescent(_local, model, _part):
        # O lado escuro da lua, que o relógio não acende.
        off = np.hypot(model[:, 0] - 5.4, model[:, 1] - middle - 2.4) < 12.6
        return {"blue": off}, np.where(off, -0.52, 0.0).astype(np.float32)

    m.ball((0, middle, 1.0), (14.6, 14.6, 4.0), Material("bone", shift=0.16, paint=crescent))
    for side in (-1, 1):
        _stone_wing(m, side, middle)
    # O poleiro, com as marcas das garras.
    pale = aged("sky_floor", 0.02, seed=0.8)
    m.box((0, 5.0, 4), (42, 2.4, 9), pale, round=0.9)
    m.box((0, 1.6, 2), (36, 1.6, 7), GOLD, round=0.6)
    for x in (-26, 0, 26):
        m.limb((x, 0, 1), (x, -8, -5), 5.0, 1.8, pale)
    for x in (-20, -15, -10, 10, 15, 20):
        m.stamp((x, 6.0, 13.2), ["k", "k", "k"], {"k": palette.RAMPS["sky_floor"][0]}, depth=6)
    return m


def _stone_wing(m, side, middle):
    """Asa aberta de pedra, com três fileiras de penas e o osso de ouro."""
    bow = [(side * 33, middle + 6, -2), (side * 51, middle + 26, -3), (side * 72, middle + 28, -4), (side * 97, middle + 18, -5)]
    rows = ((13, 45.0, 2.9, -0.04, -5.0), (12, 31.0, 2.7, 0.06, -2.6), (10, 17.0, 2.5, 0.15, -0.4))
    along = np.linspace(0, 1, len(bow))
    for count, long, thick, shift, z in rows:
        for i in range(count):
            t = (i + 0.4) / count
            root = [float(np.interp(t, along, [p[k] for p in bow])) for k in range(3)]
            fan = math.radians(-86 + 58 * t)
            reach = long * (0.62 + 0.52 * math.sin(math.pi * min(1.0, 0.18 + t * 0.72)))
            tip = root[0] + side * math.cos(fan) * reach, root[1] + math.sin(fan) * reach, z - 1.0
            m.limb((root[0], root[1], z), tip, thick * 0.8, thick, Material("sky_floor", shift=shift + 0.03 * (i % 2)))
    for a, b in zip(bow, bow[1:]):
        m.limb((a[0], a[1], 1.0), (b[0], b[1], 1.0), 3.4, 2.8, GOLD)
    m.ball((bow[1][0], bow[1][1], 1.4), 4.6, GOLD)
