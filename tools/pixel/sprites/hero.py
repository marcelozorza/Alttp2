"""O Giorgino, limpo e sujo de gosma, e o rastro da espada."""

from ..models import giorgino as g
from ..models import giorgino_acts as a
from ..sheet import Sheet

SIZE = (126, 114)
FOOT = (63, 90)


def _sheet(name, goo):
    sheet = Sheet(name, SIZE, FOOT, drop=9)
    sheet.turn("idle", g.idle, 8, 8, goo=goo)
    sheet.turn("walk", g.walk, 8, 4, goo=goo)
    sheet.turn("run", g.run, 6, 3, goo=goo)
    # Um quadro a cada quatro ticks do ritmo das orelhas.
    sheet.turn("flap", g.flap, 8, 4, goo=goo)
    sheet.turn("glide", g.glide, 4, 5, goo=goo)
    sheet.turn("blow", g.blow, 4, 3, goo=goo)
    sheet.turn("reach", g.reach, 1, goo=goo)
    # O quadro do pulo sai da velocidade, e não do relógio.
    sheet.turn("jump", a.jump, 10, 3, loop=False, goo=goo)
    sheet.turn("land", a.land, 3, 3, loop=False, goo=goo)
    sheet.turn("hurt", a.hurt, 5, 3, loop=False, goo=goo)
    sheet.turn("push", a.push, 6, 5, goo=goo)
    # Quem usa um item já começa no fim do gesto, e o resto é a volta.
    for name, pose in (("throw", a.throw), ("spit", a.spit), ("place", a.place)):
        sheet.turn(name, pose, 1, 6, loop=False, goo=goo)
        sheet.leave(name, "idle", (0.4, 0.75))
    sheet.turn("faint", a.faint, 10, 3, loop=False, sides=("down",), goo=goo)
    sheet.turn("fallen", a.fallen, 1, sides=("down",), goo=goo)
    return sheet


def items():
    clean = _sheet("giorgino", False)
    clean.turn("blink", g.idle, 1, sides=("down", "side"), blink=True)
    clean.turn("swing", g.swing, 5, 2, loop=False)
    clean.turn("cheer", g.cheer, 8, 5, sides=("down",))
    # As manias de quem fica parado.
    clean.turn("look", g.look, 16, 5, loop=False)
    clean.turn("sniff", g.sniff, 18, 4, loop=False)
    clean.turn("scratch", g.scratch, 4, 4)
    clean.turn("stretch", g.stretch, 18, 4, loop=False)
    clean.turn("shake", g.shake, 4, 3)
    return [clean, _sheet("giorgino_goo", True)]
