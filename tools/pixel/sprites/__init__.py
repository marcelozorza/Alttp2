"""Um módulo por assunto. Cada um tem items(), a lista de Sheet e Still."""

from functools import partial

from ..backdrop import receded
from ..themes import THEMES

# Quanto do recuo leva a janela, por onde entra luz.
WINDOW = 0.5


def behind(theme, *items, share=1.0):
    """Os enfeites de um tema, que não se usam e recuam para a parede dele (tools/pixel/backdrop.py).
    share é quanto do recuo eles levam."""
    for item in items:
        item.frames = [partial(_behind, draw, THEMES[theme]["w"], share) for draw in item.frames]
        item.recedes = True
    return items


def _behind(draw, wall, share):
    return receded(draw(), wall, share)
