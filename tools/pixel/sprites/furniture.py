"""As peças grandes encostadas na parede do norte. A barra do alto da tela cobre
o que passa de 69 pixels acima do pé delas."""

import math

import numpy as np

from .. import palette, sdf
from ..models import furnishings as n
from ..models import furniture as f
from ..models import heirlooms as h
from ..models import pastimes as p
from ..models import trades as t
from ..models import workshop as w
from ..sheet import Sheet, Still
from . import behind

# Quanto de cada desenho fica abaixo do pé (RoomDecor.BELOW, em pixels do mundo).
BELOW = 12


def still(name, model, size):
    return Still(name, lambda: sdf.render(model(), size, (size[0] / 2, size[1] - BELOW)))


def strung(image, t):
    """Riscos de um pixel, sem contorno, nos vãos do desenho: as cordas da harpa. O
    brilho desce por uma corda de cada vez."""
    steel = palette.ramp("steel")
    solid = image[:, :, 3] > 0
    for i, x in enumerate(range(17, 41, 4)):
        # Do pescoço da harpa até a caixa de som.
        top = int(np.argmax(solid[:, x]))
        top += int(np.argmin(solid[top:, x]))
        length = int(np.argmax(solid[top:, x]))
        spot = ((t * 2 - i * 0.14) % 2) * length
        for k in range(length):
            image[top + k, x] = (*steel[5 if abs(k - spot) < 3 else 3], 255)
    return image


def barred(image, foot):
    """As grades da gaiola: as de trás, escuras, só nos vãos, e as da frente por cima
    de tudo. As do alto se juntam na argola."""
    gold = palette.ramp("gold")
    middle, bottom, neck, top = foot[0] - 4, round(foot[1] - 22), round(foot[1] - 45), round(foot[1] - 56)
    for front in (False, True):
        for i in range(7):
            angle = math.radians(-78 + 26 * i)
            tone = gold[(1 if i < 4 else 0) if not front else (4 if i < 3 else 3 if i < 5 else 2)]
            for y in range(top, bottom + 1):
                spread = 1.0 if y >= neck else math.sqrt(max(0.0, 1 - ((neck - y) / (neck - top)) ** 2))
                x = int(round(middle + 13 * math.sin(angle) * spread * (1 if front else 0.86)))
                if front or image[y, x, 3] == 0:
                    image[y, x] = (*tone, 255)
    return image


def steaming(image, t, spout, high=17):
    """O fio de vapor que sobe do bico, ondula e some no ar."""
    tones = palette.ramp("frost")
    for k in range(high):
        u = k / high
        x = spout[0] + math.sin(u * 6.0 - math.tau * t) * (0.4 + 2.0 * u) + 2.0 * u
        for side in range(1 + (0.2 < u < 0.7)):
            spot = (spout[1] - k, int(round(x)) + side)
            if image[spot][3] == 0:
                image[spot] = (*tones[5], int(210 * (1 - u) ** 0.8))
    return image


def warped(image, foot):
    """Os fios esticados do tear, só nos vãos, da trave do alto até o pano."""
    tones = palette.ramp("bone")
    top, bottom = round(foot[1] - 60), round(foot[1] - 33)
    for i, x in enumerate(range(round(foot[0]) - 27, round(foot[0]) + 28, 2)):
        for y in range(top, bottom):
            if image[y, x, 3] == 0:
                image[y, x] = (*tones[4 if i % 2 else 3], 255)
    return image


def turning(name, size, pose, frames, ticks, after=None):
    """Peça que se mexe: o desenho parado e a folha do laço. pose recebe de 0 a
    1, e after retoca o desenho pronto."""
    foot = (size[0] / 2, size[1] - BELOW)
    draw = lambda t: sdf.render(pose(t), size, foot)
    shot = lambda t: lambda: after(draw(t), t) if after else draw(t)
    sheet = Sheet(f"{name}_loop", size, (0, 0), loose=True)
    return [Still(name, shot(0.0)), sheet.clip("loop", [shot(i / frames) for i in range(frames)], ticks)]


def items():
    return [
        *behind(
            "stone",
            still("stone_hound", f.stone_hound, (48, 81)),
            *turning("fountain", (60, 81), f.fountain, 8, 5),
            still("bone_shrine", n.bone_shrine, (60, 81)),
            still("lectern", n.lectern, (60, 66)),
            *turning("well", (60, 81), h.well, 12, 8),
            still("colossus_paw", h.colossus_paw, (66, 78)),
            still("knight_tomb", h.knight_tomb, (81, 81)),
            *turning("candle_altar", (81, 81), h.candle_altar, 8, 6),
        ),
        *behind(
            "castle",
            still("bookcase", f.bookcase, (75, 81)),
            still("armchair", f.armchair, (54, 75)),
            *turning("clock", (42, 81), lambda t: f.clock(math.sin(math.tau * t)), 16, 7),
            *turning("hearth_castle", (81, 81), n.hearth, 8, 6),
            still("organ", n.organ, (81, 81)),
            still("globe", n.globe, (57, 75)),
            *turning("scratching_post", (51, 81), h.scratching_post, 16, 7),
            *turning("laid_table", (66, 81), h.laid_table, 8, 6),
            *turning("aquarium", (81, 81), h.aquarium, 24, 6, h.swim),
            *turning("royal_portrait", (81, 81), h.royal_portrait, 8, 6, h.painted),
        ),
        *behind(
            "ice",
            still("snow_hound", f.snow_hound, (60, 81)),
            still("fish_rack", f.fish_rack, (72, 69)),
            still("sled", f.sled, (72, 63)),
            still("igloo", n.igloo, (81, 81)),
            still("ski_rack", n.ski_rack, (66, 81)),
            *turning("snow_lantern", (57, 81), n.snow_lantern, 8, 7),
            still("longship", p.longship, (81, 81)),
            *turning("camp_fire", (81, 81), p.camp_fire, 8, 6, lambda image, t: steaming(image, t, (56, 28))),
            still("snow_seal", p.snow_seal, (66, 81)),
            still("wood_shed", p.wood_shed, (81, 81)),
        ),
        *behind(
            "moss",
            still("cat_idol", f.cat_idol, (66, 75)),
            still("broken_column", f.broken_column, (69, 75)),
            still("stele", n.stele, (57, 81)),
            still("old_roots", n.old_roots, (81, 81)),
            still("seated_cat", n.seated_cat, (54, 81)),
            *turning("nested_cat", (54, 81), h.nested_cat, 18, 6),
            *turning("mushroom_log", (72, 69), h.mushroom_log, 16, 7, h.spores),
            *turning("mossy_fountain", (81, 81), h.mossy_fountain, 8, 5),
            *turning("owl_tree", (81, 81), h.owl_tree, 32, 7),
        ),
        *behind(
            "kennel",
            still("dog_house_red", f.dog_house, (72, 81)),
            still("dog_house_teal", lambda: f.dog_house("teal"), (72, 81)),
            still("kibble", f.kibble, (66, 66)),
            still("bath_tub", w.bath_tub, (81, 69)),
            still("toy_basket", w.toy_basket, (66, 66)),
            still("trophy_shelf", w.trophy_shelf, (78, 81)),
            still("hydrant", p.hydrant, (45, 72)),
            still("dog_bed", p.dog_bed, (69, 69)),
            *turning("cat_tree", (63, 81), p.cat_tree, 12, 6),
            *turning("dog_wheel", (81, 81), p.dog_wheel, 12, 4),
        ),
        *behind(
            "windmill",
            still("flour_stack", f.flour_stack, (66, 66)),
            still("millstones", f.millstones, (75, 66)),
            *turning("mill_cog", (75, 78), lambda t: f.mill_cog(90 * t), 24, 5),
            *turning("bread_oven", (81, 81), w.bread_oven, 8, 6),
            *turning("hopper", (63, 81), w.hopper, 6, 4),
            still("wheat_sheaves", w.wheat_sheaves, (75, 75)),
            *turning("spinning_wheel", (81, 81), t.spinning_wheel, 8, 5),
            *turning("weather_cat", (57, 81), t.weather_cat, 16, 7),
            still("dough_table", t.dough_table, (78, 72)),
            *turning("loom", (81, 81), t.loom, 16, 5, lambda image, _t: warped(image, (40.5, 69))),
        ),
        *behind(
            "sky",
            still("sky_column", f.column, (36, 81)),
            still("armillary", f.armillary, (51, 78)),
            still("telescope", f.telescope, (60, 75)),
            still("winged_hound", w.winged_hound, (81, 81)),
            *turning("wind_harp", (60, 81), lambda _t: w.wind_harp(), 16, 5, strung),
            still("star_chart", w.star_chart, (66, 81)),
            *turning("orrery", (81, 81), t.orrery, 36, 7),
            *turning("fish_airship", (81, 81), t.fish_airship, 16, 7),
            still("dovecote", t.dovecote, (54, 81)),
            *turning("carp_pole", (57, 81), t.carp_pole, 12, 6),
        ),
        *behind(
            "mine",
            still("tool_rack", f.tool_rack, (81, 72)),
            still("winch", f.winch, (75, 69)),
            still("ore_cart", f.ore_cart, (78, 63)),
            still("pit_props", w.pit_props, (81, 66)),
            *turning("canary_cage", (48, 81), w.canary_cage, 24, 5, lambda image, _t: barred(image, (24, 69))),
            *turning("steam_pump", (81, 81), w.steam_pump, 16, 5),
            *turning("smelter", (81, 81), t.smelter, 8, 6),
            *turning("gold_scale", (75, 78), t.gold_scale, 16, 7),
            *turning("sluice", (81, 72), t.sluice, 8, 5),
            *turning("drill_cart", (81, 78), t.drill_cart, 8, 5, lambda image, t: steaming(image, t, (38, 14), 12)),
        ),
        *behind(
            "keep",
            still("keep_armor", f.armor, (51, 81)),
            still("weapon_rack", f.weapon_rack, (72, 78)),
            still("war_drum", f.war_drum, (69, 75)),
            still("war_table", w.war_table, (81, 66)),
            still("cat_king", w.cat_king, (63, 81)),
            *turning("hearth_keep", (81, 81), lambda t: n.hearth(t, "keep"), 8, 6),
            still("helm_rack", h.helm_rack, (69, 81)),
            still("iron_cage", h.iron_cage, (51, 81)),
            *turning("forge", (81, 81), h.forge, 18, 6, h.sparks),
            *turning("war_map", (81, 81), h.war_map, 8, 7, h.charted),
        ),
    ]
