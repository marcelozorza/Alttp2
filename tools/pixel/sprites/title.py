"""Tela de título, tela de fim de dungeon e tela de vitória."""

from functools import partial

from .. import sdf, title
from ..models import portrait
from ..sheet import Sheet, Still

CELL, FOOT = (330, 384), (165, 216)


def _hero(**pose):
    return sdf.render(portrait.bust(**pose), CELL, FOOT, yaw=-8, pitch=0.10, inner=9.0)


def _bust():
    """O Giorgino grande do título, que respira, pisca e mexe a orelha."""
    sheet = Sheet("title_hero", CELL, FOOT, loose=True)
    sheet.clip("idle", [partial(_hero, breath=b) for b in (0.0, 0.5, 1.0, 0.5)], 26)
    sheet.clip("blink", [partial(_hero, look="shut")], 7)
    return sheet.clip("ear", [partial(_hero, ear=e) for e in (0.5, 1.0, 0.3, 0.8)], 5)


def _smile(name, crown):
    """O mesmo, rindo de olhos fechados."""
    poses = [partial(_hero, look="happy", breath=b, ear=b * 0.4, crown=crown) for b in (0.0, 0.5, 1.0, 0.5)]
    return Sheet(name, CELL, FOOT, loose=True).clip("idle", poses, 14)


def items():
    return [
        _bust(),
        Still("title_back", title.back),
        Still("title_front", title.front),
        Still("logo", title.logo),
        _smile("happy_hero", False),
        _smile("victory_hero", True),
        Still("victory_back", partial(title.back, title.DAWN)),
        Still("victory_front", partial(title.front, title.DAWN)),
    ]
