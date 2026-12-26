"""O que os inimigos jogam e deixam no chão: gosma, coco e os avisos de área."""

import functools
import math

from .. import fx, goo, palette
from ..models.critters import coconut, coconut_burst
from ..sdf import Model, render
from ..sheet import Ramp, Sheet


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
    out = fx.paint(mask, 0.08 + 0.72 * light, goo.RAMP, palette.INK)
    return fx.over(out, fx.disc(*size, 2.0, palette.WHITE, (12.5, 11.0)))


def _goo_aim(t):
    """A marca é a borda tracejada da poça, com ela crescendo por dentro (pedido de
    Marcelo em 2026-11-08)."""
    whole, grown = (goo.edge(goo.shape(size)) > 0 for size in (1.0, max(t, 0.08)))
    return fx.pool_aim(whole, grown, t, "#f796e4", "#a92c9c")


def _goo_pool():
    """A poça inteira, do estouro até secar, em três sequências, e a mesma de cabeça para
    baixo: duas vizinhas não saem iguais, e a marca de onde ela cai serve às duas."""
    sheet = Sheet("goo_pool", (goo.SIDE, goo.SIDE), (goo.SIDE // 2, goo.SIDE // 2), loose=True)
    for shape, turned in (("a", False), ("b", True)):
        for clip, start, end, ticks in (("spread", 0, goo.OPEN, 2), ("live", goo.OPEN, goo.DRIES, 3), ("dry", goo.DRIES, goo.GONE, 4)):
            sheet.clip(f"{clip}_{shape}", [functools.partial(goo.pool, tick, turned) for tick in range(start, end, ticks)], ticks, loop=False)
    return sheet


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
        Sheet("goo_burst", goo.SPLASH_SIZE, goo.SPLASH_FOOT, loose=True).clip("burst", [functools.partial(goo.splash, k) for k in range(8)], 2, loop=False),
        _goo_pool(),
        Ramp("goo_ramp", goo.RAMP),
        Sheet("goo_aim", (144, 144), (72, 72), loose=True).run("aim", _goo_aim, 18, 3, loop=False),
        Sheet("rock_aim", (48, 48), (24, 24), loose=True).run("aim", lambda t: fx.square_aim(48, t, "#f27057", "#9e2439", corner=9), 14, 3, loop=False),
        Sheet("coconut", (30, 30), (15, 15), loose=True).run("fly", _coconut, 8, 4),
        Sheet("coconut_burst", (90, 72), (45, 48), loose=True).run("burst", _coconut_burst, 9, 3, loop=False),
    ]
