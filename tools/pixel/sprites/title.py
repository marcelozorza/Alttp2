"""Tela de título, tela de fim de dungeon e tela de vitória."""

import math
from functools import partial

import numpy as np

from .. import fx, palette, sdf, title
from ..models import portrait
from ..sheet import Sheet, Still

CELL, FOOT = (330, 384), (165, 216)
# De onde se olha para ele: um pouco de lado e quase da altura dos olhos.
VIEW = (-8, 0.10)
WHISKER = (palette.RAMPS["fur"][5], palette.RAMPS["fur"][5], palette.RAMPS["fur"][5], palette.RAMPS["fur"][3])
# Ticks de uma respiração no título. ui/title_art.gd pisca e mexe a orelha em
# múltiplos dela, para os três desenhos se emendarem.
BREATH, SLOW, QUICK = 108, 9, 3
# A orelha balança e para, um quadro a cada QUICK ticks.
FLICK = (0.5, 1.0, 0.4, -0.25, 0.15, 0.6, 0.25, -0.1, 0.05)
# A luz atrás dele em cada tela, no quadro: o meio, o raio, em quantos pixels ela se
# apaga e a cor.
MOON = (165, 166, 172, 40, "#ffdf9b")
SUN = (165, 180, 150, 60, "#fff4b8")
RAYS = (165, 120, 60, 170, "#fbd45e")


def _wave(t):
    """De 0 a 1 e de volta, devagar nas pontas."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * t)


def _hero(light, lift, sway, **pose):
    image = sdf.render(portrait.bust(lift=lift, sway=sway, **pose), CELL, FOOT, *VIEW, inner=9.0)
    x, y, radius, fade, color = light
    down, across = np.mgrid[0 : CELL[1], 0 : CELL[0]]
    behind = np.clip(1 - (np.hypot(across - x, down - y) - radius) / fade, 0, 1)
    image = fx.backlight(image, behind, color, reach=6)
    for line in portrait.whiskers(lift, sway):
        fx.thread(image, *sdf.project(line, FOOT, *VIEW), WHISKER)
    return image


def _calm(tick, look="open", ear=0.0):
    """Ele parado no título, no tick da respiração: a cabeça sobe um pouco depois do
    peito, inclina de leve, e a língua vai e vem duas vezes."""
    t = tick / BREATH
    sway = 0.8 * math.sin(2 * math.pi * (t - 0.2))
    follow = 0.12 * math.sin(2 * math.pi * (t - 0.3))
    return _hero(MOON, look=look, ear=ear + follow, breath=_wave(t), lift=_wave(t - 0.08), sway=sway, pant=_wave(2 * t))


def _bust():
    """O Giorgino grande do título, que respira, pisca e mexe a orelha."""
    sheet = Sheet("title_hero", CELL, FOOT, loose=True)
    sheet.clip("idle", [partial(_calm, tick) for tick in range(0, BREATH, SLOW)], SLOW)
    sheet.clip("blink", [partial(_calm, QUICK * i, look) for i, look in enumerate(("half", "shut", "half"))], QUICK)
    return sheet.clip("ear", [partial(_calm, QUICK * i, ear=e) for i, e in enumerate(FLICK)], QUICK)


def _laugh(light, crown, t):
    sway = 1.6 * math.sin(2 * math.pi * t)
    return _hero(light, look="happy", ear=0.4 * _wave(t - 0.12), breath=_wave(t), lift=2.2 * _wave(t - 0.06), sway=sway, pant=_wave(2 * t), crown=crown)


def _smile(name, light, crown):
    """O mesmo, rindo de olhos fechados."""
    return Sheet(name, CELL, FOOT, loose=True).run("idle", partial(_laugh, light, crown), 8, 7)


def _grove(name, scene, places):
    """As árvores de uma tela, cada uma com um lado aceso pela luz de trás."""
    sheet = Sheet(name, title.TREE, title.TREE_FOOT)
    for kind, _x, _down in places:
        sheet.clip(kind, [partial(title.tree, scene, kind)], loop=False)
    return sheet


def items():
    return [
        _bust(),
        _smile("happy_hero", RAYS, False),
        _smile("victory_hero", SUN, True),
        _grove("title_trees", title.NIGHT, title.NIGHT_GROVE),
        _grove("victory_trees", title.DAWN, title.DAWN_GROVE),
        Still("logo", title.logo),
        Still("title_clouds", title.clouds),
        *[Still(f"title_{part}", partial(draw, title.NIGHT)) for part, draw in title.LAYERS.items()],
        *[Still(f"victory_{part}", partial(draw, title.DAWN)) for part, draw in title.LAYERS.items()],
    ]
