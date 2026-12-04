"""Gárgula, o chefe da Torre suspensa (dungeon 6), desenhada por programa em
2026-12-04. Arte provisória, mas no tamanho e no peso dos outros chefes.

Uma estátua de pedra cinza com chifres, orelhas pontudas, olhos vermelhos,
presas, garras e asas de morcego com as membranas na pedra escura. Vista de
frente, como o caranguejo e o cérbero, e simétrica: cada quadro desenha a
metade esquerda e espelha. Os quadros têm todos 112 por 88, com os pés na
mesma linha:

- gargoyle_fly_1 e gargoyle_fly_2: voando, asas no alto e embaixo.
- gargoyle_dive: o mergulho, asas para trás e garras à frente.
- gargoyle_perch: pousada, asas fechadas, agachada. É quando apanha.
- gargoyle_windup: o aviso do mergulho e a decolagem, asas abertas.

Uso, da raiz: python3 tools/art/gargoyle.py && python3 tools/pixel_svg.py
"""

from canvas import Canvas

W, H = 112, 88
MID = W // 2
INK = "#1e181e"
DARK = "#262335"
S2, S3, S4, S5, S6 = "#3a3750", "#55526f", "#7c7b99", "#a9aac2", "#d6d8e6"
MEMBRANE, MEMBRANE_LIGHT = "#2e1a4f", "#55308f"
EYE, EYE_LIGHT = "#d83a3f", "#fff1a8"
FANG = "#f4f1ea"
CLAW = "#1b1926"


def mirror(c):
    """Copia a metade esquerda para a direita."""
    for y in range(c.h):
        for x in range(MID):
            c.p[y][W - 1 - x] = c.p[y][x]


def wing(c, tip_y, spread, folded=False):
    """Asa esquerda: o braço ósseo do ombro até a ponta e a membrana em
    gomos até o corpo, com os dedos marcados."""
    shoulder = (MID - 14, 34)
    if folded:
        tip = (MID - 22, 4)
        c.poly([shoulder, (MID - 30, 18), tip, (MID - 18, 14), (MID - 12, 44)], MEMBRANE)
        c.line(shoulder[0], shoulder[1], tip[0], tip[1], S3)
        c.line(shoulder[0] - 1, shoulder[1], tip[0] - 1, tip[1], S4)
        c.line(MID - 26, 24, MID - 16, 50, MEMBRANE_LIGHT)
        return
    tip = (MID - spread, tip_y)
    elbow = ((shoulder[0] + tip[0]) // 2, min(shoulder[1], tip_y) - 6)
    # Membrana: do braço ao corpo, com a borda de baixo recortada.
    fingers = [
        (tip[0] + 2, tip[1] + 22),
        (tip[0] + spread // 3, tip[1] + 26),
        (tip[0] + spread // 2 + 4, tip[1] + 30),
    ]
    points = [shoulder, elbow, tip]
    for i, f in enumerate(fingers):
        points.append((f[0] - 3, f[1] - 6 + i))
        points.append(f)
    points.append((MID - 12, 52))
    c.poly(points, MEMBRANE)
    for f in fingers:
        c.line(elbow[0], elbow[1], f[0], f[1], S2)
    c.line(shoulder[0], shoulder[1], elbow[0], elbow[1], S4)
    c.line(elbow[0], elbow[1], tip[0], tip[1], S4)
    c.line(shoulder[0], shoulder[1] + 1, elbow[0], elbow[1] + 1, S3)
    c.line(elbow[0], elbow[1] + 1, tip[0], tip[1] + 1, S3)
    c.rect(tip[0] - 1, tip[1] - 2, 2, 3, CLAW)
    c.line(MID - 24, 40, elbow[0] + 6, elbow[1] + 10, MEMBRANE_LIGHT)


def body(c, crouch):
    """Tronco, cabeça com chifres e orelhas, braços e pernas."""
    top = 20 + crouch
    # Pernas agachadas e pés com garras.
    c.ellipse(MID - 10, 66, 8, 9, S3)
    c.ellipse(MID - 11, 64, 6, 7, S4)
    c.rect(MID - 18, 76, 11, 6, S3)
    c.rect(MID - 18, 76, 11, 1, S4)
    for x in (MID - 18, MID - 14, MID - 10):
        c.rect(x, 82, 2, 3, CLAW)
    # Cauda que cai entre as pernas.
    c.line(MID - 1, 70, MID - 3, 84, S2)
    c.line(MID - 2, 70, MID - 4, 84, S2)
    # Tronco largo, com o peito claro.
    c.ellipse(MID, top + 30, 15, 17, S4)
    c.ellipse(MID - 3, top + 25, 9, 9, S5)
    c.rect(MID - 8, top + 38, 7, 1, S3)
    c.rect(MID - 7, top + 42, 6, 1, S3)
    # Braços até as garras, apoiadas nos joelhos.
    c.poly([(MID - 15, top + 18), (MID - 21, top + 30), (MID - 19, top + 44), (MID - 13, top + 44), (MID - 12, top + 22)], S3)
    c.line(MID - 20, top + 30, MID - 18, top + 42, S4)
    for i, x in enumerate((MID - 21, MID - 18, MID - 15)):
        c.rect(x, top + 45, 2, 3 + (i % 2), CLAW)
    # Cabeça, com o focinho largo.
    head = top + 6
    c.ellipse(MID, head, 11, 10, S4)
    c.ellipse(MID - 3, head - 3, 6, 5, S5)
    # Chifres curvos para cima e para fora.
    c.poly([(MID - 7, head - 7), (MID - 12, head - 13), (MID - 14, head - 22), (MID - 9, head - 15), (MID - 4, head - 9)], S2)
    c.line(MID - 9, head - 13, MID - 13, head - 20, S3)
    # Orelha pontuda.
    c.poly([(MID - 10, head - 2), (MID - 20, head - 6), (MID - 11, head + 3)], S3)
    # Olhos em brasa sob a sobrancelha.
    c.rect(MID - 8, head - 3, 6, 1, S2)
    c.rect(MID - 7, head - 1, 4, 3, EYE)
    c.px(MID - 6, head - 1, EYE_LIGHT)
    # Boca aberta com presas.
    c.rect(MID - 6, head + 5, 6, 3, DARK)
    c.rect(MID - 5, head + 5, 1, 2, FANG)
    c.rect(MID - 2, head + 5, 1, 3, FANG)
    c.px(MID - 1, head + 2, S2)


def frame(kind):
    c = Canvas(W, H)
    if kind == "perch":
        wing(c, 0, 0, folded=True)
        body(c, 4)
    elif kind == "fly_1":
        wing(c, 12, 54)
        body(c, 0)
    elif kind == "fly_2":
        wing(c, 46, 54)
        body(c, 0)
    elif kind == "windup":
        wing(c, 16, 56)
        body(c, 2)
    elif kind == "dive":
        wing(c, 10, 40)
        body(c, -2)
    mirror(c)
    c.outline(INK)
    return c


TEXTS = {
    "fly_1": "voando, asas no alto",
    "fly_2": "voando, asas embaixo",
    "dive": "mergulhando, asas para trás",
    "perch": "pousada, asas fechadas: é quando apanha",
    "windup": "asas abertas, o aviso do mergulho e a decolagem",
}


def main():
    for kind, text in TEXTS.items():
        frame(kind).save(
            "gargoyle_" + kind,
            "Gárgula, chefe da Torre suspensa: %s.\nGerado por tools/art/gargoyle.py." % text,
        )


if __name__ == "__main__":
    main()
