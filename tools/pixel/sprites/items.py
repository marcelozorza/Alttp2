"""Itens no mundo e os efeitos deles: bomba, bumerangue, bola de fogo,
lança-chamas, sopro, fogo no chão e faíscas."""

import math

import numpy as np

from .. import fx, palette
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
    size, foot = (42, 48), (21, 27)
    sheet = Sheet("boomerang", size, foot, loose=True)

    def burning(i):
        body = render(m.boomerang(i / 8, m.BURNT), size, foot, pitch=0.0)
        fire = fx.blank(*size)
        fire[:36, 6:36] = fx.flame(30, 36, i / 8, seed=0.7)
        return fx.over(fire, body)

    sheet.clip("spin", [_model(size, foot, lambda i=i: m.boomerang(i / 8), pitch=0.0) for i in range(8)], 2)
    return sheet.clip("burn", [lambda i=i: burning(i) for i in range(8)], 2)


def _aimed(image, side):
    """Vira para o lado do voo um desenho que voa para baixo."""
    return {"down": image, "up": image[::-1], "side": np.rot90(image, 1)}[side]


def _comet(t, size, width, ramp="fire"):
    """Bola que cai com a cauda para cima, com o miolo no centro do quadro."""
    long = int(size * 0.86)
    base = 1 - width * 0.42 / long
    tail = fx.flame(width, long, t, ramp, seed=1.1, base=base, fat=0.42, sparks=3, wild=0.8)
    out = fx.blank(size, size)
    left, top = (size - width) // 2, int(size / 2 + 3 - long * base)
    out[max(0, top) : top + long, left : left + width] = tail[max(0, -top) :]
    return out


def _fireball(name, size, width, white):
    sheet = Sheet(name, (size, size), loose=True)

    def draw(i, side):
        image = _comet(i / 6, size, width)
        if white:
            image = fx.over(image, fx.disc(size, size, width * 0.17, "#ffffff", (size / 2, size / 2 + 4)))
        return _aimed(image, side)

    for side in ("down", "up", "side"):
        sheet.clip(f"fly_{side}", [lambda i=i, side=side: draw(i, side) for i in range(6)], 3)
    return sheet


def _rocket():
    size = 78
    sheet = Sheet("rocket", (size, size), loose=True)

    def draw(i, side):
        fire = fx.blank(size, size)
        fire[0:39, 24:54] = fx.flame(30, 39, i / 6, seed=0.9, base=0.80, fat=0.36)
        body = render(m.rocket(i / 6), (size, size), (39, 39), yaw={"down": 0.0, "up": 180.0, "side": 90.0}[side], pitch=0.55)
        return fx.over(_aimed(fire, side), body)

    for side in ("down", "up", "side"):
        sheet.clip(f"fly_{side}", [lambda i=i, side=side: draw(i, side) for i in range(6)], 2)
    return sheet


def _jet():
    """Labaredas do lança-chamas, pequenas e brancas perto do bico, grandes e
    vermelhas no fim do alcance."""
    size = (72, 72)
    sheet = Sheet("flame_jet", size)

    def draw(step, i):
        t = i / 4
        big = 9 + step * 5.4
        balls = [(36, 36, big)]
        for j, (a, b, c, _d) in enumerate(fx.scatter(5, 40 + step)):
            angle = (j + a) / 5 * math.tau + t * math.tau * (1 if j % 2 else -1)
            balls.append((36 + math.cos(angle) * big * 0.7, 36 + math.sin(angle) * big * 0.7, big * (0.4 + 0.3 * b)))
        mask, light, thick = fx.cloud(*size, balls, 60 + step * 7 + i, rough=0.16, worn=0.25 if step == 3 else 0.0)
        heat = 1.02 - step * 0.17 + thick * 0.34 + (light - 0.5) * 0.35
        return fx.paint(mask, np.clip(heat, 0, 1), "fire")

    for step in range(4):
        sheet.clip(f"reach_{step}", [lambda i=i, step=step: draw(step, i) for i in range(4)], 3)
    return sheet


def _gust(t):
    """Rajada: três riscos que se enrolam na ponta, correndo para a direita."""
    w, h = 72, 42
    out = fx.blank(w, h)
    x, y = fx.grid(w, h)
    fade = math.sin(math.pi * (0.15 + 0.7 * t))
    for row, start, length, curl in ((9, 4, 44, 5.0), (21, 0, 58, 6.5), (33, 8, 40, 4.5)):
        head = start + length
        wave = row + np.sin(x * 0.16 + row + t * math.tau) * 1.3
        u = (x - start) / length
        thick = 1.7 * np.clip(u, 0, 1) ** 0.6
        line = (u > 0.02 + 0.3 * t) & (u < 1) & (np.abs(y - wave) < thick)
        turn = -1 if row > 25 else 1
        cy = row + math.sin(head * 0.16 + row + t * math.tau) * 1.3 - turn * curl
        r = np.hypot(x - head, y - cy)
        angle = np.arctan2((y - cy) * turn, x - head)
        curled = (np.abs(r - curl) < 1.5) & (angle < 1.65) & (angle > -2.2)
        out[line | curled] = (*palette.rgb("#ecfaff"), int(235 * fade))
        # A cauda e o fim da voluta somem.
        out[(line & (u < 0.45)) | (curled & (angle < -0.9)), 3] = int(130 * fade)
    return out


def _poof(t):
    """Baforada pequena: salto, pouso, baque e batida de orelha."""
    size = (48, 36)
    return fx.puff(size, 0.10 + 0.90 * t, 14, "fur", 6, 0.92, 0.42, 0.42, 1.10, flat=0.40, rise=0.25, center=(24, 26))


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


def _hit_spark(t):
    """Estalo do golpe: estrela branca que abre e quebra em riscos."""
    size = (60, 60)
    x, y = fx.grid(*size)
    dx, dy = x - 30, y - 30
    r, angle = np.hypot(dx, dy), np.arctan2(dy, dx)
    out = fx.blank(*size)
    if t < 0.45:
        reach = 12 + 34 * t
        star = r < reach * (0.32 + 0.68 * np.abs(np.cos(angle * 2 + 0.5)) ** 5)
        inner = r < reach * 0.66 * (0.32 + 0.68 * np.abs(np.cos(angle * 2 + 0.5)) ** 5)
        out[star] = (*palette.rgb("#fbd45e"), 255)
        out[inner] = (*palette.rgb("#ffffff"), 255)
        return out
    u = (t - 0.45) / 0.55
    for i in range(8):
        a = i / 8 * math.tau + 0.32
        along, aside = dx * math.cos(a) + dy * math.sin(a), np.abs(-dx * math.sin(a) + dy * math.cos(a))
        near, far = 14 + 9 * u, 20 + 8 * u
        out[(along > near) & (along < far) & (aside < 2.2 * (1 - u * 0.7))] = (*palette.rgb("#fff4b8" if i % 2 else "#fbd45e"), 255)
    return out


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
        _fireball("fireball", 60, 27, False),
        _fireball("fireball_strong", 78, 39, True),
        _rocket(),
        _jet(),
        _patch(),
        _ring_dot(),
        _loop("fire_wall", (72, 84), (36, 72), "burn", _fire_wall, 8, 4),
        _loop("gust", (72, 42), (36, 21), "blow", _gust, 6, 3),
        _loop("poof", (48, 36), (24, 27), "puff", _poof, 6, 3, False),
        _loop("wisp", (30, 30), (15, 15), "fade", _wisp, 6, 4, False),
        _loop("hit_spark", (60, 60), (30, 30), "hit", _hit_spark, 6, 2, False),
        Sheet("bone", (36, 33), (18, 24)).clip("bob", [_model((36, 33), (18, 24), lambda i=i: m.bone(i / 8)) for i in range(8)], 5),
        Sheet("relic", (60, 66), (30, 57)).clip("turn", [_model((60, 66), (30, 57), lambda i=i: m.paw(i / 16)) for i in range(16)], 5),
        Still("relic_small", lambda: render(_small_paw(), (30, 33), (15, 28))),
        Still("leash_tip", _model((30, 30), (15, 15), m.collar_tip)),
    ]


def _small_paw():
    from ..sdf import Model

    out = m.paw(turn=False)
    small = Model()
    small.push(scale=0.46)
    basis, origin, scale = small._stack[-1]
    small.materials = out.materials
    small.parts = [(k, b, o * scale, s * scale, mat, bl * scale, r * scale) for k, b, o, s, mat, bl, r in out.parts]
    return small
