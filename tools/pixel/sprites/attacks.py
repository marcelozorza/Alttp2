"""O que os inimigos jogam e deixam no chão: gosma, coco e os avisos de área."""

import math

from .. import fx, palette
from ..models.critters import coconut, coconut_burst
from ..sdf import Model, render
from ..sheet import Sheet

GOO = "magenta"


def _goo_ball(t):
    """Bola de gosma no ar, do tamanho da que o lobo ergue."""
    size = (36, 36)
    turn = t * math.tau
    balls = [
        (18, 18, 11.6),
        (18 + math.cos(turn) * 3.6, 18 + math.sin(turn) * 3.6, 10.0),
        (18 + math.cos(turn * 2 + 2) * 6.0, 18 + math.sin(turn + 2) * 6.0, 6.4),
    ]
    mask, light, _ = fx.cloud(*size, balls, 3, rough=0.03)
    out = fx.paint(mask, 0.08 + 0.72 * light, GOO, palette.INK)
    return fx.over(out, fx.disc(*size, 2.0, palette.WHITE, (12.5, 11.0)))


def _goo_shape(grow):
    """Poça que toma as três por três casas do estouro: um miolo e oito braços, os dos
    cantos mais longos."""
    c = 72
    balls = [(c, c, 42 * grow)]
    for i, (a, b, d, _e) in enumerate(fx.scatter(8, 31)):
        angle = (i + (a - 0.5) * 0.4) / 8 * math.tau
        far, thick = (50 + 7 * b, 15 + 5 * d) if i % 2 else (43 + 7 * b, 14 + 5 * d)
        balls.append((c + math.cos(angle) * far * grow, c + math.sin(angle) * far * grow, thick * grow))
    return balls


def _goo_drops(grow):
    """Gotas soltas em volta da poça."""
    for i, (a, b, d, _e) in enumerate(fx.scatter(6, 47)):
        angle = (i + a * 0.8) / 6 * math.tau
        yield 72 + math.cos(angle) * 66 * grow, 72 + math.sin(angle) * 66 * grow, (3.4 + 3.0 * d) * grow


def _goo_puddle(grow=1.0):
    """Gosma escura e brilhante, com bolhas quando a poça já se abriu."""
    balls = _goo_shape(grow) + list(_goo_drops(grow))
    out = fx.pool(144, 144, balls, 12, GOO, depth=8, rough=0.04, low=0.14, high=0.66, shine=palette.RAMPS[GOO][4])
    if grow == 1:
        for x, y, r in ((52, 56, 5), (92, 60, 4), (76, 92, 6), (44, 84, 3.4), (100, 88, 3.4), (70, 44, 3.4)):
            bubble = fx.over(fx.disc(144, 144, r, palette.RAMPS[GOO][1], (x, y)), fx.disc(144, 144, r - 1.2, palette.RAMPS[GOO][3], (x, y)))
            out = fx.over(out, fx.over(bubble, fx.disc(144, 144, max(1.0, r * 0.32), palette.RAMPS[GOO][5], (x - r * 0.3, y - r * 0.35))))
    return out


def _goo_aim(t):
    """A marca é a borda tracejada da poça, com ela crescendo por dentro (pedido de
    Marcelo em 2026-11-08)."""
    whole, grown = (fx.pool_edge(144, 144, _goo_shape(size), 12, 0.04) > 0 for size in (1.0, max(t, 0.08)))
    return fx.pool_aim(whole, grown, t, "#f796e4", "#a92c9c")


def _goo_spread(t):
    return _goo_puddle(min(1.0, 0.42 + 0.75 * t))


def _goo_burst(t):
    """O que voa: a coroa e os pingos. A poça se abre no chão, embaixo deles."""
    size, floor = (144, 168), 96
    out = fx.blank(*size)
    items = []
    for i, (a, b, c, d) in enumerate(fx.scatter(18, 5)):
        angle = (i + a) / 18 * math.tau
        far = 66 * t * (0.45 + 0.6 * b)
        height = 46 * 4 * t * (1 - t) * (0.4 + 0.8 * d)
        r = (4.0 + 5.0 * c) * (1.05 - 0.5 * t)
        items.append((72 + math.cos(angle) * far, floor + math.sin(angle) * far * 0.9 - height, r, GOO, 0.10, 0.80))
    items.sort(key=lambda i: i[1])
    if t < 0.3:
        crown = fx.puff_balls((144, 144), 0.3 + t, 9, 9, 0.42, 0.30, flat=0.8, rise=0.4, center=(72, floor - 6))
        mask, light, _ = fx.cloud(*size, crown, 9, rough=0.06)
        out = fx.over(out, fx.paint(mask, 0.12 + 0.66 * light, GOO, palette.INK))
    return fx.over(out, fx.blobs(*size, items, palette.INK))


def _coconut(t):
    m = Model()
    coconut(m, turn=t)
    return render(m, (30, 30), (15, 15), pitch=0.0)


def _coconut_burst(t):
    """A água espirra e some antes das cascas."""
    size, foot = (90, 72), (45, 48)
    wet = max(0.0, 1 - t * 1.25)
    items = []
    for i, (a, b, c, d) in enumerate(fx.scatter(12, 17)):
        angle = (i + a * 0.7) / 12 * math.tau
        far, height = 32 * t * (0.5 + 0.6 * b), 24 * 4 * t * (1 - t) * (0.4 + 0.9 * d)
        spot = (foot[0] + math.cos(angle) * far, foot[1] + math.sin(angle) * far * 0.5 - height)
        items.append((*spot, (2.0 + 2.2 * c) * wet**0.5, "bone", 0.62, 1.0))
    return fx.over(render(coconut_burst(t), size, foot), fx.blobs(*size, items))


def items():
    return [
        Sheet("goo_ball", (36, 36), (18, 18), loose=True).run("fly", _goo_ball, 8, 4),
        Sheet("goo_burst", (144, 168), (72, 96), loose=True).run("burst", _goo_burst, 8, 2, loop=False),
        Sheet("goo_pool", (144, 144), (72, 72), loose=True).run("spread", _goo_spread, 8, 2, loop=False),
        Sheet("goo_aim", (144, 144), (72, 72), loose=True).run("aim", _goo_aim, 18, 3, loop=False),
        Sheet("rock_aim", (48, 48), (24, 24), loose=True).run("aim", lambda t: fx.square_aim(48, t, "#f27057", "#9e2439", corner=9), 14, 3, loop=False),
        Sheet("coconut", (30, 30), (15, 15), loose=True).run("fly", _coconut, 8, 4),
        Sheet("coconut_burst", (90, 72), (45, 48), loose=True).run("burst", _coconut_burst, 9, 3, loop=False),
    ]
