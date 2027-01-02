"""Escultor de sprites: formas simples em três dimensões viram pixel art.

Um modelo é uma lista de elipsoides, cápsulas, caixas e cones, cada um com um
material. render() olha o modelo de cima e de frente, como a câmera do jogo,
ilumina tudo com a mesma luz e reduz o resultado aos tons da paleta, com
contorno colorido. Assim todo personagem e todo objeto têm a mesma luz, o mesmo
contorno e a mesma perspectiva, e cada pose nova custa poucas linhas.

Eixos: x para a direita, y para cima, z para quem olha. A unidade é o pixel de
arte (a casa tem 48). O chão é y = 0 e o ponto de apoio é a origem.
"""

import math
from typing import NamedTuple

import numpy as np
from numba import njit
from scipy import ndimage

from . import palette

ELLIPSOID, CAPSULE, BOX, CYLINDER, TORUS, STONE, VAULT, HALF = range(8)
# Luz do alto, da esquerda e um pouco da frente, no espaço da câmera.
LIGHT = np.array([-0.46, 0.74, 0.50])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
RIM = np.array([0.62, 0.50, -0.60])
RIM = RIM / np.linalg.norm(RIM)
PITCH = math.radians(24.0)
SAMPLES = 3


def scattered(count, sway, rng):
    """Direções espalhadas por igual em volta de um centro, com um desvio de até sway."""
    i = np.arange(count) + 0.5
    down, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5**0.5) * i
    away = np.stack([np.cos(turn) * np.sin(down), np.cos(down), np.sin(turn) * np.sin(down)], axis=1)
    away += rng.uniform(-sway, sway, away.shape)
    return away / np.linalg.norm(away, axis=1, keepdims=True)


def _facets(count=18, seed=9):
    """As faces de uma pedra lascada: para onde cada uma olha e a que distância
    do centro ela corta."""
    rng = np.random.default_rng(seed)
    return scattered(count, 0.30, rng), rng.uniform(0.76, 0.97, count)


FACETS, CUTS = _facets()


def rotation(x=0.0, y=0.0, z=0.0):
    """Matriz de giro em graus, na ordem z, x, y."""
    x, y, z = (math.radians(a) for a in (x, y, z))
    cx, sx, cy, sy, cz, sz = (f(a) for a in (x, y, z) for f in (math.cos, math.sin))
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return ry @ rx @ rz


def along(axis):
    """Giro que leva o eixo y para a direção dada."""
    length = np.linalg.norm(axis)
    up = np.array(axis, float) / length if length > 1e-6 else np.array([0.0, 1.0, 0.0])
    side = np.cross(up, [0.0, 0.0, 1.0])
    side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-3 else np.array([1.0, 0.0, 0.0])
    return np.stack([side, up, np.cross(side, up)], axis=1)


class Material:
    """Rampa de um material. gloss põe brilho, glow ignora a luz, shift
    escurece ou clareia, e paint muda a cor pelo ponto da peça. sheen muda a cor pelo
    lado para onde a superfície olha, como o reflexo do metal e a luz de uma brasa."""

    def __init__(self, ramp, gloss=0.0, glow=None, shift=0.0, paint=None, contrast=1.0, sheen=None):
        self.ramp = ramp
        self.gloss = gloss
        self.glow = glow
        self.shift = shift
        self.paint = paint
        self.contrast = contrast
        self.sheen = sheen

    def grown(self, size):
        """O material de uma peça maior, com as manchas dele também maiores."""
        paint = self.paint and (lambda local, point, part: self.paint(local / size, point / size, part))
        sheen = self.sheen and (lambda value, normal, lit, toward, point: self.sheen(value, normal, lit, toward, point / size))
        return Material(self.ramp, self.gloss, self.glow, self.shift, paint, self.contrast, sheen)


class Node(NamedTuple):
    """Uma transformação: a de fora, o giro, o lugar e o tamanho no mundo, e quantas
    peças já havia quando ela nasceu."""

    outer: int
    turn: np.ndarray
    at: np.ndarray
    scale: float
    born: int


class Model:
    def __init__(self):
        self.parts = []
        self.materials = []
        self.stamps = []
        # Raio do buraco aberto no chão, em volta da origem. Com ele, o que
        # está abaixo do chão só aparece por dentro do buraco.
        self.hole = None
        # Um corpo não mostra o chão por uma fresta (ver close_gaps).
        self.body = False
        # Materiais que tapam e fazem sombra sem aparecer, de uma peça que tem desenho
        # próprio e passa pela frente, e a função que diz quais pontos do modelo ficam.
        self.ghosts = []
        self.window = None
        # As transformações em árvore, de cabeça, tronco e membros. homes diz em
        # qual está cada peça, e stamp_homes, cada carimbo, para tween.py achar o
        # meio de duas poses.
        self.nodes = [Node(-1, np.eye(3), np.zeros(3), 1.0, 0)]
        self.homes = []
        self.stamp_homes = []
        # Fogo e fumaça presos ao modelo, cada um com a transformação em que está.
        self.airs = []
        # Quem montou o modelo e os números da pose, quando ela é contada neles (tween.posed).
        self.posed = None
        self._stack = [0]

    def push(self, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        """Entra num lugar com giro e tamanho próprios. rot são graus ou uma matriz."""
        node = self.nodes[self._stack[-1]]
        turn, spot = node.turn @ (rot if np.ndim(rot) == 2 else rotation(*rot)), node.at + node.turn @ (np.array(at, float) * node.scale)
        self.nodes.append(Node(self._stack[-1], turn, spot, node.scale * scale, len(self.parts)))
        self._stack.append(len(self.nodes) - 1)
        return self

    def pop(self):
        self._stack.pop()

    def here(self):
        """A transformação em que se está."""
        return self.nodes[self._stack[-1]]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.pop()

    def _add(self, kind, at, turn, size, material, blend, extra=0.0):
        node = self.nodes[self._stack[-1]]
        if material not in self.materials:
            self.materials.append(material)
        self.homes.append(self._stack[-1])
        self.parts.append(
            (
                kind,
                node.turn @ turn,
                node.at + node.turn @ (np.array(at, float) * node.scale),
                np.array(size, float) * node.scale,
                self.materials.index(material),
                blend * node.scale,
                extra * node.scale,
            )
        )

    def ball(self, at, size, material, rot=(0, 0, 0), blend=0.0, half=0):
        """Elipsoide. half, 1 ou -1, deixa só a metade desse lado do eixo x."""
        size = (size, size, size) if np.isscalar(size) else size
        self._add(HALF if half else ELLIPSOID, at, rotation(*rot), size, material, blend, half)

    def limb(self, a, b, ra, rb, material, blend=0.0):
        """Cápsula de a até b, com raio ra numa ponta e rb na outra."""
        axis = np.array(b, float) - np.array(a, float)
        self._add(CAPSULE, a, along(axis), (ra, np.linalg.norm(axis), rb), material, blend)

    def box(self, at, half, material, rot=(0, 0, 0), round=0.0, blend=0.0):
        self._add(BOX, at, rotation(*rot), half, material, blend, round)

    def cylinder(self, at, radius, half_height, material, rot=(0, 0, 0), top=None, round=0.0, blend=0.0):
        """Cilindro em pé. top muda o raio de cima e faz um cone."""
        top = radius if top is None else top
        self._add(CYLINDER, at, rotation(*rot), (radius, half_height, top), material, blend, round)

    def vault(self, at, half_width, radius, material, rot=(0, 0, 0), round=0.0):
        """Meio cilindro deitado, de base plana, como a tampa de um baú."""
        self._add(VAULT, at, rotation(*rot), (half_width, radius, 0), material, 0.0, round)

    def ring(self, at, radius, thickness, material, rot=(0, 0, 0), blend=0.0):
        self._add(TORUS, at, rotation(*rot), (radius, thickness, 0), material, blend)

    def stone(self, at, half, material, rot=(0, 0, 0), sits=0.0):
        """Pedra lascada, de faces planas. Cada giro mostra outra pedra. sits é
        a altura do centro acima do chão, que corta a base dela em reta."""
        self._add(STONE, at, rotation(*rot), half, material, 0.0, sits)

    def stamp(self, at, rows, colors, normal=(0, 0, 1), depth=6.0, flip=False):
        """Carimbo desenhado à mão, como um olho, preso a um ponto do modelo.
        Só aparece quando o ponto está virado para a câmera e à vista."""
        node = self.nodes[self._stack[-1]]
        self.stamp_homes.append(self._stack[-1])
        self.stamps.append(
            (node.at + node.turn @ (np.array(at, float) * node.scale), node.turn @ np.array(normal, float), rows, colors, depth, flip)
        )

    def air(self, at, draw, size, t):
        """Fogo ou fumaça que nasce num ponto do modelo e sobe na tela. É a chama das tochas,
        em duas dimensões e sem contorno: feita de peças, com a luz e o traço do corpo, ela
        parecia uma folha. draw recebe a largura, a altura e t, e o que está na frente do
        ponto a tapa."""
        node = self.nodes[self._stack[-1]]
        spot = node.at + node.turn @ (np.array(at, float) * node.scale)
        self.airs.append((spot, draw, np.array(size, float) * node.scale, t, self._stack[-1]))

    def grown(self, size):
        """O mesmo modelo desenhado maior, com o pixel do mesmo tamanho."""
        big = Model()
        big.body = self.body
        big.materials = [material.grown(size) for material in self.materials]
        big.parts = [(kind, turn, at * size, half * size, own, blend * size, extra * size) for kind, turn, at, half, own, blend, extra in self.parts]
        big.stamps = [(at * size, normal, _enlarged(rows, size), colors, depth * size, flip) for at, normal, rows, colors, depth, flip in self.stamps]
        return big


def _enlarged(rows, size):
    """Um carimbo maior. Os de até três pixels são pontos soltos e ficam como estão."""
    high, wide = len(rows), len(rows[0])
    if max(high, wide) <= 3:
        return rows
    down, across = ([int((i + 0.5) * old / new) for i in range(new)] for old, new in ((n, round(n * size)) for n in (high, wide)))
    return ["".join(rows[y][x] for x in across) for y in down]


@njit(cache=True, fastmath=True)
def _ellipsoid(x, y, z, s):
    k0 = math.sqrt((x / s[0]) ** 2 + (y / s[1]) ** 2 + (z / s[2]) ** 2)
    k1 = math.sqrt((x / s[0] ** 2) ** 2 + (y / s[1] ** 2) ** 2 + (z / s[2] ** 2) ** 2)
    if k1 < 1e-9:
        return -min(s[0], s[1], s[2])
    return k0 * (k0 - 1.0) / k1


@njit(cache=True, fastmath=True)
def _part(kind, m, o, s, r, px, py, pz):
    dx, dy, dz = px - o[0], py - o[1], pz - o[2]
    x = m[0, 0] * dx + m[1, 0] * dy + m[2, 0] * dz
    y = m[0, 1] * dx + m[1, 1] * dy + m[2, 1] * dz
    z = m[0, 2] * dx + m[1, 2] * dy + m[2, 2] * dz
    if kind == 0:
        return _ellipsoid(x, y, z, s)
    if kind == 1:
        t = y / s[1] if s[1] > 1e-6 else 0.0
        t = min(1.0, max(0.0, t))
        return math.sqrt(x * x + (y - t * s[1]) ** 2 + z * z) - (s[0] + (s[2] - s[0]) * t)
    if kind == 2:
        qx, qy, qz = abs(x) - s[0] + r, abs(y) - s[1] + r, abs(z) - s[2] + r
        out = math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2)
        return out + min(max(qx, max(qy, qz)), 0.0) - r
    if kind == 3:
        t = min(1.0, max(0.0, (y / s[1] + 1.0) * 0.5))
        radius = s[0] + (s[2] - s[0]) * t
        slope = (s[0] - s[2]) / (2.0 * s[1])
        qx = (math.sqrt(x * x + z * z) - radius + r) / math.sqrt(1.0 + slope * slope)
        qy = abs(y) - s[1] + r
        return math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) + min(max(qx, qy), 0.0) - r
    if kind == 5:
        x, y, z = x / s[0], y / s[1], z / s[2]
        away = -9.0
        for i in range(len(CUTS)):
            away = max(away, FACETS[i, 0] * x + FACETS[i, 1] * y + FACETS[i, 2] * z - CUTS[i])
        away *= min(s[0], s[1], s[2])
        return max(away, -dy - r) if r > 0.0 else away
    if kind == 6:
        qx, qy = abs(x) - s[0] + r, math.sqrt(y * y + z * z) - s[1] + r
        return max(math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) + min(max(qx, qy), 0.0) - r, -y)
    if kind == 7:
        return max(_ellipsoid(x, y, z, s), -x * r)
    q = math.sqrt(x * x + z * z) - s[0]
    return math.sqrt(q * q + y * y) - s[1]


@njit(cache=True, fastmath=True)
def _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px, py, pz):
    """Distância até a superfície e a peça mais perto, só entre as peças de near."""
    best = 1e9
    least = 1e9
    index = -1
    for n in range(count):
        i = near[n]
        # A esfera que envolve a peça descarta as que estão longe. Ela também diz até onde a
        # cor da peça chega na emenda com a vizinha: mudar mids ou reach muda os desenhos.
        dx, dy, dz = px - mids[i, 0], py - mids[i, 1], pz - mids[i, 2]
        limit = best + blends[i] + reach[i]
        if dx * dx + dy * dy + dz * dz > limit * limit:
            continue
        d = _part(kinds[i], ms[i], os[i], ss[i], rounds[i], px, py, pz)
        if d < least:
            least = d
            index = i
        k = blends[i]
        if k > 0.0 and best < 1e8:
            h = max(k - abs(best - d), 0.0) / k
            best = min(best, d) - h * h * k * 0.25
        else:
            best = min(best, d)
    return best, index


@njit(cache=True, fastmath=True)
def _along(near, mids, reach, px, py, pz, dx, dy, dz, margin):
    """Guarda em near as peças a menos de margin da reta, e diz quantas são."""
    count = 0
    for i in range(len(mids)):
        x, y, z = mids[i, 0] - px, mids[i, 1] - py, mids[i, 2] - pz
        t = x * dx + y * dy + z * dz
        limit = reach[i] + margin
        if x * x + y * y + z * z - t * t < limit * limit:
            near[count] = i
            count += 1
    return count


@njit(cache=True, fastmath=True)
def _march(kinds, ms, os, ss, blends, rounds, mids, reach, bound, width, height, foot_x, foot_y, n, pitch, light):
    """Devolve, por amostra, peça, ponto, normal e luz (difusa, sombra, oclusão)."""
    h, w = height * n, width * n
    part = np.full((h, w), -1, np.int32)
    point = np.zeros((h, w, 3), np.float32)
    normal = np.zeros((h, w, 3), np.float32)
    shade = np.zeros((h, w, 2), np.float32)
    near = np.zeros(len(kinds), np.int64)
    dark = np.zeros(len(kinds), np.int64)
    cp, sp = math.cos(pitch), math.sin(pitch)
    # Câmera: direita (1,0,0), cima (0,cp,-sp), para trás (0,sp,cp).
    lx = light[0]
    ly = light[1] * cp + light[2] * sp
    lz = -light[1] * sp + light[2] * cp
    tile = 4 * n
    # Numa emenda, uma peça puxa a superfície da outra antes de encostar nela.
    seam = blends.max()
    for cell in range(((h + tile - 1) // tile) * ((w + tile - 1) // tile)):
        across = (w + tile - 1) // tile
        top, left = cell // across * tile, cell % across * tile
        u = (left + tile * 0.5) / n - foot_x
        v = foot_y - (top + tile * 0.5) / n
        # A folga cobre o bloco (3) e a oclusão, medida até 7 da superfície.
        count = _along(near, mids, reach, u, v * cp, -v * sp, 0.0, -sp, -cp, 11.0 + seam)
        if count == 0:
            continue
        for sample in range(tile * tile):
            j, i = top + sample // tile, left + sample % tile
            if j >= h or i >= w:
                continue
            u = (i + 0.5) / n - foot_x
            v = foot_y - (j + 0.5) / n
            ox, oy, oz = u, v * cp + bound * sp, -v * sp + bound * cp
            t = 0.0
            hit = -1
            for _ in range(70):
                px, py, pz = ox, oy - t * sp, oz - t * cp
                d, k = _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px, py, pz)
                if d < 0.05:
                    hit = k
                    break
                t += d * 0.92
                if t > 2.0 * bound:
                    break
            if hit < 0:
                continue
            e = 0.35
            d1, _a = _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px + e, py - e, pz - e)
            d2, _a = _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px - e, py - e, pz + e)
            d3, _a = _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px - e, py + e, pz - e)
            d4, _a = _scene(near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px + e, py + e, pz + e)
            nx, ny, nz = d1 - d2 - d3 + d4, -d1 - d2 + d3 + d4, -d1 + d2 - d3 + d4
            size = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            nx, ny, nz = nx / size, ny / size, nz / size
            part[j, i] = hit
            point[j, i, 0], point[j, i, 1], point[j, i, 2] = px, py, pz
            # Normal no espaço da câmera.
            normal[j, i, 0] = nx
            normal[j, i, 1] = ny * cp - nz * sp
            normal[j, i, 2] = ny * sp + nz * cp
            occlusion = 0.0
            for a in range(1, 5):
                step = a * 1.7
                d, _a = _scene(
                    near, count, kinds, ms, os, ss, blends, rounds, mids, reach, px + nx * step, py + ny * step, pz + nz * step
                )
                occlusion += max(0.0, step - d) / step
            shade[j, i, 0] = 1.0 - occlusion * 0.25
            # De costas para a luz, a sombra projetada não muda nada.
            if nx * lx + ny * ly + nz * lz <= 0.0:
                continue
            lit = 1.0
            s = 1.6
            sx, sy, sz = px + nx * 0.8, py + ny * 0.8, pz + nz * 0.8
            shadows = _along(dark, mids, reach, sx, sy, sz, lx, ly, lz, 9.0 + seam)
            for _ in range(22):
                d, _a = _scene(
                    dark, shadows, kinds, ms, os, ss, blends, rounds, mids, reach, sx + lx * s, sy + ly * s, sz + lz * s
                )
                lit = min(lit, 5.0 * d / s + 0.25)
                if lit < 0.02:
                    lit = 0.0
                    break
                s += max(d, 0.7)
                if s > 60.0:
                    break
            shade[j, i, 1] = max(0.0, min(1.0, lit))
    return part, point, normal, shade


def _arrays(parts):
    kinds = np.array([p[0] for p in parts], np.int64)
    ms = np.stack([p[1] for p in parts]).astype(np.float64)
    os = np.stack([p[2] for p in parts]).astype(np.float64)
    ss = np.stack([p[3] for p in parts]).astype(np.float64)
    blends = np.array([p[5] for p in parts], np.float64)
    rounds = np.array([p[6] for p in parts], np.float64)
    long = kinds == CAPSULE
    # O meio e o raio da esfera que envolve cada peça. A cápsula nasce numa das pontas.
    mids = os + np.where(long, ss[:, 1] / 2, 0.0)[:, None] * ms[:, :, 1]
    reach = np.where(long, ss[:, 1] / 2 + np.maximum(ss[:, 0], ss[:, 2]), np.sqrt((ss**2).sum(axis=1)) + 0.5)
    reach = np.where(kinds == TORUS, ss[:, 0] + ss[:, 1], reach)
    reach = np.where((kinds == ELLIPSOID) | (kinds == HALF), ss.max(axis=1), reach) + 0.2
    return kinds, ms, os, ss, blends, rounds, mids, reach


def render(model, size, foot, yaw=0.0, pitch=PITCH, outline=True, samples=SAMPLES, inner=2.6, rim=0.55, flat=False):
    """Desenha o modelo. foot é o pixel da imagem onde fica a origem.

    yaw 0 olha para quem joga, 90 para a direita e 180 para o fundo. flat é para quem tem
    um plano visto quase de quina, como o alto de uma caixa. Devolve uma imagem RGBA em
    numpy, uint8.
    """
    width, height = size
    turn = rotation(0, yaw, 0)
    parts = [(k, turn @ m, turn @ o, s, mat, b, r) for k, m, o, s, mat, b, r in model.parts]
    arrays = _arrays(parts)
    bound = 40.0 + float(max(np.linalg.norm(p[2]) + max(p[3]) for p in parts))
    part, point, normal, shade = _march(*arrays, bound, width, height, float(foot[0]), float(foot[1]), samples, pitch, LIGHT)
    if model.hole is not None:
        # Onde a linha de visão de cada ponto cruza o chão.
        z = point[..., 2] - point[..., 1] / math.tan(pitch)
        part[(point[..., 1] < 0) & (np.hypot(point[..., 0], z) > model.hole)] = -1
    owner = np.array([p[4] for p in parts])
    for material in model.ghosts:
        part[(part >= 0) & (owner[part] == model.materials.index(material))] = -1
    if model.window is not None:
        part[(part >= 0) & ~model.window(point @ turn)] = -1
    tones = np.full(part.shape, -1.0, np.float32)
    ramps = np.zeros(part.shape, np.int32)
    names = sorted(palette.RAMPS)
    diffuse = normal @ LIGHT.astype(np.float32)
    back = np.clip(normal @ RIM.astype(np.float32), 0, 1) * np.clip(1.0 - normal[..., 2], 0, 1) ** 1.5
    half = LIGHT + np.array([0, 0, 1.0])
    half = (half / np.linalg.norm(half)).astype(np.float32)
    spark = np.clip(normal @ half, 0, 1)
    # Do espaço da câmera, em que estão as normais, para o do modelo.
    facing = (rotation(math.degrees(pitch)) @ turn).astype(np.float32)
    for index, material in enumerate(model.materials):
        mask = (part >= 0) & (owner[part] == index)
        if not mask.any():
            continue
        ramps[mask] = names.index(material.ramp)
        if material.glow is not None:
            value = np.full(mask.sum(), material.glow, np.float32)
        else:
            d = diffuse[mask]
            light = np.where(d > 0, d * (0.35 + 0.65 * shade[mask][:, 1]), d * 0.45)
            value = 0.44 + 0.50 * light * material.contrast
            value *= 0.55 + 0.45 * shade[mask][:, 0]
            value += rim * 0.42 * back[mask] + material.shift
            if material.gloss:
                value += material.gloss * np.clip((spark[mask] - 0.93) / 0.05, 0, 1) * shade[mask][:, 1]
        painted = []
        if material.paint is not None:
            chosen = part[mask]
            local = np.zeros((len(chosen), 3), np.float32)
            for i in np.unique(chosen):
                sel = chosen == i
                m, o = parts[i][1], parts[i][2]
                local[sel] = (point[mask][sel] - o) @ m
            other, shift = material.paint(local, point[mask] @ turn, chosen)
            painted.append(other)
            value = value + shift
        if material.sheen is not None:
            other, value = material.sheen(value, normal[mask], shade[mask], normal[mask] @ facing, point[mask] @ turn)
            painted.append(other)
        for other in painted:
            current = ramps[mask]
            for name, sel in other.items():
                current[sel] = names.index(name)
            ramps[mask] = current
        tones[mask] = np.clip(value, 0.0, 0.999)
    return _reduce(part, point, tones, ramps, names, (width, height), samples, outline, inner, pitch, model, turn, foot, flat)


def _reduce(part, point, tones, ramps, names, size, n, outline, inner, pitch, model, turn, foot, flat):
    """Das amostras para o pixel: rampa da maioria, tom médio, linhas e carimbos."""
    width, height = size
    image = np.zeros((height, width, 4), np.uint8)
    chosen = np.full((height, width), -1, np.int32)
    tone = np.zeros((height, width), np.int32)
    depth = np.full((height, width), -1e9, np.float32)
    far = point[..., 1] * math.sin(pitch) + point[..., 2] * math.cos(pitch)
    blocks = lambda a: a.reshape(height, n, width, n).transpose(0, 2, 1, 3).reshape(height, width, n * n)
    p, t, r, z = blocks(part), blocks(tones), blocks(ramps), blocks(far)
    cover = (p >= 0).sum(axis=2)
    for y, x in zip(*np.nonzero(cover * 2 >= n * n)):
        sel = p[y, x] >= 0
        values, counts = np.unique(r[y, x][sel], return_counts=True)
        best = values[counts.argmax()]
        same = sel & (r[y, x] == best)
        steps = len(palette.RAMPS[names[best]])
        chosen[y, x] = best
        tone[y, x] = min(steps - 1, int(t[y, x][same].mean() * steps))
        depth[y, x] = z[y, x][sel].max()
    solid = chosen >= 0
    tone = _tidy(chosen, tone, solid)
    colors = {i: np.array([palette.rgb(c) for c in palette.RAMPS[name]]) for i, name in enumerate(names)}
    # Linha interna: o que está atrás de uma borda de profundidade escurece.
    if inner:
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            other = np.roll(depth, (dy, dx), (0, 1))
            near = np.roll(solid, (dy, dx), (0, 1))
            edge = solid & near & (other - depth > inner)
            if flat:
                # Num plano, a fundura já vinha andando no mesmo passo. Sem isto, o alto
                # inteiro da caixa virava borda e escurecia quando ela pendia para trás.
                behind = np.roll(depth, (-dy, -dx), (0, 1))
                edge &= other - depth > 2.0 * np.where(behind > -1e8, depth - behind, 0.0)
            tone[edge] = np.minimum(tone[edge], np.maximum(0, tone[edge] - 2))
    for index in np.unique(chosen[solid]):
        mask = chosen == index
        image[mask, :3] = colors[index][tone[mask]]
        image[mask, 3] = 255
    _stamp(image, depth, model, turn, foot, pitch)
    if outline:
        solid = image[..., 3] > 0
        ink = np.array(palette.rgb(palette.INK))
        edge = np.zeros_like(solid)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            edge |= move(solid, dy, dx)
        image[edge & ~solid, :3] = ink
        image[edge & ~solid, 3] = 255
        if model.body:
            close_gaps(image)
    _air(image, depth, model, turn, foot, pitch)
    return image


def close_gaps(image, small=12):
    """Fecha com tinta a fresta no meio do desenho: o chão que aparece por um vão de
    um ou dois pixels parece um furo no corpo."""
    hollow = np.pad(image[..., 3] == 0, 1, constant_values=True)
    regions, count = ndimage.label(hollow)
    if count < 2:
        return
    sizes = np.bincount(regions.ravel())
    middles = np.bincount(regions[ndimage.binary_erosion(hollow)], minlength=len(sizes))
    shut = (middles == 0) | (sizes <= small)
    # O zero é o próprio desenho, e a região da quina, o lado de fora.
    shut[[0, regions[0, 0]]] = False
    gaps = shut[regions][1:-1, 1:-1]
    image[gaps, :3] = palette.rgb(palette.INK)
    image[gaps, 3] = 255


def move(mask, dy, dx=0):
    """A mesma máscara andada em pixels, sem dar a volta na borda."""
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(0, dy) : h + min(0, dy), max(0, dx) : w + min(0, dx)] = mask[
        max(0, -dy) : h + min(0, -dy), max(0, -dx) : w + min(0, -dx)
    ]
    return out


def _tidy(chosen, tone, solid):
    """Some com o pixel sozinho: tom que nenhum vizinho do mesmo material tem."""
    out = tone.copy()
    h, w = tone.shape
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not solid[y, x]:
                continue
            near = [
                tone[y + dy, x + dx]
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))
                if chosen[y + dy, x + dx] == chosen[y, x]
            ]
            if len(near) >= 3 and tone[y, x] not in near:
                out[y, x] = sorted(near)[len(near) // 2]
    return out


def project(points, foot, yaw=0.0, pitch=PITCH):
    """Em que pixel de render() cai cada ponto do modelo."""
    x, y, z = (np.asarray(points, float) @ rotation(0, yaw, 0).T).T
    return np.stack([foot[0] + x, foot[1] - (y * math.cos(pitch) - z * math.sin(pitch))], axis=-1)


def _stamp(image, depth, model, turn, foot, pitch):
    cp, sp = math.cos(pitch), math.sin(pitch)
    h, w = depth.shape
    for at, normal, rows, colors, limit, flip in model.stamps:
        at, normal = turn @ at, turn @ normal
        if normal[1] * sp + normal[2] * cp < 0.18:
            continue
        x = foot[0] + at[0]
        y = foot[1] - (at[1] * cp - at[2] * sp)
        z = at[1] * sp + at[2] * cp
        left = int(round(x - len(rows[0]) / 2.0))
        top = int(round(y - len(rows) / 2.0))
        for j, row in enumerate(rows):
            for i, char in enumerate(row[::-1] if flip else row):
                px, py = left + i, top + j
                if char in ". " or not (0 <= px < w and 0 <= py < h):
                    continue
                if image[py, px, 3] == 0 or depth[py, px] - z > limit:
                    continue
                image[py, px, :3] = palette.rgb(colors[char])


def _air(image, depth, model, turn, foot, pitch, near=5.0):
    """Por cima do contorno, porque luz não tem."""
    cp, sp = math.cos(pitch), math.sin(pitch)
    h, w = depth.shape
    for at, draw, size, t, _home in model.airs:
        x, y, z = turn @ at
        picture = draw(*(max(3, int(round(side))) for side in size), t % 1.0)
        high, wide = picture.shape[:2]
        left, top = int(round(foot[0] + x - wide / 2.0)), int(round(foot[1] - (y * cp - z * sp))) - high
        x0, y0, x1, y1 = max(0, left), max(0, top), min(w, left + wide), min(h, top + high)
        picture = picture[y0 - top : y1 - top, x0 - left : x1 - left]
        shown = (picture[..., 3] > 0) & (depth[y0:y1, x0:x1] - (y * sp + z * cp) <= near)
        image[y0:y1, x0:x1][shown] = picture[shown]
