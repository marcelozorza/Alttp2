"""As colunas soltas no meio das salas (world/pillar.gd), uma por tema, e a
sombra que elas jogam no chão."""

import numpy as np

from .. import palette, sdf
from ..models import pillars
from ..sheet import Still
from ..themes import THEMES

# A base enche a casa. O pé do modelo é o meio dela.
SIZE, FOOT = (48, 93), (24, 78)
# As duas casas de um par que é uma peça só, com os desenhos que se revezam.
PAIR_SIZE, PAIR_FOOT = (96, 93), (48, 78)
PAIRS = ("mine_pair", "mine_pair_cracked")
# O canto da casa dentro do desenho da sombra, e a base da coluna nela.
CORNER, SHADE = (6, 3), (81, 60)
LEFT, RIGHT, TOP, BOTTOM = 3, 45, 15, 43


def shadow(color=palette.INK, force=150):
    """Sombra comprida para a direita, de onde a luz foge, e só um fio dos
    outros lados. Os degraus são os das sombras das paredes. Na neve, ela é azul."""
    y, x = np.mgrid[0 : SHADE[1], 0 : SHADE[0]].astype(float)
    x, y = x - CORNER[0], y - CORNER[1]
    across = np.maximum(np.maximum(0, x - RIGHT) / 26, np.maximum(0, LEFT - x) / 6)
    # A ponta sobe um pouco, porque a luz também vem da frente.
    y = y + np.maximum(0, x - RIGHT) * 0.25
    down = np.maximum(np.maximum(0, TOP - y) / 9, np.maximum(0, y - BOTTOM) / 9)
    level = np.clip(1 - np.hypot(across, down), 0, 1) ** 1.2 * 0.9
    image = np.zeros((*level.shape, 4), np.uint8)
    image[..., :3] = palette.rgb(color)
    image[..., 3] = np.round(level * 6) / 6 * force
    return image


def items():
    draw = lambda name: lambda: sdf.render(getattr(pillars, name)(), SIZE, FOOT)
    snow = lambda: shadow(palette.RAMPS["ice_floor"][1], 210)
    shades = [Still("pillar_shadow", shadow), Still("pillar_shadow_snow", snow)]
    pair = lambda name: lambda: sdf.render(getattr(pillars, name)(), PAIR_SIZE, PAIR_FOOT)
    return shades + [Still(f"pillar_{name}", draw(name)) for name in THEMES] + [Still(f"pillar_{name}", pair(name)) for name in PAIRS]
