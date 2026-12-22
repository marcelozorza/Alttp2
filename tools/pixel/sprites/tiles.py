"""Atlas das casas de cada tema, os tons da poeira dele e o fundo dos buracos."""

from .. import themes
from ..sheet import Ramp, Still


def items():
    pits = [
        Still("pit_dark", themes.pit_dark),
        Still("pit_sky", themes.pit_sky),
        Still("pit_clouds", themes.pit_clouds),
        Still("pit_abyss", themes.pit_abyss),
    ]
    atlases = [Still(f"tiles_{name}", lambda name=name: themes.atlas(name)) for name in themes.THEMES]
    dusts = [Ramp(f"dust_{name}", spec["f"]) for name, spec in themes.THEMES.items()]
    return atlases + dusts + pits
