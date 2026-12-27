"""Efeitos: chamas, rastro da espada e sombra do chão."""

import functools
import math

import numpy as np

from .. import fx, ground, palette, sdf
from ..models import giorgino
from ..models.boulder import boulder, shattered
from ..sheet import Sheet, Still

FLAMES = 8


def _flame_sheet(name, size, foot, ramp="fire", ticks=5, **options):
    return Sheet(name, size, foot, loose=True).run("burn", lambda t: fx.flame(*size, t, ramp, **options), FLAMES, ticks)


# Os riscos do rastro em cada quadro do golpe (ver fx.slash), do de fora para o de dentro, e
# a luz que estica a lâmina. Na varredura cheia eles são grossos. No fim se partem, e
# sobram pedaços soltos.
CUTS = (
    ((), None),
    (((75, 75, 16, 0, 37), (62, 65, 13, 0, 27), (49, 52, 8, 0, 16)), (13, 3.0, 2.4)),
    (((75, 73, 14, 0, 80), (62, 63, 12, 0, 56), (49, 51, 8, 0, 34), (66, 65, 2.0, 50, 72, 0.8), (54, 54, 1.8, 36, 52, 1.0)), (14, 2.8, 2.3)),
    (((75, 74, 11, 0, 48), (65, 66, 7, 0, 32), (56, 57, 4, 0, 17), (74, 73, 4.4, 51, 77, 0.4), (66, 65, 3.2, 35, 55, 0.6), (73, 72, 2.6, 81, 98, 1.0)), (20, 2.4, 2.0)),
    (((54, 70, 4.6, 5, 26, 0.7), (74, 74, 5.0, 25, 42, 0.3), (63, 67, 3.6, 13, 28, 0.6), (73, 72, 3.4, 46, 61, 0.8)), None),
)
# O giro: um quadro por tick da volta e os que ela leva para sumir, e as faíscas que ele
# deixa para trás: o tick em que cada uma nasce, a que distância do eixo e o tamanho.
ROUND, FADE = 16, 4
SPARKS = ((2, 66, 5), (5, 71, 4), (7, 62, 5), (10, 70, 5), (12, 64, 4), (15, 69, 5))
# A carga na ponta da espada cresce em quadros de 3 ticks, até o clarão de pronta.
CHARGE = 10


def _slash():
    """Rastro do golpe, no mesmo passo dos quadros de golpe do Giorgino, com o
    eixo da varredura na origem. O giro tem um quadro por tick."""
    size = (162, 162)
    sheet = Sheet("slash", size, (81, 81))
    sides = (("down", 0.0), ("up", 180.0), ("side", 90.0))
    for side, yaw in sides:
        draws = []
        for step, (streaks, light) in enumerate(CUTS):
            grip = giorgino.swing(step / 4, yaw).grip
            angle = giorgino.cut_angle(step, yaw)
            draws.append(functools.partial(fx.slash, size, (81, 81), grip, angle, side == "side", streaks, light))
        sheet.clip(f"cut_{side}", draws, 2, loop=False)
    sheet.clip("spin", [functools.partial(_whirl, i) for i in range(ROUND + FADE)], 1, loop=False)
    for side, yaw in sides:
        pose = giorgino.brace(1.0, yaw)
        sheet.run(f"charge_{side}", functools.partial(_charge, pose.grip, pose.tip), CHARGE, 3, loop=False)
        sheet.run(f"ready_{side}", functools.partial(_ready, pose.grip, pose.tip), 4, 4)
        sheet.born(f"ready_{side}", [functools.partial(_burst, pose.grip, pose.tip, i) for i in range(4)], 2)
    return sheet


def _whirl(tick):
    """O rastro do giro de quem olha para a direita, que começa embaixo e dá a volta pela
    direita. O risco de fora é de ouro."""
    size = (162, 162)
    done = min(tick, ROUND) * 360.0 / ROUND
    # Acabada a volta, os riscos se soltam da lâmina e se apagam.
    loose = max(0, tick - ROUND)
    left, start = 1.0 - loose / (FADE + 0.6), loose * 9.0
    angle = 90.0 - done
    ray = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    long = min(236.0, done + 14.0) * left
    gold = [(75, 74, 16 * left, start, long * 0.80), (71, 73, 4 * left, start, long)]
    pale = [(62, 64, 13 * left, start * 1.4, long * 0.62), (49, 54, 9 * left, start * 0.8, long * 0.36)]
    if done > 90:
        gold += [(74, 73, 3.4 * left, long * 0.66, long * 0.66 + 34, 0.4), (68, 67, 1.8, long * 0.44, long * 0.72, 1.0), (72, 71, 2.6 * left, long + 5, long + 24, 0.6)]
        pale += [(64, 63, 2.6 * left, long * 0.62, long * 0.62 + 24, 0.4), (54, 54, 1.8 * left, long * 0.38, long * 0.38 + 26, 0.6)]
    light = None if loose else (14, 3.0, 2.4)
    out = fx.slash(size, (81, 81), ray * 16, angle, False, pale, light, 1.7)
    out = fx.over(fx.slash(size, (81, 81), ray * 16, angle, False, gold, taper=1.7, ramp="gold"), out)
    for born, far, arm in SPARKS:
        age = tick - born
        if 0 <= age < 7:
            turn = math.radians(90.0 - born * 360.0 / ROUND + 9.0)
            far += age * 0.8
            _glint(out, 81 + math.cos(turn) * far, 81 + math.sin(turn) * far, arm * (1 - age / 7))
    return out


def _on_blade(out, grip, tip, share, wide, color):
    """Um fio de luz ao longo da lâmina, da ponta até share dela."""
    along = tip - grip
    x, y = fx.grid(out.shape[1], out.shape[0])
    dx, dy = x - 81 - grip[0], y - 81 - grip[1]
    length = math.hypot(*along)
    out_way, aside = (dx * along[0] + dy * along[1]) / length, np.abs(dx * along[1] - dy * along[0]) / length
    out[(out_way > length * (1 - share)) & (out_way < length) & (aside < wide)] = (*palette.rgb(color), 255)
    return out


def _charge(grip, tip, t):
    """A carga que cresce na ponta da lâmina: grãos de luz vêm até ela, e o brilho aumenta."""
    out = fx.blank(162, 162)
    if t > 0.3:
        _on_blade(out, grip, tip, 0.7 * (t - 0.3), 1.1, "#fff4b8")
    x, y = 81 + tip[0], 81 + tip[1]
    for i in range(6):
        phase = (t * 3.0 + i * 0.4) % 1.0
        turn = i * 2.4 + 0.7
        far = 21 * (1 - phase)
        px, py = int(x + math.cos(turn) * far), int(y + math.sin(turn) * far)
        if far > 4:
            grain = 1 + int(phase * 1.6 + t * 0.8)
            out[py : py + grain, px : px + grain] = (*palette.rgb("#fff4b8" if phase > 0.5 else "#fbd45e"), 255)
    return _glint(out, x, y, 1.6 + 7.4 * t + (1.4 if round(t * (CHARGE - 1)) % 2 else 0.0))


def _ready(grip, tip, t):
    """Carga pronta: a lâmina acesa e a estrela da ponta pulsando."""
    out = _on_blade(fx.blank(162, 162), grip, tip, 0.86, 1.6, "#fbd45e")
    _on_blade(out, grip, tip, 0.86, 0.7, palette.WHITE)
    return _glint(out, 81 + tip[0], 81 + tip[1], (7, 9, 8, 6)[round(t * 4)])


def _burst(grip, tip, step):
    """O clarão da hora em que a carga fica pronta: uma estrela grande e raios curtos, que
    se soltam dela e somem."""
    out = _on_blade(fx.blank(162, 162), grip, tip, 0.86, (2.6, 2.4, 2.0, 1.6)[step], "#fff4b8")
    x, y = 81 + tip[0], 81 + tip[1]
    for i in range(9):
        turn = i / 9 * math.tau + 0.35
        near, far = ((4, 9), (9, 17), (16, 22), (21, 24))[step]
        far -= 3 * (i % 2)
        for reach in np.arange(near, far, 0.5):
            wide = 2 if reach < (near + far) / 2 and step < 3 else 1
            px, py = int(x + math.cos(turn) * reach), int(y + math.sin(turn) * reach)
            out[py : py + wide, px : px + wide] = (*palette.rgb(("#fff4b8", "#fff4b8", "#fbd45e", "#e6a531")[step]), 255)
    return _glint(out, x, y, (11, 16, 13, 9)[step])


def _light():
    """Clarão redondo e macio, branco, para o mapa de luz. Ele e as poças das luminárias são
    as únicas imagens fora da paleta, porque o jogo só usa a transparência delas."""
    x, y = fx.grid(96, 96)
    d = np.hypot(x - 48, y - 48) / 48
    return _glow(np.clip(1 - d, 0, 1) ** 1.55)


def _glow(force):
    out = np.full((*force.shape, 4), 255, np.uint8)
    out[..., 3] = np.rint(force * 255)
    return out


def _light_pool(size, foot, out, along, seed):
    """Poça de uma luminária de parede, deitada no chão, para o mapa de luz: o ponto mais claro
    é o pé da parede. Um ponto do desenho vale dois pixels do mundo.

    out é o alcance para dentro da sala, na direção em que a parede olha, e along, ao longo
    dela. A face em volta da chama acende inteira, e a luz morre na beira do topo. A queda é
    um sino: a soma de duas vizinhas não tem bico, porque a beira das duas chega reta à
    emenda. O ruído entorta a beira, para ela não sair de compasso."""
    x, y = fx.grid(*size)
    x, y = (x - foot[0]) * 2, (y - foot[1]) * 2
    into, side = (x, y) if out[0] else (y, x)
    reach = max(out)
    deep = np.where(into < 0, np.maximum(-into - 9, 0) / 21, into / reach)
    d = np.hypot(deep, side / along) * (1 + 0.16 * fx.noise(*size, 9, seed))
    return _glow(np.exp(-2 * d * d))


def _headlights(size, apart, spread):
    """A poça de dois faróis no chão, para o mapa de luz, com a parede em que eles estão no alto do
    desenho. Um ponto dele vale dois pixels do mundo. Cada farol faz uma língua que se abre para o
    lado de fora, e as duas se juntam no meio. apart é a distância entre eles no pé da parede, e
    spread, o quanto cada uma se afasta do meio até a ponta."""
    x, y = fx.grid(*size)
    x, along = np.abs(x - size[0] / 2), y / size[1]
    force = np.zeros(x.shape)
    for side in (-1, 1):
        middle = side * (apart / 2 + spread * along)
        off = (x - middle) / (size[0] * (0.10 + 0.20 * along))
        force += np.exp(-2.2 * off * off)
    # Começa de uma vez na beira do piso e morre redonda na ponta.
    far = np.hypot(np.maximum(along - 0.52, 0) / 0.48, x / (size[0] / 2) * 0.72)
    return _glow(np.clip(force, 0, 1) * fx.ease(along, 0.0, 0.07) * (1 - fx.ease(far, 0.35, 1.0)))


def _clouds():
    """Sombra de nuvens que se repete, no tamanho do mapa de luz."""
    n = 240
    rows = ground.fbm((n, n), 4, 7, octaves=3)
    value = np.clip((rows - np.quantile(rows, 0.50)) / 0.20, 0, 1)
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = palette.rgb("#33406c")
    out[..., 3] = np.rint(value * 255)
    return out


def _once(name, size, draw, count, ticks, clip, foot=None):
    """Folha de uma sequência só, que toca uma vez."""
    return Sheet(name, size, foot, loose=True).run(clip, draw, count, ticks, loop=False)


def _flash(size, radius, seed, colors):
    """Clarão de pontas, uma cor dentro da outra, da borda para o miolo."""
    x, y = fx.grid(*size)
    dx, dy = x - size[0] / 2, y - size[1] / 2
    angle = np.arctan2(dy, dx) / math.tau
    reach = np.full(angle.shape, 0.60)
    points = 11
    for i, (a, b, _c, _d) in enumerate(fx.scatter(points, seed)):
        away = np.abs((angle - (i + a * 0.6) / points + 0.5) % 1.0 - 0.5) * points
        reach = np.maximum(reach, 0.60 + (0.16 + 0.24 * b) * np.clip(1.15 - away * 1.5, 0, 1))
    out = fx.blank(*size)
    for color, share in zip(colors, (1.0, 0.86, 0.68)):
        out[np.hypot(dx, dy) < radius * reach * share] = (*palette.rgb(color), 255)
    return out


def _wave(size, radius, t, color, seed):
    """Onda de ar: um anel que engrossa e afina na volta, e se rompe conforme
    corre. t vai de 0 a 1."""
    x, y = fx.grid(*size)
    dx, dy = x - size[0] / 2, y - size[1] / 2
    turn = np.arctan2(dy, dx)
    rough = 0.5 * np.sin(turn * 2 + seed) + 0.4 * np.sin(turn * 5 + seed * 2) + 0.2 * np.sin(turn * 13)
    thick = 7 * (1 - 0.4 * t) * (0.62 - 0.55 * t + 0.8 * rough)
    out = fx.blank(*size)
    out[np.abs(np.hypot(dx, dy) - radius - rough * 2) < thick / 2] = (*palette.rgb(color), 210)
    return out


def _shine(turn, grow=1.0):
    """Raios de luz atrás de um prêmio: oito largos que giram para um lado e
    oito finos para o outro, sobre um clarão redondo, mais fracos quanto mais
    longe, em degraus. turn de 0 a 1 leva cada raio ao lugar do vizinho, e a
    volta emenda."""
    size = 126
    x, y = fx.grid(size, size)
    dx, dy = x - size / 2, y - size / 2
    r, angle = np.hypot(dx, dy) / grow, np.arctan2(dy, dx) / math.tau * 8
    light = 0.62 * np.clip(1 - r / 30, 0, 1)
    for way, far, wide, power in ((1, 62, 0.30, 0.46), (-1, 52, 0.13, 0.40)):
        aside = np.abs((angle - turn * way) % 1.0 - 0.5)
        ray = aside < wide * (0.55 + 0.45 * np.clip(r / far, 0, 1))
        light = np.maximum(light, np.where(ray, power * np.clip(1 - r / far, 0, 1) ** 0.8, 0))
    level = np.ceil(light * 12) / 12
    out = fx.blank(size, size)
    out[..., :3] = np.where((level > 0.3)[..., None], palette.rgb("#fff4b8"), palette.rgb("#e6a531"))
    out[..., 3] = level * 255
    return out


def _veil(grow=1.0):
    """O escuro atrás dos raios do baú: um disco que rareia em pontos até a beira, para o prêmio
    não se misturar com as velas e os quadros da parede de trás. Sai em branco, e o jogo o pinta
    com o tom mais escuro do piso."""
    size = 126
    x, y = fx.grid(size, size)
    out = fx.blank(size, size)
    cover = np.clip((46 - np.hypot(x - size / 2, y - size / 2) / grow) / 20, 0, 1)
    out[cover > ground.stipple((size, size))] = (*palette.rgb(palette.WHITE), 185)
    return out


def _shines():
    sheet = Sheet("shine", (126, 126), (63, 63), loose=True)
    grown, faded = (0.35, 0.72, 0.92), (0.80, 0.52, 0.26)
    sheet.clip("grow", [lambda i=i: _shine(i / 24, grown[i]) for i in range(3)], 2, loop=False)
    sheet.run("turn", _shine, 24, 3)
    sheet.clip("fade", [lambda i=i: _shine(i / 24, faded[i]) for i in range(3)], 3, loop=False)
    sheet.clip("veil_grow", [lambda size=size: _veil(size) for size in grown], 2, loop=False)
    sheet.clip("veil_turn", [_veil], 3, loop=False)
    return sheet.clip("veil_fade", [lambda size=size: _veil(size) for size in faded], 3, loop=False)


def _glint(out, x, y, arm):
    """Pinta em out um brilho de quatro pontas, com braços de arm pixels."""
    h, w = out.shape[:2]
    px, py = fx.grid(w, h)
    dx, dy = np.abs(px - int(x) - 0.5), np.abs(py - int(y) - 0.5)
    far = np.minimum(dx, dy) * arm / 1.6 + np.maximum(dx, dy)
    out[far < arm + 0.6] = (*palette.rgb("#fbd45e"), 255)
    out[far < arm * 0.62] = (*palette.rgb(palette.WHITE), 255)
    return out


def _twinkle(step):
    """Cintilar de quatro pontas, que abre e fecha."""
    return _glint(fx.blank(30, 30), 14, 14, (1, 3, 6, 10, 7, 4, 2)[step])


def _rays(size, t, count, seed, start, reach, long, thick=2, tones=("#fff4b8", "#fbd45e", "#fbd45e")):
    """Riscos dourados que correm à frente de um estouro, finos atrás e com
    thick pixels na frente, na direção do voo. tones vai da ponta para a cauda."""
    c = size[0] / 2
    out = fx.blank(*size)
    for i, (a, b, d, _e) in enumerate(fx.scatter(count, seed)):
        life = min(1.0, t / (0.5 + 0.3 * d))
        if life < 1.0:
            angle = (i + a * 0.6) / count * math.tau
            head = start + reach * (1 - (1 - life) ** 2) * (0.75 + 0.35 * b)
            tail = max(start * 0.7, head - long * (1 - life) - 2)
            for step in np.arange(tail, head, 0.4):
                wide = 1 + int((thick - 1) * (step - tail) / (head - tail) + 0.55)
                x, y = int(c + math.cos(angle) * step), int(c + math.sin(angle) * step * 0.9)
                tone = 0 if step > head - 1.25 * thick else 1 if step > (head + tail) / 2 else 2
                out[max(0, y) : y + wide, max(0, x) : x + wide] = (*palette.rgb(tones[tone]), 255)
    return out


def _death_puff(t):
    """Clarão, nuvem clara e riscos dourados."""
    size = (90, 90)
    c = size[0] / 2
    if t == 0:
        return _flash(size, 29, 5, ("#fbd45e", "#fff4b8", palette.WHITE))
    balls, bites = fx.lobes(t, (c, c), 9, 5, 5, (12, 29), (7.0, 13.5), 8)
    balls.insert(0, (c, c - 3 * t, 17 * max(0.0, 1 - t * 2.2)))
    bites.insert(0, (c, c, 0.0))
    mask, light, _ = fx.cloud(*size, balls, 5, rough=0.05, merge=1.6, bites=bites)
    return fx.over(_rays(size, t, 7, 11, 17, 24, 11), fx.paint(mask, 0.30 + 0.74 * light, "fur"))


def _medal_strike(t):
    """A relíquia que vira o medalhão de ouro da porta: o clarão, um aro que se abre e, em
    volta, riscos e brilhos."""
    size = (102, 102)
    c = size[0] / 2
    if t < 0.2:
        return _flash(size, 28 + 60 * t, 9, ("#e6a531", "#fff4b8", palette.WHITE))
    u = (t - 0.2) / 0.8
    out = _rays(size, u, 10, 5, 18, 28, 14)
    radius, thick = 16 + 24 * (1 - (1 - u) ** 2), 5.0 * (1 - u) + 0.8
    for color, share in (("#e6a531", 1.0), ("#fff4b8", 0.5)):
        out = fx.over(out, fx.ring(*size, radius, thick * share, color, dashes=9 if u > 0.4 else 0, turn=u, fill=1.0 - 0.7 * u))
    for i in range(6):
        turn = (i + 0.3 * u) / 6 * math.tau
        _glint(out, c + math.cos(turn) * (radius + 3), c + math.sin(turn) * (radius + 3), 6.5 * (1 - u) + 1)
    return out


def _boss_pop(t, seed):
    """Estouro pequeno no corpo do chefe que cai."""
    size = (78, 78)
    c = size[0] / 2
    if t == 0:
        return _flash(size, 24, seed, ("#fbd45e", "#fff4b8", palette.WHITE))
    balls, bites = fx.lobes(t, (c, c), 7, seed, 3, (7, 18), (5.0, 9.5), 8)
    balls.insert(0, (c, c - 3 * t, 13 * max(0.0, 1 - t * 2.2)))
    bites.insert(0, (c, c, 0.0))
    mask, light, thick = fx.cloud(*size, balls, seed, rough=0.05, merge=1.4, bites=bites)
    hot = mask & (t + 0.35 * thick < 0.42)
    out = fx.over(fx.paint(mask, 0.30 + 0.74 * light, "fur"), fx.paint(hot, 0.40 + 0.72 * light, "gold"))
    return fx.over(_rays(size, t, 5, seed + 1, 14, 17, 9), out)


def _boss_pops():
    sheet = Sheet("boss_pop", (78, 78), (39, 39), loose=True)
    for i, seed in enumerate((5, 12, 23)):
        sheet.clip(f"pop_{i}", [lambda j=j, seed=seed: _boss_pop(j / 7, seed) for j in range(8)], 2, loop=False)
    return sheet


def _boss_wave(t):
    """A onda de ar e os riscos do último estouro. São um desenho à parte, que o jogo põe no
    chão, atrás de quem está de pé: por cima, eles riscavam a cara do Giorgino."""
    size = (234, 234)
    out = _rays(size, t, 13, 15, 52, 58, 34, 3)
    return fx.over(_wave(size, 70 + 38 * (t / 0.5) ** 0.7, t / 0.5, "#fff4b8", 3), out) if t < 0.5 else out


def _boss_burst(t):
    """O último estouro do chefe, que leva o corpo: clarão, nuvem que sai dourada e esfria e
    estrelas que voam e caem."""
    size = (234, 234)
    c = size[0] / 2
    if t == 0:
        return _flash(size, 100, 8, ("#fbd45e", "#fff4b8", palette.WHITE))
    balls, bites = fx.lobes(t, (c, c), 15, 8, 18, (38, 78), (11.0, 23.0), 16, slow=0.5)
    more, eaten = fx.lobes(t, (c, c), 8, 9, 8, (12, 40), (13.0, 21.0), 26, slow=0.5)
    balls += [*more, (c, c - 6 * t, 54 * max(0.0, 1 - t * 2.4))]
    bites += [*eaten, (c, c, 0.0)]
    mask, light, thick = fx.cloud(*size, balls, 8, rough=0.05, merge=1.8, bites=bites)
    hot = mask & (t + 0.10 * fx.noise(*size, 15, 4) - 0.30 * thick < 0.20)
    out = fx.over(fx.paint(mask, 0.30 + 0.74 * light, "fur"), fx.paint(hot, 0.42 + 0.70 * light, "gold"))
    for i, (a, b, d, e) in enumerate(fx.scatter(18, 31)):
        life = t / (0.6 + 0.4 * d)
        if 0.1 < life < 1.0:
            angle = (i + a * 0.8) / 18 * math.tau
            far = 34 + 74 * (1 - (1 - t) ** 2) * (0.45 + 0.6 * b)
            x, y = c + math.cos(angle) * far, c + math.sin(angle) * far * 0.8 - 26 * t + 52 * t * t
            _glint(out, x, y, (2.5 + 5.5 * e) * (1 - life**3))
    return out


# O fio de fumaça da lenha meio queimada: o quadro, de onde ele sai e quantos quadros tem.
WISP_CELL, WISP_FOOT, WISP = (30, 66), (15, 63), 16
WISP_TONES = [palette.rgb(palette.RAMPS["iron"][i]) for i in (5, 4, 2)]


def _wisp(t):
    """Um fio de fumaça que sobe torcendo, claro de um lado e escuro do outro, para se ver no
    piso claro e no escuro. No alto ele se abre e se desfaz em pedaços."""
    w, h = WISP_CELL
    out = fx.blank(w, h)
    for y in range(3, WISP_FOOT[1] + 1):
        high = (WISP_FOOT[1] - y) / 60.0
        # A onda sobe com ele, e o fio balança mais quanto mais longe da lenha.
        turn = math.tau * (high * 1.7 - t)
        middle = WISP_FOOT[0] + 0.5 + (0.4 + 5.0 * high) * math.sin(turn) + 1.6 * high * math.sin(turn * 2 + 1.0)
        # Os vãos sobem junto, finos no meio do caminho e quase inteiros no alto, e cada pedaço
        # acaba em ponta.
        thin = 0.5 + 0.5 * math.sin(math.tau * (high * 2.0 - t * 2.0)) - (high - 0.50) * 1.8
        wide = (1.1 + 1.8 * math.sin(math.pi * min(1.0, high * 1.1))) * min(1.0, thin * 2.2)
        if wide < 0.3:
            continue
        for x in range(math.ceil(middle - wide - 0.5), math.floor(middle + wide + 0.5) + 1):
            side = (x - middle) / (wide + 0.5)
            tone = WISP_TONES[0 if side < 0.0 else 1 if side < 0.6 else 2]
            out[y, min(max(x, 0), w - 1)] = (*tone, 240 if high < 0.45 else 212 if high < 0.75 else 170)
    return out


def _smoke(t):
    """Fumaça do fogo que se apaga: uma coluna de gomos que sobe, mais larga
    no alto, e se esvazia de baixo para cima. O último quadro ainda é um fio."""
    t *= 0.94
    balls, bites = [], []
    rise = 1 - (1 - t) ** 1.6
    for i, (a, b, c, d) in enumerate(fx.scatter(9, 5)):
        high = (i + 0.6 * a) / 9
        x = 21 + (b - 0.5) * (8 + 15 * high * rise) + 2.5 * math.sin((high * 0.9 + t * 0.7) * math.tau) * rise
        y = 49 - (5 + 34 * high) * rise
        r = (2.8 + 2.6 * high + 2.0 * c) * min(1.0, 0.62 + 1.6 * t)
        gone = min(1.0, max(0.0, (t * 1.45 - 0.30 - 0.36 * high - 0.12 * d) / 0.62))
        balls.append((x, y, r))
        bites.append(fx.bite(x, y, r, gone, (b - 0.5) * -0.8, 0.9))
    mask, light, _ = fx.cloud(42, 60, balls, 9, rough=0.05, merge=1.6, bites=bites)
    return fx.paint(mask, 0.34 + 0.50 * light, "iron")


# O quadro da sombra das caixas e a base dentro dele, que o jogo conhece (world/ground_shadow.gd).
BOX_SHADOW = (45, 33), (9, 9, 36, 21)
# Os tons do fogo, do que esfria ao miolo. O da bomba forte é vermelho, com o miolo em brasa
# amarela: só de vermelhos, ele parecia carne.
BLAZE = palette.RAMPS["fire"]
RED_BLAZE = (*palette.RAMPS["red"][1:5], *palette.RAMPS["fire"][4:])


def _ignition(size, seed, tones):
    """O instante do estouro: um miolo branco, menor que o fogo que vem depois, e pontas de luz,
    cada uma de um tamanho. Maior que o fogo, ele encolhia de um quadro para o outro."""
    w, h = size
    k = w / 192
    x, y = fx.grid(w, h)
    dx, dy = (x - w / 2) / k, (y - h / 2) / k
    inside = 48 + 13 * fx.noise(w, h, 21 * k, seed) + 5 * fx.noise(w, h, 9 * k, seed + 1) - np.hypot(dx, dy)
    for i, (a, b, c, _d) in enumerate(fx.scatter(15, seed)):
        turn = (i + 0.7 * a) / 15 * math.tau
        along, aside = dx * math.cos(turn) + dy * math.sin(turn), dy * math.cos(turn) - dx * math.sin(turn)
        long = 60 + (30 if i % 3 == 0 else 15) * (0.5 + 0.5 * b)
        half = (15 + 6 * c) * np.clip(1 - along / long, 0, 1) ** 0.85
        inside = np.maximum(inside, np.where((along > 0) & (along < long), half - np.abs(aside), -99))
    return fx.levels(inside, "fire", (0.0, 2.6, 6.4), (tones[3], tones[5], palette.WHITE))


def _explosion(t, size=(192, 192), tones=BLAZE, seed=21):
    """Clarão branco, bola de fogo que esfria de fora para dentro e a fumaça que sai de
    trás dela, sobe e se abre. O raio do fogo é o do dano, 78 pixels no quadro de 192."""
    w, h = size
    k = w / 192
    if t < 0.08:
        return _ignition(size, seed, tones)
    balls = fx.puff_balls(size, min(1.0, 0.40 + t * 0.85), seed, 11, 0.56, 0.36, flat=0.92, rise=0.26)
    mask, light, thick = fx.cloud(w, h, balls, seed, rough=0.16, worn=max(0.0, (t - 0.45) / 0.55) ** 1.1)
    grain = fx.noise(w, h, 17, seed + 5)
    # O fogo é mais quente no miolo desde o começo, e a beirada esfria primeiro.
    heat = 0.92 - t * 1.60 + thick * (0.62 - t * 0.20) + grain * 0.24
    burning = mask & (heat > 0.36)
    # Os riscos saem de trás do fogo e correm à frente dele.
    streaks = _rays(size, t * 1.3, 16, seed + 9, 60 * k, 32 * k, 38 * k, 2, tones[5:2:-1])
    out = fx.over(_blast_smoke(t, size, seed), streaks)
    level = np.clip((heat * 0.74 + (light - 0.55) * 0.55) * len(tones), 0, len(tones) - 1).astype(int)
    out[burning, :3] = np.array([palette.rgb(tone) for tone in tones], np.uint8)[level[burning]]
    out[burning, 3] = 255
    for a, b, c, _d in fx.scatter(20, seed + 1):
        if t < 0.4 + 0.6 * c:
            far = (30 + 64 * (1 - (1 - t) ** 2) * (0.6 + 0.4 * b)) * k
            spot = (w / 2 + math.cos(a * math.tau) * far, h / 2 + math.sin(a * math.tau) * far * 0.9 + 20 * t * t)
            out = fx.spark(out, *spot, 1 if t > 0.45 else 2, tones[4])
    return out


def _blast_smoke(t, size, seed):
    """A fumaça da explosão: gomos grandes que nascem na roda do fogo, outros menores em
    volta e os do meio, que sobem mais e são os últimos a se abrir."""
    w, h = size
    k = w / 192
    u = max(0.0, (t - 0.16) / 0.84)
    middle = (w / 2, h / 2 - 2 * k)
    balls, bites = [], []
    for count, near, far, big, rise, shut in (
        (5, 22, (18, 34), (22, 31), 18, 0.20),
        (6, 34, (22, 42), (10, 19), 12, 0.10),
        (4, 4, (8, 24), (20, 28), 30, 0.34),
    ):
        far, big = [v * k for v in far], [v * k for v in big]
        more, eaten = fx.lobes(u, middle, count, seed + count, near * k, far, big, rise * k, slow=0.4, shut=shut)
        balls += more
        bites += eaten
    mask, light, _ = fx.cloud(w, h, balls, seed, rough=0.10, merge=4.0 * k, bites=bites, frayed=0.16)
    return fx.paint(mask, 0.03 + 0.60 * light**1.8, "fur")


def _star(t):
    """Estrela que gira em pé: a largura acompanha o giro."""
    from ..sdf import Material, Model, render

    m = Model()
    gold = Material("gold", gloss=0.6, shift=0.12)
    for i in range(5):
        a = i / 5 * math.tau
        m.limb((0, 5.0, 0), (math.sin(a) * 6.4, 5.0 + math.cos(a) * 6.4, 0), 2.6, 0.7, gold, blend=1)
    return render(m, (21, 21), (10, 16), yaw=-50 + 100 * t, pitch=0.0)


# A mola do ícone nos primeiros ticks do pulo: a altura do pé dela, o comprimento, a
# largura, a grossura do arame e as voltas em cada quadro. Apertada, esticada, e depois
# solta no ar, encolhendo. A forte é maior, porque o joga duas vezes mais alto.
BOING = ((0, 7.0, 10.0, 1.25, 2.4), (0, 25.0, 7.8, 1.8, 3.4), (10, 17.0, 6.6, 1.5, 3.4), (19, 9.0, 5.0, 1.1, 2.4))
STRONG_BOING = ((0, 9.0, 14.0, 1.9, 2.4), (0, 38.0, 11.0, 2.5, 4.4), (12, 32.0, 9.6, 2.2, 4.4), (27, 21.0, 7.6, 1.7, 3.4), (39, 10.0, 5.6, 1.2, 2.4))


def _coil(foot, tall, wide, wire, rounds):
    """A mola do pulo, em pé: as voltas de arame vermelho do ícone."""
    m = sdf.Model()
    near, far = sdf.Material("red", gloss=0.9, shift=0.10), sdf.Material("red", shift=-0.22)
    turns = np.radians(95 + 22.5 * np.arange(round(rounds * 16)))
    share = (turns - turns[0]) / (turns[-1] - turns[0])
    spots = np.stack([np.cos(turns) * wide, foot + wire + tall * share, np.sin(turns) * wide], axis=1)
    for start, end in zip(spots, spots[1:]):
        m.limb(tuple(start), tuple(end), wire, wire, far if start[2] < -0.25 * wide else near)
    return m


def _boing():
    sheet = Sheet("boing", (48, 72), (24, 60), pitch=math.radians(18))
    for clip, poses in (("pop", BOING), ("pop_strong", STRONG_BOING)):
        sheet.clip(clip, [functools.partial(_coil, *pose) for pose in poses], 2, loop=False)
    return sheet


FLOOR = sdf.Material("keep_floor", shift=0.10)


def _falling_blade(tilt=0.0, depth=0.0):
    """Lâmina de ponta para baixo. Fincada, a ponta some no chão quebrado."""
    m = sdf.Model()
    m.hole = 0.0 if depth else None
    steel = sdf.Material("steel", gloss=0.8, shift=0.06)
    gold = sdf.Material("gold", gloss=0.6)
    with m.push((0, -depth, 0), (0, 0, tilt)):
        m.box((0, 24, 0), (4.4, 21, 1.5), steel, round=1.0)
        m.limb((0, 6, 0), (0, 0, 0), 3.0, 0.4, steel)
        m.box((0, 24, 1.4), (0.8, 20, 0.7), sdf.Material("steel", shift=-0.22))
        m.box((0, 46, 0), (12, 2.2, 2.4), gold, round=1.6)
        m.limb((0, 48, 0), (0, 58, 0), 2.2, 2.2, sdf.Material("red", shift=-0.1))
        m.ball((0, 61, 0), 3.4, gold)
    if depth:
        for x, z, size, turn in ((-7, 3, 3.6, 20), (6, 4, 4.4, -35), (1, 7, 3.0, 50), (-3, -4, 3.4, 70), (9, -2, 2.6, 10)):
            m.box((x, 0.4, z), (size, size * 0.6, size * 0.8), FLOOR, rot=(turn / 2, turn, -turn / 3), round=0.6)
    return m


def _falling():
    """O que cai do teto: a lâmina que finca e a pedra enorme da toupeira, que se parte na cabeça
    dela."""
    blade = Sheet("falling_blade", (54, 90), (27, 78), trim=True)
    blade.clip("fall", [_falling_blade])
    blade.clip("stuck", [lambda a=a: _falling_blade(a, 13.0) for a in (9, -7, 5, -4, 2, -1, 0)], 2, loop=False)
    huge = Sheet("boulder", (300, 210), (150, 159), trim=True)
    huge.run("fall", boulder, 4, 3).run("shatter", shattered, 9, 3, loop=False)
    return [blade, huge]


def _fall_aim(t):
    """Alvo do que cai do teto: o anel tracejado gira, e o miolo enche até a
    beira na hora da batida."""
    size, flat = (54, 45), 0.80
    out = fx.disc(*size, 22, "#9e2439", flat=flat, alpha=70)
    out = fx.over(out, fx.disc(*size, 22 * t, "#9e2439", flat=flat, alpha=130))
    if t > 0.1:
        out = fx.over(out, fx.ring(*size, 22 * t, 2.2, "#ffae86", flat, alpha=170))
    out = fx.over(out, fx.ring(*size, 23, 5.6, palette.INK, flat, 6, t, 0.72))
    return fx.over(out, fx.ring(*size, 23, 3.0, "#f27057", flat, 6, t - 0.02, 0.66))


def _dive_target(t):
    """Mira vermelha no chão: anel tracejado que gira e pontas que pulsam."""
    size = (72, 60)
    flat = 0.80
    out = fx.disc(*size, 30, "#9e2439", flat=flat, alpha=70)
    out = fx.over(out, fx.ring(*size, 30, 6.4, palette.INK, flat, 6, t, 0.72))
    out = fx.over(out, fx.ring(*size, 30, 3.4, "#f27057", flat, 6, t - 0.02, 0.66))
    pulse = 12 + 4 * math.sin(t * math.tau)
    out = fx.over(out, fx.ring(*size, pulse, 5.4, palette.INK, flat))
    return fx.over(out, fx.ring(*size, pulse, 2.6, "#ffae86", flat))


def _sweat(t):
    """Gotas de suor pulando dos dois lados da cabeça, com t de 0 a 1."""
    out = fx.blank(48, 24)
    ramp = palette.RAMPS["water"]
    for side in (-1, 1):
        for delay in (0.0, 0.5):
            u = (t + delay) % 1.0
            cx = 24 + side * (12 + 9 * u)
            cy = 13 - 16 * u + 18 * u * u
            size = 2.6 * (1 - 0.45 * u)
            x, y = fx.grid(48, 24)
            drop = np.hypot(x - cx, y - cy - 0.6) < size
            drop |= (np.abs(x - cx) < 1) & (y < cy) & (y > cy - size * 1.7)
            out[drop] = (*palette.rgb(ramp[4]), 255)
            out[int(cy), int(cx - 1)] = (*palette.rgb(ramp[6]), 255)
    return fx.outline(out)


# A pata marcada no chão, virada para cima, para a direita e para cima à direita. As
# outras direções saem destas, espelhadas.
PAW_UP = """
..dd.dd..
..dd.dd..
dd.....dd
dd.ddd.dd
..ddddd..
.ddddddd.
.ddd.ddd.
"""
PAW_SIDE = """
....dd...
.dd.dd.dd
dddd...dd
.ddddd...
dddd...dd
.dd.dd.dd
....dd...
"""
PAW_RISE = """
....dd...
.dd.dd...
.dd....dd
...ddd.dd
..dddd...
.ddddd.dd
.dddd..dd
..dd.....
"""
PAW_CELL = 18
# A rampa de cada chão, o tom do fundo da pegada e o da beirada de baixo, que pega luz.
SOILS = {
    "dirt": ("dirt", 2, 5),
    "snow": ("ice", 3, 5),
    "ash": ("keep_floor", 1, 3),
    "sand": ("tan", 2, 4),
    "frost": ("ice_floor", 2, 4),
    "mine": ("mine_earth", 1, 3),
}
# Quanto a água da pata molhada cobre o piso e quanto brilha na beirada, de 0 a 255.
WET, GLOSS = 165, 110


def _paws():
    """A pata em oito direções, da direita para baixo e dando a volta."""
    side, rise, up = (np.array([[c == "d" for c in row] for row in paw.split()]) for paw in (PAW_SIDE, PAW_RISE, PAW_UP))
    dip = rise[::-1]
    for paw in (side, dip, up[::-1], dip[:, ::-1], side[:, ::-1], rise[:, ::-1], up, rise):
        mask = np.zeros((PAW_CELL, PAW_CELL), bool)
        top, left = ((PAW_CELL - length) // 2 for length in paw.shape)
        mask[top : top + paw.shape[0], left : left + paw.shape[1]] = paw
        yield mask


def _rim(paw):
    """A beirada de baixo da marca, onde não há outra parte dela logo depois."""
    return sdf.move(paw, 1) & ~paw & ~sdf.move(paw, -1)


def _dent(paw, ramp, deep, lit):
    """A marca funda num chão fofo: a parede de cima na sombra e a beirada de baixo na
    luz."""
    out = fx.blank(PAW_CELL, PAW_CELL)
    tones = palette.ramp(ramp)
    out[_rim(paw)] = (*tones[lit], 255)
    out[paw] = (*tones[deep], 255)
    out[paw & ~sdf.move(paw, 1)] = (*tones[deep - 1], 255)
    return out


def _damp(paw):
    """A marca da pata molhada num piso duro."""
    out = fx.blank(PAW_CELL, PAW_CELL)
    out[_rim(paw)] = (*palette.ramp("water")[5], GLOSS)
    out[paw] = (*palette.ramp("water")[0], WET)
    return out


def _paw_print():
    """Uma sequência para cada chão, com um quadro para cada direção."""
    sheet = Sheet("paw_print", (PAW_CELL, PAW_CELL))
    for soil, tones in SOILS.items():
        sheet.clip(soil, [lambda p=paw, t=tones: _dent(p, *t) for paw in _paws()], 1)
    return sheet.clip("wet", [lambda p=paw: _damp(p) for paw in _paws()], 1)


def _air_trace(wide, high, cell=(90, 24)):
    """O que diz onde está quem voa em cima do céu aberto: fileiras de pontos, com riscos curtos
    no meio. O xadrez cheio, escuro, voltava a ser uma sombra e, um tom abaixo do ar, sumia."""
    out = fx.blank(*cell)
    x, y = fx.grid(*cell)
    away = np.hypot((x - cell[0] / 2) / (wide / 2), (y - cell[1] / 2) / (high / 2))
    x, y = x.astype(int), y.astype(int)
    along = (x + y) % 4
    dots = (along == 0) & (away < 1.0) | (along == 1) & (away < 0.62)
    out[dots & (y % 2 == 0)] = (*palette.ramp("ice")[0], 255)
    return out


def items():
    return [
        Still("light", _light),
        Still("light_pool", lambda: _light_pool((129, 54), (64.5, 22), (0, 40), 80, 11)),
        Still("light_pool_side", lambda: _light_pool((78, 60), (20, 30), (72, 0), 39, 23)),
        Still("headlight_pool", lambda: _headlights((174, 105), 30, 26)),
        Still("clouds", _clouds),
        _flame_sheet("flame", (30, 42), (15, 36), seed=0.4),
        _flame_sheet("candle_flame", (18, 21), (9, 18), seed=2.1, fat=0.34, sparks=0, wild=0.7, heat=fx.CANDLE),
        _slash(),
        _once("death_puff", (90, 90), _death_puff, 10, 3, "puff"),
        _boss_pops(),
        # A onda começa depois do clarão, que enche o primeiro quadro.
        _once("boss_burst", (234, 234), _boss_burst, 13, 3, "burst").clip("wave", [lambda i=i: _boss_wave(i / 12) for i in range(1, 10)], 3, loop=False),
        _shines(),
        _once("medal_strike", (102, 102), _medal_strike, 11, 3, "strike"),
        Sheet("twinkle", (30, 30), (15, 15), loose=True).clip("pop", [lambda i=i: _twinkle(i) for i in range(7)], 3, loop=False),
        _once("smoke", (42, 60), _smoke, 9, 4, "rise", (21, 48)),
        Sheet("wisp", WISP_CELL, WISP_FOOT, loose=True).run("rise", _wisp, WISP, 5),
        _once("explosion", (192, 192), _explosion, 12, 2, "boom"),
        _once("explosion_strong", (192, 192), lambda t: _explosion(t, tones=RED_BLAZE, seed=27), 12, 2, "boom"),
        _once("explosion_big", (240, 240), lambda t: _explosion(t, (240, 240), seed=35), 14, 2, "boom"),
        Sheet("star", (21, 21), (9, 9)).run("spin", _star, 6, 4),
        _boing(),
        Sheet("dive_target", (72, 60)).run("aim", _dive_target, 12, 3),
        *_falling(),
        _once("fall_aim", (54, 45), _fall_aim, 16, 3, "aim", (27, 24)),
        Sheet("sweat", (48, 24), loose=True).run("drip", _sweat, 6, 5),
        Still("ground_shadow", lambda: fx.soft_shadow(60, 24)),
        # Na neve, a tinta escura virava um cinza sujo ao lado das outras sombras, que são azuis.
        Still("ground_shadow_snow", lambda: fx.soft_shadow(60, 24, (62, 118, 182), palette.RAMPS["ice_floor"][1])),
        # A das caixas, com a base delas: a oval some atrás de quem tem o pé reto.
        Still("box_shadow", lambda: fx.box_shadow(*BOX_SHADOW)),
        Still("box_shadow_snow", lambda: fx.box_shadow(*BOX_SHADOW, (38, 92, 156, 210), palette.RAMPS["ice_floor"][1])),
        Sheet("air_trace", (90, 24)).clip("small", [lambda: _air_trace(45, 14)], 1).clip("big", [lambda: _air_trace(78, 22)], 1),
        _paw_print(),
    ]
