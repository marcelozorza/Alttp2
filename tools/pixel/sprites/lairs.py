"""As duas peças que só a sala do chefe tem: a do meio da parede do fundo, com a
altura que a barra do alto da tela deixa ver, e a do chão."""

from .. import arenas, burrows, glass, themes
from ..models import lairs
from ..sheet import Still
from . import behind
from .furniture import still, turning

# A peça da parede é a mais importante da dungeon, e recua menos que os móveis das outras salas.
GRAND = 0.7


def items():
    walls = {
        "stone": turning("lair_stone", (222, 108), lairs.great_fountain, 8, 5),
        "castle": [still("lair_castle", lairs.empty_plinth, (222, 108))],
        "keep": [still("lair_keep", lairs.royal_dais, (222, 108))],
        "ice": [still("lair_ice", lairs.whale_bones, (222, 108))],
        "moss": [still("lair_moss", lairs.feeding_altar, (222, 108))],
        "kennel": [still("lair_kennel", lairs.guard_house, (222, 108))],
        "windmill": turning("lair_windmill", (222, 108), lairs.master_gear, 24, 5),
        "sky": turning("lair_sky", (246, 102), lairs.winged_moon, 10, 8),
        "mine": turning("lair_mine", (222, 102), lairs.boring_head, 18, 4),
    }
    return [
        *(piece for theme, drawn in walls.items() for piece in behind(theme, *drawn, share=GRAND)),
        Still("lair_castle_light", lambda: glass.triptych_light((222, 198))),
        *(Still(f"arena_{name}", lambda name=name: arenas.ARENAS[name](themes.THEMES[name])) for name in arenas.ARENAS),
        Still("burrows", lambda: burrows.dug(themes.THEMES["mine"])),
    ]
