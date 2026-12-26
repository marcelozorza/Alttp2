"""O que anda no ar das salas, do mundo (world/air.gd) e da tela de vitória
(ui/victory_art.gd), numa folha só."""

from .. import air
from ..sheet import Sheet

# Tons da poeira de cada lugar: apagada, meia-luz e acesa.
DUST = {
    "stone": ("bone", 1, 2, 3),
    "castle": ("gold", 2, 3, 4),
    "kennel": ("tan", 2, 3, 4),
    "windmill": ("windmill_wall", 4, 5, 6),
    "mine": ("tan", 2, 3, 4),
    "moss": ("green", 3, 4, 5),
}
# Cores do confete e da serpentina: o verso, a frente e o brilho.
PARTY = {
    "red": (2, 3, 5),
    "gold": (2, 4, 5),
    "blue": (2, 4, 5),
    "green": (3, 5, 6),
    "magenta": (2, 3, 5),
    "fur": (2, 4, 5),
}


def _sheet():
    sheet = Sheet("air", air.SIZE, air.CENTER)
    for place, tones in DUST.items():
        sheet.clip(f"mote_{place}", air.mote(*tones), 42, loop=False)
        sheet.clip(f"speck_{place}", air.speck(*tones), 48, loop=False)
    for size in range(len(air.FLAKES)):
        sheet.clip(f"flake_{size}", [air.flake(size)])
    sheet.clip("firefly", air.firefly(10), 14, loop=False)
    sheet.clip("ember", air.ember(), 22, loop=False)
    sheet.clip("fur", air.fur(), 22)
    sheet.clip("feather", air.feather(12), 14)
    sheet.clip("leaf_green", air.leaf(12, "green", 3, 5), 7)
    sheet.clip("leaf_dry", air.leaf(12, "leaf_dry", 2, 4), 7)
    sheet.clip("seed", air.seed(), 26)
    sheet.clip("butterfly_gold", air.butterfly("gold", 2, 3, 4), 5)
    sheet.clip("butterfly_blue", air.butterfly("blue", 2, 3, 5), 5)
    sheet.clip("butterfly_white", air.butterfly("bone", 3, 5, 4), 5)
    sheet.clip("breeze", air.breeze(18), 4, loop=False)
    sheet.clip("grit", air.grit(16), 4, loop=False)
    for ramp, tones in PARTY.items():
        sheet.clip(f"confetti_{ramp}", air.confetti(ramp, *tones), 5)
    for ramp in ("red", "gold", "blue"):
        sheet.clip(f"ribbon_{ramp}", air.ribbon(8, ramp, *PARTY[ramp]), 6)
    sheet.clip("bird", air.bird(), 6)
    return sheet


def items():
    return [_sheet()]
