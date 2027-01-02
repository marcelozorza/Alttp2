"""Folhas dos nove chefes."""

from functools import partial

from .. import fx, sdf, snap
from ..models import bosses as b
from ..models import crab as crabs
from ..models import hound as hounds
from ..models import mole
from ..models.crab import SHELLS, crab
from ..models.gargoyle import WINGBEAT, gargoyle
from ..models.hound import hound
from ..models.panther import SWAT, panther
from ..sheet import SIDES, Sheet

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
# Os riscos do golpe em quem fica colado neles, em cada quadro da varrida (ver snap.py): os dois
# dedos da pinça, as presas da Sentinela, as garras da pantera, as três bocas do Cérbero, os dois
# braços do espantalho, a asa da gárgula, as garras das duas mãos da toupeira e o martelo do Rei.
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
CLAWS = (
    ((108, 108, 8, 0, 206), (99, 100, 7, 0, 180), (90, 92, 6, 0, 150), (81, 84, 5, 0, 120), (107, 106, 5, 216, 250, 0.8)),
    ((108, 106, 6, 0, 112), (99, 99, 5, 3, 92), (90, 90, 5, 6, 76), (81, 82, 4, 8, 60), (107, 106, 5, 124, 164, 0.8), (98, 97, 4, 108, 140, 1.0)),
    ((107, 105, 5, 26, 70, 0.8), (98, 98, 4, 30, 68, 1.0), (89, 89, 4, 34, 64, 1.0), (106, 105, 4, 84, 118, 1.4)),
)
BITES = (
    ((111, 111, 10, 0, 104), (99, 101, 6, 0, 84), (88, 91, 5, 0, 62), (78, 81, 4, 0, 40)),
    ((111, 109, 7, 0, 66), (99, 99, 5, 4, 50), (88, 89, 4, 8, 40)),
    ((110, 108, 5, 24, 60, 0.8), (98, 98, 4, 28, 58, 1.0)),
)
SLEEVES = (
    ((99, 99, 12, 0, 168), (88, 90, 7, 0, 128), (78, 81, 5, 0, 92)),
    ((99, 97, 8, 0, 96), (88, 88, 5, 4, 72), (78, 79, 4, 8, 52)),
    ((98, 96, 5, 26, 72, 0.8), (87, 87, 4, 30, 66, 1.0)),
)
WINGTIPS = (
    ((105, 105, 12, 0, 206), (95, 97, 7, 0, 170), (84, 87, 6, 0, 130), (73, 77, 4, 0, 90), (104, 103, 5, 216, 250, 0.8)),
    ((105, 103, 8, 0, 112), (95, 95, 5, 4, 90), (84, 85, 4, 8, 68), (104, 103, 5, 124, 164, 0.8), (94, 94, 4, 104, 136, 1.0)),
    ((104, 102, 5, 26, 70, 0.8), (94, 94, 4, 30, 68, 1.0), (103, 102, 4, 84, 118, 1.4)),
)
SCRATCHES = (
    ((108, 108, 7, 0, 168), (99, 100, 6, 0, 140), (90, 92, 5, 0, 112), (81, 84, 4, 0, 84)),
    ((108, 106, 6, 0, 96), (99, 99, 5, 3, 80), (90, 90, 4, 6, 64), (81, 82, 4, 8, 50)),
    ((107, 105, 5, 26, 72, 0.8), (98, 98, 4, 30, 68, 1.0), (89, 89, 4, 34, 64, 1.0)),
)
EMBERS = (
    ((108, 108, 14, 0, 206), (94, 96, 9, 0, 170), (82, 85, 6, 0, 130), (72, 76, 4, 0, 90), (107, 106, 6, 216, 250, 0.8)),
    ((108, 106, 9, 0, 112), (94, 94, 6, 4, 90), (82, 83, 4, 8, 68), (107, 106, 5, 124, 164, 0.8), (93, 93, 4, 104, 136, 1.0)),
    ((107, 105, 5, 26, 70, 0.8), (93, 93, 4, 30, 68, 1.0), (106, 105, 4, 84, 118, 1.4)),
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
# O martelo do Rei corre em brasa e esfria enquanto ele para. Na pancada e na investida, ele dá a volta.
KING_ENTRIES = ENTRIES | {
    "charge": (*ENTRIES["charge"], None, 0, lambda share: {"arc": (b.HEAVE, share)}),
    "halt": (*ENTRIES["halt"], 0, lambda share: {"ember": 1.0 - share}),
}
KING_EXITS = EXITS | {"slam_windup": (*EXITS["slam_windup"], lambda share: {"arc": (b.CHOP, share)})}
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


def _sheet(name, model, clips, side=78.0, front=0.0, sides=SIDES, room=(270, 270), foot=(135, 195), entries=None, exits=None, falls=None, rest=None, aside=False, falls_aside=False, turned=False):
    """falls é a pose em que ele leva o último golpe. Quem nunca cai com esta folha,
    porque a casca não deixa, não a diz. rest é como ele espera a luta. Com aside, o
    modelo também recebe se é visto de lado, para fazer outra pose, e com falls_aside,
    também no tombo. Com turned, ele sempre recebe de onde a câmera o vê."""
    sheet = Sheet(name, room, foot, side=side, front=front, trim=True)
    seen = model if turned else (lambda clip, t, yaw, **more: model(clip, t, yaw == side, **more)) if aside else (lambda clip, t, _yaw: model(clip, t))
    for clip, (count, ticks) in clips.items():
        # A pancada começa no tick em que bate e acaba assentada, de onde o cansaço parte.
        sheet.turn(clip, lambda t, yaw, clip=clip, **more: seen(clip, t, yaw, **more), count, ticks, clip != "slam", sides)
    # A saída primeiro, que quem divide os quadros de outra sequência leva junto.
    for clip, passage in (exits or {}).items():
        sheet.leave(clip, *passage, sides=sides)
    for clip, passage in (entries or {}).items():
        sheet.enter(clip, *passage, sides=sides)
    if falls:
        _defeat(sheet, model, falls, sides, seen if falls_aside or turned else None)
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


def _boss(name, model, side=78.0, **options):
    return _sheet(name, model, ACTS, side, entries=ENTRIES, exits=EXITS, **options)


def _king(name, armored):
    """Sem a armadura ele cai de joelhos e se levanta. Quando ela se refaz com ele ainda no
    chão, é dali que ele ergue o martelo, e a folha dela só tem essa pose para isso."""
    model, clips, exits, falls = partial(b.king, armored=armored), ACTS | {"kneel": (1, 36)}, KING_EXITS, None
    entries = KING_ENTRIES | {"rise_windup": ("kneel", *ENTRIES["slam_windup"][1:], "slam_windup")}
    if not armored:
        clips, falls = ACTS | {"kneel": (6, 6)}, WALK
        entries = KING_ENTRIES | {"kneel": (WALK, (0.35, 0.75, 1.05), 4)}
        exits = KING_EXITS | {"kneel": (WALK, (0.25, 0.55, 0.85), 4)}
    sheet = _sheet(name, model, clips, 72.0, entries=entries, exits=exits, falls=falls, aside=True, falls_aside=True, **ROOM)

    def seen(clip, t, yaw, **more):
        return model(clip, t, yaw == sheet.yaws["side"], yaw=yaw, **more)

    # Ajoelhado, ele golpeia e volta ao joelho. O martelo esfria enquanto ele para.
    for still, prefix in (("walk", ""),) if armored else (("walk", ""), ("kneel", "kneel_")):
        blur = partial(b.twirled, foot=ROOM["foot"], kneeling=bool(prefix))
        snap.add(sheet, seen, b.MAUL, EMBERS, "fire", still, prefix, blur=blur, back=lambda share: {"ember": max(0.0, 1.0 - share)})
    return sheet


def _hound(name, front=24.0, acts=ACTS, falls=None, rest=None, windup="charge_windup", **looks):
    """Um cão é comprido: de frente e de costas, aparece um pouco de lado."""
    poses = {"recover": "spent", "charge_windup": windup}
    return _sheet(name, lambda clip, t, yaw=0.0: hound(poses.get(clip, clip), t, yaw=yaw, **looks), acts, front=front, entries=ENTRIES, exits=EXITS, falls=falls, rest=rest, turned=True, **ROOM)


def _cerberus(name, front=12.0, **looks):
    """As três cabeças mordem quem fica colado nele, uma para cada lado."""
    poses = {part: looks.pop(part, None) for part in ("falls", "rest")}
    looks |= {"looks": "cerberus", "heads": 3}
    sheet = _hound(name, front, **poses, **looks)
    return snap.add(sheet, lambda clip, t, yaw: hound(clip, t, yaw=yaw, **looks), hounds.BITES, BITES)


def _sentinel(name, falls=None, rest=None, **looks):
    sheet = _hound(name, acts=SENTINEL_ACTS, windup="paw", falls=falls, rest=rest, **looks)
    return snap.add(sheet, lambda clip, t, yaw: hound(clip, t, yaw=yaw, **looks), hounds.BITE, FANGS)


def _crab(skin):
    """As três cascas do caranguejo: a de gelo novo é a do chefe do tutorial."""
    ends = {"falls": WALK, "falls_aside": True} if skin == "core" else {"rest": TUCKED}
    sheet = _boss(f"crab_{skin}", lambda clip, t, aside=False: crab(clip, t, skin, aside), aside=True, **ends)
    return snap.add(sheet, lambda clip, t, yaw: crab(clip, t, skin, yaw == sheet.yaws["side"], yaw), crabs.PINCH, PINCER)


def _panther(name, calm, **options):
    """Uma folha para cada pelo dela, com as mesmas sequências nos mesmos ticks: o frisbee se
    prende e se solta no meio de qualquer ação, e enemies/panther.gd só troca a folha."""
    sheet = _sheet(name, partial(panther, calm=calm), PANTHER, front=24.0, entries=PANTHER_ENTRIES, **options, **ROOM)
    return snap.add(sheet, lambda clip, t, yaw: panther(clip, t, calm, yaw), SWAT, CLAWS)


def _scarecrow(name, lit, **ends):
    sheet = _boss(name, lambda clip, t, aside=False: b.scarecrow(clip, t, lit, aside), 54.0, aside=True, **ends, **ROOM)
    return snap.add(sheet, lambda clip, t, yaw: b.scarecrow(clip, t, lit, yaw == sheet.yaws["side"], yaw), b.WHIRL, SLEEVES)


def _gargoyle():
    """Ela só é alcançada enquanto descansa no chão, e é dali que varre e para ali que volta."""
    sheet = _sheet("gargoyle", gargoyle, GARGOYLE, 62.0, entries=GARGOYLE_ENTRIES, falls="land", turned=True, **ROOM)
    return snap.add(sheet, gargoyle, WINGBEAT, WINGTIPS, still="land", back=lambda share: {"folding": 1.0 - share})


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
    """Só a patada e o ficar de pé têm lado. No resto ela está sempre de frente. Quem cola nela só
    a alcança de barriga para cima, e é assim que ela golpeia."""
    sheet = _sheet("drill_mole", mole.mole, {"idle": (4, 10)}, 68.0, **ROOM)
    sheet.turn("swipe", _swipe, *SWIPE, loop=False)
    for clip, (count, ticks) in MOLE_ONCE.items():
        sheet.turn(clip, lambda t, _yaw, clip=clip: mole.mole(clip, t), count, ticks, loop=False, sides=FRONT)
    sheet.turn("belly", lambda t, _yaw: mole.mole("belly", t), 8, 4, sides=FRONT)
    snap.add(sheet, lambda clip, t, _yaw: mole.mole(clip, t), mole.RAKE, SCRATCHES, still="belly", sides=FRONT)
    return _waiting(_defeat(sheet, mole.mole, "belly", FRONT), mole.mole, SITTING)


def _furrow():
    sheet = Sheet("mole_furrow", (90, 66), (45, 42), trim=True)
    for i in range(3):
        sheet.clip(f"rest_{i}", [lambda i=i, t=t / 7: mole.furrow(30 + i, t) for t in range(5)], 16, loop=False)
    return sheet


def items():
    return [
        *(_crab(skin) for skin in SHELLS),
        _cerberus("cerberus_shell", armor=True, rest=GUARDING),
        _cerberus("cerberus_core", ember=True, falls=WALK),
        _sentinel("sentinel_shell", looks="stone", collar="carved", rest=STATUE),
        _sentinel("sentinel_frost", looks="ice", collar="carved"),
        _sentinel("sentinel_core", looks="rottweiler", falls=WALK),
        _panther("panther", 0.0, rest=ASLEEP),
        _panther("panther_ruffled", 0.25),
        _panther("panther_sleek", 1.0, falls=WALK),
        _scarecrow("scarecrow_shell", True, rest=HANGING),
        _scarecrow("scarecrow_core", False, falls=WALK),
        _gargoyle(),
        _mole(),
        _furrow(),
        _sheet("mole_mound", mole.mound, {"mound": (8, 3), "warn": (8, 2)}, 68.0),
        _king("iron_king_armor", True),
        _king("iron_king_bare", False),
    ]
