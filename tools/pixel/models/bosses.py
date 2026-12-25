"""O espantalho, a gárgula, a toupeira e o Rei de Ferro. Grandes, com pose de ameaça.
O que muda entre as fases de um chefe é o material, como a armadura e o fogo, nunca a
silhueta dos golpes, para o jogador ler o ataque do mesmo jeito em todas."""

import math
from functools import partial

import numpy as np

from .. import fx, palette
from ..palette import INK
from ..sdf import LIGHT, Material, rotation
from .common import arm, beast_leg, claws, cracked, eyes, figure, flap, fur, gait, inside, joint, squash

TAU = math.tau
MOUTH = Material("red", shift=-0.16, contrast=0.3)
TONGUE = Material("pink", shift=0.02)
FANG = Material("bone", shift=0.3)
CLAW = Material("bone", shift=0.2)
NOSE = Material("nose", gloss=0.9)
GOLD = Material("gold", gloss=0.7, shift=0.03)
STEEL = Material("steel", gloss=0.8, shift=0.02)
IRON = Material("iron", gloss=0.5, shift=0.06)
DARK_IRON = Material("iron", gloss=0.3, shift=-0.10)
WOOD = Material("wood", shift=-0.05)
RED = Material("red", shift=-0.04)
RED_EYE = {"y": "#f27057", "k": "#120d18"}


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


def scarecrow(clip, t, lit=True, aside=False):
    """Espantalho num poste, de chapéu torto. Aceso, tem brasa no chapéu e nas
    mãos. Apagado, solta fumaça. aside diz se ele é visto de lado: a chama é desenhada em
    duas dimensões, e o vento da investida só a deita nessa vista."""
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
    with m.push(tuple(base), (lean, 0, roll)):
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
            elbow, end = joint(shoulder, hand, 26.0, 25.0, (side * 1.0, -0.2, -0.6))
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
        with m.push((0, 114.0 - slump - press * 4.0, 3.0 + dig * 4.0), (-lean * 0.7 + slump + press * 7.0 - hang * 6.0 + hood * 9.0, 0, head_roll)):
            face = SHADED if hood else FACE
            m.ball((0, 0, 0), (11.4, 12.4, 11.0), face)
            m.limb((0, -4.0, 2.0), (0, -9.0, 4.0), 8.6, 5.4, face, blend=2)
            # Cabelo de palha, dos lados e atrás, por baixo da aba.
            for i in range(11):
                a = math.radians(70 + i * 22)
                x, z = math.sin(a), math.cos(a)
                tip = trail(a, 8.0, 5.0) + (x * (15.0 + (i % 2) * 3.0 + hang * 4.0), -7.0 - (i % 3) * 3.0 + hang * 9.0, z * (15.0 + hang * 4.0))
                m.limb((x * 9.0, 6.0, z * 9.0), tip, 2.8, 0.6, STRAW)
            with m.push((0, 10.0 - dig * 4.6 + hang * 10.0 - hood * 3.0, -3.2 + dig * 2.0 + hood * 3.4), (-21 + dig * 6.0 - hang * 6.0 + hood * 4.0, 0, hang * 7.0)):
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
                    m.air(point, partial(fx.wisp, lean=-1.5 * gale), (22.0, 38.0 - hang * 12.0), t)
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


# ------------------------------------------------------------------ gárgula

SKIN = cracked("slate", -0.02, drop=0.2, width=1.1)
SKIN_DARK = Material("slate", shift=-0.14)
HORN = Material("slate", shift=0.16, gloss=0.4)


def _membrane(local, _model, part):
    """Pele da asa: escura junto ao osso, clara na beira e com nervuras."""
    fade = np.clip(local[:, 1] / 26.0, 0.0, 1.0)
    return {}, (-0.17 + 0.24 * fade - 0.09 * (part % 5 == 0)).astype(np.float32)


WING = Material("purple", contrast=0.8, paint=_membrane)
WING_FAR = Material("purple", shift=-0.13, contrast=0.8, paint=_membrane)
# Espinhos das costas, da nuca ao rabo: altura, profundidade e tamanho.
SPIKES = ((46.0, -9.0, 5.0), (38.0, -12.0, 6.4), (29.0, -12.6, 6.8), (20.0, -10.8, 6.0), (11.0, -9.4, 5.2), (3.0, -9.0, 4.4))

WING_STRIPS = 17


def _wing(m, side, root, wrist, tips, skin, claw=(2.0, 10.0, 1.0), deep=-1.0):
    """Asa de morcego: braço, garra, quatro dedos e a membrana recortada entre eles, em
    tiras. O número delas não muda com a pose, para a passagem de uma para outra. claw diz
    para onde a garra do punho aponta, e deep, quanto a membrana entra no corpo, embaixo do
    ombro."""
    root, wrist = np.array(root, float), np.array(wrist, float)
    tips = [np.array(p, float) for p in tips]
    m.limb(root, wrist, 4.6, 3.2, SKIN_DARK)
    m.limb(wrist, wrist + np.array([side, 1.0, 1.0]) * claw, 2.4, 0.5, HORN)
    for tip in tips:
        m.limb(wrist, tip, 2.4, 0.8, SKIN_DARK)
    low = root + np.array([side * 3.0, -22.0, deep])
    panels = [(wrist, wrist, a, b) for a, b in zip(tips, tips[1:])] + [(wrist, root, tips[-1], low)]
    for a0, a1, b0, b1 in panels:
        for k in range(1, WING_STRIPS):
            u = k / WING_STRIPS
            a, b = a0 * (1 - u) + a1 * u, b0 * (1 - u) + b1 * u
            b = b + (a - b) * 0.24 * math.sin(u * math.pi)
            m.limb(a + (b - a) * 0.04, b, 1.8, 1.8, skin, blend=1.6)


# Os chifres, da testa à ponta. De lado eles se curvam para trás, os dois à vista: abertos
# para fora, o de longe parecia o de um unicórnio, e o de perto, um toco.
HORNS = {False: ((5.4, 8.0, 0), (12.6, 12.6, -1.0), (16.4, 19.6, 0), (14.6, 27.0, 2.0)), True: ((6.4, 8.0, 1.0), (10.6, 14.6, -2.0), (13.0, 21.0, -7.6), (12.0, 25.6, -15.6))}


def _gargoyle_head(m, mouth, spent=False, asleep=False, aside=False):
    """spent é o cansaço: a testa cai, a língua sai e o olho vira uma fresta. asleep o fecha."""
    m.ball((0, 0, 0), (11.4, 11.0, 10.8), SKIN)
    m.ball((0, -6.0, 5.4), (8.8, 5.6, 6.8), SKIN, blend=3)
    m.ball((0, -1.4, 11.6), (3.4, 2.8, 2.6), SKIN_DARK, blend=1.5)
    brow = ((1.8, 6.6, 9.6), (9.4, 3.4, 7.4)) if spent else ((1.8, 4.6, 10.0), (9.0, 7.0, 6.6))
    for side in (-1, 1):
        m.limb(*(np.array(point) * (side, 1.0, 1.0) for point in brow), 2.6, 1.8, SKIN, blend=1.5)
        # Chifre curvo para fora e para cima, e a orelha pontuda embaixo.
        points = HORNS[aside]
        for (x0, y0, z0), (x1, y1, z1), r0, r1 in zip(points, points[1:], (4.2, 3.4, 2.4), (3.4, 2.4, 0.5)):
            m.limb((side * x0, y0, z0), (side * x1, y1, z1), r0, r1, HORN)
        m.limb((side * 9.0, 0, -1.0), (side * 20.0, 4.0, -5.0), 3.6, 0.6, SKIN, blend=1.5)
    if mouth:
        m.ball((0, -9.0 - mouth * 0.5, 8.2), (6.2, 1.6 + mouth, 5.0), MOUTH)
        m.ball((0, -11.6 - mouth * 1.5, 6.4), (6.6, 2.4, 6.2), SKIN, blend=1)
        for side in (-1, 1):
            m.limb((side * 4.4, -7.4, 12.0), (side * 4.2, -11.6, 12.4), 1.5, 0.5, FANG)
            m.limb((side * 4.8, -10.6 - mouth * 1.4, 10.6), (side * 5.0, -7.4 - mouth, 11.2), 1.3, 0.4, FANG)
        if spent:
            tip = (1.0, -19.0 - mouth * 1.8, 14.0)
            m.limb((0, -8.6 - mouth, 10.0), (0, -11.4 - mouth * 1.4, 14.4), 3.2, 3.4, TONGUE)
            m.limb((0, -11.4 - mouth * 1.4, 14.4), tip, 3.4, 2.6, TONGUE, blend=1)
    else:
        m.stamp((0, -8.6, 12.0), ["k.......k", ".kkkkkkk."], {"k": INK}, depth=8)
        for side in (-1, 1):
            m.limb((side * 4.6, -9.4, 11.0), (side * 5.0, -5.0, 11.8), 1.4, 0.4, FANG)
    if asleep:
        eyes(m, 5.6, 1.6, 10.0, "asleep", RED_EYE, spread=0.36, depth=8)
    elif spent:
        for side in (-1, 1):
            m.stamp((side * 5.6, 0.8, 10.4), DROOPING if side < 0 else [row[::-1] for row in DROOPING], RED_EYE, (side * 0.36, 0.05, 1), depth=8)
    else:
        eyes(m, 5.6, 1.6, 10.0, "fierce", RED_EYE, spread=0.36, depth=8)


# O olho de quem não aguenta mais: a pálpebra e, embaixo dela, a fresta acesa.
DROOPING = ("..kkk", "kkkkk", "kyyy.")
# Graus que cada asa vem para a frente na vista de lado, a de perto e a de longe. De quina, a de
# longe era um mastro nas costas no mergulho e uma orelha comprida no voo. Na pousada ela se
# dobra para trás, junto da de perto.
SWEEPS = {"perch": (20.0, -85.0), "land": (38.0, -100.0), "fly": (12.8, 32.0), "windup": (15.2, 38.0), "dive": (24.8, 62.0)}
# A batida de asa do voo: o t em que as asas estão no alto e em que chegam embaixo. A descida
# leva quatro dos dez quadros, e a subida, seis.
STROKE_TOP, STROKE_END = 0.36, 0.74
# Do ombro ao punho e do punho a cada ponta de dedo: o comprimento, o ângulo no meio da batida
# e quanto ele muda até cada fim dela, em graus. Os dedos de dentro giram menos, para as duas
# asas não se cruzarem embaixo.
FLY_ARM = (36.0, 17.0, 31.0)
FLY_FINGERS = ((48.0, -8.0, 43.0), (49.0, -40.0, 35.0), (51.0, -67.0, 25.0), (56.0, -91.0, 14.0))


def _stroke(t):
    """Onde a asa está na batida, de 1, no alto, a -1, embaixo, e quanto ela se dobra, de 0
    a 1. Só a subida é dobrada: aberta, a asa empurra o ar, e fechada, passa por ele."""
    t = (t - STROKE_TOP) % 1.0
    down = STROKE_END - STROKE_TOP
    if t < down:
        return math.cos(math.pi * t / down), 0.0
    up = (t - down) / (1.0 - down)
    return -math.cos(math.pi * up), math.sin(math.pi * up)


def _flying_wing(side, t):
    """O punho e as pontas da asa no voo, a partir do ombro. O braço puxa, e a mão chega um
    quadro depois dele: fica para cima na descida e pende na subida."""
    (beat, fold), late = _stroke(t), _stroke(t - 0.10)[0]
    # Descendo, a asa vai também para a frente.
    ahead = -8.0 + 6.0 * math.sin((t - STROKE_TOP) * TAU)

    def reach(length, middle, swing, share, shut, back):
        angle = math.radians(middle + swing * share)
        return np.array([side * math.cos(angle) * length * shut, math.sin(angle) * length * shut, back])

    wrist = reach(*FLY_ARM, beat, 1.0 - 0.14 * fold, ahead)
    points = [wrist]
    for i, (length, middle, swing) in enumerate(FLY_FINGERS):
        # Dobrada, a mão cai, e os dedos se juntam.
        middle -= fold * (25.0 - i * 5.0)
        points.append(wrist + reach(length, middle, swing, late, 1.0 - 0.10 * fold, -5.0 + i * 1.4))
    return points


def gargoyle(clip, t, aside=False, unfurl=0.0):
    """Demônio de pedra musculoso, de asas largas. aside diz que ele é visto de lado, e unfurl,
    de 0 a 1, quanto as asas largadas já se ergueram no meio de uma passagem."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.12)
    mouth, nod, grip, neck = 1.0, 0.0, (0, -0.5, 0.9) if aside else (0, -0.8, 0.6), (0, 51.0, 6.0)
    tilt = 0.0
    if clip == "fly":
        # As asas que descem jogam o corpo para cima. As mãos, as pernas, a cabeça e o rabo
        # ficam para trás e chegam depois.
        rise, wave = -_stroke(t - 0.08)[0], -_stroke(t - 0.24)[0]
        drag = wave - rise
        mouth, nod = 1.0 + max(0.0, rise) * 0.7, drag * 2.6
        # No ar ela se deita, com as pernas para trás. De frente e de costas se inclina
        # menos, para o peito e as pernas continuarem à vista.
        if aside:
            lean, trail, hip, (x, y, z) = 36.0, 74.0, np.array([0, 46.0, -12.0]), (30.0, 53.0, 36.0)
            feet = [(-10.0, -41.0 + drag * 2.0, 1.0), (10.0, -36.0 + drag * 3.0, 8.0)]
        else:
            lean, trail, hip, (x, y, z) = 18.0, 34.0, np.array([0, 43.0, -4.0]), (29.0, 48.0, 22.0)
            feet = [(-11.0, -34.0 + drag * 2.0, 0.0), (11.0, -38.0 + drag * 3.0, 4.0)]
        lean, trail, hip = lean - rise * 3.0, trail - drag * 5.0, hip + (0, rise * 5.0, 0)
        left, right = ((side * x, y + wave * 4.0, z) for side in (-1, 1))
        feet = [hip + foot for foot in feet]
    elif clip == "perch":
        # Agachado, com as mãos nos joelhos e as asas fechadas.
        flap, lean, hip, mouth, nod, trail = -1.0, 26.0, np.array([0, 23.0, -4.0]), 0.0, -6.0, 0.0
        left, right = (-18.0, 25.0 + wave * 0.6, 20.0), (18.0, 25.0 + wave * 0.6, 20.0)
        feet = [(-15.0, 0, 6.0), (15.0, 0, 6.0)]
    elif clip == "land":
        # Exausta, com as mãos no chão: as costas sobem e descem com o fôlego, e a cabeça
        # pende entre os ombros, um pouco atrasada.
        late = math.sin(turn - 1.2)
        lean, hip, trail, neck = 54.0 - wave * 2.6, np.array([0, 19.0 + wave * 0.8, -12.0]), 0.0, (0, 46.6, 14.0)
        mouth, nod, grip, tilt = 2.6 + late * 0.8, 6.0 - late * 4.0, (0, -0.3, 1.0), 5.0
        left, right = (-26.0, 5.0, 19.0), (25.0, 5.0, 14.0)
        feet = [(-16.0, 0, 0), (16.0, 0, 3.0)]
    elif clip == "windup":
        flap, lean, mouth, grip, trail = 1.1 + wave * 0.12, -12.0, 3.0, (0, 1.0, 0.7), 0.0
        hip, left, right = np.array([0, 40.0 - wave * 1.6, 0]), (-34.0, 92.0 + wave, 12.0), (34.0, 92.0 + wave, 12.0)
        feet = [(-12.0, 12.0, 4.0), (12.0, 9.0, 8.0)]
    elif clip == "dive":
        flap, lean, mouth, grip, hip, trail = 0.8 + wave * 0.12, 66.0, 3.4, (0, -0.4, 1.0), np.array([0, 44.0, -20.0]), 0.0
        left, right = (-25.0, 24.0, 56.0), (25.0, 24.0, 56.0)
        feet = [(-9.0, 22.0, -50.0), (9.0, 18.0, -46.0)]
    elif clip == "reel":
        # O golpe que a derrota: o peito abre, e as asas sobem.
        flap, lean, mouth, grip, hip, trail = 1.2, -24.0, 3.2, (0, 1.0, 0.4), np.array([0, 33.0, -2.0]), 0.0
        left, right = (-44.0, 76.0, 8.0), (44.0, 76.0, 8.0)
        feet = [(-15.0, 0, 4.0), (15.0, 0, 9.0)]
    elif clip == "fallen":
        # De bruços, com as asas abertas no chão.
        lean, mouth, nod, grip, hip, trail = 77.0, 1.6, 6.0, (0, -0.2, 1.0), np.array([0, 13.0, -16.0]), 0.0
        left, right = (-36.0, 5.0, 34.0), (36.0, 5.0, 30.0)
        feet = [(-19.0, 0, -42.0), (19.0, 0, -46.0)]
    # As pernas giram em volta da bacia, com os pés junto.
    with m.push(tuple(hip), (trail, 0, 0)):
        for side, foot in zip((-1, 1), feet):
            beast_leg(m, side, (side * 8.0, 0, 0), np.array(foot) - hip, SKIN, SKIN_DARK, SKIN, CLAW, r=9.4, upper=18.0, lower=16.0)
    turned = (lean, 0, 0)
    with m.push(tuple(hip), turned):
        m.ball((0, 2.0, 0), (12.0, 9.4, 9.6), SKIN)
        m.ball((0, 13.0, 0), (12.4, 12.0, 9.6), SKIN, blend=5)
        m.ball((0, 30.0, -1.0), (20.0, 14.4, 12.6), SKIN, blend=8)
        m.ball((0, 41.0, -3.0), (15.0, 8.0, 9.4), SKIN, blend=5)
        for side in (-1, 1):
            m.ball((side * 8.6, 29.0, 9.0), (9.6, 7.0, 4.6), SKIN, rot=(0, 0, side * -18), blend=1.5)
            for y in (6.0, 12.4, 18.6):
                m.ball((side * 4.2, y, 8.4), (4.4, 3.4, 2.8), SKIN, blend=1)
            # Omoplata, de onde sai a asa.
            m.ball((side * 9.4, 33.0, -9.0), (7.0, 9.0, 5.4), SKIN, rot=(0, 0, side * 24), blend=2)
        for y, z, size in SPIKES:
            m.limb((0, y, z), (0, y + size * 0.5, z - size * 1.5), size * 0.72, 0.6, HORN, blend=0.8)
        # Rabo com ponta de lança.
        points = [(0, 1.0, -8.0), (4.0, -7.0, -20.0), (15.0 + wave * 3, -9.0, -26.0), (27.0 + wave * 5, -1.0, -24.0), (34.0 + wave * 5, 6.0, -22.0)]
        if clip == "land":
            # Caído no chão, atrás dela.
            points[1:] = (inside(point, hip, turned) for point in ((3.0, 7.0, -29.0), (12.0, 3.0, -36.0), (23.0, 2.6, -34.0), (31.0, 2.0, -27.0)))
        for a, b, r in zip(points, points[1:-1], (4.8, 3.6, 2.6)):
            m.limb(a, b, r, r * 0.74, SKIN, blend=1)
        m.limb(points[-2], points[-1], 4.6, 0.6, SKIN_DARK)
        for hand, side in ((left, -1), (right, 1)):
            shoulder = np.array([side * 20.0, 34.0, -1.0])
            m.ball(shoulder, (9.6, 9.8, 9.6), SKIN, blend=3)
            elbow, wrist = joint(shoulder, inside(hand, hip, turned), 19.0, 18.0, (side * 1.0, -0.3, -0.7))
            m.limb(shoulder, elbow, 8.0, 6.2, SKIN, blend=2)
            m.limb(elbow, wrist, 7.2, 5.0, SKIN, blend=2)
            way = inside(grip, (0, 0, 0), turned)
            m.ball(wrist + way * 2.0, (6.2, 6.0, 6.0), SKIN_DARK, blend=1)
            claws(m, wrist + way * 5.0, way, (1, 0, 0), CLAW, gap=3.1, reach=8.0, r=1.7)
            # Asas: fechadas atrás do corpo ou abertas.
            root = (side * 9.0, 37.0, -9.0)
            if clip == "perch":
                wrist = (side * 27.0, 70.0, -20.0)
                tips = [(side * 46.0, 22.0, -18.0), (side * 43.0, 7.0, -18.0), (side * 36.0, -5.0, -18.0), (side * 24.0, -14.0, -17.0)]
            elif clip == "land":
                # Largadas dos dois lados, com as pontas arrastadas no chão. Mais abertas, elas
                # prometiam o golpe a quem ainda não alcança o corpo.
                draped = ((36.0, 41.0 + wave * 1.6, -18.0), (50.0, 2.0, -27.0), (51.0, 1.0, -9.0), (46.0, 1.0, 5.0), (37.0, 1.0, 13.0))
                high = hip + rotation(*turned) @ root
                wrist, *tips = (
                    inside(np.array(point) * (side, 1.0, 1.0) * (1.0 - unfurl) + (high + reach) * unfurl, hip, turned)
                    for point, reach in zip(draped, _flying_wing(side, STROKE_TOP))
                )
            elif clip == "dive":
                # O corpo deita, e as asas seguem para o alto, em V.
                wrist = (side * 30.0, 34.0, -48.0 - flap * 6.0)
                tips = [(side * 72.0, 44.0, -82.0 - flap * 10.0), (side * 70.0, 22.0, -62.0 - flap * 8.0), (side * 56.0, 8.0, -44.0), (side * 34.0, 0, -26.0)]
            elif clip == "fallen":
                wrist, *tips = (
                    inside(point, hip, turned)
                    for point in ((side * 44.0, 21.0, 4.0), (side * 90.0, 3.0, -14.0), (side * 88.0, 2.0, 8.0), (side * 74.0, 2.0, 26.0), (side * 50.0, 2.0, 34.0))
                )
            elif clip == "fly":
                wrist, *tips = (np.array(root) + point for point in _flying_wing(side, t))
            else:
                wrist = (side * 38.0, 58.0 + flap * 14.0, -16.0)
                tips = [(side * 85.0, 60.0 + flap * 24.0, -22.0), (side * 78.0, 30.0 + flap * 19.0, -21.0), (side * 60.0, 12.0 + flap * 12.0, -19.0), (side * 38.0, 2.0 + flap * 6.0, -17.0)]
            skin = WING
            if clip in SWEEPS:
                # Deitado o corpo, as asas seguem batendo de pé.
                upright = rotation(6.0 - lean) if clip == "fly" else np.eye(3)
                if aside:
                    sweep, flying = (SWEEPS[each][side > 0] for each in (clip, "fly"))
                    ahead = rotation(0, -sweep - (flying - sweep) * unfurl)
                    upright = rotation(*turned).T @ ahead @ rotation(*turned) @ upright
                    skin = WING_FAR if side > 0 else WING
                wrist, *tips = (np.array(root) + upright @ (np.array(point) - np.array(root)) for point in (wrist, *tips))
            if clip == "land":
                _wing(m, side, root, wrist, tips, skin, inside((side * 5.0, 9.0, 0), (0, 0, 0), turned) * (side, 1.0, 1.0), 6.0)
            else:
                _wing(m, side, root, wrist, tips, skin)
        with m.push(neck, (-lean * 0.9 - 4.0 + nod, 0, tilt)):
            _gargoyle_head(m, mouth, clip == "land", clip == "fallen", aside)
    m.pop()
    return m


# ------------------------------------------------------------------ toupeira

MOLE = fur("castle_wall", -0.12, 0.05, 0.9)
MOLE_BELLY = fur("castle_wall", 0.02, 0.05, 0.8)
PIT = Material("mine_wall", shift=-0.4, contrast=0.2)
MOLE_EYE = ["kkkkkk", "krrrrk", "krwrrk", "krrrrk", ".kkkk."]
MOLE_SKIN = Material("pink", shift=0.04)
HELMET = Material("gold", gloss=0.8, shift=0.05)
UNLIT = Material("tan", shift=-0.2, gloss=0.6)
LAMP = Material("bone", glow=0.95)


def _spiral(hot):
    def paint(local, _model, _part):
        x, y, z = local.T
        groove = (np.arctan2(x, z) / TAU * 5.0 + y * 0.9) % 5.0 < 1.7
        return {}, np.where(groove, -0.22, 0.04).astype(np.float32)

    return Material("fire" if hot else "steel", shift=0.06, gloss=0.8, paint=paint)


DRILL, HOT_DRILL = _spiral(False), _spiral(True)
DIRT = Material("mine_wall", shift=0.12, contrast=1.1)
CRUST = Material("mine_floor", shift=0.16, contrast=1.1)
# Raio do buraco por onde ela entra e sai.
HOLE = 31.0


def drill(m, at, rot, length, hot, spin):
    with m.push(at, rot):
        m.cylinder((0, length / 2, 0), 6.4, length / 2, HOT_DRILL if hot else DRILL, top=0.7, rot=(0, spin, 0), round=0.4)
        m.ring((0, 0.6, 0), 6.2, 1.8, GOLD)


def _slab(m, size, material, rng):
    """Placa de chão quebrada, mais larga que alta."""
    m.stone((0, 0, 0), (size * 1.2, size * 0.5, size), material, (rng.uniform(-12, 12), rng.uniform(0, 360), 0))


def _rim(m, rise, seed=5):
    """A beira do buraco: placas erguidas para fora, com terra entre elas."""
    rng = np.random.default_rng(seed)
    for i in range(12):
        a = (i + rng.uniform(-0.25, 0.25)) / 12 * TAU
        far, size = HOLE + rng.uniform(3.0, 6.5), rng.uniform(6.0, 9.0)
        with m.push((math.sin(a) * far, -9.0 + rise * rng.uniform(9.5, 12.5), math.cos(a) * far), (0, math.degrees(a), 0)):
            with m.push(rot=(-rng.uniform(16, 44) * rise, 0, rng.uniform(-14, 14))):
                _slab(m, size, CRUST if i % 3 else DIRT, rng)
        a += rng.uniform(0.2, 0.3)
        far = HOLE + rng.uniform(4.0, 13.0)
        m.ball((math.sin(a) * far, -4.0 + rise * 4.6, math.cos(a) * far), rng.uniform(2.4, 4.4), DIRT)


def _pit(m, rise):
    """O buraco: a parede de terra do fundo e o escuro lá embaixo."""
    m.hole = HOLE * 1.24
    m.ring((0, -8.0, 0), HOLE + 5.0, 8.0, DIRT)
    m.cylinder((0, -15.0, 0), HOLE + 3.0, 1.0, PIT)
    _rim(m, rise)


def _heap(m, wide, high, t, seed=9):
    """Monte de terra que ferve: as placas nascem no alto, escorregam pelo
    lado e somem no chão. O fim emenda no começo."""
    rng = np.random.default_rng(seed)
    deep = wide * 0.80
    m.ball((0, 0, 0), (wide * 0.92, high * 0.92, deep * 0.92), DIRT)
    columns, rows = 11, 3
    for column in range(columns):
        turn = (column + rng.uniform(-0.2, 0.2)) / columns * TAU
        phase, size, twist, shape = rng.uniform(0, 1), rng.uniform(7.0, 10.0), rng.uniform(-14, 14), rng.integers(1000)
        for row in range(rows):
            # Cada placa anda até o lugar da seguinte, que é igual a ela.
            along = (row + (phase + t) % 1.0) / rows
            slope = math.radians(12 + 92 * along)
            at = (wide * math.sin(slope) * math.sin(turn), high * math.cos(slope), deep * math.sin(slope) * math.cos(turn))
            with m.push(at, (math.degrees(slope), math.degrees(turn), 0)), m.push(rot=(twist, twist * 3, twist)):
                _slab(m, size * min(1.0, along * 5.0), CRUST if column % 3 else DIRT, np.random.default_rng(shape))


def mole(clip, t):
    """Toupeira de capacete com broca no focinho. Entra e sai do chão girando,
    como a broca: burst sobe do buraco, dig espera meio enterrada e sink desce
    até sumir."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.24)
    lean, roll, mood, hot, depth, spin, look, aim = 4.0, 0.0, "glare", False, 0.0, 0.0, 0.0, 0.0
    left, right = (-27.0, 20.0, 12.0), (27.0, 20.0, 12.0)
    if clip == "idle":
        left, right = (-27.0, 20.0 + wave, 12.0), (27.0, 20.0 + wave, 12.0)
    elif clip == "cling":
        left, right, lean = (-29.0, 69.0 + wave * 2, 10.0), (29.0, 69.0 + wave * 2, 10.0), -10.0
    elif clip == "burst":
        reach = np.interp(t, (0, 0.5, 1), (8, 34, 27))
        left, right, lean, hot = (-reach, 76.0, 4.0), (reach, 76.0, 4.0), -10.0, True
        depth = np.interp(t, (0, 0.34, 0.6, 1), (58, 8, -13, 26))
        spin, look = 300.0 * max(0.0, 1 - t / 0.5), -74.0 * max(0.0, 1 - max(0.0, t - 0.4) / 0.4)
        # A broca desce do alto de uma vez. Apontada para quem olha, ela era um disco laranja.
        aim = np.interp(t, (0.34, 0.5, 0.667, 0.83), (0.0, 50.0, -24.0, 0.0))
    elif clip == "dig":
        left, right, lean, depth = (-26.0, 74.0 + wave * 5, 14.0), (26.0, 74.0 - wave * 5, 14.0), 0.0, 26.0
    elif clip == "sink":
        reach = np.interp(t, (0, 0.5, 1), (27, 24, 6))
        left, right, lean = (-reach, 76.0, 4.0), (reach, 76.0, 4.0), 6.0
        depth, spin = np.interp(t, (0, 0.2, 1), (0, 14, 92)), np.interp(t, (0, 1 / 3, 1), (0, 360, 720))
    elif clip == "dizzy":
        left, right, lean, roll, mood, depth = (-25.0, 18.0, 16.0), (25.0, 18.0, 16.0), 14.0, 8.0 + wave * 5, "spiral", 9.0
    elif clip == "rest":
        # Dorme sentada, com o queixo no peito, a broca no chão e a lanterna apagada.
        left, right, lean, mood = (-25.0, 11.0, 15.0), (23.0, 11.0, 17.0), 16.0 + wave * 1.2, "asleep"
        roll, look, depth = 5.0, 17.0, 5.0 + wave * 0.8
    elif clip == "reel":
        # O golpe que a derrota: os braços voam, e a broca aponta para o alto.
        left, right, lean, mood, look = (-40.0, 66.0, 2.0), (40.0, 66.0, 2.0), -20.0, "pain", -30.0
    elif clip == "fallen":
        # De costas no chão, com os pés para cima.
        left, right, lean, mood, look, depth = (-42.0, 12.0, -6.0), (42.0, 12.0, -6.0), -64.0, "spiral", -20.0, 3.0
    if clip in ("burst", "dig", "sink"):
        _pit(m, 1.0 if clip == "dig" else np.interp(t, (0, 0.3), (0.6, 1.0)))
        if clip == "sink" and t > 0.55:
            _heap(m, 30.0, 17.0 * (t - 0.55) / 0.45, 0.0)
    with m.push((0, -depth, 0), (0, spin, 0)):
        _mole_body(m, clip, (left, right), (lean, roll, look, aim), mood, hot, t)
    m.pop()
    return m


def _mole_body(m, clip, hands, lean, mood, hot, t):
    lean, roll, look, aim = lean
    if clip in ("dizzy", "reel", "fallen"):
        up = 9.0 if clip == "fallen" else 0.0
        for side in (-1, 1):
            m.limb((side * 13.0, 18.0, 6.0), (side * 18.0, 15.0 + up, 20.0), 7.0, 5.4, MOLE, blend=2)
            m.ball((side * 18.0, 17.0 + up * 1.2, 25.0), (5.6, 7.4, 3.6), MOLE_SKIN)
    else:
        up = 9.0 if clip == "cling" else 0.0
        for side in (-1, 1):
            m.limb((side * 11.0, 14.0, 0), (side * 13.0, 6.0 - up * 0.4, 0), 7.4, 5.6, MOLE, blend=2)
            m.ball((side * 13.4, 3.4 - up * 0.4, 5.0), (7.0, 3.4, 9.0), MOLE_SKIN)
            for k in (-1, 0, 1):
                m.limb((side * 13.4 + k * 4.0, 3.0 - up * 0.4, 12.0), (side * 13.4 + k * 4.6, 1.6 - up * 0.4, 16.0), 1.6, 0.5, CLAW)
    with m.push((0, 16.0, 0), (lean, 0, roll)):
        m.ball((0, 11.0, 0), (24.0, 22.0, 19.0), MOLE)
        m.ball((0, 9.0, 11.0), (14.0, 14.0, 10.0), MOLE_BELLY, blend=2)
        m.ball((0, 30.0, 1.0), (17.0, 15.0, 14.6), MOLE, blend=8)
        for hand, side in zip(hands, (-1, 1)):
            local = np.array(hand, float) - np.array([0, 16.0, 0])
            end = arm(m, (side * 17.0, 25.0, 1.0), local, 17.0, 16.0, 9.0, MOLE, (side * 0.7, -1.0, -0.2), r2=6.8, blend=4.0)
            # Mão de pá: palma chata, quatro dedos e uma garra em cada um.
            way = 1.0 if hand[1] > 40 else -0.8
            m.ball(end + np.array([0, 0, 2.0]), (10.4, 8.4, 5.0), MOLE_SKIN)
            for k in (-1.5, -0.5, 0.5, 1.5):
                tip = end + np.array([k * 5.4, way * (8.6 - abs(k) * 1.4), 4.4])
                m.limb(end + np.array([k * 4.0, 0, 3.4]), tip, 2.9, 2.7, MOLE_SKIN, blend=0.7)
                m.limb(tip + np.array([0, way * 1.4, 0.6]), tip + np.array([k * 0.9, way * 9.0, 2.4]), 2.1, 0.5, CLAW)
        with m.push((0, 35.0, 5.0), (-lean * 0.8 - 6.0 + look, 0, 0)):
            m.ball((0, -1.0, 2.0), (16.0, 12.4, 13.0), MOLE, blend=4)
            m.ball((0, -5.0, 12.4), (8.6, 6.2, 6.6), MOLE_SKIN, blend=1)
            drill(m, (0, -6.0, 17.0), ((130 if clip == "dizzy" else 116) - aim, 0, 0), 25.0, hot, t * 360.0)
            for side in (-1, 1):
                m.limb((side * 3.0, 4.6, 13.4), (side * 12.0, 6.0, 9.0), 2.6, 1.8, MOLE, blend=1.5)
            if mood == "glare":
                for side in (-1, 1):
                    m.stamp((side * 8.4, 0.4, 13.4), MOLE_EYE, {"k": INK, "r": "#d43d40", "w": "#ffae86"}, (side * 0.4, 0.05, 1), depth=9)
            else:
                eyes(m, 8.4, 0.4, 13.4, mood, {"k": "#f27057"}, spread=0.4, depth=9)
            # Capacete de mina com a lanterna na frente.
            with m.push((0, 9.6, -2.0), (-14, 0, 0)):
                m.ball((0, 2.6, 0), (16.4, 12.0, 15.6), HELMET)
                m.cylinder((0, 0, 0.8), 18.4, 1.5, HELMET, round=1.3)
                m.limb((0, 13.6, -12.0), (0, 14.4, 7.0), 2.6, 2.6, HELMET, blend=2)
                m.cylinder((0, 7.0, 14.0), 5.4, 2.6, IRON, rot=(84, 0, 0), round=0.8)
                m.cylinder((0, 7.2, 16.4), 3.9, 1.0, UNLIT if mood == "asleep" else LAMP, rot=(84, 0, 0))


def mound(clip, t):
    """O monte que corre debaixo do chão, com a ponta da broca de fora. No aviso, ele incha
    e a broca sobe em brasa. Ela sai pela beira, inclinada: o monte para embaixo do Giorgino,
    e no meio dele a ponta parecia um chifre na cabeça de quem está em cima."""
    m = figure(1.24)
    m.hole = 0.0
    warn = clip == "warn"
    swell = math.sin(t * TAU) * 0.8 if warn else 0.0
    high = (19.0 if warn else 15.0) + swell
    _heap(m, 29.0 if warn else 27.0, high, t)
    drill(m, (18.0 if warn else 17.0, high - (8.0 if warn else 12.0), 5.0), (0, 0, -30), 25.0, warn, t * 144.0)
    m.pop()
    return m


def furrow(seed, t):
    """Terra revirada por onde o monte passou, que afunda até sumir."""
    rng = np.random.default_rng(seed)
    m = figure(1.24)
    m.hole = 0.0
    for i in range(10):
        a, far = i * 2.4, math.sqrt((i + 0.5) / 10)
        size = rng.uniform(3.2, 6.0)
        # O que está na beira afunda primeiro.
        low = size * (0.35 - 1.5 * max(0.0, t * 1.5 - 0.5 * (1 - far)))
        with m.push((math.cos(a) * far * 17.0, low, math.sin(a) * far * 12.0), tuple(rng.uniform(-24, 24, 3))):
            _slab(m, size, CRUST if i % 3 else DIRT, rng)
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


def _hammer(m, hand, toward, heat, world=np.eye(3)):
    """Martelo de guerra: cabo de madeira, cabeça de ferro com cinta de ouro, em brasa se
    heat não é zero. world é o mundo visto de dentro do tronco, para o martelo largado
    assentar no chão. Devolve onde fica a cabeça, de onde sai a luz da brasa."""
    toward = np.array(toward, float)
    toward /= np.linalg.norm(toward)
    hand = np.array(hand, float)
    head = hand + toward * 38.0
    m.limb(hand - toward * 22.0, head, 2.5, 2.5, WOOD)
    m.ball(hand - toward * 23.0, 4.0, STEEL)
    x, y, z = world.T @ toward
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, y))))
    with m.push(tuple(head), world @ rotation(0, math.degrees(math.atan2(x, z)))), m.push(rot=(pitch, 0, 0)):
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


def king(clip, t, aside=False, armored=True, ember=None):
    """Rei de Ferro com o martelo. Sem armadura, é um velho forte de barba branca. aside diz
    que ele é visto de lado, e ember, de 1 a 0, quanto o martelo ainda está em brasa no meio
    de uma passagem."""
    turn = t * TAU
    wave = math.sin(turn)
    m = figure(1.0)
    (lz, ll), (rz, rl), bounce, sway = gait(t, 14.0, 5.0) if clip == "walk" else ((-3.0, 0), (4.0, 0), 0, 0)
    lean, twist, drop, bow, mood, heat = 4.0, 0.0, 0.0, 0.0, "glare", 0.0
    # A mão direita dele, à esquerda da tela, segura o martelo.
    right, toward = (-37.0, 50.0, 15.0), (-0.06, -0.97, 0.22)
    left = (33.0, 41.0, 8.0)
    cape, lag, hang = 0.3 + wave * 0.2, 0.0, 0.0
    # Onde o martelo está, se ele o largou, quanto a coroa está torta e o ponto do chão que o
    # martelo raspa.
    dropped, askew, scrape = None, 0.0, None
    if clip == "walk":
        right, left = (-37.0, 51.0 + bounce, 15.0 + sway * 4), (33.0, 42.0, 8.0 + sway * 13)
        twist = sway * 5
        if aside:
            # Pendurada ao lado da perna, a cabeça do martelo tapava os dois pés.
            right, toward = (-35.0, 54.0 + bounce, 21.0 + sway * 3), (-0.04, -0.48, 0.87)
    elif clip == "slam_windup":
        right, toward, left = (-12.0, 113.0 + wave, -4.0), (-0.72, 0.42, -0.55), (11.0, 108.0 + wave, 6.0)
        lean, heat, cape = -12.0, 1.0, 0.8
    elif clip == "slam":
        # No choque, os joelhos dobram, o tronco afunda e o martelo entra no chão, em brasa,
        # que esfria até o fim. No rebote, tudo sobe, a capa por último.
        press, hang = squash(t), flap(t)
        dig, loose = max(0.0, press), max(0.0, -press)
        lift = loose * 4.0 - dig * 6.0
        right, toward, left = (-10.0, 44.0 + lift, 38.0), (0.0, -0.72 + loose * 0.10, 0.69), (9.0, 52.0 + lift, 33.0)
        lean, drop, bow, heat = 32.0 + dig * 5.0 - loose * 3.0, 10.0 + dig * 5.0 - loose * 3.2, press * 3.0, 1.0 - t
        lz, rz, cape = 13.0, -14.0, 0.8 + hang * 1.8
        lag = 0.8 + flap(max(0.0, t - 0.1)) * 1.8 - cape
        if press > 0.3:
            # O que está debaixo do chão não aparece.
            m.hole = 0.0
    elif clip == "charge_windup":
        # Baixo, com o martelo atrás, de cabeça no chão, que ele arrasta sem parar: a mão vai
        # e volta, e a raspada solta faíscas.
        right, toward = np.array([-38.0, 31.0, -17.0 - wave * 2.6]), np.array([-0.42, -0.46, -0.78])
        left, lean, twist = (4.0, 50.0, 34.0), 24.0, -20.0
        drop, lz, rz, heat = 12.0 - wave, -15.0, 15.0, 1.0
        scrape = right + toward / np.linalg.norm(toward) * 38.0 + (0, -13.6, 0)
    elif clip == "charge":
        right, toward, left, lean = (-26.0, 58.0, 30.0), (0.46, 0.20, 0.86), (14.0, 58.0, 36.0), 30.0
        (lz, ll), (rz, rl), bounce, _s = gait(t, 20.0, 9.0)
        # O martelo sai do aviso em brasa e assim fere.
        drop, cape, heat = 4.0, 2.4 + wave * 0.4, 1.0
    elif clip == "recover":
        # Apoiado no cabo, com o martelo no chão.
        right, toward, left, lean, mood = (-8.0, 56.0 + wave, 30.0), (0.0, -1.0, 0.04), (7.0, 60.0 + wave, 29.0), 24.0, "tired"
        drop = 5.0 + wave
    elif clip == "kneel":
        # Um joelho e uma mão no chão, a outra mão no joelho, a barba no peito, a coroa torta
        # e o martelo tombado ao lado. Os ombros arfam, e a cabeça vai um pouco atrasada.
        right, left, mood = (-28.0, 11.0, 24.0), (17.0, 33.0, 23.0), "tired"
        lean, twist, drop, bow = 41.0 - wave * 3.0, -9.0, 18.0 - wave * 1.5, 21.0 - math.sin(turn - 1.0) * 3.0
        lz, rz, cape, askew = -24.0, 14.0, 0.2, 13.0
        dropped, toward = ((-22.0, 5.4, 12.0), (-0.10, 0.15, 0.98)) if aside else ((-41.0, 5.4, -8.0), (-0.48, 0.15, 0.87))
    elif clip == "reel":
        # O golpe que o derrota: um passo para trás, de braços abertos.
        right, toward, left, lean, mood = (-46.0, 84.0, -4.0), (-0.55, 0.72, -0.40), (44.0, 80.0, -2.0), -18.0, "tired"
        drop, bow, cape, lz, rz = 3.0, -16.0, 1.6, -13.0, 9.0
    elif clip == "fallen":
        # De joelhos, com as mãos no chão e o martelo largado.
        right, toward, left, lean, mood = (-31.0, 9.0, 24.0), (-0.45, -0.04, 0.88), (27.0, 6.0, 25.0), 38.0, "tired"
        drop, bow, cape, lz, rz, askew = 22.0, 20.0, 0.6, -20.0, -23.0, 17.0
    heat = heat if ember is None else ember
    hip = np.array([0, 44.0 - drop + bounce * 1.8, 0])
    for side, z, up in ((-1, lz, ll), (1, rz, rl)):
        a = hip + np.array([side * 9.0, 0, 0])
        foot = np.array([side * 14.0, 7.0 + up, z])
        knee, foot = joint(a, foot, 20.0, 20.0, (side * 0.4, 0, 1.0))
        upper = PLATE if armored else LEATHER
        m.limb(a, knee, 9.4, 7.4, upper, blend=2)
        m.limb(knee, foot, 7.0, 5.8, PLATE if armored else LEATHER, blend=2)
        m.ball((foot[0], foot[1] - 2.6, foot[2] + 5.0), (7.4, 4.8, 11.4), PLATE_DARK if armored else LEATHER)
        if armored:
            m.ball(knee + np.array([0, 0.6, 3.4]), (6.6, 6.8, 5.6), PLATE)
            m.ring(knee + np.array([0, -3.4, 0.6]), 6.8, 1.5, TRIM)
            m.ring(foot + np.array([0, 2.4, 0]), 6.0, 1.4, TRIM)
            m.limb(knee + np.array([0, -5.0, 6.8]), foot + np.array([0, 3.0, 5.6]), 1.4, 1.1, TRIM)
        else:
            m.ring(knee + np.array([0, -5.0, 0]), 6.8, 2.2, fur("brown", 0.10, 0.10))
    turned = (lean, twist, 0)
    with m.push(tuple(hip), turned):
        _cape(m, turn, cape, cape + lag, armored)
        body = PLATE if armored else ROBE
        m.ball((0, 3.0, 0), (13.6, 9.4, 10.6), PLATE_DARK if armored else ROBE)
        m.ball((0, 13.0, 0), (12.6, 11.0, 10.2), body, blend=4)
        m.ball((0, 27.0, 0), (20.0 if armored else 19.0, 15.0, 13.6), body, blend=6)
        m.ring((0, 6.6, 0), 12.8, 2.4, LEATHER)
        m.ball((0, 6.6, 13.0), (4.0, 3.4, 2.0), TRIM)
        # Tabardo vermelho, da cintura ao joelho.
        m.box((0, -10.0, 10.8), (6.4, 15.0, 1.6), ROBE, rot=(-4 + lean * 0.6 - hang * 9.0, 0, 0), round=1.0)
        if armored:
            for side in (-1, 1):
                m.limb((side * 5.8, 4.0, 12.6), (side * 6.2, -24.0, 13.8 - lean * 0.2), 1.1, 1.1, TRIM)
                m.limb((side * 14.0, 36.0, 8.0), (0, 27.0, 14.4), 1.9, 2.1, TRIM)
                m.limb((side * 11.4, 0, 3.0), (side * 13.6, -12.0, 4.0), 7.0, 5.4, PLATE, blend=1)
                m.ring((side * 13.6, -12.0, 4.0), 5.0, 1.5, TRIM)
            m.limb((0, 27.0, 14.4), (0, 12.0, 11.4), 2.1, 1.5, TRIM)
        else:
            for k in range(-4, 5):
                m.limb((k * 3.2, 2.0, 3.0), (k * 4.6, -16.0 - (k % 2) * 4.0, 5.0), 5.4, 2.0, ROBE, blend=2)
            for side in (-1, 1):
                m.limb((side * 4.0, 38.0, 4.0), (side * 19.0, 33.0, 2.0), 7.0, 7.0, ROBE, blend=3)
            # Bandoleira de couro, do ombro ao cinto.
            m.limb((-15.0, 37.0, 9.0), (-2.0, 24.0, 14.6), 2.4, 2.4, LEATHER)
            m.limb((-2.0, 24.0, 14.6), (11.0, 9.0, 9.6), 2.4, 2.4, LEATHER)
            m.ball((3.6, 17.6, 13.8), (3.0, 3.0, 1.8), TRIM)
        for hand, side in ((right, -1), (left, 1)):
            goal = inside(hand, hip, turned)
            shoulder = np.array([side * (22.0 if armored else 20.0), 33.0, 0])
            elbow, end = joint(shoulder, goal, 21.0, 21.0, (side * 1.0, -0.4, -0.6))
            if armored:
                m.limb(shoulder, elbow, 8.0, 6.6, PLATE_DARK, blend=2)
                m.limb(elbow, end, 7.0, 5.8, PLATE, blend=1.5)
                m.ball(end, (6.6, 6.4, 6.6), PLATE_DARK)
                m.ball(elbow, 7.4, PLATE)
                m.ball(end + (elbow - end) * 0.30, 7.4, PLATE)
                m.ball(end + (elbow - end) * 0.46, 7.4, TRIM)
                _pauldron(m, side, 37.0)
            else:
                _bare_arm(m, side, shoulder, elbow, end, side < 0 and dropped is None)
            if side < 0:
                toward = inside(toward, (0, 0, 0), turned)
                lamp = _hammer(m, end, toward, heat) if dropped is None else _hammer(m, inside(dropped, hip, turned), toward, heat, rotation(*turned).T)
        with m.push((0, 51.0, 4.0), (bow - lean * 0.75, -twist * 0.7, 0)):
            _king_head(m, armored, mood, askew)
    if scrape is not None:
        # Os dois riscos que as quinas deixaram, quentes junto do ferro, e as faíscas, na frente
        # e atrás do martelo, que tapa umas ou outras em cada vista.
        rough = np.random.default_rng(5)
        for edge, long in ((-6.0, 17), (5.0, 12)):
            for k in range(long):
                faded, off = (k + 1) / long, rough.uniform(-1.1, 1.1)
                if rough.uniform() > faded * 0.55:
                    m.air(scrape + (edge + k * 0.55 + off, 0.6 + off * 0.5, 9.0 + k * 1.9), partial(_coal, tone=5 - int(faded * 4.9)), (3.0, 2.0), t)
        for depth in (-15.0, 21.0):
            spot = scrape + ((-24.0, 7.0, depth * 0.4) if aside and depth > 0 else (0, max(0.0, depth * 0.3), depth))
            m.air(spot, partial(_grinding, lean=-1.0 if aside else 0.0, seed=int(depth) + 20), (72.0, 45.0), t)
    if heat:
        # A brasa do martelo acende o elmo, o ombro e a coroa. Erguido, ele fica atrás da
        # cabeça, e no chão, abaixo dela: a luz vem mais da frente ou mais do alto do que
        # ele, para se ver o lado aceso.
        lamp = lamp + np.array({"slam": (0.0, 14.0, 6.0), "slam_windup": (0.0, 0.0, 52.0), "charge_windup": (-20.0, 26.0, -10.0)}.get(clip, (0.0, 0.0, 26.0)))
        reach = 100.0 if clip == "charge_windup" else 125.0
        m.materials = [_warmed(each, lamp, heat, reach) if each in (PLATE, PLATE_DARK, TRIM, SHIRT) else each for each in m.materials]
    m.pop()
    return m
