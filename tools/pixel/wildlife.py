"""Os bichinhos do chão (world/wildlife/), pixel a pixel, como os passarinhos
(birds.py): o rato e o besouro, que moram num buraco da parede, o sapo, que mora na
água, e o coelho, que mora no barranco do mundo.

Todos olham para a direita. Cada letra é uma parte do corpo, e a pelagem diz a cor de
cada uma. As minúsculas em THIN são finas demais para levar contorno.
"""

import numpy as np

from . import fx, palette
from .ground import over

SIZE = (36, 30)
# Onde os pés tocam o chão.
FOOT = (18, 24)
THIN = "lfk"

# Luz, corpo, sombra e barriga, orelha por fora e por dentro, focinho, rabo e pés, e o
# que cada um come: o farelo do rato e o capim do coelho.
COATS = {
    "mouse_gray": dict(t="slate 5", b="slate 4", d="slate 3", u="bone 4", r="slate 3", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 4"),
    "mouse_brown": dict(t="tan 4", b="tan 3", d="tan 2", u="bone 4", r="tan 2", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 4"),
    "mouse_white": dict(t="bone 5", b="bone 4", d="bone 3", u="bone 5", r="bone 3", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 3"),
    "beetle": dict(t="teal 4", b="teal 3", d="teal 2", s="teal 1", h="slate 3", y="gold 4"),
    "frog": dict(t="grass 5", b="grass 4", d="grass 3", s="grass 2", u="bone 4", y="gold 4", m="grass 1", o="leaf_dry 4", f="grass 3"),
    "frog_brown": dict(t="tan 3", b="wood 3", d="wood 2", s="wood 1", u="bone 4", y="gold 4", m="wood 1", o="leaf_dry 4", f="wood 2"),
    "rabbit_brown": dict(t="tan 3", b="wood 3", d="wood 2", s="wood 1", u="bone 4", r="wood 2", i="pink 4", n="pink 2", F="tan 3", g="grass 5"),
    "rabbit_gray": dict(t="slate 5", b="slate 4", d="slate 3", s="slate 2", u="bone 4", r="slate 3", i="pink 4", n="pink 2", F="slate 5", g="grass 5"),
    "rabbit_white": dict(t="bone 5", b="bone 4", d="bone 3", s="bone 2", u="bone 5", r="bone 3", i="pink 4", n="pink 2", F="bone 5", g="grass 5"),
}
EYE = dict(e="coat 0", w="bone 5", k="coat 0")

MOUSE_STAND = [
    "..................rr....",
    ".................riir...",
    ".............ttttriirt..",
    "...........tttttttrrtet.",
    "..........tbbbbbbbbbbeb.",
    "ll.......tbbbbbbbbbbbbbn",
    "..l......bbbbbbbbbbbuuu.",
    "...ll....dbbbbuuuuuuu...",
    ".....llll.ddbuuuuuuu....",
    "...........f..f..f.f....",
]
MOUSE_SNIFF = [
    "...................rr...",
    "..................riir..",
    ".............tttttriirt.",
    "...........ttttttttrrben",
    "..........tbbbbbbbbbbbbb",
    ".l.......tbbbbbbbbbbuuu.",
    "l.l......bbbbbbbbbbuuu..",
    "...ll....dbbbbuuuuuuu...",
    ".....llll.ddbuuuuuuu....",
    "...........f..f..f.f....",
]
MOUSE_SIT = [
    "...............rr.......",
    "..............riir......",
    "..............riirtt....",
    "............tttrrtbeb...",
    "...........ttbbbbbbbbn..",
    "...........tbbbbbbuuu...",
    "..........ttbbbbuuuffc..",
    "..........tbbbbuuuuucc..",
    "..........bbbbbuuuuf....",
    ".........bbbbbbuuuu.....",
    "ll.......dbbbbbuuuu.....",
    "..lll....ddbbbbbuuu.....",
    ".....llll.dddbb.uu......",
    "............ffff.ff.....",
]
MOUSE_NIBBLE = [
    "........................",
    "...............rr.......",
    "..............riir......",
    "..............riirtt....",
    "............tttrrtbeb...",
    "...........ttbbbbbbbbn..",
    "...........tbbbbbbuufc..",
    "..........ttbbbbuuuucc..",
    "..........bbbbbuuuuf....",
    ".........bbbbbbuuuu.....",
    ".l.......dbbbbbuuuu.....",
    "l.lll....ddbbbbbuuu.....",
    ".....llll.dddbb.uu......",
    "............ffff.ff.....",
]
MOUSE_LEAP = [
    "....................rr..",
    "...................riir.",
    "............ttttttttiirt",
    ".ll.......tttttttttttrrbe",
    "l..ll....tbbbbbbbbbbbbbbbn",
    ".....lll.bbbbbbbbbbbbbuuu",
    ".........dbbbbuuuuuuuuu.",
    "........ff.dduuuuuu..ff.",
    ".......f...............f",
    "........................",
]
MOUSE_TUCK = [
    "................rr......",
    "............tttriir.....",
    "..........tttttriirtt...",
    ".........ttbbbbbrrbbeb..",
    ".........tbbbbbbbbbbbbn.",
    "llll.....bbbbbbbbbbuuu..",
    "....lll..bbbbbbbbbuuu...",
    ".......l.dbbbuuuuuuu....",
    "..........dduuuuuuu.....",
    "............ff.ff.......",
]
# De costas, entrando na toca: inteiro, meio corpo e só o rabo.
MOUSE_BACK = [
    "...rr....rr...",
    "..riir..riir..",
    "...rttttttr...",
    "...tbbbbbbt...",
    "..tbbbbbbbbt..",
    "..bbbbbbbbbb..",
    "..bbbbbbbbbb..",
    "..dbbbbbbbbd..",
    "...ddbllbdd...",
    "....f.ll.f....",
    "......l.......",
    ".......l......",
    "........l.....",
]
MOUSE_HALF = [
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..dddddddddd..",
    "..bbbbbbbbbb..",
    "..dbbbbbbbbd..",
    "...ddbllbdd...",
    "....f.ll.f....",
    ".......l......",
    "......l.......",
    "..............",
]
MOUSE_TAIL = [
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "......l.......",
    ".......l......",
    "......l.......",
    "..............",
]

# O besouro é visto de cima, com as pernas dos dois lados.
BEETLE_STAND = [
    "..k....k...k.......",
    "...k...k..k....kk..",
    "....k..k..k...k....",
    "....tttttt...k.....",
    "...tbbbbbbbhhk.....",
    "..tbbbbbbbbhhy.....",
    "..sssssssssshhh....",
    "..bbbbbbbbbhhy.....",
    "...dbbbbbbbhhk.....",
    "....dddddd...k.....",
    "....k..k..k...k....",
    "...k...k..k....kk..",
    "..k....k...k.......",
]
BEETLE_STEP = [
    "....k...k....k.....",
    "....k...k...k...kk.",
    "....k..k...k...k...",
    "....tttttt...kk....",
    "...tbbbbbbbhhk.....",
    "..tbbbbbbbbhhy.....",
    "..sssssssssshhh....",
    "..bbbbbbbbbhhy.....",
    "...dbbbbbbbhhk.....",
    "....dddddd...kk....",
    "...k..k...k....k...",
    "..k...k...k.....kk.",
    ".k...k....k........",
]
BEETLE_SNIFF = [
    "..k....k...k...k...",
    "...k...k..k....k...",
    "....k..k..k...k....",
    "....tttttt...k.....",
    "...tbbbbbbbhhk.....",
    "..tbbbbbbbbhhy.....",
    "..sssssssssshhh....",
    "..bbbbbbbbbhhy.....",
    "...dbbbbbbbhhkkk...",
    "....dddddd......kk.",
    "....k..k..k........",
    "...k...k..k........",
    "..k....k...k.......",
]
BEETLE_BACK = [
    "...k......k...",
    "....k....k....",
    ".k...khhk...k.",
    "..k.yhhhhy.k..",
    "...khhhhhhk...",
    "...ttbssbbd...",
    ".kktbbssbbdkk.",
    "...tbbssbbd...",
    "...tbbssbbd...",
    "..kbbbssbbdk..",
    ".k..bbssbd..k.",
    "k....dssd....k",
]
BEETLE_HALF = [
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    "..............",
    ".kkddddddddkk.",
    "...dbbssbbd...",
    "...tbbssbbd...",
    "..kbbbssbbdk..",
    ".k..bbssbd..k.",
    "k....dssd....k",
]

FROG_SIT = [
    "...........tt.....",
    "..........tyet....",
    ".....tttttttyt....",
    "....tttbbbbtttttt.",
    "...ttbbbbbbbbbbbbt",
    "..tbbbbbbbbbmmmmm.",
    "..bbbdddbbbuuuuuu.",
    ".bbbdbbbdbuuuuuu..",
    ".bbbdbbbbduuuuu...",
    ".sbbbdbbbd.bbb....",
    "..fffffff...ffff..",
]
FROG_CROAK = [
    "...........tt.....",
    "..........tyet....",
    ".....tttttttyt....",
    "....tttbbbbtttttt.",
    "...ttbbbbbbbbbbbbt",
    "..tbbbbbbbbbmmmmm.",
    "..bbbdddbbbuwwwwu.",
    ".bbbdbbbdbuwwwwwwu",
    ".bbbdbbbbduuwwwwuu",
    ".sbbbdbbbd.buuuu..",
    "..fffffff...ffff..",
]
FROG_BLINK = [
    "..................",
    "...........tt.....",
    ".....tttttttttt...",
    "....tttbbbbsssttt.",
    "...ttbbbbbbbbbbbbt",
    "..tbbbbbbbbbmmmmm.",
    "..bbbdddbbbuuuuuu.",
    ".bbbdbbbdbuuuuuu..",
    ".bbbdbbbbduuuuu...",
    ".sbbbdbbbd.bbb....",
    "..fffffff...ffff..",
]
FROG_SPRING = [
    "..............tt....",
    ".............tyet...",
    ".........ttttttyt...",
    ".......ttbbbbtttttt.",
    ".....ttbbbbbbbbbbbbt",
    "....tbbbbbbbbbmmmmm.",
    "...bbbbdbbbuuuuuuu..",
    "..bbbd..uuuuuuuu....",
    ".bbb......bb..bb....",
    "bbs........ff..ff...",
    "ff..................",
]
FROG_DROP = [
    "..................",
    "...........tt.....",
    ".....tttt.tyet....",
    "...tttbbbtttyt....",
    "..ttbbbbbbbttttt..",
    ".tbbbbbbbbbbbbbbt.",
    ".bbdddbbbbbmmmmm..",
    ".bdbbbdbbuuuuuu...",
    ".sbbbbbd.bbbuuff..",
    "..ffff.....ff.....",
    "..................",
]

RABBIT_STAND = [
    "............rr..tt......",
    "............rrr.tiit....",
    "............rrr.tiit....",
    ".............rrrtiit....",
    ".............rrrtiit....",
    "..............rrtiit....",
    "...............ttttt....",
    "......tttt....ttttttt...",
    "....ttttttttt.tbbbbebb..",
    "...tttbbbbbbtttbbbbebbn.",
    "..ttbbbbbbbbbbbbbbbbuu..",
    "..tbbbbbbbbbbbbbbbuuu...",
    "..bbbbbbbbbbbbbbbuuu....",
    "wwbbbbbbddbbbbbbuuu.....",
    "wwwbbbdbbbdbbbbbuuu.....",
    "wwwbbdbbbbbdbbbbuu......",
    ".wwdbdbbbbbbdbbbuu......",
    "...dddbbbbbbdddbb.......",
    "....FFFFFFF...FFF.......",
]
RABBIT_SNIFF = [
    "..........rr............",
    "..........rrrr..tt......",
    "...........rrrr.tiit....",
    "............rrrrtiit....",
    ".............rrrtiit....",
    "..............rrtiit....",
    "...............ttttt....",
    "......tttt....ttttttt.n.",
    "....ttttttttt.tbbbbebbn.",
    "...tttbbbbbbtttbbbbebb..",
    "..ttbbbbbbbbbbbbbbbuuu..",
    "..tbbbbbbbbbbbbbbbuuu...",
    "..bbbbbbbbbbbbbbbuuu....",
    "wwbbbbbbddbbbbbbuuu.....",
    "wwwbbbdbbbdbbbbbuuu.....",
    "wwwbbdbbbbbdbbbbuu......",
    ".wwdbdbbbbbbdbbbuu......",
    "...dddbbbbbbdddbb.......",
    "....FFFFFFF...FFF.......",
]
RABBIT_EAT = [
    "............rrr.........",
    "...........riiirr.......",
    "...........rrriiirr.....",
    "......ttttttttrrrrir....",
    "....ttttttttttttrttttt..",
    "...tttbbbbbbbbttttttttt.",
    "..ttbbbbbbbbbbbbbbbbebb.",
    "..tbbbbbbbbbbbbbbbbbebbb",
    "..bbbbbbbbbbbbbbbbbbbbbn",
    "wwbbbbbbddbbbbbbbbbbuuu.",
    "wwwbbbdbbbdbbbbbbuuuuu..",
    "wwwbbdbbbbbdbbbbuuuuu...",
    ".wwdbdbbbbbbdbbbuu.g....",
    "...dddbbbbbbdddbb.g.g...",
    "....FFFFFFF...FFF..g....",
]
RABBIT_NIBBLE = [
    "........................",
    "............rrr.........",
    "...........riiirr.......",
    "......ttttttrriiirr.....",
    "....ttttttttttrrrrir....",
    "...tttbbbbbbbbttttttttt.",
    "..ttbbbbbbbbbbbbbbbbbbb.",
    "..tbbbbbbbbbbbbbbbbbebbb",
    "..bbbbbbbbbbbbbbbbbbebbn",
    "wwbbbbbbddbbbbbbbbbbbuu.",
    "wwwbbbdbbbdbbbbbbuuuuu..",
    "wwwbbdbbbbbdbbbbuuuuu...",
    ".wwdbdbbbbbbdbbbuuug....",
    "...dddbbbbbbdddbb.g.g...",
    "....FFFFFFF...FFF.......",
]
RABBIT_SPRING = [
    "..........rrrr..............",
    ".........riiiirrr...........",
    "..........rrriiiirrttt......",
    ".......tttttttrrrrrtttttt...",
    ".....tttttttttttttttttebbb..",
    "wwwtttbbbbbbbbbbbbbbbbebbbn.",
    "wwwtbbbbbbbbbbbbbbbbbbbbuu..",
    ".wwbbbbbbbbbbbbbbbbbbbuuu...",
    "...bbbdddbbbbbbbbbbbuuu.....",
    "..bbbdd.ddbbbbuuuuuuubbF....",
    ".Fbbd.......uuuuuu...bbbFF..",
    "FFF....................FFF..",
]
RABBIT_GATHER = [
    "............rrr...........",
    "...........riiirr.........",
    "...........rrriiirr.......",
    ".......ttttttrrrriir......",
    ".....ttttttttttttrttttt...",
    "....tttbbbbbbbbttttttttt..",
    "...ttbbbbbbbbbbbbbbbbebb..",
    "...tbbbbbbbbbbbbbbbbbebbn.",
    ".wwbbbbbbddbbbbbbbbbbbuu..",
    "wwwbbbbbdbbdbbbbbbbbuuu...",
    "wwwbbbbdbbbbdbbbbbuuuu....",
    ".wwdbbbdbbbbbdbbbbuuu.....",
    "...dddbbbbbbdddbbbb.......",
    ".....FFFFFFFFF.FFF........",
]
# De costas, entrando na toca: inteiro, meio corpo e só o rabo.
RABBIT_BACK = [
    "....rr....rr....",
    "...rrrr..rrrr...",
    "...rrrr..rrrr...",
    "...rrrr..rrrr...",
    "....rrttttrr....",
    "....tttttttt....",
    "...tttttttttt...",
    "..ttbbbbbbbbtt..",
    ".ttbbbbbbbbbbtt.",
    ".tbbbbbwwbbbbbt.",
    ".bbbbbwwwwbbbbb.",
    ".bbbbbwwwwbbbbb.",
    ".bbbbbwwwwbbbbb.",
    ".dbbbddwwddbbbd.",
    "..dddddddddddd..",
    "..FFFF....FFFF..",
]
RABBIT_HALF = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "....ssssssss....",
    "...sddddddddds..",
    "..sdbbbwwbbbds..",
    "..dbbbwwwwbbbd..",
    "..dbbbwwwwbbbd..",
    "..bbbbwwwwbbbb..",
    "..dbbddwwddbbd..",
    "..dddddddddddd..",
    "..FFFF....FFFF..",
]
RABBIT_TAIL = [
    ".......ss.......",
    "......swws......",
    ".....swwwws.....",
    ".....swwwws.....",
    "......swws......",
    "...FF......FF...",
    "..FFFF....FFFF..",
]

# Só os olhos, no escuro da toca. Os do sapo saem da água, e o coelho põe a cabeça.
EYES = [
    "w...w",
    "w...w",
    ".....",
    ".....",
    ".....",
]
BEETLE_EYES = [
    "y..y",
    "....",
    "....",
    "....",
]
FROG_EYES = [
    "..tt..tt..",
    ".tyetttyet",
    ".tyebbbyet",
    ".tbbbbbbbb",
    "ssssssssss",
]
FROG_LIDS = [
    "..........",
    "..tt..tt..",
    ".tbbtttbbt",
    ".tssbbbsst",
    "ssssssssss",
]
FROG_SINK = [
    "..........",
    "..........",
    "..tt..tt..",
    ".tbbtttbbt",
    "ssssssssss",
]
RABBIT_EYES = [
    "...dd....dd...",
    "..dbbd..dbbd..",
    "..dbid..dibd..",
    "..dbid..dibd..",
    "..dbid..dibd..",
    "...dbddddbd...",
    "...dbbbbbbd...",
    "..dbwebbewbd..",
    "..dbeebbeebd..",
    "..dbbbnnbbbd..",
    "...dbuuuubd...",
]
# A toca, no pé da parede: a beirada roída, o fundo e o escuro.
DEN = [
    "......rrrrrr.......",
    "....rrrddddrrr.....",
    "...rrddkkkkddrr....",
    "..rrdkkkkkkkkdrr...",
    "..rdkkkkkkkkkkdlr..",
    ".rrdkkkkkkkkkkdll..",
    ".rdkkkkkkkkkkkkdl..",
    ".rdkkkkkkkkkkkkdll.",
    ".rdkkkkkkkkkkkkkdl.",
    "rrdkkkkkkkkkkkkkdl.",
    "rdkkkkkkkkkkkkkkdl.",
    "rdkkkkkkkkkkkkkkdll",
    "rdkkkkkkkkkkkkkkdll",
    "rdkkkkkkkkkkkkkkddl",
]
DEN_SIZE = (24, 15)
# A parede em que cada toca se abre.
DEN_WALLS = ("stone", "castle", "kennel", "windmill", "mine")


def den(theme):
    """O buraco no pé da parede do tema, com a luz pegando na beirada da direita."""
    tones = palette.RAMPS[f"{theme}_wall"]
    colors = dict(r=tones[2], d=tones[0], k=palette.INK, l=tones[5])
    return fx.dots(fx.blank(*DEN_SIZE), DEN, colors, (DEN_SIZE[0] - len(DEN[0])) // 2, DEN_SIZE[1] - len(DEN))


# A toca do coelho, no pé do barranco: o tamanho, a linha do chão e a meia largura e a
# altura da boca.
BURROW_SIZE = (42, 30)
BURROW_FOOT = 21
MOUTH = (12.6, 15.8)


def burrow():
    """Um buraco cavado na terra: raízes na boca, a beirada com o sol na direita e a terra
    solta espalhada na frente."""
    width, height = BURROW_SIZE
    out = fx.blank(width, height)
    dice = np.random.default_rng(11)
    fine, lumps = dice.random((height, width)), np.kron(dice.random((height // 2, width // 2)), np.ones((2, 2)))
    y, x = np.mgrid[0:height, 0:width] + 0.5
    aside, up = x - width / 2, BURROW_FOOT - y
    earth, dirt, grass = (palette.ramp(name) for name in ("brown", "dirt", "grass"))

    def arch(rim):
        """De 0 no meio da boca a 1 na beirada, com tantos pixels a mais em volta."""
        return (np.abs(aside) / (MOUTH[0] + rim)) ** 2.3 + (np.clip(up, 0, None) / (MOUTH[1] + rim)) ** 2.3

    # A terra solta, com a luz de cima.
    fan = ((aside - 1) / 18.5) ** 2 + (up / 7.5) ** 2
    spill = (up < 0) & (fan < 1 - 0.38 * lumps)
    for tone, near in ((1, 2.0), (2, 0.72), (3, 0.35)):
        out[spill & (fan < near)] = (*dirt[tone], 255)
    out[spill & (fine > 0.86)] = (*dirt[4], 255)
    out[spill & (fine < 0.10)] = (*dirt[1], 255)
    # A beirada, a boca e o chão do túnel.
    rim = (up > 0) & (arch(4) < 0.94 + 0.16 * lumps)
    light = aside / 15 * 0.9 - up / 38 + 0.35 * (lumps - 0.5)
    for tone, least in ((1, -9.0), (2, -0.45), (3, 0.05), (4, 0.42)):
        out[rim & (light > least)] = (*earth[tone], 255)
    out[(up > 0) & (arch(1.3) < 1)] = (*earth[0], 255)
    out[(up > 2.6 - 0.012 * aside**2) & (arch(0) < 1)] = (*palette.rgb(palette.INK), 255)
    for left, length, lean in ((15, 5, 0), (19, 3, 1), (23, 2, 0), (26, 6, -1)):
        top = int(BURROW_FOOT - MOUTH[1] * (1 - (abs(left + 0.5 - width / 2) / MOUTH[0]) ** 2.3) ** (1 / 2.3)) - 1
        for step in range(length):
            out[top + step, left + (lean if step > length // 2 else 0)] = (*earth[4 if step < length - 1 else 3], 255)
    for left, tall in ((4, 5), (6, 7), (8, 4), (34, 4), (36, 7), (37, 5), (39, 4)):
        lean = 1 if left < width / 2 else -1
        for step in range(tall):
            tone = 2 if step < 2 else 3 if step < tall - 1 else 4
            out[BURROW_FOOT + 1 - step, left + (lean if step > 0.6 * tall else 0)] = (*grass[tone], 255)
    return out


def _drawn(rows, coat):
    colors = {}
    for letter, name in (coat | EYE).items():
        ramp, tone = name.split()
        colors[letter] = palette.RAMPS[ramp][int(tone)]
    at = (FOOT[0] - len(rows[0]) // 2, FOOT[1] - len(rows))
    body = fx.dots(fx.blank(*SIZE), ["".join("." if c in THIN else c for c in row) for row in rows], colors, *at)
    thin = fx.dots(fx.blank(*SIZE), ["".join(c if c in THIN else "." for c in row) for row in rows], colors, *at)
    return over(fx.outline(body), thin)


def frames(kind, poses):
    return [lambda rows=rows: _drawn(rows, COATS[kind]) for rows in poses]


# As sequências de cada bicho: as poses, os ticks de cada uma e se repete.
MOUSE = {
    "stand": ([MOUSE_STAND], 6, True),
    "sniff": ([MOUSE_SNIFF, MOUSE_STAND], 9, True),
    "eat": ([MOUSE_SIT, MOUSE_NIBBLE], 7, True),
    "run": ([MOUSE_LEAP, MOUSE_STAND, MOUSE_TUCK, MOUSE_STAND], 3, True),
    "enter": ([MOUSE_BACK, MOUSE_HALF, MOUSE_TAIL], 4, False),
    "peek": ([EYES], 6, True),
}
BEETLE = {
    "stand": ([BEETLE_STAND], 6, True),
    "sniff": ([BEETLE_SNIFF, BEETLE_STAND], 11, True),
    "eat": ([BEETLE_SNIFF, BEETLE_STAND, BEETLE_STAND], 7, True),
    "run": ([BEETLE_STEP, BEETLE_STAND], 3, True),
    "enter": ([BEETLE_BACK, BEETLE_HALF], 5, False),
    "peek": ([BEETLE_EYES], 6, True),
}
FROG = {
    "stand": ([FROG_SIT], 6, True),
    "sniff": ([FROG_BLINK, FROG_SIT], 8, True),
    "eat": ([FROG_CROAK, FROG_SIT], 16, True),
    "run": ([FROG_SPRING, FROG_DROP], 9, True),
    "enter": ([FROG_EYES, FROG_SINK], 5, False),
    "peek": ([FROG_EYES] * 9 + [FROG_LIDS], 8, True),
}
RABBIT = {
    "stand": ([RABBIT_STAND], 6, True),
    "sniff": ([RABBIT_SNIFF, RABBIT_STAND], 12, True),
    "eat": ([RABBIT_EAT, RABBIT_NIBBLE], 8, True),
    "run": ([RABBIT_SPRING, RABBIT_GATHER], 9, True),
    "enter": ([RABBIT_BACK, RABBIT_HALF, RABBIT_TAIL], 5, False),
    "peek": ([RABBIT_EYES], 6, True),
}
SPECIES = {"mouse": MOUSE, "beetle": BEETLE, "frog": FROG, "rabbit": RABBIT}
KINDS = {name: SPECIES[name.split("_")[0]] for name in COATS}
