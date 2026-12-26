"""Atlas das casas de cada tema, os tons do piso e da parede dele, as peças dos trechos largos
de piso, a comprida e as soleiras, o caminho gasto de porta a porta e o fundo dos buracos."""

from functools import partial

from .. import landmarks, patches, pits, themes, trail
from ..ground import T
from ..sheet import Ramp, Sheet, Still

PITS = (
    pits.dark, pits.mist, pits.lava, pits.lake, pits.tarn, pits.temple, pits.bones, pits.beams, pits.sky, pits.clouds, pits.abyss, pits.veil
)


def items():
    atlases = [Still(f"tiles_{name}", lambda name=name: themes.atlas(name)) for name in themes.THEMES]
    tones = [Ramp(f"tones_{name}", spec["f"], spec["w"]) for name, spec in themes.THEMES.items()]
    laid = [Still(f"patches_{name}", partial(patches.sheet, name, spec)) for name, spec in themes.THEMES.items()]
    laid += [Still(f"landmarks_{name}", partial(landmarks.sheet, name, spec)) for name, spec in themes.THEMES.items()]
    worn = [Still(f"trail_{name}", partial(trail.sheet, name, themes.THEMES[name])) for name in trail.TRAILS]
    below = [Still(f"pit_below_{name}", partial(pits.below, name)) for name in pits.BELOW]
    size = tuple(side * T + 2 * pits.MARGIN for side in pits.CLEARING)
    clearing = Sheet("pit_clearing", size, (pits.MARGIN, pits.MARGIN), loose=True).run("swell", pits.clearing, 8, 10)
    return atlases + tones + laid + worn + below + [clearing] + [Still(f"pit_{bottom.__name__}", bottom) for bottom in PITS]
