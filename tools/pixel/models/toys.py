"""Os brinquedos do chão da casa do Giorgino (pedido de Marcelo em 2027-01-01): em vez de bola e
bicho de pano quaisquer, miniaturas de três chefes que ele já venceu, o caranguejo, a pantera e o
gorila. Só enfeite, um segredo para quem reparar.

Cada um é o modelo do próprio chefe, encolhido: o corpo de cada chefe nasce de common.figure, e
aqui ela nasce menor enquanto o modelo se monta."""

from contextlib import contextmanager

from . import common, gorilla_acts
from . import crab as crabs
from . import gorilla as gorillas
from . import panther as panthers

# Quanto do chefe fica no brinquedo.
SHRINK = 0.32


@contextmanager
def _shrunk(module):
    """Enquanto dura, o figure do módulo monta os corpos SHRINK vezes menores."""
    whole = module.figure
    module.figure = lambda scale=1.0: common.figure(scale * SHRINK)
    try:
        yield
    finally:
        module.figure = whole


def crab():
    """O caranguejo, de pinças levantadas."""
    with _shrunk(crabs):
        return crabs.crab("walk", 0.0)


def panther():
    """A pantera, de pelo liso, no meio de um passo."""
    with _shrunk(panthers):
        return panthers.panther("walk", 0.0, calm=1.0)


def gorilla():
    """O gorila, parado, de punhos no chão."""
    with _shrunk(gorillas):
        return gorilla_acts.act("idle", 0)
