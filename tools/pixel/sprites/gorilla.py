"""O gorila das ruínas, a pedra que ele atira e os pilares em que ele sobe."""

from .. import fx, palette, perch
from ..models.gorilla import chunk, crumbled
from ..sdf import Model, render
from ..sheet import Sheet, Still
from ..themes import THEMES


# A pedra no ar tem o meio dela no pé da folha, e no chão, o lugar em que ela bateu.
SIZE, FOOT = (228, 180), (114, 108)


def _tumbling(t):
    """A pedra no ar, que gira para a frente."""
    m = Model()
    chunk(m, turn=(360 * t, 18, 10))
    return render(m, SIZE, FOOT, pitch=0.0)


def _burst(t):
    """A pedra estoura em cacos, e a poeira do piso corre em roda até a borda das três casas."""
    balls, bites = fx.lobes(t, (FOOT[0], FOOT[1] + 3), 13, 12, 14, (20, 52), (9.0, 17.0), 8, slow=0.62, flat=0.76, shut=0.10)
    mask, light, _thick = fx.cloud(*SIZE, balls, 12, bites=bites, frayed=0.10)
    dust = fx.paint(mask, 0.36 + 0.64 * light, "moss_slab", palette.RAMPS["moss_slab"][1])
    return fx.over(dust, render(crumbled(t), SIZE, FOOT))


def items():
    return [
        Sheet("gorilla_rock", SIZE, FOOT, trim=True, loose=True).run("fly", _tumbling, 8, 3).run("burst", _burst, 10, 3, loop=False),
        Sheet("gorilla_rock_aim", (144, 144), (72, 72), loose=True).run("aim", lambda t: fx.square_aim(144, t, "#f27057", "#9e2439", corner=12), 16, 3, loop=False),
        *(Still(name, lambda kind=kind: perch.perch(THEMES["moss"], kind)) for kind, name in enumerate(("perch", "perch_b"))),
    ]
