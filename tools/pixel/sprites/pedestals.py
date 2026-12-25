"""Os pedestais do meio das salas (world/pedestal.gd), dois por tema, e um só nas ruínas, que
só têm lugar para um. A base se desenha com o chão. Na folha, a estátua é só o que ela muda na base, com a
sombra que joga no tampo: quase transparente, ela deixa ver o pedestal inteiro."""

import functools

from ..models import pedestals as models
from ..sdf import Model, render
from ..sheet import Sheet
from . import behind

# O bloco tem 96 pixels de lado, com uma folga de 3 em volta, e a estátua passa até 48 por
# cima. O pé fica no meio do degrau de baixo.
SIZE, FOOT = (102, 150), (51, 102)
SETS = {
    "ice": (("ice", "frozen_hound"), ("ice", "snowed_husky")),
    "moss": (("moss", "temple_cat"),),
    "kennel": (("kennel", "kennel_guard"), ("kennel", "kennel_mastiff")),
    "sky": (("sky", "leaping_hound"), ("sky", "howling_hound")),
    "mine": (("boulders", "outcrop"), ("footings", "prop")),
    "keep": (("keep", "crowned_bust"), ("keep", "iron_panther")),
}


@functools.cache
def base(name):
    """O pedestal vazio."""
    m = Model()
    getattr(models, name)(m)
    return render(m, SIZE, FOOT)


def statue(under, name):
    """O que muda no pedestal com a estátua em cima."""
    m = Model()
    getattr(models, under)(m)
    with m.push(models.PERCH.get(under, (0, 0, 0))):
        getattr(models, name)(m)
    full = render(m, SIZE, FOOT)
    full[(full == base(under)).all(axis=-1)] = 0
    return full


def items():
    for theme, kinds in SETS.items():
        sheet = Sheet(f"pedestal_{theme}", SIZE, FOOT, loose=True)
        sheet.clip("base", [functools.partial(base, under) for under, _ in kinds], 1)
        sheet.clip("statue", [functools.partial(statue, *one) for one in kinds], 1)
        yield from behind(theme, sheet)
