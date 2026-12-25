"""Bloqueios que se desfazem. As paredes que uma explosão abre têm, por tema, a
rachada, o que sobra dela, os pedaços que voam e a poeira. Os pedaços e a poeira
do piso, que os chefes arrancam e as portas levantam, também são de cada tema. As
tábuas, o ferro e o gelo derretido servem a todos."""

from functools import partial

from .. import breach, themes, water
from ..sheet import Sheet

# Tamanhos em casas, e se a passagem corre de leste a oeste.
SIZES = [(1, 1, False), (2, 1, False), (1, 1, True), (1, 2, True)]
TURNS = 8
PUFFS = 9
LOW_PUFFS = 8
STEP_PUFFS = 6
HEAP_PUFFS = 10
# Quadros do respingo.
SPLASHES = 5
# Tamanho dos pedaços de cada sequência, uma volta inteira para cada um.
PIECES = {"big": (9.5, 8.6, 9.0), "mid": (6.4, 5.4, 5.8), "small": (3.6, 3.0, 3.3, 2.6)}
# A poeira tem a cor da parede. A das ruínas sai da pedra embaixo do musgo, no tom do piso: verde,
# ela parecia um arbusto nascendo na passagem.
DUST = {"moss": "moss_slab"}


def _name(w, h, sideways):
    """Como o jogo pede o tamanho: side_ na passagem lateral."""
    return f"{'side_' if sideways else ''}{w}x{h}"


def _pieces(sheet, shapes, ramp, scale=1.0, seed=1, clips=tuple(PIECES)):
    """Pedaços que giram: em cada sequência, os formatos um depois do outro.
    shapes se repete para dar conta de todos."""
    for clip in clips:
        sizes = PIECES[clip]
        draws = []
        for i, size in enumerate(sizes):
            shape = shapes[i % len(shapes)]
            draws += [partial(breach.piece, shape, ramp, size * scale, seed + i, turn / TURNS) for turn in range(TURNS)]
        sheet.clip(clip, draws, ticks=1)
    return sheet


def _dust(sheet, ramp, name="dust"):
    for i in range(2):
        draws = [partial(breach.dust, ramp, 5 + i * 8, step / (PUFFS - 1)) for step in range(PUFFS)]
        sheet.clip(f"{name}_{i}", draws, ticks=5, loop=False)
    return sheet


def _broken(sheet, face, ramp, dust=None, **options):
    """Os pedaços e a poeira do que é feito disto, na rampa da parede ou do piso. dust é a rampa
    da poeira que não tem a cor dos pedaços."""
    shapes = {"bricks": ("bricks", "rock"), "rock": ("rock",), "planks": ("planks",)}[face]
    return _dust(_pieces(sheet, shapes, ramp, 1.25 if face == "planks" else 1.0, **options), dust or ramp)


def _theme(name):
    sheet = Sheet(f"breach_{name}", breach.CELL, breach.FOOT, loose=True)
    for size in SIZES:
        sheet.clip(_name(*size), [partial(breach.cracked, name, *size)])
        sheet.clip("rest_" + _name(*size), [partial(breach.rest, name, *size)])
    return _broken(sheet, breach.matter(name), themes.THEMES[name]["w"], DUST.get(name))


# O piso de quem raspa a pata antes de investir, que é a Sentinela, e para onde a poeira voa em
# cada lado do desenho dela: para trás do corpo, que de frente e de costas está um pouco virado.
SCRAPED = ("castle",)
AWAY = {"down": (-0.6, -0.42), "up": (0.2, 0.32), "side": (-1.0, 0.0)}


def _rubble(name):
    face, ramp = themes.THEMES[name]["face"], themes.THEMES[name]["f"]
    sheet = Sheet(f"rubble_{name}", breach.CELL, breach.FOOT, loose=True)
    _broken(sheet, face, ramp, seed=11, clips=("mid", "small"))
    draws = [partial(breach.low_dust, ramp, step / (LOW_PUFFS - 1)) for step in range(LOW_PUFFS)]
    sheet.clip("low", draws, ticks=3, loop=False)
    # A dos portões, de cada tipo: o do chefe é mais pesado.
    for kind, size, ticks in (("boss", 1.0, 4), ("locked", 0.66, 3)):
        draws = [partial(breach.heap, ramp, step / (HEAP_PUFFS - 1), size) for step in range(HEAP_PUFFS)]
        sheet.clip(f"heap_{kind}", draws, ticks=ticks, loop=False)
    for side, way in AWAY.items() if name in SCRAPED else ():
        draws = [partial(breach.scraped, ramp, step / (LOW_PUFFS - 1), way) for step in range(LOW_PUFFS)]
        sheet.clip(f"scrape_{side}", draws, ticks=3, loop=False)
    return sheet


def _step_dust():
    """A poeira das patas, uma sequência para cada piso e uma para a terra do mundo."""
    sheet = Sheet("step_dust", breach.STEP, breach.STEP_FOOT, loose=True)
    floors = {name: theme["f"] for name, theme in themes.THEMES.items()} | {"dirt": "dirt"}
    for name, ramp in floors.items():
        draws = [partial(breach.step_dust, ramp, step / (STEP_PUFFS - 1)) for step in range(STEP_PUFFS)]
        sheet.clip(name, draws, ticks=3, loop=False)
    return sheet


def _cover(name, draw, shapes, ramp, scale, seed):
    """O que vai pregado por cima da parede rachada, e os pedaços dele."""
    sheet = Sheet(name, breach.CELL, breach.FOOT, loose=True)
    for size in SIZES:
        sheet.clip(_name(*size), [partial(draw, *size)])
    return _pieces(sheet, shapes, ramp, scale, seed)


def _melt():
    """Gelo derretido: as gotas, o respingo e o vapor. A poça é um shader (obstacles/puddle.gdshader)."""
    sheet = Sheet("melt", breach.CELL, breach.FOOT, loose=True)
    sheet.clip("drop", [lambda size=size: breach.centered(water.drop(size)) for size in (3.0, 2.2, 1.6)])
    sheet.clip("splash", [lambda t=i / (SPLASHES - 1): breach.centered(water.splash(t)) for i in range(SPLASHES)], ticks=3, loop=False)
    return _dust(sheet, "ice", "steam")


def items():
    broken = [make(name) for make in (_theme, _rubble) for name in themes.THEMES]
    boards = _cover("boards", breach.boards, ("board", "planks"), "wood", 1.3, 21)
    plates = _cover("iron_plates", breach.plates, ("plate",), "iron", 1.15, 31)
    return [*broken, boards, plates, _melt(), _step_dust()]
