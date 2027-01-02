"""A luminária de cada tema, nas três vistas, e a chama dela."""

from functools import lru_cache, partial

from .. import fx, palette, sdf
from ..models import sconces as s
from ..sheet import Sheet, Still
from . import behind

WALL = dict(pitch=0.20)
# Quanto o pavio fica acima do pé do modelo, como na tocha.
WICK = 24
FLAMES = 8


def _tones(*tones):
    """As faixas de calor de toda chama com outros tons da rampa."""
    return fx.BLAZE[0], tones


# O miolo quase branco do fogo é do braseiro, que se acende. O fogo solto de uma luminária para
# no amarelo.
SOFT = _tones(1, 2, 3, 3, 4)


def _views(theme, model):
    """De frente, a que sai da parede do oeste e a que sai da do leste."""
    views = (("", 0, 24, 12), ("_west", 1, 36, 15), ("_east", -1, 36, 21))
    return behind(theme, *[Still(f"sconce_{theme}{view}", partial(_seen, model, side, (wide, 36), (foot, 33))) for view, side, wide, foot in views])


def _seen(model, side, size, foot):
    return sdf.render(model(side), size, foot, **WALL)


def _fire(theme, model, size, foot, draw, edge=False):
    """A chama, sem o pedaço que a luminária tapa: a beira da frente do copo e, na coroa, as
    pontas, com o contorno delas se edge. draw desenha a chama inteira."""

    @lru_cache(None)
    def front():
        lamp = model()
        lamp.window = lambda point: point[..., 2] > s.OUT + 1.0
        return sdf.render(lamp, size, (foot[0], foot[1] + WICK), outline=False, **WALL)[..., 3] > 0

    def frame(t):
        image = draw(*size, t)
        if edge:
            rim = sdf.move(front(), 0, 1) | sdf.move(front(), 0, -1) | sdf.move(front(), -1)
            image[rim & (image[..., 3] > 0), :3] = palette.rgb(palette.INK)
        image[front()] = 0
        return image

    return _burning(theme, size, foot, frame)


def _burning(theme, size, foot, frame):
    return Sheet(f"sconce_{theme}_flame", size, foot, loose=True).run("burn", frame, FLAMES, 5)


def _low(w, h, t):
    """A da tigela de pedra, baixa."""
    return fx.flame(w, h, t, seed=0.9, base=0.80, fat=0.31, heat=SOFT)


def _three(w, h, t):
    """Três línguas, a do meio mais alta."""
    image = fx.blank(w, h)
    for left, wide, tall, seed in ((2, 10, 17, 0.2), (w - 12, 10, 14, 2.6), (w // 2 - 8, 16, h, 1.3)):
        tongue = fx.flame(wide, tall, (t + seed) % 1.0, seed=seed, base=0.80, fat=0.38, sparks=int(tall == h), heat=SOFT)
        place = image[h - tall :, left : left + wide]
        place[:] = fx.over(place, tongue)
    return image


def _tall(w, h, t):
    """A da coroa, alta, estreita e vermelha."""
    return fx.flame(w, h, t, seed=1.7, base=0.80, fat=0.30, heat=_tones(0, 1, 2, 3, 4))


def _cold(w, h, t):
    """A azul da geleira guarda o miolo claro: sem ele, sumia na parede azul."""
    return fx.flame(w, h, t, "blue_fire", seed=1.3, base=0.80, fat=0.28, wild=0.9)


def _behind_glass(t):
    """A do lampião, miúda e quieta."""
    return fx.flame(12, 15, t, seed=0.6, fat=0.28, sparks=0, wild=0.7, heat=_tones(3, 4, 5, 5, 5))


def items():
    return [
        *_views("moss", s.cat_bowl),
        _fire("moss", s.cat_bowl, (24, 33), (12, 30), _low),
        *_views("kennel", s.enamel_cup),
        _fire("kennel", s.enamel_cup, (24, 33), (12, 30), _three),
        *_views("windmill", s.mill_lamp),
        _burning("windmill", (12, 15), (6, 12), _behind_glass),
        *_views("ice", s.tusk_cradle),
        _fire("ice", s.tusk_cradle, (24, 36), (12, 33), _cold),
        *_views("keep", s.iron_crown),
        _fire("keep", s.iron_crown, (24, 48), (12, 39), _tall, edge=True),
    ]
