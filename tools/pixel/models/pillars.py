"""As colunas soltas no meio das salas, uma de cada tema. A base enche a casa de
48 pixels, que é a parte que barra, e o resto passa por cima da casa de trás."""

import numpy as np

from ..sdf import Material, Model
from .furniture import aged, ivy
from .props import DARK_IRON, GOLD, IRON, grain

# Metade da largura e da fundura da base. A câmera olha de cima, então a fundura
# é maior para a base parecer quadrada como a casa.
HALF, DEEP = 22.0, 32.0


def _fluted(ramp, shift, count=14, depth=0.17):
    """Fuste com caneluras em volta."""

    def paint(local, _model, _part):
        groove = np.cos(np.arctan2(local[:, 2], local[:, 0]) * count) < -0.35
        return {}, np.where(groove, -depth, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint)


def _marble(m, ramp, shift):
    """Coluna canelada, com aros de ouro no pé e no alto."""
    stone = Material(ramp, shift=shift)
    y = _base(m, stone, stone)
    m.cylinder((0, y + 1.6, 0), 14.8, 1.8, GOLD, round=0.8)
    m.cylinder((0, y + 26.0, 0), 13.0, 23.0, _fluted(ramp, shift + 0.08), top=11.8)
    m.cylinder((0, y + 49.6, 0), 12.6, 1.7, GOLD, top=14.0, round=0.8)
    _under(m, y + 46.6, stone)
    _crest(m, _capital(m, y + 51.0, stone, stone), stone)


def _under(m, y, stone):
    """A sombra que o capitel joga no alto do fuste."""
    m.box((0, y, 0), (13.4, 1.5, 15.0), Material(stone.ramp, shift=stone.shift - 0.40), round=0.4)


def _crest(m, y, stone):
    """A pedra em degraus que fecha o capitel. Um cravo redondo ali parecia um botão."""
    m.box((0, y + 0.8, 2.4), (11.4, 1.2, 8.0), stone, round=0.5)
    m.box((0, y + 2.6, 2.4), (7.0, 1.0, 4.6), Material(stone.ramp, shift=stone.shift + 0.08), round=0.5)


def _base(m, stone, trim, height=8.0):
    """Pedestal de dois degraus que enche a casa. Devolve a altura do topo."""
    m.box((0, height / 2, 0), (HALF, height / 2, DEEP), stone, round=0.9)
    m.box((0, height + 1.6, 0), (HALF - 4.0, 2.0, DEEP - 8.0), trim, round=0.8)
    return height + 3.6


def _capital(m, y, stone, trim, half=18.6, deep=18.0):
    """Capitel quadrado, com o topo mais escuro que a borda, como o das
    paredes. Devolve a altura do topo."""
    m.box((0, y + 3.0, 0), (half - 3.4, 3.0, deep - 4.0), stone, round=0.8)
    m.box((0, y + 8.2, 0), (half, 2.6, deep), trim, round=0.8)
    m.box((0, y + 10.8, 0), (half - 3.2, 0.7, deep - 5.4), Material(stone.ramp, shift=stone.shift - 0.34), round=0.3)
    return y + 11.5


def castle():
    """Coluna canelada de aros de ouro, a das paredes do castelo."""
    m = Model()
    _marble(m, "castle_wall", 0.02)
    return m


def keep():
    """Pilar quadrado do castelo final, com um filete vermelho e cravos."""
    m = Model()
    stone = Material("keep_wall", shift=0.02)
    y = _base(m, stone, stone)
    m.box((0, y + 1.6, 0), (15.0, 2.0, 18.0), GOLD, round=0.6)
    m.box((0, y + 26.0, 0), (12.6, 23.0, 14.0), stone, round=1.2)
    m.box((0, y + 26.0, 13.6), (6.2, 18.6, 1.4), Material("red", shift=-0.08), round=0.6)
    for up in (13.0, 39.0):
        m.ball((0, y + up, 15.4), (2.2, 2.2, 1.4), GOLD)
    m.box((0, y + 49.8, 0), (14.4, 1.8, 16.0), GOLD, round=0.6)
    _under(m, y + 46.6, stone)
    _crest(m, _capital(m, y + 51.0, stone, stone), stone)
    return m


def sky():
    """Coluna de mármore da torre no céu."""
    m = Model()
    _marble(m, "sky_wall", 0.06)
    return m


def windmill():
    """Esteio do moinho: um tronco grosso com cintas de ferro, num pé de pedra."""
    m = Model()
    wood = grain("windmill_floor", 0.0, 0.8)
    foot = Material("windmill_wall", shift=-0.12)
    y = _base(m, foot, foot)
    m.box((0, y + 28.0, 0), (12.6, 28.0, 14.0), wood, round=1.6)
    for up in (9.0, 45.0):
        m.box((0, y + up, 0), (13.8, 3.0, 15.4), IRON, round=0.6)
        for x in (-8.4, 8.4):
            m.ball((x, y + up, 16.0), (1.8, 1.8, 1.4), Material("steel", shift=0.1))
    m.box((0, y + 58.0, 0), (18.6, 3.4, 17.0), wood, round=1.0)
    m.box((0, y + 61.6, 0), (15.4, 0.7, 12.4), Material("windmill_floor", shift=-0.22), round=0.3)
    return m


def mine():
    """Escora da mina: um esteio de tronco com a travessa em cima e pedras
    calçando o pé."""
    m = Model()
    wood = grain("wood", -0.10, 0.8)
    rock = aged("mine_wall", 0.06, seed=1.3)
    for x, z, half, turn in ((-13, 12, 10, 20), (12, 15, 11, -14), (15, -8, 9, 40), (-15, -10, 9, 65), (0, 22, 9, 5), (1, -20, 10, 30)):
        m.stone((x, 5.0, z), (half, 8.0, half), rock, rot=(0, turn, 0), sits=5.0)
    m.box((0, 33.0, 0), (11.6, 32.0, 12.6), wood, round=2.2)
    m.box((0, 24.0, 0), (12.8, 2.6, 14.0), DARK_IRON, round=0.6)
    m.box((0, 68.0, 0), (21.6, 5.0, 11.4), wood, round=1.2)
    for side in (-1, 1):
        m.limb((side * 9.0, 50.0, 6.0), (side * 17.0, 63.0, 6.0), 3.0, 3.0, wood)
        m.ball((side * 16.0, 68.0, 11.6), (2.0, 2.0, 1.4), IRON)
    return m


# O meio de cada esteio de um par, a metade da largura dele e a da travessa.
APART, SLIM, REACH = 25.4, 10.0, 46.0
# As pedras do pé dele: lado (o de fora é o positivo), frente, tamanho e giro.
FOOTING = ((-12, 13, 11, -14), (11.6, 11, 10, 20), (11.8, -9, 9.6, 65), (-14, -9, 9, 40), (0, 22, 9, 5), (1, -20, 10, 30))


def _pair(wood):
    """Os dois esteios de um par, com a mão francesa de fora."""
    m = Model()
    rock = aged("mine_wall", 0.06, seed=1.3)
    for side in (-1, 1):
        x = side * APART
        for out, z, half, spin in FOOTING:
            m.stone((x + side * out, 5.0, z), (half, 8.0, half), rock, rot=(0, side * spin + 10.0, 0), sits=5.0)
        m.box((x, 33.0, 0), (SLIM, 32.0, 12.0), wood, round=2.0)
        m.box((x, 24.0, 0), (SLIM + 1.2, 2.6, 13.4), DARK_IRON, round=0.6)
        m.limb((x + side * 8.0, 52.0, 5.0), (x + side * 15.0, 63.0, 5.0), 2.8, 2.8, wood)
    m.stone((0, 3.0, 9.0), (8.4, 6.4, 8.0), rock, rot=(0, 30, 0), sits=3.0)
    return m


def mine_pair():
    """Duas escoras vizinhas são um quadro só: uma travessa para os dois esteios e, no vão, um X
    de tábuas encaixado, que trava o quadro."""
    wood = grain("wood", -0.10, 0.8)
    m = _pair(wood)
    for side, z in ((1, 0.0), (-1, 3.8)):
        m.limb((-side * 17.0, 12.0, z), (side * 17.0, 62.0, z), 3.2, 3.2, wood)
    m.ball((0, 37.0, 7.6), (2.0, 2.0, 1.4), IRON)
    m.box((0, 68.0, 0), (REACH, 5.0, 9.6), _beam(), round=1.2)
    for x in (-APART, 0.0, APART):
        m.ball((x, 68.0, 9.8), (2.0, 2.0, 1.4), IRON)
    return m


def mine_pair_cracked():
    """O mesmo quadro com a travessa rachada: ela cede no meio, entre duas cintas de ferro, e um
    pontalete novo, com a cunha em cima, foi posto embaixo da trinca."""
    m = _pair(grain("wood", -0.10, 0.8))
    for side in (-1, 1):
        with m.push((0, 66.0, 0), (0, 0, side * 3.0)):
            m.box((side * REACH / 2, 0, 0), (REACH / 2, 5.0, 9.6), _beam(-side * REACH / 2), round=0.6)
            m.box((side * 9.4, 0, 0), (1.9, 5.8, 10.4), DARK_IRON, round=0.5)
            m.ball((side * APART, 0, 9.8), (2.0, 2.0, 1.4), IRON)
    fresh = Material("wood", shift=-0.02)
    m.cylinder((0, 31.0, 2.0), 5.0, 27.0, fresh, round=0.6)
    m.box((0, 59.4, 2.0), (8.6, 1.8, 8.0), fresh, round=0.5)
    return m


def _beam(crack=None):
    """A madeira da travessa, mais escura no alto, que não é um tampo de mesa. crack é onde a
    trinca em zigue-zague a atravessa."""
    wood = grain("wood", -0.10, 0.8, axis=0)

    def paint(local, model, part):
        tones, shade = wood.paint(local, model, part)
        shade = shade - np.where(local[:, 1] > 4.4, 0.11, 0.0)
        if crack is not None:
            way = (local[:, 1] - local[:, 2] * 0.8) * 0.16
            bend = 5.0 * np.abs(way - np.floor(way + 0.5)) - 1.2
            shade = np.where(np.abs(local[:, 0] - crack - bend) < 1.2, -0.6, shade)
        return tones, shade.astype(np.float32)

    return Material(wood.ramp, shift=wood.shift, paint=paint)


def _drums(m, y, material, radius, heights, seed):
    """Fuste de tambores de pedra, um pouco fora de prumo."""
    rng = np.random.RandomState(seed)
    for i, height in enumerate(heights):
        wide = radius + (0.9 if i % 2 else 0.0)
        m.cylinder((rng.uniform(-0.6, 0.6), y + height / 2, 0), wide, height / 2, material, round=1.5)
        y += height
    return y


def stone():
    """Coluna do tutorial: tambores de pedra lascada."""
    m = Model()
    rock = aged("stone_wall", 0.04, "green", 4.0, 0.8)
    y = _base(m, rock, rock)
    y = _drums(m, y, rock, 13.2, (13, 12, 13, 12), 4)
    _capital(m, y, rock, rock)
    return m


def moss():
    """Coluna das ruínas, com hera."""
    m = Model()
    rock = aged("moss_floor", -0.04, "green", 5.0, 2.6)
    y = _base(m, rock, rock)
    y = _drums(m, y, rock, 13.2, (13, 12, 13, 12), 9)
    _capital(m, y, rock, rock)
    ivy(m, ((-8.0, 60, 16), (6.0, 62, 32)), 14.0)
    # O musgo do piso sobe no pedestal, mais de um lado que do outro.
    for x, z, size, rise in ((-15.0, 27.0, 7.6, 3.4), (-6.0, 29.0, 5.4, 2.6), (-19.0, 14.0, 5.0, 3.6), (15.0, 29.0, 5.6, 2.8), (19.0, 20.0, 4.0, 3.0)):
        m.ball((x, 8.0, z), (size, rise, size * 0.9), Material("moss_wall", shift=-0.02, paint=_tufted))
    return m


def _tufted(_local, model, _part):
    """Almofadas de musgo: pontos claros e escuros bem miúdos."""
    x, y, z = model.T
    bumps = np.sin(x * 1.7 + z * 0.5) * np.sin(y * 1.9 + z * 1.1 + x * 0.4)
    return {}, (np.where(bumps > 0.45, 0.13, 0.0) - np.where(bumps < -0.45, 0.13, 0.0)).astype(np.float32)


def ice():
    """Coluna do gelo, com neve no capitel e no pé."""
    m = Model()
    rock = aged("ice_wall", 0.06, seed=3.1)
    snow = Material("ice", shift=0.10, contrast=0.9)
    y = _base(m, rock, rock)
    y = _drums(m, y, rock, 13.2, (17, 16, 17), 6)
    top = _capital(m, y, rock, rock)
    for x, z, size, rise in ((-9.0, 4.0, 11.0, 4.6), (7.0, -3.0, 12.6, 6.4), (10.0, 8.0, 9.0, 3.8), (-2.0, 10.0, 9.0, 4.0), (-8.0, -8.0, 10.0, 4.0)):
        m.ball((x, top - 0.6, z), (size, rise, size * 0.94), snow, blend=2.0)
    for x, z in ((-15.0, 26.0), (13.0, 28.0), (17.0, 6.0)):
        m.ball((x, 8.6, z), (7.0, 3.4, 6.4), snow)
    return m


def kennel():
    """Pilar de tijolo do canil, com a tampa de pedra."""

    def paint(local, _model, _part):
        y = local[:, 1] + 40.0
        row = np.floor(y / 6.0)
        side = np.where(np.abs(local[:, 0]) > np.abs(local[:, 2]) * 0.86, local[:, 2], local[:, 0])
        joint = np.mod(side + row * 6.0, 12.0) < 1.1
        seam = np.mod(y, 6.0) < 1.1
        tint = np.sin(row * 7.1 + np.floor((side + row * 6.0) / 12.0) * 3.7) * 0.06
        return {}, np.where(joint | seam, -0.22, tint).astype(np.float32)

    m = Model()
    cap = Material("clay", shift=0.02)
    y = _base(m, cap, cap)
    m.box((0, y + 25.0, 0), (13.0, 25.4, 14.6), Material("kennel_wall", shift=0.12, paint=paint), round=0.6)
    _capital(m, y + 50.0, cap, cap)
    return m
