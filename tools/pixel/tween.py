"""Os quadros de passagem entre duas poses, para um golpe ter começo, meio e fim.

Uma pose é um modelo de sdf.py. As duas nascem da mesma função, com as mesmas
transformações na mesma ordem: a do tronco, a da cabeça, a do martelo na mão. A
pose do meio põe cada transformação entre as duas, e o que está dentro dela vai
junto, inteiro. O que muda de lugar dentro dela, como a mão, faz o caminho reto, e
o que está encostado num membro, como a mão no braço e a pele na asa, vai com ele.

Quem segura alguma coisa com as duas mãos não aguenta esse caminho: cada peça vai por
um, e a mão solta o cabo. A pose dele é contada em números (posed), e a do meio se
monta de novo com os números do meio.
"""

import difflib

import numpy as np

from .sdf import CAPSULE, Model, Node, along

# Distância até um membro, somada nas duas poses, em que uma peça o segue de todo, e a
# distância em que ela já não o segue.
NEAR = 18.0
FAR = 27.0
NUMBER = float | int | np.ndarray


def between(a, b, share):
    """A pose a tanto do caminho de a para b. Acima de 1, passa do ponto, e abaixo de 0,
    puxa para trás."""
    if a.posed and b.posed:
        build, pose = b.posed
        return build(mixed(a.posed[1], pose, share))
    # O que só uma das duas tem, como a boca aberta, vem da que está mais perto.
    late = share >= 0.5
    source, other = (b, a) if late else (a, b)
    out = Model()
    out.materials, out.hole, out.body, out.homes = source.materials, b.hole, b.body, source.homes
    passage = _Passage(source, other, 1.0 - share if late else share, out)
    passage.run()
    for (at, normal, *rest), home in zip(source.stamps, source.stamp_homes):
        node = out.nodes[home]
        at, normal = _inside(source.nodes[home], at, normal)
        out.stamps.append((node.at + node.turn @ at * node.scale, node.turn @ normal, *rest))
    # O fogo não para de queimar no meio da passagem.
    for own, twin in zip(source.airs, other.airs):
        out.airs.append(passage.air(own, twin, 0.5 * share))
    return out


def posed(build, pose):
    """O modelo que build monta com os números de pose, e que por eles se refaz no meio de uma
    passagem: o braço dobra outra vez, no comprimento que tem."""
    model = build(pose)
    model.posed = build, pose
    return model


def mixed(a, b, share):
    """A tanto do caminho de uma pose à outra, em números. O que não é número vem da mais perto."""
    if isinstance(a, dict):
        return {part: mixed(each, b[part], share) for part, each in a.items()}
    if isinstance(a, tuple | list) and isinstance(b, tuple | list) and len(a) == len(b):
        between = [mixed(x, y, share) for x, y in zip(a, b)]
        return type(a)(*between) if hasattr(a, "_fields") else type(a)(between)
    if isinstance(a, NUMBER) and isinstance(b, NUMBER) and not isinstance(a, bool):
        return a + (b - a) * share
    return b if share > 0.5 else a


class _Passage:
    """Põe em out cada transformação e cada peça de source a tanto do caminho até o
    lugar da que faz o mesmo papel em other, na ordem em que nasceram."""

    def __init__(self, source, other, part, out):
        self.source, self.other, self.out = source, other, out
        self.mix = lambda x, y: x + (y - x) * part
        self.nodes = _twin_nodes(source, other)
        self.pairs = {}
        for home, twin in self.nodes.items():
            self.pairs.update(_twin_parts(source, other, home, twin))
        # Por transformação, onde cada membro já posto começa e até onde vai: nas duas
        # poses e agora.
        self.limbs = {}

    def run(self):
        waiting = 1
        for k in range(len(self.source.parts) + 1):
            while waiting < len(self.source.nodes) and self.source.nodes[waiting].born <= k:
                self._node(waiting)
                waiting += 1
            if k < len(self.source.parts):
                self._part(k)

    def _node(self, k):
        node = self.source.nodes[k]
        outer, now = self.source.nodes[node.outer], self.out.nodes[node.outer]
        at, turn = _inside(outer, node.at, node.turn)
        size = node.scale / outer.scale
        if k in self.nodes:
            twin = self.other.nodes[self.nodes[k]]
            around = self.other.nodes[twin.outer]
            there, turned = _inside(around, twin.at, twin.turn)
            at, turn = self._spot(node.outer, at, there), _nearest_turn(self.mix(turn, turned))
            size = self.mix(size, twin.scale / around.scale)
        self.out.nodes.append(Node(node.outer, now.turn @ turn, now.at + now.turn @ at * now.scale, now.scale * size, node.born))

    def _part(self, k):
        home = self.source.homes[k]
        kind, turn, at, size, material, blend, extra = _seen(self.source, k)
        if k in self.pairs:
            _kind, turned, there, sized, _material, *soft = _seen(self.other, self.pairs[k])
            limbs = [at, turn[:, 1] * size[1], there, turned[:, 1] * sized[1]]
            at = self._spot(home, at, there)
            limb = kind == CAPSULE
            turn = along(self.mix(turn[:, 1], turned[:, 1])) if limb else _nearest_turn(self.mix(turn, turned))
            size = np.maximum(self.mix(size, sized), 0.05)
            blend, extra = (max(0.0, self.mix(x, y)) for x, y in zip((blend, extra), soft))
            if limb:
                self.limbs.setdefault(home, []).append([*limbs, at, turn[:, 1] * size[1]])
        now = self.out.nodes[home]
        self.out.parts.append((kind, now.turn @ turn, now.at + now.turn @ at * now.scale, size * now.scale, material, blend * now.scale, extra * now.scale))

    def air(self, own, twin, later):
        at, draw, size, t, home = own
        there, _draw, sized, then, inner = twin
        source, other, now = self.source.nodes[home], self.other.nodes[inner], self.out.nodes[home]
        spot = self._spot(home, _inside(source, at, np.eye(3))[0], _inside(other, there, np.eye(3))[0])
        return now.at + now.turn @ spot * now.scale, draw, self.mix(size, sized), self.mix(t, then) + later, home

    def _spot(self, home, at, there):
        """O lugar no meio do caminho. Quem está encostado num membro vai com ele."""
        spot = self.mix(at, there)
        if home not in self.limbs:
            return spot
        here, reach, far, stretch, now, grown = np.moveaxis(np.array(self.limbs[home]), 1, 0)
        along_it = ((at - here) * reach).sum(1) / np.maximum((reach**2).sum(1), 1e-6)
        u = np.clip(along_it, 0.0, 1.0)[:, None]
        here, far, now = here + reach * u, far + stretch * u, now + grown * u
        gap = np.linalg.norm(at - here, axis=1) + np.linalg.norm(there - far, axis=1)
        k = gap.argmin()
        hold = np.clip((FAR - gap[k]) / (FAR - NEAR), 0.0, 1.0)
        return spot + (now[k] - self.mix(here[k], far[k])) * hold


def _twin_nodes(source, other):
    """De cada transformação de source, a de other com o mesmo papel: a mesma ordem,
    dentro da mesma."""
    twins, inner = {0: 0}, {}
    for k, node in enumerate(other.nodes):
        inner.setdefault(node.outer, []).append(k)
    for k, node in enumerate(source.nodes[1:], 1):
        left = inner.get(twins.get(node.outer))
        if left:
            twins[k] = left.pop(0)
    return twins


def _twin_parts(source, other, home, twin):
    """De cada peça de uma transformação de source, a da mesma forma e do mesmo
    material em other. O material pode mudar, como o do martelo que esquenta, se o
    que há entre dois pares certos tem as mesmas formas."""
    mine, theirs = ([k for k, h in enumerate(m.homes) if h == node] for m, node in ((source, home), (other, twin)))
    names = [[(m.parts[k][0], _look(m.materials[m.parts[k][4]])) for k in group] for m, group in ((source, mine), (other, theirs))]
    pairs = {}
    for kind, i, end, j, other_end in difflib.SequenceMatcher(None, *names, autojunk=False).get_opcodes():
        if kind == "equal" or [n[0] for n in names[0][i:end]] == [n[0] for n in names[1][j:other_end]]:
            pairs.update(zip(mine[i:end], theirs[j:other_end]))
    return pairs


def _look(material):
    return material.ramp, material.shift, material.glow, material.gloss


def _inside(node, at, turn):
    """Um lugar e um giro do mundo, vistos de dentro de uma transformação."""
    return node.turn.T @ (at - node.at) / node.scale, node.turn.T @ turn


def _seen(model, k):
    """A peça vista de dentro da transformação dela."""
    kind, turn, at, size, material, blend, extra = model.parts[k]
    node = model.nodes[model.homes[k]]
    at, turn = _inside(node, at, turn)
    return kind, turn, at, size / node.scale, material, blend / node.scale, extra / node.scale


def _nearest_turn(basis):
    """O giro mais perto de uma matriz que deixou de ser um."""
    u, _s, v = np.linalg.svd(basis)
    if np.linalg.det(u @ v) < 0:
        u[:, 2] = -u[:, 2]
    return u @ v
