"""Atlas das casas de cada tema, os tons do piso e da parede dele e o fundo dos
buracos."""

from .. import pits, themes
from ..sheet import Ramp, Still

PITS = (pits.dark, pits.mist, pits.lava, pits.lake, pits.bones, pits.beams, pits.sky, pits.clouds, pits.abyss)


def items():
    atlases = [Still(f"tiles_{name}", lambda name=name: themes.atlas(name)) for name in themes.THEMES]
    tones = [Ramp(f"tones_{name}", spec["f"], spec["w"]) for name, spec in themes.THEMES.items()]
    return atlases + tones + [Still(f"pit_{bottom.__name__}", bottom) for bottom in PITS]
