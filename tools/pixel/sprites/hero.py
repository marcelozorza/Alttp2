"""O Giorgino, limpo e sujo de gosma, e o rastro da espada."""

import functools

from ..models import giorgino as g
from ..models import giorgino_acts as a
from ..models import giorgino_nag as n
from ..models import giorgino_steps as s
from ..sheet import Sheet

SIZE = (126, 114)
FOOT = (63, 90)
# Limpo ele golpeia, e a ponta da lâmina passa embaixo dos pés.
CLEAN_SIZE = (126, 123)

# No pulo ele cresce, por estar mais perto da câmera. Cada uma das dez poses é desenhada
# nos tamanhos por que ele passa nela, de 4 em 4 por cento, no pulo comum e no da mola
# forte. As alturas são as de player/leap.gd, e o crescimento, o de player/player_art.gd.
LEAP_SIZE = (174, 192)
LEAP_FOOT = (87, 144)
POSES = 10
SWING = 5
STEP = 0.04
HEIGHTS = (44.0, 80.0)
GROWTH = 0.25 / 44.0


def _leap():
    """As poses do pulo: o t de cada uma, o momento em que ela aparece e o tamanho."""
    steps = []
    for pose in range(POSES):
        # Quem flutua sem pular fica no meio do pulo, sem crescer.
        sizes = {0} if pose in (POSES // 2 - 1, POSES // 2) else set()
        for height in HEIGHTS:
            ends = sorted(4.0 * p * (1.0 - p) * height * GROWTH / STEP for p in (pose / POSES, (pose + 1) / POSES))
            sizes.update(range(round(ends[0]), round(ends[1]) + 1))
        steps += [(pose / (POSES - 1), (pose + 0.5) / POSES, 1.0 + size * STEP) for size in sorted(sizes)]
    return steps


def _air_swing():
    """O golpe no ar: os cinco quadros dele em cada tamanho, de 8 em 8 por cento."""
    sizes = range(int(max(HEIGHTS) * GROWTH / STEP / 2) + 1)
    return [(k / (SWING - 1), (k + 0.5) / SWING, 1.0 + size * STEP * 2) for k in range(SWING) for size in sizes]


def _sheet(name, size, goo):
    sheet = Sheet(name, size, FOOT, drop=9)
    sheet.turn("idle", g.idle, 8, 8, goo=goo)
    sheet.turn("walk", s.walk, s.WALK_FRAMES, s.WALK_TICKS, goo=goo)
    sheet.turn("run", s.run, s.RUN_FRAMES, s.RUN_TICKS, goo=goo)
    # Das quatro patas a em pé. Quando ele começa a correr, passa ao contrário.
    sheet.turn("rise", s.rise, 2, 3, loop=False, goo=goo)
    sheet.turn("halt", s.halt, 2, 3, loop=False, goo=goo)
    # Um quadro a cada quatro ticks do ritmo das orelhas.
    sheet.turn("flap", g.flap, 8, 4, goo=goo)
    sheet.turn("glide", g.glide, 4, 5, goo=goo)
    sheet.turn("blow", g.blow, 4, 3, goo=goo)
    sheet.turn("stream", g.blow, 4, 3, goo=goo, flame=True)
    sheet.turn("reach", g.reach, 4, 8, goo=goo)
    sheet.turn("land", a.land, 3, 3, loop=False, goo=goo)
    sheet.turn("hurt", a.hurt, 5, 3, loop=False, goo=goo)
    sheet.turn("push", a.push, 6, 5, goo=goo)
    # Quem usa um item já começa no fim do gesto, e o resto é a volta.
    for name, pose in (("throw", a.throw), ("place", a.place)):
        sheet.turn(name, pose, 1, 6, loop=False, goo=goo)
        sheet.leave(name, "idle", (0.4, 0.75))
    sheet.turn("cast", a.cast, 3, 4, loop=False, goo=goo)
    sheet.close("cast", functools.partial(a.calm, goo=goo), 2)
    sheet.turn("faint", a.faint, 10, 3, loop=False, sides=("down",), goo=goo)
    sheet.turn("fallen", a.fallen, 1, sides=("down",), goo=goo)
    return sheet


def items():
    clean = _sheet("giorgino", CLEAN_SIZE, False)
    clean.turn("blink", g.idle, 1, sides=("down", "side"), blink=True)
    clean.turn("swing", g.swing, SWING, 2, loop=False)
    # A carga que cresce e a completa, parado e andando, e o giro, com um quadro por tick e
    # sem lado.
    clean.turn("brace", g.brace, 5, 4, loop=False)
    clean.turn("brim", g.brim, 2, 4)
    clean.turn("prowl", s.prowl, s.WALK_FRAMES, s.WALK_TICKS)
    clean.turn("stalk", s.stalk, s.WALK_FRAMES, s.WALK_TICKS)
    clean.run("spin", g.spin, 16, 1)
    clean.turn("cheer", g.cheer, 8, 5, sides=("down",))
    # As manias de quem fica parado.
    clean.turn("look", g.look, 16, 5, loop=False)
    clean.turn("sniff", g.sniff, 18, 4, loop=False)
    clean.turn("scratch", g.scratch, 4, 4)
    clean.turn("stretch", g.stretch, 18, 4, loop=False)
    clean.turn("shake", g.shake, 4, 3)
    # A reclamação é sempre de frente, para quem joga. Antes dela ele se vira para a câmera.
    clean.turn("face", n.face, 4, 3, loop=False)
    clean.run("nag", n.nag, n.FRAMES, 3, loop=False)
    leap = Sheet("giorgino_leap", LEAP_SIZE, LEAP_FOOT, drop=9, trim=True)
    leap.sized("clean", a.jump, _leap())
    leap.sized("goo", a.jump, _leap(), goo=True)
    leap.sized("swing", g.swing, _air_swing())
    return [clean, _sheet("giorgino_goo", SIZE, True), leap]
