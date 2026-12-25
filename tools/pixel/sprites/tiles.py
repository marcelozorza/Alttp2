"""Atlas das casas de cada tema, os tons do piso e da parede dele, as peças dos trechos largos
de piso e o fundo dos buracos."""

from functools import partial

from .. import patches, pits, themes
from ..sheet import Ramp, Still

PITS = (pits.dark, pits.mist, pits.lava, pits.lake, pits.bones, pits.beams, pits.sky, pits.clouds, pits.abyss)


def items():
    atlases = [Still(f"tiles_{name}", lambda name=name: themes.atlas(name)) for name in themes.THEMES]
    tones = [Ramp(f"tones_{name}", spec["f"], spec["w"]) for name, spec in themes.THEMES.items()]
    laid = [Still(f"patches_{name}", partial(patches.sheet, name, spec)) for name, spec in themes.THEMES.items()]
    below = [Still(f"pit_below_{name}", partial(pits.below, name)) for name in pits.BELOW]
    return atlases + tones + laid + below + [Still(f"pit_{bottom.__name__}", bottom) for bottom in PITS]
