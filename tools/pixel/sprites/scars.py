"""As marcas no chão: fuligem, brasas e rachaduras (world/scars.gd)."""

from functools import partial

from .. import scars
from ..sheet import Sheet

# Até onde vai a fuligem de cada explosão, em pixels de arte, e as sementes dela. A da
# bazuca é a mais larga.
SOOT = {"": (66, (3, 8)), "wide_": (102, (5, 6))}
# Grupos de brasas, que se apagam um depois do outro.
COALS = 3
# As sementes das rachaduras, a da pancada de um chefe e a de uma pedra que cai, e quanto
# delas já se abriu em cada quadro.
CRACKS = {"": (scars.SLAM, (3, 12)), "small_": (scars.DENT, (2, 8))}
OPENING = (0.44, 0.76, 1.0)


def items():
    sheet = Sheet("floor_scar", (scars.SIDE, scars.SIDE))
    for blast, (reach, seeds) in SOOT.items():
        for i, seed in enumerate(seeds):
            sheet.clip(f"soot_{blast}{i}", [partial(scars.soot, reach, seed)])
        for i in range(COALS):
            sheet.clip(f"coals_{blast}{i}", [partial(scars.coals, reach, reach + i)])
    for size, (blow, seeds) in CRACKS.items():
        for i, seed in enumerate(seeds):
            for layer, name in enumerate(("cleft", "lip")):
                draws = [partial(scars.crack, blow, seed, layer, grown) for grown in OPENING]
                sheet.clip(f"{name}_{size}{i}", draws, 2, loop=False)
    return [sheet]
