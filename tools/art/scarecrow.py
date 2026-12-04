"""Espantalho de palha em chamas, o chefe do moinho (dungeon 5), e as chamas
do anel de fogo dele.

Desenho de frente, grande: chapéu de palha pontudo e de aba larga, cabeça de
saco de estopa costurada com um sorriso de pontos, olhos de brasa, camisa de
remendos vermelha presa na trave dos braços, punhos e barra de palha e a vara
de madeira no lugar das pernas. Ele anda aos pulos na vara.

São 8 poses (dois pulos, braços erguidos e pancada, agachado, dois passos da
investida e cansado) em dois estados: aceso (shell), com fogo no chapéu e nas
mãos e os olhos amarelos, enquanto o anel de fogo está em volta, e apagado
(core), chamuscado, com fumaça e os olhos de brasa fraca, quando a ventarola
apagou o anel e a espada acerta. O anel é desenhado pelo código, com as duas
chamas pequenas daqui (scarecrow_flame_1 e _2).

Todos os quadros têm o mesmo tamanho, com a ponta da vara na última linha.

Uso: python3 tools/art/scarecrow.py && python3 tools/pixel_svg.py
"""

from canvas import Canvas

INK = "#1e181e"
DARK = "#0e0b0d"
E0, E1, E2, E3, E4, E5 = "#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"
R0, R1, R2, R3 = "#5e1830", "#9c2338", "#d83a3f", "#f0705c"
O0, O1 = "#c85a1e", "#f08c2e"
Y0, Y1, Y2 = "#d99a1c", "#f7c53a", "#fff1a8"
S2, S3, S4, S5 = "#3a3750", "#55526f", "#7c7b99", "#a9aac2"
G1, G2 = "#1f5a3a", "#2f8a45"
W, H = 88, 118
# Folga no alto para o chapéu e as chamas nas poses em que ele sobe.
OY = 10
CX = 44

# Pose: deslocamento do corpo (para cima é negativo), braços, inclinação da
# cabeça e texto.
POSES = {
    "walk": (0, "out", 0, "pulo 1"),
    "walk_step": (-5, "out_low", 0, "pulo 2, no alto"),
    "slam_windup": (-8, "up", 0, "braços erguidos, preparando a pancada"),
    "slam": (4, "down", 0, "pancada no chão"),
    "charge_windup": (3, "wide", -2, "agachado, preparando a investida"),
    "charge": (-3, "back", 2, "investida, passo 1"),
    "charge_step": (-7, "back", 2, "investida, passo 2"),
    "recover": (2, "down", 4, "cansado, a cabeça caída"),
}


def flame(c, x, y, size, seed):
    """Labareda pequena com a base em (x, y): vermelho por fora, laranja,
    amarelo e o miolo claro."""
    h = size + 3
    for i, (color, shrink) in enumerate([(R2, 0), (O1, 1), (Y1, 2), (Y2, 3)]):
        width = max(1, size - shrink * 2)
        top = y - h + shrink * 2 + (seed + i) % 2
        c.poly([(x - width // 2, y), (x + (seed % 3) - 1, top), (x + width // 2, y)], color)


def straw_tuft(c, x, y, direction, burnt):
    """Punhado de palha saindo do punho, na direção dada (-1 esquerda, 1 direita,
    0 para baixo)."""
    light, mid, dark = (E5, E4, E3) if not burnt else (E3, E2, E1)
    for i, (dx, dy) in enumerate([(3, -2), (4, 0), (4, 2), (2, 3), (3, 1)]):
        if direction == 0:
            dx, dy = dy, abs(dx)
        else:
            dx *= direction
        color = (light, mid, dark)[i % 3]
        c.line(x, y, x + dx, y + dy, color)
        c.px(x + dx, y + dy, light if i % 2 else mid)


def draw(pose, burning):
    dy, arms, tilt, _text = POSES[pose]
    c = Canvas(W, H)
    burnt = not burning
    base = H - 1
    # Vara de madeira, da ponta no chão até a camisa.
    pole_top = OY + 62 + dy
    c.rect(CX - 3, pole_top, 6, base - pole_top + 1, E2)
    c.rect(CX - 3, pole_top, 1, base - pole_top + 1, E3)
    c.rect(CX + 2, pole_top, 1, base - pole_top + 1, E1)
    for y in range(pole_top + 6, base, 9):
        c.px(CX - 1, y, E1)
        c.px(CX, y + 1, E1)
    c.rect(CX - 4, base - 1, 8, 2, E1)
    # Trave dos braços e mãos de palha.
    shoulder = OY + 44 + dy
    if arms == "up":
        ends = [(CX - 30, shoulder - 18), (CX + 30, shoulder - 18)]
    elif arms == "down":
        ends = [(CX - 26, shoulder + 14), (CX + 26, shoulder + 14)]
    elif arms == "wide":
        ends = [(CX - 38, shoulder + 2), (CX + 38, shoulder + 2)]
    elif arms == "back":
        ends = [(CX - 32, shoulder + 8), (CX + 32, shoulder + 8)]
    elif arms == "out_low":
        ends = [(CX - 34, shoulder + 4), (CX + 34, shoulder + 4)]
    else:
        ends = [(CX - 35, shoulder), (CX + 35, shoulder)]
    for side, (ex, ey) in zip((-1, 1), ends):
        sx = CX + side * 8
        for k in range(3):
            c.line(sx, shoulder + k, ex, ey + k, (E3, E2, E1)[k])
        # Manga da camisa até o meio do braço.
        mx, my = (sx + ex) // 2, (shoulder + ey) // 2
        for k in range(5):
            c.line(sx, shoulder - 1 + k, mx, my - 1 + k, R1 if k % 4 else R0)
        c.line(sx, shoulder - 1, mx, my - 1, R2)
        straw_tuft(c, ex, ey + 1, side, burnt)
        if burning:
            flame(c, ex + side, ey - 1, 9, 2 + side)
    # Camisa de remendos.
    top, bottom = shoulder - 4, OY + 76 + dy
    c.poly([(CX - 13, top), (CX + 13, top), (CX + 16, bottom), (CX - 16, bottom)], R1)
    c.line(CX - 13, top, CX - 16, bottom, R2)
    c.line(CX + 13, top, CX + 16, bottom, R0)
    c.rect(CX - 9, top + 6, 7, 6, E2)
    c.frame(CX - 9, top + 6, 7, 6, E1)
    c.rect(CX + 3, top + 15, 8, 7, G2)
    c.frame(CX + 3, top + 15, 8, 7, G1)
    for x, y in [(CX - 8, top + 7), (CX - 4, top + 10), (CX + 5, top + 17), (CX + 9, top + 20)]:
        c.px(x, y, E4)
    # Corda na cintura e a barra de palha.
    c.rect(CX - 15, bottom - 7, 30, 2, E3)
    c.px(CX - 2, bottom - 5, E3)
    c.px(CX + 1, bottom - 4, E3)
    for i, x in enumerate(range(CX - 16, CX + 17, 2)):
        length = 4 + (i * 7) % 5
        color = (E5, E4, E3)[i % 3] if not burnt else (E3, E2, E1)[i % 3]
        c.line(x, bottom, x + (i % 3) - 1, bottom + length, color)
    # Cabeça de saco de estopa, um pouco inclinada.
    hx, hy = CX + tilt, OY + 30 + dy + abs(tilt) // 2
    c.ellipse(hx, hy, 13, 12, E4 if not burnt else E3)
    c.ellipse(hx - 3, hy - 4, 7, 5, E5 if not burnt else E4)
    for y in range(hy - 9, hy + 10, 3):
        c.px(hx + 10, y, E3 if not burnt else E2)
    # Amarra do saco no pescoço.
    c.rect(hx - 6, hy + 10, 12, 2, E2)
    c.rect(hx - 7, hy + 12, 14, 2, E4 if not burnt else E3)
    # Sombra da aba sobre a testa.
    c.ellipse(hx, hy - 8, 12, 3, E2 if not burnt else E1)
    # Olhos de brasa, fundos e enviesados, e o sorriso costurado de orelha a
    # orelha.
    eye = Y2 if burning else R2
    eye_mid = Y1 if burning else R1
    eye_rim = O1 if burning else R0
    for side, ex in ((-1, hx - 4), (1, hx + 4)):
        c.poly([(ex - 4 * side, hy - 5), (ex + 3 * side, hy - 2), (ex + 2 * side, hy + 2), (ex - 3 * side, hy + 1)], DARK)
        c.rect(min(ex - side, ex + side), hy - 1, 3, 2, eye_mid)
        c.px(ex, hy - 1, eye)
        c.px(ex + side * 2, hy, eye_rim)
    mouth = [(hx - 10, hy + 3), (hx - 6, hy + 7), (hx - 2, hy + 6), (hx + 2, hy + 8), (hx + 6, hy + 6), (hx + 10, hy + 2)]
    for (xa, ya), (xb, yb) in zip(mouth, mouth[1:]):
        c.line(xa, ya, xb, yb, DARK)
        c.line(xa, ya + 1, xb, yb + 1, DARK)
    for x, y in mouth[1:-1]:
        c.line(x, y - 2, x, y + 3, INK)
    # Chapéu de palha: aba larga e copa pontuda, torta.
    brim_y = hy - 9
    c.ellipse(hx, brim_y, 20, 4, E3 if not burnt else E2)
    c.ellipse(hx - 2, brim_y - 1, 17, 2.5, E4 if not burnt else E3)
    crown = [(hx - 10, brim_y - 1), (hx + 9, brim_y - 1), (hx + 6, brim_y - 12), (hx + 13, brim_y - 19), (hx - 2, brim_y - 15)]
    c.poly(crown, E4 if not burnt else E3)
    c.line(hx - 10, brim_y - 1, hx - 2, brim_y - 15, E5 if not burnt else E4)
    c.rect(hx - 9, brim_y - 4, 18, 2, R1)
    for x in range(hx - 18, hx + 19, 4):
        c.px(x, brim_y + 3, E2 if not burnt else E1)
    if burning:
        flame(c, hx + 11, brim_y - 16, 11, 1)
        flame(c, hx - 4, brim_y - 13, 7, 0)
        flame(c, hx + 15, brim_y + 1, 5, 2)
    else:
        # Chamuscado: manchas pretas e a fumaça subindo da copa.
        for x, y in [(hx + 2, brim_y - 9), (hx - 14, brim_y + 1), (CX - 11, bottom - 12), (CX + 8, top + 4)]:
            c.rect(x, y, 3, 2, INK)
        for i, (x, y) in enumerate([(hx + 12, brim_y - 22), (hx + 9, brim_y - 26), (hx + 13, brim_y - 30)]):
            c.ellipse(x, y, 2.5 + i * 0.5, 2, S4 if i % 2 else S5)
    c.outline(INK)
    return c


def ring_flame(frame):
    """Labareda do anel de fogo, 12 por 18, em dois quadros."""
    c = Canvas(12, 18)
    flame(c, 6, 17, 11, frame)
    flame(c, 3 + frame * 5, 17, 5, frame + 1)
    c.outline(INK)
    return c


def main():
    states = {"shell": (True, "aceso, com fogo no chapéu e nas mãos"), "core": (False, "apagado e chamuscado")}
    for state, (burning, text) in states.items():
        for pose, (_dy, _arms, _tilt, pose_text) in POSES.items():
            draw(pose, burning).save(
                "scarecrow_%s_%s" % (state, pose),
                "Espantalho de palha, %s: %s.\nGerado por tools/art/scarecrow.py." % (text, pose_text),
            )
    for frame in (0, 1):
        ring_flame(frame).save(
            "scarecrow_flame_%d" % (frame + 1),
            "Labareda do anel de fogo do espantalho, quadro %d.\nGerado por tools/art/scarecrow.py." % (frame + 1),
        )


if __name__ == "__main__":
    main()
