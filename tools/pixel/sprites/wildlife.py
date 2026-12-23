"""Os bichos que não lutam: os passarinhos, os das dungeons, a toca deles e os peixes
embaixo do gelo."""

from .. import birds, wildlife
from ..sheet import Sheet, Still


def _animals(name, source, kinds):
    """Uma folha com as sequências de cada tipo de bicho: kinds dá as de cada um."""
    sheet = Sheet(name, source.SIZE, source.FOOT)
    for kind, clips in kinds.items():
        for clip, (poses, ticks, loop) in clips.items():
            sheet.clip(f"{kind}_{clip}", source.frames(kind, poses), ticks, loop)
    return sheet


def _fish(kind):
    width, height = wildlife.FISH_SIZE[kind]
    sheet = Sheet(f"fish_{kind}", (width, height), (width // 2, height // 2), loose=True)
    for turn in range(wildlife.TURNS):
        poses = [lambda t=turn, b=beat: wildlife.fish(kind, t, b) for beat in range(wildlife.BEATS)]
        sheet.clip(f"swim_{turn}", poses, wildlife.BEAT_TICKS[kind])
    return sheet


def items():
    return [
        _animals("birds", birds, {kind: birds.CLIPS for kind in birds.PLUMAGES}),
        _animals("critters", wildlife, wildlife.KINDS),
        *(Still(f"den_{theme}", lambda t=theme: wildlife.den(t)) for theme in wildlife.DEN_WALLS),
        *(_fish(kind) for kind in wildlife.FISH),
    ]
