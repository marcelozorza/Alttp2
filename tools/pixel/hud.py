"""O que fica por cima do jogo o tempo todo, na madeira da caixa de itens: a barra do
alto, os rebaixos da vida e do relógio, a aba das chaves, o pergaminho do minimapa, as
tachas das cargas e a aba do lembrete do Select. Também a medalha do voo, que marca o
tempo de bater as orelhas."""

import numpy as np
from scipy import ndimage

from . import fx, interface, palette
from .ground import despeckle, fbm, quantize, relief
from .plates import box, disc, grid, layer

FRAME = 48
WOOD = "wood"
# Uma carga, e a aba do lembrete do Select, com o meio do ícone dela.
CHARGE = 9
HINT, HINT_ICON = (114, 30), 17
# A medalha do voo, com a folga dos raios em volta, e até onde a luz vai antes de a batida
# valer. Ela só chega ao alto no tempo exato, no meio da janela.
MEDAL = 48
VALID = 0.8
# A pata gravada nela, pequena demais para sair da conta.
MARK = """
..##..##..
..##..##..
##......##
##.####.##
..######..
.########.
.########.
..##..##..
"""
BAR = (960, 60)
# A última linha da viga, antes do fio escuro de baixo, e o meio das tábuas.
BEAM, MIDDLE = 56, 27.5
# Grossura da régua de cima e da de baixo.
TOP_RAIL, LOW_RAIL = 6, 8
# O minimapa no maior tamanho, com a margem em volta das salas.
PAPER = (168, 108)
# Emendas das tábuas, a partir do meio da tela, para cada lado.
JOINTS = (124, 312)


def _grain(shape, seed, across=20, along=6):
    """Veio deitado: riscos finos e compridos, que ondulam pouco."""
    height, width = shape
    y, x = np.mgrid[0:height, 0:width].astype(float)
    bend = (fbm(shape, (2, max(2, width // 120)), seed + 3, 2) - 0.5) * 16
    fine = fbm((height * 3, width), (across * 3, along), seed, 2)
    rows = np.clip(y + bend + height, 0, height * 3 - 1).astype(int)
    return fine[rows, x.astype(int)] - 0.5


def _paint(image, value, mask, ramp=WOOD):
    """Pinta com os tons de uma rampa, de 0 a 1, onde mask vale."""
    colors = np.array(palette.ramp(ramp), np.uint8)
    index = despeckle(np.clip((value * len(colors)).astype(int), 0, len(colors) - 1))
    image[mask, :3] = colors[index][mask]
    image[mask, 3] = 255


def _bone(x, y, half, fat=2.6, knob=4.4):
    """Osso deitado, pela distância à borda dele."""
    return np.maximum(box(x, y, half, fat, 2.0), disc(np.abs(x) - half, np.abs(y) - knob * 0.72, knob, 1.0))


def _paw(x, y, size):
    """Pata de cachorro, pela distância à borda dela."""
    toes = [disc(np.abs(x) - tx * size, (y - ty * size) / 1.3, r * size, 1.0) for tx, ty, r in ((0.78, -0.12, 0.23), (0.29, -0.52, 0.24))]
    return np.max([disc(x / 1.18, y - 0.36 * size, 0.46 * size, 0.86), *toes], axis=0)


def bar():
    """A barra do alto: uma viga com duas réguas, tábuas emendadas entre elas e, no meio da
    tela, uma pata e dois ossos entalhados."""
    width, height = BAR
    image = fx.blank(width, height)
    y, x = np.mgrid[0:height, 0:width].astype(float)
    across, down = x - (width - 1) / 2, y - MIDDLE
    side = np.abs(across)
    low = BEAM - LOW_RAIL + 1
    rail = (y < TOP_RAIL) | (y >= low)
    rise = np.where(y < TOP_RAIL, np.minimum(y + 1, TOP_RAIL - y), np.minimum(y - low + 1, BEAM + 1 - y))
    tall = np.where(rail, np.clip(rise / 2.4, 0, 1) * 2.0, 0.0)
    value = np.where(rail, 0.38, 0.29)
    value += np.where(rail, _grain((height, width), 31, 12, 14), _grain((height, width), 32)) * 0.42
    # Na sombra da régua de cima.
    value -= np.where(rail, 0, np.clip(1 - (y - TOP_RAIL) / 5, 0, 1) * 0.12)
    groove = (y == TOP_RAIL) | (y == low - 1)
    # As emendas, cada uma presa por uma chave em rabo de andorinha.
    shapes = []
    for at in JOINTS:
        off = np.abs(side - at)
        groove |= ~rail & (off < 0.6)
        shapes.append(np.minimum(3.0 + off * 0.62 - np.abs(down), 9.5 - off))
    # O entalhe do meio.
    ring = disc(across, down, 18.4, 1.0)
    shapes += [np.minimum(ring, 3.0 - ring), _paw(across, down + 1.0, 11.5), _bone(side - 56, down, 23)]
    shapes.append(5.5 - np.abs(side - 95) * 0.62 - np.abs(down))
    for shape in shapes:
        inside = shape > 0
        tall += np.clip(shape / 1.8, 0, 1) * 1.8
        value = np.where(inside, 0.40 + (value - 0.29) * 0.5, value)
        groove |= ndimage.binary_dilation(inside) & ~inside
    value += relief(tall, 0.21, False)
    value[groove] = 0.02
    _paint(image, value, y <= BEAM)
    image[BEAM + 1 :] = (*palette.rgb(palette.INK), 255)
    image[-1, :, 3] = 120
    _brass(image, x, y, side)
    return image


def _brass(image, x, y, side):
    """As cantoneiras das pontas e as tachas da régua de baixo."""
    end = np.minimum(x, BAR[0] - 1 - x)
    for away in (end + y, end + BEAM - y):
        layer(image, np.where(y <= BEAM, (14.5 - away) * 0.72, -9), "gold", 0.54, 2.2, 1.8)
    for at in range(0, 460, 48):
        layer(image, disc(side - at, y - BEAM + LOW_RAIL / 2 - 0.5, 2.8, 1.0), "gold", 0.62, 1.8, 1.5)


def slot():
    """Rebaixo na madeira, onde ficam os corações e o relógio. O meio é liso, para esticar."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 7)
    layer(image, out, WOOD, 0.26, 3.0, -2.6)
    _hollow(image, out - 3.0, x, y)
    return image


def _hollow(image, deep, x, y):
    """O fundo do rebaixo. A beira de cima e a da esquerda fazem sombra nele, e a luz pega
    na curva de baixo."""
    layer(image, deep, "slate", 0.05, 2.0, 0.0)
    inside = deep > 0
    colors = np.array([palette.rgb(palette.BLACK), palette.rgb(palette.INK), *palette.ramp("slate")], np.uint8)
    # Quanto o ponto está longe da beira que faz sombra, com a passagem pontilhada.
    away = np.minimum(y - y[inside].min(), (x - x[inside].min()) * 1.6)
    tone = np.where(away < 2, 0, np.where(away < 5, 1, 2))
    tone[(away >= 5) & (away < 6) & ((x + y) % 2 == 0)] = 1
    lift = y[inside].max() - y
    tone[(lift < 8) & (tone == 2)] = 3
    tone[(lift >= 8) & (lift < 9) & ((x + y) % 2 == 0) & (tone == 2)] = 3
    tone[(deep <= 1.2) & (y > 7) & ((x > 0) | (lift < 3))] = 4
    image[inside, :3] = colors[tone][inside]


def paper(ramp="paper", seed=5):
    """O pergaminho do minimapa, no maior tamanho que ele tem. O jogo corta as quatro quinas
    dele no tamanho do mapa de cada dungeon, e elas se encontram nas dobras do papel. Nas
    dungeons escuras ele está na sombra, na rampa clay e um tom abaixo. As manchas dele são
    quase da cor do fundo: com o tom seguinte da rampa, ele virava pano camuflado."""
    width, height = PAPER
    y, x = np.mgrid[0:height, 0:width].astype(float)
    shape = (height, width)
    inner = np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y))
    deep = inner - fbm(shape, (12, 18), seed, 2) * 5.0 + 0.6
    for along, across, at in ((x, y, 31), (y, x, 22), (x, height - 1 - y, 127), (y, width - 1 - x, 71), (x, height - 1 - y, 24), (x, y, 140)):
        deep = np.minimum(deep, np.abs(along - at) * 1.1 + across - 4.2)
    # Mais escuro que o da tela de mapa, para não ser a coisa mais clara da sala.
    value = (0.55 if ramp == "paper" else 0.41) + (fbm(shape, (4, 6), seed + 1, 3) - 0.5) * 0.30
    # A borda é mais escura, queimada de tempo.
    value -= 0.26 * np.clip(1 - deep / 9, 0, 1) ** 1.6
    value[inner == 6] -= 0.13
    colors = palette.ramp(ramp)
    if ramp == "clay":
        colors[3] = palette.rgb("#77574a")
    index = quantize(np.clip(value, 0.02, 0.80), ramp, 1)
    image = fx.blank(width, height)
    inside = deep > 0
    image[inside, :3] = np.array(colors, np.uint8)[index][inside]
    image[inside, 3] = 255
    under = np.zeros_like(inside)
    under[2:] = inside[:-2]
    edge = inside & ~ndimage.binary_erosion(inside, border_value=1)
    image[edge, :3] = colors[1]
    image[under & ~inside] = (*colors[0], 255)
    return image


def tab():
    """A aba das chaves, pendurada na barra: a mesma madeira em volta de um rebaixo. As
    duas primeiras linhas são o fio escuro da barra."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y + 12, 23, 34, 8)
    layer(image, out, WOOD, 0.40, 2.6, 2.0)
    _hollow(image, box(x, y + 11, 17.5, 28.5, 5), x, y)
    for side in (-1, 1):
        near = (23 - x * side) + (22 - y)
        layer(image, np.minimum(out, (13 - near) * 0.72), "gold", 0.54, 2.0, 1.6)
    # A sombra da barra, por cima de tudo.
    image[:2] = np.where(image[:2, :, 3:] > 0, (*palette.rgb(palette.INK), 255), 0)
    return image


def empty_pad():
    """Botão sem item: o aro, mais apagado que o dos outros, e no fundo a pata bordada das
    divisões vazias da caixa."""
    x, y = grid(*interface.PAD_CELL)
    image = fx.blank(*interface.PAD_CELL)
    image[disc(x, y - 1.5, 24.4, 1.0) > 0] = (*palette.rgb(palette.INK), 210)
    layer(image, disc(x, y, 23.4, 1.0), "slate", 0.36, 2.4, 1.8)
    pad = disc(x, y, 19.8, 1.0)
    layer(image, pad, "slate", 0.10, 4.0, -1.6)
    turn = np.arctan2(y, x) / (2 * np.pi) * 40
    colors = palette.ramp("slate")
    image[(pad > 2.4) & (pad <= 3.4) & (turn % 1 < 0.55), :3] = colors[1]
    image[_paw(x, y + 1.0, 11.0) > 0, :3] = colors[2]
    return image


def charge(kind):
    """Uma carga de item: a tacha de ouro, a que acabou de voltar, em branco, e o furo que
    sobra da que se gastou."""
    x, y = grid(CHARGE, CHARGE)
    image = fx.blank(CHARGE, CHARGE)
    head = disc(x, y, 3.35, 1.0)
    layer(image, head, "iron", 0.0, 1.0, 0.0)
    inside = head > 0
    if kind == "spent":
        image[inside & (head <= 0.9), :3] = palette.ramp("iron")[2]
        return image
    # Em três tons: a sombra embaixo à direita, o corpo e o brilho.
    shade, body, shine = ("#b97322", "#fbd45e", "#fff4b8") if kind == "full" else ("#fbd45e", "#fff4b8", "#ffffff")
    image[inside, :3] = palette.rgb(body)
    image[inside & (x + y > 1.5) & (head < 1.6), :3] = palette.rgb(shade)
    image[np.hypot(x + 1, y + 1) < 1.1, :3] = palette.rgb(shine)
    return image


def hint(glow):
    """A aba do lembrete do Select: madeira com um rebaixo, onde o jogo escreve o texto e
    põe o ícone. glow, de 0 a 1, é a luz que se acende atrás do ícone."""
    width, height = HINT
    x, y = grid(width, height)
    image = fx.blank(width, height)
    layer(image, box(x, y, width / 2 - 1, height / 2 - 1, 6), WOOD, 0.40, 2.4, 1.9)
    hollow = box(x, y, width / 2 - 5, height / 2 - 5, 4)
    _hollow(image, hollow, x, y)
    spot = np.hypot(x + width / 2 - HINT_ICON, y)
    lit = np.floor(glow * 4.4 - spot / 7.0).astype(int)
    colors = np.array(palette.ramp("gold"), np.uint8)
    halo = (hollow > 0) & (lit >= 0) & (glow > 0)
    image[halo, :3] = colors[np.clip(lit, 0, 3)][halo]
    return image


def medal(level, rays=0.0, mood="calm"):
    """A medalha da coleira, que marca o ritmo do voo: o fundo dela se enche de luz de baixo
    para cima, até level, de 0 a 1. rays é o comprimento dos raios em volta, em pixels. mood
    é calm, open, na janela, struck, no acerto, e missed, no erro."""
    x, y = grid(MEDAL, MEDAL)
    image = fx.blank(MEDAL, MEDAL)
    ramp = "red" if mood == "missed" else "gold"
    colors = palette.ramp(ramp)
    r = 12.4 if mood in ("open", "struck") else 11.4
    loop = np.minimum(disc(x, y + r + 1.6, 3.6, 1.0), 2.2 - disc(x, y + r + 1.6, 3.6, 1.0))
    layer(image, loop, ramp, 0.60, 1.4, 1.2)
    layer(image, disc(x, y, r, 1.0), ramp, 0.86 if mood == "open" else 0.56, 2.6, 2.0)
    face = disc(x, y, r - 2.9, 1.0)
    layer(image, face, ramp, 0.05, 2.0, 0.0)
    inside, half = face > 0, r - 2.9
    mark = np.array([[dot == "#" for dot in row] for row in MARK.split()])
    paw = np.zeros_like(inside)
    paw[MEDAL // 2 - 4 : MEDAL // 2 + 4, MEDAL // 2 - 5 : MEDAL // 2 + 5] = mark & (mood != "missed")
    image[paw, :3] = colors[1]
    # A luz: a beira branca, uma faixa clara e o ouro no fundo.
    under = y - (half - 2 * half * level)
    lit = inside & (under > 0) & (level > 0)
    image[lit, :3] = colors[3 if mood == "missed" else 4]
    if mood != "missed":
        image[lit & (under < 5), :3] = colors[5]
        image[lit & (under < 1.2), :3] = palette.rgb(palette.WHITE)
    image[lit & paw, :3] = colors[3]
    # Dois cortes no aro dizem de que altura em diante a batida vale.
    notch = (np.abs(y - (half - 2 * half * VALID)) < 0.8) & (disc(x, y, r, 1.0) > 0) & ~inside & (np.abs(x) > 5)
    image[notch, :3] = palette.rgb(palette.INK)
    if mood == "struck":
        image[disc(x, y, r, 1.0) > 0, :3] = colors[5]
        image[inside, :3] = palette.rgb(palette.WHITE)
        image[paw, :3] = colors[4]
    if mood == "missed":
        cross = inside & (np.abs(np.abs(x) - np.abs(y)) < 1.6) & (np.abs(x) < 6)
        image[cross, :3] = colors[5]
    return fx.over(_rays(x, y, r, rays), image) if rays > 0 else image


def _rays(x, y, r, reach):
    """Oito pontas de luz que saem de trás de um disco, com contorno, para se ler em
    qualquer piso."""
    away = ((np.arctan2(y, x) / (np.pi / 4) + 0.5) % 1 - 0.5) * np.pi / 4
    along, across = np.hypot(x, y) * np.cos(away), np.abs(np.hypot(x, y) * np.sin(away))
    share = (along - r) / (reach + 1.5)
    ray = fx.blank(*x.shape[::-1])
    body = (share <= 1) & (across < 3.0 * (1 - share)) & (along > r - 3)
    ray[body] = (*palette.ramp("gold")[4], 255)
    ray[body & (across < 1.0)] = (*palette.ramp("gold")[5], 255)
    return fx.outline(ray)
