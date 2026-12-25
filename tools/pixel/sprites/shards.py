"""Os cacos das cascas dos chefes, uma folha por casca (enemies/shell_shards.gd): as peças que se
reconhecem dele, os pedaços soltos, o pó e as lascas miúdas da quebra."""

from functools import partial

import numpy as np

from .. import fx, palette, sdf, themes
from ..models import shards
from ..sheet import Sheet

CELL, FOOT = (54, 54), (27, 27)
TURNS = 8
PUFFS = 7
# O tamanho dos pedaços soltos. A segunda camada da Sentinela cai por cima da primeira e solta
# menos deles, e o guardião antigo tem mais peças inteiras.
LOOSE = {"big": (8.8, 8.0), "mid": (5.8, 5.2, 4.6), "small": (3.1, 2.7, 2.3)}
FEWER = {"elder": {"big": 1}, "frost": {"mid": 2, "small": 2}}
FLECKS = (2.2, 1.7)
# O piso em que cada casca cai e a rampa do pó dela.
FLOORS = {"crab": "stone", "elder": "ice", "cement": "castle", "frost": "castle", "colossus": "moss", "king": "keep"}
DUST = {"crab": "ice", "elder": "blue", "cement": "cement", "frost": "ice", "colossus": "moss_floor", "king": "iron"}
# Os tons do piso no contorno e na sombra de um caco parado.
JOINT, SHADE = 1, 2


def _flying(model, outline=True):
    return sdf.render(model, CELL, FOOT, outline=outline)


def _settled(model, floor):
    """O caco parado: um tom abaixo do que voa, com o contorno da cor da junta do piso e a
    sombra dele no chão. De contorno preto e tom cheio, ele parecia coisa de pegar. No gelo
    claro da geleira ele guarda o tom, porque um caco ainda mais escuro pareceria um buraco."""
    full = sdf.render(model, CELL, FOOT, outline=False)
    solid = full[..., 3] > 0
    image = full.copy()
    # O musgo e os poros de uma pedra têm a rampa deles.
    ramps = {material.ramp for material in model.materials} | {"moss_wall"}
    for ramp in ramps if floor != "ice" else ():
        tones = palette.ramp(ramp)
        for dark, light in zip(tones, tones[1:]):
            image[solid & (full[..., :3] == light).all(axis=2), :3] = dark
    edge = np.zeros_like(solid)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        edge |= sdf.move(solid, dy, dx)
    edge &= ~solid
    cast = (sdf.move(solid | edge, 1, 1) | sdf.move(solid | edge, 2, 1)) & ~solid & ~edge
    tones = palette.ramp(themes.THEMES[floor]["f"])
    for mask, tone in ((cast, SHADE), (edge, JOINT)):
        image[mask] = (*tones[tone], 255)
    return image


def _puff(ramp, seed, t):
    """Uma nuvem de pó da casca, das que saem em roda do corpo na quebra. t vai de 0 a 1."""
    balls, bites = fx.lobes(t, (FOOT[0], FOOT[1] + 3), 5, seed, 2, (2, 11), (6.0, 10.4), 7, slow=0.7, flat=0.84, shut=0.08)
    mask, light, _ = fx.cloud(*CELL, balls, seed, rough=0.08, merge=1.4, bites=bites, frayed=0.16)
    return fx.paint(mask, 0.42 + 0.5 * light**1.3, ramp)


def _sheet(kind):
    sheet = Sheet(f"shards_{kind}", CELL, FOOT, loose=True)

    def piece(name, model):
        """As viradas no ar e, no fim, o caco parado, que está na pose da primeira."""
        turns = [partial(lambda model, turn: _flying(model(turn)), model, turn / TURNS) for turn in range(TURNS)]
        sheet.clip(name, [*turns, lambda: _settled(model(0.0), FLOORS[kind])], ticks=2, loop=False)

    for name in shards.KINDS[kind][0]:
        piece(name, partial(shards.named, kind, name))
    for name, sizes in LOOSE.items():
        for i, size in enumerate(sizes[: FEWER.get(kind, {}).get(name)]):
            piece(f"{name}_{i}", partial(shards.loose, kind, size, len(name) * 10 + i))
    for i, size in enumerate(FLECKS):
        sheet.clip(f"fleck_{i}", [lambda size=size, turn=turn, i=i: _flying(shards.loose(kind, size, 70 + i, turn / 4), False) for turn in range(4)], ticks=2)
    for i in range(2):
        sheet.clip(f"dust_{i}", [partial(_puff, DUST[kind], 5 + i * 8, step / (PUFFS - 1)) for step in range(PUFFS)], ticks=3, loop=False)
    return sheet


def items():
    return [_sheet(kind) for kind in shards.KINDS]
