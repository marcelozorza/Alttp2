"""Atlas das casas de cada tema."""

from .. import themes
from ..sheet import Still


def items():
    return [Still(f"tiles_{name}", lambda name=name: themes.atlas(name)) for name in themes.THEMES]
