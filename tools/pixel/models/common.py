"""Peças que vários bichos usam: olhos carimbados, braços, pernas e passo."""

import math

import numpy as np

from ..sdf import Material, Model

K, W = "#120d18", "#ffffff"
EYES = {
    "dot": ["kkk", "kwk", "kkk", "kkk"],
    "calm": ["kkk", "wkk", "kkk"],
    "angry_l": ["kk...", ".kkk.", ".wkk.", ".kkk."],
    "angry_r": ["...kk", ".kkk.", ".wkk.", ".kkk."],
    # Olho aceso, para lobo, cobra, morcego e chefes.
    "glare_l": ["kk...", "ykkk.", "yyky.", ".yyy."],
    "glare_r": ["...kk", ".kkky", ".ykyy", ".yyy."],
    "shut": ["kkkk"],
    "hurt_l": ["kk..", "..kk", "kk.."],
    "hurt_r": ["..kk", "kk..", "..kk"],
    "dizzy": [".kkk.", "k...k", "k.k.k", "k..kk", ".kk.."],
    "tired": ["kkkk", ".kk."],
}
EYE_COLORS = {"k": K, "w": W, "y": "#fbd45e"}


def eyes(m, x, y, z, mood="dot", colors=None, spread=0.3, depth=7):
    """Um par de olhos. mood pode ter um desenho para cada lado."""
    colors = dict(EYE_COLORS, **(colors or {}))
    left = EYES.get(mood + "_l") or EYES[mood]
    right = EYES.get(mood + "_r") or EYES[mood]
    m.stamp((-x, y, z), left, colors, (-spread, 0.05, 1), depth=depth)
    m.stamp((x, y, z), right, colors, (spread, 0.05, 1), depth=depth)


def joint(a, b, upper, lower, pole):
    """Cotovelo ou joelho entre a e b, dobrado para pole. Devolve a dobra e a
    ponta, puxada para o alcance."""
    a, b = np.array(a, float), np.array(b, float)
    span = b - a
    length = max(1e-6, float(np.linalg.norm(span)))
    reach = min(length, (upper + lower) * 0.999)
    along = span / length
    b = a + along * reach
    near = (upper**2 - lower**2 + reach**2) / (2 * reach)
    out = np.array(pole, float) - along * float(np.dot(pole, along))
    out /= max(1e-6, float(np.linalg.norm(out)))
    return a + along * near + out * math.sqrt(max(0.0, upper**2 - near**2)), b


def arm(m, shoulder, hand, upper, lower, r, material, pole=(0, -1, -0.5), r2=None, hand_r=None, paw=None, blend=2.0):
    bend, end = joint(shoulder, hand, upper, lower, pole)
    r2 = r2 or r * 0.85
    m.limb(shoulder, bend, r, (r + r2) / 2, material, blend=blend)
    m.limb(bend, end, (r + r2) / 2, r2, material, blend=blend)
    if hand_r:
        m.ball(end, hand_r, paw or material, blend=0 if paw else blend)
    return end


def leg(m, hip, foot, r, material, paw=None, r2=None, foot_size=None, bend=2.4, blend=2.0):
    """Perna com o pé apontado para a frente."""
    r2 = r2 or r * 0.85
    hip, foot = np.array(hip, float), np.array(foot, float)
    middle = (hip + foot) / 2 + np.array([0, 0, bend])
    m.limb(hip, middle, r, (r + r2) / 2, material, blend=blend)
    m.limb(middle, foot, (r + r2) / 2, r2, material, blend=blend)
    size = foot_size or (r * 1.05, r * 0.75, r * 1.45)
    m.ball((foot[0], size[1] + foot[1] - r2 * 0.8, foot[2] + size[2] * 0.45), size, paw or material, blend=0 if paw else 1.5)


def gait(t, stride=8.0, lift=3.0):
    """Passo de dois pés: (z, altura) do esquerdo e do direito e o balanço."""
    turn = t * math.tau
    s, c = math.sin(turn), math.cos(turn)
    left = (s * stride, max(0.0, c) * lift)
    right = (-s * stride, max(0.0, -c) * lift)
    return left, right, abs(c), s


def stripes(ramp, scale=0.7, gate=0.5, drop=0.26, shift=0.0, axis=1, wobble=1.0, contrast=1.0, phase=0.0):
    """Pelo rajado: faixas escuras cruzando um eixo da peça."""

    def paint(local, _model, _part):
        a = local[:, axis]
        b = local[:, (axis + 1) % 3]
        c = local[:, (axis + 2) % 3]
        wave = np.sin(a * scale + np.sin(b * 0.35 + c * 0.2) * wobble + phase)
        return {}, np.where(wave > gate, -drop, 0.0).astype(np.float32)

    return Material(ramp, shift=shift, paint=paint, contrast=contrast)


def figure(scale=1.0):
    m = Model()
    m.push(scale=scale)
    return m
