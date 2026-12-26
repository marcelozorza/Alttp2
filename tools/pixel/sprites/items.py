"""Itens no mundo e os efeitos deles: bomba, frisbee, bola de fogo,
lança-chamas, sopro, fogo no chão e faíscas."""

import functools
import math

import numpy as np

from .. import fire, fx, hud, palette
from ..models import items as m
from ..sdf import render
from ..sheet import Ramp, Sheet, Still


def _bomb():
    """A bomba comum e a forte, com o pavio que queima até a tampa em 90 ticks, e a brasa do
    aviso, que toma o lugar delas de três em três ticks no fim, mais inchada a cada vez."""
    sheet = Sheet("bomb", (39, 42), (18, 36))
    burn = [(i % 4 / 4, 15.8 - i // 3 * 1.55) for i in range(30)]
    for clip, shell in (("tick", m.IRON), ("strong", m.STRONG_IRON)):
        sheet.clip(clip, [functools.partial(m.bomb, t, shell, fuse=fuse) for t, fuse in burn], 3, loop=False)
    swollen = [functools.partial(m.bomb, t, m.HOT, 0.08 + (i + 1) // 2 * 0.025, fuse) for i, (t, fuse) in enumerate(burn[-10:])]
    return sheet.clip("hot", swollen, 3, loop=False)


def _whirl(t):
    """O ar que o disco puxa ao girar, na linguagem do golpe da espada: dois arcos em volta
    da beira, largos e claros na ponta, finos e escuros na cauda, que é o que aparece na
    neve."""
    size, (cx, cy) = DISC
    x, y = fx.grid(*size)
    dx, dy = x - cx, (y - cy) / FLAT
    r, turn = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
    out = fx.blank(*size)
    for tip in (0, 180):
        u = ((tip + 360 * t - turn) % 360) / 110
        rim = 23.0 - 2.4 * u
        wide = 4.4 * np.clip(u / 0.14, 0, 1) * np.clip(1 - u, 0, 1) ** 0.7
        inside = (u < 1) & (r < rim) & (r > rim - wide)
        tone = np.clip(5 - np.floor(u * 4.6 + (rim - r) / 3.0), 1, 5).astype(int)
        out[inside, :3] = np.array(palette.ramp("steel"), np.uint8)[tone[inside]]
        out[inside, 3] = 255
    return out


# O quadro e o meio do disco que gira, e quanto a inclinação o achata.
DISC = ((48, 54), (24, 30))
FLAT = 0.68


def _frisbee():
    size, foot = DISC
    sheet = Sheet("frisbee", size, foot, loose=True, pitch=0.0)
    sheet.run("spin", m.frisbee, 8, 2)
    # Os rastros ficam fora do quadro do disco, que é o que as luzes estendem na sombra dele.
    return sheet.run("spin_trail", _whirl, 8, 2)


def _aimed(image, side):
    """Vira para o lado do voo um desenho que voa para baixo."""
    return {"down": image, "up": image[::-1], "side": np.rot90(image, 1)}[side]


def _fireball(name, size, radius, white):
    """A cauda da bola nasce curta e cresce com o caminho, para não cobrir a pata de quem a
    lançou."""
    sheet = Sheet(name, (size, size), loose=True)
    tails = [min(1.0, (8 + 14 * i) / (radius * 3.3)) for i in range(3)]
    for side, turns in (("down", 3), ("up", 1), ("side", 0)):

        def draw(t, tail=1.0, turns=turns):
            return np.rot90(fire.comet(t, size, radius, white, tail), turns)

        sheet.run(f"fly_{side}", draw, 8, 2)
        sheet.born(f"fly_{side}", [functools.partial(draw, (i + 5) / 8, tail) for i, tail in enumerate(tails)], 2)
    return sheet


def _fire_burst():
    """A bola de fogo que bate, a forte que bate e a que acaba no ar."""
    sheet = Sheet("fire_burst", (108, 108), loose=True)
    for clip, radius in (("hit", 22), ("hit_strong", 30), ("fizzle", 13)):
        sheet.run(clip, lambda t, radius=radius: fire.burst(t * 0.96, 108, radius), 8, 2, loop=False)
    return sheet


def _palm_flash():
    """O clarão na palma de quem lança o fogo, como o de um feitiço: um miolo branco, de onde
    se abre um anel de fogo, que se parte em fagulhas. De lado o anel aparece de perfil."""
    size, (c, d) = (54, 54), (27, 27)

    def draw(t, wide):
        x, y = fx.grid(*size)
        dx, dy = (x - c) / wide, y - d
        angle, opened = np.arctan2(dy, dx), 1 - (1 - t) ** 2.2
        grain = fx.noise(*size, 5.0, 21)
        away = np.hypot(dx, dy) - (6.5 + 12.5 * opened + grain * 1.6)
        licks = np.maximum(0, np.sin(angle * 5 + 0.7 + t * 2.4)) * 2.6 * (1 - t)
        thick = np.where(away > 0, 2.6 + licks, 2.4) * (1 - 0.55 * t)
        ring = 1 - np.abs(away) / thick - fx.ease(t, 0.25, 0.95) * (0.75 + 1.5 * grain + 0.35 * np.sin(angle * 2 + 1.0))
        # O miolo tem quatro pontas curtas e se apaga antes do anel.
        core = 9.5 * (1 - fx.ease(t, 0.05, 0.5))
        points = np.abs(np.cos(angle * 2)) ** 5 * 5.0 * (1 - fx.ease(t, 0.0, 0.4))
        glow = (core + points - np.hypot(dx * (0.5 + 0.5 * wide), dy)) / 5
        heat = np.maximum(ring * 0.85, glow if core > 2 else -1)
        out = fx.levels(heat, "fire", (0.0, 0.16, 0.38, 0.66), (2, 3, 4, 5))
        if t < 0.4:
            out[heat > 0.95] = (*palette.rgb(palette.WHITE), 255)
        for i, (a, b, _c, _d) in enumerate(fx.scatter(8, 44) if t > 0.2 else ()):
            turn, run = (i + 0.7 * a) / 8 * math.tau, 7 + (9 + 8 * b) * opened
            left, top = int(c + math.cos(turn) * run * (0.35 + 0.65 * wide)), int(d + math.sin(turn) * run)
            side = 3 if t < 0.45 else 2 if t < 0.8 else 1
            spot = out[top : top + side, left : left + side]
            spot[spot[..., 3] == 0] = (*palette.ramp("fire")[4 if t < 0.6 else 3], 255)
        return out

    sheet = Sheet("palm_flash", size, (c, d), loose=True)
    for side, wide in (("down", 1.0), ("side", 0.5)):
        sheet.run(f"flash_{side}", lambda t, wide=wide: draw(t * 0.96, wide), 6, 2, loop=False)
    return sheet


def _rocket():
    """A bomba da bazuca, com o fogo que a empurra. Como o da bola, ele nasce curto, para não
    cobrir quem a lançou."""
    size = 78
    sheet = Sheet("rocket", (size, size), loose=True)

    def draw(t, side, long=39):
        flame = fx.blank(size, size)
        flame[39 - long : 39, 24:54] = fx.flame(30, long, t, seed=0.9, base=0.80, fat=0.36)
        body = render(m.rocket(t), (size, size), (39, 39), yaw={"down": 0.0, "up": 180.0, "side": 90.0}[side], pitch=0.55)
        return fx.over(_aimed(flame, side), body)

    for side in ("down", "up", "side"):
        sheet.run(f"fly_{side}", lambda t, side=side: draw(t, side), 6, 2)
        sheet.born(f"fly_{side}", [functools.partial(draw, (i + 3) / 6, side, long) for i, long in enumerate((15, 24, 33))], 2)
    return sheet


def _smoke_puff():
    """Os rolos de fumaça que o foguete larga e que sobram do lança-chamas: incham, sobem e se
    esvaziam por dentro, como a fumaça da explosão. São dois, porque um só, repetido, virava uma
    linha de contas."""

    def draw(t, seed):
        balls, bites = fx.lobes(t, (21, 27), 6, seed, 1.0, (4.0, 9.5), (3.4, 7.4), 11, slow=0.8, shut=0.06, flat=0.8)
        mask, light, _ = fx.cloud(42, 42, balls, seed, rough=0.08, merge=1.8, bites=bites, frayed=0.2)
        return fx.paint(mask, 0.16 + 0.66 * light**1.5, "fur")

    sheet = Sheet("smoke_puff", (42, 42), (21, 27), loose=True)
    for clip, seed in (("puff_0", 71), ("puff_1", 5)):
        sheet.run(clip, functools.partial(draw, seed=seed), 8, 3, loop=False)
    return sheet


def _jet():
    """O lança-chamas nasce, queima e se solta do bico."""
    sheet = Sheet("flame_jet", fire.JET_SIZE, (9, 93), loose=True)
    sheet.clip("start", [lambda i=i, born=born: fire.jet(i / 8, born) for i, born in enumerate((0.26, 0.50, 0.76))], 3, loop=False)
    sheet.run("burn", lambda t: fire.jet((t + 3 / 8) % 1), 8, 3)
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
    estica, e a cauda o alcança no fim. Afina nas duas pontas. A beira azul-cinza,
    dos dois lados, o separa da neve e quase não se vê no piso escuro."""
    streak, rim = fx.blank(156, 42), fx.blank(156, 42)
    last = len(path) - 1
    head = last * min(1.0, 0.12 + 1.45 * t)
    tail = last * max(0.0, (t - 0.28) / 0.72) ** 1.1
    dark, pale, white = (palette.ramp("steel")[tone] for tone in (2, 4, 5))
    for i in range(int(tail), int(head)):
        u = max(0.0, i - tail) / max(1.0, head - tail)
        body = math.sin(math.pi * u**0.75) * min(1.0, (head - tail) / last * 2.4) * path[i][2]
        size = 3 if body > 0.80 else 2 if body > 0.36 else 1
        x, y = int(path[i][0] - size / 2 + 0.5), int(path[i][1] - size / 2 + 0.5)
        for image, out, color, alpha in ((rim, 1, dark, int(230 * max(0.0, body - 0.12))), (streak, 0, white if body > 0.36 else pale, int(80 + 165 * body))):
            spot = image[max(0, y - out) : y + size + out, max(0, x - out) : x + size + out]
            spot[spot[..., 3] < alpha] = (*color, alpha)
    return np.where(streak[..., 3:] > 0, streak, rim)


def _winds():
    sheet = Sheet("gust", (156, 42), (3, 21), loose=True)
    for name, path in (("wave_0", _breeze(3)), ("wave_1", _breeze(8)), ("wave_2", _breeze(14)), ("curl", _breeze(5, (12, 8)))):
        sheet.run(name, lambda t, path=path: _gust(path, t), 12, 2, loop=False)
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


# O sopro da batida, quadro a quadro: até onde a cauda e a cabeça de cada risco já correram, e os
# fiapos soltos na frente (x, y e comprimento, a partir do meio).
DRAFT = (
    (0.0, 0.44, ()),
    (0.13, 0.84, ((-9, 11, 4), (1, 13, 3))),
    (0.50, 1.0, ((-13, 12, 2), (3, 15, 2), (19, 12, 2))),
    (0.82, 1.0, ()),
)


def _swirl(side, wide, high, start, hook):
    """O caminho de um dos riscos do sopro: vem da frente, contorna a oval e se enrola na ponta."""
    turns = 0.95 * math.pi
    path = [(side * wide * math.cos(math.radians(a)), high * math.sin(math.radians(a))) for a in np.arange(start, 8, -0.5)]
    x, y = path[-1]
    for turn in np.arange(0, turns, 0.06):
        near = 1 - 0.35 * turn / turns
        path.append((x + side * hook * (near * math.cos(turn) - 1), y - 0.9 * hook * near * math.sin(turn)))
    return path


def _draft(step):
    """O ar que a batida das orelhas empurra para baixo, em cima do céu aberto: um risco para
    cada lado, que corre e se enrola, como o vento do leque. Em arcos parados, parecia uma mira."""
    tail, head, wisps = DRAFT[step]
    lit, low = np.zeros((33, 72), bool), np.zeros((33, 72), bool)
    for path in (_swirl(1, 28, 9, 84, 5.0), _swirl(-1, 26, 8, 66, 4.4)):
        first, last = (int(share * (len(path) - 1)) for share in (tail, head))
        for i in range(first, last + 1):
            body = math.sin(math.pi * ((i - first) / (last - first)) ** 0.8)
            fat = 2 if step < 2 and body > 0.7 else 1
            x, y = math.floor(36 + path[i][0]), math.floor(12 + path[i][1])
            lit[y : y + fat, x] = True
            low[y + fat, x] |= body > 0.35
    for x, y, size in wisps:
        lit[12 + y, 36 + x : 36 + x + size] = True
        low[13 + y, 37 + x : 36 + x + size] = True
    lit[:, 1:-1] |= lit[:, :-2] & lit[:, 2:]
    out = fx.blank(72, 33)
    out[low] = (*palette.ramp("frost")[3], 255)
    out[lit] = (*palette.ramp("blue")[6], 255)
    return out


def _flight_medal():
    """O ritmo das orelhas. fill vai da batida ao começo da janela, e ready a atravessa,
    com os raios mais compridos no tempo exato."""
    sheet = Sheet("flight_medal", (hud.MEDAL, hud.MEDAL))
    sheet.clip("fill", [functools.partial(hud.medal, hud.VALID * i / 12) for i in range(12)], 1, False)
    window = ((0.80, 4), (0.87, 5), (0.94, 6), (1.0, 8), (1.0, 6), (1.0, 4))
    sheet.clip("ready", [functools.partial(hud.medal, level, rays, "open") for level, rays in window], 2, False)
    sheet.clip("flash", [functools.partial(hud.medal, 1.0, rays, "struck") for rays in (4, 8, 0)], 2, False)
    return sheet.clip("miss", [functools.partial(hud.medal, level, 0.0, "missed") for level in (1.0, 0.0)], 5)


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
        sheet.run(clip, lambda t, ramp=ramp, scale=scale: _spark(t, ramp, scale), 8, 2, loop=False)
    return sheet


def _patch():
    """Fogo do rastro no chão, em três tamanhos, sobre a mancha queimada."""
    size, foot = (48, 54), (24, 42)
    sheet = Sheet("fire_patch", size, foot, loose=True)

    def draw(t, scale):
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
        sheet.run(clip, lambda t, scale=scale: draw(t, scale), 6, 4)
    return sheet


def items():
    return [
        _bomb(),
        _frisbee(),
        _fireball("fireball", 78, 10, False),
        _fireball("fireball_strong", 108, 15, True),
        _fire_burst(),
        _palm_flash(),
        _rocket(),
        _smoke_puff(),
        _jet(),
        _patch(),
        _flight_medal(),
        # As cores da parede de fogo (obstacles/fire_wall.gdshader).
        Ramp("fire_ramp", "fire"),
        _winds(),
        Sheet("poof", (48, 36), (24, 27), loose=True).run("puff", _poof, 6, 3, loop=False),
        Sheet("draft", (72, 33), (36, 12), loose=True).clip("open", [functools.partial(_draft, i) for i in range(4)], 3, loop=False),
        _hit_spark(),
        Sheet("bone", (42, 42), (21, 33)).run("bob", m.bone, 8, 5),
        Sheet("relic", (84, 78), (42, 69)).run("turn", functools.partial(m.paw, scale=1.32), 16, 5),
        Sheet("relic_small", (60, 60), (30, 51)).run("turn", m.paw, 16, 5),
        Still("leash_tip", lambda: render(m.collar_tip(), (30, 30), (15, 15))),
    ]
