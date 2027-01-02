"""O chão que machuca, um desenho por tamanho de trecho que aparece nos mapas (tools/pixel/hurt_floor.py).
Mudou um trecho de tamanho num mapa, rodar de novo: python3 -m tools.pixel.build hurt_"""

from functools import partial

from .. import hurt_floor
from ..sheet import Still


def items():
    return [Still(hurt_floor.name_of(*patch), partial(hurt_floor.draw, *patch)) for patch in hurt_floor.patches()]
