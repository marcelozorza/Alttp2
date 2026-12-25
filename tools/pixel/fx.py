"""Efeitos em duas dimensões: chama, rastro, nuvem, clarão. Cada função devolve
uma imagem RGBA só com cores da paleta. Sem contorno, porque luz não tem."""

import math

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from . import palette


def grid(width, height):
    """Centro de cada pixel."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    return x + 0.5, y + 0.5


def blank(width, height):
    return np.zeros((height, width, 4), np.uint8)


def dots(image, rows, colors, left, top):
    """Desenho em texto por cima de outro: cada letra é um pixel com a cor dela, e o
    ponto é vazio."""
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter != ".":
                image[top + y, left + x] = (*palette.rgb(colors[letter]), 255)
    return image


def ease(value, low, high):
    """De 0 a 1 entre low e high, com a chegada e a saída suaves."""
    u = np.clip((value - low) / (high - low), 0, 1)
    return u * u * (3 - 2 * u)


def levels(value, ramp, cuts, tones, alphas=None):
    """Pinta por faixas: acima de cuts[i] usa o tom tones[i] da rampa."""
    out = np.zeros(value.shape + (4,), np.uint8)
    colors = palette.ramp(ramp)
    for i, (cut, tone) in enumerate(zip(cuts, tones)):
        mask = value > cut
        out[mask, :3] = palette.rgb(tone) if isinstance(tone, str) else colors[tone]
        out[mask, 3] = 255 if alphas is None else alphas[i]
    return out


def over(below, above):
    """Põe um desenho sobre outro, com transparência."""
    a = above[..., 3:4].astype(np.float32) / 255
    b = below[..., 3:4].astype(np.float32) / 255
    alpha = a + b * (1 - a)
    color = np.where(alpha > 0, (above[..., :3] * a + below[..., :3] * b * (1 - a)) / np.maximum(alpha, 1e-6), 0)
    out = np.zeros_like(below)
    out[..., :3] = np.rint(color)
    out[..., 3] = np.rint(alpha[..., 0] * 255)
    return out


# As faixas de calor de uma chama, da beira para o miolo, e o tom de cada uma na rampa. A
# vela queima clara: quase toda creme e ouro, com um fio de laranja na beira.
BLAZE = ((0.0, 0.24, 0.46, 0.68, 0.86), (1, 2, 3, 4, 5))
CANDLE = ((0.0, 0.17, 0.74), (3, 4, 5))
# No vento, o que sobe sai em pé da base e se deita mais quanto mais alto está.
BOW = 1.4


def swept(lean, height):
    """Quanto cresce, de cada lado, o quadro do que o vento deita."""
    return int(math.ceil(abs(lean) * height))


def flame(width, height, t, ramp="fire", seed=0.0, base=0.84, fat=0.36, lean=0.0, sparks=2, wild=1.0, heat=BLAZE):
    """Chama que sobe e se desmancha, com a ponta logo abaixo do alto do quadro. t de 0
    a 1 fecha o laço. lean é o vento: com 1, a ponta vai para a direita tanto quanto a chama
    sobe, e com -1, para a esquerda. Deitada, o quadro cresce dos dois lados para ela caber."""
    room = swept(lean, height)
    x, y = grid(width + 2 * room, height)
    x = x - room
    floor = height * base
    h = (floor - y) / (floor - 1.5)
    turn = t * math.tau
    sway = (
        np.sin(turn + h * 4.2 + seed) * 0.10 + np.sin(turn * 2 - h * 7.0 + seed * 1.7) * 0.05
    ) * np.clip(h, 0, 1) * width * wild
    up = np.clip(h, 0, 1)
    center = width / 2 + sway + lean * up**BOW * floor
    body = np.sqrt(np.clip(1 - ((up - 0.22) / 0.80) ** 2, 0, 1)) * np.clip(1.18 - up, 0, 1) ** 0.75
    lick = 1 + 0.22 * np.sin(turn * 2 + up * 11 + seed * 2.3) * up
    half = np.maximum(width * fat * body * lick, 0.01)
    below = np.clip((y - floor) / (height - floor + 1e-6), 0, 1)
    half = np.where(y > floor, width * fat * 0.92 * np.sqrt(np.clip(1 - below**2, 0, 1)) + 0.01, half)
    side = np.abs(x - center) / half
    value = (1 - side**2) * (1.05 - up * 0.62)
    value[(half < 0.6)] = -1
    out = levels(value, ramp, *heat)
    colors = palette.ramp(ramp)
    for i in range(sparks):
        phase = (t + i / max(1, sparks) + seed * 0.37) % 1.0
        sx = room + width / 2 + math.sin(phase * 5 + i * 2.4 + seed) * width * 0.26 + lean * phase**BOW * floor
        sy = floor * (0.55 - phase * 0.55)
        px, py = int(sx), int(sy)
        if 0 <= px < out.shape[1] and 0 <= py < height and out[py, px, 3] == 0:
            out[py, px] = (*colors[4 if phase < 0.5 else 3], 255)
            if phase < 0.4 and py + 1 < height and out[py + 1, px, 3] == 0:
                out[py + 1, px] = (*colors[3], 255)
    return out


def slash(size, center, grip, angle, clockwise, streaks, light=None, taper=0.8, reach=75.0, ramp="steel", samples=3):
    """Rastro de um golpe: riscos opacos que nascem na lâmina e afinam para trás, com o chão
    à vista entre eles. A lâmina é a reta que vai de grip, onde está a pata, ao ponto do
    alcance no ângulo dela, em graus na tela, no sentido do relógio.

    Cada risco traz a distância do eixo à beira de fora dele, na lâmina e no fim, a
    grossura na lâmina, de quantos a quantos graus atrás dela ele vai e o quanto ele já
    nasce escuro. O que não começa na lâmina é um pedaço solto, fino nas duas pontas. taper
    diz quão depressa os riscos afinam. light é a luz que estica a lâmina até o alcance: a
    que distância da pata ela começa, a meia largura ali e a de perto da ponta, que é
    afiada."""
    width, height = size
    y, x = (np.mgrid[0 : height * samples, 0 : width * samples] + 0.5) / samples
    x, y = x - center[0], y - center[1]
    r = np.hypot(x, y)
    end = reach * np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    along = end - np.array(grip, float)
    length = float(np.linalg.norm(along))
    along /= length
    # O ângulo da reta da lâmina a cada distância do eixo, e o quanto o ponto está atrás dela.
    inward = float(end @ along)
    step = inward - np.sqrt(np.clip(inward**2 - reach**2 + r**2, 0, None))
    edge = np.degrees(np.arctan2(end[1] - along[1] * step, end[0] - along[0] * step))
    behind = (edge - np.degrees(np.arctan2(y, x))) * (1 if clockwise else -1)
    behind = (behind + 60.0) % 360.0 - 60.0
    tone = np.full(r.shape, -1.0)
    fade = max([23.0, *(0.42 * streak[4] for streak in streaks)])
    for i, (outer, far, thick, start, stop, *look) in enumerate(streaks):
        u = (behind - start) / (stop - start)
        rim = outer + (far - outer) * np.clip(u, 0, 1) ** 0.8
        if start <= 0 and outer >= reach:
            # Junto da lâmina o rastro fica mais curto, e a ponta dela aparece.
            rim -= 11.0 * np.clip(1 - behind / 15.0, 0, 1) ** 1.6
        body = thick * np.clip(1 - u, 0, 1) ** taper
        if start > 0:
            body = thick * np.clip(u / 0.3, 0, 1) ** 0.6 * np.clip((1 - u) / 0.7, 0, 1) ** taper
        # Um fio comprido e liso parece traço de compasso: no fim, o risco se parte, em
        # pedaços cada vez menores.
        wave = np.sin(behind * 0.37 + i * 2.1) + 0.7 * np.sin(behind * 0.21 + i * 1.3)
        whole = wave > 0.9 - 1.3 * body
        body = np.maximum(body, 1.2)
        inside = (u >= 0) & (u <= 1) & (r <= rim) & (r > rim - body) & whole
        # Na cauda, a beira de dentro escurece mais: ela aparece até no gelo claro.
        old = np.clip(behind / fade, 0, 1.2)
        shade = (look[0] if look else 0.0) + behind / fade + (1.3 + 1.2 * old) * np.clip((rim - r) / body, 0, 1)
        tone = np.where(inside, np.maximum(tone, 5.0 - np.floor(np.clip(shade, 0, 4))), tone)
    if light:
        begin, base, tip = light
        out = (x - grip[0]) * along[0] + (y - grip[1]) * along[1]
        side = np.abs((x - grip[0]) * along[1] - (y - grip[1]) * along[0])
        share = np.clip((out - begin) / (length - begin), 0, 1)
        sharp = np.clip((length - out) / 15.0, 0, 1) ** 0.85 * np.clip(0.4 + (out - begin) / 7.0, 0, 1)
        half = np.maximum((base + (tip - base) * share) * sharp, 0.55)
        tone = np.where((out >= begin) & (out <= length) & (side <= half), 5.0, tone)
    blocks = tone.reshape(height, samples, width, samples).transpose(0, 2, 1, 3).reshape(height, width, -1)
    full = blocks >= 0
    count = full.sum(axis=2)
    mean = np.where(full, blocks, 0).sum(axis=2) / np.maximum(count, 1)
    image = blank(width, height)
    solid = count * 2 >= samples * samples
    image[solid, :3] = np.array(palette.ramp(ramp), np.uint8)[np.rint(mean[solid]).astype(int)]
    image[solid, 3] = 255
    return image


def wisp(width, height, t, ramp="iron", puffs=7, lean=0.0):
    """Fio de fumaça que não para de subir: os gomos nascem miúdos na base, engordam,
    balançam e se soltam no alto. Com t em 1, cada um chegou ao lugar do seguinte. lean é o
    vento, como em flame. Esticado e liso, o fio parecia uma pena no chapéu: o vento o rasga em
    gomos grandes e pequenos, que correm três lugares por volta, o passo em que o padrão deles
    se repete."""
    room = swept(lean, height)
    torn = min(1.0, abs(lean))
    puffs = round(puffs * (1 + abs(lean)))
    step = 1 + round(2 * torn)
    balls = []
    for i in range(1 - step, puffs):
        u = (i + step * t) / puffs
        if not 0 <= u <= 1:
            continue
        kick = torn * math.cos(math.tau * i / 3 + 0.5) * min(1.0, 2 * u)
        sway = math.sin(u * 6.6 - t * math.tau) * (0.03 + 0.20 * u)
        fat = min(1.0, 0.22 + u * 1.9) * min(1.0, (1.0 - u) * 2.6 + 0.02) * (1 + 0.6 * kick)
        across = room + width * (0.5 + sway) + lean * u**BOW * height
        balls.append((across, height * (0.97 - 0.86 * u - 0.16 * kick), width * 0.20 * fat + 0.5))
    mask, light, _thick = cloud(width + 2 * room, height, balls, 9, rough=0.06, merge=1.3)
    return paint(mask, 0.42 + 0.62 * light, ramp)


def soft_shadow(width, height, alphas=(46, 78, 104), color=palette.INK):
    """Mancha oval de três faixas."""
    x, y = grid(width, height)
    d = np.hypot((x - width / 2) / (width / 2), (y - height / 2) / (height / 2))
    out = blank(width, height)
    out[..., :3] = palette.rgb(color)
    for limit, alpha in zip((1.0, 0.82, 0.60), alphas):
        out[d < limit, 3] = alpha
    return out


def placed(image, cell, base=0):
    """Encosta o desenho no meio da base do quadro."""
    w, h = cell
    out = np.zeros((h, w, 4), np.uint8)
    ih, iw = image.shape[:2]
    left, top = (w - iw) // 2, h - base - ih
    crop = max(0, -top)
    out[top + crop : top + ih, left : left + iw] = image[crop:]
    return out


def outline(image, color=palette.INK):
    """Contorno de um pixel em volta do que está pintado."""
    solid = image[..., 3] > 0
    edge = np.zeros_like(solid)
    edge[1:] |= solid[:-1]
    edge[:-1] |= solid[1:]
    edge[:, 1:] |= solid[:, :-1]
    edge[:, :-1] |= solid[:, 1:]
    out = image.copy()
    out[edge & ~solid] = (*palette.rgb(color), 255)
    return out


def rim(image, color):
    """Filete de um pixel por fora do desenho. O vão no meio dele não ganha filete."""
    regions, _ = ndimage.label(np.pad(image[..., 3] == 0, 1, constant_values=True))
    outside = (regions == regions[0, 0])[1:-1, 1:-1]
    return np.where(outside[..., None], outline(image, color), image)


def backlight(image, behind, color, reach=4, strength=0.8):
    """Contraluz: por dentro do contorno, a borda do desenho recebe a cor da luz que
    está atrás dele, que entra mais fundo aqui e menos ali, como em pelo ou folha.
    behind é o quanto cada ponto do fundo brilha, de 0 a 1."""
    solid = image[..., 3] > 0
    height, width = solid.shape
    edge = reach + 1
    wide = np.pad(solid, edge)
    glare = np.pad(np.where(solid, 0.0, behind), edge)

    def beside(mask, down, across):
        return mask[edge + down : edge + down + height, edge + across : edge + across + width]

    inner = solid & beside(wide, 1, 0) & beside(wide, -1, 0) & beside(wide, 0, 1) & beside(wide, 0, -1)
    deep = 1 + (reach - 1) * (0.5 + 0.5 * noise(width, height, 9, 7))
    gain = np.zeros(solid.shape)
    for away in range(2, reach + 1):
        fall = strength * np.clip(1 - (away - 2) / deep, 0, 1)
        for down, across in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            gain = np.maximum(gain, fall * beside(glare, down * away, across * away))
    out = image.copy()
    mix = gain[inner][:, None]
    out[inner, :3] = np.round(image[inner, :3] * (1 - mix) + np.array(palette.rgb(color)) * mix)
    return out


def thread(image, root, middle, tip, colors):
    """Um fio de um pixel, como um bigode: a curva da raiz até a ponta, que sai na direção
    do meio. As cores vão da raiz para a ponta."""
    t = np.linspace(0, 1, 160)[:, None]
    curve = np.round((1 - t) ** 2 * root + 2 * t * (1 - t) * middle + t**2 * tip).astype(int)
    path = []
    for point in curve:
        # O canto da escada sai, senão engrossa o fio.
        if len(path) > 1 and np.abs(point - path[-2]).max() == 1:
            path.pop()
        if not path or (point != path[-1]).any():
            path.append(point)
    for i, (x, y) in enumerate(path):
        if 0 <= y < image.shape[0] and 0 <= x < image.shape[1]:
            image[y, x] = (*palette.rgb(colors[i * len(colors) // len(path)]), 255)


def blobs(width, height, items, rim=None):
    """Bolas macias pintadas da de trás para a da frente: poeira, fumaça, fogo,
    gosma. Cada item é (x, y, raio, rampa, escuro, claro). A luz vem de cima, à
    esquerda, e o tom vai de escuro a claro, em fração da rampa. rim pinta a
    borda do conjunto, no tom mais escuro da rampa ou na cor dada."""
    x, y = grid(width, height)
    out = blank(width, height)
    for bx, by, r, ramp, low, high in items:
        if r <= 0.6:
            continue
        dx, dy = (x - bx) / r, (y - by) / r
        d = dx * dx + dy * dy
        inside = d < 1
        z = np.sqrt(np.clip(1 - d, 0, 1))
        light = np.clip(-0.50 * dx - 0.66 * dy + 0.56 * z, -0.2, 1)
        colors = np.array(palette.ramp(ramp), np.uint8)
        tone = np.clip((low + (high - low) * light) * len(colors), 0, len(colors) - 1).astype(int)
        out[inside, :3] = colors[tone[inside]]
        out[inside, 3] = 255
    if rim:
        out = outline(out, rim)
    return out


def scatter(count, seed):
    """Números de 0 a 1 que não mudam de uma montagem para outra."""
    return np.random.default_rng(seed).random((count, 4))


def noise(width, height, scale, seed):
    """Ruído suave de -1 a 1."""
    rng = np.random.default_rng(seed)
    grid_h, grid_w = int(height / scale) + 3, int(width / scale) + 3
    values = rng.random((grid_h, grid_w)) * 2 - 1
    x, y = grid(width, height)
    x, y = x / scale, y / scale
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    top = values[iy, ix] * (1 - fx) + values[iy, ix + 1] * fx
    low = values[iy + 1, ix] * (1 - fx) + values[iy + 1, ix + 1] * fx
    return top * (1 - fy) + low * fy


def cloud(width, height, balls, seed, rough=0.12, worn=0.0, merge=2.4, bites=(), frayed=0.0):
    """Massa de nuvem: bolas (x, y, raio) fundidas numa superfície só, com um
    pouco de ruído. worn de 0 a 1 abre buracos até sobrar nada. bites traz uma
    mordida (x, y, raio) por bola, que só come o gomo dela, e frayed é o quanto a beira
    dela sai torta. Devolve a máscara, a luz de 0 a 1 e a espessura."""
    x, y = grid(width, height)
    largest = max([b[2] for b in balls] + [1.0])
    grain = noise(width, height, max(3.0, largest * 0.55), seed) + 0.5 * noise(width, height, max(2.0, largest * 0.25), seed + 1)
    edge = np.full((height, width), -1e3)
    total = np.zeros((height, width))
    eaten = np.zeros((height, width), bool)
    for i, (bx, by, r) in enumerate(balls):
        if r > 0.8:
            d = np.hypot(x - bx, y - by)
            if bites:
                ax, ay, a = bites[i]
                eaten = np.where(r - d > edge, np.hypot(x - ax, y - ay) < a + grain * r * frayed, eaten)
            edge = np.maximum(edge, r - d)
            total += np.exp(np.minimum(np.sqrt(np.clip(r * r - d * d, 0, None)), 60) / merge) - 1
    inside = edge + grain * largest * rough
    dome = merge * np.log(total + 1) + grain * largest * rough
    mask = (inside > 0) & ~eaten
    if worn > 0:
        holes = noise(width, height, max(3.0, largest * 0.6), seed + 2) * 0.5 + 0.5
        mask &= holes + np.clip(inside / largest, 0, 1) * 0.6 > worn * 1.25
    gy, gx = np.gradient(dome)
    light = np.clip((0.46 * gx + 0.64 * gy + 0.62) / np.sqrt(gx * gx + gy * gy + 1.0), 0, 1)
    return mask, light, np.clip(inside / largest, 0, 1)


def bite(x, y, r, gone, dx, dy):
    """Mordida que esvazia o gomo (x, y, r) de uma nuvem: entra pelo lado
    (dx, dy) e, com gone em 1, só sobra um fio do outro lado."""
    reach = r * (1.6 - 1.42 * gone)
    return x + dx * reach, y + dy * reach, r * (0.5 + 0.7 * gone)


def lobes(t, center, count, seed, near, far, big, rise, slow=0.74, flat=0.86, shut=0.16):
    """Gomos de uma nuvem que estoura, a forma de toda fumaça e poeira do jogo: saem em
    tamanhos e ritmos diferentes, e cada um se esvazia por dentro até virar um fio. near é a
    distância do meio de onde eles saem, far e big são a menor e a maior corrida e o menor
    e o maior raio, rise é quanto sobem, slow é quanto do caminho falta no primeiro quadro,
    flat achata a roda, e shut é até quando o primeiro gomo fica inteiro. Devolve as bolas e
    as mordidas de cloud."""
    out = 1 - slow * (1 - t) ** 2.2
    balls, bites = [], []
    for i, (a, b, d, e) in enumerate(scatter(count, seed)):
        angle = (i + a * 0.7) / count * math.tau
        ax, ay = math.cos(angle), math.sin(angle)
        reach = near + (far[0] + (far[1] - far[0]) * b) * out
        r = (big[0] + (big[1] - big[0]) * d) * min(1.0, 0.66 + 1.4 * t) * (1 - 0.30 * t)
        x, y = center[0] + ax * reach, center[1] + ay * reach * flat - rise * t * (0.4 + e)
        gone = min(1.0, max(0.0, (t - shut - 0.24 * e) / (0.94 - shut - 0.24 * e)))
        balls.append((x, y, r))
        bites.append(bite(x, y + r * 0.25 * gone, r, gone, -ax, -ay))
    return balls, bites


def paint(mask, tone, ramp, rim=None):
    """Pinta a máscara com a rampa. tone vai de 0 a 1."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    out = np.zeros(mask.shape + (4,), np.uint8)
    index = np.clip(tone * len(colors), 0, len(colors) - 1).astype(int)
    out[mask, :3] = colors[index[mask]]
    out[mask, 3] = 255
    return outline(out, rim) if rim else out


def puff_balls(size, t, seed, count, spread, big, flat=0.8, rise=0.0, center=None):
    """Bolas de uma nuvem que estoura do centro, incha e sobe."""
    width, height = size
    cx, cy = center or (width / 2, height / 2)
    reach = min(width, height) / 2
    out = 1 - (1 - t) ** 2.6
    balls = [(cx, cy - rise * reach * t * 0.5, reach * big * (1.25 - t * 0.9))]
    for i, (a, b, c, d) in enumerate(scatter(count, seed)):
        angle = (i + a * 0.7) / count * math.tau
        far = reach * spread * out * (0.55 + 0.45 * b)
        r = reach * big * (0.55 + 0.5 * c) * (0.55 + 0.45 * out)
        lift = rise * reach * t * (0.5 + d)
        balls.append((cx + math.cos(angle) * far, cy + math.sin(angle) * far * flat - lift, r))
    return balls


def puff(size, t, seed, ramp, count=9, spread=0.62, big=0.32, low=0.25, high=1.0, flat=0.8, rise=0.0, center=None, rim=None):
    """Nuvem de poeira: estoura, incha e se desfaz em buracos."""
    balls = puff_balls(size, t, seed, count, spread, big, flat, rise, center)
    mask, light, _thick = cloud(*size, balls, seed, worn=max(0.0, (t - 0.38) / 0.62) ** 1.2)
    return paint(mask, low + (high - low) * light, ramp, rim)


def spark(out, x, y, size, color):
    """Brilho em cruz, de um pixel no meio e pontas que afinam."""
    h, w = out.shape[:2]
    x, y, size = int(x), int(y), int(size)
    for d in range(-size, size + 1):
        for px, py in ((x + d, y), (x, y + d)):
            if 0 <= px < w and 0 <= py < h:
                out[py, px] = (*palette.rgb(color), 255)
    return out


def shard(size, ramp, radius, arms=0):
    """Lasca de gema: um losango de duas faces, com a de cima na luz. O contorno, no tom escuro
    dela, a separa do gelo claro e do chão escuro. arms são as pontas de quem brilha."""
    out = blank(size, size)
    # O sétimo tom das rampas longas é quase branco, e a lasca perderia a cor dela.
    tones = palette.ramp(ramp)[:6]
    y, x = np.mgrid[0:size, 0:size] - size // 2
    far = np.abs(x) + np.abs(y)
    if arms:
        cross = ((x == 0) | (y == 0)) & (far <= arms)
        out[cross] = (*tones[-3], 255)
        out[cross & (far <= arms - 2)] = (*tones[-2], 255)
    out[far <= radius + 1] = (*tones[1], 255)
    # As pequenas são as que já esfriam.
    bright, dark = (tones[-1], tones[-3]) if radius > 2 else (tones[-2], tones[-4])
    out[far <= radius] = (*dark, 255)
    out[(far <= radius) & (x + y <= 0)] = (*bright, 255)
    if radius > 3:
        core = far <= radius - 3 if arms else np.abs(x + 1) + np.abs(y + 1) <= 1
        out[core] = (*palette.rgb(palette.WHITE), 255)
    return out


def disc(width, height, radius, color, center=None, flat=1.0, alpha=255):
    x, y = grid(width, height)
    cx, cy = center or (width / 2, height / 2)
    out = blank(width, height)
    out[np.hypot(x - cx, (y - cy) / flat) < radius] = (*palette.rgb(color), alpha)
    return out


def ring(width, height, radius, thick, color, flat=1.0, dashes=0, turn=0.0, fill=0.5, alpha=255):
    """Anel, inteiro ou tracejado, com turn girando os traços."""
    x, y = grid(width, height)
    dx, dy = x - width / 2, (y - height / 2) / flat
    mask = np.abs(np.hypot(dx, dy) - radius) < thick / 2
    if dashes:
        mask &= ((np.arctan2(dy, dx) / math.tau * dashes + turn) % 1.0) < fill
    out = blank(width, height)
    out[mask] = (*palette.rgb(color), alpha)
    return out


def pool_edge(width, height, balls, seed, rough):
    """O quanto cada ponto está para dentro da borda de uma poça: bolas fundidas numa
    mancha só. Fora dela, é negativo."""
    x, y = grid(width, height)
    largest = max(b[2] for b in balls)
    edge = np.full((height, width), -1e3)
    for bx, by, r in balls:
        d = r - np.hypot(x - bx, y - by)
        k = largest * 0.35
        h = np.clip(k - np.abs(edge - d), 0, None) / k
        edge = np.maximum(edge, d) + h * h * k * 0.25
    return edge + noise(width, height, max(4.0, largest * 0.45), seed) * largest * rough


def pool(width, height, balls, seed, ramp, depth, rough, low, high, shine):
    """Poça grossa no chão, com a borda abaulada. shine é a cor do reflexo no alto."""
    largest = max(b[2] for b in balls)
    edge = pool_edge(width, height, balls, seed, rough)
    mask = edge > 0
    dome = depth * (1 - (1 - np.clip(edge / depth, 0, 1)) ** 2) + noise(width, height, max(4.0, largest * 0.4), seed + 1) * 0.8
    gy, gx = np.gradient(dome)
    light = np.clip((0.50 * gx + 0.62 * gy + 0.56) / np.sqrt(gx * gx + gy * gy + 1.0), 0, 1)
    out = paint(mask, low + (high - low) * light, ramp)
    out[mask & (edge < 1.5), :3] = palette.rgb(palette.RAMPS[ramp][0])
    spots = noise(width, height, max(4.0, largest * 0.3), seed + 2)
    out[mask & (edge > depth * 0.55) & (edge < depth * 1.1) & (light > 0.62) & (spots > 0.12), :3] = palette.rgb(shine)
    return out


def walk_rim(mask):
    """O contorno de uma mancha inteira, sem furos: para cada ponto da imagem, a fração
    da volta em que está o ponto da borda mais perto dele, e o tamanho da volta."""
    ways = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
    y, x = next(zip(*np.nonzero(mask)))
    start, spot, way = (x, y), (x, y), 0
    path = [start]
    while True:
        for turn in range(8):
            way_now = (way + 6 + turn) % 8
            dx, dy = ways[way_now]
            nx, ny = spot[0] + dx, spot[1] + dy
            if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx]:
                spot, way = (nx, ny), way_now
                break
        if spot == start:
            break
        path.append(spot)
    points = np.array(path, float)
    steps = np.hypot(*(np.roll(points, -1, axis=0) - points).T)
    along = np.concatenate([[0.0], np.cumsum(steps)[:-1]])
    gx, gy = grid(mask.shape[1], mask.shape[0])
    _far, near = cKDTree(points + 0.5).query(np.stack([gx.ravel(), gy.ravel()], axis=1))
    return (along[near] / steps.sum()).reshape(mask.shape), steps.sum()


def pool_aim(whole, grown, t, edge, fill, dash=12.0):
    """Aviso de uma poça que vai se abrir: a borda dela tracejada, que corre, e a poça
    crescendo transparente por dentro. whole e grown são as manchas inteiras."""
    grown = grown & whole
    out = blank(whole.shape[1], whole.shape[0])
    out[whole] = (*palette.rgb(fill), 52)
    out[grown] = (*palette.rgb(fill), 118)
    out[grown & (ndimage.distance_transform_edt(grown) < 2.2)] = (*palette.rgb(edge), 190)
    along, length = walk_rim(whole)
    phase = (along * max(1, round(length / dash / 2)) - t * 3) % 1.0
    ring = np.abs(ndimage.distance_transform_edt(whole) - 3.0)
    out[whole & (ring < 2.5) & (phase < 0.68)] = (*palette.rgb(palette.INK), 255)
    out[whole & (ring < 1.2) & (phase > 0.06) & (phase < 0.62)] = (*palette.rgb(edge), 255)
    return out


def square_aim(side, t, edge, fill, dash=12.0, corner=12.0):
    """Aviso de área no chão: moldura tracejada que corre, e um quadrado que
    cresce do centro até tomar a área no fim da contagem."""
    x, y = grid(side, side)
    dx, dy = np.abs(x - side / 2), np.abs(y - side / 2)

    def box(half):
        r = min(corner, half)
        qx, qy = dx - half + r, dy - half + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    out = blank(side, side)
    half = side / 2 - 1.0
    out[box(half) < 0] = (*palette.rgb(fill), 52)
    grown = half * t
    if grown > 2:
        out[box(grown) < 0] = (*palette.rgb(fill), 118)
        out[np.abs(box(grown - 1)) < 1] = (*palette.rgb(edge), 190)
    # Distância percorrida na moldura, no sentido do relógio.
    top = dx * 0 + np.where(dy >= dx, np.where(y < side / 2, x, side * 3 - x), np.where(x > side / 2, side + y, side * 4 - y))
    dashes = max(1, round(side * 4 / dash / 2))
    phase = (top / (side * 4) * dashes - t * 3) % 1.0
    ring = np.abs(box(half - 1.5))
    out[(ring < 2.5) & (phase < 0.68)] = (*palette.rgb(palette.INK), 255)
    out[(ring < 1.2) & (phase > 0.06) & (phase < 0.62)] = (*palette.rgb(edge), 255)
    return out
