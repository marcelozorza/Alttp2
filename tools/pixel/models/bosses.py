"""O espantalho e o Rei de Ferro. Grandes, com pose de ameaça.
O que muda entre as fases de um chefe é o material, como a armadura e o fogo, nunca a
silhueta dos golpes, para o jogador ler o ataque do mesmo jeito em todas."""

import math
from functools import partial
from typing import NamedTuple

import numpy as np

from .. import fx, palette
from ..palette import INK
from ..sdf import LIGHT, PITCH, Material, rotation
from ..snap import Snap, sweep, tremble, whirl
from ..tween import posed
from .common import eyes, figure, flap, fur, gait, inside, joint, reached, seen_at, squash

TAU = math.tau
STEEL = Material("steel", gloss=0.8, shift=0.02)
WOOD = Material("wood", shift=-0.05)
RED = Material("red", shift=-0.04)


# ------------------------------------------------------------------ espantalho


def _patches(local, _model, part):
    """Pano remendado: retalhos escuros e a trama gasta."""
    x, y, z = local.T
    a = np.arctan2(x, z)
    patch = np.sin(a * 2.3 + part * 1.7) * np.sin(y * 0.34 + part) > 0.60
    weave = np.sin(a * 11 + y * 0.4) * 0.05
    return {"brown": patch}, np.where(patch, 0.06, weave).astype(np.float32)


CLOTH = Material("red", shift=-0.12, paint=_patches)
CLOTH_DARK = Material("red", shift=-0.24)
STRAW = Material("leaf_dry", shift=-0.02)
BURLAP = fur("tan", -0.10, 0.07)
FACE = fur("tan", -0.06, 0.05)
# O rosto na sombra da aba.
SHADED = Material("brown", shift=-0.42, contrast=0.3)
HAT = fur("wood", -0.02, 0.05)


# O pulo do espantalho na estaca, quadro a quadro: a altura, que abaixo de zero é quanto ele se
# agacha, quanto se inclina para a frente e quanto tomba de lado.
HOP = (0.0, 7.0, 13.0, 13.5, 7.0, -5.0)
HOP_LEAN = (0.0, 9.0, 8.0, 5.0, 2.0, 3.0)
HOP_ROLL = (0.0, 3.0, 6.0, 7.0, 4.0, 0.0)
# Onde a estaca se divide, da ponta para o alto.
BEND = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
# Onde as mãos batem na pancada, no chão da frente dele.
PALMS = np.array([22.27, 36.46, 54.39])


def _blaze(m, at, size, t, seed=1.0, lean=0.0):
    """A chama das tochas, com a largura e a altura de size."""
    m.air(at, partial(fx.flame, seed=seed, sparks=1, lean=lean), size, t)


def _shed_straw(width, height, t, seed, count=15):
    """A palha que o pouso solta: fios que saltam em leque da ponta da estaca, giram e caem."""
    image = fx.blank(width, height)
    tones = palette.ramp("leaf_dry")
    for luck, high, spin in np.random.default_rng(seed + 7).uniform(0, 1, (count, 3)):
        age = t + 0.12
        x = width / 2 + (luck * 2 - 1) * age * width * 0.5
        y = height - 2.0 - (0.4 + 0.6 * high) * height * 3.4 * age * max(0.0, 1.0 - age)
        turn = (spin + t * (0.6 + spin)) * TAU
        for k in range(-3, 4):
            px, py = int(round(x + math.cos(turn) * k)), int(round(y + math.sin(turn) * k * 0.6))
            if 0 <= px < width and 0 <= py < height:
                image[py, px] = (*tones[2 + (k > -2) + (k > 1)], 255)
    return image


# O giro em quem fica colado nele (ver snap.py), com um braço para cada lado.
WHIRL = Snap(-15.0, (99.0, 82.0), whirl)


def scarecrow(clip, t, lit=True, aside=False, yaw=0.0):
    """Espantalho num poste, de chapéu torto. Aceso, tem brasa no chapéu e nas
    mãos. Apagado, solta fumaça. aside diz se ele é visto de lado: a chama é desenhada em
    duas dimensões, e o vento da investida só a deita nessa vista. yaw é de onde a câmera o vê
    no giro."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.08)
    lean, roll, hop, head_roll, slump, sink, fire = 0.0, 0.0, 0.0, 5.0, 0.0, 0.0, 1.0
    # Na pancada: quanto o corpo amassa, no choque e no rebote, e quanto voa o que é solto.
    press, dig, hang = 0.0, 0.0, 0.0
    # Na investida: o vento, que leva para trás o que é solto.
    wind = 0.0
    # No aviso dela: a estaca vergada, com a ponta no lugar, e a aba do chapéu na cara.
    bent, hood = False, 0.0
    # No giro: quanto o tronco se torce em volta do poste, em graus. A cara não vai com ele.
    spin = 0.0
    left, right = (-36.0, 50.0, 10.0), (36.0, 50.0, 10.0)
    if clip == "walk":
        # Dois pulos por volta, cada um tombado para um lado. O chapéu, os braços e os trapos
        # chegam um quadro depois do corpo. O primeiro quadro é a pose de quem está parado, da
        # qual as outras partem.
        step = round(t * 12)
        k, leaning = step % 6, 1.0 if step < 6 else -1.0
        hop, late = max(0.0, HOP[k]), HOP[k] - HOP[k - 1] if k else 0.0
        press = max(0.0, -HOP[k]) / 5.0
        dig, hang, slump = press + max(0.0, late) / 18.0, max(0.0, -late) / 14.0, press * 4.0
        lean, roll, head_roll = HOP_LEAN[k], leaning * HOP_ROLL[k], 5.0 - leaning * HOP_ROLL[k - 1]
        left, right = (-36.0 - press * 3.0, 50.0 - late * 0.9, 10.0), (36.0 + press * 3.0, 50.0 - late * 0.9, 10.0)
    elif clip == "slam_windup":
        left, right, lean = (-31.0, 150.0 + wave * 2, 2.0), (31.0, 150.0 + wave * 2, 2.0), -8.0
        head_roll = 0.0
    elif clip == "slam":
        # Palha e pano: no choque o corpo escorrega pelo poste, a cabeça bate no peito e o
        # chapéu afunda até os olhos. No rebote a cabeça volta, o chapéu pula, e os trapos,
        # a palha dos punhos e as chamas sobem. As mãos ficam onde bateram.
        press, hang = squash(t), flap(t)
        dig = max(0.0, press)
        lean, slump, head_roll = 26.0 + press * 4.0, 4.0 + press * 6.0, 5.0 - hang * 13.0
        left, right = (inside(PALMS * (side, 1.0, 1.0), (0, 0, 0), (lean, 0, 0)) for side in (-1, 1))
        fire = np.array([1.0 + dig * 0.25 - hang * 0.10, 1.0 - dig * 0.35 + hang * 0.45])
    elif clip == "charge_windup":
        # O corpo vai para trás e verga a estaca, os braços pendem para trás, e embaixo da aba
        # só os olhos aparecem. Na pancada ele sobe, e aqui recua, preso, pronto para soltar.
        # O corpo dá um tranco no primeiro quadro, a cada risada que escapa.
        jolt = math.cos(turn)
        bent, hood, lean, slump = True, 1.0, -33.0 - jolt * 2.6, 4.0 - jolt * 1.4
        left, right, head_roll = (-34.0, 66.0 + jolt * 2.4, -38.0), (34.0, 66.0 + jolt * 2.4, -38.0), 3.0 - jolt * 2.0
    elif clip == "charge":
        # Dois saltos por volta, e a vara bate no chão nas duas batidas do som. O corpo afunda
        # nela a cada uma, e os trapos chegam depois.
        fall = math.cos(turn * 2)
        left, right = (-30.0, 98.0 - fall * 2, 46.0), (30.0, 98.0 - fall * 2, 46.0)
        lean, roll, hop, head_roll = 30.0 + fall * 2, wave * 6.0, abs(wave) * 8.0, -4.0
        slump, hang, wind = 1.5 + fall * 1.5, 0.22 + math.sin(turn * 2 - 1.0) * 0.16, 1.0
    elif clip == "recover":
        left, right, lean, slump, head_roll = (-25.0, 42.0 + wave, 20.0), (25.0, 42.0 + wave, 20.0), 14.0, 8.0, 22.0
    elif clip == "rest":
        # Um espantalho como outro qualquer: pendurado no poste, de cabeça caída, com os
        # olhos vazios e só uma brasa no chapéu e nas mãos.
        left, right, lean = (-25.0, 36.0, 6.0), (25.0, 36.0, 6.0), 7.0 + wave * 0.6
        slump, head_roll, fire = 8.0 + wave * 0.5, 27.0, 0.36 + wave * 0.05
    elif clip in ("snap_windup", "snap"):
        # Ele se enrola no poste, com os dois braços do lado direito da tela e a palha dos punhos
        # chocalhando, e se solta num giro só, de braços abertos.
        side = 1.0 if yaw < 90.0 else -1.0
        if clip == "snap_windup":
            shake = tremble(t) * 2.0
            far, near = seen_at(66.0, -80.0 + shake, 92.0, yaw) / 1.08, seen_at(44.0, -42.0 - shake, 80.0, yaw) / 1.08
            spin, roll, head_roll, hang = side * 42.0, side * -7.0, 5.0 + side * 9.0, 0.12 + shake * 0.06
        else:
            way = math.radians(WHIRL.swing(t, yaw)[0][0])
            far = rotation(0, yaw, 0).T @ np.array([math.cos(way) * 72.0, 40.0, math.sin(way) * 72.0])
            near = far * (-1.0, 1.0, -1.0)
            spin = math.degrees(math.atan2(-side * far[2], side * far[0]))
            sink, slump, hang = 24.0, 3.0, 0.55
        left, right = (inside(hand, (0, hop - sink, 0), (lean, spin, roll)) for hand in ((near, far) if side > 0 else (far, near)))
    elif clip == "reel":
        # O golpe que o derrota: os braços voam, e a cabeça vai para trás.
        left, right, lean, hop, head_roll = (-46.0, 124.0, -14.0), (46.0, 124.0, -14.0), -20.0, 5.0, -18.0
    elif clip == "fallen":
        # O corpo de pano escorrega pelo poste até virar um monte no chão.
        left, right, lean, roll = (-43.0, 37.0, 16.0), (43.0, 37.0, 16.0), 10.0, -5.0
        sink, slump, head_roll = 33.0, 11.0, 32.0

    # As chamas e a fumaça, só vistas de lado.
    gale = wind if aside else 0.0

    def trail(place, back, up=0.0):
        """O que o vento soma à ponta solta que nasce em place, em volta do corpo. Ela bate, e
        cada uma, um pouco depois da vizinha. As da frente ele aperta contra o corpo, e as de
        trás correm soltas."""
        gust = wind * (0.72 - 0.28 * math.cos(place)) * (1.0 + 0.32 * math.sin(turn * 2 - 1.6 - place * 1.7))
        return np.array([0.0, up * gust, -back * gust])

    # A estaca em pedaços, da ponta até dentro do casaco, para vergar. O número deles não muda
    # com a pose, para a ponta ficar no lugar na passagem de uma para outra.
    base = np.array([0, hop - sink, 0])
    stake, thick = [np.array([0, sink + (56.0 - sink) * u, 0]) for u in BEND], [3.8 - 0.28 * u for u in BEND]
    if bent:
        # Ela se curva para a frente e sai do casaco na direção do corpo.
        foot, top = np.array([0, 0, -3.0]), np.array([0, 52.0, -7.0])
        base = top - rotation(lean) @ (0, 60.0, 0)
        root = top - rotation(lean) @ (0, 29.0, 0)
        stake = [inside(foot * (1 - u) ** 2 + root * 2 * u * (1 - u) + top * u**2, base, (lean, 0, roll)) for u in BEND]
    with m.push(tuple(base), (lean, spin, roll)):
        m.limb((0, 56.0, 0), (0, 80.0, 0), 3.52, 3.4, WOOD)
        for k, y in enumerate((18.0, 33.0)):
            if bent:
                m.ring((stake[k + 1] + stake[k + 2]) / 2, 3.6, 1.2, BURLAP, rot=(-lean * (0.72 - 0.3 * k), 0, 0))
            else:
                m.ring((0, max(y, sink), 0), 3.6, 1.2, BURLAP)
        # Barra do casaco em tiras rasgadas, com palha entre elas.
        for i in range(11):
            a = i / 11 * TAU + 0.2
            low, wide = 38.0 + (i % 3) * 4.5 + hang * (12.0 + (i % 2) * 5.0), 1.0 + hang * 0.45 + dig * 0.18 - wind * 0.22
            tip = trail(a, 11.0 + (i % 3) * 3.0, 2.0) + (math.sin(a) * 19.0 * wide, low, math.cos(a) * 15.0 * wide)
            m.limb((math.sin(a) * 11.0, 60.0 - dig * 3.0, math.cos(a) * 9.0), tip, 5.4, 1.4, CLOTH if i % 2 else CLOTH_DARK, blend=1)
            b = a + 0.28
            tip = trail(b + 0.6, 15.0, 3.0) + (math.sin(b) * 17.0 * wide, 37.0 - (i % 2) * 5.0 + hang * 13.0, math.cos(b) * 13.0 * wide)
            m.limb((math.sin(b) * 9.0, 56.0 - dig * 3.0, math.cos(b) * 7.0), tip, 2.6, 0.6, STRAW)
        m.ball((0, 66.0 - dig * 4.0, 0), (13.6 + dig * 1.6, 9.0, 10.6 + dig * 1.6), CLOTH, blend=2)
        m.ball((0, 88.0 - slump, 0), (18.4 + press * 3.0, 19.0 - press * 3.4, 12.4 + press * 2.4), CLOTH, blend=6)
        m.ring((0, 69.0 - dig * 4.0, 0), 12.6 + dig * 1.6, 2.4, BURLAP)
        m.limb((3.0, 68.0 - dig * 4.0, 13.4), trail(0.0, 7.0, 3.0) + (5.0 + hang * 4.0 + wind * 8.0, 58.0 - dig * 3.0 + hang * 7.0, 14.0 + hang * 5.0), 1.6, 1.0, BURLAP)
        for hand, side in ((left, -1), (right, 1)):
            shoulder = np.array([side * 16.0, 99.0 - slump, 0])
            # No giro, os braços de pano esticam.
            long = max(1.0, float(np.linalg.norm(hand - shoulder)) / 50.0) if clip == "snap" else 1.0
            elbow, end = joint(shoulder, hand, 26.0 * long, 25.0 * long, (side * 1.0, -0.2, -0.6))
            m.limb(shoulder, elbow, 7.4, 6.4, CLOTH, blend=3)
            m.limb(elbow, end, 6.4, 7.8, CLOTH, blend=2)
            away = (end - elbow) / np.linalg.norm(end - elbow)
            across = np.cross(away, [0, 0, 1.0])
            if np.linalg.norm(across) < 0.2:
                across = np.array([1.0, 0, 0])
            across /= np.linalg.norm(across)
            # Palha que escapa da manga, em volta da mão de estopa.
            front = np.cross(across, away)
            for i in range(9):
                a = i / 9 * TAU
                out = across * math.sin(a) + front * math.cos(a)
                tip = end + away * (6.0 + (i % 2) * 4.0 - hang * 11.0) + out * (13.0 - (i % 3) * 2.4 + dig * 3.0)
                m.limb(end + out * 4.0, tip + trail(a, 9.0, 3.0), 2.3, 0.5, STRAW)
            palm = end + away * 9.0
            m.ball(palm, (6.4, 6.4, 5.6), BURLAP)
            for k in (-1.5, -0.5, 0.5, 1.5):
                m.limb(palm + across * k * 3.0, palm + away * (15.0 - abs(k)) + across * k * (4.6 + dig * 2.4), 2.5, 1.0, BURLAP, blend=1)
            if lit:
                # Deitada, a da mão de perto passa por cima da manga, e não por dentro dela.
                near = np.array([-9.0 * gale if side < 0 else 0.0, 0, 8.0])
                _blaze(m, end + across * side * -3.0 + away * 5.0 + near, np.array([15.0, 25.0 + 3.0 * gale]) * fire, t, 2.0 + side, -0.75 * gale)
        # Gola de estopa em bicos.
        for i in range(12):
            a = i / 12 * TAU
            tip = trail(a, 5.0, 3.0) + (math.sin(a) * (16.0 + hang * 3.0), 97.0 - slump - (i % 2) * 5.0 + hang * 9.0, 1.0 + math.cos(a) * (13.0 + hang * 3.0))
            m.limb((0, 107.0 - slump, 0), tip, 6.0, 1.2, BURLAP, blend=1)
        with m.push((0, 114.0 - slump - press * 4.0, 3.0 + dig * 4.0), (-lean * 0.7 + slump + press * 7.0 - hang * 6.0 + hood * 9.0, -spin, head_roll)):
            face = SHADED if hood else FACE
            m.ball((0, 0, 0), (11.4, 12.4, 11.0), face)
            m.limb((0, -4.0, 2.0), (0, -9.0, 4.0), 8.6, 5.4, face, blend=2)
            # Cabelo de palha, dos lados e atrás, por baixo da aba.
            for i in range(11):
                a = math.radians(70 + i * 22)
                x, z = math.sin(a), math.cos(a)
                tip = trail(a, 8.0, 5.0) + (x * (15.0 + (i % 2) * 3.0 + hang * 4.0), -7.0 - (i % 3) * 3.0 + hang * 9.0, z * (15.0 + hang * 4.0))
                m.limb((x * 9.0, 6.0, z * 9.0), tip, 2.8, 0.6, STRAW)
            # O chapéu quica, mas a aba nunca sai do cabelo: no ar, ele era uma peça solta.
            with m.push((0, 10.0 - dig * 4.6 + hang * 3.0 - hood * 3.0, -3.2 + dig * 2.0 + hood * 3.4), (-21 + dig * 6.0 - hang * 6.0 + hood * 4.0, 0, hang * 7.0)):
                m.cylinder((0, 0, 0), 25.0, 1.6, HAT, rot=(0, 0, 4), round=1.3)
                m.cylinder((0, 6.0, 0), 13.6, 6.4, HAT, top=11.0, round=1.0)
                m.ring((0, 3.0, 0), 13.0, 2.6, RED)
                m.limb((0, 12.0, 0), (-3.0, 24.0, -1.0), 10.6, 6.0, HAT, blend=3)
                point = trail(0.8, 7.0) + (-13.0, 31.0, -2.0)
                m.limb((-3.0, 24.0, -1.0), point, 6.0, 1.8, HAT, blend=2)
                if lit:
                    # O pulo do chapéu já leva a chama para o alto, e ela estica menos que a
                    # das mãos, para o quadro não crescer.
                    fire = fire * np.array([1.0, 1.0 - hang * 0.17])
                    _blaze(m, (-3.0, 17.0, 9.0), np.array([15.0, 25.0]) * fire, t + 0.4, 4.0, -gale)
                    _blaze(m, (5.0, 14.0, 10.0), np.array([22.0, 38.0]) * fire, t, lean=-gale)
                else:
                    # O chapéu pula para dentro da fumaça, que fica onde estava.
                    m.air(point, partial(fx.wisp, lean=-1.5 * gale), (22.0, 38.0 - hang * 4.0), t)
            glow = {"y": "#ffcf52", "w": "#fff5b4", "k": INK} if lit else {"y": "#d43d40", "w": "#f27057", "k": INK}
            if clip == "rest":
                glow = dict.fromkeys("ywk", INK)
            eye = ["kkk...", "kyykk.", "kywyyk", ".kyyyk", "..kkk."]
            for side in (-1, 1):
                rows = eye if side < 0 else [r[::-1] for r in eye]
                m.stamp((side * 5.4, 0.4 - hood * 2.6, 10.4), rows, glow, (side * 0.3, 0, 1), depth=9 + hood * 12)
            if not hood:
                m.stamp((0, -7.4, 10.4), ["k.........k", "kkk.k.k.kkk", ".kkkkkkkkk.", "..k.k.k.k.."], {"k": INK}, depth=9)
        # Por último, porque o remendo do casaco sai do número da peça.
        for low, high, wide, thin in zip(stake, stake[1:], thick, thick[1:]):
            m.limb(low, high, wide, thin, WOOD)
    if clip == "walk":
        # Voa do quadro em que a ponta bate no chão até o meio do pulo seguinte.
        since = (k + 1) % 6
        if since < 4:
            m.air((0, -3.0, 3.0), partial(_shed_straw, seed=(step + 1) // 6 % 2), (72.0, 27.0), since / 4)
    m.pop()
    return m


# ------------------------------------------------------------------ rei de ferro

ROBE = fur("red", -0.18, 0.05)
KING_SKIN = Material("tan", shift=-0.02)
BEARD = fur("fur", 0.06, 0.08)
HAIR = fur("fur", -0.10, 0.10)
LEATHER = Material("brown", shift=-0.02)
TRIM = Material("gold", gloss=0.7, shift=-0.05)
VISOR = Material("coat", shift=-0.4, contrast=0.1)
SHIRT = Material("red", shift=-0.10)
ERMINE = fur("fur", 0.12, 0.06)
SPOT = Material("nose", shift=-0.1)
# No espaço da câmera: de onde vem o brilho do metal, para onde ele escorre na peça e
# onde fica o alto do mundo.
GLINT = np.array([-0.265, 0.426, 0.865], np.float32)
RUN = np.array([0.457, -0.735, 0.501], np.float32)
SKY = np.array([0.0, 0.914, 0.407], np.float32)


def _polish(value, normal, lit, _toward, _point):
    """Ferro polido, que reflete a sala: um brilho duro colado numa faixa escura, e
    embaixo o vermelho do tapete. É o que separa o Rei do piso, que é da mesma cor."""
    shine = normal @ GLINT
    along = np.degrees(np.arctan2(normal @ RUN, shine))
    spark = (shine > 0.982) & (lit[:, 1] > 0.5)
    carpet = (along > 88.0) & (normal @ SKY < -0.24) & (lit[:, 0] > 0.62)
    shift = np.select([along < -30.0, along < 12.0, along < 29.0, along < 76.0], [-0.06, 0.10, -0.32, 0.03], -0.12)
    value = value + shift * (0.45 + 0.55 * lit[:, 1])
    return {"steel": spark, "red": carpet}, np.where(spark, 0.99, np.where(carpet, 0.42, value))


def _streak(local, _model, _part):
    """Na face chata do martelo, dois riscos de luz atravessados."""
    across = local[:, 1] + local[:, 2] * 0.8 + local[:, 0] * 0.35
    return {}, np.where(np.abs(across - 3.4) < 1.9, 0.22, np.where(np.abs(across + 2.0) < 0.8, 0.14, 0.0)).astype(np.float32)


PLATE = Material("iron", shift=0.02, sheen=_polish)
PLATE_DARK = Material("iron", shift=-0.08, sheen=_polish)
HAMMER = Material("iron", shift=0.02, sheen=_polish, paint=_streak)


def _ember(heat, *half):
    """Ferro em brasa, de uma peça desse tamanho: o miolo quase branco, as quinas
    vermelhas e algumas crostas que já esfriaram. heat vai de 1 a 0: a cor desce, e o
    ferro frio volta das quinas para o miolo."""
    half = np.array(half, np.float32)

    def paint(local, model, part):
        near = np.sort(half - np.abs(local), axis=1)[:, 1]
        x, y, z = local.T
        rough = np.sin(x * 0.9 + z * 0.7 + part) * np.sin(y * 0.8 + x * 0.5 + part * 2.0)
        # Ao esfriar, a mancha se desfaz torta: inteira, virava um losango no meio da face.
        torn = np.sin(z * 0.52 + y * 0.35 + x * 0.6 + part) * np.sin(y * 0.60 - z * 0.31 + x * 0.4 + part * 2.3)
        near = near + rough * 0.9 + torn * (1.0 - heat) * 4.5
        tone = np.select([near < 1.1, near < 2.2, near < 3.6, near < 5.4], [-0.70, -0.52, -0.36, -0.20], 0.0)
        crust = np.sin(x * 0.42 + y * 0.31 + part * 1.7) * np.sin(z * 0.46 - y * 0.38 + part) > 0.80
        if heat == 1.0:
            return {}, np.where(crust, -0.92, tone).astype(np.float32)
        tone = tone - (1.0 - heat) * 0.95
        # Um tom que nenhuma brasa tem marca o ferro frio, que side ilumina.
        return {}, np.where(tone < -0.90, _streak(local, model, part)[1] - 3.0, tone).astype(np.float32)

    def side(value, normal, lit, toward, point):
        cold = value < -1.0
        light = np.clip(normal @ LIGHT.astype(np.float32), 0.0, 1.0) * (0.35 + 0.65 * lit[:, 1])
        iron = (0.44 + 0.50 * light) * (0.55 + 0.45 * lit[:, 0]) + value + 2.07
        other, iron = _polish(iron, normal, lit, toward, point)
        other = {name: sel & cold for name, sel in other.items()}
        return dict({"iron": cold}, **other), np.where(cold, iron, value - 0.10 * (normal[:, 1] < 0.1))

    return Material("fire", glow=0.95, paint=paint, sheen=side)


def _warmed(material, lamp, heat, reach):
    """O material com a luz de uma brasa em lamp, que alcança reach: laranja no lado que olha
    para ela, mais clara no ouro. A luz cai com heat."""
    tones = (0.90, 0.75, 0.50) if material is TRIM else (0.75, 0.58, 0.40)

    def sheen(value, normal, lit, toward, point):
        other, value = material.sheen(value, normal, lit, toward, point) if material.sheen else ({}, value)
        way = lamp - point
        far = np.linalg.norm(way, axis=1)
        glow = (toward * way).sum(axis=1) / np.maximum(far, 1e-3) * np.clip(1.0 - far / reach, 0.0, 1.0) * heat
        # O reflexo do metal continua por baixo da luz, para a peça não virar uma mancha lisa.
        glow = glow * (0.55 + 0.9 * np.clip(value, 0.0, 1.0))
        warm = (glow > 0.23) & (lit[:, 0] > 0.5)
        other = {name: sel & ~warm for name, sel in other.items()}
        return dict(other, fire=warm), np.where(warm, np.select([glow > 0.60, glow > 0.38], tones[:2], tones[2]), value)

    return Material(material.ramp, material.gloss, material.glow, material.shift, material.paint, material.contrast, sheen)


def _hammer(m, hand, toward, heat, up, grip):
    """Martelo de guerra, com a cabeça para toward: cabo de madeira, cabeça de ferro com cinta de
    ouro, em brasa se heat não é zero. up é o alto dela, e grip, a que distância dela a mão
    segura o cabo. Devolve onde fica a cabeça, de onde sai a luz da brasa."""
    head = hand + toward * grip
    tail = 60.0 - grip
    m.limb(hand - toward * tail, head, 2.5, 2.5, WOOD)
    m.ball(hand - toward * (tail + 1.0), 4.0, STEEL)
    across = np.cross(up, toward)
    across /= np.linalg.norm(across)
    with m.push(tuple(head), np.stack([across, toward, np.cross(across, toward)], axis=1)):
        block, face = (_ember(heat, 40.0, 9.0, 9.0), _ember(heat, 3.8, 11.0, 11.0)) if heat else (HAMMER, HAMMER)
        m.box((0, 0, 0), (15.0, 9.0, 9.0), block, round=1.6)
        for side in (-1, 1):
            m.box((side * 14.6, 0, 0), (3.8, 11.0, 11.0), face, round=2.0)
            m.box((side * 10.2, 0, 0), (1.2, 9.8, 9.8), PLATE_DARK, round=0.6)
        m.box((0, 0, 0), (3.4, 9.8, 9.8), TRIM, round=0.8)
        return m.nodes[-1].at


def _king_head(m, armored, mood, askew=0.0):
    """askew é quanto a coroa está torta, em graus."""
    if armored:
        # Elmo fechado, com a fenda em T e os olhos acesos no escuro.
        m.ball((0, 0, 0), (10.6, 12.4, 11.0), PLATE)
        m.limb((0, -6.0, 3.4), (0, -11.0, 5.4), 7.6, 5.0, PLATE, blend=2)
        m.box((0, 1.0, 9.6), (8.0, 2.0, 2.4), VISOR, round=0.6)
        m.box((0, -5.0, 10.6), (1.6, 6.0, 1.8), VISOR, round=0.6)
        m.box((0, 6.4, 10.0), (1.3, 5.0, 1.8), TRIM, round=0.6)
        # Crista atrás e aba que protege a nuca.
        m.limb((0, 9.0, -8.6), (0, -6.0, -10.8), 1.5, 1.5, TRIM)
        m.cylinder((0, -9.4, -1.0), 11.6, 2.8, PLATE_DARK, top=9.6, round=0.8)
        for side in (-1, 1):
            m.stamp((side * 4.6, 1.0, 12.4), ["ry.", "yyr"] if side < 0 else [".yr", "ryy"], {"y": "#f27057", "r": "#d43d40"}, (side * 0.2, 0, 1), depth=8)
    else:
        m.ball((0, 0, 0), (10.0, 11.4, 10.4), KING_SKIN)
        # Cabelo atrás e barba comprida na frente.
        m.ball((0, 0.6, -4.0), (11.8, 12.0, 9.0), HAIR)
        for k in range(-3, 4):
            low = -13.0 - (3 - abs(k)) * 1.6 - (k % 2) * 3.4
            m.limb((k * 3.2, 1.0, -8.6 + abs(k) * 1.7), (k * 3.9, low, -13.0 + abs(k) * 2.2), 4.4, 0.8, HAIR, blend=0.6)
        m.ball((0, -8.0, 6.4), (9.4, 8.0, 6.0), BEARD)
        for x, low in ((-7.6, -18.0), (7.6, -18.0), (-4.0, -24.0), (4.0, -24.0), (0, -30.0)):
            m.limb((x, -9.0, 7.6), (x * 0.55, low, 10.4 - abs(x) * 0.2), 5.0, 1.0, BEARD, blend=1)
        m.ball((0, -1.6, 11.0), (2.3, 2.8, 2.3), KING_SKIN)
        for side in (-1, 1):
            m.limb((side * 1.8, 3.8, 10.6), (side * 7.4, 5.4, 8.4), 1.9, 1.1, BEARD)
            m.limb((side * 1.0, -4.6, 11.6), (side * 8.0, -7.6, 9.6), 2.2, 0.9, BEARD)
        eyes(m, 4.4, 1.2, 9.6, "tired" if mood == "tired" else "calm", {"w": "#f27057"}, spread=0.24, depth=8)
    # Coroa estreita, de pontas altas.
    with m.push((askew * -0.22, 10.6 - askew * 0.08, 0), (0, 0, askew)):
        m.cylinder((0, 0, 0), 9.4, 2.8, TRIM, top=10.0, round=0.6)
        for i in range(8):
            a = i / 8 * TAU
            high = 8.4 if i % 2 == 0 else 5.0
            m.limb((math.sin(a) * 9.2, 1.4, math.cos(a) * 9.2), (math.sin(a) * 10.6, high, math.cos(a) * 10.6), 2.5, 0.7, TRIM)
        m.ball((0, 0.8, 10.0), 2.3, Material("red", gloss=1.0, shift=0.12))
        if askew:
            # Com a cabeça baixa se vê dentro dela.
            m.ball((0, 0.6, 0), (8.6, 4.6, 8.6), PLATE_DARK if armored else HAIR)


def _pauldron(m, side, high):
    """Ombreira redonda em duas lâminas com a borda dourada."""
    m.ball((side * 24.0, high, 0), (13.4, 12.6, 13.4), PLATE)
    m.ring((side * 24.6, high - 4.6, 0), 11.4, 2.0, TRIM, rot=(0, 0, side * 16))
    m.ball((side * 27.0, high - 8.6, 0), (9.6, 7.6, 9.8), PLATE_DARK)
    m.limb((side * 14.0, high + 8.0, 5.0), (side * 25.0, high + 12.6, 0), 1.9, 1.7, TRIM)
    m.limb((side * 25.0, high + 12.6, 0), (side * 14.0, high + 8.0, -5.0), 1.7, 1.9, TRIM)


def _draped(shift, spread):
    """O pano da capa. O tom vem do lado para onde a prega olha, porque na luz comum cada
    emenda dela virava uma mancha clara. Solta no ar, a capa clareia."""

    def sheen(_value, normal, lit, _toward, _point):
        side = normal @ np.array([-0.80, 0.0, 0.60], np.float32)
        return {}, np.minimum(0.30 + shift + 0.05 * min(spread, 2.6) + 0.34 * side, 0.66) * (0.50 + 0.50 * lit[:, 0])

    return Material("red", shift=shift, sheen=sheen)


def _cape(m, turn, spread, hem_spread, armored):
    """Capa em pregas que caem em curva, cada uma para um lado, com a barra desigual
    debruada de ouro e a gola de arminho. spread é quanto ela voa, e hem_spread, quanto a
    barra voa, que chega depois."""
    light, dark = _draped(0.0, spread), _draped(-0.10, spread)
    hem = []
    for k in range(-6, 7):
        ridge = k % 2
        x, sway = k * 4.0, math.sin(turn + k * 0.5)
        top = np.array([x * 0.85, 38.0, -10.0])
        middle = np.array([x * 1.06 + math.sin(k * 0.9 + 0.8) * 3.6, 2.0 + spread * 5.0, -13.0 - spread * 6.0 - ridge * 2.4])
        low = -33.0 - 3.0 * math.sin(k * 2.3 + 0.5) - 3.0 * math.cos(k * 0.45)
        end = np.array([x * 1.7 + math.sin(k * 1.9) * 1.6 + sway * 1.6, low + hem_spread * 15.0, -13.0 - hem_spread * 13.0 - sway * 1.8 - abs(k) * 0.4 - ridge * 3.0])
        pull = middle * 2 - (top + end) / 2
        # As emendas de cada prega ficam numa altura, para não formarem faixas na capa.
        off = math.sin(k * 2.6) * 0.09
        curve = [top * (1 - i) ** 2 + pull * 2 * i * (1 - i) + end * i**2 for i in (0.0, 0.27 + off, 0.54 + off, 0.80 + off * 0.5, 1.0)]
        for a, b, ra, rb in zip(curve, curve[1:], (3.8, 4.4, 5.0, 5.2), (4.4, 5.0, 5.2, 3.0)):
            m.limb(a, b, ra, rb, light if ridge else dark, blend=2.5)
        hem.append(end)
    for a, b in zip(hem, hem[1:]):
        m.limb(a, b, 3.1, 3.1, TRIM)
    wide = 15.0 if armored else 20.0
    for side in (-1, 1):
        m.limb((0, 41.0, -10.6), (side * wide, 38.0, -6.6), 5.6, 5.4, ERMINE, blend=2)
    # As pontas pretas do arminho, em duas fileiras desencontradas.
    for i in range(-5, 6):
        x = i * 3.6
        if abs(x) < wide:
            y, z = (39.4 if i % 2 else 43.6) - 3.0 * abs(x) / wide, -15.8 + 4.0 * abs(x) / wide
            m.limb((x, y, z), (x, y - 2.6, z - 0.2), 1.3, 0.8, SPOT)


def _bare_arm(m, side, shoulder, elbow, end, holds):
    """Braço forte do rei velho: manga rasgada, músculo, braçadeira e dedos."""
    upper, fore = elbow - shoulder, end - elbow
    along = fore / np.linalg.norm(fore)
    front = np.array([0, 0.2, 1.0]) - along * along[2]
    front /= np.linalg.norm(front)
    across = np.cross(along, front)
    m.ball(shoulder, (9.4, 9.0, 9.2), SHIRT, blend=2)
    m.limb(shoulder, elbow, 8.0, 6.6, KING_SKIN, blend=1)
    m.ball(shoulder + upper * 0.62 + front * 1.6, (7.4, 7.8, 7.4), KING_SKIN, blend=3)
    for i in range(6):
        a = i / 6 * TAU
        out = front * math.cos(a) + across * math.sin(a)
        m.limb(shoulder + upper * 0.10 + out * 4.4, shoulder + upper * (0.46 + 0.10 * (i % 2)) + out * 6.8, 5.0, 1.4, SHIRT, blend=1.5)
    m.limb(elbow, end, 6.6, 4.6, KING_SKIN, blend=2)
    m.ball(elbow + fore * 0.24 + front * 0.8, (7.0, 7.4, 7.0), KING_SKIN, blend=3)
    m.limb(elbow + fore * 0.52, elbow + fore * 0.86, 6.6, 5.8, LEATHER)
    for k, r in ((0.52, 6.0), (0.86, 5.2)):
        m.limb(elbow + fore * k, elbow + fore * (k + 0.02), r + 1.0, r + 1.0, TRIM)
    m.ball(end + along * 1.4, (5.4, 5.6, 5.4), KING_SKIN, blend=1)
    if holds:
        for i in range(4):
            k = (i - 1.5) * 2.7
            m.limb(end + along * 3.4 + across * k * 0.9 + front * 3.6, end + along * 3.0 + across * k + front * 6.0, 1.9, 1.7, KING_SKIN)
    else:
        for i in range(4):
            k = (i - 1.5) * 2.5
            knuckle = end + along * (6.8 - abs(k) * 0.3) + across * k
            m.limb(end + along * 3.0 + across * k * 0.8, knuckle, 2.1, 1.9, KING_SKIN)
            m.limb(knuckle, knuckle + along * 3.4 + front * 2.2, 1.8, 1.4, KING_SKIN)
        m.limb(end + front * 2.0 - across * side * 3.4, end + along * 5.0 + front * 4.4 - across * side * 4.4, 2.1, 1.5, KING_SKIN)


def _coal(width, height, _t, tone):
    """Um ponto do risco em brasa no chão."""
    image = fx.blank(width, height)
    image[-2:] = (*palette.ramp("fire")[tone], 255)
    return image


def _grinding(width, height, t, lean=0.0, seed=4, count=20):
    """As faíscas do ferro que raspa o chão: saem rentes a ele, abrem em leque e caem, do branco
    ao vermelho, cada uma com o rastro. lean as joga para um lado."""
    image = fx.blank(width, height)
    tones = palette.ramp("fire")
    for luck, high, late in np.random.default_rng(seed).uniform(0, 1, (count, 3)):
        way = (luck * 2 - 1) * (1 - abs(lean) * 0.6) + lean * 0.5
        for back in range(5):
            age = (t + late) % 1.0 - back * 0.035
            if age < 0:
                break
            x = width / 2 + way * age * width * 0.52
            y = height - 1.5 - (0.35 + 0.65 * high) * height * 3.2 * age * (1.0 - age)
            tone = 5 - int(age * 2.6 + back * 0.7)
            if tone > 0 and 0 <= y < height and 0 <= x < width:
                image[int(y), int(x)] = (*tones[tone], 255)
    return image


# A martelada em quem fica colado nele (ver snap.py), em pé e de joelhos. No aviso o martelo gira no
# alto, cada volta mais depressa: em cada quadro, onde ele está, em graus no sentido do relógio a
# partir da frente dele, e quantos graus o quadro borra. Ele passa pela frente no compasso do som
# (king_snap_warn, em tools/sfx.py).
MAUL = Snap(-15.0, (108.0, 86.0), sweep)
TWIRL = ((110, 0), (190, 60), (280, 90), (51, 120), (206, 150), (0, 170), (216, 190), (72, 200), (288, 210), (186, 220))
# A altura da mão em pé e de joelhos, quanto o martelo sobe dela e a que distância dela ele passa.
OVERHEAD, RAISED, TWIRL_REACH = {False: 117.0, True: 103.0}, 22.0, 57.0
# Em que parte do alcance fica a cabeça do martelo, com o rastro por fora.
SWUNG = 0.87
# Quanto a mão e a ponta do martelo se desviam do caminho reto no meio de uma passagem: na pancada
# ele desce por cima da cabeça, e na investida, de trás para a frente, por fora do corpo.
CHOP = (0.0, 7.0, 14.0), (0.25, 1.15, 0.5)
HEAVE = (-8.0, 0.0, 5.0), (-0.9, 0.1, 0.1)


def _facing(angle, yaw):
    """O ângulo na tela, a partir da direita, do que está a angle graus da frente dele, no sentido em
    que o martelo gira."""
    return angle if 45.0 < yaw < 135.0 else 90.0 + angle if yaw < 90.0 else -90.0 - angle


def twirled(image, k, yaw, foot, kneeling=False):
    """O quadro k do aviso com o borrão do martelo, que passa por trás do corpo."""
    at, long = TWIRL[k]
    if not long:
        return image
    streaks = [(TWIRL_REACH - i * 9.0, TWIRL_REACH - i * 8.0, 9 - i * 2, 0, long * (1.0 - i * 0.14)) for i in range(4)]
    middle = foot[0], foot[1] - round((OVERHEAD[kneeling] + RAISED) * math.cos(PITCH))
    trail = fx.slash(image.shape[1::-1], middle, (0, 0), _facing(at, yaw), yaw < 90.0, streaks, taper=0.55, reach=TWIRL_REACH, ramp="fire", flat=math.sin(PITCH))
    return fx.over(trail, image)


class Stance(NamedTuple):
    """A pose do Rei em números, em pixels a partir do chão entre os pés, para as passagens dobrarem
    os braços de novo (tween.posed). right é a mão direita dele, à esquerda da tela, que segura o
    martelo a grip do meio da cabeça dele, toward, para onde ela aponta, e flat, de 0 a 1, quanto
    ela assenta no chão, em vez de virar com o tronco. left é a outra mão, que joined, de 0 a 1,
    põe no cabo, a apart da direita. long é até quantas vezes um braço se alonga, no golpe, e shrug,
    de 0 a 1, quanto os ombros sobem com os braços, para as mãos passarem por cima da coroa.

    lean, twist e bow são os giros do tronco e da cabeça, em graus, e look, quanto a cabeça desfaz o
    do tronco. drop é quanto ele se abaixa, step, para onde o quadril vai, e feet, onde está cada pé
    e a que altura. cape é quanto a capa voa, lag, quanto a barra dela voa a mais, hang, quanto o
    tabardo voa, ripple, a onda das pregas, e askew, quantos graus a coroa está torta. heat é a brasa
    do martelo, e lamp e reach, de onde a luz dela vem, a partir dele, e até onde vai. buried é se
    o que está debaixo do chão some."""

    right: tuple
    toward: tuple
    left: tuple = (33.0, 41.0, 8.0)
    joined: float = 0.0
    apart: float = 12.0
    grip: float = 38.0
    flat: float = 0.0
    long: float = 1.0
    shrug: float = 0.0
    lean: float = 4.0
    twist: float = 0.0
    drop: float = 0.0
    bow: float = 0.0
    look: float = 0.7
    step: tuple = (0.0, 0.0)
    feet: tuple = ((-3.0, 0.0), (4.0, 0.0))
    cape: float = 0.3
    lag: float = 0.0
    hang: float = 0.0
    ripple: float = 0.0
    askew: float = 0.0
    mood: str = "glare"
    heat: float = 0.0
    lamp: tuple = (0.0, 0.0, 26.0)
    reach: float = 125.0
    buried: float = 0.0


def _stance(clip, t, aside, yaw):
    """A pose dele no momento t de cada sequência."""
    turn = t * TAU
    wave = math.sin(turn)
    kneeling = clip.startswith("kneel")
    same = {"cape": 0.3 + wave * 0.2, "ripple": turn % TAU}
    # De joelhos, um deles no chão, e a mão livre no outro.
    low = {"left": (17.0, 33.0, 23.0), "feet": ((-24.0, 0.0), (14.0, 0.0)), "drop": 18.0}
    if clip == "walk":
        *feet, bounce, sway = gait(t, 14.0, 5.0)
        same |= {"left": (33.0, 42.0, 8.0 + sway * 13), "twist": sway * 5, "drop": -bounce * 1.8, "feet": tuple(feet)}
        if aside:
            # Pendurada ao lado da perna, a cabeça do martelo tapava os dois pés.
            return Stance((-35.0, 54.0 + bounce, 21.0 + sway * 3), (-0.04, -0.48, 0.87), **same)
        return Stance((-37.0, 56.0 + bounce, 15.0 + sway * 4), (-0.06, -0.97, 0.22), grip=44.0, **same)
    if clip == "slam_windup":
        return Stance((-10.0, 118.0 + wave, -6.0), (-0.72, 0.42, -0.55), joined=1.0, apart=11.0, grip=48.0, shrug=1.0, lean=-12.0, heat=1.0, lamp=(0.0, 0.0, 52.0), **same | {"cape": 0.8})
    if clip == "slam":
        # No choque, os joelhos dobram, o tronco afunda e o martelo entra no chão, em brasa,
        # que esfria até o fim. No rebote, tudo sobe, a capa por último.
        press, hang = squash(t), flap(t)
        dig, loose = max(0.0, press), max(0.0, -press)
        cape = 0.8 + hang * 1.8
        # O que está debaixo do chão não aparece.
        same |= {"cape": cape, "lag": 0.8 + flap(max(0.0, t - 0.1)) * 1.8 - cape, "hang": hang, "buried": float(press > 0.3)}
        return Stance((-4.0, 43.0 + loose * 4.0 - dig * 6.0, 42.0), (-0.06, -0.72 + loose * 0.10, 0.69), joined=1.0, apart=12.0, lean=32.0 + dig * 5.0 - loose * 3.0, drop=10.0 + dig * 5.0 - loose * 3.2, bow=press * 3.0, feet=((13.0, 0.0), (-14.0, 0.0)), heat=1.0 - t, lamp=(0.0, 14.0, 6.0), **same)
    if clip == "charge_windup":
        # Baixo, com o martelo atrás, de cabeça no chão, que ele arrasta sem parar: a mão vai
        # e volta, e a raspada solta faíscas.
        return Stance((-38.0, 31.0, -17.0 - wave * 2.6), (-0.42, -0.34, -0.80), (4.0, 50.0, 34.0), grip=50.0, lean=24.0, twist=-20.0, drop=12.0 - wave, feet=((-15.0, 0.0), (15.0, 0.0)), heat=1.0, lamp=(-20.0, 26.0, -10.0), reach=100.0, **same)
    if clip == "charge":
        # O martelo sai do aviso em brasa e assim fere. A mão da frente fica perto da cabeça dele.
        *feet, bounce, _sway = gait(t, 20.0, 9.0)
        return Stance((-20.0, 54.0, 27.0), (0.58, 0.25, 0.78), joined=1.0, apart=-24.0, grip=50.0, lean=30.0, drop=4.0 - bounce * 1.8, feet=tuple(feet), heat=1.0, **same | {"cape": 2.4 + wave * 0.4})
    if clip == "recover":
        # Apoiado no cabo, com o martelo de pé no chão: o peito arfa, e ele não sai do lugar.
        return Stance((-2.0, 49.0, 37.0), (0.0, -1.0, 0.04), joined=1.0, apart=10.0, lean=26.0, drop=7.0 + wave, mood="tired", **same)
    if clip == "kneel":
        # Um joelho no chão, a mão por cima do cabo do martelo tombado, a outra no joelho, a barba no
        # peito e a coroa torta. Os ombros arfam, e a cabeça vai um pouco atrasada.
        low |= {"drop": 18.0 - wave * 1.5, "cape": 0.2, "ripple": turn}
        return Stance((-28.0, 11.0, 24.0), (-0.35, 0.0, 0.94) if aside else (-0.86, 0.0, 0.50), grip=42.0, flat=1.0, lean=41.0 - wave * 3.0, twist=-9.0, bow=21.0 - math.sin(turn - 1.0) * 3.0, askew=13.0, mood="tired", **low)
    if clip.endswith("snap_windup"):
        return _twirling(t, yaw, kneeling, low)
    if clip.endswith("snap"):
        return _sweeping(t, yaw, kneeling, low)
    if clip == "reel":
        # O golpe que o derrota: um passo para trás, de braços abertos. De lado, o martelo fica atrás da
        # cabeça dele, e não na frente da cara.
        hammer = ((-42.0, 80.0, -16.0), (-0.20, 0.62, -0.76)) if aside else ((-46.0, 84.0, -4.0), (-0.55, 0.72, -0.40))
        return Stance(*hammer, (44.0, 80.0, -2.0), lean=-18.0, drop=3.0, bow=-16.0, feet=((-13.0, 0.0), (9.0, 0.0)), mood="tired", **same | {"cape": 1.6})
    # Caído de joelhos, com as mãos no chão e o martelo debaixo de uma delas.
    return Stance((-31.0, 9.0, 24.0), (-0.45, -0.04, 0.88), (27.0, 6.0, 25.0), grip=46.0, flat=1.0, lean=38.0, drop=22.0, bow=20.0, feet=((-20.0, 0.0), (-23.0, 0.0)), askew=17.0, mood="tired", **same | {"cape": 0.6})


def _twirling(t, yaw, kneeling, low):
    """O martelo gira por cima da cabeça, e o corpo pende para o lado contrário. De joelhos, com uma
    mão só, e a outra continua na perna."""
    way = math.radians(_facing(TWIRL[round(t * (len(TWIRL) - 1))][0], yaw))
    around = rotation(0, yaw, 0).T @ np.array([math.cos(way), 0, math.sin(way)])
    # Alto, para o martelo não tapar a cara dele quando passa pela frente.
    toward, high = tuple(around + (0, 0.48, 0)), OVERHEAD[kneeling]
    same = {"heat": 0.4 + 0.6 * t, "shrug": 1.0, "cape": 0.9, "ripple": t * TAU, "twist": around[0] * 9.0}
    if kneeling:
        return Stance(tuple(around * 4.0 + (-10.0, high, 4.0)), toward, grip=44.0, lean=8.0 - around[2] * 5.0, **low | same)
    return Stance((0.0, high, 3.0), toward, joined=1.0, apart=10.0, grip=50.0, lean=-4.0 - around[2] * 7.0, drop=3.0, feet=((-8.0, 0.0), (9.0, 0.0)), **same)


def _sweeping(t, yaw, kneeling, low):
    """Ele traz o martelo para baixo e varre em volta, segurando a ponta do cabo. Os braços e o cabo
    têm o comprimento de sempre: o passo e o tronco, que vira para onde o martelo vai, é que
    levam o golpe até o rastro."""
    (angle,), clockwise = MAUL.swing(t, yaw)
    way = math.radians(angle)
    spot = seen_at(math.cos(way) * MAUL.reach[0] * SWUNG, math.sin(way) * MAUL.reach[1] * SWUNG + MAUL.middle, 12.0, yaw)
    ahead = spot * (1, 0, 1) / np.linalg.norm(spot[[0, 2]])
    lean, twist, drop = 46.0, (12.0 + 54.0 * t) * (-0.85 if clockwise else 0.85), 18.0 if kneeling else 12.0
    step = ahead * (4.0 if kneeling else 9.0)
    chest = step + (0, 44.0 - drop, 0) + rotation(lean, twist, 0) @ np.array([0, 33.0, 0])
    toward = reached(spot, yaw, chest, 88.0) - chest
    toward /= np.linalg.norm(toward)
    same = {"heat": 1.0, "cape": 1.4, "ripple": t * TAU, "drop": drop, "feet": ((16.0, 0.0), (-15.0, 0.0))}
    return Stance(tuple(chest + toward * 40.0), tuple(toward), joined=1.0, apart=10.0, grip=48.0, long=1.12, lean=lean, twist=twist, look=0.4, step=(step[0], step[2]), **same | (low | {"drop": drop} if kneeling else {}))


def king(clip, t, aside=False, armored=True, ember=None, yaw=0.0, arc=None):
    """Rei de Ferro com o martelo. Sem armadura, é um velho forte de barba branca. aside diz
    que ele é visto de lado, ember, de 1 a 0, quanto o martelo ainda está em brasa no meio
    de uma passagem, yaw, de onde a câmera o vê na martelada em volta, e arc, o desvio da
    passagem e a parte dela em que ele está."""
    stance = _stance(clip, t, aside, yaw)
    if arc:
        (hand, point), share = arc
        most = 4.0 * share * (1.0 - share)
        stance = stance._replace(right=tuple(stance.right + most * np.array(hand)), toward=tuple(stance.toward + most * np.array(point)))
    if stance.joined:
        # A mão que está no cabo também tem o lugar dela, de onde as passagens a tiram.
        toward = np.array(stance.toward) / np.linalg.norm(stance.toward)
        stance = stance._replace(left=tuple(stance.right - toward * stance.apart))
    if ember is not None:
        stance = stance._replace(heat=ember)
    m = posed(partial(_king, armored=armored), stance)
    if clip == "charge_windup":
        _scraping(m, stance, t, aside)
    return m


def _scraping(m, stance, t, aside):
    """Os dois riscos que as quinas do martelo deixam no chão, quentes junto do ferro, e as faíscas,
    na frente e atrás dele, que tapa umas ou outras em cada vista."""
    toward = np.array(stance.toward) / np.linalg.norm(stance.toward)
    scrape = (stance.right + toward * stance.grip) * (1, 0, 1)
    rough = np.random.default_rng(5)
    for edge, long in ((-6.0, 17), (5.0, 12)):
        for k in range(long):
            faded, off = (k + 1) / long, rough.uniform(-1.1, 1.1)
            if rough.uniform() > faded * 0.55:
                m.air(scrape + (edge + k * 0.55 + off, 0.6 + off * 0.5, 9.0 + k * 1.9), partial(_coal, tone=5 - int(faded * 4.9)), (3.0, 2.0), t)
    for depth in (-15.0, 21.0):
        spot = scrape + ((-24.0, 7.0, depth * 0.4) if aside and depth > 0 else (0, max(0.0, depth * 0.3), depth))
        m.air(spot, partial(_grinding, lean=-1.0 if aside else 0.0, seed=int(depth) + 20), (72.0, 45.0), t)


def _king(s, armored):
    """O Rei montado na pose s."""
    m = figure(1.0)
    m.hole = 0.0 if s.buried > 0.5 else None
    hip = np.array([s.step[0], 44.0 - s.drop, s.step[1]])
    _king_legs(m, hip, s.feet, armored)
    turned = (s.lean, s.twist, 0)
    with m.push(tuple(hip), turned):
        _cape(m, s.ripple, s.cape, s.cape + s.lag, armored)
        _king_torso(m, s, armored)
        toward = inside(s.toward, (0, 0, 0), turned)
        toward /= np.linalg.norm(toward)
        # Para que lado fica o alto da cabeça do martelo: o do tronco ou o do mundo.
        up = np.array([0, 1.0 - s.flat, 0]) + inside((0, s.flat, 0), (0, 0, 0), turned)
        end = _king_arm(m, -1, inside(s.right, hip, turned), s, armored, True)
        heat = max(0.0, s.heat)
        lamp = _hammer(m, end, toward, heat, up, s.grip)
        loose = inside(s.left, hip, turned)
        _king_arm(m, 1, loose + (end - toward * s.apart - loose) * s.joined, s, armored, s.joined > 0.5)
        with m.push((0, 51.0, 4.0), (s.bow - s.lean * 0.75, -s.twist * s.look, 0)):
            _king_head(m, armored, s.mood, s.askew)
    if heat:
        # A brasa do martelo acende o elmo, o ombro e a coroa. Erguido, ele fica atrás da
        # cabeça, e no chão, abaixo dela: a luz vem mais da frente ou mais do alto do que
        # ele, para se ver o lado aceso.
        m.materials = [_warmed(each, lamp + s.lamp, heat, s.reach) if each in (PLATE, PLATE_DARK, TRIM, SHIRT) else each for each in m.materials]
    m.pop()
    return m


def _king_legs(m, hip, feet, armored):
    for side, (z, up) in zip((-1, 1), feet):
        a = hip + np.array([side * 9.0, 0, 0])
        foot = np.array([side * 14.0, 7.0 + up, z])
        knee, foot = joint(a, foot, 20.0, 20.0, (side * 0.4, 0, 1.0))
        plate = PLATE if armored else LEATHER
        m.limb(a, knee, 9.4, 7.4, plate, blend=2)
        m.limb(knee, foot, 7.0, 5.8, plate, blend=2)
        m.ball((foot[0], foot[1] - 2.6, foot[2] + 5.0), (7.4, 4.8, 11.4), PLATE_DARK if armored else LEATHER)
        if armored:
            m.ball(knee + np.array([0, 0.6, 3.4]), (6.6, 6.8, 5.6), PLATE)
            m.ring(knee + np.array([0, -3.4, 0.6]), 6.8, 1.5, TRIM)
            m.ring(foot + np.array([0, 2.4, 0]), 6.0, 1.4, TRIM)
            m.limb(knee + np.array([0, -5.0, 6.8]), foot + np.array([0, 3.0, 5.6]), 1.4, 1.1, TRIM)
        else:
            m.ring(knee + np.array([0, -5.0, 0]), 6.8, 2.2, fur("brown", 0.10, 0.10))


def _king_torso(m, s, armored):
    """O tronco, com a couraça ou o manto de baixo, e o tabardo."""
    body = PLATE if armored else ROBE
    m.ball((0, 3.0, 0), (13.6, 9.4, 10.6), PLATE_DARK if armored else ROBE)
    m.ball((0, 13.0, 0), (12.6, 11.0, 10.2), body, blend=4)
    m.ball((0, 27.0, 0), (20.0 if armored else 19.0, 15.0, 13.6), body, blend=6)
    m.ring((0, 6.6, 0), 12.8, 2.4, LEATHER)
    m.ball((0, 6.6, 13.0), (4.0, 3.4, 2.0), TRIM)
    # Tabardo vermelho, da cintura ao joelho.
    m.box((0, -10.0, 10.8), (6.4, 15.0, 1.6), ROBE, rot=(-4 + s.lean * 0.6 - s.hang * 9.0, 0, 0), round=1.0)
    if armored:
        for side in (-1, 1):
            m.limb((side * 5.8, 4.0, 12.6), (side * 6.2, -24.0, 13.8 - s.lean * 0.2), 1.1, 1.1, TRIM)
            m.limb((side * 14.0, 36.0, 8.0), (0, 27.0, 14.4), 1.9, 2.1, TRIM)
            m.limb((side * 11.4, 0, 3.0), (side * 13.6, -12.0, 4.0), 7.0, 5.4, PLATE, blend=1)
            m.ring((side * 13.6, -12.0, 4.0), 5.0, 1.5, TRIM)
        m.limb((0, 27.0, 14.4), (0, 12.0, 11.4), 2.1, 1.5, TRIM)
        return
    for k in range(-4, 5):
        m.limb((k * 3.2, 2.0, 3.0), (k * 4.6, -16.0 - (k % 2) * 4.0, 5.0), 5.4, 2.0, ROBE, blend=2)
    for side in (-1, 1):
        m.limb((side * 4.0, 38.0, 4.0), (side * 19.0, 33.0, 2.0), 7.0, 7.0, ROBE, blend=3)
    # Bandoleira de couro, do ombro ao cinto.
    m.limb((-15.0, 37.0, 9.0), (-2.0, 24.0, 14.6), 2.4, 2.4, LEATHER)
    m.limb((-2.0, 24.0, 14.6), (11.0, 9.0, 9.6), 2.4, 2.4, LEATHER)
    m.ball((3.6, 17.6, 13.8), (3.0, 3.0, 1.8), TRIM)


def _king_arm(m, side, hand, s, armored, holds):
    """O braço desse lado, do ombro até a mão ou até onde ele alcança, que é o que devolve."""
    shoulder = np.array([side * ((22.0 if armored else 20.0) - s.shrug * 3.0), 33.0 + s.shrug * 6.0, 0])
    stretch = min(s.long, max(1.0, float(np.linalg.norm(hand - shoulder)) / 42.0))
    # Com as duas mãos no cabo, o braço que cruza o peito dobra para a frente dele, e não por dentro.
    across = s.joined * (1.0 - s.shrug)
    elbow, end = joint(shoulder, hand, 21.0 * stretch, 21.0 * stretch, (side * 1.0, -0.4 - across * 0.5, -0.6 + across * 1.1))
    if not armored:
        _bare_arm(m, side, shoulder, elbow, end, holds)
        return end
    m.limb(shoulder, elbow, 8.0, 6.6, PLATE_DARK, blend=2)
    m.limb(elbow, end, 7.0, 5.8, PLATE, blend=1.5)
    m.ball(end, (6.6, 6.4, 6.6), PLATE_DARK)
    m.ball(elbow, 7.4, PLATE)
    m.ball(end + (elbow - end) * 0.30, 7.4, PLATE)
    m.ball(end + (elbow - end) * 0.46, 7.4, TRIM)
    _pauldron(m, side, 37.0 + s.shrug * 5.0)
    return end
