"""O chão da sala do chefe: uma peça que só existe nela, no lugar da do centro das
outras salas (emblems.py), maior e ligada a quem luta ali. É só desenho, rente ao
piso, e o lado de fora fica transparente.
"""

import math

import numpy as np

from . import palette
from .backdrop import worn
from .emblems import Canvas, carpet, crown, medallion, paw, stones, swords
from .ground import T, bevel, despeckle, per_label, quantize, relief
from .track import shift, tone

# O lado da peça redonda que cabe entre o pé da peça da parede do fundo e o rodapé do sul.
ROUND = 13 * T // 2, 13 * T // 2


def dust(c, mask, ramp, index, alpha):
    """Poeira por cima do que já existe: deixa o piso aparecer embaixo."""
    bare = mask & (c.image[..., 3] == 0)
    c.image[bare, :3] = palette.ramp(ramp)[index]
    c.image[bare, 3] = alpha


def chain(c, points, size=1.0):
    """Corrente deitada no chão, elo a elo pelos pontos: um de frente, um de lado. O último
    está aberto, e um pedaço dele caiu ao lado."""
    points = np.array(points, float)
    steps = np.hypot(*np.diff(points, axis=0).T)
    far = np.concatenate([[0], np.cumsum(steps)])
    pitch = 9.0 * size
    count = int(far[-1] / pitch) // 2 * 2 + 1
    for i in range(count):
        at = [np.interp((i + 0.5) * pitch, far, points[:, k]) for k in (0, 1)]
        ahead = [np.interp((i + 0.9) * pitch, far, points[:, k]) for k in (0, 1)]
        turn = math.atan2(ahead[1] - at[1], ahead[0] - at[0])
        dx, dy = c.x - at[0], c.y - at[1]
        u = (dx * math.cos(turn) + dy * math.sin(turn)) / size
        v = (dy * math.cos(turn) - dx * math.sin(turn)) / size
        if i % 2:
            link = (np.abs(u) < 6.4) & (np.abs(v) < 1.7)
        else:
            oval = np.hypot(np.maximum(np.abs(u) - 3.4, 0), v)
            link = (oval < 4.6) & (oval > 2.0)
            if i == count - 1:
                link &= (u < 3.0) | (np.abs(v) > 3.4)
                link |= (np.abs(u - 13.0 - v * 0.6) < 1.7) & (np.abs(v - 3.0) < 3.6)
        c.fill(np.roll(link, (2, 1), (0, 1)), 0, "iron")
        c.fill(link, tone(link, 3), "iron")


def runner(spec):
    """O tapete do Rei de Ferro, do portão ao trono, com a coroa no meio da sala e as espadas
    dele antes e depois. O pé leva a franja, e a outra ponta sobe os degraus do trono."""
    c = Canvas((33 * T // 2, 4 * T))
    _away, shine = carpet(c, "wine", spec["seed"] + 420, bar=0, fringes=("bottom",))
    medallion(c, "wine", crown, shine)
    for side in (-1, 1):
        y = c.y - side * 4.5 * T
        spot = np.abs(c.x) + np.abs(y)
        c.fill(spot < 50, 1, "wine")
        c.fill((spot >= 48) & (spot < 50), shine - 1, "gold")
        c.fill((spot >= 42) & (spot < 44), 2, "wine")
        blades, edges, hilts = swords(c.x, y - 2, 27)
        c.fill(np.roll(blades | hilts, (2, 1), (0, 1)), 0, "wine")
        c.fill(blades, np.where(edges, 4, 3), "wine")
        c.fill(hilts, 3, "gold")
    return c.image


def nest(spec):
    """O ninho do caranguejo ancião: a neve do piso batida pelas patas dele, com os furos e os
    riscos de garra em roda, a que ele empurrou para a beira e as espinhas do que comeu. Os tons
    são os do chão firme, porque ali não se escorrega."""
    c, seed = Canvas(ROUND), spec["seed"] + 420
    lumps, fine = c.noise(30, seed, 3), c.noise(9, seed + 1, 3)
    draw = np.random.default_rng(seed)
    bed = c.r + (lumps - 0.5) * 30 < 124
    # A neve batida: lombadas baixas no tom do piso, com o fio de cima na luz, e o que afundou
    # entre elas.
    tread = c.noise(17, seed + 2, 3) + (fine - 0.5) * 0.35
    low = despeckle((tread < np.quantile(tread, 0.36)).astype(int)) == 1
    c.fill(bed, np.where(low, 4, 5), "ice_floor")
    c.fill(bed & ~low & shift(low, 1) & (fine > 0.46), 6, "ice_floor")
    pits, cuts = _tracks(c, draw)
    _press(c, pits & bed, 3)
    _press(c, cuts & bed, 2)
    # A neve empurrada para fora, baixa e falhada, para ninguém a tomar por um muro.
    patch = c.noise(70, seed + 3, 2)
    wide = 13 * np.clip((patch - np.quantile(patch, 0.16)) * 5, 0, 1) + 3 * (fine - 0.5)
    across = (c.r - 134 + (lumps - 0.5) * 22) / np.maximum(wide, 0.1)
    snow = (np.abs(across) < 1) & (wide > 2.5) & (c.r < 155)
    c.fill((shift(snow, 1, 1) | shift(snow, 2, 1) | shift(snow, 3, 2)) & ~snow, 3, "ice_floor")
    height = np.clip(1 - across**2, 0, 1) ** 0.6 + (fine - 0.5) * 0.7
    c.fill(snow, np.clip(np.floor((0.76 + relief(height * 7, 0.20)) * 7), 4, 6), "ice_floor")
    for x, y, turn, size in ((-58, -30, 0.5, 15), (36, 62, -0.7, 13), (66, -44, 2.3, 11)):
        u = (c.x - x) * math.cos(turn) + (c.y - y) * math.sin(turn)
        v = (c.y - y) * math.cos(turn) - (c.x - x) * math.sin(turn)
        fish = _fishbone(u / size, v / size)
        c.fill(shift(fish, 2, 1), 2, "ice_floor")
        c.fill(fish, tone(fish, 4), "bone")
    return c.image


def _tracks(c, draw):
    """O que as patas do caranguejo deixam: os furos das pontas, três de cada lado do caminho em
    roda dele, e os riscos em par das pinças."""
    pits, cuts = np.zeros(c.shape, bool), np.zeros(c.shape, bool)
    steps = 13
    for i in range(steps):
        a, r = i / steps * math.tau + draw.uniform(-0.06, 0.06), 74 + draw.uniform(-5, 5)
        for side in (-1, 1):
            for leg in range(3):
                far = r + side * (20 - 5 * abs(leg - 1)) + draw.uniform(-1.5, 1.5)
                along = a + ((leg - 1) * 9.5 + side * 5) / far
                x, y = c.x - math.cos(along) * far, c.y - math.sin(along) * far
                out = along + (leg - 1) * 0.5 * side
                u, v = x * math.cos(out) + y * math.sin(out), y * math.cos(out) - x * math.sin(out)
                pits |= np.hypot(u / 4.6, v / 2.6) < 1
    for i in range(10):
        a, r = (i + draw.uniform(-0.25, 0.25)) / 10 * math.tau + 0.3, (34, 102)[i % 2] + draw.uniform(-8, 8)
        turn, long = a + math.pi / 2 + draw.uniform(-0.6, 0.6), draw.uniform(14, 21)
        x, y = c.x - math.cos(a) * r, c.y - math.sin(a) * r
        u, v = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
        # Os dois dedos da pinça, que se abrem.
        cuts |= (np.abs(np.abs(v) - 3.6 - u * 0.12) < 2.1 * (1 - np.abs(u) / long)) & (np.abs(u) < long)
    return pits, cuts


def _press(c, mark, index):
    """Marca funda na neve: escura no alto, que faz sombra nela, e com a beira de baixo na luz."""
    c.fill(shift(mark, 1) & ~mark, 6, "ice_floor")
    c.fill(mark, np.where(shift(mark, 1), index + 1, index), "ice_floor")


def _fishbone(x, y):
    """Espinha de peixe, com a cabeça em -1 e o rabo em 1."""
    body = np.sqrt(np.clip(1 - (x / 0.8) ** 2, 0, 1))
    ribs = ((x + np.abs(y) * -0.4 + 4) % 0.30 < 0.13) & (np.abs(y) < body * 0.42) & (np.abs(x) < 0.6)
    head = ((x + 0.92) / 0.34) ** 2 + (y / 0.32) ** 2 < 1
    head &= np.hypot(x + 0.98, y + 0.06) > 0.09
    tail = (x > 0.78) & (x < 1.24) & (np.abs(y) < (x - 0.72) * 0.9) & (np.abs(y) > (x - 1.0) * 0.9)
    return (np.abs(y) < 0.07) & (np.abs(x) < 0.9) | ribs | head | tail


def guard(x, y, size):
    """Cara de cão de orelhas em pé, com y para baixo: a cabeça, as partes claras dela, os
    olhos, o focinho com a boca e os dentes."""
    x, y = x / size, y / size
    side = np.abs(x)
    head = (x / 0.60) ** 2 + ((y + 0.04) / 0.52) ** 2 < 1
    head |= (side < 0.42 - np.clip(y - 0.5, 0, 1) * 0.35) & (y > 0) & (y < 0.90)
    up = np.clip((y + 1.12) / 0.86, 0, 1)
    ear = (y > -1.12) & (y < -0.2) & (side > 0.50 - 0.34 * up) & (side < 0.52 + 0.10 * up)
    inner = (y > -0.80) & (y < -0.46) & (side > 0.52 - 0.18 * up) & (side < 0.51)
    light = inner | (np.hypot(side - 0.24, (y + 0.28) * 1.2) < 0.10)
    light |= (side > 0.13) & (side < 0.44 - np.abs(y - 0.40) * 0.35) & (y > 0.16) & (y < 0.70)
    eyes = (np.abs(y + 0.02 + (side - 0.28) * 0.5) < 0.10) & (np.abs(side - 0.28) < 0.12)
    dark = (side < 0.20) & (y > 0.38) & (y < 0.54)
    fangs = (np.abs(side - 0.24) < 0.055) & (y > 0.72) & (y < 0.90)
    return head | ear, light, eyes, dark, fangs


def three_heads(spec):
    """O mosaico do salão das ruínas: as três cabeças do cão que mora ali, cada uma na sua
    roda, com pedaços que o tempo levou. As cores são lavadas, para o cão de verdade, que é
    preto, se destacar em cima delas. A cara do meio, em que ele dorme, já perdeu a cor: com
    os olhos vermelhos e o focinho laranja das outras duas, ela parecia uma quarta cabeça
    embaixo das patas dele."""
    c, seed = Canvas((ROUND[0], 12 * T)), spec["seed"] + 440
    wheels = ((-186, 6, 90), (186, 6, 90), (0, 0, 126))
    row = np.floor(c.y / 6)
    cells = (row + 60) * 1000 + np.floor((c.x + (row % 2) * 3) / 6) + 200
    radius, wheel = np.full(c.shape, 1e3), np.zeros(c.shape, int)
    for i, (x, y, reach) in enumerate(wheels):
        r = np.hypot(c.x - x, c.y - y)
        inside = r < reach
        radius[inside], wheel[inside] = (reach - r)[inside], i + 1
        ring = (r / 7).astype(int)
        count = np.maximum(6, ring * 6)
        wedge = ((np.arctan2(c.y - y, c.x - x) / math.tau % 1 * count + (ring % 2) * 0.5) % count).astype(int)
        rim = inside & (reach - r < 28)
        cells[rim] = (200000 * (i + 1) + ring * 400 + wedge)[rim]
    middle, tone_of, loose = stones(c, seed, cells, 0.17)
    mostly = lambda mask: middle(mask.astype(float)) > 0.5
    edge = np.minimum(c.shape[1] / 2 - np.abs(c.x), c.shape[0] / 2 - np.abs(c.y))
    # As beiradas se soltam primeiro, e as caras, por último.
    kept = (loose + np.clip(40 - edge, 0, 40) * 0.004 - np.clip(middle(np.minimum(radius, 200)) - 14, 0, 30) * 0.005 * (wheel > 0) < 0) & (edge > 1)
    c.fill(kept, tone_of(4), "moss_floor")
    border = middle(edge)
    c.fill(kept & (border < 7), tone_of(1), "teal")
    c.fill(kept & (border >= 13) & (border < 19), tone_of(2), "brown")
    lozenge = (np.abs((np.abs(c.x) + 12) % 48 - 24) + np.abs(np.abs(c.y) - 122)) < 13
    c.fill(kept & mostly(lozenge) & (wheel == 0), tone_of(2), "teal")
    far = middle(np.minimum(radius, 200))
    c.fill(kept & mostly(wheel > 0), tone_of(4), "slate")
    c.fill(kept & (wheel > 0) & (far < 7), tone_of(1), "teal")
    c.fill(kept & (wheel > 0) & (far >= 7) & (far < 14), tone_of(4), "moss_floor")
    c.fill(kept & (wheel > 0) & (far >= 14) & (far < 21), tone_of(2), "teal")
    # As partes claras, os olhos, a boca e os dentes.
    painted = ((4, "brown"), (2, "red"), (2, "moss_wall"), (4, "bone"))
    faded = ((4, "moss_floor"), (1, "moss_wall"), (2, "moss_wall"), (5, "moss_floor"))
    for (x, y, reach), colors in zip(wheels, (painted, painted, faded)):
        head, *marks = guard(c.x - x, c.y - y - reach * 0.06, reach * 0.71)
        c.fill(kept & mostly(head), tone_of(3), "moss_floor")
        for mark, (index, ramp) in zip(marks, colors):
            c.fill(kept & mostly(mark), tone_of(index), ramp)
    c.fill(kept & ~np.roll(kept, 1, 0), 1, "moss_floor")
    return c.image


def tether(spec):
    """O chão do canil gasto em roda pelo cão de guarda, até onde a corrente deixava, e o
    que sobrou dela na estaca."""
    c, seed = Canvas(ROUND), spec["seed"] + 420
    grain, blot = c.noise(10, seed, 4), c.noise(44, seed + 1, 3)
    far = np.abs(c.r - 128 + (blot - 0.5) * 16) + (grain - 0.5) * 26
    for wide, alpha in ((11, 104), (23, 62)):
        dust(c, far < wide, "kennel_floor", 6, alpha)
    # As unhas, na volta: riscos em arco, de três em três.
    draw = np.random.default_rng(seed)
    for i in range(13):
        start, reach = (i + draw.uniform(-0.3, 0.3)) / 13 * math.tau, draw.uniform(0.09, 0.20)
        lean, first = draw.uniform(-26, 26), draw.uniform(110, 122)
        for k in range(int(draw.integers(3, 5))):
            around = (c.a - start - k * 0.014) % math.tau
            track = first + k * 7 + lean * (around / reach - 0.5) * 0.5
            mark = (around < reach * (1 - 0.14 * k)) & (np.abs(c.r - track) < 1.3 * (1 - around / reach) + 0.4)
            c.fill(np.roll(mark, 1, 0) & ~mark, 5, "kennel_floor")
            c.fill(mark, 1, "kennel_floor")
    # A estaca: chapa de ferro aparafusada, com a argola.
    side = np.maximum(np.maximum(np.abs(c.x), np.abs(c.y)), (np.abs(c.x) + np.abs(c.y)) / 1.42)
    plate = side < 21
    c.fill(np.roll(plate, (3, 1), (0, 1)), 0, "kennel_floor")
    c.fill(side < 22.4, 0, "iron")
    c.fill(plate, tone(plate, 2) + (c.noise(12, seed + 2) > 0.62), "iron")
    bolts = np.hypot(np.abs(c.x) - 13, np.abs(c.y) - 13) < 2.6
    c.fill(np.roll(bolts, (1, 1), (0, 1)), 0, "iron")
    c.fill(bolts, tone(bolts, 4), "iron")
    ring = np.abs(np.hypot(c.x, c.y / 0.9) - 9.4) < 2.0
    c.fill(np.roll(ring, (2, 1), (0, 1)), 0, "iron")
    c.fill(ring, tone(ring, 4), "iron")
    chain(c, [(6, 6), (22, 18), (40, 16), (52, 28), (46, 46), (58, 60), (74, 62)], 1.15)
    return c.image


def mirror(spec):
    """O disco de mármore escuro da mansão, liso para receber a luz dos três vitrais, com
    oito pontas de estrela para fora e uma barra de losangos entre filetes de ouro."""
    c, seed = Canvas(ROUND), spec["seed"] + 410
    veins = np.abs(c.noise(52, seed, 4) - 0.5) < 0.007
    shine = np.where((c.x + c.y) % 64 < 7, 4, 3)
    a = (c.a + math.pi / 8) % (math.pi / 4) - math.pi / 8
    along, across = np.cos(a) * c.r, np.sin(a) * c.r
    reach = (1 - (along - 96) / 58) * 24
    point = (np.abs(across) < reach) & (c.r > 90)
    c.fill((np.abs(across) < reach + 2.2) & (c.r > 90), shine - 1, "gold")
    c.fill(point, np.where(across > 0, 3, 5), "castle_floor")
    c.fill(c.r < 124, 2, "castle_wall")
    for low in (98, 121):
        c.fill((c.r >= low) & (c.r < low + 2.4), shine, "gold")
    turn = (c.a / math.tau * 40) % 1 - 0.5
    lozenge = np.abs(turn) * math.tau / 40 * 110 * 0.8 + np.abs(c.r - 110.5)
    bar = (c.r >= 100.4) & (c.r < 121)
    c.fill(bar, 1, "castle_wall")
    c.fill(bar & (lozenge < 7.4), 3, "castle_wall")
    c.fill(bar & (lozenge < 3.6), 5, "castle_floor")
    # Placas grandes de mármore, em cunha, um tom de diferença entre vizinhas.
    plates = c.r < 98
    slab = np.where(c.r < 46, 20, c.wedges(8, 0.5))
    seam = plates & ((np.abs((c.a / math.tau * 8) % 1 - 0.5) * math.tau / 8 * c.r < 0.7) & (c.r > 46) | (np.abs(c.r - 46) < 0.7))
    c.fill(plates, np.where(slab == 20, 3, 2 + slab % 2) + (veins & plates), "castle_wall")
    c.fill(seam, 1, "castle_wall")
    c.fill((c.r >= 124) & (c.r < 125.4) & ~point, 1, "castle_floor")
    return c.image


def rosette(spec):
    """Calçada redonda diante da fonte: três voltas de lajes com oito patas gravadas, e o
    meio afundado e rachado pelo peso de quem mora ali."""
    c, ramp, seed = Canvas(ROUND), spec["f"], spec["seed"] + 400
    rings = ((0, 42, 1, 0.0), (45, 78, 12, 0.5), (81, 117, 16, 0.5), (120, 144, 30, 0.0))
    labels = np.zeros(c.shape, int)
    for i, (low, high, count, turn) in enumerate(rings):
        labels = np.where((c.r >= low) & (c.r < high), 1 + i * 100 + c.wedges(count, turn), labels)
    height, distance = bevel(labels, 2.4)
    grain = c.noise(8, seed)
    carved = np.zeros(c.shape, bool)
    for i in range(8):
        a = i / 8 * math.tau
        x, y = c.x - math.cos(a) * 99, c.y - math.sin(a) * 99
        # Cada pata aponta para fora.
        out = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        carved |= paw(out[1], -out[0] - 1, 14)
    cracks = np.zeros(c.shape, bool)
    draw = np.random.default_rng(seed)
    for i in range(10):
        heading, x, y = (i + draw.uniform(-0.3, 0.3)) / 10 * math.tau, 0.0, 0.0
        for step in range(int(draw.integers(4, 11))):
            long, turn = draw.uniform(5, 12), heading + draw.uniform(-0.8, 0.8)
            to = x + math.cos(turn) * long, y + math.sin(turn) * long
            along = np.clip(((c.x - x) * (to[0] - x) + (c.y - y) * (to[1] - y)) / long**2, 0, 1)
            cracks |= np.hypot(c.x - x - along * (to[0] - x), c.y - y - along * (to[1] - y)) < 1.0 - 0.05 * step
            x, y = to
    sunk = np.clip(1 - c.r / 42, 0, 1) * 3
    value = np.select([c.r < 43, c.r < 79, c.r < 118], [0.46, 0.51, 0.46], 0.54) + per_label(labels, seed, -0.05, 0.05)
    value += relief(height * 1.7 - carved * 2.2 - cracks * 2.0 - sunk + grain * 1.5, 0.14) + (grain - 0.5) * 0.12
    value -= 0.18 * (distance < 1) + 0.11 * carved + 0.16 * cracks
    inside = c.r < 144
    c.fill(inside & (labels > 0), quantize(value, ramp), ramp)
    c.fill(inside & (labels == 0) | (c.r >= 144) & (c.r < 146), 1, ramp)
    return c.image


def straw(c, x, y, turn, long, index, ramp, dark):
    """Um fio de palha deitado, com a sombra dele no que está embaixo."""
    steps = np.arange(-long / 2, long / 2, 0.5)
    column = np.round(x + np.cos(turn) * steps + (c.shape[1] - 1) / 2).astype(int)
    row = np.round(y + np.sin(turn) * steps + (c.shape[0] - 1) / 2).astype(int)
    for drop, tones, colour in ((1, np.zeros(len(steps), int), dark), (0, index + (np.abs(steps) < long * 0.2), ramp)):
        inside = (column >= 0) & (column < c.shape[1]) & (row + drop >= 0) & (row + drop < c.shape[0])
        c.image[row[inside] + drop, column[inside], :3] = np.array(palette.ramp(colour), np.uint8)[tones[inside]]
        c.image[row[inside] + drop, column[inside], 3] = 255


def swirl(spec):
    """A palha do moinho deitada em redemoinho pelo Espantalho, que gira no meio dela."""
    c, seed = Canvas(ROUND), spec["seed"] + 430
    draw = np.random.default_rng(seed)
    arms, strands = 3, []
    for i in range(2100):
        far = draw.uniform(0.0, 1.0) ** 0.62
        off = draw.normal(0.0, 0.17)
        if i % 9 == 0:
            off = draw.uniform(-1.0, 1.0)
        r = 8 + 142 * far
        a = (draw.integers(arms) + off * (0.42 + 0.30 * (1 - far))) / arms * math.tau + far * 3.4
        lean = a + math.pi / 2 - 0.42 + draw.normal(0.0, 0.16)
        strands.append((abs(off), r, a, lean, draw.uniform(9, 23) * (0.55 + 0.45 * far)))
    for off, r, a, lean, long in sorted(strands, key=lambda s: -s[0] - draw.uniform(0, 0.16)):
        index = int(np.clip(3.5 - off * 6 + draw.normal(0, 0.6), 1, 3))
        straw(c, r * math.cos(a), r * math.sin(a), lean, long, index, "tan", "windmill_floor")
    return c.image


# O piso da sala do chefe é mais claro que o das outras. A peça escura nele saltaria no lugar de
# recuar: ela leva a metade.
LIGHTER = 0.5

ARENAS = {
    "stone": rosette,
    "castle": worn(mirror, LIGHTER),
    "ice": nest,
    "moss": worn(three_heads, LIGHTER),
    "keep": runner,
    "kennel": worn(tether, LIGHTER),
    "windmill": swirl,
}
