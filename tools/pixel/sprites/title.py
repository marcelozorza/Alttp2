"""Tela de título."""

from functools import partial

from .. import sdf, title
from ..models import portrait
from ..sheet import Sheet, Still

CELL, FOOT = (330, 384), (165, 216)


def _hero(**pose):
    return sdf.render(portrait.bust(**pose), CELL, FOOT, yaw=-8, pitch=0.10, inner=9.0)


def items():
    hero = Sheet("title_hero", CELL, FOOT, loose=True)
    hero.clip("idle", [partial(_hero, breath=b) for b in (0.0, 0.5, 1.0, 0.5)], 26)
    hero.clip("blink", [partial(_hero, blink=True)], 7)
    hero.clip("ear", [partial(_hero, ear=e) for e in (0.5, 1.0, 0.3, 0.8)], 5)
    return [
        hero,
        Still("title_back", title.back),
        Still("title_front", title.front),
        Still("logo", title.logo),
    ]
