"""Folhas dos nove chefes."""

from functools import partial

from ..models import bosses as b
from ..models.crab import SHELLS, crab
from ..models.hound import hound
from ..models.panther import panther
from ..sheet import SIDES, Sheet

# Sequência: quadros, ticks de cada um.
ACTS = {"walk": (12, 3), "slam_windup": (4, 4), "slam": (6, 4), "charge_windup": (4, 4), "charge": (8, 2), "recover": (8, 4)}
# A pantera anda bem mais depressa que os outros, e por isso trota.
PANTHER = dict({k: v for k, v in ACTS.items() if not k.startswith("slam")}, walk=(12, 2))
MOLE = {"idle": (4, 10), "dig": (8, 2)}
MOLE_ONCE = {"burst": (7, 3), "sink": (10, 3)}
MOLE_FRONT = {"dizzy": (8, 4), "cling": (2, 6)}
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
SITTING = ("rest", 6, 10, "cling")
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


def _sentinel(name, **looks):
    return _hound(name, acts=SENTINEL_ACTS, windup="paw", **looks)


def _panther(name, calm, **options):
    """Uma folha para cada pelo dela, com as mesmas sequências nos mesmos ticks: o frisbee se
    prende e se solta no meio de qualquer ação, e enemies/panther.gd só troca a folha."""
    return _sheet(name, partial(panther, calm=calm), PANTHER, front=24.0, entries=PANTHER_ENTRIES, **options, **ROOM)


def _mole():
    """A entrada e a saída do chão tocam uma vez só. Tonta e na parede, ela
    fica sempre de frente."""
    sheet = _sheet("drill_mole", b.mole, MOLE, 68.0)
    for clips, options in ((MOLE_ONCE, {"loop": False}), (MOLE_FRONT, {"sides": FRONT})):
        for clip, (count, ticks) in clips.items():
            sheet.turn(clip, lambda t, _yaw, clip=clip: b.mole(clip, t), count, ticks, **options)
    return _waiting(_defeat(sheet.enter("dizzy", "cling", (0.5,), sides=FRONT), b.mole, "dizzy", FRONT), b.mole, SITTING)


def _furrow():
    sheet = Sheet("mole_furrow", (90, 66), (45, 42), trim=True)
    for i in range(3):
        sheet.clip(f"rest_{i}", [lambda i=i, t=t / 7: b.furrow(30 + i, t) for t in range(5)], 16, loop=False)
    return sheet


def items():
    return [
        *(_boss(f"crab_{skin}", lambda clip, t, aside=False, skin=skin: crab(clip, t, skin, aside), aside=True, **({"falls": WALK, "falls_aside": True} if skin == "core" else {"rest": TUCKED})) for skin in SHELLS),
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
        # De lado ele é visto como de frente, e o jogo vira a broca para onde ele corre.
        _sheet("mole_mound", b.mound, {"mound": (8, 3), "warn": (8, 2)}, side=0.0, sides=("down", "side")),
        _king("iron_king_armor", True),
        _king("iron_king_bare", False),
    ]
