"""Itens no mundo e os efeitos deles: bomba, bumerangue, bola de fogo,
lança-chamas, sopro, fogo no chão e faíscas."""

import math

import numpy as np

from .. import fire, fx, palette
from ..models import items as m
from ..sdf import render
from ..sheet import Sheet, Still


def _model(size, foot, model, **options):
    return lambda: render(model(), size, foot, **options)


def _loop(name, size, foot, clip, draw, count, ticks, loop=True):
    steps = count if loop else count - 1
    return Sheet(name, size, foot, loose=True).clip(clip, [lambda i=i: draw(i / steps) for i in range(count)], ticks, loop)


def _bomb():
    size, foot = (39, 42), (18, 36)
    sheet = Sheet("bomb", size, foot)
    for clip, shell, swell in (("tick", m.IRON, 0), ("strong", m.RED, 0), ("hot", m.HOT, 0.10)):
        sheet.clip(clip, [_model(size, foot, lambda i=i, shell=shell, swell=swell: m.bomb(i / 4, shell, True, swell)) for i in range(4)], 3)
    return sheet


def _boomerang():
    size, foot = (48, 54), (24, 30)
    sheet = Sheet("boomerang", size, foot, loose=True)

    def burning(i):
        body = render(m.boomerang(i / 8, m.BURNT), size, foot, pitch=0.0)
        flame = fx.blank(*size)
        flame[:42, 6:42] = fx.flame(36, 42, i / 8, seed=0.7)
        return fx.over(flame, body)

    sheet.clip("spin", [_model(size, foot, lambda i=i: m.boomerang(i / 8), pitch=0.0) for i in range(8)], 2)
    return sheet.clip("burn", [lambda i=i: burning(i) for i in range(8)], 2)


def _aimed(image, side):
    """Vira para o lado do voo um desenho que voa para baixo."""
    return {"down": image, "up": image[::-1], "side": np.rot90(image, 1)}[side]


def _fireball(name, size, radius, white):
    sheet = Sheet(name, (size, size), loose=True)
    for side, turns in (("down", 3), ("up", 1), ("side", 0)):
        sheet.clip(f"fly_{side}", [lambda i=i, turns=turns: np.rot90(fire.comet(i / 8, size, radius, white), turns) for i in range(8)], 2)
    return sheet


def _fire_burst():
    """A bola de fogo que bate, a forte que bate e a que acaba no ar."""
    sheet = Sheet("fire_burst", (108, 108), loose=True)
    for clip, radius in (("hit", 22), ("hit_strong", 30), ("fizzle", 13)):
        sheet.clip(clip, [lambda i=i, radius=radius: fire.burst(i / 7 * 0.96, 108, radius) for i in range(8)], 2, loop=False)
    return sheet


def _rocket():
    size = 78
    sheet = Sheet("rocket", (size, size), loose=True)

    def draw(i, side):
        flame = fx.blank(size, size)
        flame[0:39, 24:54] = fx.flame(30, 39, i / 6, seed=0.9, base=0.80, fat=0.36)
        body = render(m.rocket(i / 6), (size, size), (39, 39), yaw={"down": 0.0, "up": 180.0, "side": 90.0}[side], pitch=0.55)
        return fx.over(_aimed(flame, side), body)

    for side in ("down", "up", "side"):
        sheet.clip(f"fly_{side}", [lambda i=i, side=side: draw(i, side) for i in range(6)], 2)
    return sheet


def _jet():
    """O lança-chamas nasce, queima e se solta do bico."""
    sheet = Sheet("flame_jet", fire.JET_SIZE, (9, 93), loose=True)
    sheet.clip("start", [lambda i=i, born=born: fire.jet(i / 8, born) for i, born in enumerate((0.26, 0.50, 0.76))], 3, loop=False)
    sheet.clip("burn", [lambda i=i: fire.jet((i + 3) % 8 / 8) for i in range(8)], 3)
    return sheet.clip("fade", [lambda i=i, gone=gone: fire.jet((i + 3) / 8, 1.0, gone) for i, gone in enumerate((0.22, 0.42, 0.58, 0.72))], 3, loop=False)


def _breeze(seed, curl=None):
    """Caminho de um risco de vento, de ponto em ponto, com a força do traço
    em cada um: uma onda larga ou, com o tamanho de um caracol, uma que se
    enrola nele e termina lá dentro."""
    turn, tall, _c, _d = fx.scatter(4, seed)[1]
    line = lambda x: 21 + (2.2 + 2.0 * tall) * math.sin((x / 120 + turn) * math.tau)
    if not curl:
        return [(x, line(x), 1.0) for x in np.arange(3, 151, 0.25)]
    wide, high = curl
    points = [(x, line(x), 1.0) for x in np.arange(3, 98, 0.25)]
    x, y, _w = points[-1]
    turns, angle = 1.45 * math.tau, 0.0
    while angle < turns:
        shrink = 1 - 0.80 * (angle / turns) ** 0.8
        points.append((x + wide * shrink * math.sin(angle), y - high + high * shrink * math.cos(angle), 0.35 + 0.65 * shrink))
        angle += 0.25 / (math.hypot(wide * math.cos(angle), high * math.sin(angle)) * shrink)
    return points


def _gust(path, t):
    """Risco de vento que corre pelo caminho: surge na ponta de trás, se
    estica, e a cauda o alcança no fim. Afina nas duas pontas, e a sombra o
    separa de um chão claro."""
    streak, shadow = fx.blank(156, 42), fx.blank(156, 42)
    last = len(path) - 1
    head = last * min(1.0, 0.12 + 1.45 * t)
    tail = last * max(0.0, (t - 0.28) / 0.72) ** 1.1
    white, pale, dark = palette.rgb("#ecfaff"), palette.rgb("#bfe0ee"), palette.rgb("#33406c")
    for i in range(int(tail), int(head)):
        u = max(0.0, i - tail) / max(1.0, head - tail)
        body = math.sin(math.pi * u**0.75) * min(1.0, (head - tail) / last * 2.4) * path[i][2]
        size = 3 if body > 0.80 else 2 if body > 0.36 else 1
        x, y = int(path[i][0] - size / 2 + 0.5), int(path[i][1] - size / 2 + 0.5)
        for image, down, color, alpha in ((shadow, 2, dark, int(90 * body)), (streak, 0, white if body > 0.36 else pale, int(80 + 165 * body))):
            spot = image[max(0, y + down) : y + down + size, max(0, x) : x + size]
            spot[spot[..., 3] < alpha] = (*color, alpha)
    return np.where(streak[..., 3:] > 0, streak, shadow)


def _winds():
    sheet = Sheet("gust", (156, 42), (3, 21), loose=True)
    for name, path in (("wave_0", _breeze(3)), ("wave_1", _breeze(8)), ("wave_2", _breeze(14)), ("curl", _breeze(5, (12, 8)))):
        sheet.clip(name, [lambda i=i, path=path: _gust(path, i / 11) for i in range(12)], 2, loop=False)
    return sheet


def _poof(t):
    """Baforada rente ao chão do salto, do pouso e da batida de orelha: abre
    para os dois lados, e cada gomo se esvazia por dentro. O último quadro
    ainda é um fio."""
    t *= 0.85
    out = 1 - (1 - t) ** 2.4
    balls, bites = [], []
    for side in (-1, 1):
        for i, (a, b, _c, d) in enumerate(fx.scatter(5, 14 + side)):
            far = (i + 0.7 * a) / 5
            x = 24 + side * (2 + 6 * far + 13 * (0.35 + 0.65 * far) * out)
            y = 28 - 2.5 * (1 - far) - (2 + 5 * b) * t
            r = (4.2 + 2.6 * d) * (1.18 - 0.42 * far) * (1 - 0.25 * t)
            gone = min(1.0, max(0.0, (t - 0.22 - 0.16 * (1 - far)) / 0.70))
            balls.append((x, y, r))
            bites.append(fx.bite(x, y, r, gone, -side * 0.75, 0.65))
    mask, light, _ = fx.cloud(48, 36, balls, 14, rough=0.05, merge=1.6, bites=bites)
    return fx.paint(mask, 0.42 + 0.66 * light, "fur")


def _wisp(t):
    size = (30, 30)
    r = 9.5 * (1 - t * 0.72)
    balls = [(15 - r * 0.4, 16, r * 0.8), (15 + r * 0.5, 15, r * 0.7), (15, 13 - r * 0.2, r * 0.6)]
    mask, light, _ = fx.cloud(*size, balls, 8, rough=0.05)
    return fx.paint(mask, 0.55 + 0.6 * light, "ice")


def _ring_dot():
    """Marcador do ritmo das orelhas: enche até a hora da batida."""
    size = (30, 30)
    x, y = fx.grid(*size)
    dx, dy = x - 15, y - 15
    r = np.hypot(dx, dy)
    turn = (np.arctan2(dx, -dy) / math.tau) % 1.0

    def dial(fill, ring, core, grow=0.0):
        out = fx.blank(*size)
        out[r < 10.5 + grow] = (*palette.rgb(palette.INK), 255)
        out[(r < 9.2 + grow) & (r > 5.4)] = (*palette.rgb("#3e4a70"), 255)
        out[(r < 9.2 + grow) & (r > 5.4) & (turn <= fill)] = (*palette.rgb(ring), 255)
        out[(r < 9.2 + grow) & (r > 8.0 + grow) & (turn <= fill) & (dy < 0)] = (*palette.rgb("#ffffff"), 255)
        out[r < 3.8] = (*palette.rgb(core), 255)
        return out

    def miss():
        out = dial(1.0, "#9e2439", "#360f28")
        cross = (np.abs(np.abs(dx) - np.abs(dy)) < 1.7) & (r < 7.5)
        out[cross] = (*palette.rgb("#ffae86"), 255)
        return out

    def ready(i):
        out = dial(1.0, "#fbd45e", "#fff4b8", 1.5 + i)
        for a in range(4):
            angle = a * math.tau / 4 + math.pi / 4
            out = fx.spark(out, 15 + math.cos(angle) * (13 + i * 0.6), 15 + math.sin(angle) * (13 + i * 0.6), 1, "#fbd45e")
        return out

    sheet = Sheet("rhythm_dot", size)
    sheet.clip("fill", [lambda i=i: dial(i / 12, "#7edabb", "#66779e") for i in range(12)], 1, False)
    sheet.clip("ready", [lambda i=i: ready(i) for i in range(2)], 3)
    sheet.clip("flash", [lambda: dial(1.0, "#ffffff", "#ffffff", 1.5)], 4)
    return sheet.clip("miss", [miss], 4)


def _spark(t, ramp, scale):
    """Estalo de um golpe: estrela de pontas finas que abre num instante e
    quebra em riscos que voam para fora."""
    size = 66
    x, y = fx.grid(size, size)
    dx, dy = (x - size / 2) / scale, (y - size / 2) / scale
    r, angle = np.hypot(dx, dy), np.arctan2(dy, dx) + 0.42
    out = fx.blank(size, size)
    if t < 0.62:
        opened, shut = 1 - (1 - min(1, t / 0.45)) ** 2, fx.ease(t, 0.30, 0.66)
        inside = 8.5 * (1 - shut) - r
        for turn, long, fat in ((0.0, 30, 3.8), (math.pi / 4, 17, 2.8)):
            a, b = np.abs(r * np.cos(angle + turn)), np.abs(r * np.sin(angle + turn))
            reach = long * (0.42 + 0.58 * opened)
            for along, aside in ((a, b), (b, a)):
                half = fat * (1 - np.clip(along / reach, 0, 1)) ** 1.2 * (1.15 - shut)
                inside = np.maximum(inside, np.where(along < reach, half - aside, -9))
        out = fx.levels(inside, ramp, (-1.5, -0.3, 0.7), (2, 4, palette.WHITE))
    u = (t - 0.36) / 0.64
    for i, (a, b, c, _d) in enumerate(fx.scatter(9, 12) if u >= 0 else ()):
        turn = (i + 0.6 * a) / 9 * math.tau
        along, aside = dx * math.cos(turn) + dy * math.sin(turn), np.abs(dy * math.cos(turn) - dx * math.sin(turn))
        head = 19 + (8 + 5 * b) * (1 - (1 - u) ** 2)
        tail = head - (8 + 4 * c) * (1 - u) ** 1.2 - 1.5
        thick = 0.5 + 1.3 * (1 - u) * np.clip((along - tail) / (head - tail), 0, 1)
        out[(along > tail) & (along < head) & (aside < thick) & (out[..., 3] == 0)] = (*palette.ramp(ramp)[-1 if u < 0.4 else -2], 255)
    return out


def _hit_spark():
    """O golpe que fere, dourado, e o que bate em algo duro, menor e prateado."""
    sheet = Sheet("hit_spark", (66, 66), loose=True)
    for clip, ramp, scale in (("hit", "gold", 1.0), ("clink", "steel", 0.66)):
        sheet.clip(clip, [lambda i=i, ramp=ramp, scale=scale: _spark(i / 7, ramp, scale) for i in range(8)], 2, loop=False)
    return sheet


def _patch():
    """Fogo do rastro no chão, em três tamanhos, sobre a mancha queimada."""
    size, foot = (48, 54), (24, 42)
    sheet = Sheet("fire_patch", size, foot, loose=True)

    def draw(scale, i):
        t = i / 6
        burn = fx.disc(*size, 19 * scale, "#17151f", (24, 42), 0.46, 150)
        burn = fx.over(burn, fx.disc(*size, 14 * scale, "#a92c22", (24, 42), 0.46, 190))
        out = burn
        for x, y, w, h, seed in ((13, 41, 18, 26, 1.0), (34, 42, 18, 24, 2.6), (24, 46, 26, 40, 0.2)):
            w, h = max(8, int(w * scale)), max(9, int(h * scale))
            flame = fx.flame(w, h, (t + seed * 0.3) % 1, seed=seed, sparks=1)
            top, left = int(y - h * 0.88), int(24 + (x - 24) * scale - w / 2)
            layer = fx.blank(*size)
            layer[max(0, top) : top + h, left : left + w] = flame[max(0, -top) :]
            out = fx.over(out, layer)
        return out

    for clip, scale in (("big", 1.0), ("mid", 0.76), ("small", 0.52)):
        sheet.clip(clip, [lambda i=i, scale=scale: draw(scale, i) for i in range(6)], 4)
    return sheet


def _fire_wall(t):
    """Uma casa da parede de fogo. Sobra dos lados para emendar na vizinha."""
    size = (72, 84)
    out = fx.disc(*size, 27, "#a92c22", (36, 72), 0.34, 200)
    for x, y, w, h, seed in ((14, 74, 30, 58, 0.5), (58, 74, 30, 56, 2.2), (36, 74, 38, 74, 1.4), (24, 80, 26, 40, 3.1), (49, 80, 26, 42, 4.0)):
        flame = fx.flame(w, h, (t + seed * 0.21) % 1, seed=seed, sparks=1)
        top, left = int(y - h * 0.86), int(x - w / 2)
        layer = fx.blank(*size)
        a, b = max(0, left), min(size[0], left + w)
        low = min(size[1], top + h)
        layer[max(0, top) : low, a:b] = flame[max(0, -top) : low - top, a - left : b - left]
        out = fx.over(out, layer)
    return out


def items():
    return [
        _bomb(),
        _boomerang(),
        _fireball("fireball", 78, 10, False),
        _fireball("fireball_strong", 108, 15, True),
        _fire_burst(),
        _rocket(),
        _jet(),
        _patch(),
        _ring_dot(),
        _loop("fire_wall", (72, 84), (36, 72), "burn", _fire_wall, 8, 4),
        _winds(),
        _loop("poof", (48, 36), (24, 27), "puff", _poof, 6, 3, False),
        _loop("wisp", (30, 30), (15, 15), "fade", _wisp, 6, 4, False),
        _hit_spark(),
        Sheet("bone", (42, 42), (21, 33)).clip("bob", [_model((42, 42), (21, 33), lambda i=i: m.bone(i / 8)) for i in range(8)], 5),
        Sheet("relic", (60, 60), (30, 51)).clip("turn", [_model((60, 60), (30, 51), lambda i=i: m.paw(i / 16)) for i in range(16)], 5),
        Still("leash_tip", _model((30, 30), (15, 15), m.collar_tip)),
    ]
