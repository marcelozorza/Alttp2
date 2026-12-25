"""As duas peças que só a sala do chefe tem: a do meio da parede do fundo, com a
altura que a barra do alto da tela deixa ver, e a do chão."""

from .. import arenas, burrows, glass, themes
from ..models import lairs
from ..sheet import Still
from .furniture import still, turning


def items():
    grounds = [Still(f"arena_{name}", lambda name=name: arenas.ARENAS[name](themes.THEMES[name])) for name in arenas.ARENAS]
    grounds.append(Still("burrows", lambda: burrows.dug(themes.THEMES["mine"])))
    return [
        *turning("lair_stone", (222, 108), lairs.great_fountain, 8, 5),
        still("lair_castle", lairs.empty_plinth, (222, 108)),
        Still("lair_castle_light", lambda: glass.triptych_light((222, 198))),
        still("lair_keep", lairs.royal_dais, (222, 108)),
        still("lair_ice", lairs.whale_bones, (222, 108)),
        still("lair_moss", lairs.feeding_altar, (222, 108)),
        still("lair_kennel", lairs.guard_house, (222, 108)),
        *turning("lair_windmill", (222, 108), lairs.master_gear, 24, 5),
        *turning("lair_sky", (246, 102), lairs.winged_moon, 10, 8),
        *turning("lair_mine", (222, 102), lairs.boring_head, 18, 4),
        *grounds,
    ]
