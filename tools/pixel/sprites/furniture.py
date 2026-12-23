"""As peças grandes encostadas na parede do norte. A barra do alto da tela cobre
o que passa de 69 pixels acima do pé delas."""

import math

from .. import sdf
from ..models import furniture as f
from ..sheet import Sheet, Still

# Quanto de cada desenho fica abaixo do pé (RoomDecor.BELOW, em pixels do mundo).
BELOW = 12


def _still(name, model, size):
    return Still(name, lambda: sdf.render(model(), size, (size[0] / 2, size[1] - BELOW)))


def _turning(name, size, pose, frames, ticks):
    """Peça que se mexe: o desenho parado e a folha do laço. pose recebe de 0 a
    1."""
    foot = (size[0] / 2, size[1] - BELOW)
    shot = lambda t: lambda: sdf.render(pose(t), size, foot)
    sheet = Sheet(f"{name}_loop", size, (0, 0), loose=True)
    return [Still(name, shot(0.0)), sheet.clip("loop", [shot(i / frames) for i in range(frames)], ticks)]


def items():
    return [
        _still("stone_hound", f.stone_hound, (48, 81)),
        *_turning("fountain", (60, 81), f.fountain, 8, 5),
        _still("bookcase", f.bookcase, (75, 81)),
        _still("armchair", f.armchair, (54, 75)),
        *_turning("clock", (42, 81), lambda t: f.clock(math.sin(math.tau * t)), 16, 7),
        _still("snow_hound", f.snow_hound, (60, 81)),
        _still("fish_rack", f.fish_rack, (72, 69)),
        _still("sled", f.sled, (72, 63)),
        _still("cat_idol", f.cat_idol, (66, 75)),
        _still("broken_column", f.broken_column, (69, 75)),
        _still("dog_house_red", f.dog_house, (72, 81)),
        _still("dog_house_teal", lambda: f.dog_house("teal"), (72, 81)),
        _still("kibble", f.kibble, (66, 66)),
        _still("flour_stack", f.flour_stack, (66, 66)),
        _still("millstones", f.millstones, (75, 66)),
        *_turning("mill_cog", (75, 78), lambda t: f.mill_cog(90 * t), 24, 5),
        _still("sky_column", f.column, (36, 81)),
        _still("armillary", f.armillary, (51, 78)),
        _still("telescope", f.telescope, (60, 75)),
        _still("tool_rack", f.tool_rack, (81, 72)),
        _still("winch", f.winch, (75, 69)),
        _still("ore_cart", f.ore_cart, (78, 63)),
        _still("keep_armor", f.armor, (51, 81)),
        _still("weapon_rack", f.weapon_rack, (72, 78)),
        _still("war_drum", f.war_drum, (69, 75)),
        _still("throne", f.throne, (69, 99)),
    ]
