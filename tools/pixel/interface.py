"""Peças da interface: botões redondos, molduras que esticam e selo das melhorias. A barra
do alto e o que vai com ela ficam em hud.py. Mesma luz e mesma paleta do resto do jogo."""

import math

import numpy as np

from . import case, font, fx, palette
from .plates import box, disc, grid, layer

PAD_CELL = (54, 54)
FRAME = 48
# Rampa das molduras e dos botões.
UI = "slate"
# A pata do Giorgino vista pela sola, com as almofadas rosa e a coleira no punho. O dedo mais
# comprido é a ponta do ponteiro.
POINTER = """
......kkk...............
.....kwwwk..............
....kwwwwwkkkkk.........
....kwpppwkwwwwk........
...kwwppppwwwwwwk.......
...kwwppppwwwpppwk......
...kwwppprwwwppppkkk....
...kwwwpprlwwppprwwwk...
....kwwllldwwwprlwwwwk..
.kkkkwlldwwwwwllwwpppwk.
kwwwwwwwwwwwwwwwwwppplk.
kwpppwwwwwwPpwwwwwpprlk.
kwpppwwwwPPppppwwwlllk..
kwppprwwwppppppppwllk...
kwwpprwwwpppppppppwlk...
.kwlllwwwpppppppppplk...
.kwwllwwPppppppppprlk...
..kkwwwwppppprrpppplk...
....kwwwwpprrlllpprlk...
.....kwwwwllllllllllk...
......kwwwllllllllgk....
......kpppprrrrrrssk....
......kppprryyrrrssk....
......krpprryorrrssk....
.......krrrrrrrrssk.....
.......kwwwwlllllgk.....
........kkkkkkkkkk......
"""
# A mesma pata deitada, que aponta para a direita as opções de letra pequena do título.
PAW = """
..............kkkk.........
............kkwwwwk........
...........kwwwwwwlk.......
..........kwwwwpppwlk......
........kkwwwwwppprlkkkk...
.kkkkkkkwwwwwwwwprlddwwwkk.
kwwpprswwwPppwwwwlldwwpppwk
kwwpprswwPppppwwwwwwwppppwk
kwwpprswwppppppPpwwwwppprlk
kwwpyyswwwppppppppwwwlllkk.
kwwpyoswwwppppppppplldkk...
kwlrooswwwppppppprrlwwwwkk.
kwlrrsswwppppppprrlwwpppwwk
kwlrrsswwpppprrrllwwwppppwk
kllrrssllwprrllllldwwppprlk
.kkkkkkkwllllllwwprddlllkk.
........kkllllwwppprdkkk...
..........kllllwpprlk......
...........kllllllgk.......
............kkllggk........
..............kkkk.........
"""


# E a das três opções grandes, do tamanho da letra delas, em ovais (centro, raios e giro): a
# palma e os quatro dedos, a almofada do meio e a de cada dedo.
BIG_PAW = (36, 30)
FINGERS = ((16.5, 15.3, 9.8, 10.0, 0), (20.0, 5.6, 5.2, 4.6, 0.5), (28.4, 9.8, 6.2, 4.7, 0.16), (28.6, 20.6, 6.2, 4.7, -0.16), (20.4, 25.0, 5.2, 4.2, -0.5))
PADS = (
    ((16.4, 15.3, 4.6, 5.4, 0), (20.0, 15.3, 4.3, 4.0, 0), (14.0, 11.2, 3.3, 3.2, 0), (14.0, 19.4, 3.3, 3.2, 0)),
    ((21.0, 5.4, 2.7, 2.2, 0.5),),
    ((30.2, 9.7, 3.0, 2.4, 0.1),),
    ((30.4, 20.5, 3.0, 2.4, -0.1),),
    ((21.4, 24.8, 2.7, 2.0, -0.5),),
)


def _put(image, mask, color, alpha=255):
    image[mask, :3] = palette.rgb(color)
    image[mask, 3] = alpha


def pad(kind):
    """Botão redondo do controle com item: ready, held, que é o mesmo apertado, e spent, o véu
    de quando as cargas acabam."""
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
    layer(image, disc(x, y, 23.4, 1.0), UI, 0.56, 2.4, 2.2)
    layer(image, disc(x, y, 19.8, 1.0), UI, 0.14, 4.0, -2.2)
    return image


def pointer(art=POINTER):
    """O ponteiro do mouse, ou a pata que aponta a opção do título."""
    rows = art.split()
    colors = {"k": palette.INK} | dict(zip("dglw", palette.RAMPS["fur"][2:]))
    colors |= dict(zip("srpP", palette.RAMPS["pink"][1:])) | dict(zip("oy", palette.RAMPS["gold"][3:]))
    return fx.dots(fx.blank(len(rows[0]), -(-len(rows) // 3) * 3), rows, colors, 0, 0)


def _ovals(x, y, ovals):
    """O quanto cada ponto está para dentro de cada oval."""
    out = []
    for cx, cy, rx, ry, turn in ovals:
        dx, dy = x - cx, y - cy
        c, s = math.cos(turn), math.sin(turn)
        out.append(1 - np.hypot((dx * c + dy * s) / rx, (dy * c - dx * s) / ry))
    return np.array(out)


def big_paw():
    """A pata que aponta as três opções grandes do título."""
    x, y = fx.grid(*BIG_PAW)
    image = fx.blank(*BIG_PAW)
    fur, pink, gold = palette.RAMPS["fur"], palette.RAMPS["pink"], palette.RAMPS["gold"]
    aside = np.abs(y - 15.3)
    wrist = (x > 1) & (x < 12) & (aside < np.where(x < 2, 6.4, 7.6 - 0.1 * np.maximum(0, 6 - x)))
    # De quem é cada ponto: do dedo, onde ele passa da palma, da palma ou do punho.
    parts = _ovals(x, y, FINGERS)
    owner = np.where(wrist, 0, -1)
    tone = np.select([y < 12, y < 19.5], [5, 4], 3)
    for index, (cx, cy, _rx, ry, _turn) in enumerate(FINGERS):
        mine = (parts[index] > 0) & ((index == 0) | (parts[index] > parts[0]) | (parts[0] <= 0))
        owner[mine] = index + 1
        fall = ((x - cx) * 0.35 + (y - cy) * 0.94) / ry
        tone[mine] = np.select([fall < 0.28, fall < 0.74], [5, 4], 3)[mine]
    body = owner >= 0
    # A dobra entre um dedo e outro, e entre eles e a palma.
    under = np.roll(owner, -1, 0)
    tone[(owner > 0) & (under > 0) & (owner != under)] = 2
    image[body, :3] = np.array([palette.rgb(color) for color in fur], np.uint8)[tone[body]]
    image[body, 3] = 255
    for pad_ovals in PADS:
        mask = _ovals(x, y, pad_ovals).max(0) > 0
        rows, columns = np.nonzero(mask)
        fall = ((x - columns.mean() - 0.5) * 0.35 + (y - rows.mean() - 0.5) * 0.94) / (np.ptp(rows) + 1) * 2
        for part, color in ((mask, pink[3]), (mask & (fall > 0.42), pink[2]), (mask & (fall < -0.5), pink[4])):
            _put(image, part, color)
    collar = body & (x > 3) & (x < 8)
    for part, color in ((collar, pink[3]), (collar & (y > 18.5), pink[2]), (collar & (y < 10.5), pink[4]), (collar & (x > 7), pink[1])):
        _put(image, part, color)
    stud = np.hypot(x - 5.5, aside) < 2.3
    _put(image, stud, gold[3])
    _put(image, stud & (y < 15) & (x < 6), gold[4])
    return fx.outline(image)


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


def badge(label, cell, scale):
    """Selo x2 ou x3 das melhorias, no canto de baixo à direita do ícone."""
    image = fx.blank(cell, cell)
    text = words(label, scale)
    h, w = text.shape[:2]
    x, y = grid(cell, cell)
    cx, cy = cell / 2 - w / 2 - 4, cell / 2 - h / 2 - 5
    layer(image, box(x - cx, y - cy, w / 2 + 2, h / 2 + 2, 3), "red", 0.30, 2.0, 1.2)
    top, left = int(round(cell / 2 + cy - h / 2)), int(round(cell / 2 + cx - w / 2))
    part = image[top : top + h, left : left + w]
    solid = text[..., 3] > 0
    part[solid] = text[solid]
    return image
