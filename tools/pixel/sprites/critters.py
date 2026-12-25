"""Folhas dos inimigos comuns."""

from ..models import critters as c
from ..models.wolf import wolf
from ..sheet import Sheet

# Sequência: quadros, ticks de cada um.
MELEE = {"idle": (8, 7), "walk": (10, 3), "windup": (8, 2), "lunge": (4, 2), "recover": (8, 4), "hit": (1, 6)}
THROWER = {"throw_windup": (4, 4), "throw": (1, 6)}
CALM = {k: MELEE[k] for k in ("idle", "walk", "hit")}
# As passagens: de que pose se vem para cada sequência e para qual se vai no fim dela,
# quanto do caminho cada quadro já andou e os ticks deles. Acima de 1, passa do ponto
# e volta. REST é a pose de antes e de depois de um ataque.
REST = "rest"
ENTRIES = {
    "windup": (REST, (0.4, 0.8, 1.06), 3),
    "lunge": ("windup", (0.5,), 3),
    "recover": ("lunge", (0.35, 0.75), 4),
    "throw_windup": (REST, (0.4, 0.8, 1.06), 3),
    "throw": ("throw_windup", (0.7,), 2),
    "hit": (REST, (1.2,), 3),
}
EXITS = {
    "recover": (REST, (0.35, 0.75), 3),
    "throw_windup": ("throw", (0.35,), 2),
    "throw": (REST, (0.35, 0.75), 4),
    "hit": (REST, (0.5,), 3),
}


def _sheet(name, model, clips, side=72.0, room=(150, 150), foot=(75, 111), front=0.0, rest="walk", aside=False):
    """Quem não anda, como a planta e o atirador, vem de idle e volta para ele. aside é
    para o modelo que muda quando visto de lado."""
    sheet = Sheet(name, room, foot, drop=3, side=side, front=front, trim=True)
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, yaw, clip=clip: model(clip, t, yaw == side) if aside else model(clip, t), count, ticks)
    for passages, add in ((ENTRIES, sheet.enter), (EXITS, sheet.leave)):
        for clip, (other, shares, ticks) in passages.items():
            if clip in clips:
                add(clip, rest if other == REST else other, shares, ticks)
    return sheet


def items():
    return [
        _sheet("minion", c.cat, MELEE),
        _sheet("wolf", wolf, dict(MELEE, **THROWER), room=(222, 240), foot=(111, 180)),
        _sheet("ice_cube", c.cube, MELEE, 52.0),
        _sheet("stalactite", c.icicle, MELEE, 62.0, room=(210, 150), foot=(105, 111)),
        _sheet("snake", c.snake, MELEE, rest="idle"),
        _sheet("bat", c.bat, MELEE, 50.0, aside=True),
        _sheet("monkey", c.monkey, {"idle": MELEE["idle"], "hit": MELEE["hit"], **THROWER}, rest="idle"),
        _sheet("armadillo", c.armadillo, CALM),
        _sheet("lava_blob", c.lava, CALM, 33.0),
    ]
