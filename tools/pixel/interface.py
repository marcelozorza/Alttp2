"""Peças da interface: botões redondos, molduras que esticam, barra do alto e selo
das melhorias. Mesma luz e mesma paleta do resto do jogo."""

import numpy as np

from . import case, font, fx, palette
from .plates import box, disc, grid, layer

PAD_CELL = (54, 54)
FRAME = 48
# Rampa das molduras e dos botões.
UI = "slate"
# A pata do Giorgino com um dedo esticado e a coleira no punho. A ponta fica no alto.
POINTER = """
....kk............
...kwwk...........
...kwwlk..........
...kwwlk..........
...kwwlkkkk.......
...kwwlkwwlkkk....
...kwwldwwlkwlk...
.kkkwwldwwldwlgk..
kwwkwwwlwwwlwwlgk.
kwwlwwwwwwwwwwlgk.
klwwwwwwwwwwwwlgk.
.kwwwwwwwwwwwllgk.
.klwwwwwwwwwwlgk..
..klwwwwwwwwllgk..
..kglwwwwwwwlgk...
...kglwwwwwllgk...
....klwwwwwlgk....
....krrrpprrsk....
....krrrrrrssk....
....kssssssttk....
.....klwwwlgk.....
.....kllllggk.....
......kkkkkk......
"""
# A mesma pata deitada, que aponta para a direita a opção escolhida do título.
PAW = """
.............kkk........
...........kkwwwk.......
.........kkwwwwwk.......
........kwwwwwwlkkkkkkk.
...kkkkkwwwwwwwwwwwwwwwk
.kkprrkwwwwwwwwwwwwwwwlk
kwwprrkwwwwwwwwwwllllgk.
kwwrrrwwwwwwwwwlddkkkk..
kwwrrrwwwwwwwwwwwwlk....
kwlrrswwwwwwwwwwwwlk....
kwlrrswwwwwwwwwlgggk....
kllrsswwwwwwwwwwdkk.....
.kksssklwwwwwwwwwlk.....
...kkkkllwwwwwwllgk.....
.......kkglllllggk......
.........kkggggkk.......
...........kkkk.........
........................
"""


def _put(image, mask, color, alpha=255):
    image[mask, :3] = palette.rgb(color)
    image[mask, 3] = alpha


def pad(kind):
    """Botão redondo do controle. ready tem item, held é o mesmo apertado, empty não tem
    nada, e spent é o véu de quando as cargas acabam."""
    x, y = grid(*PAD_CELL)
    image = fx.blank(*PAD_CELL)
    if kind == "spent":
        _put(image, disc(x, y, 24.0, 1.0) > 0, palette.BLACK, 150)
        return image
    under = disc(x, y - 1.5, 24.4, 1.0)
    _put(image, under > 0, palette.INK, 210)
    if kind == "held":
        # Ele desce até a sombra, e a borda passa a tomar luz por baixo.
        layer(image, disc(x, y - 2, 23.0, 1.0), UI, 0.40, 2.4, -1.8)
        layer(image, disc(x, y - 2, 19.8, 1.0), UI, 0.08, 4.0, -2.6)
        return image
    if kind == "empty":
        layer(image, disc(x, y, 22.4, 1.0), "iron", 0.20, 2.0, 1.0)
        layer(image, disc(x, y, 19.4, 1.0), "iron", 0.06, 3.0, -1.6, line=False)
        return image
    layer(image, disc(x, y, 23.4, 1.0), UI, 0.56, 2.4, 2.2)
    layer(image, disc(x, y, 19.8, 1.0), UI, 0.14, 4.0, -2.2)
    return image


def pointer(art=POINTER):
    """O ponteiro do mouse, ou a pata que aponta a opção do título."""
    rows = art.split()
    colors = dict(zip("dglw", palette.RAMPS["fur"][2:])) | dict(zip("tsrp", palette.RAMPS["red"][1:])) | {"k": palette.INK}
    return fx.dots(fx.blank(len(rows[0]), -(-len(rows) // 3) * 3), rows, colors, 0, 0)


def panel():
    """Moldura de painel. O meio é liso, para esticar sem marcas."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 6)
    layer(image, out, UI, 0.50, 2.4, 1.8)
    layer(image, out - 3.2, "iron", 0.02, 1.0, 0.0)
    layer(image, out - 4.6, UI, 0.05, 1.0, 0.0, line=False)
    # O fio de sombra desce pelos dois lados até as cantoneiras de baixo.
    inner = (out > 4.6) & (out < 5.6) & (y < 17)
    _put(image, inner, palette.BLACK)
    # Cantoneiras douradas.
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = (x * sx + 23) , (y * sy + 23)
            corner = np.minimum(out + 0.4, 12.5 - np.maximum(cx, cy) + np.minimum(cx, cy) * 0.0)
            arm = np.minimum(corner, 4.4 - np.minimum(cx, cy) + 0.4)
            layer(image, np.where((cx < 14) & (cy < 14), arm, -9), "gold", 0.62, 2.0, 1.6)
    return image


def well():
    """Casa afundada, onde se escreve ou se guarda algo."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 5)
    layer(image, out, UI, 0.34, 2.0, -1.2)
    layer(image, out - 2.2, UI, 0.22, 2.4, -1.4, line=False)
    return image


def focus():
    """Moldura dourada de quem está escolhido, vazada."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 5)
    layer(image, out, "gold", 0.66, 3.0, 2.2)
    hole = out > 3.4
    image[(out > 2.4) & ~hole, :3] = palette.rgb(palette.INK)
    image[hole] = 0
    return image


def choice():
    """Moldura grossa de quem está escolhido na caixa de itens, vazada."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 7)
    layer(image, out, "gold", 0.70, 4.0, 3.0)
    hole = out > 5
    image[(out > 4) & ~hole, :3] = palette.rgb(palette.INK)
    image[hole] = 0
    return image


def lit_cell(full):
    """A divisão escolhida da caixa de itens: a mesma, com o forro um tom mais claro."""
    start, end = case.RAIL, case.RAIL + case.CELL
    image = case.case(full)[start:end, start:end].copy()
    tones = [palette.rgb(color) for color in palette.RAMPS[UI]]
    for dark, light in reversed(list(zip(tones, tones[1:]))):
        image[(image[..., :3] == dark).all(-1), :3] = light
    return image


def button(kind):
    """Botão de menu com relevo. Apertado, desce para dentro da sombra."""
    ramp, tone = {"normal": (UI, 0.30), "pressed": ("gold", 0.36), "off": ("iron", 0.20)}[kind]
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    drop = 3 if kind == "pressed" else 0
    layer(image, box(x, y, 23, 23, 6), ramp, 0.08, 2.0, 0.6)
    face = box(x, y + 2 - drop, 23, 21, 6)
    layer(image, face, ramp, tone, 2.4, 1.9 if kind != "pressed" else -1.4, line=False)
    # Numa quina, a luz ou a sombra dos dois lados se soma e deixava uma lasca.
    side = {"normal": 1, "pressed": 0, "off": -1}[kind]
    image[(face > 0) & (x * side > 12) & (y * side > 10), :3] = image[FRAME // 2, FRAME // 2, :3]
    seam = (face <= 0) & (face > -1.05) & (y > 0) & (box(x, y, 23, 23, 6) > 0)
    _put(image, seam, palette.INK)
    return image


def bar(width=960, height=60):
    """Barra do alto: fundo escuro e um friso na borda de baixo."""
    image = fx.blank(width, height)
    rows = [(0, "#08060c"), (3, palette.INK), (20, "#17151f"), (52, palette.INK)]
    for top, color in rows:
        image[top:, :, :3] = palette.rgb(color)
    image[..., 3] = 255
    # Passagem pontilhada entre uma faixa e outra.
    y, x = np.mgrid[0:height, 0:width]
    dots = (x + y) % 2 == 0
    for top, color in rows[1:3]:
        image[top - 1, dots[top - 1], :3] = palette.rgb(color)
    friso = [(54, UI, 2), (55, UI, 4), (56, UI, 3), (57, UI, 1)]
    for row, ramp, tone in friso:
        image[row, :, :3] = palette.rgb(palette.RAMPS[ramp][tone])
    for cx in range(24, width, 48):
        px, py = np.abs(x - cx), np.abs(y - 55)
        _put(image, px + py <= 5, palette.INK)
        _put(image, px + py <= 4, palette.RAMPS["gold"][2])
        _put(image, (px + py <= 3) & (y <= 55), palette.RAMPS["gold"][4])
        _put(image, (px + py <= 3) & (y > 55), palette.RAMPS["gold"][3])
    image[58:] = (*palette.rgb(palette.INK), 255)
    image[59:, :, 3] = 120
    return image


def tab():
    """Aba pendurada na barra, com os cantos de baixo redondos."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y + 12, 23, 34, 7)
    layer(image, out, UI, 0.46, 2.2, 1.6)
    layer(image, out - 2.6, "iron", 0.02, 1.0, 0.0)
    return image


def words(text, scale=2, color="#fff4b8", reach=1):
    """Texto curto como imagem, na fonte do jogo, só as linhas pintadas."""
    glyphs = [font._shadow(font.enlarged(font.glyph_rows(ch), scale), reach) for ch in text]
    rows = ["".join(g[i] + "." * (scale - reach) for g in glyphs) for i in range(len(glyphs[0]))]
    image = fx.blank(len(rows[0]), len(rows))
    marks = np.array([list(r) for r in rows])
    _put(image, marks == "s", palette.INK)
    _put(image, marks == "#", color)
    painted = np.nonzero(image[..., 3].any(1))[0]
    return image[painted[0] : painted[-1] + 1]


def badge(cell, scale):
    """Selo x2 das melhorias, no canto de baixo à direita do ícone."""
    image = fx.blank(cell, cell)
    text = words("x2", scale)
    h, w = text.shape[:2]
    x, y = grid(cell, cell)
    cx, cy = cell / 2 - w / 2 - 4, cell / 2 - h / 2 - 5
    layer(image, box(x - cx, y - cy, w / 2 + 2, h / 2 + 2, 3), "red", 0.30, 2.0, 1.2)
    top, left = int(round(cell / 2 + cy - h / 2)), int(round(cell / 2 + cx - w / 2))
    part = image[top : top + h, left : left + w]
    solid = text[..., 3] > 0
    part[solid] = text[solid]
    return image
