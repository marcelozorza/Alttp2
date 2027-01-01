"""Os brinquedos do chão da casa do Giorgino (pedido de Marcelo em 2027-01-01): em vez de bola e
bicho de pano quaisquer, brinquedos de três chefes que ele já venceu. Só enfeite, um segredo para
quem reparar.

Cada um é o modelo do próprio chefe, encolhido, com o que faz dele um brinquedo e não um bicho
solto na sala: o caranguejo de dar corda, com a chave de latão nas costas, a pantera de puxar,
numa tábua de rodinhas com o cordão e a conta, e o gorila dos pratos, sentado, com um prato de
latão em cada mão. O corpo de cada chefe nasce de common.figure, e aqui ela nasce menor enquanto o
modelo se monta."""

from contextlib import contextmanager

import numpy as np

from ..sdf import Material
from . import common, gorilla_acts
from . import crab as crabs
from . import gorilla as gorillas
from . import panther as panthers
from .common import aim
from .props import GOLD, RED, grain

# Quanto de cada chefe fica no brinquedo. A pantera é o maior dos três, e encolhe mais.
CRAB, PANTHER, GORILLA = 0.36, 0.32, 0.42
# A altura da tábua de rodinhas da pantera, em unidades do chefe.
BOARD = 22.0
BOARD_WOOD = grain("wood", -0.05, axis=2)
CORD = Material("bone", shift=-0.1)


@contextmanager
def _shrunk(module, shrink, lift=0.0):
    """Enquanto dura, o figure do módulo monta os corpos shrink vezes menores, lift acima do chão."""
    whole = module.figure

    def small(scale=1.0):
        m = common.figure(scale * shrink)
        if lift:
            m.push((0, lift, 0))
        return m

    module.figure = small
    try:
        yield
    finally:
        module.figure = whole


def _own(m, scale):
    """Volta à raiz do modelo e entra no tamanho do chefe encolhido, para o que o brinquedo tem a
    mais se medir como o corpo dele."""
    while len(m._stack) > 1:
        m.pop()
    m.push(scale=scale)


def _key(m, at, way):
    """A chave de dar corda: a haste sai de at para way e termina na borboleta, virada para a
    câmera."""
    at, way = np.array(at, float), np.array(way, float) / np.linalg.norm(way)
    tip = at + way * 20.0
    m.cylinder(at + way * 2.0, 5.0, 1.6, GOLD)
    m.limb(at - way * 4.0, tip, 3.4, 3.4, GOLD)
    with m.push(tip + way * 8.0, rot=aim(way, (1, 0, 0))):
        for side in (-1, 1):
            m.ball((0, side * 11.0, 0), (3.0, 11.0, 9.0), GOLD, blend=1.5)
        m.ball((0, 0, 0), 4.0, GOLD, blend=1.5)


def crab():
    """O caranguejo de dar corda, de pinças levantadas."""
    with _shrunk(crabs, CRAB):
        m = crabs.crab("walk", 0.0)
    _own(m, CRAB * crabs.SCALE)
    _key(m, (0, 46, -10), (0, 1.0, -0.3))
    return m


def panther():
    """A pantera de puxar, no meio de um passo, em cima da tábua de rodinhas vermelhas."""
    with _shrunk(panthers, PANTHER, BOARD):
        m = panthers.panther("walk", 0.0, calm=1.0)
    _own(m, PANTHER * panthers.SCALE)
    m.box((0, BOARD - 4.0, 2), (16, 4.0, 46), BOARD_WOOD, round=1.5)
    for x in (-19, 19):
        for z in (-32, 36):
            m.cylinder((x, 11.0, z), 11.0, 3.0, RED, rot=(0, 0, 90), round=1.4)
            m.ball((x * 1.2, 11.0, z), 3.2, GOLD)
    # O cordão cai da frente da tábua e se enrola no chão, com a conta na ponta.
    m.limb((0, BOARD - 4.0, 48), (10, 2.0, 66), 1.6, 1.6, CORD)
    m.limb((10, 2.0, 66), (26, 1.8, 74), 1.6, 1.6, CORD)
    m.ball((29, 4.5, 75), 4.6, RED)
    return m


def gorilla():
    """O gorila dos pratos, sentado, de boca aberta e com os braços abertos para bater."""
    sideways = ((-1, 0, 0), (0, 0.3, 1))
    pose = gorilla_acts.SIT._replace(hands=gorilla_acts.hands((42, 46, 26), "palm", *sideways), mouth=0.6, head=(0, 68, 12), face=(-6, 0, 0))
    with _shrunk(gorillas, GORILLA):
        m = gorillas.gorilla(pose)
    _own(m, GORILLA)
    for side in (-1, 1):
        # Cada prato se abre um pouco para a câmera, senão de frente ele é só um risco.
        with m.push((side * 33.0, 58.0, 38.0), rot=aim((-side * 0.55, 0.15, 0.82), (0, 1, 0))):
            m.cylinder((0, 0, 0), 17.0, 1.2, GOLD, rot=(90, 0, 0), round=0.8)
            m.ball((0, 0, 1.5), (4.5, 4.5, 3.0), GOLD)
    return m
