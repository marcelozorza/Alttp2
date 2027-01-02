"""A grade de lanças no alto das paredes (world/railing.gd), uma por tema."""

from .. import railings
from ..sheet import Still
from ..themes import THEMES


def items():
    draw = lambda name: lambda: railings.sheet(name)
    return [Still(f"railing_{name}", draw(name)) for name in THEMES]
