"""O que os inimigos jogam e deixam no chão: gosma, coco, onda de choque e os
avisos de área."""

import math

from .. import fx, palette
from ..sdf import Material, Model, render
from ..sheet import Sheet, Still

GOO = "magenta"


def _goo_ball(t):
    size = (24, 24)
    turn = t * math.tau
    balls = [
        (12, 12, 7.6),
        (12 + math.cos(turn) * 2.6, 12 + math.sin(turn) * 2.6, 6.4),
        (12 + math.cos(turn * 2 + 2) * 4.2, 12 + math.sin(turn + 2) * 4.2, 3.8),
    ]
    mask, light, _ = fx.cloud(*size, balls, 3, rough=0.03)
    out = fx.paint(mask, 0.08 + 0.72 * light, GOO, palette.INK)
    for x, y in ((8, 7), (9, 7), (8, 8)):
        out[y, x] = (255, 255, 255, 255)
    return out


def _goo_shape(grow):
    """Poça de três por três casas, com braços e gotas soltas em volta."""
    c = 72
    balls = [(c, c, 36 * grow)]
    for i, (a, b, d, _e) in enumerate(fx.scatter(9, 31)):
        angle = (i + a * 0.6) / 9 * math.tau
        far = (36 + 17 * b) * grow
        balls.append((c + math.cos(angle) * far, c + math.sin(angle) * far, (10 + 7 * d) * grow))
    for i, (a, b, d, _e) in enumerate(fx.scatter(6, 47)):
        angle = (i + a * 0.8) / 6 * math.tau
        balls.append((c + math.cos(angle) * 63 * grow, c + math.sin(angle) * 63 * grow, (3.4 + 3.0 * d) * grow))
    return balls


def _goo_puddle(grow=1.0):
    """Gosma escura e brilhante, com bolhas quando a poça já se abriu."""
    out = fx.pool(144, 144, _goo_shape(grow), 12, GOO, depth=8, rough=0.04, low=0.14, high=0.66, shine=palette.RAMPS[GOO][4])
    if grow == 1:
        for x, y, r in ((52, 56, 5), (92, 60, 4), (76, 92, 6), (44, 84, 3.4), (100, 88, 3.4), (70, 44, 3.4)):
            bubble = fx.over(fx.disc(144, 144, r, palette.RAMPS[GOO][1], (x, y)), fx.disc(144, 144, r - 1.2, palette.RAMPS[GOO][3], (x, y)))
            out = fx.over(out, fx.over(bubble, fx.disc(144, 144, max(1.0, r * 0.32), palette.RAMPS[GOO][5], (x - r * 0.3, y - r * 0.35))))
    return out


def _goo_burst(t):
    out = _goo_puddle(min(1.0, 0.42 + 0.75 * t))
    if t >= 1:
        return out
    items = []
    for i, (a, b, c, d) in enumerate(fx.scatter(18, 5)):
        angle = (i + a) / 18 * math.tau
        far = 66 * t * (0.45 + 0.6 * b)
        height = 46 * 4 * t * (1 - t) * (0.4 + 0.8 * d)
        r = (4.0 + 5.0 * c) * (1.05 - 0.5 * t)
        items.append((72 + math.cos(angle) * far, 72 + math.sin(angle) * far * 0.9 - height, r, GOO, 0.10, 0.80))
    items.sort(key=lambda i: i[1])
    if t < 0.3:
        crown = fx.puff_balls((144, 144), 0.3 + t, 9, 9, 0.42, 0.30, flat=0.8, rise=0.4, center=(72, 66))
        mask, light, _ = fx.cloud(144, 144, crown, 9, rough=0.06)
        out = fx.over(out, fx.paint(mask, 0.12 + 0.66 * light, GOO, palette.INK))
    return fx.over(out, fx.blobs(144, 144, items, palette.INK))


def _coconut(t):
    m = Model()
    m.push((0, 0, 0), (0, 0, -360 * t), 1.25)
    husk = Material("brown", shift=0.04)
    m.ball((0, 0, 0), (8.0, 8.0, 8.0), husk)
    m.limb((0, 6.4, 0), (1.4, 9.4, 0), 1.6, 0.8, Material("wood", shift=0.05))
    for x, y in ((-2.6, -1.4), (2.6, -1.4), (0, 2.4)):
        m.stamp((x, y, 7.4), ["kk", "kk"], {"k": "#120d18"}, depth=9)
    m.pop()
    return render(m, (30, 30), (15, 15), pitch=0.0)


def _dust(t):
    """Tufo de poeira que ferve, com um lado sempre mais cheio."""
    turn = t * math.tau
    balls = [
        (15, 18, 7.4 + math.sin(turn) * 1.0),
        (9 + math.cos(turn), 20, 5.0 + math.cos(turn) * 0.8),
        (21 - math.cos(turn), 19.5, 5.4 - math.cos(turn) * 0.8),
        (15 + math.sin(turn) * 2, 12.6, 4.6),
    ]
    mask, light, _ = fx.cloud(30, 30, balls, 4, rough=0.06)
    return fx.paint(mask, 0.26 + 0.78 * light, "bone")


def _shards(t):
    """Lajotas arrancadas do chão, no alto do salto ou caindo."""
    m = Model()
    lift = 7 + 5 * math.sin(t * math.tau)
    stone = Material("tan", shift=0.02)
    m.box((-3, lift, 0), (5.4, 4.6, 3.2), stone, rot=(20, 30 + 90 * t, 18 + 60 * t), round=0.8)
    m.box((6, lift * 0.55, 2), (3.4, 3.0, 2.6), stone, rot=(40, 90 * t, -30), round=0.6)
    m.box((-9, lift * 0.35, 3), (2.4, 2.2, 2.0), stone, rot=(10, 60 * t, 40), round=0.5)
    return render(m, (30, 36), (15, 27))


def _haze(t):
    turn = t * math.tau
    balls = [(9 + math.cos(turn), 10, 5.0), (14, 9 + math.sin(turn), 4.0)]
    mask, light, _ = fx.cloud(21, 18, balls, 7, rough=0.06)
    return fx.paint(mask, 0.45 + 0.6 * light, "bone")


def _sheet(name, size, foot, clip, draw, count, ticks, loop=True):
    steps = count if loop else count - 1
    return Sheet(name, size, foot, loose=True).clip(clip, [lambda i=i: draw(i / steps) for i in range(count)], ticks, loop)


def items():
    return [
        _sheet("goo_ball", (24, 24), (12, 12), "fly", _goo_ball, 8, 4),
        _sheet("goo_burst", (144, 144), (72, 72), "burst", _goo_burst, 8, 2, False),
        Still("goo_puddle", _goo_puddle),
        _sheet("goo_aim", (144, 144), (72, 72), "aim", lambda t: fx.square_aim(144, t, "#f796e4", "#a92c9c", corner=18), 18, 3, False),
        _sheet("rock_aim", (48, 48), (24, 24), "aim", lambda t: fx.square_aim(48, t, "#f27057", "#9e2439", corner=9), 14, 3, False),
        _sheet("coconut", (30, 30), (15, 15), "fly", _coconut, 8, 4),
        _sheet("wave_dust", (30, 30), (15, 21), "boil", _dust, 6, 4),
        _sheet("wave_rock", (30, 36), (15, 27), "boil", _shards, 6, 4),
        _sheet("wave_haze", (21, 18), (9, 12), "boil", _haze, 4, 6),
    ]
