"""Arte definitiva dos mecanismos de sala que ainda eram desenhados no código
com retângulos e linhas, no acabamento de GBA (2026-12-05).

A folha do Magnific em /mnt/project-files/dungeons-gba/magnific/mecanismos/
(guia_a.png) serviu só de guia de forma e cor: os desenhos são pequenos demais
para decalque, então tudo aqui é desenhado por programa e à mão, pixel a
pixel. Luz do alto à esquerda. Objetos de cena e o rastro têm o contorno de
tinta de 2 pixels por fora, dentro do quadro; chama, gelo e o efeito das
orelhas não têm contorno grosso.

Desenhos e como o jogo os usa (lido no código, sem mudar regra nenhuma):
- timed_plate e timed_plate_lit (32x32): a placa com tempo
  (mechanics/timed_plate.gd), centrada na casa. O sulco redondo em volta da
  gema é onde o código desenha o arco do tempo que resta, por cima.
- timed_brazier e timed_brazier_lit (26x20): o braseiro de chão com tempo
  (mechanics/timed_torch.gd), com a base na origem.
  timed_flame_big_1/_2, timed_flame_mid_1/_2 e timed_flame_small_1/_2: a
  chama, que encolhe com o tempo que resta e pisca entre os dois quadros.
- fan_1 e fan_2 (30x34): o ventilador (mechanics/fan.gd), um pilar de pedra
  com a hélice na frente; ligado, alterna os quadros. fan_arrow_right, _left,
  _up e _down: a seta de bronze no alto do pilar, para onde ele sopra.
- ice_floor e ice_floor_alt (32x32): o gelo liso do chão
  (mechanics/ice_field.gd), em tabuleiro, que emenda em 32 px. ice_floor_edge_top, _bottom, _left e _right: as beiradas da placa
  de gelo, desenhadas onde a casa vizinha não tem gelo.
- trail_down, trail_down_step, trail_up, trail_up_step, trail_side e
  trail_side_step (28x28): o rastro (mechanics/trail.gd), uma bolha de lava
  com chama na cabeça.
- stake (22x34): a estaca da guia (objects/stake.tscn), mesmo tamanho e
  mesma base de antes.
- crystal, crystal_lit, crystal_flash e crystal_lit_flash (24x32): o cristal
  de sala (mechanics/crystal.gd), gema lapidada num pedestal de pedra, com a
  base na origem. Azul apagado, laranja aceso; os quadros flash são a gema um
  tom mais clara logo depois do golpe.
- ears_flap_0 a _3 (20x20): a orelha direita batendo, do alto para baixo; a
  esquerda é o espelho (items/ears.gd). ears_wind: o risco de vento da
  batida. ears_dot_*: o indicador de ritmo acima da cabeça.

Uso, de dentro de tools/art: python3 gba_mecanismos.py && python3 ../pixel_svg.py
"""

import math

from canvas import Canvas

INK = "#1e181e"
DARK_INK = "#0e0b0d"
THICK = "Contorno de fora engrossado por tools/art/thicken.py."

# Pedra fria dos interruptores (floor_switch), do claro ao escuro.
STONE = ["#d6d8e6", "#bfc0d4", "#9a9ab5", "#7c7b99", "#615e7c", "#433f5a", "#2f2c42", "#262335"]
GREEN = ["#dff29a", "#a4dc5a", "#59b84c", "#2f8a45", "#1f5a3a", "#12332f"]
FIRE = ["#fff1a8", "#f7c53a", "#f08c2e", "#c85a1e", "#d83a3f", "#9c2338"]
BRONZE = ["#fff1a8", "#f7c53a", "#d99a1c", "#b87a18", "#744c38"]
WOOD = ["#ddb277", "#b9824e", "#8a5a3c", "#5c4232", "#3b2530"]
IRON = ["#d6d8e6", "#a9aac2", "#7c7b99", "#55526f", "#3a3750"]
# Gelo liso do chão: azul-ciano vivo, para não sumir no chão fosco da geleira
# (#9dbbe1), e o reflexo largo em azul-gelo (revisão de 2026-12-05).
ICE = ["#ffffff", "#c6efff", "#c6efff", "#6cc3f2", "#52a0e8", "#3b7bdc", "#305cba"]
LAVA = ["#3b2530", "#5e1830", "#7c1d34", "#9c2338"]


def ink(c, color=INK, times=2):
    """Contorno por fora da silhueta, `times` pixels, dentro do quadro. O
    primeiro anel é em cruz e o segundo pega as quinas, para a borda não
    ficar serrilhada."""
    for i in range(times):
        near = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if i > 0:
            near += [(1, 1), (-1, 1), (1, -1), (-1, -1)]
        marks = [
            (x, y)
            for y in range(c.h)
            for x in range(c.w)
            if c.p[y][x] is None and any(c.get(x + dx, y + dy) is not None for dx, dy in near)
        ]
        for x, y in marks:
            c.p[y][x] = color


def disk(c, cx, cy, r, color):
    for y in range(c.h):
        for x in range(c.w):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                c.px(x, y, color)


def ring_band(c, cx, cy, r0, r1, color):
    for y in range(c.h):
        for x in range(c.w):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if r0 <= d <= r1:
                c.px(x, y, color)


def shade_disk(c, cx, cy, r, tones):
    """Disco com luz do alto à esquerda: tons do claro ao escuro."""
    n = len(tones)
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            if dx * dx + dy * dy > r * r:
                continue
            t = (dx + dy) / (2 * r) + 0.5
            c.px(x, y, tones[min(n - 1, max(0, int(t * n)))])


# Placa com tempo -------------------------------------------------------------


def plate(lit):
    c = Canvas(32, 32)
    s = STONE
    # Moldura de pedra quadrada, chanfrada: quina de cima e da esquerda clara,
    # de baixo e da direita escura, e o pé da moldura à mostra embaixo.
    c.rect(2, 2, 28, 28, s[2])
    c.rect(2, 2, 28, 1, s[0])
    c.rect(2, 2, 1, 27, s[1])
    c.rect(3, 3, 26, 1, s[1])
    c.rect(29, 3, 1, 26, s[4])
    c.rect(28, 4, 1, 24, s[3])
    c.rect(2, 26, 28, 4, s[4])
    c.rect(3, 26, 26, 1, s[3])
    c.rect(2, 29, 28, 1, s[5])
    for x in (6, 11, 16, 21, 26):
        c.px(x, 28, s[5])
    # Pregos nas quatro quintas da moldura.
    for x, y in ((5, 5), (26, 5), (5, 23), (26, 23)):
        c.px(x, y, s[5])
        c.px(x - 1, y - 1, s[0])
    # Disco de pedra que afunda quando pisado, dentro de um anel de tinta.
    cx, cy = 16, 15 if not lit else 16
    disk(c, cx, 15, 11.5, INK)
    disk(c, cx, 15, 10.5, s[6])
    # Sulco do tempo: o código pinta o arco por cima, no raio 9.
    groove = GREEN[5] if lit else s[7]
    ring_band(c, cx, cy, 7.6, 10.4, groove)
    if not lit:
        # Borda clara de cima do sulco, à luz.
        for x in range(c.w):
            for y in range(c.h):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if 9.6 <= d <= 10.4 and y + 0.5 > cy + 2:
                    c.px(x, y, s[4])
    # Miolo do disco.
    shade_disk(c, cx, cy, 7.5, [s[1], s[2], s[3], s[4]] if not lit else [s[2], s[3], s[4], s[5]])
    if lit:
        # Afundado: a sombra da borda de cima cai no miolo.
        for x in range(c.w):
            for y in range(c.h):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if 6.4 <= d <= 7.5 and y + 0.5 < cy - 2:
                    c.px(x, y, s[6])
    # Doze marcas do mostrador no sulco: apagadas paradas, verdes ligadas.
    for k in range(12):
        a = k * math.tau / 12
        x = int(cx + 9 * math.cos(a))
        y = int(cy + 9 * math.sin(a))
        c.px(x, y, GREEN[2] if lit else s[5])
    # Gema verde.
    gem = [
        "..oooo..",
        ".oHHhho.",
        "oHHhhmmo",
        "oHhhmmdo",
        "ohhmmddo",
        "ohmmddDo",
        ".ommdDo.",
        "..oooo..",
    ]
    tones = {
        "o": INK,
        "H": GREEN[0] if lit else GREEN[2],
        "h": GREEN[1] if lit else GREEN[3],
        "m": GREEN[2] if lit else GREEN[3],
        "d": GREEN[3] if lit else GREEN[4],
        "D": GREEN[4] if lit else GREEN[5],
    }
    c.rows(cx - 4, cy - 4, gem, tones)
    if lit:
        c.px(cx - 2, cy - 2, "#ffffff")
    # Contorno de fora de 2 pixels.
    c.rect(0, 2, 2, 28, INK)
    c.rect(30, 2, 2, 28, INK)
    c.rect(2, 0, 28, 2, INK)
    c.rect(2, 30, 28, 2, INK)
    c.px(1, 1, INK)
    c.px(30, 1, INK)
    c.px(1, 30, INK)
    c.px(30, 30, INK)
    return c


# Braseiro com tempo ----------------------------------------------------------


def brazier(lit):
    """Tigela redonda de ferro, vista de cima e de lado, num pé de pedra."""
    c = Canvas(26, 20)
    s = STONE
    cx = 13.0
    # Base larga e coluna curta de pedra.
    for y in range(14, 18):
        half = 6 + (y - 14)
        for x in range(int(cx - half), int(cx + half)):
            t = (x - (cx - half)) / (2 * half)
            c.px(x, y, s[1] if t < 0.2 else s[2] if t < 0.65 else s[4])
    c.rect(6, 14, 14, 1, s[1])
    c.rect(5, 17, 16, 1, s[5])
    c.rect(10, 10, 6, 4, s[3])
    c.rect(10, 10, 2, 4, s[2])
    c.rect(15, 10, 1, 4, s[5])
    # Bojo: meia elipse de ferro, clara à esquerda.
    for y in range(5, 14):
        for x in range(c.w):
            dx, dy = (x + 0.5 - cx) / 10.5, (y + 0.5 - 4.5) / 8.5
            if dx * dx + dy * dy <= 1.0:
                t = dx * 0.5 + 0.5 + dy * 0.2
                # Ferro escuro: o bojo claro sumia no mármore do castelo.
                tone = IRON[2] if t < 0.3 else IRON[3] if t < 0.62 else IRON[4] if t < 0.85 else STONE[7]
                c.px(x, y, tone)
    # Cinta de bronze no bojo.
    for x in range(c.w):
        if c.get(x, 9) is not None:
            t = x / c.w
            c.px(x, 9, BRONZE[1] if t < 0.35 else BRONZE[2] if t < 0.7 else BRONZE[3])
    # Boca: aro claro e o fundo, com cinza fria ou brasas.
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = (x + 0.5 - cx) / 10.5, (y + 0.5 - 4.5) / 3.0
            if dx * dx + dy * dy <= 1.0:
                c.px(x, y, IRON[0] if y < 4 else IRON[1])
    inside = [FIRE[5], FIRE[3], FIRE[2], FIRE[1]] if lit else [s[7], s[6], s[5], s[4]]
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = (x + 0.5 - cx) / 8.5, (y + 0.5 - 4.5) / 1.9
            if dx * dx + dy * dy <= 1.0:
                c.px(x, y, inside[0] if y == 4 else inside[1])
    for x, y in ((6, 5), (9, 5), (12, 5), (15, 5), (18, 5), (8, 4), (14, 4), (17, 4)):
        c.px(x, y, inside[2])
    for x, y in ((10, 5), (16, 5), (13, 5)):
        c.px(x, y, inside[3])
    ink(c)
    return c


FLAME_BIG = [
    "........r.....",
    ".......rfr....",
    "......rffr..r.",
    "......ffyfr.r.",
    ".....rfyyfr.f.",
    "..r..ffyyyf.f.",
    "..r.rfyyWyffr.",
    "..frfyyWWyyfr.",
    ".rffyyWWWWyfr.",
    ".rfyyWWWWWyfr.",
    ".ffyWWWWWWyyfr",
    "rfyyWWWWWWWyfr",
    "rfyWWWWWWWWyfr",
    "rfyWWWWWWWWyfr",
    "rfyyWWWWWWyyfr",
    ".rfyyWWWWyyfr.",
    ".rffyyyyyyffr.",
    "..rrffffffrr..",
]
FLAME_MID = [
    ".....r......",
    "....rfr..r..",
    "....ffyr.f..",
    "..r.fyyfrf..",
    "..rffyWyff..",
    ".rfyyWWWyfr.",
    ".fyyWWWWWyf.",
    "rfyWWWWWWyfr",
    "rfyWWWWWWyfr",
    "rfyyWWWWyyfr",
    ".rfyyyyyyfr.",
    "..rrffffrr..",
]
FLAME_SMALL = [
    "....r....",
    "...rfr...",
    "..rfyfr..",
    ".rfyWyfr.",
    "rfyWWWyfr",
    "rfyWWWyfr",
    ".rfyyyfr.",
    "..rrfrr..",
]


def flame(rows, frame):
    """Chama sem contorno; o quadro 2 é o 1 espelhado e com a ponta
    deslocada, para a chama tremer."""
    colors = {"r": FIRE[4], "f": FIRE[2], "y": FIRE[1], "W": FIRE[0]}
    c = Canvas(len(rows[0]), len(rows))
    c.rows(0, 0, rows, colors)
    if frame == 2:
        c = c.flip_h()
        # Luz do alto à esquerda: o miolo mais claro volta para a esquerda.
        for y in range(c.h):
            row = c.p[y]
            if FIRE[0] in row:
                xs = [x for x, v in enumerate(row) if v == FIRE[0]]
                if max(xs) + 1 < c.w and row[max(xs) + 1] == FIRE[1]:
                    row[max(xs) + 1] = FIRE[0]
                    row[min(xs)] = FIRE[1]
    return c


# Ventilador ------------------------------------------------------------------


def fan(frame):
    c = Canvas(30, 34)
    s = STONE
    # Alto do pilar, visto de cima, com a placa onde vai a seta.
    c.rect(2, 2, 26, 9, s[2])
    c.rect(2, 2, 26, 1, s[0])
    c.rect(2, 2, 1, 9, s[1])
    c.rect(3, 3, 24, 1, s[1])
    c.rect(27, 3, 1, 8, s[4])
    c.rect(8, 4, 14, 6, s[4])
    c.rect(9, 5, 12, 4, s[5])
    c.rect(8, 9, 14, 1, s[2])
    c.rect(21, 4, 1, 6, s[2])
    # Frente do pilar, com as fiadas de pedra.
    c.rect(2, 11, 26, 21, s[3])
    c.rect(2, 11, 26, 1, s[5])
    c.rect(2, 12, 26, 1, s[2])
    c.rect(2, 12, 2, 20, s[2])
    c.rect(25, 12, 3, 20, s[4])
    for y in (17, 24):
        c.rect(2, y, 26, 1, s[5])
        c.rect(2, y + 1, 26, 1, s[2])
    for x, y0, y1 in ((9, 13, 17), (20, 13, 17), (14, 18, 24), (7, 25, 30), (22, 25, 30)):
        c.rect(x, y0, 1, y1 - y0, s[5])
    c.rect(2, 30, 26, 2, s[5])
    # Boca redonda da hélice: aro de ferro rebitado e fundo escuro.
    cx, cy = 15.0, 21.0
    disk(c, cx, cy, 9.0, INK)
    shade_disk(c, cx, cy, 8.0, [IRON[0], IRON[1], IRON[2], IRON[3]])
    disk(c, cx, cy, 6.4, s[7])
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        c.px(int(cx + 7.2 * math.cos(ang)), int(cy + 7.2 * math.sin(ang)), IRON[4])
    # Quatro pás curvas; o quadro 2 é a hélice girada de 45 graus.
    turn = 0.0 if frame == 1 else math.pi / 4
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy)
            if r > 6.2 or r < 1.5:
                continue
            a = (math.atan2(dy, dx) - turn - 0.45 * r / 6) % (math.pi / 2)
            if a < 1.0:
                c.px(x, y, IRON[0] if a < 0.3 else IRON[1] if a < 0.7 else IRON[3])
    disk(c, cx, cy, 2.0, BRONZE[3])
    c.px(14, 20, BRONZE[1])
    c.px(15, 20, BRONZE[2])
    c.px(14, 21, BRONZE[2])
    ink(c)
    return c


def arrow(name):
    """Seta de bronze com contorno de 1 pixel, deitada na placa do alto do
    pilar. A da esquerda e a de baixo são espelhos."""
    if name in ("right", "left"):
        c = Canvas(11, 7)
        c.rect(1, 2, 5, 3, BRONZE[1])
        c.poly([(6, 1), (9, 3), (6, 5)], BRONZE[1])
        c.rect(1, 2, 5, 1, BRONZE[0])
        c.line(6, 1, 8, 2, BRONZE[0])
        c.rect(1, 4, 5, 1, BRONZE[3])
        c.line(6, 5, 8, 4, BRONZE[3])
    else:
        c = Canvas(9, 8)
        c.rect(3, 4, 3, 3, BRONZE[1])
        c.poly([(1, 4), (4, 1), (7, 4)], BRONZE[1])
        c.line(1, 4, 4, 1, BRONZE[0])
        c.rect(3, 4, 1, 3, BRONZE[0])
        c.rect(5, 4, 1, 3, BRONZE[3])
        c.line(5, 2, 7, 4, BRONZE[3])
    ink(c, INK, 1)
    if name == "left":
        c = c.flip_h()
    if name == "down":
        c = c.flip_v()
    return c


# Gelo do chão ----------------------------------------------------------------


def ice_floor():
    """Gelo liso que emenda em 32 px: tom de base com uma faixa de reflexo em
    diagonal que atravessa a casa e continua na vizinha, e uns riscos claros
    curtos. Sem cristais."""
    c = Canvas(32, 32, ICE[3])
    # Dois riscos fundos e curtos, ao contrário do reflexo, que não emendam
    # entre si: sem trama de losangos no chão.
    for i in range(6):
        c.px(17 + i, 20 + i, ICE[4])
    for i in range(4):
        c.px(4 + i, 3 + i, ICE[4])
    c.px(23, 26, ICE[3])
    # Faixa de reflexo em diagonal, de quina a quina (emenda pelo módulo).
    for y in range(32):
        for k in range(4):
            x = (31 - y + k) % 32
            c.px(x, y, ICE[1] if k in (1, 2) else ICE[2])
        c.px((31 - y + 6) % 32, y, ICE[2])
    for y in (4, 5, 6, 18):
        c.px((31 - y + 1) % 32, y, ICE[0])
    # Riscos curtos de luz no vidro.
    for i in range(5):
        c.px(8 - i, 22 + i, ICE[1])
    c.px(9, 21, ICE[0])
    for i in range(3):
        c.px(25 - i, 10 + i, ICE[2])
    return c


def ice_floor_alt():
    """A outra casa do tabuleiro: só gelo liso, um reflexo curto e um risco
    fundo. Assim o reflexo comprido corre de quina a quina pelas casas de
    mesma cor e atravessa a sala, em vez de virar listras."""
    c = Canvas(32, 32, ICE[3])
    for i in range(7):
        c.px(21 - i, 7 + i, ICE[1])
        c.px(22 - i, 7 + i, ICE[2])
    c.px(21, 7, ICE[0])
    for i in range(5):
        c.px(9 + i, 21 + i, ICE[4])
    c.px(26, 25, ICE[2])
    c.px(25, 26, ICE[2])
    return c


def ice_edge(side):
    """Beirada da placa de gelo: em cima, a quina clara; embaixo, a espessura
    à mostra; dos lados, um filete escuro e o claro por dentro."""
    c = Canvas(32, 32)
    if side == "top":
        c.rect(0, 0, 32, 1, ICE[6])
        c.rect(0, 1, 32, 1, ICE[0])
        c.rect(0, 2, 32, 1, ICE[1])
    elif side == "bottom":
        c.rect(0, 28, 32, 1, ICE[1])
        c.rect(0, 29, 32, 2, ICE[5])
        c.rect(0, 31, 32, 1, ICE[6])
        for x in (3, 4, 12, 19, 20, 27):
            c.px(x, 29, ICE[4])
    elif side == "left":
        c.rect(0, 0, 1, 32, ICE[6])
        c.rect(1, 0, 1, 32, ICE[1])
    else:
        c.rect(31, 0, 1, 32, ICE[6])
        c.rect(30, 0, 1, 32, ICE[5])
    return c


# Rastro ----------------------------------------------------------------------


def trail(view, step):
    """Bolha de lava: crosta escura com rachas acesas, chama na cabeça. O
    passo achata a bolha e inclina a chama."""
    c = Canvas(28, 28)
    squash = 1 if step else 0
    cx = 14.0 + (1.0 if view == "side" else 0.0)
    cy = 18.0 + squash
    rx, ry = 10.0 + squash, 7.5 - squash
    # Corpo: elipse com a crosta mais clara em cima à esquerda.
    for y in range(c.h):
        for x in range(c.w):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                t = (dx + dy) * 0.5 + 0.5
                c.px(x, y, LAVA[3] if t < 0.3 else LAVA[2] if t < 0.6 else LAVA[1])
    # Pingos de lava no pé, escorrendo.
    base = int(cy + ry)
    for x in (int(cx - 7), int(cx + 6)):
        c.px(x, base - 1, LAVA[1])
        c.px(x, base, LAVA[1])
    # Placas mais escuras de crosta fria.
    for px, py in ((-6, 1), (5, 3), (-1, 5), (6, -3)):
        if view == "up" or py > 0:
            c.rect(int(cx + px), int(cy + py), 3, 2, LAVA[0])
    # Rachas acesas na crosta, como veios de lava, com o miolo amarelo.
    cracks = {
        "down": [[(-8, -1), (-6, 1), (-6, 3)], [(6, 0), (7, 2), (8, 1)], [(-4, 6), (-2, 5)], [(2, 4), (4, 5)]],
        "up": [
            [(-7, -3), (-4, -1), (-1, 0), (0, 3)],
            [(2, -4), (4, -1), (7, 1)],
            [(-5, 3), (-3, 5)],
            [(3, 3), (5, 5)],
        ],
        "side": [[(-8, -1), (-6, 1), (-6, 4)], [(-3, 2), (-1, 4), (1, 5)], [(1, -3), (2, 0)]],
    }[view]
    for line in cracks:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            c.line(int(cx + x0), int(cy + y0), int(cx + x1), int(cy + y1), FIRE[2])
        x, y = line[len(line) // 2]
        c.px(int(cx + x), int(cy + y), FIRE[1])
    # Brilho da crosta, em cima à esquerda.
    c.px(int(cx - 5), int(cy - 6), FIRE[3])
    c.px(int(cx - 4), int(cy - 6), FIRE[3])
    c.px(int(cx - 6), int(cy - 5), FIRE[3])
    c.px(int(cx - 7), int(cy - 4), LAVA[3])
    # Olhos acesos, de frente e de lado.
    eyes = {"down": [-4, 2], "side": [3, 7], "up": []}[view]
    for ex in eyes:
        x, y = int(cx + ex), int(cy - 2)
        c.rect(x, y, 2, 3, FIRE[0])
        c.px(x + 1, y + 2, FIRE[1])
        c.px(x, y - 1, LAVA[0])
        c.px(x + 1, y - 1, LAVA[0])
    # Chama na cabeça.
    lean = (1 if step else -1) if view != "side" else -2 - step
    tip = [
        "...r....",
        "...rr...",
        "..rfr...",
        "..rffr..",
        ".rffyr..",
        ".rfyyfr.",
        "rfyWWyfr",
        "rfyWWyfr",
        "rfyWWyfr",
        ".rfyyfr.",
    ]
    colors = {"r": FIRE[4], "f": FIRE[2], "y": FIRE[1], "W": FIRE[0]}
    top = int(cy - ry) - 8
    for dy, row in enumerate(tip):
        shift = round(lean * (1 - dy / len(tip)))
        for dx, ch in enumerate(row):
            if ch != ".":
                c.px(int(cx) - 4 + dx + shift, top + dy, colors[ch])
    ink(c)
    return c


# Estaca ----------------------------------------------------------------------

def stake():
    """Poste de madeira com a ponta cortada, cinta de ferro e argola, num
    monte de terra. Base na linha 31, como a estaca antiga."""
    c = Canvas(22, 34)
    dirt = ["#cfa268", "#a26e45", "#8a5a3c", "#5c4232"]
    # Monte de terra em volta do pé.
    for y in range(26, 32):
        for x in range(c.w):
            dx, dy = (x + 0.5 - 11) / 8.6, (y + 0.5 - 29.5) / 2.6
            if dx * dx + dy * dy <= 1.0:
                c.px(x, y, dirt[1] if dy < -0.2 else dirt[2])
    for x, y in ((4, 29), (17, 30), (6, 31), (15, 28)):
        c.px(x, y, dirt[0])
    for x, y in ((5, 30), (16, 31)):
        c.px(x, y, dirt[3])
    # Poste: luz na beira esquerda, sombra na direita, veios.
    tones = [WOOD[0], WOOD[1], WOOD[1], WOOD[1], WOOD[2], WOOD[2], WOOD[2], WOOD[3]]
    for i, tone in enumerate(tones):
        c.rect(7 + i, 4, 1, 25, tone)
    for x, y0, y1 in ((9, 6, 10), (11, 15, 22), (12, 5, 9), (9, 18, 24), (13, 22, 26)):
        c.rect(x, y0, 1, y1 - y0, WOOD[3] if x > 10 else WOOD[2])
    c.px(10, 25, WOOD[3])
    c.px(10, 26, WOOD[4])
    # Ponta cortada, com o anel do miolo.
    for y in range(2, 6):
        for x in range(c.w):
            dx, dy = (x + 0.5 - 11) / 4.0, (y + 0.5 - 4.0) / 1.8
            if dx * dx + dy * dy <= 1.0:
                c.px(x, y, WOOD[0])
    c.rect(9, 4, 4, 1, "#f3dfa6")
    c.px(10, 3, WOOD[1])
    c.px(11, 4, WOOD[1])
    c.rect(7, 5, 8, 1, WOOD[2])
    c.px(7, 5, WOOD[1])
    # Terra subindo um pouco no pé do poste.
    c.rect(7, 27, 8, 2, dirt[1])
    c.px(8, 27, dirt[0])
    # Cinta de ferro com rebite.
    c.rect(7, 11, 8, 3, IRON[2])
    c.rect(7, 11, 8, 1, IRON[0])
    c.rect(7, 13, 8, 1, IRON[3])
    c.px(7, 12, IRON[1])
    c.px(10, 12, IRON[0])
    c.px(11, 12, IRON[4])
    # Argola de ferro pendurada da cinta, à direita.
    ring_band(c, 16.0, 18.0, 1.6, 3.2, IRON[2])
    for y in range(c.h):
        for x in range(c.w):
            d = math.hypot(x + 0.5 - 16.0, y + 0.5 - 18.0)
            if 1.6 <= d <= 3.2:
                if x + y < 32:
                    c.px(x, y, IRON[0])
                elif x + y > 35:
                    c.px(x, y, IRON[3])
    c.px(15, 14, IRON[2])
    c.px(15, 15, IRON[3])
    ink(c)
    return c


# Cristal de sala -------------------------------------------------------------

# Rampas da gema, do mais claro ao mais escuro: azul no estado apagado e
# laranja no aceso, as cores das barreiras que o cristal troca
# (mechanics/mech_door.gd). O último tom é o fundo da face de baixo.
CRYSTAL_OFF = ["#ffffff", "#c6efff", "#6cc3f2", "#3b7bdc", "#27409a", "#1a2452"]
CRYSTAL_ON = ["#ffffff", "#fff1a8", "#f7c53a", "#f08c2e", "#c85a1e", "#7c1d34"]
CRYSTAL_CX = 12.0
# Linhas da ponta de cima, da cintura (a parte mais larga) e da ponta de baixo.
CRYSTAL_TOP, CRYSTAL_WAIST, CRYSTAL_TIP = 2, 10, 23
CRYSTAL_HALF = 8.0


def crystal_half(y):
    """Meia largura da gema na linha y: sobe reta até a cintura e desce
    mais comprida até a ponta, como um cristal lapidado de pé."""
    if y < CRYSTAL_TOP or y > CRYSTAL_TIP:
        return 0.0
    if y <= CRYSTAL_WAIST:
        return 1.0 + (y - CRYSTAL_TOP) * (CRYSTAL_HALF - 1.0) / (CRYSTAL_WAIST - CRYSTAL_TOP)
    return CRYSTAL_HALF - (y - CRYSTAL_WAIST) * (CRYSTAL_HALF - 1.0) / (CRYSTAL_TIP - CRYSTAL_WAIST)


def crystal(lit, flash):
    """Cristal de sala: gema lapidada de quatro faces de pé num pedestal de
    pedra, com a ponta de baixo encaixada no soquete. Apagado é azul, aceso é
    laranja; o quadro da batida (flash) clareia a gema inteira um tom."""
    c = Canvas(24, 32)
    s = STONE
    ramp = CRYSTAL_ON if lit else CRYSTAL_OFF
    if flash:
        ramp = [ramp[0]] + ramp[:-1]
    # Pedestal: tampo claro visto de cima e frente com a fiada de pedra.
    c.rect(4, 21, 16, 1, s[0])
    c.rect(3, 22, 18, 2, s[1])
    c.px(3, 22, s[0])
    c.rect(3, 24, 18, 5, s[3])
    c.rect(3, 24, 2, 5, s[2])
    c.rect(18, 24, 3, 5, s[4])
    c.rect(3, 24, 18, 1, s[5])
    c.rect(4, 29, 16, 1, s[5])
    c.rect(3, 28, 18, 1, s[5])
    for x in (8, 15):
        c.rect(x, 25, 1, 3, s[5])
        c.px(x + 1, 25, s[2])
    # Soquete escuro no tampo, onde a ponta da gema encaixa, e o reflexo da
    # gema na pedra em volta.
    c.ellipse(CRYSTAL_CX, 22.5, 5.5, 1.6, s[6])
    c.px(5, 22, ramp[2])
    c.px(18, 23, ramp[3])
    # Gema: quatro faces por linha, clara à esquerda (luz do alto à esquerda)
    # e escura à direita; a metade de baixo um tom mais escura.
    for y in range(CRYSTAL_TOP, CRYSTAL_TIP + 1):
        half = crystal_half(y)
        for x in range(c.w):
            u = (x + 0.5 - CRYSTAL_CX) / half
            if abs(u) > 1.0:
                continue
            face = 0 if u < -0.5 else 1 if u < 0.0 else 2 if u < 0.5 else 3
            if y <= CRYSTAL_WAIST:
                tone = [2, 1, 3, 4][face]
            else:
                tone = [3, 2, 4, 5][face]
            c.px(x, y, ramp[tone])
    # Cintura: a aresta mais larga pega luz à esquerda.
    for x in range(c.w):
        u = (x + 0.5 - CRYSTAL_CX) / CRYSTAL_HALF
        if -1.0 <= u < 0.0:
            c.px(x, CRYSTAL_WAIST, ramp[1])
        elif 0.0 <= u <= 1.0:
            c.px(x, CRYSTAL_WAIST, ramp[3])
    # Brilho: a aresta do meio clara no alto e um lampejo na face da esquerda.
    for y in range(CRYSTAL_TOP + 1, CRYSTAL_WAIST - 2):
        c.px(11, y, ramp[0])
    c.px(8, 7, ramp[0])
    c.px(7, 8, ramp[0])
    c.px(9, 13, ramp[1])
    c.px(10, 14, ramp[1])
    ink(c)
    return c


# Orelhas de voo --------------------------------------------------------------

# A orelha direita do Giorgino, preta e caída, apontando para +x a partir da
# raiz (coluna 0, linha 3): a beira de cima pega luz, o lado de dentro é rosa.
EAR = [
    "..HHHHH........",
    ".HkkkkkkHH.....",
    "Hkkkkkkkkkkh...",
    "kkkpppPPkkkkkh.",
    "kkppPPPppkkkkkk",
    "kkkpppppkkkkkk.",
    ".kkkkkkkkkkkk..",
    "..kkkkkkkk.....",
]
EAR_ROOT = (0, 3)
EAR_COLORS = {"k": "#2a2329", "H": "#615e7c", "h": "#433f5a", "p": "#e49aa4", "P": "#f9cfd0"}
EAR_ANGLES = [-0.9, -0.33, 0.23, 0.8]
# Onde a raiz fica no quadro da orelha.
FLAP_ROOT = (4, 10)


def ear_frame(angle):
    c = Canvas(20, 20)
    ca, sa = math.cos(-angle), math.sin(-angle)
    for y in range(c.h):
        for x in range(c.w):
            # Volta quatro pontos do pixel para o desenho deitado e fica com a
            # cor que aparece em pelo menos dois: a borda sai menos serrilhada.
            hits = []
            for sx in (0.25, 0.75):
                for sy in (0.25, 0.75):
                    px, py = x + sx - FLAP_ROOT[0], y + sy - FLAP_ROOT[1]
                    lx = px * ca - py * sa + EAR_ROOT[0]
                    ly = px * sa + py * ca + EAR_ROOT[1]
                    gx, gy = int(math.floor(lx)), int(math.floor(ly))
                    if 0 <= gy < len(EAR) and 0 <= gx < len(EAR[0]) and EAR[gy][gx] != ".":
                        hits.append(EAR[gy][gx])
            if len(hits) >= 2:
                c.px(x, y, EAR_COLORS[max(set(hits), key=hits.count)])
    ink(c, DARK_INK, 1)
    return c


WIND = [
    "...WW...",
    "....vv..",
    ".....vb.",
    "Wv......",
    ".vv.....",
    "..vb....",
    "........",
    "........",
]


def ears_wind():
    c = Canvas(8, 8)
    c.rows(0, 0, WIND, {"W": "#ffffff", "v": "#c6efff", "b": "#6cc3f2"})
    return c


DOT = [
    "..oooo..",
    ".oxxxxo.",
    "oxxxxxxo",
    "oxxxxxxo",
    "oxxxxxxo",
    "oxxxxxxo",
    ".oxxxxo.",
    "..oooo..",
]
# Quanto do miolo enche em cada nível: casas (x, y) a partir do centro.
DOT_FILL = {
    "fill_1": ["........", "........", "........", "...ff...", "...ff...", "........", "........", "........"],
    "fill_2": ["........", "........", "...ff...", "..ffff..", "..ffff..", "...ff...", "........", "........"],
}


def dot(kind):
    """Indicador de ritmo, 8x8: aro e o miolo do estado."""
    c = Canvas(8, 8)
    if kind == "flash":
        c.rows(0, 0, DOT, {"o": "#c6efff", "x": "#ffffff"})
        return c
    core = {
        "empty": "#262335",
        "fill_1": "#262335",
        "fill_2": "#262335",
        "fill_3": "#6cc3f2",
        "ready": "#f7c53a",
        "miss": "#d83a3f",
    }[kind]
    c.rows(0, 0, DOT, {"o": "#7c7b99", "x": core})
    if kind in DOT_FILL:
        c.rows(0, 0, DOT_FILL[kind], {"f": "#6cc3f2"})
    light = {"fill_3": "#c6efff", "ready": "#fff1a8", "miss": "#f0705c"}
    shade = {"fill_3": "#3b7bdc", "ready": "#d99a1c", "miss": "#9c2338"}
    if kind in light:
        c.rows(1, 1, [".LL...", "LL....", "L.....", ".....S", "....SS", "...SS."], {"L": light[kind], "S": shade[kind]})
    if kind == "ready":
        c.px(2, 2, "#ffffff")
    return c


def save_all():
    gen = "Gerado por tools/art/gba_mecanismos.py (2026-12-05)."
    plate(False).save(
        "timed_plate",
        "Placa com tempo, solta: moldura de pedra, disco com o sulco do\n"
        "mostrador e a gema verde apagada.\n%s\n%s" % (gen, THICK),
    )
    plate(True).save(
        "timed_plate_lit",
        "Placa com tempo pisada: o disco afunda, o sulco fica verde e a gema\n"
        "acende. O código desenha o arco do tempo que resta no sulco.\n%s\n%s" % (gen, THICK),
    )
    brazier(False).save(
        "timed_brazier",
        "Braseiro de chão com tempo, apagado: tigela de ferro com cinta de\n"
        "bronze num pé de pedra, com a cinza fria.\n%s\n%s" % (gen, THICK),
    )
    brazier(True).save(
        "timed_brazier_lit",
        "Braseiro de chão com tempo, aceso: as brasas no fundo da tigela.\n"
        "A chama (timed_flame_*) vai por cima.\n%s\n%s" % (gen, THICK),
    )
    for name, rows in (("big", FLAME_BIG), ("mid", FLAME_MID), ("small", FLAME_SMALL)):
        for frame in (1, 2):
            flame(rows, frame).save(
                "timed_flame_%s_%d" % (name, frame),
                "Chama do braseiro com tempo, tamanho %s, quadro %d. Encolhe com o\n"
                "tempo que resta e pisca entre os dois quadros.\n%s" % (name, frame, gen),
            )
    for frame in (1, 2):
        fan(frame).save(
            "fan_%d" % frame,
            "Ventilador, quadro %d: pilar de pedra com a hélice de ferro na frente.\n"
            "Ligado, alterna os dois quadros (o 2 é a hélice girada).\n%s\n%s"
            % (frame, gen, THICK),
        )
    for name in ("right", "left", "up", "down"):
        arrow(name).save(
            "fan_arrow_%s" % name,
            "Seta de bronze no alto do ventilador: sopra para %s.\n%s" % (name, gen),
        )
    ice_floor().save(
        "ice_floor",
        "Gelo liso do chão, que emenda em 32 px: reflexo em diagonal e riscos\n"
        "de luz, sem cristais.\n%s" % gen,
    )
    ice_floor_alt().save(
        "ice_floor_alt",
        "Gelo liso do chão, a outra casa do tabuleiro: reflexo curto e um risco\n"
        "fundo, sem cristais.\n%s" % gen,
    )
    for side in ("top", "bottom", "left", "right"):
        ice_edge(side).save(
            "ice_floor_edge_%s" % side,
            "Beirada da placa de gelo (%s), onde a casa vizinha não tem gelo.\n%s" % (side, gen),
        )
    for view in ("down", "up", "side"):
        for step in (False, True):
            name = "trail_%s%s" % (view, "_step" if step else "")
            trail(view, step).save(
                name,
                "Rastro, %s%s: bolha de lava com crosta escura, rachas acesas e\n"
                "chama na cabeça.\n%s\n%s" % (view, ", passo" if step else "", gen, THICK),
            )
    stake().save(
        "stake",
        "Estaca da guia retrátil: poste de madeira cravado num monte de terra,\n"
        "com uma abraçadeira de ferro e a argola na frente.\n%s\n%s" % (gen, THICK),
    )
    crystal_states = (
        ("crystal", False, False, "apagado, azul"),
        ("crystal_lit", True, False, "aceso, laranja"),
        ("crystal_flash", False, True, "batida no azul, a gema um tom mais clara"),
        ("crystal_lit_flash", True, True, "batida no laranja, a gema um tom mais clara"),
    )
    for name, lit, flash, state in crystal_states:
        crystal(lit, flash).save(
            name,
            "Cristal de sala, %s: gema lapidada de pé no pedestal de pedra.\n"
            "Cada golpe troca a cor e as barreiras azuis e laranja da sala.\n%s\n%s"
            % (state, gen, THICK),
        )
    for i, angle in enumerate(EAR_ANGLES):
        ear_frame(angle).save(
            "ears_flap_%d" % i,
            "Orelha direita batendo no voo, quadro %d (do alto para baixo). A raiz\n"
            "fica no pixel %d,%d; a esquerda é o espelho.\n%s" % (i, FLAP_ROOT[0], FLAP_ROOT[1], gen),
        )
    ears_wind().save("ears_wind", "Risco de vento da batida das orelhas.\n%s" % gen)
    for kind in ("empty", "fill_1", "fill_2", "fill_3", "ready", "miss", "flash"):
        dot(kind).save(
            "ears_dot_%s" % kind,
            "Indicador de ritmo das orelhas de voo: %s.\n%s" % (kind, gen),
        )


if __name__ == "__main__":
    save_all()
