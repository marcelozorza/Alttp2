"""Adereços e peças de mecanismo das dungeons novas no acabamento de GBA
(2026-12-05): os desenhos que tools/art/kennel.py, windmill.py, sky.py,
boomerang.py e fusion.py faziam de forma simples, agora com volume, luz do
alto à esquerda e contorno de tinta.

- dog_bowl (20x10) e kennel_bars (20x22): a tigela de lata com ração e a
  portinhola de grade enferrujada do canil.
- flour_sack (18x22), flour_dust (32x32), gear (24x24) e sky_window (22x20):
  o saco de farinha, a farinha no assoalho, a engrenagem de madeira e a
  janela de céu do moinho.
- sky_column (20x48), pennants (32x18), hole_sky (32x32) e hole_sky_wide
  (192x128): a coluna branca, as bandeirolas e o céu no fundo dos buracos da
  torre suspensa. Os céus emendam com eles mesmos nos quatro lados. O jogo
  usa o largo, recortado pela posição de cada casa; o de 32 fica como fundo
  de reserva do tema (hole_fill).
- eye_switch e eye_switch_open (24x26) e eye_door_mark (16x9): o olho de
  pedra fechado e aberto e o olho na porta do olho. Fechado, pálpebra e
  runas apagadas; aberto, olho roxo e runas acesas.
- eternal_ice e eternal_ice_top (32x32): o gelo eterno, um bloco liso de gelo
  azul quase preto com veios claros, sem cristais (Marcelo vetou cristais de
  gelo no cenário). Mesmo corte do gelo grosso: topo e face.
- iron_wall (32x32): a muralha de ferro, uma placa rebitada por casa.

Cada desenho mantém o nome e o tamanho de antes, porque o código posiciona
pelo tamanho (world/dungeon_theme.gd, mechanics/eye_switch.gd,
mechanics/mech_door.gd, obstacles/eternal_ice.gd, obstacles/iron_wall.gd).
As folhas do Magnific em /mnt/project-files/dungeons-gba/magnific/aderecos/
serviram só de guia: os desenhos são pequenos e foram feitos à mão aqui.

Os geradores antigos regravariam a versão simples: depois deles, rode este.

Uso: cd tools/art && python3 gba_aderecos.py && python3 ../pixel_svg.py
"""

import math

from canvas import Canvas, load, noise
from scene_objects import (
    BLACK,
    INK,
    INK_SOFT,
    ST_0,
    ST_1,
    ST_2,
    ST_3,
    ST_4,
    ST_5,
    ST_6,
    ST_7,
    ST_8,
    ST_9,
    ST_10,
    ST_11,
    ST_12,
    ST_13,
    WOOD_1,
    WOOD_2,
    WOOD_3,
    WOOD_4,
    WOOD_5,
    WOOD_6,
    WOOD_7,
    WOOD_8,
    WOOD_9,
    hline,
    ink2,
    vline,
)
from thicken import MARK

WHITE = "#ffffff"
CREAM = "#f4f1ea"
FUR_1 = "#c7c1cf"
FUR_0 = "#8d8798"
RUST_0 = "#744c38"
RUST_1 = "#c85a1e"
RUST_2 = "#f08c2e"
SKY_0 = "#203070"
SKY_1 = "#305cba"
SKY_2 = "#3b7bdc"
SKY_3 = "#52a0e8"
SKY_4 = "#6cc3f2"
SKY_5 = "#c6efff"
NAVY_0 = "#141a3c"
NAVY_1 = "#1a2452"
NAVY_2 = "#27409a"
FROST_0 = "#7094c6"
FROST_1 = "#9dbbe1"
FROST_2 = "#cfe0f4"
RED_D = "#9c2338"
RED_M = "#d83a3f"
RED_L = "#f0705c"
PURPLE_0 = "#1f1238"
PURPLE_1 = "#3f2468"
PURPLE_2 = "#55308f"
PURPLE_3 = "#8a59d0"
PURPLE_4 = "#c3a0f0"

TAIL = "Gerado por tools/art/gba_aderecos.py (acabamento de GBA de 2026-12-05).\n"
INKED = TAIL + MARK.lstrip("# ")


def pick(ramp, t):
    """Tom de uma rampa (do claro ao escuro) para t de 0 a 1."""
    t = min(max(t, 0.0), 0.999)
    return ramp[int(t * len(ramp))]


# ---------------------------------------------------------------- canil


def dog_bowl():
    c = Canvas(20, 10)
    steel = [ST_11, ST_12, ST_10, ST_9, ST_8, ST_7, ST_6]
    # Parede de fora, de lata: luz forte a um quarto da esquerda.
    for y in (6, 7):
        x0, x1 = (2, 17) if y == 6 else (3, 16)
        for x in range(x0, x1 + 1):
            t = (x - 2) / 15
            c.px(x, y, pick(steel, t + (0.15 if y == 7 else 0.0)))
    c.px(13, 6, RUST_1)
    c.px(12, 7, RUST_0)
    # Aro: atrás, a borda de cima; nos lados e na frente o lábio claro.
    hline(c, 5, 14, 2, ST_10)
    hline(c, 5, 8, 2, ST_12)
    for y in (3, 4):
        c.px(2 + (y == 3), y, ST_12)
        c.px(3 + (y == 3), y, ST_9)
        c.px(16 - (y == 3), y, ST_7)
        c.px(17 - (y == 3), y, ST_8)
    c.px(2, 4, ST_13)
    hline(c, 2, 17, 5, ST_12)
    hline(c, 3, 7, 5, ST_13)
    c.px(4, 5, WHITE)
    hline(c, 14, 17, 5, ST_10)
    # Ração: um monte de bolinhas marrons que passa da borda de trás.
    for y in (2, 3, 4):
        lo, hi = {2: (7, 12), 3: (5, 14), 4: (4, 15)}[y]
        for x in range(lo, hi + 1):
            n = noise(x, y, 5)
            if y == 2:
                color = WOOD_7 if n < 35 else WOOD_5
            elif y == 3:
                color = WOOD_7 if n < 18 else WOOD_5 if n < 60 else WOOD_3
            else:
                color = WOOD_5 if n < 20 else WOOD_3 if n < 70 else WOOD_1
            c.px(x, y, color)
    c.px(8, 2, WOOD_8)
    c.px(11, 3, WOOD_8)
    c.px(6, 3, WOOD_7)
    ink2(c)
    c.save("dog_bowl", "Tigela de ração de lata, no chão junto da parede.\n" + INKED)


def kennel_bars():
    c = Canvas(20, 22)
    # Moldura de ferro de 2 pixels, clara no alto e à esquerda.
    c.rect(2, 2, 16, 18, ST_8)
    hline(c, 2, 17, 2, ST_11)
    hline(c, 2, 17, 3, ST_9)
    vline(c, 2, 2, 19, ST_10)
    vline(c, 3, 3, 18, ST_9)
    hline(c, 3, 17, 18, ST_6)
    hline(c, 2, 17, 19, ST_5)
    vline(c, 17, 3, 19, ST_5)
    vline(c, 16, 4, 18, ST_7)
    c.px(2, 2, ST_12)
    # Rebites nos cantos.
    for x, y in ((3, 3), (15, 3), (3, 17), (15, 17)):
        c.px(x, y, ST_13)
        c.px(x + 1, y, ST_6)
        if y < 17:
            c.px(x, y + 1, ST_6)
    # Fundo escuro do canil, mais preto embaixo.
    c.rect(4, 4, 12, 14, BLACK)
    hline(c, 4, 15, 4, ST_1)
    vline(c, 4, 5, 17, INK_SOFT)
    # Grades: barras de 2 pixels, luz à esquerda, e uma travessa.
    for x in (5, 9, 13):
        vline(c, x, 4, 17, ST_10)
        vline(c, x + 1, 4, 17, ST_6)
    hline(c, 4, 15, 10, ST_9)
    hline(c, 4, 15, 11, ST_5)
    for x in (5, 9, 13):
        c.px(x, 10, ST_12)
    # Ferrugem: nas juntas, no pé das barras e escorrendo da moldura.
    for x, y, color in (
        (6, 11, RUST_1),
        (6, 12, RUST_0),
        (10, 12, RUST_1),
        (13, 15, RUST_1),
        (14, 16, RUST_0),
        (5, 16, RUST_0),
        (6, 17, RUST_1),
        (10, 17, RUST_2),
        (9, 17, RUST_1),
        (14, 11, RUST_2),
        (12, 11, RUST_1),
        (16, 9, RUST_1),
        (16, 10, RUST_0),
        (2, 13, RUST_1),
        (3, 14, RUST_0),
        (11, 19, RUST_1),
        (12, 19, RUST_0),
        (7, 18, RUST_1),
    ):
        c.px(x, y, color)
    ink2(c)
    c.save(
        "kennel_bars",
        "Portinhola de canil com grade enferrujada, pendurada na face da parede.\n" + INKED,
    )


# ---------------------------------------------------------------- moinho


def flour_sack():
    c = Canvas(18, 22)
    cloth = [WHITE, CREAM, FUR_1, FUR_0]
    # Corpo em pera, caído e mais gordo embaixo.
    half = {7: 3.4, 8: 4.4, 9: 5.2, 10: 5.8, 11: 6.3, 12: 6.6, 18: 6.9, 19: 6.3}
    for y in range(7, 20):
        hw = half.get(y, 7.0)
        for x in range(2, 16):
            dx = (x + 0.5 - 9.0) / hw
            if abs(dx) > 1.0:
                continue
            t = 0.22 + 0.5 * dx + (0.25 if y > 17 else 0.0) - (0.15 if y < 11 else 0.0)
            c.px(x, y, pick(cloth, t))
    hline(c, 4, 14, 19, FUR_0)
    # Pregas que descem do nó e se abrem no corpo.
    for x, y in ((7, 9), (6, 10), (6, 11), (11, 9), (12, 10), (12, 11), (13, 12)):
        c.px(x, y, FUR_1 if x < 10 else FUR_0)
    for x, y in ((4, 15), (5, 16), (13, 16), (12, 17)):
        c.px(x, y, FUR_1 if x < 10 else FUR_0)
    # Espiga de trigo estampada na frente.
    for x, y, color in (
        (8, 12, WOOD_6),
        (9, 12, WOOD_5),
        (8, 13, WOOD_5),
        (9, 13, WOOD_4),
        (10, 13, WOOD_5),
        (8, 14, WOOD_4),
        (9, 14, WOOD_3),
        (10, 14, WOOD_4),
        (9, 15, WOOD_3),
        (9, 16, WOOD_3),
    ):
        c.px(x, y, color)
    # Nó: o cordão e o tufo de pano amassado em cima, mais largo que o nó.
    hline(c, 7, 11, 6, WOOD_5)
    c.px(7, 6, WOOD_6)
    c.px(11, 6, WOOD_3)
    c.px(12, 7, WOOD_3)
    c.px(12, 8, WOOD_2)
    tuft = [
        ".W..C...W..F.",
        "WWCWWCWCCFCF.",
        ".CWWCWCCFCFFF",
        "...CWCFCF....",
        "....CF.CF....",
    ]
    c.rows(3, 1, tuft, {"W": WHITE, "C": CREAM, "F": FUR_1})
    c.px(14, 3, FUR_0)
    c.px(13, 3, FUR_0)
    ink2(c)
    c.save("flour_sack", "Saco de farinha encostado na parede do moinho.\n" + INKED)


def flour_dust():
    """Farinha derramada no assoalho: pó, não monte. Três manchas de beira
    irregular, cheias no miolo, em xadrez no meio do caminho e em grãos
    soltos na beira, com a madeira aparecendo por baixo. O monte de bolhas
    soltas de antes, e um monte cheio, liam como um bicho branco no chão
    (revisão de 2026-12-05)."""
    c = Canvas(32, 32)
    piles = [(14.0, 14.5, 9.0, 4.4), (21.0, 20.0, 5.5, 2.6)]

    def spread(x, y):
        best = 9.0
        for px, py, rx, ry in piles:
            d = ((x + 0.5 - px) / rx) ** 2 + ((y + 0.5 - py) / ry) ** 2
            best = min(best, d)
        # Beira irregular: o ruído empurra a borda para dentro e para fora.
        return best + (noise(x, y, 43) - 50) / 130.0

    for y in range(4, 28):
        for x in range(2, 30):
            d = spread(x, y)
            n = noise(x, y, 41)
            if d < 0.25 and n < 50:
                c.px(x, y, WHITE if n < 20 else CREAM)
            elif d < 0.75 and ((x + y) % 2 == 0 or n < 35):
                c.px(x, y, CREAM)
            elif d < 1.2 and (x + y) % 2 == 0 and n < 60:
                c.px(x, y, CREAM if n < 40 else WOOD_9)
            elif d < 2.0 and n < 10:
                c.px(x, y, WOOD_9)
    c.save("flour_dust", "Farinha espalhada pelo assoalho do moinho.\n" + TAIL)


def gear():
    c = Canvas(24, 24)
    cx, cy = 12.0, 12.0
    # Dentes: oito, cada um um quadrado girado com a borda de cima clara.
    for y in range(24):
        for x in range(24):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            tooth = abs(((a / (math.pi / 4)) + 0.5) % 1.0 - 0.5) < 0.2
            if r <= 7.4 or (tooth and r <= 9.6):
                light = -(dx + dy) / max(r, 0.01)
                edge = r > 6.2
                if edge:
                    color = WOOD_7 if light > 0.5 else (WOOD_5 if light > -0.4 else WOOD_2)
                else:
                    # Tábuas da roda, com junta escura a cada quatro linhas.
                    color = WOOD_4 if y % 5 else WOOD_2
                    if y % 5 == 1:
                        color = WOOD_5
                c.px(x, y, color)
    # Sulco em volta do cubo.
    for y in range(24):
        for x in range(24):
            r = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if 4.4 < r <= 5.4:
                c.px(x, y, WOOD_2 if (x + y) > 23 else WOOD_3)
    # Cubo de ferro com o eixo e quatro parafusos.
    for y in range(24):
        for x in range(24):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy)
            if r <= 3.6:
                light = -(dx + dy) / max(r, 0.01)
                c.px(x, y, ST_11 if light > 0.5 else (ST_8 if light > -0.5 else ST_5))
    c.rect(11, 11, 2, 2, BLACK)
    c.px(11, 11, ST_1)
    for x, y in ((9, 9), (14, 9), (9, 14), (14, 14)):
        c.px(x, y, ST_13 if x + y < 24 else ST_3)
    ink2(c)
    c.save("gear", "Engrenagem de madeira na face da parede do moinho.\n" + INKED)


def sky_window():
    c = Canvas(22, 20)
    # Moldura de madeira, clara no alto e à esquerda, com o peitoril embaixo.
    c.rect(2, 2, 18, 16, WOOD_4)
    hline(c, 2, 19, 2, WOOD_7)
    vline(c, 2, 2, 17, WOOD_6)
    vline(c, 19, 3, 17, WOOD_2)
    hline(c, 3, 18, 3, WOOD_5)
    # Céu: mais escuro no alto, claro perto do horizonte.
    for y in range(4, 15):
        for x in range(4, 18):
            t = (y - 4) / 11
            c.px(x, y, SKY_1 if t < 0.25 else SKY_2 if t < 0.6 else SKY_3 if t < 0.85 else SKY_4)
    # Nuvem grande à esquerda e uma pequena à direita.
    cloud = [
        "...WW....",
        "..WWWW.W.",
        ".WWWWWWWW",
        "WWWWLWWLL",
        "LLLLLLLL.",
    ]
    c.rows(4, 9, cloud, {"W": WHITE, "L": SKY_5})
    c.rows(13, 6, [".WW.", "WWWL", ".LL."], {"W": WHITE, "L": SKY_5})
    # Sombra da moldura no vidro e o brilho do vidro.
    hline(c, 4, 17, 4, SKY_0)
    vline(c, 4, 4, 8, SKY_0)
    c.px(5, 5, SKY_3)
    c.px(12, 5, SKY_3)
    # Mainel no meio.
    vline(c, 10, 4, 14, WOOD_6)
    vline(c, 11, 4, 14, WOOD_3)
    # Peitoril.
    hline(c, 2, 19, 15, WOOD_8)
    hline(c, 2, 19, 16, WOOD_5)
    hline(c, 2, 19, 17, WOOD_2)
    c.px(2, 15, WOOD_9)
    ink2(c)
    c.save("sky_window", "Janela de céu na face da parede do moinho.\n" + INKED)


# ---------------------------------------------------------------- torre suspensa


MARBLE = [WHITE, CREAM, ST_13, ST_12, ST_11, ST_10]


def _cylinder(x, x0, x1):
    """Tom de mármore numa coluna de x0 a x1, com o brilho a um terço."""
    t = (x - x0) / max(1, x1 - x0)
    return pick(MARBLE, abs(t - 0.28) * 1.55)


def sky_column():
    c = Canvas(20, 48)
    # Fuste com caneluras: a cada três pixels um sulco um tom mais escuro.
    for y in range(10, 40):
        for x in range(4, 16):
            color = _cylinder(x, 4, 15)
            if (x - 4) % 3 == 2:
                color = MARBLE[min(len(MARBLE) - 1, MARBLE.index(color) + 2)]
            c.px(x, y, color)
    # Capitel: o colarinho azul, o equino e o ábaco largo.
    for x in range(3, 17):
        c.px(x, 9, SKY_2 if x < 13 else NAVY_2)
        c.px(x, 8, SKY_4 if x < 10 else SKY_2)
    for y in (5, 6, 7):
        for x in range(3 - (y < 7), 17 + (y < 7)):
            c.px(x, y, _cylinder(x, 2, 17))
    hline(c, 2, 17, 7, ST_11)
    for y in (2, 3, 4):
        for x in range(2, 18):
            c.px(x, y, WHITE if y == 2 and x < 12 else CREAM if y < 4 else ST_12)
    hline(c, 2, 17, 4, ST_10)
    c.px(17, 3, ST_11)
    c.px(17, 2, ST_12)
    # Base: toro azul e o plinto.
    for x in range(3, 17):
        c.px(x, 40, SKY_4 if x < 10 else SKY_2)
        c.px(x, 41, SKY_2 if x < 13 else NAVY_2)
    for y in (42, 43):
        for x in range(2, 18):
            c.px(x, y, _cylinder(x, 2, 17))
    for x in range(2, 18):
        c.px(x, 44, ST_11 if x < 12 else ST_10)
        c.px(x, 45, ST_9)
    hline(c, 2, 9, 42, WHITE)
    # Sombra do capitel no alto do fuste.
    for x in range(4, 16):
        c.px(x, 10, ST_11 if x < 12 else ST_10)
    ink2(c)
    c.save("sky_column", "Coluna branca da torre suspensa, encostada na parede.\n" + INKED)


def pennants():
    c = Canvas(32, 18)

    def rope_y(x):
        t = (x - 15.5) / 15.5
        return int(round(2 + 4 * (1 - t * t)))

    flags = [
        (2, [SKY_4, SKY_2, NAVY_2]),
        (9, [WHITE, ST_13, ST_10]),
        (17, [RED_L, RED_M, RED_D]),
        (24, [SKY_4, SKY_2, NAVY_2]),
    ]
    for left, (light, mid, dark) in flags:
        top = max(rope_y(x) for x in range(left, left + 6)) + 1
        for y in range(top, top + 10):
            half = 3.0 * (1 - (y - top) / 10)
            for x in range(left, left + 6):
                if abs(x + 0.5 - (left + 3.0)) <= half + 0.2:
                    side = x - left
                    color = light if side <= 1 else mid if side <= 3 else dark
                    c.px(x, y, color)
        hline(c, left, left + 5, top, dark)
        c.px(left + 1, top + 1, WHITE if light != WHITE else ST_13)
    for x in range(32):
        y = rope_y(x)
        c.px(x, y, WOOD_7 if x % 3 else WOOD_5)
        if c.get(x, y + 1) is None:
            c.px(x, y + 1, WOOD_3)
    # Pregos nas duas pontas.
    for x in (0, 31):
        c.px(x, 1, ST_11)
    c.outline(INK)
    c.save(
        "pennants",
        "Bandeirolas da torre suspensa, penduradas na face da parede. A corda\n"
        "chega às duas bordas na mesma altura, para emendar com a vizinha.\n" + TAIL,
    )


def _cloud_row(c, base, puffs, colors):
    """Fileira de nuvens: bolhas sobre uma base reta em y = base, que dão a
    volta na borda. colors: luz, corpo, sombra e beira de baixo."""
    light, body, shade, rim = colors

    def inside(x, y):
        if y > base + 2:
            return None
        for px, r in puffs:
            for ox in (-32, 0, 32):
                dx, dy = x + 0.5 - px - ox, y + 0.5 - base
                if dx * dx + dy * dy <= r * r:
                    return dx, dy, r
        return None

    for x in range(32):
        rows = [y for y in range(base - 8, base + 3) if inside(x, y)]
        if not rows:
            continue
        top = rows[0]
        # Luz no alto de cada bolha, um pixel a mais à esquerda dela.
        lit = 2 if inside(x + 1, top - 1) is None else 1
        for y in rows:
            if y >= base + 2:
                color = rim
            elif y >= base + 1:
                color = shade
            elif y - top < lit:
                color = light
            else:
                color = body
            c.px(x, y % 32, color)


def hole_sky():
    c = Canvas(32, 32, SKY_2)
    # Nuvens vistas de cima: uma perto, branca, e uma longe, azulada, em
    # alturas e lados diferentes, para as casas vizinhas formarem um
    # desencontro de tijolo e não colunas. A de longe dá a volta na borda.
    near = [(4.0, 3.4), (9.0, 5.2), (15.0, 4.0), (20.0, 2.8)]
    far = [(23.0, 2.4), (27.5, 3.4), (32.0, 2.2)]
    # Revisão de 2026-12-05: com as nuvens brancas de miolo cheio, a mesma
    # casa repetida num buraco comprido virava uma fileira de nuvens iguais,
    # a coisa mais forte da sala. O miolo agora é azul-claro e só a crista
    # de cima é branca; a de longe quase some no céu. (Duas camadas
    # contínuas de nuvem, testadas, viravam listras de onda.) Quebrar a
    # repetição de vez pede código: um céu maior que a casa, desenhado
    # pela posição no mapa.
    _cloud_row(c, 11, near, (WHITE, SKY_4, SKY_3, SKY_3))
    _cloud_row(c, 27, far, (SKY_4, SKY_3, SKY_3, SKY_3))
    # Pontinhos de brilho no céu limpo.
    for x, y in ((29, 18), (5, 22), (24, 2)):
        c.px(x, y, SKY_3)
    c.save(
        "hole_sky",
        "Fundo do buraco da torre suspensa: o céu com nuvens vistas de cima.\n"
        "Emenda com ele mesmo nos quatro lados.\n" + TAIL,
    )
    hole_sky_wide()


# Céu largo do fundo dos buracos (2026-12-05): 6 por 4 casas. O MapView recorta
# dele o pedaço da posição de cada casa no mapa (DungeonTheme.hole_fill_wide),
# então um buraco grande mostra nuvens de tamanhos e alturas diferentes, e não
# a mesma nuvem em grade a cada 32 pixels. Com 4 por 3 casas, a nuvem grande
# ainda voltava a cada 4 casas numa sala comprida e formava fileira.
WIDE_W, WIDE_H = 192, 128
# Nuvens: centro x, linha da base, bolhas (deslocamento x, altura sobre a
# base, raio) e se é de perto (branca) ou de longe (azulada, menor e chata).
WIDE_CLOUDS = [
    (24, 28, [(-15, 2, 4.5), (-8, 4, 6.5), (0, 6, 8.5), (8, 4, 6.5), (15, 1, 4.5)], True),
    (92, 16, [(-6, 2, 4.0), (0, 4, 5.5), (6, 2, 4.0)], True),
    (150, 44, [(-13, 2, 4.5), (-5, 5, 7.0), (4, 6, 7.5), (12, 2, 5.0)], True),
    (60, 70, [(-4, 2, 3.5), (2, 3, 4.5), (7, 1, 3.0)], True),
    (122, 96, [(-17, 1, 4.0), (-10, 3, 5.5), (-2, 5, 7.0), (6, 3, 6.0), (13, 1, 4.0)], True),
    (16, 112, [(-3, 2, 3.5), (3, 3, 4.0)], True),
    (176, 120, [(-4, 2, 3.0), (2, 3, 4.0), (7, 1, 3.0)], True),
    (62, 40, [(-8, 1, 3.0), (-2, 2, 4.0), (4, 2, 3.5), (9, 0, 2.5)], False),
    (172, 78, [(-5, 1, 2.5), (0, 2, 3.5), (5, 1, 2.8)], False),
    (100, 58, [(-5, 1, 3.0), (1, 2, 4.0), (6, 1, 3.0)], False),
    (30, 84, [(-6, 1, 2.5), (-1, 2, 3.5), (5, 1, 3.0)], False),
]


def _wide_cloud(c, cx, base, puffs, colors):
    """Uma nuvem de bolhas sobre a base reta, que dá a volta nas quatro bordas
    do céu largo. puffs: deslocamento x, altura sobre a base e raio de cada
    bolha. colors: luz, corpo, sombra e beira de baixo."""
    light, body, shade, rim = colors

    def lift(y):
        return (y - base + WIDE_H // 2) % WIDE_H - WIDE_H // 2

    def inside(x, y):
        dy = lift(y)
        if dy > 1:
            return False
        for ox, oy, r in puffs:
            dx = (x - cx - ox + WIDE_W // 2) % WIDE_W - WIDE_W // 2
            if (dx + 0.5) ** 2 + (dy + oy + 0.5) ** 2 <= r * r:
                return True
        return False

    for x in range(WIDE_W):
        for y in range(WIDE_H):
            if not inside(x, y):
                continue
            dy = lift(y)
            if dy >= 1:
                color = rim
            elif dy >= -1:
                color = shade
            elif not inside(x, y - 1) or not inside(x - 1, y - 1):
                color = light
            else:
                color = body
            c.px(x, y, color)


def hole_sky_wide():
    c = Canvas(WIDE_W, WIDE_H, SKY_2)
    # As de longe primeiro, para as de perto passarem por cima.
    for cx, base, puffs, near in sorted(WIDE_CLOUDS, key=lambda cloud: cloud[3]):
        colors = (WHITE, SKY_4, SKY_3, SKY_3) if near else (SKY_4, SKY_3, SKY_3, SKY_3)
        _wide_cloud(c, cx, base, puffs, colors)
    # Pontinhos de brilho no céu limpo.
    for x, y in ((70, 6), (6, 44), (110, 30), (34, 56), (182, 98), (84, 108), (16, 96), (128, 70), (160, 20)):
        if c.get(x, y) == SKY_2:
            c.px(x, y, SKY_3)
    c.save(
        "hole_sky_wide",
        "Céu largo do fundo dos buracos da torre suspensa, 6 por 4 casas, com nuvens\n"
        "de tamanhos e alturas diferentes. Emenda com ele mesmo nos quatro lados.\n"
        "O jogo recorta dele o pedaço da posição de cada casa (hole_fill_wide).\n" + TAIL,
    )
    # A casa de buraco com chão ao norte (de sky.py) guarda a beira e a face
    # em cima e mostra o céu embaixo: as linhas 15 a 31 vêm do canto do céu
    # largo. No jogo, o MapView pinta por cima delas o pedaço do céu largo da
    # posição da casa.
    face = load("hole_face_sky")
    for y in range(15, 32):
        for x in range(32):
            face.px(x, y, c.get(x, y))
    face.save(
        "hole_face_sky",
        "Buraco da torre suspensa com chão ao norte: beira, face de pedra e o céu.\n"
        "A metade de baixo é a de hole_sky_wide (tools/art/gba_aderecos.py).",
    )


# ---------------------------------------------------------------- olho de pedra


def _eye_block(c, lit):
    """Bloco de pedra do olho: topo claro com runas, face mais escura."""
    for y in range(2, 9):
        for x in range(2, 22):
            c.px(x, y, ST_10 if noise(x, y, 9) > 12 else ST_9)
    hline(c, 2, 21, 2, ST_12)
    vline(c, 2, 2, 8, ST_11)
    vline(c, 21, 3, 8, ST_8)
    for y in range(9, 24):
        for x in range(2, 22):
            c.px(x, y, ST_7 if noise(x, y, 11) > 10 else ST_6)
    hline(c, 2, 21, 9, ST_5)
    vline(c, 2, 10, 23, ST_8)
    vline(c, 21, 10, 23, ST_5)
    hline(c, 2, 21, 23, ST_4)
    # Runas no topo: um losango e dois traços.
    rune, glow = (PURPLE_4, PURPLE_3) if lit else (ST_6, ST_7)
    for x, y in ((11, 3), (12, 3), (10, 4), (13, 4), (10, 5), (13, 5), (11, 6), (12, 6)):
        c.px(x, y, rune)
    for x in (5, 6, 7, 16, 17, 18):
        c.px(x, 5, glow)
    if lit:
        for x, y in ((11, 4), (12, 4), (11, 5), (12, 5)):
            c.px(x, y, PURPLE_2)


def _almond(x):
    """Meia altura da amêndoa do olho na coluna x (0 fora dela)."""
    dx = (x + 0.5 - 12.0) / 7.5
    return 0.0 if abs(dx) >= 1.0 else math.sqrt(1.0 - dx * dx)


def eye_switch(open_eye):
    c = Canvas(24, 26)
    _eye_block(c, open_eye)
    cy = 16.0
    if open_eye:
        # Olho aberto: o branco numa órbita de tinta, a íris roxa e a pupila.
        for x in range(4, 20):
            h = _almond(x)
            if not h:
                continue
            top, bottom = int(round(cy - 4.4 * h)), int(round(cy + 3.6 * h))
            for y in range(top, bottom + 1):
                r = math.hypot(x + 0.5 - 12.0, y + 0.5 - cy)
                color = WHITE if x + y < 27 else ST_12
                if r <= 3.3:
                    color = PURPLE_3 if x + y < 28 else PURPLE_2
                c.px(x, y, color)
            c.px(x, top, INK)
            c.px(x, top - 1, ST_4)
            c.px(x, bottom, ST_3)
            c.px(x, bottom + 1, ST_9)
        for x in range(6, 18):
            if c.get(x, 13) == WHITE:
                c.px(x, 13, ST_12)
        c.rect(11, 15, 2, 2, PURPLE_0)
        c.px(12, 14, PURPLE_0)
        c.px(10, 14, WHITE)
        c.px(13, 18, PURPLE_4)
    else:
        # Olho fechado: a mesma amêndoa do aberto, com a pálpebra de pedra
        # descida, clara em cima, e a linha dos cílios curvada para baixo.
        for x in range(4, 20):
            h = _almond(x)
            if not h:
                continue
            top, bottom = int(round(cy - 4.4 * h)), int(round(cy + 3.6 * h))
            line = int(round(cy - 0.4 + 2.4 * h))
            for y in range(top, bottom + 1):
                c.px(x, y, ST_10 if y - top < 2 else ST_8 if y < line else ST_6)
            c.px(x, top, INK)
            c.px(x, top - 1, ST_4)
            c.px(x, line, INK)
            c.px(x, bottom, ST_3)
            c.px(x, bottom + 1, ST_9)
        for x in (8, 12, 15):
            line = int(round(cy - 0.4 + 2.4 * _almond(x)))
            c.px(x, line + 1, INK)
    ink2(c)
    if open_eye:
        name = "eye_switch_open"
        comment = (
            "Olho de pedra aberto, depois de acertado pelo osso: olho roxo\n"
            "e runas acesas no topo.\n"
        )
    else:
        name = "eye_switch"
        comment = (
            "Olho de pedra fechado: só o osso bumerangue o abre. Pálpebra\n"
            "descida e runas apagadas.\n"
        )
    c.save(name, comment + INKED)


def eye_door_mark():
    c = Canvas(16, 9)
    for y in range(9):
        for x in range(16):
            dx, dy = (x + 0.5 - 8.0) / 8.0, (y + 0.5 - 4.5) / 4.5
            if dx * dx + dy * dy > 1.0:
                continue
            r = math.hypot(x + 0.5 - 8.0, y + 0.5 - 4.5)
            color = WHITE if x + y < 12 else ST_12
            if r <= 2.6:
                color = PURPLE_3 if x + y < 13 else PURPLE_2
            c.px(x, y, color)
    c.rect(7, 3, 2, 3, PURPLE_0)
    c.px(6, 3, PURPLE_4)
    for y in range(9):
        for x in range(16):
            near = ((1, 0), (-1, 0), (0, 1), (0, -1))
            if c.get(x, y) and not all(c.get(x + dx, y + dy) for dx, dy in near):
                c.px(x, y, ST_0)
    c.save(
        "eye_door_mark",
        "Olho aberto na porta do olho: a porta abre com os olhos de pedra.\n" + TAIL,
    )


# ---------------------------------------------------------------- fusão


def _ice_top(c, y0, y1):
    """Topo liso do gelo eterno, de y0 a y1, com brilho e veios."""
    for y in range(y0, y1 + 1):
        for x in range(32):
            c.px(x, y, NAVY_1 if (x + y) % 32 > 3 else NAVY_0)
    # Duas faixas de brilho em diagonal, como no gelo comum.
    for y in range(y0, y1 + 1):
        for x in range(32):
            k = (x + (y - y0)) % 32
            if k in (14, 15, 16):
                c.px(x, y, SKY_0)
            if k == 19:
                c.px(x, y, SKY_0)
    # Veio claro, fino e torto.
    vein = ((4, 3), (5, 4), (6, 4), (7, 5), (8, 5), (9, 6), (10, 7), (10, 8), (11, 9))
    for x, y in vein:
        if y0 <= y <= y1:
            c.px(x, y, FROST_0)
    if y0 <= 5 <= y1:
        c.px(7, 5, FROST_2)
    # Brilho no canto de cima à esquerda.
    for x, y in ((1, 1), (2, 1), (3, 1), (1, 2), (1, 3)):
        if y0 <= y <= y1:
            c.px(x, y, SKY_1)


def eternal_ice():
    top = Canvas(32, 32)
    _ice_top(top, 0, 31)
    hline(top, 0, 31, 0, NAVY_2)
    vline(top, 0, 0, 31, NAVY_2)
    vline(top, 31, 0, 31, NAVY_0)
    for x, y in ((18, 17), (19, 18), (19, 19), (20, 20), (21, 20), (22, 21), (23, 22), (23, 23)):
        top.px(x, y, FROST_0)
    top.px(20, 20, FROST_1)
    top.save(
        "eternal_ice_top",
        "Gelo eterno, o topo das casas com outra casa de gelo ao sul: gelo liso\n"
        "azul quase preto, com brilho e veios claros, sem cristais.\n" + TAIL,
    )
    face = Canvas(32, 32)
    _ice_top(face, 0, 10)
    hline(face, 0, 31, 0, NAVY_2)
    vline(face, 0, 0, 10, NAVY_2)
    vline(face, 31, 0, 10, NAVY_0)
    # Quina de cima, com a geada que pega luz.
    hline(face, 0, 31, 11, FROST_1)
    hline(face, 0, 31, 12, SKY_1)
    face.px(0, 11, FROST_2)
    face.px(1, 11, FROST_2)
    # Face: quase preta, mais roxa embaixo, com reflexos verticais.
    for y in range(13, 30):
        for x in range(32):
            color = NAVY_0 if y < 23 else PURPLE_0
            if x in (3, 4) and y < 26:
                color = NAVY_1
            if x == 9 and 15 <= y <= 20:
                color = NAVY_1
            face.px(x, y, color)
    vline(face, 0, 12, 29, NAVY_1)
    vline(face, 31, 12, 29, BLACK)
    for x, y in ((20, 15), (21, 16), (21, 17), (22, 18), (23, 19), (24, 19), (25, 20), (25, 21)):
        face.px(x, y, FROST_0)
    face.px(22, 18, FROST_1)
    hline(face, 0, 31, 30, PURPLE_1)
    hline(face, 0, 31, 31, INK)
    face.save(
        "eternal_ice",
        "Gelo eterno, a casa de baixo: o topo liso, a quina de geada e a face\n"
        "quase preta com veios claros. Só o lança-chamas derrete.\n" + TAIL,
    )


def iron_wall():
    c = Canvas(32, 32, ST_5)
    # Chanfro da placa: claro no alto e à esquerda, escuro embaixo e à direita.
    hline(c, 0, 31, 0, ST_10)
    vline(c, 0, 0, 31, ST_9)
    hline(c, 1, 31, 1, ST_8)
    vline(c, 1, 1, 30, ST_7)
    hline(c, 1, 31, 30, ST_2)
    hline(c, 0, 31, 31, ST_1)
    vline(c, 30, 1, 30, ST_2)
    vline(c, 31, 0, 31, ST_1)
    # Painel fundo no meio: entalhe escuro em cima e à esquerda.
    c.rect(6, 6, 20, 20, ST_4)
    hline(c, 6, 25, 6, ST_1)
    vline(c, 6, 6, 25, ST_1)
    hline(c, 7, 25, 7, ST_2)
    vline(c, 7, 7, 25, ST_2)
    hline(c, 7, 25, 25, ST_7)
    vline(c, 25, 7, 25, ST_7)
    # Travas em X no painel: barras de ferro com a quina de cima clara.
    for i in range(8, 25):
        for x, y in ((i, i), (32 - i, i)):
            c.px(x, y, ST_7)
            c.px(x + 1, y, ST_6)
            if c.get(x, y - 1) == ST_4:
                c.px(x, y - 1, ST_9)
            if c.get(x, y + 1) == ST_4:
                c.px(x, y + 1, ST_2)
    for x, y in ((16, 15), (15, 16), (16, 16), (15, 15)):
        c.px(x, y, ST_9)
    c.px(15, 15, ST_12)
    c.px(16, 16, ST_3)
    # Rebites na moldura: cantos e meios.
    for x, y in ((3, 3), (15, 3), (27, 3), (3, 15), (27, 15), (3, 27), (15, 27), (27, 27)):
        c.px(x, y, ST_12)
        c.px(x + 1, y, ST_8)
        c.px(x, y + 1, ST_7)
        c.px(x + 1, y + 1, ST_2)
        c.px(x + 2, y + 1, ST_1)
        c.px(x + 1, y + 2, ST_1)
    c.save(
        "iron_wall",
        "Muralha de ferro: uma placa cinza chumbo rebitada por casa, com o\n"
        "painel fundo no meio. Só a bazuca abre.\n" + TAIL,
    )


def main():
    dog_bowl()
    kennel_bars()
    flour_sack()
    flour_dust()
    gear()
    sky_window()
    sky_column()
    pennants()
    hole_sky()
    eye_switch(False)
    eye_switch(True)
    eye_door_mark()
    eternal_ice()
    iron_wall()


if __name__ == "__main__":
    main()
