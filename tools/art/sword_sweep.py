"""A espada da varredura (pedido de Marcelo em 2026-12-04): a lâmina mais
grossa que gira à frente do Giorgino a cada golpe.

Quatro quadros, um a cada 22,5 graus de um quarto de volta, com a lâmina
apontando para a direita (0) e girando no sentido do relógio na tela (22,5,
45 e 67,5 graus, para baixo). O jogo gira o quadro em múltiplos de 90 graus
para as outras direções, o que não borra a pixel art, e assim cobre as 16
direções da volta inteira (player/sword.gd).

Cada quadro é um quadrado de 88 pixels com o punho no centro, no canto entre
os pixels (44, 44): é o ponto que o jogo põe na pata do Giorgino. A lâmina
tem 36 pixels, uma vez e meia a de 24 do golpe antigo, e 6 de largura, o
dobro da antiga (3), com a quina clara de um lado, o sulco no meio e a
sombra do outro. A guarda e o pomo são dourados e o cabo é de couro, nas
cores da espada pintada nos quadros do Giorgino.

Uso: python3 tools/art/sword_sweep.py && python3 tools/pixel_svg.py
"""

import math

from canvas import Canvas

SIZE = 88
PIVOT = SIZE / 2
INK = "#1e181e"
GOLD, GOLD_LIGHT = "#d99a1c", "#fff1a8"
LEATHER = "#8a5a3c"
EDGE, STEEL, GROOVE, SHADE = "#ffffff", "#d6d8e6", "#a9aac2", "#8d8798"

# Medidas ao longo da espada, em pixels a partir do punho.
POMMEL = (-6.0, -4.0)
GRIP = (-4.0, 2.0)
GUARD = (2.0, 5.0)
BLADE = (5.0, 41.0)
TIP = 7.0
HALF_BLADE = 3.0
HALF_GRIP = 1.5
HALF_GUARD = 5.5


def color_at(u, v):
    """Cor do ponto (u ao longo da espada, v de lado), ou None fora dela."""
    if POMMEL[0] <= u < POMMEL[1] and abs(v) <= 2.0:
        return GOLD
    if GRIP[0] <= u < GRIP[1] and abs(v) <= HALF_GRIP:
        return LEATHER
    if GUARD[0] <= u < GUARD[1] and abs(v) <= HALF_GUARD:
        return GOLD_LIGHT if v < -2.0 else GOLD
    if BLADE[0] <= u < BLADE[1]:
        half = HALF_BLADE * min(1.0, (BLADE[1] - u) / TIP)
        if abs(v) > half:
            return None
        if v < -1.5:
            return EDGE
        if v < -0.5:
            return STEEL
        if v < 0.5:
            return GROOVE
        if v < 1.5:
            return STEEL
        return SHADE
    return None


def frame(degrees):
    angle = math.radians(degrees)
    cos, sin = math.cos(angle), math.sin(angle)
    canvas = Canvas(SIZE, SIZE)
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = x + 0.5 - PIVOT, y + 0.5 - PIVOT
            # Volta o ponto para a espada deitada, apontando para a direita.
            u = dx * cos + dy * sin
            v = -dx * sin + dy * cos
            color = color_at(u, v)
            if color:
                canvas.px(x, y, color)
    canvas.outline(INK)
    return canvas


def main():
    for index in range(4):
        degrees = index * 22.5
        shown = f"{degrees:g}".replace(".", ",")
        frame(degrees).save(
            f"sword_sweep_{index}",
            f"Espada da varredura a {shown} graus, gerada por tools/art/sword_sweep.py (2026-12-04).",
        )


if __name__ == "__main__":
    main()
