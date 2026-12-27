"""O guardião de gelo, o primeiro chefe: um eremita de casca espinhuda, olhos em
hastes e duas pinças desiguais, sempre levantadas, a grande de esmagar e a menor de
cortar. O que muda entre as fases é só a cor da casca e das pinças: gelo, gelo grosso
ou a carne nua. De lado, as pinças vão para a frente do corpo: ao lado dele, a de perto
some em cima da casca, que tem a mesma cor."""

import math

import numpy as np

from ..palette import INK
from ..sdf import PITCH, Material, rotation, scattered
from . import elder
from .common import figure, flap, joint, squash

TAU = math.tau
SCALE = 1.16
# A pinçada em quem fica colado nele, em pixels de arte: o meio da volta, que é o da base do
# corpo, a partir do pé dele, até onde a ponta da pinça vai para os lados e para baixo, e os
# ângulos da varrida, a partir de para onde ele olha.
SNAP_MIDDLE, SNAP_REACH, SNAP_SWEEP = -18.0, (108.0, 86.0), (12.0, 66.0)
BODY = Material("red", shift=-0.30)
LIMB = Material("red", shift=-0.22)
MOUTH = Material("red", shift=-0.16, contrast=0.3)
EYE = Material("coat", shift=-0.34, gloss=0.0, contrast=0.3)
TOOTH = Material("bone", shift=0.3)
# O vão entre os dois dedos da pinça, sempre escuro, para ela ser pinça mesmo fechada.
SLIT = Material("nose", shift=-0.5, contrast=0.1)
# Meio da casca, de onde os espinhos saem, e onde ficam as duas partes dela.
CENTER = np.array([0.0, 14.0, -3.0])
LOW, HIGH = 16.0, 24.0


def _sides(count=30, seed=4):
    """Para onde olha o meio de cada placa da casca, e quanto ela é mais clara ou escura."""
    rng = np.random.default_rng(seed)
    return scattered(count, 0.12, rng).astype(np.float32), rng.uniform(-0.07, 0.07, count)


PLATES, PLATE_TONES = _sides()


def _plated(ramp, shift, gloss, height, contrast=1.0, sheen=None):
    """Casca de placas: cada uma de um tom, com a quina clara e o vão escuro. height é
    a altura da peça, para as placas seguirem de uma peça para a outra."""

    def paint(local, _model, _part):
        spot = local + np.array([0.0, height - CENTER[1], 1.0], np.float32)
        spot /= np.maximum(np.linalg.norm(spot, axis=1, keepdims=True), 1e-6)
        near = spot @ PLATES.T
        order = np.argpartition(-near, 1, axis=1)[:, :2]
        two = np.take_along_axis(near, order, axis=1)
        gap = np.abs(two[:, 0] - two[:, 1])
        plate = np.take_along_axis(order, two.argmax(axis=1)[:, None], axis=1)[:, 0]
        return {}, (PLATE_TONES[plate] + np.where(gap < 0.030, -0.26, np.where(gap < 0.075, 0.08, 0.0))).astype(np.float32)

    return Material(ramp, shift=shift, gloss=gloss, paint=paint, contrast=contrast, sheen=sheen)


def _skin(ramp, shift, gloss, darker, contrast=1.0, sheen=None):
    """As cores de uma fase: a parte de baixo e a de cima da casca, os espinhos, as
    pinças, um tom mais escuras para não se confundirem com ela, e a ponta dos dedos,
    mais escura ainda."""
    plates = [_plated(ramp, shift, gloss, height, contrast, sheen) for height in (LOW, HIGH)]
    return *plates, *(Material(ramp, shift=tone, gloss=gloss, contrast=contrast, sheen=sheen) for tone in (shift, darker, darker - 0.16))


SHELLS = {
    "shell": _skin("ice", -0.05, 0.6, -0.14, 1.1),
    "thick": _skin(**elder.SHELL),
    "core": _skin("red", -0.08, 0.8, -0.14),
}
# O brilho do olho aberto e o risco da pálpebra fechada, de sono e de esforço.
LOOKS = {
    "angry": ["ww", "ww"],
    "asleep": ["k......k", "kkk..kkk", ".kkkkkk."],
    "braced": ["kkk.....", "..kkkk..", ".....kkk", "..kkkk..", "kkk....."],
}
# Espinhos: volta em torno da casca, a que altura dela saem, comprimento e grossura.
SPIKES = (
    (0.0, 90.0, 24.0, 7.4),
    *((a, 52.0, 15.0, 5.6) for a in (58.0, 122.0, 238.0, 302.0)),
    *((a, 16.0, 12.0, 4.8) for a in (74.0, 128.0, 232.0, 286.0)),
)


def _aim(way, opening):
    """Giro que aponta z para way e deixa y para o lado em que a pinça abre."""
    z = np.array(way, float) / np.linalg.norm(way)
    x = np.cross(opening, z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def _finger(m, points, radii, shell, tip, teeth, spots):
    """Dedo curvo da pinça, de ponta escura, com dentes na borda de dentro. teeth diz
    para que lado eles saem, e spots, a que altura do dedo."""
    for a, b, ra, rb, hue in zip(points, points[1:], radii, radii[1:], (shell, shell, tip)):
        m.limb(a, b, ra, rb, hue, blend=1.5)
    for k in spots:
        at = np.array(points[0]) * (1 - k) + np.array(points[-1]) * k + np.array([0, points[1][1] * math.sin(k * math.pi) * 0.7, 0])
        r = np.interp(k, (0, 1), (radii[0], radii[-1]))
        base = at + np.array([0, teeth * r * 0.6, 0])
        m.limb(base, base + np.array([0, teeth * 3.4, 0.6]), 1.9, 0.4, TOOTH)


def _pincer(m, at, turn, gape, shell, tip, size):
    """Pinça: a palma inchada, com espinhos por cima, o dedo fixo, mais comprido, e o que
    abre. Os dentes de um caem no vão entre os do outro."""
    with m.push(at, turn, size):
        m.ball((0, 0, 1.0), (7.6, 9.0, 11.4), shell)
        m.ball((0, 1.2, 6.0), (6.6, 7.4, 7.6), shell, blend=2)
        for z, y, r in ((-5.0, 7.0, 6.0), (1.2, 8.8, 7.0), (7.0, 8.0, 5.4)):
            m.limb((0, y - 2.0, z), (0, y + r * 0.62, z - 1.6), 2.9, 0.5, shell)
        # Fechada, os dedos se endireitam, e sobra entre eles uma fenda comprida.
        shut = max(0.0, 1.0 - gape / 24.0)
        bow = 1.0 - shut
        _finger(m, [(0, -4.6, 7.0), (0, -5.2 - 2.6 * bow, 15.4), (0, -3.6 - 2.6 * bow, 23.4), (0, 1.0, 30.0)], (5.4, 4.7, 3.5, 0.7), shell, tip, 1, (0.34, 0.56, 0.76))
        with m.push((0, 4.4, 8.6), (-gape, 0, 0)):
            _finger(m, [(0, 0, 0), (0, 1.2 + 2.4 * bow, 7.4), (0, 0.4 + 2.4 * bow, 13.0), (0, -2.0, 17.6)], (5.2, 4.6, 3.3, 0.7), shell, tip, -1, (0.46, 0.70))
        m.box((0, 0.2, 9.0 + 8.0 * shut), (2.4, 2.0 + 1.0 * bow, 1.0 + 9.0 * shut), SLIT)


def _legs(m, clip, turn, drop, press, shell, fan=0.0):
    """Três pares de pernas em arco, de joelho alto e ponta fina. Caído, elas abrem.
    Recolhido, elas se dobram debaixo da casca. Na pancada, os joelhos abrem com o peso, e
    as pontas ficam no lugar. Com fan, elas abrem em leque e erguem mais as pontas, para
    aparecerem por baixo das pinças."""
    moving, flat, tuck = clip in ("walk", "charge"), 1.0 if clip == "fallen" else 0.0, 1.0 if clip == "rest" else 0.0
    for side in (-1, 1):
        for i, (z, out) in enumerate(((7.0, 49.0), (-5.0, 52.0), (-17.0, 46.0))):
            step = turn * (2 if clip == "charge" else 1) + i * 2.1 + (math.pi if side > 0 else 0)
            dz, up = (math.sin(step) * 7.0, max(0.0, math.cos(step)) * (7.0 + fan * 4.0)) if moving else (0.0, 0.0)
            out += fan * ((1.0, 5.0, 13.0)[i] + math.sin(step) * 3.0)
            hip = np.array([side * 18.0, 14.0 - drop * 0.6, z * 0.8])
            knee = np.array([side * out * (0.74 + flat * 0.10 - tuck * 0.10 + press * 0.11), 31.0 - drop - press * 2.0 - flat * 6.0 - tuck * 3.0 + up * 0.8, z * (1.35 + press * 0.15) + dz * 0.6])
            foot = np.array([side * out * (1.0 + flat * 0.22 - tuck * 0.34), 0.8 + up, z * (1.7 - tuck * 0.3) + dz])
            m.limb(hip, knee, 5.2, 4.4, LIMB)
            m.limb(knee, foot, 4.6, 0.9, LIMB)
            # Placa do joelho, da cor da casca.
            m.limb(knee + np.array([side * -1.4, 0.4, 0]), knee + np.array([side * 2.6, 6.4, 0]), 4.2, 0.6, shell)


def _shell(m, low, high, horn, press):
    """Casca em cúpula, com a borda em dentes e os espinhos curvos para trás. press é
    quanto a pancada a amassa: mais baixa e mais larga, e o contrário no rebote. Devolve o
    meio e os raios da cúpula."""
    wide = press * 1.4
    m.cylinder((0, LOW, -2.0), 28.0 + wide, 9.0, low, top=25.6 + wide, round=6.0)
    dome = np.array([0, HIGH - press * 0.8, -2.0]), np.array([26.4 + wide, 22.6 - press * 1.2, 24.4 + wide])
    m.ball(*dome, high, blend=6)
    for i in range(16):
        a = TAU * (i + 0.5) / 16
        away = np.array([math.sin(a), 0, math.cos(a)])
        rim = np.array([0, 9.6, -2.0]) + away * np.array([27.0 + wide, 0, 25.0 + wide])
        m.limb(rim, rim + away * 5.0 + np.array([0, -4.6, 0]), 4.6, 0.8, horn, blend=1)
    for around, rise, size, r in SPIKES:
        a, e = math.radians(around), math.radians(rise)
        out = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
        base = CENTER + out * np.array([25.0 + wide, 30.0 - press * 1.6, 23.0 + wide])
        middle = base + out * size * 0.5
        m.limb(base, middle, r, r * 0.62, horn, blend=1.5)
        m.limb(middle, middle + out * size * 0.5 + np.array([0, 1.0, -2.0]), r * 0.62, 0.6, horn)
    return dome


def _face(m, mood, wave, rise, aside, blind):
    """Olhos pretos em hastes, na frente da casca, e a boca de lâminas. rise é quanto as
    hastes sobem com o tranco da pancada. blind é o guardião antigo, que só vê de um."""
    # Dormindo, a boca se recolhe, para as lâminas não aparecerem por baixo das pinças.
    jaw = 7.0 if mood == "asleep" else 0.0
    m.ball((0, 9.0, 19.0), (15.0, 7.0, 9.0), BODY)
    for side in (-1, 1):
        eye = np.array({"dizzy": (side * 14.0, 25.0, 28.0), "asleep": (side * 11.0, 33.0, 26.0)}.get(mood, (side * 12.0, 22.0 + rise, 30.0)))
        m.limb((side * 5.6, 9.0, 24.0), eye, 3.4, 3.2, LIMB)
        m.ball(eye, (5.4, 5.6, 5.0), EYE)
        glance = (side * 0.2, 0.1, 1)
        frozen = blind and side > 0
        if frozen:
            elder.crust(m, eye)
        if mood == "dizzy" and not frozen:
            # De lado, as duas espirais se viram para quem vê. Sem a dela, o olho de longe
            # era só uma bola preta em cima da pinça.
            if aside:
                glance = (-0.76, 0.0, 0.65)
            m.stamp(eye + (np.array(glance) if aside else np.array([0, 0, 1.0])) * 4.8, [".wwww.", "w....w", "w.ww.w", "w.w..w", "w..ww.", ".w...."], {"w": "#ffffff"}, glance, depth=9)
        else:
            shut = mood not in ("angry", "dizzy")
            if not frozen:
                m.stamp(eye + np.array([side * 1.4, 0.4 + shut * 2.0 + (mood == "braced") * 2.0, 4.6 + shut * 1.6]), LOOKS[mood], {"w": "#ffffff", "k": INK}, glance, depth=9, flip=side > 0)
            # A pálpebra cai para dentro e deixa o olho bravo. Dormindo ou no choque da
            # pancada, ela o tapa.
            m.ball(eye + np.array([side * -0.8 * (1 - shut), 3.4 - shut * 3.0, -0.9 + shut * 1.1]), (6.3, 4.7 + shut * 1.6, 5.7), LIMB, rot=(0, 0, side * 20 * (1 - shut)))
        # Lâminas da boca, que mastigam o tempo todo.
        chew = (0.5 + 0.5 * wave * side) * 1.6
        m.limb((side * 6.4, 7.6 + jaw, 26.0), (side * (3.2 + chew), 1.6 + jaw, 29.0), 2.9, 1.0, LIMB)
        m.limb((side * (3.4 + chew), 3.4 + jaw, 28.6), (side * (1.6 + chew * 0.6), -1.0 + jaw, 30.0), 1.5, 0.4, TOOTH)
    m.stamp((0, 5.6, 28.0), ["k.k", ".k."], {"k": INK}, depth=9)


def snap_swing(t, yaw):
    """O ângulo da pinça na tela, em graus no sentido do relógio a partir da direita, e se é
    nesse sentido que ela varre."""
    return {0.0: 90.0, 180.0: 270.0}.get(yaw, 0.0) + SNAP_SWEEP[0] + (SNAP_SWEEP[1] - SNAP_SWEEP[0]) * t, True


def _lunge(t, yaw, size):
    """A pinça grande na varrida, com a ponta no alcance dela: onde fica, para onde aponta e
    para que lado abre. Quem manda é a tela: ela se deita no plano dela, vista de yaw."""
    way = math.radians(snap_swing(t, yaw)[0])
    along = np.array([math.cos(way), math.sin(way)])
    palm = (np.array(SNAP_REACH) * along + (0.0, SNAP_MIDDLE)) / SCALE - along * 30.0 * size
    low, high, back = math.sin(PITCH), math.cos(PITCH), rotation(0, yaw, 0).T

    def spot(x, y, near):
        return back @ np.array([x, near * low - y * high, near * high + y * low])

    # De costas, ela passa por trás da casca, e mais alta, para aparecer por cima.
    near = ((34.0 if yaw == 180.0 else 13.0) + palm[1] * high) / low
    return spot(*palm, near), spot(*along, 0.0), spot(along[1], -along[0], 0.0)


def crab(clip, t, skin="shell", aside=False, yaw=0.0):
    """aside é a vista de lado, em que a pinça de perto é a menor, a da esquerda de quem joga.
    yaw é de onde a câmera o vê, para a pinçada."""
    turn = t * TAU
    wave = math.sin(turn)
    low, high, horn, claw, tip = SHELLS[skin]
    old = skin == "thick"
    # O que pende da casca antiga chega um quadro depois do corpo.
    late = turn - TAU / 12
    lag, hop, lean = (math.sin(late) * 2.4, 0.0, math.cos(late) * 1.2), 0.0, 0.0
    m = figure(SCALE)
    drop, tilt, twist, roll, mood, gape, press, rise = 0.0, 0.0, 0.0, 0.0, "angry", 26.0, 0.0, 0.0
    # O tamanho das pinças, a abertura da grande, quando não é a mesma da outra, e o osso do braço.
    sizes, wide, bone = (1.0, 1.24), None, 22.0
    # Cada pinça: onde fica, para onde aponta e para que lado abre.
    hands = [np.array([side * 39.0, 12.0, 25.0]) for side in (-1, 1)]
    ways, opens = [(-side * 0.62, 0.16, 0.76) for side in (-1, 1)], [(-side * 0.3, 1.0, 0) for side in (-1, 1)]
    if clip == "walk":
        # Anda com as pinças levantadas, uma de cada lado da cara. De lado, as duas na
        # frente dela, a de perto mais baixa, abrindo para onde ele anda.
        hands = [np.array([side * 47.0, 33.0 - side * wave * 2.6, 9.0]) for side in (-1, 1)]
        ways, opens = [(-side * 0.16, 1.0, 0.30) for side in (-1, 1)], [(-side, 0.0, 0.9) for side in (-1, 1)]
        gape = 26.0 + wave * 8.0
        if aside:
            hands = [np.array([-34.0, 32.0 + wave * 2.6, 52.0]), np.array([34.0, 44.0 - wave * 2.6, 45.0])]
            ways, opens = [(0.0, 0.90, 0.36), (0.0, 0.94, 0.26)], [(0.2, -0.36, 0.9), (0.2, -0.26, 0.9)]
    elif clip == "slam_windup":
        hands = [np.array([side * 39.0, 60.0 + wave, 8.0]) for side in (-1, 1)]
        ways, opens = [(-side * 0.30, 1.0, 0.16) for side in (-1, 1)], [(-side, 0, 0.7) for side in (-1, 1)]
        # O ombro que sobe empurra o arpão para o meio, e ele não passa por dentro da pinça.
        gape, tilt, lean = 46.0, -9.0, 27.0
        if aside:
            hands = [np.array([-32.0, 62.0 + wave, 36.0]), np.array([32.0, 66.0 + wave, 30.0])]
            ways, opens = [(0.0, 0.94, 0.20), (0.0, 0.96, 0.10)], [(0.2, -0.2, 0.9), (0.2, -0.1, 0.9)]
    elif clip == "slam":
        # No choque, a casca amassa, os joelhos abrem, os olhos se apertam e as pinças
        # entram no chão. No rebote, tudo sobe, e as pinças se soltam e se abrem um pouco.
        # Os olhos, na ponta das hastes, chegam depois do corpo.
        press = squash(t)
        dig, loose = min(1.0, max(0.0, press * 1.5)), max(0.0, -press)
        rise = flap(t) * 3.0 + dig * 5.0
        lag, hop = (flap(t) * 2.6, 0.0, flap(t) * 1.6), flap(t) * 4.0
        hands = [np.array([side * 33.0, 7.0 - dig * 1.4 + loose * 4.0, 36.0 + dig * 5.0]) for side in (-1, 1)]
        ways = [(-side * 0.72, -0.14 - dig * 0.22 + loose * 0.14, 0.66) for side in (-1, 1)]
        opens = [(-side * (0.3 + dig * 0.4), 1.0 - dig * 0.3, dig * 0.2) for side in (-1, 1)]
        gape, drop, tilt = 6.0 + dig * 14.0 + loose * 14.0, 6.0 + press * 2.6, 10.0 + press * 1.5
        if press > 0.3:
            # O que está debaixo do chão não aparece.
            mood, m.hole = "braced", 0.0
    elif clip == "charge_windup":
        hands = [np.array([side * 53.0, 20.0, 6.0]) for side in (-1, 1)]
        ways, opens = [(side * 0.80, 0.55, 0.45) for side in (-1, 1)], [(-side * 0.4, 0.8, 0.5) for side in (-1, 1)]
        gape, drop, tilt = 52.0, 7.0 + wave, -8.0
        if aside:
            hands = [np.array([-42.0, 18.0, 40.0]), np.array([42.0, 32.0, 36.0])]
            ways, opens = [(0.0, 0.40, 0.90), (0.0, 0.56, 0.80)], [(0.2, 0.9, -0.4), (0.2, 0.8, -0.56)]
    elif clip == "charge":
        hands = [np.array([side * 31.0, 14.0, 36.0]) for side in (-1, 1)]
        ways, gape, tilt = [(-side * 0.35, 0.05, 0.95) for side in (-1, 1)], 34.0 + wave * 12.0, 11.0
    elif clip == "recover":
        hands = [np.array([side * 43.0, 6.0, 20.0]) for side in (-1, 1)]
        ways, gape, drop, mood = [(-side * 0.70, -0.06, 0.7) for side in (-1, 1)], 8.0, 7.0 + wave * 0.8, "dizzy"
    elif clip == "snap_windup":
        # A pinça grande arma o golpe: ela incha, escancara e vai para trás, com o corpo
        # pendido para o lado dela, e a menor se fecha embaixo, na frente da boca.
        shake = math.sin(t * TAU * 4.5) * 1.1
        hands[1], ways[1], opens[1] = np.array([61.0 + shake + t * 2.0, 45.0 + t * 3.0, -4.0 - t * 4.0]), (0.40 + t * 0.10, 0.84, 0.26), (-0.86, 0.36, 0.36)
        sizes, wide, gape, tilt, twist, roll, bone = (1.0, 1.66), 60.0 + t * 8.0, 4.0, -4.0, 14.0, -8.0, 25.0
        if aside:
            hands = [np.array([-26.0, 10.0, 36.0]), np.array([22.0, 58.0 + shake + t * 2.0, -10.0 - t * 5.0])]
            ways, opens = [(0.30, 0.0, 0.90), (0.0, 0.94, -0.30)], [(0.1, 1.0, 0.1), (0.2, 0.30, 0.92)]
            tilt, twist, roll = -12.0, 0.0, 0.0
    elif clip == "snap":
        # Ela varre a frente dele, fechada e esticada, e o corpo inteiro vai junto.
        sizes, wide, gape, tilt, twist, roll, bone = (1.0, 1.5), 5.0, 6.0, 8.0, -12.0 - t * 10.0, 6.0, 28.0
        hands[1], ways[1], opens[1] = _lunge(t, yaw, sizes[1])
        if aside:
            hands[0], ways[0], opens[0] = np.array([-30.0, 10.0, 4.0]), (0.0, 0.0, 1.0), (0.1, 1.0, 0.1)
            tilt, twist, roll = 10.0, 0.0, 0.0
    elif clip == "rest":
        # Recolhido na casca, de olhos fechados, com as pinças cruzadas na frente, a menor
        # por cima da maior, como as patas de um cachorro que dorme.
        hands = [np.array([-25.0, 10.0, 51.0]), np.array([25.0, 6.0, 39.0])]
        ways, opens = [(0.90, -0.22, 0.20), (-0.94, 0.06, 0.10)], [(0.25, 0.8, -0.4), (0.0, 0.7, -0.7)]
        gape, drop, mood = 7.0, 11.0 + wave * 1.4, "asleep"
    elif clip == "reel":
        # O golpe que o derrota: ele empina e abre as pinças para os lados.
        hands = [np.array([side * 52.0, 42.0, 8.0]) for side in (-1, 1)]
        ways, opens = [(side * 0.75, 0.7, 0.1) for side in (-1, 1)], [(-side * 0.7, 0.7, 0.1) for side in (-1, 1)]
        gape, drop, tilt, mood = 58.0, -4.0, -22.0, "dizzy"
        if aside:
            # Vista de quina, a pinça erguida parecia um lápis.
            hands = [np.array([-40.0, 26.0, 36.0]), np.array([40.0, 48.0, 26.0])]
            ways, opens = [(-0.2, 0.66, 0.72), (0.2, 0.92, 0.20)], [(0.3, -0.5, 0.8), (0.4, -0.2, 0.86)]
    elif clip == "fallen":
        # De barriga no chão, com as pernas e as pinças largadas.
        hands = [np.array([side * 47.0, 5.0, 25.0]) for side in (-1, 1)]
        ways, gape, drop, tilt, mood = [(side * 0.30, -0.10, 0.95) for side in (-1, 1)], 44.0, 13.0, 7.0, "dizzy"
    bob = abs(math.cos(turn)) * 2.0 if clip in ("walk", "charge") else 0.0
    # De frente e de costas, as pinças levantadas tapavam as pernas de quem anda.
    _legs(m, clip, turn, drop, press, horn, 1.0 if clip == "walk" and not aside else 0.0)
    with m.push((0, 14.0 - drop + bob, 0), (tilt, twist, wave * 1.5 if clip == "walk" else roll)):
        with m.push((0, -14.0, 0)):
            m.ball((0, 14.0, 2.0), (25.0, 9.4, 21.0), BODY)
            dome = _shell(m, low, high, horn, press)
            _face(m, mood, wave, rise, aside, old)
            if old:
                elder.dress(m, dome, lag, hop, lean)
    for side, hand, way, opening, size in zip((-1, 1), hands, ways, opens, sizes):
        spread = wide if wide is not None and side > 0 else gape
        hand = hand - np.array([0, drop * 0.2, 0])
        shoulder = rotation(0, twist, 0) @ np.array([side * 20.0, 13.0 - drop + bob, 14.0])
        back = np.array(way, float) / np.linalg.norm(way) * 9.0 * size
        elbow, wrist = joint(shoulder, hand - back, bone, bone, (side, 0.35, -0.5))
        m.limb(shoulder, elbow, 6.0, 5.2, LIMB)
        m.limb(elbow, wrist, 5.6, 5.0, LIMB)
        m.ball(elbow, (6.2, 5.8, 6.2), claw)
        _pincer(m, tuple(wrist + back), _aim(way, opening), spread, claw, tip, size)
        if old:
            elder.old_claw(m, wrist + back, _aim(way, opening), size, lag, hop, spread)
    if old and clip == "slam":
        elder.shaken(m, t)
    m.pop()
    return m
