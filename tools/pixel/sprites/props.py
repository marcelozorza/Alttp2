"""Enfeites das dungeons. Os de parede se apoiam na base do desenho, e os que se
mexem têm, além do desenho parado, a folha do movimento."""

import math
from functools import lru_cache

from .. import cloth, drifts, fx, palette, sdf, water
from ..models import heirlooms as h
from ..models import pastimes, strewn, trades
from ..models import props as p
from ..sheet import Sheet, Still
from . import WINDOW, behind

# A inclinação das peças de parede e os quadros de cada laço.
WALL = dict(pitch=0.20)
SWAYS = 12
TURNS = 24
HOURS = 48
# O fio de fumaça da vela apagada: o quadro, o pé dele, quantos pixels ele sobe a cada volta e
# de quantos quadros ela é.
SMOKE_SIZE, SMOKE_FOOT, SMOKE_RISE, SMOKES = (18, 27), (9, 24), 9, 12
# Vista de cima, para o que é chato como uma folha de papel.
FLAT = dict(pitch=0.95)
# O escuro embaixo do que está assentado no chão, em letras: a fresta de onde saem os ossos, a
# do elmo, a do ídolo, a da raiz e a sombra da tigela.
CREVICE = [
    "..................................k.",
    ".kk.............................kk..",
    "...kkk.........kkk..kkk..kkk..kk....",
    ".....kkk.....kkkkkk.kkkk.kkkkk......",
    "......kkkkkkkk....kkk..kkk..........",
    ".....k..............k...............",
    "....k................kk.............",
]
HELM_CREVICE = [
    ".kk........................k....",
    "...kkkk................kkkk.....",
    "......kkkkkkkkkkkkkkkkkk........",
    ".........kkkkkkkkkkkk...........",
    ".......................kk.......",
]
IDOL_CREVICE = [
    ".kk...............................kk..",
    "...kkkk.......................kkkk....",
    "......kkkkkkkkkkkkkkkkkkkkkkkkk.......",
    "..........kkkkkkkkkkkkkkkkk...........",
    "............................kkk.......",
]
ROOT_CREVICE = [
    "kkkk....................................kkk.",
    "..kkkkk............................kkkkkkk..",
    ".....kk..........kkkk.............kkkk......",
    "...............kkkkkkk..........kkkkkk......",
]
BOWL_SHADE = ["........................kk....", "......kkk............kkkk.....", ".........kkkkkkkkkkkkk........"]


def _still(name, model, size, foot=None, **options):
    foot = foot or (size[0] / 2, size[1] - 3)
    return Still(name, lambda: sdf.render(model(), size, foot, **options))


def _slipper():
    """O contorno é o rejunte do canil, e não o preto do que se pega."""
    return fx.outline(sdf.render(strewn.slipper(), (36, 30), (17, 15), outline=False, **FLAT), palette.RAMPS["kennel_floor"][0])


def _snowed(name, model, size, foot, ink, snow, seed, **options):
    """O que ficou esquecido na neve: o contorno é o tom mais escuro da peça, e a neve cobre o pé
    dela, na linha snow."""

    def draw():
        image = sdf.render(model(), size, foot, outline=False, **options)
        return drifts.settled(fx.outline(image, palette.RAMPS[ink][0]), snow, seed)

    return Still(name, draw)


def _smoke(t):
    """O fio de fumaça de uma vela que se apagou. Ele balança cada vez mais e, no alto, se desfaz
    em pedaços."""
    width, height = SMOKE_SIZE
    image = fx.blank(width, height)
    lilac = palette.ramp("castle_wall")
    for up in range(SMOKE_FOOT[1] + 1):
        rise = up / SMOKE_FOOT[1]
        across = math.sin(up * 0.46 - math.tau * t) * (0.2 + 3.4 * rise**1.3)
        # Os vãos nascem no meio do caminho e crescem com ele.
        if (up - SMOKE_RISE * t) % SMOKE_RISE > SMOKE_RISE * min(1.0, 1.42 - 0.96 * rise):
            continue
        x, y = int(round(SMOKE_FOOT[0] + across)), SMOKE_FOOT[1] - up
        image[y, x] = (*lilac[6 if rise < 0.45 else 5], 255)
        if 0.12 < rise < 0.62:
            image[y, x + 1] = (*lilac[5 if rise < 0.45 else 4], 255)
    return image


def _settled(name, model, size, foot, below, top):
    """Enfeite que faz parte do chão: sem contorno, só com o escuro de below embaixo dele, a
    partir da linha top. O contorno preto fica para o que salta do piso, como o ossinho que
    se pega."""

    def draw():
        ground = fx.dots(fx.blank(*size), below, {"k": p.CREVICE}, 0, top)
        return fx.over(ground, sdf.render(model(), size, foot, outline=False, rim=0.0))

    return Still(name, draw)


def _sided(name, model, size, foot):
    """A peça que sai da parede do oeste e a que sai da do leste, uma o espelho da outra
    menos na luz."""
    return [
        _still(f"{name}_west", lambda: model(1), size, foot, **WALL),
        _still(f"{name}_east", lambda: model(-1), size, (size[0] - foot[0], foot[1]), **WALL),
    ]


def _moving(name, size, foot, model, frames, ticks):
    """O desenho parado e a folha dele em laço, com os quadros que frames faz a
    partir do desenho parado."""
    still = lru_cache(None)(lambda: sdf.render(model(), size, foot, **WALL))
    sheet = Sheet(f"{name}_loop", size, (0, 0), loose=True)
    return [Still(name, still), sheet.clip("loop", frames(still), ticks)]


def _swaying(name, size, foot, model, held, reach, waves=0.0):
    """Presa pelo alto, até a linha held (cloth.sway)."""

    def frames(still):
        return [lambda i=i: cloth.sway(still(), held, i / SWAYS, reach, waves) for i in range(SWAYS)]

    return _moving(name, size, foot, model, frames, 7)


def _posed(count, pose, size, foot):
    """Quadros de um modelo que se mexe sozinho. pose recebe de 0 a 1."""
    return lambda _still: [lambda i=i: sdf.render(pose(i / count), size, foot, **WALL) for i in range(count)]


def _crown(x, y):
    """Coroa de três pontas do estandarte do castelo final."""
    out = (abs(x) < 7.6) & (y > -3.6) & (y < 0.4)
    for at, tall in ((-6.4, 7.0), (0, 9.0), (6.4, 7.0)):
        out |= (y >= 0.4) & (abs(x - at) < (tall - y) * 0.42)
    return out


def items():
    leak = Sheet("leak", water.LEAK_SIZE, water.LEAK_FOOT, loose=True)
    return [
        Still("pools", water.pools),
        leak.clip("leak", water.leak(), ticks=3, loop=False).clip("tread", water.tread(), ticks=3, loop=False),
        Sheet("candle_smoke", SMOKE_SIZE, SMOKE_FOOT, loose=True).clip("rise", [lambda i=i: _smoke(i / SMOKES) for i in range(SMOKES)], 6),
        *[Still(name, lambda kind=kind: drifts.drift(*kind)) for name, kind in drifts.KINDS.items()],
        *behind(
            "stone",
            _still("torch", p.torch, (24, 36), (12, 33), **WALL),
            *_sided("torch", p.side_torch, (36, 36), (15, 33)),
            *_swaying("bone_tapestry", (36, 51), (18, 48), h.bone_tapestry, 5, 2.4, 0.55),
            _still("hound_medallion", h.hound_medallion, (36, 36), (18, 35), **WALL),
            _settled("bones_pile", p.bones_pile, (36, 24), (18, 15), CREVICE, 14),
            _still("rubble", p.rubble, (36, 24), (18, 15)),
            _settled("old_helm", strewn.old_helm, (42, 33), (17, 26), HELM_CREVICE, 24),
        ),
        *behind(
            "castle",
            *[_still(f"candelabra_{kind}".strip("_"), lambda kind=kind: p.candelabra(kind), (42, 45), (21, 43), **WALL) for kind in p.CANDLES],
            *_sided("candelabra", p.side_candelabra, (36, 45), (18, 43)),
            *_swaying("banner", (36, 51), (18, 48), p.banner, 5, 2.4, 0.55),
            _still("portrait", p.portrait, (36, 45), (18, 42), **WALL),
            *_swaying("fish_tapestry", (36, 51), (18, 48), h.fish_tapestry, 5, 2.4, 0.55),
            _still("duchess", h.duchess, (36, 45), (18, 42), **WALL),
        ),
        *behind(
            "ice",
            *_moving("mitten_line", (57, 36), (28.5, 34), pastimes.mitten_line, _posed(SWAYS, pastimes.mitten_line, (57, 36), (28.5, 34)), 7),
            _still("snowshoes", pastimes.snowshoes, (45, 36), (22.5, 35), **WALL),
            _still("trophy_fish", pastimes.trophy_fish, (54, 36), (27, 34), **WALL),
            _snowed("stones_capped", lambda: pastimes.capped_stones(0), (51, 33), (24, 22), "ice_wall", 26, 3),
            _snowed("stones_few", lambda: pastimes.capped_stones(1), (48, 30), (24, 20), "ice_wall", 24, 11),
            _snowed("branch_dry", lambda: pastimes.dry_branch(0), (51, 33), (24, 21), "brown", 25, 5),
            _snowed("branch_bent", lambda: pastimes.dry_branch(1), (48, 33), (24, 21), "brown", 25, 9),
            _snowed("mitten_lost", pastimes.lost_mitten, (33, 27), (15, 14), "wine", 24, 7, pitch=0.95),
        ),
        *behind(
            "moss",
            *_swaying("hanging_vines", (42, 54), (21, 50), h.hanging_vines, 2, 3.4, 0.8),
            _still("fossil", h.fossil, (48, 36), (24, 35), **WALL),
            _settled("root_loop", strewn.root_loop, (48, 27), (23, 20), ROOT_CREVICE, 18),
            _settled("idol_shard", strewn.idol_shard, (42, 33), (19, 26), IDOL_CREVICE, 24),
            _still("grass_tuft", p.grass_tuft, (36, 27), (18, 20)),
        ),
        *behind(
            "kennel",
            *_swaying("chain", (18, 45), (9, 43), p.chain, 6, 2.6),
            _still("collar_rack", pastimes.collar_rack, (57, 36), (28.5, 34), **WALL),
            _still("wanted_poster", pastimes.wanted_poster, (33, 39), (16.5, 36), **WALL),
            _settled("dog_bowl", p.dog_bowl, (30, 18), (15, 12), BOWL_SHADE, 14),
            _still("newspaper", strewn.newspaper, (42, 33), (20, 17), **FLAT),
            Still("slipper", _slipper),
        ),
        *behind("kennel", _still("kennel_bars", p.kennel_bars, (36, 36), (18, 35), **WALL), share=WINDOW),
        *behind(
            "windmill",
            *_moving("gear", (36, 36), (18, 35), p.gear, _posed(TURNS, lambda t: p.gear(turn=90 * t), (36, 36), (18, 35)), 5),
            *_moving("cuckoo_clock", (36, 51), (18, 49), trades.cuckoo_clock, _posed(TURNS, trades.cuckoo_clock, (36, 51), (18, 49)), 5),
            _still("flour_sack", p.flour_sack, (36, 36), (15, 30)),
            _still("sieve", strewn.sieve, (42, 36), (20, 29)),
            _still("fallen_sheaf", strewn.fallen_sheaf, (48, 33), (23, 18), pitch=0.70),
            _still("flour_shovel", strewn.flour_shovel, (57, 30), (27, 19)),
        ),
        *behind("windmill", _still("sky_window", p.window, (36, 36), (18, 35), **WALL), share=WINDOW),
        *behind(
            "sky",
            *_moving("pennants", (48, 30), (24, 33), p.pennants, _posed(SWAYS, p.pennants, (48, 30), (24, 33)), 5),
            *_moving("star_string", (51, 33), (25.5, 31), strewn.star_string, _posed(SWAYS, strewn.star_string, (51, 33), (25.5, 31)), 7),
            _still("laurel_wreath", strewn.laurel_wreath, (36, 39), (18, 38), **WALL),
            *_swaying("star_banner", (36, 51), (18, 48), p.star_banner, 5, 2.4, 0.55),
            *_moving("sky_dial", (36, 36), (18, 35), p.dial, _posed(HOURS, p.dial, (36, 36), (18, 35)), 8),
            *_moving("wind_chime", (33, 36), (16.5, 35), p.chime, _posed(TURNS, p.chime, (33, 36), (16.5, 35)), 5),
        ),
        *behind(
            "mine",
            _still("mine_lantern", p.lantern, (24, 36), (12, 45), **WALL),
            *_sided("mine_lantern", p.side_lantern, (30, 36), (12, 45)),
            _still("ceiling_lamp", p.ceiling_lamp, (24, 69), (12, 78), **WALL),
            _still("mine_beam", p.beam, (48, 48), (24, 48), **WALL),
            _still("helmet_pegs", trades.helmet_pegs, (57, 36), (29, 34), **WALL),
            *_moving("gold_vein", (60, 36), (30, 34), trades.gold_vein, _posed(TURNS, trades.gold_vein, (60, 36), (30, 34)), 6),
            *_moving("glow_shrooms", (48, 36), (24, 34), trades.glow_shrooms, _posed(SWAYS, trades.glow_shrooms, (48, 36), (24, 34)), 9),
            _still("mine_ore", p.ore, (36, 30), (18, 21)),
            _still("mine_pick", p.pickaxe, (42, 45), (19, 38)),
            _still("rope_coil", strewn.rope_coil, (45, 33), (18, 18), **FLAT),
            _still("scree", strewn.scree, (48, 24), (23, 16)),
        ),
        *behind(
            "keep",
            *_swaying("keep_banner", (36, 51), (18, 48), lambda: p.banner(_crown, True), 5, 2.4, 0.55),
            _still("keep_shield", p.shield, (36, 36), (18, 37), **WALL),
            _still("keep_poster", h.keep_poster, (36, 45), (18, 42), **WALL),
        ),
    ]
