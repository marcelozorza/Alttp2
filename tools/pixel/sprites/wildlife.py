"""Os bichos que não lutam: os passarinhos, os do chão, as tocas deles e os peixes."""

from .. import birds, fish, wildlife
from ..sheet import Sheet, Still


def _animals(name, source, kinds):
    """Uma folha com as sequências de cada tipo de bicho: kinds dá as de cada um."""
    sheet = Sheet(name, source.SIZE, source.FOOT)
    for kind, clips in kinds.items():
        for clip, (poses, ticks, loop) in clips.items():
            sheet.clip(f"{kind}_{clip}", source.frames(kind, poses), ticks, loop)
    return sheet


def _fish(kind):
    side, ticks = fish.KINDS[kind][1:3]
    sheet = Sheet(f"fish_{kind}", (side, side), (side // 2, side // 2), loose=True)
    for turn in range(fish.TURNS):
        poses = [lambda t=turn, b=beat: fish.draw(kind, t, b) for beat in range(fish.BEATS)]
        sheet.clip(f"swim_{turn}", poses, ticks)
    return sheet


def items():
    return [
        _animals("birds", birds, {kind: birds.CLIPS for kind in birds.PLUMAGES}),
        _animals("critters", wildlife, wildlife.KINDS),
        *(Still(f"den_{theme}", lambda t=theme: wildlife.den(t)) for theme in wildlife.DEN_WALLS),
        Still("den_burrow", wildlife.burrow),
        *(_fish(kind) for kind in fish.KINDS),
    ]
