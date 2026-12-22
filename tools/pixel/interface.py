"""Peças da interface: corações, botões redondos, molduras que esticam, barra
do alto e selo das melhorias. Mesma luz e mesma paleta do resto do jogo."""

import numpy as np

from . import font, fx, palette
from .plates import box, disc, grid, layer

HEART_CELL = (27, 27)
PAD_CELL = (54, 54)
FRAME = 48
# Rampa das molduras e dos botões.
UI = "slate"


def _put(image, mask, color, alpha=255):
    image[mask, :3] = palette.rgb(color)
    image[mask, 3] = alpha


def _heart_edge(x, y, r):
    """Quanto o ponto está para dentro de um coração de lóbulos de raio r."""
    side = np.abs(x)
    lobe = r - np.hypot(side - r * 0.86, y + r * 0.62)
    # Do lóbulo à ponta, pela reta que encosta no círculo.
    flank = (r * 1.72 - y * 0.98 - side * 1.0) * 0.71
    body = np.minimum(flank, np.minimum(y + r * 0.62, (r * 1.75 - side)))
    return np.maximum(lobe, body)


def heart_shape(cell, r, ramp="red", shine=True):
    """Coração roliço, com brilho no lóbulo da esquerda."""
    width, height = cell
    x, y = grid(width, height)
    y = y + r * 0.02
    d = _heart_edge(x, y, r)
    image = fx.blank(width, height)
    _put(image, (d <= 0) & (d > -1.05), palette.INK)
    side = np.abs(x)
    # Em cima, cada lóbulo é uma bola. Embaixo, o corpo é um só.
    apart = np.clip((r * 0.35 - y) / (r * 0.9), 0, 1)
    nx, ny = (side - r * 0.80) * np.sign(x) * apart + x * 0.55 * (1 - apart), y + r * 0.55
    round_x, round_y = nx / (r * 1.1), ny / (r * 1.5)
    light = 0.56 - 0.30 * round_x - 0.42 * round_y - 0.34 * np.clip(1 - d / (r * 0.34), 0, 1) * (round_x + round_y > -0.35)
    if not shine:
        light = np.where(d < 1.4, 0.55, 0.22) - 0.10 * round_y
    colors = np.array(palette.ramp(ramp), np.uint8)
    tone = np.clip((light * len(colors)).astype(int), 1, len(colors) - 2)
    image[d > 0, :3] = colors[tone[d > 0]]
    image[d > 0, 3] = 255
    if shine:
        spot = np.hypot((x + r * 0.98) / 1.25, y + r * 0.86) < r * 0.30
        _put(image, spot & (d > 1), "#fffdf6")
    return image


def heart(points):
    """Coração de dois pontos de vida: cheio, pela metade e vazio."""
    full = heart_shape(HEART_CELL, 6.4)
    if points == 2:
        return full
    empty = heart_shape(HEART_CELL, 6.4, "iron", False)
    if points == 1:
        half = HEART_CELL[0] // 2
        empty[:, : half + 1] = full[:, : half + 1]
        ink = full[:, half, 3] > 0
        empty[ink, half, :3] = palette.rgb(palette.RAMPS["red"][1])
        empty[ink & (full[:, half, 0] < 60), half, :3] = palette.rgb(palette.INK)
    return empty


def pad(kind):
    """Botão redondo do controle. ready tem item, empty não, e spent é o véu de
    quando as cargas acabam."""
    x, y = grid(*PAD_CELL)
    image = fx.blank(*PAD_CELL)
    if kind == "spent":
        _put(image, disc(x, y, 24.0, 1.0) > 0, palette.BLACK, 150)
        return image
    under = disc(x, y - 1.5, 24.4, 1.0)
    _put(image, under > 0, palette.INK, 210)
    if kind == "empty":
        layer(image, disc(x, y, 22.4, 1.0), "iron", 0.20, 2.0, 1.0)
        layer(image, disc(x, y, 19.4, 1.0), "iron", 0.06, 3.0, -1.6, line=False)
        return image
    layer(image, disc(x, y, 23.4, 1.0), UI, 0.56, 2.4, 2.2)
    layer(image, disc(x, y, 19.8, 1.0), UI, 0.14, 4.0, -2.2)
    return image


def panel():
    """Moldura de painel. O meio é liso, para esticar sem marcas."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 6)
    layer(image, out, UI, 0.50, 2.4, 1.8)
    layer(image, out - 3.2, "iron", 0.02, 1.0, 0.0)
    layer(image, out - 4.6, UI, 0.05, 1.0, 0.0, line=False)
    inner = (out > 4.6) & (out < 5.6) & (y < 0)
    _put(image, inner, palette.BLACK)
    # Cantoneiras douradas.
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = (x * sx + 23) , (y * sy + 23)
            corner = np.minimum(out + 0.4, 12.5 - np.maximum(cx, cy) + np.minimum(cx, cy) * 0.0)
            arm = np.minimum(corner, 4.4 - np.minimum(cx, cy) + 0.4)
            layer(image, np.where((cx < 14) & (cy < 14), arm, -9), "gold", 0.62, 2.0, 1.6)
    return image


def well(kind="item"):
    """Casa do menu de itens: afundada, com item, ou escura, sem nada."""
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    out = box(x, y, 23, 23, 5)
    tone = 0.34 if kind == "item" else 0.17
    layer(image, out, UI, tone, 2.0, -1.2)
    layer(image, out - 2.2, UI, 0.22 if kind == "item" else 0.03, 2.4, -1.4, line=False)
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


def button(kind):
    """Botão de menu com relevo. Apertado, desce para dentro da sombra."""
    ramp, tone = {"normal": (UI, 0.30), "hover": (UI, 0.38), "pressed": ("gold", 0.36), "off": ("iron", 0.20)}[kind]
    x, y = grid(FRAME, FRAME)
    image = fx.blank(FRAME, FRAME)
    drop = 3 if kind == "pressed" else 0
    layer(image, box(x, y, 23, 23, 6), ramp, 0.08, 2.0, 0.6)
    face = box(x, y + 2 - drop, 23, 21, 6)
    layer(image, face, ramp, tone, 2.4, 1.9 if kind != "pressed" else -1.4, line=False)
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
    grow = {1: list, 2: font.scale2x, 3: font.scale3x}[scale]
    glyphs = [font._shadow(grow(font.glyph_rows(ch)), reach) for ch in text]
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
