"""Folhas dos nove chefes."""

from functools import partial

from .. import fx, sdf
from ..models import bosses as b
from ..models import crab as crabs
from ..models import hound as hounds
from ..models import mole
from ..models.crab import SHELLS, crab
from ..models.hound import hound
from ..models.panther import panther
from ..sheet import SIDES, Sheet
from ..tween import between

# Sequência: quadros, ticks de cada um.
ACTS = {"walk": (12, 3), "slam_windup": (4, 4), "slam": (6, 4), "charge_windup": (4, 4), "charge": (8, 2), "recover": (8, 4)}
# A pantera anda bem mais depressa que os outros, e por isso trota.
PANTHER = dict({k: v for k, v in ACTS.items() if not k.startswith("slam")}, walk=(12, 2))
MOLE_ONCE = {"sink": (10, 3), "flung": (7, 3), "roll": (9, 3)}
# A patada da toupeira: os quadros, os ticks de cada um e os riscos das quatro garras em cada
# quadro dela (ver fx.slash). No fim eles se partem.
SWIPE = (10, 2)
RAKES = {
    4: ((69, 69, 5, 0, 34), (61, 61, 5, 0, 30), (53, 54, 4, 0, 26), (45, 46, 3, 0, 20)),
    5: ((69, 67, 7, 0, 126), (60, 59, 6, 0, 108), (51, 51, 5, 0, 90), (42, 43, 4, 0, 66)),
    6: ((69, 67, 6, 0, 104), (60, 59, 5, 0, 84), (51, 51, 4, 0, 60), (68, 66, 3, 110, 146, 1.0), (59, 58, 3, 92, 124, 1.0)),
    7: ((68, 67, 4, 8, 40, 0.8), (60, 59, 3, 14, 52, 0.8), (67, 66, 3, 52, 86, 1.0), (58, 58, 3, 64, 90, 1.2)),
}
# O golpe em quem fica colado nos dois primeiros chefes: o aviso, de meio segundo, e o golpe,
# que bate no primeiro quadro e volta ao passo. O que cada quadro anda do passo até a pose
# armada, e o quanto da varrida já passou.
SNAP_WINDUP, SNAP = (10, 3), (8, 3)
ARMING = (0.82, 1.10, 1.0)
SWEPT = (0.0, 0.72, 1.0)
# A volta desfaz a varrida pelo mesmo caminho, para a pinça não passar por cima da cara: de
# que ponto dela cada quadro parte, e o quanto já anda até o passo.
RETURN = ((0.5, 0.16), (0.0, 0.5), (0.0, 0.86), (0.0, 1.04), (0.0, 1.0))
# Os riscos, nos três quadros da varrida: os dois dedos da pinça, e as presas da mordida.
PINCER = (
    ((107, 107, 14, 0, 206), (90, 94, 9, 0, 150), (106, 105, 6, 216, 250, 0.8)),
    ((107, 105, 10, 0, 112), (90, 92, 6, 4, 78), (106, 105, 6, 124, 164, 0.8), (105, 104, 4, 176, 206, 1.4)),
    ((106, 104, 5, 26, 70, 0.8), (91, 91, 4, 30, 68, 1.0), (105, 104, 4, 84, 118, 1.4)),
)
FANGS = (
    ((106, 106, 9, 0, 206), (94, 96, 6, 0, 170), (83, 86, 5, 0, 130), (72, 76, 4, 0, 90), (105, 104, 5, 216, 250, 0.8)),
    ((106, 104, 7, 0, 112), (94, 94, 5, 4, 90), (83, 84, 4, 8, 68), (105, 104, 5, 124, 164, 0.8), (93, 93, 4, 104, 136, 1.0)),
    ((105, 103, 5, 26, 70, 0.8), (93, 93, 4, 30, 68, 1.0), (104, 103, 4, 84, 118, 1.4)),
)
GARGOYLE = {"perch": (4, 14), "land": (6, 8), "fly": (10, 3), "windup": (8, 2), "dive": (4, 2)}
# As passagens de uma pose para outra, como em critters.py. halt é o cansaço de depois
# da investida, com os mesmos quadros do de depois da pancada.
EXITS = {
    "slam_windup": ("slam", (0.4, 0.8), 2),
    "recover": ("walk", (0.35, 0.75), 3),
}
ENTRIES = {
    "slam_windup": ("walk", (0.3, 0.65, 0.9, 1.04), 3),
    "charge_windup": ("walk", (0.4, 0.8, 1.06), 3),
    "charge": ("charge_windup", (0.5,), 3),
    "recover": ("slam", (0.35, 0.75), 4),
    "halt": ("charge", (0.35, 0.75), 4, "recover"),
}
# O martelo do Rei corre em brasa e esfria enquanto ele para.
KING_ENTRIES = ENTRIES | {"halt": (*ENTRIES["halt"], 0, lambda share: {"ember": 1.0 - share})}
PANTHER_ENTRIES = {clip: ENTRIES[clip] for clip in ("charge_windup", "charge", "halt")}
GARGOYLE_ENTRIES = {
    "windup": ("fly", (0.4, 0.8, 1.05), 3),
    "dive": ("windup", (0.5,), 3),
    # Ela cansa onde o mergulho acaba, e o corpo sai de um para o outro.
    "land": ("dive", (0.35, 0.75), 4),
    # Da pousada ela ergue as asas primeiro, e o corpo vai atrás: quem está batendo vê que a
    # hora acabou. No alto da batida elas descem. Os 30 ticks da decolagem acabam no fim da
    # volta, onde o voo em círculos começa.
    "takeoff": ("land", (0.15, 0.55, 0.9), 4, "fly", 4, lambda share: {"unfurl": min(1.0, 0.45 + share)}),
}
WALK = "walk"
FRONT = ("down",)
# A Sentinela raspa a pata duas vezes no aviso da investida, no compasso do som dele
# (sentinel_charge_warn, em tools/sfx.py): a volta tem 18 ticks, e a primeira começa na entrada.
SENTINEL_ACTS = dict(ACTS, charge_windup=(6, 3))
# Como cada um espera o Giorgino: a pose, os quadros, os ticks de cada um e a pose a que o
# levantar leva. Só de frente, porque nas salas deles se entra por baixo. A gárgula e o Rei
# acordam fora da vista e não têm descanso.
TUCKED = ("rest", 6, 10, WALK)
STATUE = ("sit", 1, 10, WALK)
HANGING = ("rest", 4, 8, WALK)
SITTING = ("rest", 6, 10, "idle")
# As três cabeças acordam uma de cada vez, e o levantar é uma pose só para isso.
GUARDING = ("guard", 4, 8, "rouse")
# A pantera se espreguiça, se eriça e ruge, e isso pede mais quadros que os dos outros.
ASLEEP = ("asleep", 6, 10, "rouse", 14)
RISING = ((0.05, 0.18, 0.40, 0.66, 0.90, 1.06, 1.03), 4)
ROOM = {"room": (330, 330), "foot": (165, 240)}


def _sheet(name, model, clips, side=78.0, front=0.0, sides=SIDES, room=(270, 270), foot=(135, 195), entries=None, exits=None, falls=None, rest=None, aside=False, falls_aside=False):
    """falls é a pose em que ele leva o último golpe. Quem nunca cai com esta folha,
    porque a casca não deixa, não a diz. rest é como ele espera a luta. Com aside, o
    modelo também recebe se é visto de lado, para fazer outra pose, e com falls_aside,
    também no tombo."""
    sheet = Sheet(name, room, foot, side=side, front=front, trim=True)
    seen = (lambda clip, t, yaw, **more: model(clip, t, yaw == side, **more)) if aside else (lambda clip, t, _yaw: model(clip, t))
    for clip, (count, ticks) in clips.items():
        # A pancada começa no tick em que bate e acaba assentada, de onde o cansaço parte.
        sheet.turn(clip, lambda t, yaw, clip=clip, **more: seen(clip, t, yaw, **more), count, ticks, clip != "slam", sides)
    # A saída primeiro, que quem divide os quadros de outra sequência leva junto.
    for clip, passage in (exits or {}).items():
        sheet.leave(clip, *passage, sides=sides)
    for clip, passage in (entries or {}).items():
        sheet.enter(clip, *passage, sides=sides)
    if falls:
        _defeat(sheet, model, falls, sides, seen if falls_aside else None)
    return _waiting(sheet, model, rest) if rest else sheet


def _waiting(sheet, model, rest):
    """A pose de quem ainda não acordou, e o levantar: o caminho até a pose de up ou, se up não
    é uma sequência da folha, os quadros dela, que rest também pode contar."""
    pose, count, ticks, up, *steps = rest
    sheet.turn("rest", lambda t, _yaw: model(pose, t), count, ticks, sides=FRONT)
    if up in sheet.poses:
        return sheet.leave("rest", up, *RISING, sides=FRONT)
    shares, pace = RISING
    return sheet.close("rest", lambda t, _yaw: model(up, t), *(steps or [len(shares)]), pace, sides=FRONT)


def _defeat(sheet, model, start, sides=SIDES, seen=None):
    """O recuo do último golpe e o tombo, no passo de enemies/boss_fall.gd."""
    seen = seen or (lambda clip, t, _yaw: model(clip, t))
    for clip in ("reel", "fallen"):
        sheet.turn(clip, lambda t, yaw, clip=clip: seen(clip, t, yaw), sides=sides)
    return sheet.enter("reel", start, (0.4, 1.1), 2, sides=sides).enter("fallen", "reel", (0.2, 0.5, 0.82), 3, sides=sides)


def _snapping(sheet, model, looks, rakes):
    """O golpe em quem fica colado nele. looks é o módulo do modelo, que diz o meio, o alcance e
    o ângulo da varrida. O risco no ar passa por trás do corpo: quem o faz fica à vista."""
    size, foot, (wide, deep) = sheet.size, sheet.foot, looks.SNAP_REACH

    def arm(t, yaw):
        armed, k = model("snap_windup", t, yaw), round(t * (SNAP_WINDUP[0] - 1))
        return between(model(WALK, 0.0, yaw), armed, ARMING[k]) if k < len(ARMING) - 1 else armed

    def strike(t, yaw):
        k = round(t * (SNAP[0] - 1))
        if k >= len(SWEPT):
            since, share = RETURN[k - len(SWEPT)]
            return between(model("snap", since, yaw), model(WALK, 0.0, yaw), share)
        middle = (foot[0], foot[1] + int(looks.SNAP_MIDDLE))
        trail = fx.slash(size, middle, (0, 0), *looks.snap_swing(SWEPT[k], yaw), rakes[k], taper=0.55, reach=wide, ramp="bone", flat=deep / wide)
        return fx.over(trail, sdf.render(model("snap", SWEPT[k], yaw), size, foot, yaw=yaw))

    sheet.turn("snap_windup", arm, *SNAP_WINDUP, loop=False)
    return sheet.turn("snap", strike, *SNAP, loop=False)


def _boss(name, model, side=78.0, **options):
    return _sheet(name, model, ACTS, side, entries=ENTRIES, exits=EXITS, **options)


def _king(name, armored):
    """Sem a armadura ele cai de joelhos e se levanta. Quando ela se refaz com ele ainda no
    chão, é dali que ele ergue o martelo, e a folha dela só tem essa pose para isso."""
    model, clips, exits, falls = partial(b.king, armored=armored), ACTS | {"kneel": (1, 36)}, EXITS, None
    entries = KING_ENTRIES | {"rise_windup": ("kneel", *ENTRIES["slam_windup"][1:], "slam_windup")}
    if not armored:
        clips, falls = ACTS | {"kneel": (6, 6)}, WALK
        entries = KING_ENTRIES | {"kneel": (WALK, (0.35, 0.75, 1.05), 4)}
        exits = EXITS | {"kneel": (WALK, (0.25, 0.55, 0.85), 4)}
    return _sheet(name, model, clips, 72.0, entries=entries, exits=exits, falls=falls, aside=True, **ROOM)


def _hound(name, front=24.0, acts=ACTS, falls=None, rest=None, windup="charge_windup", **looks):
    """Um cão é comprido: de frente e de costas, aparece um pouco de lado."""
    poses = {"recover": "spent", "charge_windup": windup}
    return _sheet(name, lambda clip, t: hound(poses.get(clip, clip), t, **looks), acts, front=front, entries=ENTRIES, exits=EXITS, falls=falls, rest=rest, **ROOM)


def _sentinel(name, falls=None, rest=None, **looks):
    sheet = _hound(name, acts=SENTINEL_ACTS, windup="paw", falls=falls, rest=rest, **looks)
    return _snapping(sheet, lambda clip, t, yaw: hound(clip, t, yaw=yaw, **looks), hounds, FANGS)


def _crab(skin):
    """A de gelo novo é a do chefe do tutorial, que não dá a pinçada."""
    ends = {"falls": WALK, "falls_aside": True} if skin == "core" else {"rest": TUCKED}
    sheet = _boss(f"crab_{skin}", lambda clip, t, aside=False: crab(clip, t, skin, aside), aside=True, **ends)
    if skin == "shell":
        return sheet
    return _snapping(sheet, lambda clip, t, yaw: crab(clip, t, skin, yaw == sheet.yaws["side"], yaw), crabs, PINCER)


def _panther(name, calm, **options):
    """Uma folha para cada pelo dela, com as mesmas sequências nos mesmos ticks: o frisbee se
    prende e se solta no meio de qualquer ação, e enemies/panther.gd só troca a folha."""
    return _sheet(name, partial(panther, calm=calm), PANTHER, front=24.0, entries=PANTHER_ENTRIES, **options, **ROOM)


def _swipe(t, yaw):
    """A patada, com o rastro das garras: metade dele passa por trás dela e metade, pela frente."""
    size, foot = ROOM["room"], ROOM["foot"]
    body = sdf.render(mole.swipe(t, yaw), size, foot, yaw=yaw)
    rakes = RAKES.get(round(t * (SWIPE[0] - 1)))
    if not rakes:
        return body
    wide, deep = mole.REACH
    middle = foot[1] + int(mole.SWING[1])
    trail = fx.slash(size, (foot[0], middle), (0, 0), mole.swing(t, yaw)[0], True, rakes, reach=wide, ramp="bone", flat=deep / wide)
    behind, ahead = trail.copy(), trail.copy()
    behind[middle:], ahead[:middle] = 0, 0
    return fx.over(fx.over(behind, body), ahead)


def _mole():
    """Só a patada e o ficar de pé têm lado. No resto ela está sempre de frente."""
    sheet = _sheet("drill_mole", mole.mole, {"idle": (4, 10)}, 68.0, **ROOM)
    sheet.turn("swipe", _swipe, *SWIPE, loop=False)
    for clip, (count, ticks) in MOLE_ONCE.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: mole.mole(clip, t), count, ticks, loop=False, sides=FRONT)
    sheet.turn("belly", lambda t, _yaw: mole.mole("belly", t), 8, 4, sides=FRONT)
    return _waiting(_defeat(sheet, mole.mole, "belly", FRONT), mole.mole, SITTING)


def _furrow():
    sheet = Sheet("mole_furrow", (90, 66), (45, 42), trim=True)
    for i in range(3):
        sheet.clip(f"rest_{i}", [lambda i=i, t=t / 7: mole.furrow(30 + i, t) for t in range(5)], 16, loop=False)
    return sheet


def items():
    return [
        *(_crab(skin) for skin in SHELLS),
        _hound("cerberus_shell", looks="cerberus", heads=3, armor=True, front=12.0, rest=GUARDING),
        _hound("cerberus_core", looks="cerberus", heads=3, ember=True, front=12.0, falls=WALK),
        _sentinel("sentinel_shell", looks="stone", collar="carved", rest=STATUE),
        _sentinel("sentinel_frost", looks="ice", collar="carved"),
        _sentinel("sentinel_core", looks="rottweiler", falls=WALK),
        _panther("panther", 0.0, rest=ASLEEP),
        _panther("panther_ruffled", 0.25),
        _panther("panther_sleek", 1.0, falls=WALK),
        _boss("scarecrow_shell", lambda clip, t, aside=False: b.scarecrow(clip, t, True, aside), 54.0, rest=HANGING, aside=True, **ROOM),
        _boss("scarecrow_core", lambda clip, t, aside=False: b.scarecrow(clip, t, False, aside), 54.0, falls=WALK, aside=True, **ROOM),
        _sheet("gargoyle", b.gargoyle, GARGOYLE, 62.0, entries=GARGOYLE_ENTRIES, falls="land", aside=True, **ROOM),
        _mole(),
        _furrow(),
        _sheet("mole_mound", mole.mound, {"mound": (8, 3), "warn": (8, 2)}, 68.0),
        _king("iron_king_armor", True),
        _king("iron_king_bare", False),
    ]
