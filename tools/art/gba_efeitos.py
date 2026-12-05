"""Arte dos efeitos que ainda eram desenhados no código com círculos,
retângulos e arcos, no acabamento de GBA (2026-12-05).

Os desenhos são pequenos e muitos deles são peças que o código repete ou
espalha, então tudo aqui é desenhado por programa, pixel a pixel, sem folha
do Magnific. Luz do alto à esquerda. Fogo e poeira não têm contorno grosso de
tinta (como a chama do braseiro em gba_mecanismos.py); a marca de alvo da
pedra tem borda escura de 1 pixel para ler sobre o chão.

Desenhos e como o jogo os usa (lido no código, sem mudar regra nenhuma):
- fire_patch_<r>_1 e _2 (28x36), r = 13, 11, 9 e 7: a chama no chão deixada
  pelo rastro (mechanics/fire_patch.gd). O disco de brasas tem o raio r com
  centro no pixel 14,22, que fica na origem do nó: é a área que fere (o
  maior é o RADIUS de 13). Encolhe com o tempo que resta e pisca entre os
  dois quadros, como fazia o círculo.
- rock_target_corner (8x8), rock_target_edge (8x3) e rock_target_dots (8x8):
  a área do estouro da pedra do atirador (enemies/grenade.gd sem a gosma).
  O código monta a moldura com o canto girado nos quatro cantos e o traço
  repetido nos lados, para servir a qualquer número de casas, e repete os
  pontos no fundo. rock_target_fill (8x8): o quadrado que cresce até a borda
  durante o voo, repetido no tamanho do quadrado, em pixel inteiro.
  rock_burst_1 a _3 (32x32): o estouro, a terra que espirra; o código amplia
  em pixel inteiro pelo número de casas da área.
- shockwave_puff_1 a _3 (10x8) e shockwave_dust (6x5): a onda de choque
  comum (enemies/shockwave.gd), um anel de poeira clara montado por peças
  espalhadas no raio, sem girar; a poeira miúda faz o anel de dentro.
  shockwave_rock_1 a _3 (12x12): a onda alta do colosso, pedras de arenito
  que saltam do chão, com a poeira por dentro.

Uso, de dentro de tools/art: python3 gba_efeitos.py && python3 ../pixel_svg.py
"""

import math

from canvas import Canvas

INK = "#1e181e"
FIRE = ["#fff1a8", "#f7c53a", "#f08c2e", "#d83a3f", "#9c2338", "#7c1d34", "#5e1830"]
EARTH = ["#f3dfa6", "#ddb277", "#b9824e", "#8a5a3c", "#5c4232", "#3b2530"]
DUST = ["#ffffff", "#d6d8e6", "#bfc0d4", "#9a9ab5", "#7c7b99"]
SAND = ["#f9ecc4", "#e8c98e", "#cfa268", "#a26e45", "#744c38", "#3b2530"]

GEN = "Gerado por tools/art/gba_efeitos.py (2026-12-05)."


# Chama no chão --------------------------------------------------------------

FIRE_W, FIRE_H = 28, 36
FIRE_CX, FIRE_CY = 14, 22
FIRE_RADII = (13, 11, 9, 7)


def _inside(x, y, cx, cy, r):
    return (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r


def _tongue(c, bx, by, h, w, sway, colors):
    """Língua de fogo de base (bx, by), altura h e largura w, com a ponta
    puxada sway pixels para o lado. Três camadas, de fora para dentro."""
    for layer, color in enumerate(colors):
        scale = (1.0, 0.62, 0.3)[layer]
        lh = h * (1.0 if layer == 0 else 0.85 - 0.1 * layer)
        lw = w * scale
        for y in range(int(by - lh), by + 1):
            t = (by - y) / lh if lh else 0
            if t < 0 or t > 1:
                continue
            half = lw / 2 * (1 - t) ** 0.7
            if half < 0.35:
                continue
            mid = bx + sway * t * t
            for x in range(int(math.floor(mid - half + 0.5)), int(math.floor(mid + half + 0.5))):
                c.px(x, y, color)


def fire_patch(r, frame):
    c = Canvas(FIRE_W, FIRE_H)
    cx, cy = FIRE_CX, FIRE_CY
    # Disco de brasas no chão: aro vermelho escuro embaixo (sombra) e mais
    # vivo em cima, vermelho por dentro e o meio laranja aceso, puxado para o
    # alto à esquerda.
    for y in range(c.h):
        for x in range(c.w):
            if not _inside(x, y, cx, cy, r):
                continue
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            glow = math.hypot(x + 0.5 - (cx - 1), y + 0.5 - (cy - 1))
            low = y + 0.5 > cy + 1
            if d > r - 1.5:
                color = FIRE[5] if low else FIRE[4]
            elif d > r - 3.0:
                color = FIRE[4] if low else FIRE[3]
            elif glow < r * 0.4:
                color = FIRE[2]
            else:
                color = FIRE[3]
            c.px(x, y, color)
    # Brasas acesas no aro (o quadro 2 muda de lugar).
    for i in range(3 + r // 3):
        a = math.radians(40 + i * 360 / (3 + r // 3) + frame * 23)
        dist = r - 2.2
        x = int(cx + math.cos(a) * dist)
        y = int(cy + math.sin(a) * dist)
        c.px(x, y, FIRE[1] if (i + frame) % 2 else FIRE[2])
    # Línguas de fogo que sobem do disco, das de trás para as da frente.
    colors = (FIRE[2], FIRE[1], FIRE[0])
    if r >= 11:
        tongues = [(-0.5, -0.05, 0.62, 7, -1), (0.5, -0.05, 0.7, 7, 1), (0.0, 0.3, 1.0, 9, 1)]
    elif r >= 9:
        tongues = [(-0.45, 0.0, 0.62, 6, -1), (0.45, 0.05, 0.62, 6, 1), (0.0, 0.3, 1.0, 8, 1)]
    else:
        tongues = [(-0.4, 0.1, 0.6, 5, -1), (0.1, 0.35, 1.0, 7, 1)]
    flip = 1 if frame == 1 else -1
    for i, (ox, oy, hh, w, sw) in enumerate(tongues):
        bx = cx + ox * r
        by = int(round(cy + oy * r))
        # Pisca: as alturas trocam entre o quadro 1 e o 2 e a ponta vira.
        h = (r + 11) * hh * (1.0 if (i + frame) % 2 else 0.82)
        _tongue(c, bx, by, h, w, sw * flip * 1.5, colors)
    # Sombra na beira direita de cada língua (luz do alto à esquerda).
    for y in range(c.h):
        for x in range(c.w - 1, 0, -1):
            if c.p[y][x] == FIRE[2] and c.get(x + 1, y) not in (FIRE[2], FIRE[1], FIRE[0]):
                if c.get(x - 1, y) == FIRE[2]:
                    c.p[y][x] = FIRE[3]
    # Fagulhas soltas acima.
    sparks = [(-3, 2), (4, 0)] if frame == 1 else [(2, 3), (-4, 1)]
    top = min(y for y in range(c.h) for x in range(c.w) if c.p[y][x])
    for k, (dx, dy) in enumerate(sparks[: 1 + r // 9]):
        x, y = cx + dx * r // 13, top - 1 - dy
        if 0 <= y and c.get(x, y) is None and c.get(x, y + 1) is None:
            c.px(x, y, FIRE[1] if k % 2 else FIRE[0])
    # Contorno vermelho escuro de 1 pixel, para ler sobre o chão azul.
    c.outline(FIRE[6])
    return c


# Pedra do atirador: alvo e estouro ------------------------------------------


def outer_outline(c, color):
    """Contorno de 1 pixel só por fora: os vãos fechados (o meio do anel de
    poeira) ficam transparentes."""
    outside = set()
    todo = [(x, y) for x in range(c.w) for y in (0, c.h - 1)]
    todo += [(x, y) for y in range(c.h) for x in (0, c.w - 1)]
    while todo:
        x, y = todo.pop()
        if (x, y) in outside or not (0 <= x < c.w and 0 <= y < c.h) or c.p[y][x]:
            continue
        outside.add((x, y))
        todo.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    marks = [
        (x, y)
        for x, y in outside
        if any(c.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    ]
    for x, y in marks:
        c.p[y][x] = color


def target_corner():
    """Canto de cima à esquerda da moldura do alvo, em L, com o rebite."""
    c = Canvas(8, 8)
    c.rows(
        0,
        0,
        [
            "kkkkkkkk",
            "kyyyyyyk",
            "kyollokk",
            "kylkkk..",
            "kylk....",
            "kyok....",
            "kyk.....",
            "kyk.....",
        ],
        {"k": EARTH[5], "y": EARTH[0], "l": EARTH[1], "o": EARTH[2]},
    )
    return c


def target_edge():
    """Traço do lado de cima da moldura, que o código repete; 8 de largura,
    6 pintados e 2 vazios, para o lado ficar tracejado."""
    c = Canvas(8, 3)
    c.rows(0, 0, ["kkkkkk..", "kyyyyk..", "kkkkkk.."], {"k": EARTH[5], "y": EARTH[1]})
    return c


def target_dots():
    """Fundo da área: pontos ralos de terra que o código repete."""
    c = Canvas(8, 8)
    c.px(1, 1, EARTH[2])
    c.px(5, 5, EARTH[2])
    return c


def target_fill():
    """O quadrado que cresce: xadrez de terra clara, repetido em pixel
    inteiro (sempre alinhado à área, então não treme ao crescer)."""
    c = Canvas(8, 8)
    for y in range(8):
        for x in range(8):
            if (x + y) % 2 == 0:
                c.px(x, y, EARTH[1] if (x // 4 + y // 4) % 2 else EARTH[2])
    return c


def rock_burst(frame):
    """Estouro da pedra: um clarão no meio, a terra que espirra em pelotas e
    a nuvem de poeira que se abre em anel, mais larga a cada quadro."""
    c = Canvas(32, 32)
    cx, cy = 16.0, 16.0
    tones = (EARTH[0], EARTH[1], EARTH[3])
    # Nuvem de poeira em anel.
    ring = (5.0, 9.0, 11.5)[frame - 1]
    size = (2.6, 3.2, 2.6)[frame - 1]
    count = (6, 8, 10)[frame - 1]
    for i in range(count):
        a = math.radians(i * 360 / count + frame * 15)
        _blob(c, cx + math.cos(a) * ring, cy + math.sin(a) * ring * 0.9, size, size * 0.85, tones)
    # Pelotas de terra que voam mais longe.
    if frame < 3:
        far = (9, 13)[frame - 1]
        for i in range(4):
            a = math.radians(45 + i * 90 + frame * 10)
            x = int(round(cx + math.cos(a) * far))
            y = int(round(cy + math.sin(a) * far))
            c.rect(x - 1, y - 1, 2, 2, EARTH[3])
            c.px(x - 1, y - 1, EARTH[2])
    # Clarão do impacto.
    if frame == 1:
        c.rows(
            12,
            12,
            ["...y...", "..yWy..", ".yWWWy.", "yWWWWWy", ".yWWWy.", "..yWy..", "...y..."],
            {"y": EARTH[0], "W": "#ffffff"},
        )
    outer_outline(c, EARTH[5])
    return c


# Onda de choque ------------------------------------------------------------


def _blob(c, cx, cy, rx, ry, tones):
    """Bolota sombreada com luz do alto à esquerda: tones vai do claro ao
    escuro."""
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy > 1.0:
                continue
            lit = (dx + 0.45) ** 2 + (dy + 0.5) ** 2
            if lit < 0.25:
                color = tones[0]
            elif dx * 0.5 + dy > 0.55:
                color = tones[2]
            else:
                color = tones[1]
            if c.p[y][x] is None or color != tones[2]:
                c.px(x, y, color)


def wave_puff(variant):
    """Nuvem de poeira clara da onda comum: duas ou três bolotas juntas."""
    c = Canvas(10, 8)
    tones = (DUST[0], DUST[1], DUST[3])
    shapes = {
        1: [(3.5, 4.5, 3.4, 3.0), (6.8, 4.0, 3.0, 3.2)],
        2: [(4.0, 3.8, 3.6, 3.2), (7.2, 5.0, 2.6, 2.6), (2.4, 5.5, 2.2, 2.0)],
        3: [(5.0, 4.0, 4.4, 3.4), (2.6, 5.4, 2.2, 2.0)],
    }[variant]
    for cx, cy, rx, ry in shapes:
        _blob(c, cx, cy, rx, ry, tones)
    c.outline(DUST[4])
    return c


def wave_dust():
    """Poeira miúda que fica para trás da frente da onda."""
    c = Canvas(6, 5)
    _blob(c, 3.0, 2.6, 2.6, 2.2, (DUST[1], DUST[2], DUST[3]))
    return c


def wave_rock(variant):
    """Pedra de arenito que salta do chão na onda alta, com a sombra de terra
    embaixo e borda de tinta de 1 pixel."""
    c = Canvas(12, 12)
    shapes = {
        1: [(2, 9), (3, 4), (6, 1), (9, 3), (10, 9)],
        2: [(1, 9), (2, 5), (5, 2), (7, 0), (8, 4), (10, 9)],
        3: [(3, 9), (3, 7), (5, 5), (8, 5), (9, 7), (9, 9)],
    }[variant]
    c.poly(shapes, SAND[2])
    # Luz do alto à esquerda: faces da esquerda claras, da direita escuras.
    xs = [x for x, _ in shapes]
    mid = (min(xs) + max(xs)) / 2.0
    for y in range(12):
        for x in range(12):
            if c.p[y][x] != SAND[2]:
                continue
            if c.get(x - 1, y) is None or c.get(x, y - 1) is None:
                c.p[y][x] = SAND[0]
            elif x > mid + 1:
                c.p[y][x] = SAND[3]
            elif x < mid - 1 and y < 6:
                c.p[y][x] = SAND[1]
    # Racha no meio da pedra.
    c.px(int(mid), 5, SAND[4])
    c.px(int(mid), 6, SAND[4])
    c.px(int(mid) + 1, 7, SAND[4])
    # Base de terra levantada.
    xs9 = [x for x in range(12) if c.p[9][x]]
    for x in range(min(xs9) - 1, max(xs9) + 2):
        c.px(x, 10, SAND[4])
    for x in range(min(xs9), max(xs9) + 1):
        c.px(x, 11, SAND[5])
    c.outline(INK)
    out = Canvas(12, 12)
    out.blit(c, 0, 0)
    return out


def save_all():
    for r in FIRE_RADII:
        for frame in (1, 2):
            fire_patch(r, frame).save(
                "fire_patch_%d_%d" % (r, frame),
                "Chama no chão do rastro, raio %d, quadro %d. O disco de brasas tem\n"
                "centro no pixel %d,%d (a origem do nó). Encolhe com o tempo que resta\n"
                "e pisca entre os dois quadros.\n%s" % (r, frame, FIRE_CX, FIRE_CY, GEN),
            )
    target_corner().save(
        "rock_target_corner",
        "Canto de cima à esquerda da moldura do alvo da pedra; o código gira\n"
        "para os outros cantos.\n%s" % GEN,
    )
    target_edge().save(
        "rock_target_edge",
        "Traço do lado da moldura do alvo da pedra, repetido pelo código\n"
        "(girado nos lados de pé).\n%s" % GEN,
    )
    target_dots().save("rock_target_dots", "Fundo pontilhado da área da pedra, repetido.\n%s" % GEN)
    target_fill().save(
        "rock_target_fill",
        "Quadrado que cresce na área da pedra até o estouro, repetido.\n%s" % GEN,
    )
    for frame in (1, 2, 3):
        rock_burst(frame).save(
            "rock_burst_%d" % frame,
            "Estouro da pedra, quadro %d: o chão racha e a terra espirra.\n%s" % (frame, GEN),
        )
    for variant in (1, 2, 3):
        wave_puff(variant).save(
            "shockwave_puff_%d" % variant,
            "Nuvem de poeira da onda de choque comum, peça %d do anel.\n%s" % (variant, GEN),
        )
        wave_rock(variant).save(
            "shockwave_rock_%d" % variant,
            "Pedra que salta do chão na onda alta do colosso, peça %d do anel.\n%s"
            % (variant, GEN),
        )
    wave_dust().save("shockwave_dust", "Poeira miúda do anel de dentro da onda de choque.\n%s" % GEN)


if __name__ == "__main__":
    save_all()
