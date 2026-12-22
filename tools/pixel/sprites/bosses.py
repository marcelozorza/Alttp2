"""Folhas dos nove chefes."""

from ..models import bosses as b
from ..sheet import Sheet

ACTS = {"walk": (6, 6), "slam_windup": (2, 4), "slam": (1, 6), "charge_windup": (2, 4), "charge": (4, 4), "recover": (2, 14)}
MOLE = {"walk": (6, 6), "windup": (2, 4), "dig": (4, 4), "dizzy": (4, 8), "cling": (2, 6)}
GARGOYLE = {"perch": (4, 14), "fly": (6, 5), "windup": (2, 4), "dive": (2, 4), "stunned": (2, 12)}


def _sheet(name, model, size, foot, clips, side=78.0, sides=("down", "up", "side")):
    sheet = Sheet(name, size, foot, drop=0, side=side)
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: model(clip, t), count, ticks, sides=sides)
    return sheet


def items():
    dog = dict(size=(258, 234), foot=(129, 186))
    guard = {k: v for k, v in ACTS.items() if not k.startswith("slam")}
    out = [
        _sheet(f"crab_{skin}", lambda clip, t, skin=skin: b.crab(clip, t, skin), (171, 162), (87, 123), ACTS)
        for skin in ("shell", "thick", "core")
    ]
    out += [
        _sheet("cerberus_shell", lambda c, t: b.hound(c, t, heads=3, collar="red", armor=b.STONE), clips=ACTS, **dog),
        _sheet("cerberus_core", lambda c, t: b.hound(c, t, heads=3, collar="red", ember=True), clips=ACTS, **dog),
        _sheet("sentinel_shell", lambda c, t: b.hound(c, t, "stone", collar=None), clips=ACTS, **dog),
        _sheet("sentinel_frost", lambda c, t: b.hound(c, t, "ice", collar=None), clips=ACTS, **dog),
        _sheet("sentinel_core", lambda c, t: b.hound(c, t, "rottweiler"), clips=ACTS, **dog),
        _sheet("guard_dog", lambda c, t: b.hound(c, t, "mastiff", collar="spiked"), clips=dict(guard, stunned=(4, 10)), **dog),
        _sheet("scarecrow_shell", lambda c, t: b.scarecrow(c, t, True), (204, 216), (102, 180), ACTS, 70.0),
        _sheet("scarecrow_core", lambda c, t: b.scarecrow(c, t, False), (204, 216), (102, 180), ACTS, 70.0),
        _sheet("gargoyle", b.gargoyle, (204, 192), (102, 156), GARGOYLE, 62.0),
        _sheet("drill_mole", b.mole, (141, 156), (69, 126), MOLE, 68.0),
        _sheet("mole_mound", b.mole, (90, 60), (45, 39), {"mound": (4, 6)}, sides=("down",)),
        _sheet("iron_king_armor", lambda c, t: b.king(c, t, True), (204, 204), (102, 156), ACTS, 72.0),
        _sheet("iron_king_bare", lambda c, t: b.king(c, t, False), (204, 204), (102, 156), ACTS, 72.0),
    ]
    return out
