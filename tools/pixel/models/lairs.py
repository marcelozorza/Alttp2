"""A peça grande no meio da parede do fundo da sala do chefe, que diz de quem é
aquela sala. Ocupa o vão entre as duas tochas do meio, e o que ficaria pendurado
atrás dela não entra (RoomDecor)."""

import math

import numpy as np

from .. import glass, palette
from ..sdf import Material, Model
from . import bosses, hound
from .furniture import HOLLOW, _aged
from .props import BONE, DARK_IRON, GOLD, IRON, SNOW, STEEL, grain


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
    stone, edge = _aged("keep_wall", -0.18), Material("gold", shift=-0.18)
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


def _boards(ramp, shift, wide=11.0):
    """Tábuas em pé, cada uma de um tom, com a fresta entre elas e poucos veios."""

    def paint(local, _model, _part):
        x, y = local[:, 0] + 200.0, local[:, 1]
        board = np.floor(x / wide)
        tone = np.sin(board * 2.7) * 0.05
        vein = (np.sin(x * 1.9 + board * 4.0) > 0.86) & (np.sin(y * 0.16 + board * 1.7) > 0.1)
        return {}, np.where(x % wide < 1.3, -0.22, np.where(vein, -0.10, 0.0) + tone).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def _shingles(ramp, shift):
    """Telhas de madeira em fiadas, uma sobre a outra."""

    def paint(local, _model, _part):
        row = np.floor((local[:, 0] + 90) / 9.0)
        lip = (local[:, 0] + 90) % 9.0 < 1.6
        gap = (local[:, 2] + (row % 2) * 6.0 + 60) % 12.0 < 1.2
        worn = np.sin(np.floor((local[:, 2] + (row % 2) * 6.0 + 60) / 12.0) * 3.1 + row * 1.9) * 0.06
        return {}, np.where(lip | gap, -0.20, worn).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def guard_house():
    """A casa do cão de guarda, com os cravos da coleira dele na beira do telhado, a porta
    roída, a tigela do tamanho da fome e o que sobrou do jantar."""
    m = Model()
    trim, slope = Material("wood", shift=0.02), 26.6
    m.box((0, 2.0, -2), (74, 2.0, 22), Material("wood", shift=-0.24), round=0.7)
    m.box((0, 25, -2), (68, 23, 20), _boards("wood", -0.12), round=0.4)
    # A empena: tábuas em pé que param debaixo do telhado.
    for i in range(-5, 6):
        top = 92.0 - abs(i) * 11 * math.tan(math.radians(slope))
        m.box((i * 11, (top + 44) / 2, 14), (5.5, (top - 44) / 2, 3), Material("wood", shift=-0.14 + 0.03 * (i % 3)), round=0.7)
    for x in (-61, 61):
        m.box((x, 25, 18.6), (4.4, 22, 1.6), trim, round=0.6)
        for y in (10, 38):
            m.ball((x, y, 20.4), 1.8, IRON)
    roof = _shingles("red", -0.31)
    for side in (-1, 1):
        turn = (0, 0, -side * slope)
        m.box((side * 48, 72.0, -4), (58, 4.0, 26), roof, rot=turn, round=1.0)
        m.box((side * 48, 71.0, 22.4), (58, 4.6, 2.0), DARK_IRON, rot=turn, round=0.8)
        for i in range(5):
            far = 11 + i * 21
            x, y = side * far, 98.0 - far * math.tan(math.radians(slope))
            m.cylinder((x, y - 1.6, 22.4), 4.4, 1.6, IRON, rot=turn, round=0.6)
            m.limb((x, y - 1, 22.4), (x + side * 5.4, y + 10.6, 24), 3.4, 0.5, STEEL)
    # A porta em arco, funda, com o batente roído dos dois lados.
    m.box((0, 15, 18.6), (23, 15, 1.2), HOLLOW)
    with m.push((0, 30, 18.6), (90, 0, 0)):
        m.cylinder((0, 0, 0), 23, 1.2, HOLLOW)
    for i in range(12):
        a, b = math.pi * i / 12, math.pi * (i + 1) / 12
        m.limb((math.cos(a) * 25, 30 + math.sin(a) * 25, 20), (math.cos(b) * 25, 30 + math.sin(b) * 25, 20), 3.2, 3.2, trim)
    for side in (-1, 1):
        for i, wide in enumerate((3.4, 1.8, 3.2, 1.6, 2.8, 3.2)):
            m.limb((side * (25.4 + (3.3 - wide) * 0.6), 3 + i * 4.8, 20), (side * 25.2, 6 + i * 4.8, 20), wide, wide, trim)
    # As unhas dele na tábua, em grupos de três riscos.
    scar = Material("wood", shift=0.16)
    for x, y, lean in ((-42, 27, 7), (43, 31, -6), (-35, 58, 5)):
        for i in range(3):
            m.limb((x + i * 5.4 - 5, y + 8 - i, 18.4), (x + i * 5.4 - 5 + lean, y - 8 - i, 18.4), 0.6, 1.1, scar)
    # A placa: um osso na empena.
    m.box((0, 71, 17.4), (16, 3.4, 1.8), BONE, round=1.4)
    for x in (-16, 16):
        for y in (67.8, 74.2):
            m.ball((x, y, 17.4), (4.4, 4.0, 2.2), BONE)
    _bowl(m, (-88, 0, 9))
    _leftovers(m, (84, 0, 8))
    return m


def _bowl(m, at):
    """Tigela de ferro cheia de ração, com a pata na frente."""
    kibble = Material("brown", shift=0.02)
    draw = np.random.default_rng(12)
    with m.push(at):
        m.cylinder((0, 6.4, 0), 18, 6.4, Material("teal", gloss=0.6, shift=-0.08), top=15.0, round=1.2)
        m.ring((0, 12.6, 0), 14.6, 1.6, Material("teal", gloss=0.6, shift=0.02))
        m.cylinder((0, 11.8, 0), 13.0, 1.2, kibble, round=0.4)
        for _ in range(26):
            a, r = draw.uniform(0, math.tau), 11.4 * math.sqrt(draw.uniform(0, 1))
            m.ball((math.cos(a) * r, 13.6 + (11.4 - r) * 0.42, math.sin(a) * r), 2.6, kibble)
        m.stamp((0, 6.6, 16.8), ["w..w..w", "w..w..w", "...w...", "..www..", ".wwwww.", ".ww.ww."], {"w": palette.RAMPS["bone"][3]}, depth=9)


def _leftovers(m, at):
    """Ossos grandes empilhados, com as pontas roídas."""
    with m.push(at):
        for i, (x, y, z, turn, long) in enumerate(((-6, 3.6, 7, 10, 14), (5, 3.8, -1, -20, 15), (0, 9.4, 2, 8, 13))):
            with m.push((x, y, z), (0, turn, (-5, 4, 9)[i])):
                m.limb((-long, 0, 0), (long, 0, 0), 2.5, 2.5, BONE)
                for side in (-1, 1):
                    for up in (-2.2, 2.2):
                        m.ball((side * (long + 1), up, up * 0.4), 3.4, BONE)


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
    stone, pale = _aged("stone_wall", 0.06), _aged("stone_wall", 0.16, seed=1.4)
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
        m.box((math.cos(a) * 42, 56 + math.sin(a) * 32, -7), (6.2, wide, 5 + (i == 4) * 2.0), _aged("stone_wall", 0.04 + lift, seed=i * 1.3), rot=(0, 0, math.degrees(a)), round=1.0)
    _spout(m, (0, 54, -4), 1.62, flow)
    _tank(m, 62, flow)
    for side in (-1, 1):
        with m.push((side * 84, 0, 1), scale=0.98):
            _sitting_hound(m, -side * 14)
    return m


def _running(flow, pitch=0.42):
    """Água que corre para baixo: riscos claros que descem um passo a cada volta do laço."""

    def paint(_local, model, _part):
        band = np.sin(model[:, 1] * pitch + flow * math.tau + np.sin(model[:, 0] * 0.9) * 1.1)
        return {}, np.where(band > 0.45, 0.20, np.where(band < -0.75, -0.10, 0.0)).astype(np.float32)

    return Material("frost", shift=0.10, contrast=0.5, paint=paint)


def _spout(m, at, size, flow):
    """Cabeça de cão de pedra com a água caindo da boca até o tanque."""
    stone = _aged("stone_wall", 0.14, seed=2.2)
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
    rim, wall = _aged("stone_wall", 0.18, seed=0.7), _mossy(0.02, 1.6, 2.1)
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


def _sitting_hound(m, turn=0.0):
    """Cão de guarda de pedra num pedestal, com uma orelha em pé e a outra dobrada. turn é
    para onde ele olha."""
    stone = _aged("stone_wall", 0.12, "leaf_dry", 0.0, 0.4)
    base, top = _mossy(-0.02, 1.4, 1.1), _aged("stone_wall", 0.10, seed=0.3)
    m.box((0, 5.4, 0), (17.0, 5.4, 12.0), base, round=0.9)
    m.box((0, 12.0, 0), (18.4, 1.8, 13.4), top, round=0.8)
    with m.push((0, 13.6, -1.0), (0, turn, 0)):
        for side in (-1, 1):
            m.ball((side * 8.2, 7.0, -1.0), (6.6, 7.6, 8.4), stone, blend=2)
            m.ball((side * 11.4, 2.0, 7.4), (4.2, 2.4, 5.6), stone, blend=1)
        m.limb((0, 9.0, -2.0), (0, 24.0, 1.4), 9.4, 7.8, stone, blend=4)
        m.ball((0, 20.0, 4.6), (8.4, 9.6, 6.4), stone, blend=4)
        for side in (-1, 1):
            m.limb((side * 5.0, 17.0, 6.8), (side * 4.8, 2.4, 9.2), 3.6, 3.0, stone, blend=1)
            m.ball((side * 4.8, 2.0, 11.2), (3.8, 2.4, 4.6), stone, blend=1)
        m.limb((0, 25.0, 1.6), (0, 33.0, 3.0), 7.4, 7.0, stone, blend=3)
        m.ring((0, 29.6, 2.6), 8.0, 1.7, GOLD, rot=(10, 0, 0))
        m.ball((0, 25.2, 10.6), 2.6, GOLD)
        with m.push((0, 40.0, 4.0)):
            m.ball((0, 0, 0), (11.6, 10.0, 9.8), stone, blend=2)
            m.ball((0, -3.4, 8.6), (6.2, 5.0, 6.4), stone, blend=3)
            m.ball((0, -1.4, 14.4), (2.6, 2.0, 1.6), Material("stone_wall", shift=-0.26))
            m.limb((6.8, 7.4, -1.0), (10.4, 18.6, -2.6), 4.4, 1.8, stone, blend=2)
            m.limb((-7.0, 7.6, -0.6), (-12.4, 10.2, 1.4), 4.2, 3.6, stone, blend=2)
            m.limb((-12.4, 10.2, 1.4), (-15.2, 2.4, 4.0), 3.6, 2.4, stone, blend=2)
            for side in (-1, 1):
                m.stamp((side * 4.8, 1.8, 8.8), ["kkkk", ".kk."], {"k": palette.RAMPS["stone_wall"][0]}, (side * 0.3, 0, 1), depth=7)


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


def _idol():
    """O Cérbero em pedra, com o mesmo formato do de carne."""
    stone, pale = _overgrown(0.10, -99.0, 1.6), Material("moss_wall", shift=0.20)
    return hound.Coat(stone, pale, stone, pale, {"y": palette.RAMPS["gold"][4], "k": palette.RAMPS["moss_wall"][0]}, folded=False, nose=Material("moss_wall", shift=-0.30))


def feeding_altar():
    """O altar das ruínas onde se dava de comer ao cão de três cabeças: um frontão com as
    três em relevo e uma tigela para cada uma."""
    m = Model()
    m.hole = 0.0
    stone, pale = _overgrown(0.04, 3.0, 0.9), _overgrown(0.13, 0.0, 2.4)
    dark, idol = Material("moss_wall", shift=-0.24), _idol()
    for low, high, half, front in ((0, 5, 104, 22), (5, 10, 98, 14)):
        m.box((0, (low + high) / 2, front - 16), (half, (high - low) / 2, 16), stone, round=0.9)
    m.box((0, 32, -13), (92, 22, 2), dark, round=0.5)
    for x in (-89, -31, 31, 89):
        with m.push((x, 10, -6)):
            _fluted(m, 38, pale, 7.4)
    # A viga, partida perto da ponta, e as três cabeças em cima dela.
    m.box((-20, 51.6, -7), (80, 4.4, 8), stone, round=0.8)
    m.box((78, 50.8, -7), (17, 4.2, 8), stone, rot=(0, 0, -3), round=0.8)
    m.box((-14, 57.0, -6), (88, 1.7, 9.4), pale, round=0.7)
    for x, size, turn in ((-60, 0.84, -10), (0, 0.97, 0), (60, 0.84, 10)):
        m.box((x, 60.0, -7), (15 * size, 2.0, 8), stone, round=0.8)
        with m.push((x, 60 + 12.6 * size, -7), (6, turn, 0), scale=size):
            hound.head(m, idol, "angry", 0.0)
    for x, size in ((-61, 0.90), (0, 1.12), (61, 0.90)):
        with m.push((x, 10, 5), scale=size):
            _stone_bowl(m)
    _hanging_vines(m)
    return m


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


def _stone_bowl(m):
    """Tigela larga de pedra, cheia de ossos."""
    rim, body = _overgrown(0.16, 0.0, 3.1), _overgrown(0.02, 2.0, 1.2)
    m.cylinder((0, 2.0, 0), 11.0, 2.0, body, top=9.0, round=0.8)
    m.cylinder((0, 7.6, 0), 11.0, 4.0, body, top=20.0, round=1.0)
    m.cylinder((0, 12.4, 0), 20.6, 1.7, rim, round=0.8)
    m.cylinder((0, 13.2, 0), 17.6, 1.2, Material("moss_wall", shift=-0.40, contrast=0.2), round=0.4)
    for x, y, z, turn, lean, long in ((-7, 15.4, 2, 24, 12, 10), (6, 15.8, -3, -36, -8, 11), (1, 18.4, 3, 6, 26, 10), (-3, 19.4, -4, 70, -20, 8)):
        with m.push((x, y, z), (0, turn, lean)):
            m.limb((-long, 0, 0), (long, 0, 0), 1.7, 1.7, BONE)
            for end in (-1, 1):
                m.ball((end * long, 1.3, 0.8), 2.4, BONE)
                m.ball((end * long, -1.1, -0.8), 2.2, BONE)
    m.ball((-1, 20.0, 5.0), (5.4, 4.8, 4.8), BONE)
    for side in (-1, 1):
        m.stamp((-1 + side * 2.2, 20.4, 9.2), ["kk", "kk"], {"k": palette.RAMPS["bone"][0]}, depth=6)


def _hanging_vines(m):
    """Trepadeira que desce do frontão."""
    leaf, stem = Material("green", shift=0.0), Material("green", shift=-0.24)
    for x, top, long in ((-101, 56, 34), (-76, 53, 18), (-46, 53, 10), (43, 53, 22), (73, 52, 12), (97, 52, 34)):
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


# As duas últimas ficam presas na parede, porque a sala não tem chão ao pé dela.


def boring_head(turn=0.0):
    """A máquina que abriu a mina, parada no fim do túnel que ela fez, com a cabeça ainda
    girando. turn, de 0 a 1, é o ponto do laço: um braço no lugar do vizinho."""
    m = Model()
    middle, arms = 40.0, 4
    copper, rust = Material("orange", shift=-0.14, gloss=0.4), Material("brown", shift=-0.04)
    for side in (-1, 1):
        # Os canos que vão da máquina às caldeiras, com as braçadeiras.
        for y, radius in ((52, 4.0), (30, 3.2)):
            m.limb((side * 36, y, -2), (side * 86, y, -2), radius, radius, copper)
            for x in (47, 64):
                m.cylinder((side * x, y, -2), radius + 1.4, 1.8, rust, rot=(0, 0, 90), round=0.5)
        m.box((side * 88, 38, -3), (12, 23, 7), DARK_IRON, round=2.0)
        m.box((side * 88, 60, -3), (13.6, 2.4, 8), IRON, round=0.8)
        m.box((side * 88, 16, -3), (13.6, 2.4, 8), IRON, round=0.8)
        m.cylinder((side * 88, 44, 4.6), 7.6, 1.2, GOLD, rot=(90, 0, 0), round=0.5)
        m.cylinder((side * 88, 44, 5.4), 5.8, 1.2, Material("bone", shift=0.10), rot=(90, 0, 0), round=0.3)
        m.limb((side * 88, 44, 7.4), (side * 88 + 3.4, 47.0, 7.4), 0.8, 0.5, Material("red", shift=0.0))
        for x, y in ((-7, 24), (7, 24), (-7, 30), (7, 30)):
            m.ball((side * 88 + x, y, 4.2), 1.3, STEEL)
    m.cylinder((0, middle, -6), 41, 5, DARK_IRON, rot=(90, 0, 0), round=1.0)
    m.ring((0, middle, 0), 37.0, 4.6, IRON, rot=(90, 0, 0))
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        m.ball((math.cos(a) * 37.0, middle + math.sin(a) * 37.0, 4.6), 1.7, STEEL)
    m.cylinder((0, middle, -1), 33, 1.6, Material("nose", shift=-0.24, contrast=0.4), rot=(90, 0, 0), round=0.4)
    with m.push((0, middle, 1), (0, 0, -90.0 * turn)):
        for i in range(arms):
            for k in range(7):
                # Cada braço é uma fila de dentes que se curva para trás.
                r = 9.0 + k * 3.8
                a = math.tau * i / arms + k * 0.15
                at = math.cos(a) * r, math.sin(a) * r, 0.4
                m.box(at, (2.8, 4.6, 2.4), Material("iron", shift=0.0), rot=(0, 0, math.degrees(a)), round=0.8)
                with m.push((at[0], at[1], 2.6), (0, 0, math.degrees(a))):
                    m.limb((0, -1.0, 0), (0.4, 4.6, 3.4), 2.0, 0.5, STEEL)
    bosses.drill(m, (0, middle, 2), (90, 0, 0), 26.0, False, turn * 72.0)
    # As pedras que caíram em volta quando ela parou.
    for at, size, spin in (
        ((-34, 5, 6), 9.0, 20), ((-22, 1, 11), 6.0, 70), ((30, 4, 8), 8.0, 130), ((41, 9, 2), 6.6, 200),
        ((-46, 12, 1), 5.8, 260), ((14, -1, 12), 4.6, 10), ((-8, -2, 12), 3.8, 310), ((37, 74, 0), 6.4, 40), ((-36, 73, 0), 7.0, 160),
    ):
        m.stone(at, (size, size * 0.82, size * 0.8), Material("mine_wall", shift=0.06), rot=(spin * 0.3, spin, 0))
    return m


def winged_moon(turn=0.0):
    """O relógio de lua da torre, entre as asas da gárgula. turn, de 0 a 1, é o ponto do
    laço: uma estrela da volta no lugar da vizinha."""
    m = Model()
    middle, stars = 41.0, 12
    night = Material("blue", shift=-0.26, contrast=0.3)
    m.cylinder((0, middle, -4), 35, 5, _aged("sky_wall", 0.04, seed=1.2), rot=(90, 0, 0), round=1.2)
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
    pale = _aged("sky_floor", 0.02, seed=0.8)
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
