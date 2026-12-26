"""As duas imagens que o sistema mostra, no lugar do jogo. O ícone do programa
é o Giorgino da tela de título diante da lua, na moldura dourada da interface.
A abertura, que fica na tela enquanto o jogo carrega, é a pata da relíquia no
escuro. As duas saem dos desenhos já prontos de art/source, então rode depois de
mudar o título ou a relíquia.

    python3 -m tools.pixel.app_icon
"""

import numpy as np
from PIL import Image, ImageColor

from . import title
from .palette import INK, RAMPS
from .sheet import SOURCE, snapped

SIZE, FINAL = 384, 256
RADIUS = 72
# Canto do recorte do céu, com a lua no meio, e do primeiro quadro do herói.
SKY_AT, HERO_AT = (288, 92), (24, 0)
HERO_CELL = (330, 384)
# Contorno, luz, ouro e sombra da moldura, de fora para dentro.
EDGE = [(0, INK), (6, RAMPS["gold"][5]), (10, RAMPS["gold"][3]), (18, RAMPS["gold"][1]), (22, INK)]
EDGE_END = 27
# O quadro do jogo, para a pata ter na abertura o mesmo grão que tem nele.
FRAME, PAW = (960, 540), (84, 78)


def _inside(inset):
    """Máscara do quadrado de cantos redondos, recuado inset pixels."""
    y, x = np.abs(np.mgrid[0:SIZE, 0:SIZE] + 0.5 - SIZE / 2)
    reach = RADIUS - inset
    straight = SIZE / 2 - RADIUS
    return np.hypot(np.maximum(x - straight, 0), np.maximum(y - straight, 0)) <= reach


def icon():
    left, top = SKY_AT
    image = Image.fromarray(snapped(title.back())).crop((left, top, left + SIZE, top + SIZE))
    hero = Image.open(SOURCE / "title_hero.png").convert("RGBA").crop((0, 0, *HERO_CELL))
    image.alpha_composite(hero, HERO_AT)
    pixels = np.asarray(image).copy()
    pixels[~_inside(0)] = 0
    ends = [start for start, _ in EDGE[1:]] + [EDGE_END]
    for (start, color), end in zip(EDGE, ends):
        pixels[_inside(start) & ~_inside(end)] = (*ImageColor.getrgb(color), 255)
    return Image.fromarray(pixels).resize((FINAL, FINAL), Image.LANCZOS)


def boot():
    image = Image.new("RGBA", FRAME, INK)
    paw = Image.open(SOURCE / "relic.png").convert("RGBA").crop((0, 0, *PAW))
    image.alpha_composite(paw, tuple((full - side) // 2 for full, side in zip(FRAME, PAW)))
    return image.convert("RGB")


if __name__ == "__main__":
    icon().save(SOURCE.parents[1] / "icon.png")
    boot().save(SOURCE.parents[1] / "boot.png")
