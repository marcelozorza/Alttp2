"""Os bichinhos das dungeons (world/wildlife/), pixel a pixel, como os passarinhos
(birds.py): o rato e o besouro, que moram num buraco da parede, o sapo, que mora na
poça, e os peixes embaixo do gelo.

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
# farelo que o rato rói.
COATS = {
    "mouse_gray": dict(t="slate 5", b="slate 4", d="slate 3", u="bone 4", r="slate 3", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 4"),
    "mouse_brown": dict(t="tan 4", b="tan 3", d="tan 2", u="bone 4", r="tan 2", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 4"),
    "mouse_white": dict(t="bone 5", b="bone 4", d="bone 3", u="bone 5", r="bone 3", i="pink 3", n="pink 2", l="pink 3", f="pink 3", c="gold 3"),
    "beetle": dict(t="teal 4", b="teal 3", d="teal 2", s="teal 1", h="slate 3", y="gold 4"),
    "frog": dict(t="grass 5", b="grass 4", d="grass 3", s="grass 2", u="bone 4", y="gold 4", m="grass 1", o="leaf_dry 4", f="grass 3"),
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


# Só os olhos, no escuro da toca. Os do sapo saem da água.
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
KINDS = {name: BEETLE if name == "beetle" else FROG if name == "frog" else MOUSE for name in COATS}


# ---------------------------------------------------------------- peixes

# Direções em que um peixe pode nadar, poses de uma batida da cauda e os dois tamanhos,
# do focinho à cauda.
TURNS = 16
BEATS = 6
FISH = {"small": 25.0, "big": 68.0}
FISH_SIZE = {"small": (36, 36), "big": (84, 84)}
BEAT_TICKS = {"small": 4, "big": 9}


def fish(kind, turn, beat):
    """O vulto de um peixe visto de cima, através do gelo: escuro no meio e ralo na beira.
    O corpo ondula da cabeça para a cauda."""
    length, (width, height) = FISH[kind], FISH_SIZE[kind]
    out = fx.blank(width, height)
    angle = turn / TURNS * 2 * np.pi
    y, x = np.mgrid[0:height, 0:width]
    dx, dy = x + 0.5 - width / 2, (y + 0.5 - height / 2)
    along = (dx * np.cos(angle) + dy * np.sin(angle)) / length
    across = (-dx * np.sin(angle) + dy * np.cos(angle)) / length
    # De 0 no focinho a 1 na ponta da cauda.
    u = np.clip(0.5 - along, 0, 1)
    across = across - 0.09 * u**1.5 * np.sin(beat / BEATS * 2 * np.pi - u * 4.2)
    body = np.where((u > 0) & (u < 0.8), 0.135 * np.sqrt(np.clip(u / 0.22, 0, 1)) * (1 - np.clip((u - 0.28) / 0.54, 0, 1) ** 1.4), 0)
    tail = np.where((u > 0.74) & (u < 1.0), 0.02 + 0.34 * (u - 0.74) - 0.25 * np.clip(u - 0.9, 0, 1) * 4 * (np.abs(across) < 0.03), 0)
    fins = np.where((u > 0.26) & (u < 0.44), 0.135 + 0.10 * (1 - np.abs(u - 0.38) / 0.12), 0)
    inside = (np.abs(across) < np.maximum(np.maximum(body, tail), fins)) & (np.abs(along) < 0.5)
    core = np.abs(across) < body * 0.62
    deep = palette.ramp("ice_wall")
    out[inside] = (*deep[1], 92)
    out[core & inside] = (*deep[1], 146)
    return out
