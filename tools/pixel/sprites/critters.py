"""Folhas dos inimigos comuns."""

import numpy as np

from ..models import critters as c
from ..models.wolf import wolf
from ..sheet import Sheet

# Sequência: quadros, ticks de cada um.
MELEE = {"idle": (8, 7), "walk": (10, 3), "windup": (8, 2), "lunge": (4, 2), "recover": (8, 4), "hit": (1, 6)}
THROWER = {"throw_windup": (4, 4), "throw": (1, 6)}
CALM = {k: MELEE[k] for k in ("idle", "walk", "hit")}
# As passagens: de que pose se vem para cada sequência e para qual se vai no fim dela,
# quanto do caminho cada quadro já andou e os ticks deles. Acima de 1, passa do ponto
# e volta. Abaixo de 0, puxa para trás antes de ir. REST é a pose de antes e de depois de
# um ataque.
REST = "rest"
ENTRIES = {
    "windup": (REST, (0.4, 0.8, 1.06), 3),
    "lunge": ("windup", (0.5,), 3),
    "recover": ("lunge", (0.35, 0.75), 4),
    # Quem ergue algo passa depressa pela altura do rosto, para as mãos não o taparem.
    "throw_windup": (REST, (0.4, 0.92, 1.06), 3),
    "throw": ("throw_windup", (0.7,), 2),
    "hit": (REST, (1.2,), 3),
}
EXITS = {
    "recover": (REST, (0.35, 0.75), 3),
    # E puxa para trás antes de jogar, com a mão ainda no que segura.
    "throw_windup": ("throw", (-0.15,), 2),
    "throw": (REST, (0.35, 0.75), 4),
    "hit": (REST, (0.5,), 3),
}


def _brewing(share):
    """A gosma brota já no alto, entre as garras do lobo."""
    return {"brew": float(np.interp(share, (0.4, 0.92, 1.06), (0.0, 0.5, 0.78)))}


def _lifting(share):
    """O coco vem de trás das costas do macaco e passa por detrás da cabeça."""
    return {"lifted": float(np.interp(share, (0.92, 1.06), (0.0, 1.0)))}


# No bote a estalactite deita, e a cara dá meia volta no corpo. Na metade do caminho ela não
# tem lado certo: de frente sumia, e de costas e de lado aparecia na nuca, de cabeça para
# baixo. O quadro do meio fica do lado da pose em pé, com a cara no lugar. Só na volta vista
# de lado a cara ainda está em cima do corpo deitado, à vista.
FLIPPED = {
    "lunge": (0.45,),
    "recover": {"down": (0.55, 0.78), "up": (0.55, 0.78), "side": (0.35, 0.75)},
}


def _sheet(name, model, clips, side=72.0, room=(150, 150), foot=(75, 111), front=0.0, rest="walk", sided=True, entries=None, throws=None, **options):
    """Quem não anda, como a planta e o atirador, vem de idle e volta para ele. sided é para
    o modelo que muda conforme o lado de que é visto. entries troca, por sequência, as partes
    do caminho que estão em ENTRIES. throws diz, por parte do caminho, o que muda no que ele
    ergue para jogar, que assim não aparece pronto na mão."""
    sheet = Sheet(name, room, foot, drop=3, side=side, front=front, trim=True, **options)
    views = {yaw: view for view, yaw in sheet.yaws.items()}
    for clip, (count, ticks) in clips.items():
        sheet.turn(clip, lambda t, yaw, clip=clip, **more: model(clip, t, views[yaw], **more) if sided else model(clip, t), count, ticks)
    for passages, own, add in ((ENTRIES, entries or {}, sheet.enter), (EXITS, {}, sheet.leave)):
        for clip, (other, shares, ticks) in passages.items():
            if clip in clips:
                more = {"during": throws} if throws and add == sheet.enter and clip == "throw_windup" else {}
                add(clip, rest if other == REST else other, own.get(clip, shares), ticks, **more)
    return sheet


def items():
    return [
        _sheet("minion", c.cat, MELEE, sided=False),
        _sheet("wolf", wolf, dict(MELEE, **THROWER), room=(222, 240), foot=(111, 180), throws=_brewing),
        _sheet("ice_cube", c.cube, MELEE, 52.0, flat=True),
        _sheet("stalactite", c.icicle, MELEE, 62.0, room=(210, 150), foot=(105, 111), entries=FLIPPED),
        _sheet("snake", c.snake, MELEE, rest="idle"),
        # Parado ele também se segura no ar, e a asa bate quase como no voo.
        _sheet("bat", c.bat, dict(MELEE, idle=(8, 4)), 50.0),
        _sheet("monkey", c.monkey, {"idle": (16, 7), "hit": MELEE["hit"], **THROWER}, rest="idle", throws=_lifting),
        _sheet("armadillo", c.armadillo, CALM),
        _sheet("lava_blob", c.lava, CALM, 33.0, sided=False),
    ]
