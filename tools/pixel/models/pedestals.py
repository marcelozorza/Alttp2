"""Os pedestais do meio das salas, onde o mapa tem um bloco solto de parede de 2x2 casas. A
base enche as quatro casas, que é o que barra, e em cima dela há uma estátua do tema. Na mina,
no lugar dele, a rocha aflora do chão ou um esteio segura o teto.

Cada função recebe o modelo e o enche. As de base valem também sozinhas: o pedestal vazio é
um desenho pronto, o que se vê onde a estátua não cabe ou quando ela abre caminho."""

import math

import numpy as np

from .. import palette
from ..sdf import Material
from .furniture import HOLLOW, aged, ivy, seated, sitting_hound
from .props import GOLD, IRON, SNOW, grain

# Metade da largura e da fundura do degrau de baixo. A câmera olha de cima: com esta fundura
# ele enche os 96 pixels de alto das duas casas.
HALF, DEEP = 47.0, 109.0
# A altura do tampo e quanto o corpo fica à frente do meio das casas, para o fundo do tampo
# não passar da borda delas.
TOP, AHEAD = 43.0, 32.0


def _panelled(ramp, shift, moss=None):
    """A pedra do corpo, com um painel rebaixado na face da frente."""
    worn = aged(ramp, shift, moss, 16.0, 1.3)

    def paint(local, model, part):
        names, drop = worn.paint(local, model, part)
        x, y = np.abs(local[:, 0]), local[:, 1]
        inside = (x < 23.0) & (np.abs(y) < 7.2)
        sunk = (x < 21.9) & (np.abs(y) < 6.0)
        drop = np.where(inside, -0.12, drop)
        drop = np.where(inside & ~sunk & ((y > 0) | (local[:, 0] < -20.0)), -0.28, drop)
        drop = np.where(inside & ~sunk & (y < 0), 0.12, drop)
        return names, drop.astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def _slab(ramp, shift, mark, moss=None):
    """O tampo: um sulco em volta e o sinal do lugar entalhado no meio. mark recebe o ponto
    em pixels da tela, contados do meio do tampo."""
    worn = aged(ramp, shift, moss, 0.0, 2.1)

    def paint(local, model, part):
        names, drop = worn.paint(local, model, part)
        x, y = local[:, 0], local[:, 2] * 0.4067
        far = np.maximum(np.abs(x) - 28.0, np.abs(y) - 16.0)
        drop = np.where(mark(x, y) | (np.abs(far) < 0.55), -0.22, drop)
        return names, drop.astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def block(m, ramp, shift, mark, cap=None, trim=None, moss=None, body=None):
    """O pedestal: dois degraus largos, o corpo com um painel e o tampo que passa dele."""
    cap = cap or ramp
    m.box((0, 3.5, 0), (HALF, 3.5, DEEP), aged(cap, shift - 0.10, moss, 5.0, 0.6), round=0.8)
    m.box((0, 10.5, 0), (HALF - 6.5, 3.5, DEEP - 15.0), aged(cap, shift - 0.04, moss, 9.0, 1.9), round=0.8)
    with m.push((0, 14.0, AHEAD)):
        m.box((0, 2.4, 0), (33.0, 2.4, 50.0), aged(cap, shift, moss, 16.0, 0.2), round=0.9)
        m.box((0, 13.0, 0), (29.0, 9.6, 46.0), body or _panelled(ramp, shift - 0.04, moss), round=0.5)
        if trim:
            m.box((0, 22.4, 0), (31.0, 1.1, 48.0), trim, round=0.5)
        m.box((0, 26.0, 0), (34.0, 3.0, 53.0), _slab(cap, shift + 0.04, mark, moss), round=0.9)


def _mark(m, rows, colors):
    """O emblema no painel da frente."""
    m.stamp((0, 27.0, AHEAD + 46.0), rows, colors, depth=9)


# ------------------------------------------------------------- as bases

SUN = ["....g....", ".g..g..g.", "..ggggg..", "..gyyyg..", "gggyyyggg", "..gyyyg..", "..ggggg..", ".g..g..g.", "....g...."]
CROWN = ["g...g...g", "g..ggg..g", "gg.ggg.gg", "ggggggggg", "gyyyryyyg", "ggggggggg"]
PAW = ["...g.g...", ".g.g.g.g.", ".g.....g.", "...ggg...", "..ggggg..", "..ggggg..", "...g.g..."]
FLAKE = ["....w....", ".w..w..w.", "..w.w.w..", "...www...", "wwwwwwwww", "...www...", "..w.w.w..", ".w..w..w.", "....w...."]
EYES = ["..kkk...kkk..", ".k...k.k...k.", "k..k..k..k..k", ".k...k.k...k.", "..kkk...kkk.."]


def _gold(light=4, dark=3):
    gold = palette.RAMPS["gold"]
    return {"g": gold[dark], "y": gold[light], "r": palette.RAMPS["red"][3]}


def _rays(arms, core, inner, outer, wide):
    """Um miolo redondo com raios em volta."""

    def mark(x, y):
        far = np.hypot(x, y)
        turn = np.mod(np.arctan2(y, x) + math.pi / arms, math.tau / arms) - math.pi / arms
        return (far < core) | (np.abs(far * np.sin(turn)) < wide) & (far > inner) & (far < outer)

    return mark


def _crown(x, y):
    peaks = np.abs(np.mod(x + 13.0, 26.0 / 3) - 13.0 / 3) * 1.7 - 8.0
    return (np.abs(x) < 13.0) & (y > peaks) & (y < 7.0) & (np.abs(y - 3.0) > 0.6)


def _paw(x, y):
    pad = np.hypot(x / 7.0, (y - 4.0) / 5.4) < 1
    for dx, dy in ((-9.6, -2.0), (-3.6, -7.6), (3.6, -7.6), (9.6, -2.0)):
        pad |= np.hypot((x - dx) / 2.7, (y - dy) / 3.7) < 1
    return pad


def _eye(x, y):
    lid = np.abs(y) - 10.0 * (1.0 - (x / 17.0) ** 2)
    return (np.abs(lid) < 0.8) & (np.abs(x) < 17.5) | (np.hypot(x / 3.0, y / 7.0) < 1)


def sky(m):
    # A pedra branca do tamanho de quatro casas puxava o olho antes do Giorgino, que é branco. Ela
    # fica dois tons abaixo da estátua, e o painel da frente, já na sombra, só um.
    block(m, "sky_wall", -0.32, _rays(8, 5.0, 7.6, 14.0, 1.0), trim=GOLD, body=_panelled("sky_wall", -0.20))
    _mark(m, SUN, _gold())


def keep(m):
    block(m, "keep_wall", -0.17, _crown, trim=Material("gold", shift=-0.14))
    _mark(m, CROWN, _gold())


def kennel(m):
    def paint(local, _model, _part):
        x, y = local[:, 0], local[:, 1] + 40.0
        row = np.floor(y / 5.4)
        joint = np.mod(x + row * 6.0, 12.0) < 1.1
        seam = np.mod(y, 5.4) < 1.1
        tint = np.sin(row * 7.1 + np.floor((x + row * 6.0) / 12.0) * 3.7) * 0.06
        return {}, np.where(joint | seam, -0.20, tint).astype(np.float32)

    block(m, "kennel_wall", -0.08, _paw, cap="clay", body=Material("kennel_wall", shift=0.06, paint=paint))
    m.box((0, 27.0, AHEAD + 46.0), (8.4, 7.6, 1.2), aged("clay", 0.0), round=0.6)
    m.stamp((0, 27.0, AHEAD + 47.6), PAW, {"g": palette.RAMPS["clay"][1]}, depth=9)


def moss(m):
    block(m, "moss_floor", -0.08, _eye, moss="moss_wall")
    _mark(m, EYES, {"k": palette.RAMPS["moss_floor"][1]})
    with m.push((0, 0, AHEAD + 47.0)):
        ivy(m, ((-29.0, 38, 22), (20.0, 38, 12)), 1.0)
    for x, z, size, rise in ((-40.0, 104.0, 8.0, 3.4), (-29.0, 106.0, 5.4, 2.6), (38.0, 105.0, 6.6, 3.0), (43.0, 84.0, 4.0, 3.0), (-43.0, 40.0, 4.4, 3.0)):
        m.ball((x, 5.0, z), (size, rise, size * 1.3), Material("moss_wall", shift=-0.10))


def _snowed(ramp, shift, half, bare=99.0):
    """Pedra com a neve pousada em cima, que escorre um pouco na beira da frente. half é a
    metade da altura da peça, e bare, de onde em diante a pedra aparece, em pixels da tela."""
    worn = aged(ramp, shift, seed=1.3)

    def paint(local, model, part):
        names, drop = worn.paint(local, model, part)
        x, y, deep = model[:, 0], local[:, 1], local[:, 2] * 0.4067
        wave = np.sin(x * 0.17 + half) * 2.0 + np.sin(x * 0.43 + half * 2.0) * 1.2
        flat = y > half - 0.8
        snow = flat & (deep + wave * 1.6 < bare) | ~flat & (y > half - 1.9 - np.maximum(wave, 0.0))
        return names, np.where(snow, 0.44, drop).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def ice(m):
    ramp = "ice_wall"
    m.box((0, 3.5, 0), (HALF, 3.5, DEEP), _snowed(ramp, -0.10, 3.5), round=0.8)
    m.box((0, 10.5, 0), (HALF - 6.5, 3.5, DEEP - 15.0), _snowed(ramp, -0.04, 3.5), round=0.8)
    with m.push((0, 14.0, AHEAD)):
        m.box((0, 2.4, 0), (33.0, 2.4, 50.0), _snowed(ramp, 0.0, 2.4), round=0.9)
        m.box((0, 13.0, 0), (29.0, 9.6, 46.0), _panelled(ramp, -0.06), round=0.5)
        m.box((0, 26.0, 0), (34.0, 3.0, 53.0), _snowed(ramp, 0.0, 3.0, 13.0), round=0.9)
        for x, z, size, rise in ((-19.0, -34.0, 14.0, 3.4), (4.0, -38.0, 18.0, 5.0), (25.0, -34.0, 9.0, 2.8)):
            m.ball((x, 28.4, z), (size, rise, size), SNOW, blend=2.0)
    _mark(m, FLAKE, {"w": palette.RAMPS[ramp][6]})
    for x, y, z, size in ((-39.0, 6.6, 98.0, 7.4), (40.0, 6.6, 94.0, 6.0), (-35.0, 13.6, 66.0, 5.0)):
        m.ball((x, y, z), (size, 3.6, size * 1.8), SNOW, blend=1.5)


# ---------------------------------------------------------- as estátuas


def _socle(m, half, deep, material, tall=5.0):
    """A pedra baixa em que a estátua pisa. Devolve a altura do topo."""
    m.box((0, tall / 2, 0), (half, tall / 2, deep), material, round=0.8)
    return tall


def leaping_hound(m):
    """Cão alado de mármore no salto, por cima de uma nuvem."""
    marble = aged("sky_wall", 0.10, seed=0.7)
    cloud = Material("sky_wall", shift=0.0, contrast=0.9)
    with m.push((3.0, 0, 2.0)):
        for x, y, z, r in ((-15, 4.6, 6, 8.6), (-5, 6.0, 4, 9.6), (7, 6.6, 4, 10.4), (18, 4.6, 4, 8.6), (26, 2.6, 6, 5.6), (-24, 2.4, 7, 5.4), (5, 13.0, 0, 8.4), (3, 19.0, -1, 5.4)):
            m.ball((x, y, z), (r, r * 0.86, r), cloud, blend=1.5)
        with m.push((0, 6.0, 0), rot=(0, 14, 8)):
            m.limb((15, 21, 0), (-11, 25, 0), 7.6, 9.6, marble, blend=4)
            m.limb((-11, 27, 0), (-20, 38, 0), 7.4, 6.4, marble, blend=4)
            m.ring((-17.0, 33.4, 0), 6.8, 1.8, GOLD, rot=(0, 0, 44))
            with m.push((-24.0, 43.0, 0), rot=(0, 0, 8)):
                m.ball((0, 0, 0), (9.0, 8.2, 8.0), marble, blend=2)
                m.limb((-4, -1.8, 0), (-13.0, -3.0, 0), 5.4, 4.2, marble, blend=2)
                m.ball((-16.8, -1.2, 0), (2.4, 2.2, 2.4), Material("stone_wall", shift=-0.26))
                for z in (-5.0, 5.0):
                    m.limb((3.0, 5.0, z), (15.0, 7.4, z * 1.3), 4.2, 2.4, marble, blend=1)
                m.stamp((-5.0, 1.8, 7.4), ["kk.", ".kk"], {"k": palette.RAMPS["stone_wall"][1]}, (0, 0, 1), depth=7)
            for z in (-5.0, 5.0):
                m.limb((-13, 20, z), (-27, 17, z), 4.8, 3.4, marble, blend=2)
                m.limb((-27, 17, z), (-36, 22 + z * 0.4, z), 3.4, 2.8, marble, blend=1)
                m.limb((15, 19, z), (26, 12, z), 6.4, 3.8, marble, blend=2)
                m.limb((26, 12, z), (36, 9 + z * 0.4, z), 3.6, 2.8, marble, blend=1)
            m.limb((20, 24, 0), (32, 33, 0), 3.4, 1.8, marble, blend=1)
            # A asa: o braço sobe do ombro, e as penas saem dele para trás, cada vez mais curtas.
            for z, tone in ((-7.0, -0.10), (7.0, 0.10)):
                arm = [(-7.0, 27.0), (-10.0, 38.0), (-4.0, 50.0)]
                for i in range(7):
                    k = i / 6 * 2
                    n = min(int(k), 1)
                    root = [arm[n][j] + (arm[n + 1][j] - arm[n][j]) * (k - n) for j in (0, 1)]
                    lift = math.radians(i * 7.0)
                    long = 19.0 + i * 1.2
                    tip = (root[0] + math.cos(lift) * long, root[1] + math.sin(lift) * long, z * 1.3)
                    m.limb((*root, z), tip, 4.4, 2.8, Material("sky_wall", shift=tone - (i % 2) * 0.08))
                if z > 0:
                    for one, two in zip(arm, arm[1:]):
                        m.limb((*one, z * 1.15), (*two, z * 1.15), 4.6, 4.0, marble, blend=1)


def howling_hound(m):
    """Cão de mármore sentado, que uiva para o céu."""
    marble = aged("sky_wall", 0.08, seed=0.7)
    base = _socle(m, 25.0, 21.0, aged("sky_wall", -0.12, seed=2.9))
    with m.push((6.0, base, 0), rot=(0, -58, 0), scale=1.3):
        seated(m, marble)
        m.ball((0, 39.6, 4.0), (9.8, 9.6, 9.8), marble, blend=3)
        m.limb((0, 42.0, 8.0), (0, 53.0, 16.6), 6.8, 4.4, marble, blend=3)
        m.limb((0, 38.4, 11.0), (0, 44.4, 18.4), 4.2, 2.6, marble, blend=1)
        m.ball((0, 56.0, 18.4), (2.8, 2.5, 2.5), Material("stone_wall", shift=-0.26))
        for side in (-1, 1):
            m.limb((side * 6.4, 44.0, -1.0), (side * 9.4, 42.0, -14.0), 4.4, 2.2, marble, blend=1)
            m.stamp((side * 7.4, 45.4, 8.0), ["kk.", ".kk"], {"k": palette.RAMPS["stone_wall"][1]}, (side, 0.1, 0.5), depth=6)


def crowned_bust(m):
    """O busto do rei dos gatos, de ferro, com a coroa de ouro."""
    iron = aged("keep_floor", 0.22, seed=1.1)
    base = _socle(m, 20.0, 16.0, aged("keep_floor", -0.10, seed=2.0), 3.4)
    with m.push((0, base, 0), scale=1.2):
        m.cylinder((0, 3.0, 0), 11.0, 3.0, aged("keep_floor", 0.02), top=8.4, round=0.8)
        m.ball((0, 14.0, 0), (22.0, 10.4, 11.0), iron, blend=2)
        m.limb((0, 16.0, 0), (0, 25.0, 1.0), 9.4, 8.4, iron, blend=3)
        m.ring((0, 21.0, 1.0), 13.0, 4.0, Material("bone", shift=-0.06), rot=(12, 0, 0))
        m.ball((0, 15.0, 13.0), 2.8, GOLD)
        with m.push((0, 35.0, 3.0), scale=1.62):
            m.ball((0, 0, 0), (10.4, 8.4, 8.4), iron, blend=2)
            m.ball((0, -3.0, 6.8), (4.8, 3.4, 3.8), iron, blend=2)
            m.ball((0, -1.4, 10.4), (1.6, 1.2, 1.0), HOLLOW)
            for side in (-1, 1):
                m.limb((side * 7.4, 3.4, -1), (side * 12.4, 13.4, -2), 4.4, 0.9, iron, blend=2)
            m.cylinder((0, 7.6, -0.6), 6.6, 2.2, GOLD, round=0.5)
            for i in range(8):
                a = math.tau * i / 8 + math.pi / 8
                m.limb((math.cos(a) * 6.2, 9.2, -0.6 + math.sin(a) * 6.2), (math.cos(a) * 7.4, 14.0, -0.6 + math.sin(a) * 7.4), 1.7, 0.7, GOLD)
            m.ball((0, 7.8, 6.2), 1.7, Material("red", gloss=0.9, shift=0.08))
        for side, rows in ((-1, ["kk.....", ".kkkkk.", "...kkkk"]), (1, [".....kk", ".kkkkk.", "kkkk..."])):
            m.stamp((side * 7.6, 36.6, 16.0), rows, {"k": palette.RAMPS["keep_floor"][0]}, (side * 0.3, 0, 1), depth=11)


def _lying(m, stone, turn, head, collar, tail, thin=1.0):
    """Bicho deitado de patas para a frente, com a cabeça erguida."""
    with m.push(rot=(0, turn, 0)):
        m.limb((0, 10.4, -20.0), (0, 12.4, 6.0), 10.8, 10.0, stone, blend=4)
        for side in (-1, 1):
            m.ball((side * 8.6, 8.4, -18.0), (6.6, 8.8, 11.0), stone, blend=2)
            m.ball((side * 10.6, 2.6, -8.0), (4.0, 2.6, 7.4), stone, blend=1)
            m.limb((side * 7.0, 9.0, 8.0), (side * 6.8, 3.8, 24.0), 5.0, 3.8, stone, blend=2)
            m.ball((side * 6.8, 3.0, 27.0), (4.6, 3.2, 5.2), stone, blend=1)
        m.ball((0, 15.0, 7.0), (10.4, 11.0, 8.8), stone, blend=3)
        m.limb((0, 18.0, 6.0), (0, 30.0, 9.0), 8.6, 7.6, stone, blend=3)
        m.ring((0, 27.6, 8.2), 9.0, 2.1, collar, rot=(12, 0, 0))
        for i, (a, b) in enumerate(zip(tail, tail[1:])):
            m.limb(a, b, (3.2 - i * 0.4) * thin, (2.8 - i * 0.4) * thin, stone, blend=1)
        with m.push((0, 37.0, 12.0)):
            head(m)


def _cat_head(stone, ears, lids, nose):
    """A cabeça de gato, com a ponta de cada orelha em ears."""

    def head(m):
        m.ball((0, 0, 0), (11.4, 9.4, 9.6), stone, blend=2)
        m.ball((0, -3.4, 7.8), (5.6, 4.0, 4.4), stone, blend=2)
        m.ball((0, -1.4, 12.0), (2.0, 1.5, 1.2), nose)
        for side, tip in zip((-1, 1), ears):
            m.limb((side * 7.0, 5.0, -1), (side * tip[0], tip[1], -2), 4.8, tip[2], stone, blend=2)
        for side, rows in ((-1, ["kk...", ".kkk."]), (1, ["...kk", ".kkk."])):
            m.stamp((side * 5.0, 1.4, 8.6), rows, {"k": palette.RAMPS[lids][0]}, (side * 0.3, 0, 1), depth=8)

    return head


# O rabo que dá a volta e pousa do lado de cá do corpo.
CURLED = [(0, 9, -30), (9, 4, -34), (16, 3, -26), (17, 3, -14)]


def iron_panther(m):
    """Pantera de ferro deitada, a guarda do castelo."""
    iron = aged("keep_floor", 0.20, seed=1.1)
    base = _socle(m, 30.0, 25.0, aged("keep_floor", -0.10, seed=2.0), 3.4)
    with m.push((4.0, base, -2.0), scale=1.12):
        _lying(m, iron, -50, _cat_head(iron, ((10.6, 14.6, 1.6),) * 2, "keep_floor", HOLLOW), GOLD, CURLED)


def kennel_guard(m):
    """Cão de guarda sentado, de barro cozido, de coleira."""
    clay = aged("clay", 0.14, seed=0.4)
    base = _socle(m, 24.0, 20.0, aged("clay", -0.10, seed=2.0))
    with m.push((2.0, base, 0), rot=(0, -26, 0), scale=1.24):
        sitting_hound(m, clay, nose="nose")


def kennel_mastiff(m):
    """Mastim deitado, de orelhas caídas e coleira vermelha."""
    clay = aged("clay", 0.14, seed=0.9)
    base = _socle(m, 30.0, 25.0, aged("clay", -0.10, seed=2.0), 4.0)

    def head(m):
        m.ball((0, 0, 0), (12.0, 10.2, 10.0), clay, blend=2)
        m.ball((0, -4.0, 8.4), (7.4, 5.6, 6.4), clay, blend=3)
        m.ball((0, -1.6, 14.4), (2.8, 2.1, 1.7), Material("clay", shift=-0.34))
        for side in (-1, 1):
            m.limb((side * 9.0, 4.6, -1), (side * 12.8, 2.0, 1), 4.6, 4.2, clay, blend=1)
            m.limb((side * 12.8, 2.0, 1), (side * 13.4, -6.0, 3), 4.2, 3.0, clay, blend=1)
            m.stamp((side * 5.0, 1.8, 9.4), ["kkkk", ".kk."], {"k": palette.RAMPS["clay"][0]}, (side * 0.3, 0, 1), depth=8)

    with m.push((-4.0, base, -2.0), scale=1.12):
        _lying(m, clay, 50, head, Material("red", shift=-0.08), [(0, 9, -30), (-9, 5, -34), (-15, 4, -27)], 1.2)


def temple_cat(m):
    """Gata deitada do templo, coberta de musgo, com uma orelha perdida."""
    stone = aged("moss_floor", 0.14, seed=0.9)
    base = _socle(m, 30.0, 25.0, aged("moss_floor", -0.04, "moss_wall", 3.0, 2.7), 4.0)
    with m.push((4.0, base, -2.0), scale=1.12):
        head = _cat_head(stone, ((9.4, 18.0, 1.0), (7.6, 10.4, 3.4)), "moss_floor", Material("moss_wall", shift=-0.2))
        _lying(m, stone, -50, head, Material("gold", shift=-0.16), CURLED)
        with m.push(rot=(0, -50, 0)):
            for x, y, z, r in ((0, 20.6, -14, 8.0), (4, 19.6, -23, 7.0), (-5, 18.6, -20, 5.4)):
                m.ball((x, y, z), (r, 2.8, r), Material("moss_wall", shift=0.06), blend=1)


def frozen_hound(m):
    """O cão de guarda da geleira, de pedra, com a neve em cima dele."""
    stone = aged("ice_wall", 0.06, seed=0.4)
    base = _socle(m, 24.0, 20.0, aged("ice_wall", -0.06, seed=2.0))
    with m.push((2.0, base, 0), rot=(0, -26, 0), scale=1.24):
        sitting_hound(m, stone)
        m.ball((0, 49.4, 2.6), (8.0, 2.8, 7.4), SNOW, blend=1.5)
        m.ball((-11.6, 13.4, 0), (5.4, 2.6, 6.4), SNOW, blend=1)
        m.ball((11.6, 13.4, 0), (5.4, 2.6, 6.4), SNOW, blend=1)
        m.ball((-12.8, 51.6, 1.0), (4.0, 2.0, 3.6), SNOW, blend=1)
    m.ball((-17.0, base - 0.6, 12.0), (11.0, 3.6, 8.0), SNOW, blend=2)
    m.ball((16.0, base - 0.6, 14.0), (9.0, 3.0, 7.0), SNOW, blend=2)


def snowed_husky(m):
    """Cão de trenó de pedra, deitado, com a neve nas costas."""
    stone = aged("ice_wall", 0.06, seed=1.7)
    base = _socle(m, 30.0, 25.0, aged("ice_wall", -0.06, seed=2.0), 4.0)
    nose = Material("stone_wall", shift=-0.26)
    with m.push((-4.0, base, -2.0), scale=1.12):
        head = _cat_head(stone, ((10.4, 15.0, 1.8),) * 2, "stone_wall", nose)
        _lying(m, stone, 50, head, GOLD, [(0, 9, -30), (-9, 8, -35), (-17, 9, -28), (-17, 13, -20)], 1.5)
        with m.push(rot=(0, 50, 0)):
            m.ball((0, 33.6, 21.6), (5.4, 4.0, 5.4), stone, blend=2)
            for x, y, z, r in ((0, 21.0, -14, 9.0), (4, 19.6, -24, 8.0), (-5, 19.0, -20, 7.0)):
                m.ball((x, y, z), (r, 3.2, r), SNOW, blend=1)
            m.ball((0, 45.6, 11.0), (6.4, 2.4, 6.0), SNOW, blend=1.5)
    m.ball((-20.0, base - 0.6, 16.0), (10.0, 3.2, 7.0), SNOW, blend=2)


# --------------------------------------------------------------- a mina


def boulders(m):
    """O pé do afloramento: a rocha baixa, que enche as casas."""
    stone = aged("mine_rock", -0.10, seed=1.3)
    for x, z, half, tall, turn in (
        (-28, 96, 17, 13, 20), (1, 100, 17, 11, -30), (31, 95, 16, 13, 64), (-15, 66, 18, 17, 130), (17, 62, 18, 17, 200),
        (-31, 40, 14, 15, 100), (35, 34, 13, 15, -14), (0, 26, 26, 24, 40), (-29, -8, 16, 17, 5), (33, -14, 15, 17, 30),
        (-28, -60, 17, 14, 80), (0, -66, 20, 16, 15), (31, -62, 16, 13, 45), (0, -20, 24, 24, 170),
    ):
        m.stone((x, tall * 0.62, z), (half, tall, half * 1.3), stone, rot=(0, turn, 0), sits=tall * 0.62)


def outcrop(m):
    """O alto do afloramento, em blocos de facetas."""
    stone = aged("mine_rock", -0.04, seed=2.3)
    for x, z, half, tall, turn, lean in ((-3, -10, 25, 48, 30, 6), (-23, 2, 17, 33, 75, 14), (21, 4, 18, 36, 160, -12), (4, 26, 17, 25, 220, 4)):
        m.stone((x, 18 + tall * 0.55, z), (half, tall, half), stone, rot=(0, turn, lean))


def footings(m):
    """O pé do esteio: uma fogueira de toras cruzadas, cheia de pedra."""
    stone = aged("mine_rock", -0.10, seed=1.3)
    for x, z, half, tall, turn in ((-17, 62, 17, 18, 20), (15, 66, 18, 17, 200), (0, 34, 18, 20, 120), (-18, -2, 17, 20, 64), (17, 0, 17, 21, 40), (-14, -44, 17, 18, 10), (16, -42, 16, 18, 90)):
        m.stone((x, tall * 0.7, z), (half, tall, half * 1.3), stone, rot=(0, turn, 0), sits=tall * 0.7)
    for z in (-60.0, 97.0):
        m.limb((-41.0, 6.4, z), (41.0, 6.4, z), 6.6, 6.2, grain("wood", -0.18, 0.8, axis=0))
    for x in (-34.0, 34.0):
        m.limb((x, 17.0, -70.0), (x, 17.0, 106.0), 6.4, 6.8, grain("wood", -0.16, 0.8, axis=2))


def prop(m):
    """O esteio que segura o teto, com duas escoras e a cunha em cima."""
    wood = grain("wood", -0.06, 0.8)
    for side in (-1, 1):
        m.limb((side * 33.0, 22.0, 26.0), (side * 9.0, 66.0, 10.0), 5.0, 4.6, grain("wood", -0.12, 0.8))
    m.limb((0, 16.0, 10.0), (0, 84.0, 10.0), 10.0, 9.4, wood)
    for y in (36.0, 64.0):
        m.cylinder((0, y, 10.0), 11.0, 2.4, IRON, round=0.6)
    m.box((0, 90.0, 10.0), (27.0, 5.4, 11.0), grain("wood", -0.02, 0.8, axis=0), round=1.4)


# O ponto da base em que cada estátua pisa. O resto do que sobe parte do chão.
PERCH = {name: (0, TOP, AHEAD) for name in ("sky", "keep", "kennel", "moss", "ice")}
