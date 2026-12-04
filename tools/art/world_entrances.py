"""Fachadas das entradas das dungeons 4 a 7 no mundo de chegada (2026-12-04,
quando o canil, o moinho, a torre suspensa e a mina viraram capítulos).

As três primeiras fachadas (castelo, gruta de gelo e ruínas) foram decalcadas
de folhas do Magnific por world_sprites.py. Estas quatro são desenhadas por
programa, só com cores da paleta mestra, no mesmo tamanho e com a mesma
leitura: a abertura escura embaixo, no meio, onde a grade da entrada fechada
fica (DOORWAYS em world/overworld/entrance.gd), e a luz do alto à esquerda.
São provisórias, até Marcelo pedir as definitivas.

- world_entrance_kennel: casinha de cachorro grande, de tábuas, com telhado
  vermelho, a placa do osso e a tigela;
- world_entrance_windmill: moinho de pedra clara, com telhado de madeira e as
  quatro pás de lona;
- world_entrance_sky_tower: torre branca e alta, com frisos e losangos azuis,
  bandeirolas e nuvens na base;
- world_entrance_mine: boca de mina num paredão de pedra, com escoras de
  madeira, lanterna e trilhos saindo.

Uso: python3 tools/art/world_entrances.py && python3 tools/pixel_svg.py
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from canvas import Canvas, noise  # noqa: E402

INK = "#1e181e"
VOID = "#0e0b0d"
DARK = "#1b1926"
STONE = ["#262335", "#3a3750", "#55526f", "#7c7b99", "#8b8aa8", "#a9aac2", "#d6d8e6"]
EARTH = ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"]
RED = ["#5e1830", "#9c2338", "#d83a3f", "#f0705c"]
FUR = ["#8d8798", "#c7c1cf", "#f4f1ea", "#ffffff"]
BLUE = ["#1a2452", "#27409a", "#3b7bdc", "#6cc3f2", "#c6efff"]
YELLOW = ["#d99a1c", "#f7c53a", "#fff1a8"]
GREEN = ["#1f5a3a", "#2f8a45", "#59b84c"]

# Meio da base da abertura de cada fachada, em pixels do desenho: é o que
# world/overworld/entrance.gd guarda em DOORWAYS.
DOORWAYS = {}


def arch_opening(c, cx, bottom, width, height, fill=VOID, rim=None):
    """Abertura em arco: retângulo com o topo arredondado, centrado em cx."""
    left = cx - width // 2
    top = bottom - height
    c.rect(left, top + width // 2, width, height - width // 2, fill)
    c.ellipse(cx, top + width / 2, width / 2, width / 2, fill)
    if rim:
        # Um friso claro na borda de cima e à esquerda, a luz batendo.
        for y in range(top, bottom):
            for x in range(left - 1, left + width + 1):
                if c.get(x, y) == fill and c.get(x - 1, y) not in (fill, None):
                    c.px(x - 1, y, rim)
                    break
    # Fundo mais claro perto do chão, a luz de fora entrando.
    for x in range(left + 2, left + width - 2):
        if c.get(x, bottom - 1) == fill:
            c.px(x, bottom - 1, DARK)
            if noise(x, bottom, 3) < 50:
                c.px(x, bottom - 2, DARK)


def planks(c, x0, y0, w, h, colors, vertical=True, seed=0):
    """Tábuas com frestas escuras e veios."""
    light, mid, dark = colors
    c.rect(x0, y0, w, h, mid)
    if vertical:
        x = x0
        while x < x0 + w:
            pw = 5 + noise(x, seed, 1) % 3
            c.rect(x, y0, 1, h, dark)
            c.rect(x + 1, y0, 1, h, light)
            for y in range(y0, y0 + h):
                if noise(x, y, seed) < 6:
                    c.px(x + 2 + noise(y, x, 2) % max(1, pw - 3), y, dark)
            x += pw
    else:
        y = y0
        while y < y0 + h:
            c.rect(x0, y, w, 1, dark)
            c.rect(x0, y + 1, w, 1, light)
            y += 4


def kennel():
    w, h = 84, 96
    c = Canvas(w, h)
    wall = (EARTH[3], EARTH[2], EARTH[1])
    # Corpo da casinha.
    planks(c, 12, 44, 60, 50, wall, seed=4)
    # Sombra à direita, luz à esquerda.
    for y in range(44, 94):
        c.px(12, y, EARTH[4])
        c.px(13, y, EARTH[4])
        for x in range(64, 72):
            if c.get(x, y) == EARTH[2]:
                c.px(x, y, EARTH[1])
            elif c.get(x, y) == EARTH[3]:
                c.px(x, y, EARTH[2])
    # Rodapé de pedra.
    c.rect(10, 88, 64, 6, STONE[2])
    for x in range(10, 74, 7):
        c.rect(x, 88, 1, 6, STONE[1])
    c.rect(10, 88, 64, 1, STONE[4])
    # Telhado de duas águas, vermelho, com beiral.
    roof = [(2, 48), (42, 8), (82, 48), (76, 50), (42, 16), (8, 50)]
    c.poly(roof, RED[1])
    c.poly([(4, 47), (42, 9), (42, 15), (8, 49)], RED[2])
    for i, y in enumerate(range(16, 48, 5)):
        for x in range(0, w):
            if c.get(x, y) in (RED[1], RED[2]) and c.get(x, y + 1) in (RED[1], RED[2]):
                c.px(x, y, RED[0])
    c.line(42, 8, 2, 48, RED[3])
    c.line(42, 9, 4, 47, RED[3])
    # Cumeeira.
    c.rect(40, 6, 5, 3, EARTH[2])
    c.rect(40, 6, 5, 1, EARTH[4])
    # Oitão de tábuas sob o telhado.
    c.poly([(16, 44), (42, 18), (68, 44)], EARTH[2])
    for y in range(22, 44, 4):
        for x in range(0, w):
            if c.get(x, y) == EARTH[2] and c.get(x, y - 1) == EARTH[2]:
                c.px(x, y, EARTH[1])
    # Placa do osso no oitão.
    c.rect(32, 28, 21, 10, EARTH[4])
    c.frame(32, 28, 21, 10, EARTH[1])
    c.rect(36, 32, 13, 2, FUR[2])
    for bx in (35, 48):
        c.rect(bx, 31, 2, 2, FUR[2])
        c.rect(bx, 33, 2, 2, FUR[1])
    # Abertura em arco.
    arch_opening(c, 42, 92, 26, 34, rim=EARTH[4])
    DOORWAYS["world_entrance_kennel"] = (42, 92)
    # Moldura da porta.
    for y in range(58, 92):
        for x in range(27, 58):
            if c.get(x, y) == VOID and c.get(x - 1, y) not in (VOID, DARK, EARTH[4]):
                c.px(x - 1, y, EARTH[1])
    # Tigela ao lado.
    c.ellipse(70, 92, 7, 3, STONE[3])
    c.ellipse(70, 91, 5.5, 1.6, EARTH[2])
    c.rect(64, 92, 13, 2, STONE[2])
    c.outline(INK)
    return c


def windmill():
    w, h = 96, 120
    c = Canvas(w, h)
    # Torre de pedra clara, mais larga embaixo.
    body = [(30, 116), (34, 50), (62, 50), (66, 116)]
    c.poly(body, STONE[5])
    for y in range(50, 116):
        for x in range(28, 68):
            if c.get(x, y) == STONE[5]:
                if x > 56 + (y - 50) // 8:
                    c.px(x, y, STONE[4])
                elif x < 38 - (y - 50) // 16:
                    c.px(x, y, STONE[6])
    # Fiadas de pedra.
    for row, y in enumerate(range(54, 116, 6)):
        for x in range(26, 70):
            if c.get(x, y) in STONE[4:]:
                c.px(x, y, STONE[3])
        off = 0 if row % 2 else 5
        for x in range(26 + off, 70, 10):
            for yy in range(y, y + 6):
                if c.get(x, yy) in STONE[4:]:
                    c.px(x, yy, STONE[3])
    # Janelinha.
    c.rect(45, 64, 6, 8, VOID)
    c.rect(45, 64, 6, 1, STONE[3])
    c.rect(47, 64, 1, 8, EARTH[2])
    # Telhado cônico de madeira.
    c.poly([(28, 52), (48, 26), (68, 52)], EARTH[2])
    c.poly([(30, 51), (48, 27), (48, 51)], EARTH[3])
    for y in range(30, 52, 4):
        for x in range(26, 70):
            if c.get(x, y) in (EARTH[2], EARTH[3]):
                c.px(x, y, EARTH[1])
    c.rect(26, 51, 44, 2, EARTH[1])
    # Eixo e pás de lona, em X.
    hub = (48, 38)
    blades = [((-1, -1), (-30, -32)), ((1, -1), (30, -32)), ((-1, 1), (-30, 30)), ((1, 1), (30, 30))]
    for (sx, sy), (dx, dy) in blades:
        x1, y1 = hub[0] + dx, hub[1] + dy
        # Lona: um losango estreito ao lado da vara.
        steps = 26
        for i in range(4, steps):
            t = i / steps
            px = round(hub[0] + dx * t)
            py = round(hub[1] + dy * t)
            for k in range(1, 7):
                c.px(px + sy * k // 2 + (k % 2) * sy, py - sx * k // 2, FUR[2] if k < 5 else FUR[1])
        c.line(hub[0], hub[1], x1, y1, EARTH[1])
        c.line(hub[0] + 1, hub[1], x1 + 1, y1, EARTH[2])
        # Travessas da lona.
        for i in (8, 14, 20):
            t = i / steps
            px = round(hub[0] + dx * t)
            py = round(hub[1] + dy * t)
            c.line(px, py, px + sy * 5, py - sx * 3, EARTH[2])
    c.ellipse(hub[0] + 0.5, hub[1] + 0.5, 3, 3, EARTH[1])
    c.ellipse(hub[0], hub[1], 1.6, 1.6, YELLOW[0])
    # Porta de madeira em arco, aberta.
    arch_opening(c, 48, 116, 24, 32, rim=STONE[6])
    DOORWAYS["world_entrance_windmill"] = (48, 116)
    for y in range(84, 116):
        c.px(35, y, EARTH[2])
        c.px(36, y, EARTH[3])
        c.px(60, y, EARTH[1])
        c.px(61, y, EARTH[2])
    # Sacos de farinha.
    for sx, sy in ((22, 116), (72, 116)):
        c.ellipse(sx, sy - 5, 5, 6, FUR[1])
        c.ellipse(sx - 1, sy - 6, 3.5, 4, FUR[2])
        c.rect(sx - 2, sy - 12, 4, 2, EARTH[2])
    c.outline(INK)
    return c


def sky_tower():
    w, h = 76, 124
    c = Canvas(w, h)
    # Nuvens na base, a torre solta no céu.
    for cx, cy, rx, ry in ((14, 112, 12, 8), (60, 112, 13, 8), (38, 116, 30, 7)):
        c.ellipse(cx, cy, rx, ry, FUR[2])
    for cx, cy, rx, ry in ((14, 115, 11, 5), (60, 115, 12, 5), (38, 119, 28, 4)):
        c.ellipse(cx, cy, rx, ry, FUR[1])
    # Fuste da torre.
    c.rect(20, 34, 36, 80, STONE[6])
    c.rect(20, 34, 4, 80, FUR[3])
    c.rect(48, 34, 8, 80, STONE[5])
    c.rect(54, 34, 2, 80, STONE[4])
    # Fiadas leves.
    for row, y in enumerate(range(38, 112, 7)):
        c.rect(20, y, 36, 1, STONE[5])
        off = 0 if row % 2 else 6
        for x in range(22 + off, 56, 12):
            c.rect(x, y, 1, 7, STONE[5])
    # Frisos azuis com losangos.
    for y in (46, 80):
        c.rect(18, y, 40, 4, BLUE[2])
        c.rect(18, y, 40, 1, BLUE[3])
        c.rect(18, y + 3, 40, 1, BLUE[1])
        for x in range(22, 56, 8):
            c.px(x, y + 1, BLUE[4])
            c.px(x - 1, y + 2, BLUE[4])
            c.px(x + 1, y + 2, BLUE[4])
    # Janelas altas.
    for x in (28, 44):
        c.rect(x, 58, 4, 12, BLUE[0])
        c.rect(x, 58, 4, 1, BLUE[3])
    # Coroa e telhado azul pontudo.
    c.rect(16, 28, 44, 7, STONE[6])
    c.rect(16, 34, 44, 2, STONE[4])
    for x in range(16, 60, 8):
        c.rect(x, 24, 5, 5, STONE[6])
        c.px(x + 4, 24, STONE[5])
    c.poly([(20, 24), (38, 2), (56, 24)], BLUE[1])
    c.poly([(22, 23), (38, 3), (38, 23)], BLUE[2])
    for y in range(8, 24, 4):
        for x in range(20, 57):
            if c.get(x, y) in (BLUE[1], BLUE[2]):
                c.px(x, y, BLUE[0])
    # Bandeirola no topo.
    c.line(38, 2, 38, -6, EARTH[2])
    c.rect(38, 0, 1, 3, EARTH[2])
    # Bandeirolas nas laterais.
    for x, side in ((14, -1), (61, 1)):
        c.rect(x, 52, 2, 20, EARTH[2])
        c.poly([(x + 1, 54), (x + 1 + side * 8, 58), (x + 1, 62)], BLUE[3])
    # Portal com degraus.
    arch_opening(c, 38, 110, 24, 32, fill=VOID, rim=FUR[3])
    DOORWAYS["world_entrance_sky_tower"] = (38, 110)
    for i, y in enumerate((110, 113)):
        c.rect(22 - i * 3, y, 32 + i * 6, 3, STONE[5])
        c.rect(22 - i * 3, y, 32 + i * 6, 1, FUR[3])
    c.outline(INK)
    return c


def mine():
    w, h = 88, 88
    c = Canvas(w, h)
    # Paredão de pedra escura, em blocos.
    rocks = [
        (14, 52, 16, 22), (30, 30, 18, 20), (50, 26, 18, 18), (70, 46, 16, 22),
        (44, 60, 44, 26), (24, 72, 20, 14), (66, 72, 22, 14), (40, 18, 14, 10),
    ]
    for cx, cy, rx, ry in rocks:
        c.ellipse(cx, cy, rx, ry, STONE[2])
    for cx, cy, rx, ry in rocks:
        c.ellipse(cx - rx * 0.25, cy - ry * 0.3, rx * 0.6, ry * 0.5, STONE[3])
        c.ellipse(cx - rx * 0.4, cy - ry * 0.5, rx * 0.25, ry * 0.2, STONE[4])
    for y in range(h):
        for x in range(w):
            if c.get(x, y) == STONE[2] and noise(x, y, 7) < 5:
                c.px(x, y, STONE[1])
            if c.get(x, y) == STONE[3] and noise(x, y, 8) < 4:
                c.px(x, y, STONE[2])
    # Musgo no alto.
    for x in range(10, 80):
        for y in range(h):
            if c.get(x, y) is not None:
                if noise(x, 1, 9) < 55:
                    c.px(x, y, GREEN[1])
                    if noise(x, 2, 9) < 40:
                        c.px(x, y + 1, GREEN[0])
                break
    # Boca escura da mina.
    c.rect(29, 46, 30, 40, VOID)
    DOORWAYS["world_entrance_mine"] = (44, 86)
    for x in range(31, 57):
        c.px(x, 85, DARK)
        if noise(x, 84, 2) < 50:
            c.px(x, 84, DARK)
    # Escoras de madeira: dois esteios e a viga.
    for x in (25, 59):
        c.rect(x, 44, 5, 44, EARTH[2])
        c.rect(x, 44, 1, 44, EARTH[4])
        c.rect(x + 4, 44, 1, 44, EARTH[1])
        for y in range(50, 86, 9):
            c.px(x + 2, y, EARTH[1])
    c.rect(21, 38, 46, 7, EARTH[2])
    c.rect(21, 38, 46, 1, EARTH[4])
    c.rect(21, 44, 46, 1, EARTH[1])
    for x in range(24, 66, 10):
        c.px(x, 41, EARTH[1])
        c.px(x + 1, 41, EARTH[1])
    # Placa com a picareta cruzada.
    c.rect(36, 28, 16, 10, EARTH[3])
    c.frame(36, 28, 16, 10, EARTH[1])
    c.line(39, 35, 48, 30, STONE[1])
    c.line(39, 30, 48, 35, STONE[1])
    c.line(38, 31, 41, 29, STONE[4])
    c.line(46, 29, 49, 31, STONE[4])
    # Lanterna pendurada.
    c.rect(66, 45, 1, 4, STONE[1])
    c.rect(64, 49, 5, 6, YELLOW[1])
    c.rect(65, 50, 3, 4, YELLOW[2])
    c.rect(64, 49, 5, 1, STONE[1])
    c.rect(64, 54, 5, 1, STONE[1])
    # Trilhos saindo da boca.
    for x in (35, 52):
        c.rect(x, 74, 2, 14, STONE[4])
        c.rect(x, 74, 1, 14, STONE[5])
    for y in range(76, 88, 4):
        c.rect(33, y, 23, 2, EARTH[1])
        c.rect(35, y, 2, 2, STONE[4])
        c.rect(52, y, 2, 2, STONE[4])
    c.outline(INK)
    return c


def keep():
    """Portão do castelo final: muralha de pedra cinza-chumbo com duas torres,
    ameias, estandartes vermelho-escuros e o portão de ferro aberto."""
    w, h = 96, 104
    c = Canvas(w, h)
    # Torres dos lados e o corpo da muralha.
    for x0 in (4, 68):
        c.rect(x0, 18, 24, 86, STONE[1])
        c.rect(x0 + 1, 18, 3, 86, STONE[2])
        for x in range(x0, x0 + 24, 6):
            c.rect(x, 12, 4, 6, STONE[1])
            c.rect(x, 12, 1, 6, STONE[2])
        c.rect(x0 + 9, 30, 6, 10, VOID)
        c.ellipse(x0 + 12, 30, 3, 3, VOID)
    c.rect(26, 38, 44, 66, STONE[0])
    c.rect(26, 38, 44, 2, STONE[2])
    for x in range(26, 70, 6):
        c.rect(x, 32, 4, 6, STONE[0])
        c.rect(x, 32, 1, 6, STONE[1])
    # Fiadas de blocos.
    for y in range(44, 104, 6):
        for x in range(0, w):
            if c.get(x, y) in (STONE[0], STONE[1]):
                c.px(x, y, INK if noise(x, y, 4) < 30 else DARK)
        for x in range(0, w, 10):
            ox = x + (5 if (y // 6) % 2 else 0)
            for yy in range(y, min(y + 6, h)):
                if c.get(ox, yy) in (STONE[0], STONE[1]):
                    c.px(ox, yy, DARK)
    # Estandartes vermelhos nas torres.
    for x0 in (10, 74):
        c.rect(x0, 46, 12, 26, RED[0])
        c.rect(x0 + 1, 46, 10, 24, RED[1])
        c.rect(x0, 46, 12, 2, STONE[3])
        c.px(x0 + 5, 72, RED[0])
        c.px(x0 + 6, 72, RED[0])
        c.rect(x0 + 4, 54, 4, 4, YELLOW[0])
        c.rect(x0 + 5, 52, 2, 8, YELLOW[0])
    # Portão em arco, com a grade de ferro erguida no alto.
    arch_opening(c, 48, 104, 24, 40, VOID, STONE[3])
    DOORWAYS["world_entrance_keep"] = (48, 104)
    for x in range(37, 60, 4):
        c.rect(x, 64, 1, 8, STONE[3])
    c.rect(36, 70, 24, 1, STONE[3])
    # Braseiros ao lado do portão.
    for x0 in (28, 62):
        c.rect(x0, 88, 6, 4, STONE[3])
        c.rect(x0 + 1, 84, 4, 4, RED[2])
        c.rect(x0 + 2, 82, 2, 3, YELLOW[1])
    c.outline(INK)
    return c


def main():
    drawings = {
        "world_entrance_kennel": (kennel, "Casinha de cachorro, entrada do canil, a dungeon 4."),
        "world_entrance_windmill": (windmill, "Moinho de pedra, entrada do moinho dos ventos, a dungeon 5."),
        "world_entrance_sky_tower": (sky_tower, "Torre branca nas nuvens, entrada da torre suspensa, a dungeon 6."),
        "world_entrance_mine": (mine, "Boca de mina no paredão, entrada da Mina Funda, a dungeon 7."),
        "world_entrance_keep": (keep, "Portão do castelo final, a dungeon 8."),
    }
    for name, (draw, comment) in drawings.items():
        canvas = draw()
        canvas.save(name, comment + "\nGerado por tools/art/world_entrances.py.")
        print(name, canvas.w, canvas.h, "abertura", DOORWAYS[name])


if __name__ == "__main__":
    main()
