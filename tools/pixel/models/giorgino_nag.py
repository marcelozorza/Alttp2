"""A reclamação de quem espera: o Giorgino encara quem joga de cara fechada, bate a pata no chão
e late duas vezes (pedido de Marcelo em 2026-12-26: "olha para a tela e late para o jogador, como
quem reclama, tipo o Sonic"). Cada quadro dura 3 ticks, e player/player_art.gd toca a pata e o
latido nos quadros de TAPS e BARKS."""

from .. import fx
from .common import moment
from .giorgino import FUR, OPEN, PAW, REST, SHUT, _figure, _stand, arm, bent_leg, body, head, sword

FRAMES = 62
# Os quadros em que a pata toca o chão e aqueles em que cada latido começa.
TAPS = (5, 10, 15, 20, 53, 58)
BARKS = (24, 34)
# Do primeiro ao último em que ele, ofendido, vira a cara.
HUFF = (44, 51)
# A testa franzida: a pálpebra desce para o meio.
CROSS = [["l....", "bll..", "bwll.", "bkkbl", "biIib", ".bbb."], ["....l", "..llb", ".llwb", "lbkkb", "biIib", ".bbb."]]
# Um latido, quadro a quadro: a boca, que abre de uma vez no sexto tick, o focinho franzido,
# quanto ele se atira para a frente, quanto salta e quanto as orelhas deitam.
GAPE = (0.0, 0.0, 0.8, 1.0, 1.0, 0.75, 0.45, 0.0, 0.0, 0.0)
SNARL = (0.6, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9, 0.9, 0.7, 0.4)
LUNGE = (-0.3, -0.7, 0.7, 1.0, 0.9, 0.6, 0.35, 0.2, 0.1, 0.0)
HOP = (0.0, 0.0, 1.6, 2.6, 1.2, 0.0, 0.0, 0.0, 0.0, 0.0)
SWEPT = (0.1, 0.3, 0.9, 1.0, 0.8, 0.5, 0.3, 0.2, 0.1, 0.0)
# No segundo, a pata livre se ergue e ameaça: quanto ela já subiu e o tranco dela.
RAISED = (0.45, 0.9, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.8, 0.35)
SHOOK = (0.0, 2.0, -2.0, 1.6, -1.6, 1.4, -1.2, 0.8, 0.0, 0.0)
# As patas na cintura, com a lâmina baixa, e a que se ergue.
AKIMBO = {"right": (-9.6, 3.6, 2.0), "left": (8.4, 4.4, 2.2), "blade": (-0.70, -0.46, 0.54), "pole": (1.0, -0.2, -0.4)}
FIST = (13.6, 20.6, 6.0)
# Os riscos do latido, de um lado do rosto: perto da boca e, em seguida, mais longe.
SHOUT = (
    """
.kk.....
kwwkk...
kwwwwkk.
.kkwwwwk
...kkkk.
........
kkkkkkk.
wwwwwwwk
wwwwwwwk
kkkkkkk.
........
...kkkk.
.kkwwwwk
kwwwwkk.
kwwkk...
.kk.....
""",
    """
.kk.......
kwwkk.....
kwwwwkk...
.kkwwwwk..
...kkkk...
..........
..........
kkkkkkk...
wwwwwwwk..
wwwwwwwk..
kkkkkkk...
..........
..........
...kkkk...
.kkwwwwk..
kwwwwkk...
kwwkk.....
.kk.......
""",
)
# Quanto há entre os riscos de um lado e os do outro, e entre os da pata que bate.
APART = 44
TAP = "ww.\n..w"


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _marks(art, apart):
    """O desenho de um lado e o espelho dele do outro. Devolve como pintar e a medida."""
    rows = [row + "." * apart + row[::-1] for row in art.split()]
    size = len(rows[0]), len(rows)
    return lambda *_: fx.dots(fx.blank(*size), rows, {"w": "#ffffff", "k": "#120d18"}, 0, 0), size


def nag(t, _yaw=0.0):
    frame = round(t * (FRAMES - 1))
    settled = min(1.0, frame / 2, (FRAMES - 1 - frame) / 2)
    toe = max({3: 0.55, 2: 1.0, 1: 0.8}.get(tap - frame, 0.0) for tap in TAPS)
    hit = any(frame - tap in (0, 1) for tap in TAPS)
    step, second = next(((frame - start, i) for i, start in enumerate(BARKS) if 0 <= frame - start < len(GAPE)), (-1, 0))
    gape, snarl, lunge, hop, swept = (row[step] if step >= 0 else 0.0 for row in (GAPE, SNARL, LUNGE, HOP, SWEPT))
    raised, shook = (RAISED[step], SHOOK[step]) if step >= 0 and second else (0.0, 0.0)
    huff = moment((frame - HUFF[0]) / (HUFF[1] - HUFF[0]), 0.4, 1.0, 1.0, 1.0, 0.9, 0.3) if HUFF[0] <= frame <= HUFF[1] else 0.0
    out = max(0.0, lunge)
    m = _figure()
    m.push((0, hop, 0))
    bent_leg(m, -1, (-5.0, 2.6, -0.6), 14.5, out=0.3)
    _tapping(m, toe, settled)
    bob = lunge * 0.8 + huff * 0.8 + toe * 0.5 - hit * 0.7
    body(m, lean=lunge * 7.0, twist=raised * 6.0, bob=bob, squash=1.0 + lunge * 0.05, tail=0.4 * toe - 0.5 * settled)
    hands = {part: _mix(REST[part], AKIMBO[part], settled) for part in AKIMBO}
    hand = arm(m, -1, _mix(hands["right"], (-13.0, 4.6, -3.4), out), hands["pole"])
    sword(m, hand, _mix(hands["blade"], (-0.86, -0.34, 0.10), out))
    left = _mix(hands["left"], (12.4, 5.4, -3.4), out * (1.0 - raised))
    arm(m, 1, _mix(left, (FIST[0] + shook * 0.5, FIST[1] + shook, FIST[2]), raised), hands["pole"])
    nod = -9.0 * settled + toe * -3.0 + hit * 4.0 - lunge * 13.0 - huff * 8.0
    m.push((0, 27.2 + bob, 1.4 + lunge * 2.0), (nod, huff * 34.0, 0))
    eyes = SHUT if huff > 0.5 or (gape == 1.0 and not second) else CROSS if settled > 0.4 else OPEN
    head(m, (0, 0, 0), eyes=eyes, gape=gape, snarl=max(snarl, 0.35 * settled), swept=swept, ear_lift=0.3 * toe, flop=0.3 * hit - lunge * 0.6)
    if gape >= 0.8:
        draw, size = _marks(SHOUT[step > 2], APART)
        m.air((0, -17.0, 16.0), draw, size, 0.0)
    m.pop()
    m.pop()
    if hit:
        draw, size = _marks(TAP, 9)
        m.air((6.7, 0.0, 11.0), draw, size, 0.0)
    m.pop()
    return m


def _tapping(m, toe, settled):
    """A perna que bate: o calcanhar fica no chão, e a ponta da pata sobe e desce."""
    foot = (4.3 + 2.4 * settled, 2.6, 2.4 * settled)
    m.limb((4.3, 14.5, 0), (5.4 + settled, 9.0 + toe * 0.8, 3.6 + toe), 4.4, 3.5, FUR, blend=2.5)
    m.limb((5.4 + settled, 9.0 + toe * 0.8, 3.6 + toe), foot, 3.4, 3.1, FUR, blend=2)
    with m.push((foot[0], 1.4, foot[2] - 1.0), (-52.0 * toe, 12.0 * settled, 0)):
        m.ball((0, 1.0, 3.0), (3.6, 2.5, 4.8), FUR, blend=1.5)
        m.ball((0, 0.6, 6.8), (3.1, 2.0, 1.9), PAW)


def face(t, yaw):
    """De qualquer lado ele se vira para a câmera, a cabeça antes do corpo, e pisca no caminho.
    De frente, só se apruma, de orelha em pé. Na volta, passa ao contrário."""
    k = moment(t, 0.16, 0.42, 0.68, 0.9)
    ahead = min(1.0, k * 1.35) - k
    perk = moment(t, 0.2, 0.8, 0.9, 0.5)
    turn = (-9.0 * k, -yaw * ahead, 0)
    return _stand(perk * 0.8, twist=-yaw * ahead * 0.3, tail=0.6 * perk, turn=turn, eyes=SHUT if 0.2 < t < 0.5 else OPEN, ear_lift=perk * 0.5, spun=-yaw * k)
