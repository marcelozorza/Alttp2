"""Folhas dos nove chefes."""

from ..models import bosses as b
from ..models.hound import STONE, hound
from ..sheet import Sheet

ACTS = {"walk": (6, 6), "slam_windup": (2, 4), "slam": (1, 6), "charge_windup": (2, 4), "charge": (4, 4), "recover": (2, 14)}
GUARD = dict({k: v for k, v in ACTS.items() if not k.startswith("slam")}, stunned=(4, 10))
MOLE = {"idle": (4, 10), "dig": (4, 4)}
MOLE_ONCE = {"burst": (7, 3), "sink": (10, 3)}
MOLE_FRONT = {"dizzy": (4, 8), "cling": (2, 6)}
GARGOYLE = {"perch": (4, 14), "fly": (6, 5), "windup": (2, 4), "dive": (2, 4), "stunned": (2, 12)}
ROOM = {"room": (330, 330), "foot": (165, 240)}


def _sheet(name, model, clips, side=78.0, front=0.0, sides=("down", "up", "side"), room=(270, 270), foot=(135, 195)):
    sheet = Sheet(name, room, foot, side=side, front=front, trim=True)
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: model(clip, t), count, ticks, sides=sides)
    return sheet


def _hound(name, clips=None, front=24.0, **looks):
    """Um cão é comprido: de frente e de costas, aparece um pouco de lado."""
    return _sheet(name, lambda clip, t: hound(clip, t, **looks), clips or ACTS, front=front, **ROOM)


def _mole():
    """A entrada e a saída do chão tocam uma vez só. Tonta e na parede, ela
    fica sempre de frente."""
    sheet = _sheet("drill_mole", b.mole, MOLE, 68.0)
    for clips, options in ((MOLE_ONCE, {"loop": False}), (MOLE_FRONT, {"sides": ("down",)})):
        for clip, (count, ticks) in clips.items():
            sheet.turn(clip, lambda t, _yaw, clip=clip: b.mole(clip, t), count, ticks, **options)
    return sheet


def _furrow():
    sheet = Sheet("mole_furrow", (90, 66), (45, 42), trim=True)
    for i in range(3):
        sheet.clip(f"rest_{i}", [lambda i=i, t=t / 7: b.furrow(30 + i, t) for t in range(5)], 16, loop=False)
    return sheet


def items():
    return [
        *(_sheet(f"crab_{skin}", lambda clip, t, skin=skin: b.crab(clip, t, skin), ACTS) for skin in b.CRAB_SHELLS),
        _hound("cerberus_shell", looks="cerberus", heads=3, armor=STONE, front=12.0),
        _hound("cerberus_core", looks="cerberus", heads=3, ember=True, front=12.0),
        _hound("sentinel_shell", looks="stone", collar=None),
        _hound("sentinel_frost", looks="ice", collar=None),
        _hound("sentinel_core", looks="rottweiler"),
        _hound("guard_dog", GUARD, looks="mastiff", collar="spiked"),
        _sheet("scarecrow_shell", lambda clip, t: b.scarecrow(clip, t, True), ACTS, 70.0, **ROOM),
        _sheet("scarecrow_core", lambda clip, t: b.scarecrow(clip, t, False), ACTS, 70.0, **ROOM),
        _sheet("gargoyle", b.gargoyle, GARGOYLE, 62.0, **ROOM),
        _mole(),
        _furrow(),
        _sheet("mole_mound", b.mound, {"mound": (8, 3), "warn": (8, 2)}, sides=("down",)),
        _sheet("iron_king_armor", lambda clip, t: b.king(clip, t, True), ACTS, 72.0, **ROOM),
        _sheet("iron_king_bare", lambda clip, t: b.king(clip, t, False), ACTS, 72.0, **ROOM),
    ]
