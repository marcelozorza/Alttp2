"""Folhas de quadros e desenhos avulsos.

Uma Sheet é uma imagem com todos os quadros de um personagem ou efeito, de
tamanho igual, e uma tabela que diz qual sequência ocupa quais quadros. O jogo
lê a tabela pelo recurso SpriteSheet. Um desenho avulso é um Still.
"""

import functools
import json
import pathlib

import numpy as np
from PIL import Image

from . import palette, sdf
from .tween import between

SOURCE = pathlib.Path(__file__).resolve().parents[2] / "art" / "source"
YAWS = {"down": 0.0, "up": 180.0, "side": 90.0}
SIDES = tuple(YAWS)
MAX_WIDTH = 2048


def snapped(image):
    """Troca pela mais próxima da paleta toda cor que nasceu de uma mistura."""
    solid = image[..., 3] > 0
    colors, index = np.unique(image[solid][:, :3], axis=0, return_inverse=True)
    allowed = np.array([palette.rgb(c) for c in palette.COLORS], int)
    nearest = np.array([allowed[((allowed - c) ** 2).sum(1).argmin()] for c in colors.astype(int)], np.uint8)
    if len(colors):
        image = image.copy()
        image[solid, :3] = nearest[index.ravel()]
    return image


class Still:
    """Um desenho só. frames tem uma função sem argumentos que o desenha, e recedes diz se ele é
    enfeite, que recua para a parede (sprites.behind)."""

    recedes = False

    def __init__(self, name, draw):
        self.name = name
        self.frames = [draw]

    def save(self, images):
        image = images[0]
        _check(self.name, image.shape[1], image.shape[0])
        Image.fromarray(snapped(image)).save(SOURCE / f"{self.name}.png")


class Ramp(Still):
    """Rampas da paleta em blocos de 3 pixels, uma por linha, para o jogo ler."""

    def __init__(self, name, *ramps):
        super().__init__(name, lambda: np.vstack([_strip(ramp) for ramp in ramps]))


def _strip(ramp):
    colors = np.array(palette.ramp(ramp), np.uint8)
    out = np.full((3, len(colors) * 3, 4), 255, np.uint8)
    out[..., :3] = np.repeat(colors, 3, axis=0)[None]
    return out


class Sheet:
    """size e foot em pixels de arte. foot é onde o modelo pisa, e drop, quanto
    a origem do nó fica acima disso, porque a base de colisão do personagem é
    centrada nele. Com trim, size é só a folga para desenhar, e o quadro gravado
    fica do tamanho da maior pose."""

    recedes = False

    def __init__(self, name, size, foot=None, drop=0, side=90.0, front=0.0, loose=False, trim=False, **options):
        _check(name, *size)
        self.name = name
        self.size = size
        self.foot = foot or (size[0] // 2, size[1] // 2)
        self.origin = (self.foot[0], self.foot[1] - drop)
        assert self.origin[0] % 3 == 0 and self.origin[1] % 3 == 0, f"{name}: pé fora da grade {self.origin}"
        # Quem tem o rosto chato olha de lado um pouco virado para a câmera, e
        # quem é comprido olha de frente e de costas um pouco de lado.
        self.yaws = dict(YAWS, side=side, down=front, up=180.0 - front)
        self.trim = trim
        self.frames = []
        self.clips = {}
        self.poses = {}
        # O t da pose de que saem as passagens de cada sequência.
        self.ends = {}
        self.sizes = {}
        # Fogo e fumaça podem encostar na borda do quadro sem parecer cortados.
        self.loose = loose
        self.options = options

    def clip(self, name, draws, ticks=6, loop=True):
        """Sequência de quadros. Cada draw devolve um Model ou uma imagem."""
        self.clips[name] = [len(self.frames), len(draws), ticks, int(loop)]
        self.frames += [lambda d=d: self._image(d(), 0.0) for d in draws]
        return self

    def run(self, name, draw, count, ticks=6, loop=True):
        """Uma sequência em que draw(t) recebe o quanto dela já passou."""
        return self.clip(name, [functools.partial(draw, t) for t in _moments(count, loop)], ticks, loop)

    def born(self, name, draws, ticks=3):
        """Quadros que passam uma vez só, antes de a sequência começar."""
        main, _entry, leaving = self._parts(name)
        self.clips[name] = main + [len(self.frames), len(draws), ticks] + leaving
        self.frames += [lambda d=d: self._image(d(), 0.0) for d in draws]
        return self

    def turn(self, name, pose, count=1, ticks=6, loop=True, sides=SIDES, **values):
        """A mesma pose vista de cada lado. pose(t, yaw) recebe t como em run."""
        self.poses[name] = functools.partial(pose, **values)
        # Quem toca uma vez só sai da pose em que parou.
        self.ends[name] = 0.0 if loop else _moments(count, loop)[-1]
        for side in sides:
            yaw = self.yaws[side]
            self.clips[_key(name, side, sides)] = [len(self.frames), count, ticks, int(loop)]
            for t in _moments(count, loop):
                self.frames.append(lambda t=t, yaw=yaw: self._image(pose(t, yaw, **values), yaw))
        return self

    def sized(self, name, pose, steps, **values):
        """A mesma pose em vários tamanhos, para quem cresce sem esticar o pixel. Cada
        passo traz o t da pose, de 0 a 1, o momento em que ela aparece e o tamanho."""
        for side, yaw in self.yaws.items():
            key = _key(name, side, SIDES)
            self.clips[key] = [len(self.frames), len(steps), 1, 0]
            self.sizes[key] = [[round(moment, 4), round(size, 4)] for _t, moment, size in steps]
            self.frames += [lambda t=t, size=size, yaw=yaw: self._image(pose(t, yaw, **values).grown(size), yaw) for t, _moment, size in steps]
        return self

    def enter(self, name, start, shares, ticks=3, body=None, since=0, during=None, sides=SIDES):
        """Põe antes de uma sequência a passagem que vem da pose de start. Com body, name
        é uma sequência nova, com os quadros dele, a partir do de número since, e outra
        entrada. shares vale para todo lado ou, num dicionário, para cada um. during recebe
        cada parte do caminho e devolve o que as duas poses levam a mais nela, para algo
        mudar no meio da passagem."""
        body = body or name
        for side in sides:
            (first, count, pace, loop), _entry, leaving = self._parts(_key(body, side, sides))
            passage = self._passage(start, body, shares, ticks, side, since / count, during)
            self.clips[_key(name, side, sides)] = [first + since, count - since, pace, loop] + passage + leaving
        return self

    def leave(self, name, end, shares, ticks=3, during=None, sides=SIDES):
        """Põe no fim de uma sequência a passagem que leva à pose de end. during é o de enter."""
        for side in sides:
            main, entry, _leaving = self._parts(_key(name, side, sides))
            self.clips[_key(name, side, sides)] = main + entry + self._passage(name, end, shares, ticks, side, during=during)
        return self

    def close(self, name, pose, count, ticks=3, sides=SIDES, ahead=False):
        """O mesmo que leave, com os quadros de pose(t, yaw), de 0 a 1, no lugar do caminho
        reto entre as duas poses: para o corpo que muda por partes. Com ahead, eles vêm antes da
        sequência, no lugar de enter."""
        for side in sides:
            key, yaw = _key(name, side, sides), self.yaws[side]
            main, entry, leaving = self._parts(key)
            passage = [len(self.frames), count, ticks]
            self.clips[key] = main + (passage + leaving if ahead else entry + passage)
            self.frames += [lambda t=t, yaw=yaw: self._image(pose(t, yaw), yaw) for t in _moments(count, False)]
        return self

    def _parts(self, key):
        """O miolo de uma sequência, a entrada e a saída, se já as tem."""
        clip = self.clips[key] + [0, 0, 1] * 2
        return clip[:4], clip[4:7], clip[7:10]

    def _passage(self, start, end, shares, ticks, side, arrives=0.0, during=None):
        """Um quadro para cada parte do caminho entre as duas poses, a de end no t em que
        ela chega. Devolve onde eles ficam na folha, quantos são e os ticks de cada um."""
        shares = shares[side] if isinstance(shares, dict) else shares
        first, last, yaw = self.poses[start], self.poses[end], self.yaws[side]
        leaves = self.ends[start]
        at = len(self.frames)
        for k in shares:
            more = during(k) if during else {}
            self.frames.append(lambda k=k, more=more: self._image(between(first(leaves, yaw, **more), last(arrives, yaw, **more), k), yaw))
        return [at, len(shares), ticks]

    def _image(self, drawn, yaw):
        if isinstance(drawn, np.ndarray):
            return drawn
        return sdf.render(drawn, self.size, self.foot, yaw=yaw, **self.options)

    def _trimmed(self, images):
        """Corta a sobra em volta de todos os quadros, sem sair da grade. Fica ao menos um pixel
        vazio de cada lado: um risco no ar, sem contorno, pareceria cortado na borda."""
        used = np.any([image[..., 3] > 0 for image in images], axis=0)
        ys, xs = np.nonzero(used)
        left, top = (max(0, (v.min() - 1) // 3 * 3) for v in (xs, ys))
        right, bottom = (min(size, -(-(v.max() + 2) // 3) * 3) for v, size in zip((xs, ys), self.size))
        if xs.min() == 0 or ys.min() == 0 or xs.max() + 1 == self.size[0] or ys.max() + 1 == self.size[1]:
            print(f"  aviso: {self.name} não coube na folga")
        self.size = (int(right - left), int(bottom - top))
        self.origin = (int(self.origin[0] - left), int(self.origin[1] - top))
        return [image[top:bottom, left:right] for image in images]

    def save(self, images):
        if self.trim:
            images = self._trimmed(images)
        w, h = self.size
        columns = min(len(images), max(1, MAX_WIDTH // w))
        # Perto do quadrado, para nenhuma folha passar do limite da placa.
        while columns > 1 and (columns - 1) * w >= -(-len(images) // (columns - 1)) * h:
            columns -= 1
        rows = -(-len(images) // columns)
        sheet = np.zeros((rows * h, columns * w, 4), np.uint8)
        painted = []
        for i, image in enumerate(images):
            y, x = divmod(i, columns)
            sheet[y * h : (y + 1) * h, x * w : (x + 1) * w] = image
            ys, xs = np.nonzero(image[..., 3])
            if not self.loose and not self.trim and len(ys) and (xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1):
                print(f"  aviso: {self.name} quadro {i} encosta na borda")
            box = [0, 0, 0, 0] if not len(ys) else [xs.min(), ys.min(), xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min()]
            painted.append([int(v) for v in box])
        Image.fromarray(snapped(sheet)).save(SOURCE / f"{self.name}.png")
        table = {"cell": [w, h], "foot": list(self.origin), "columns": columns, "clips": self.clips, "painted": painted}
        if self.sizes:
            table["sizes"] = self.sizes
        (SOURCE / f"{self.name}.json").write_text(json.dumps(table, separators=(",", ":")) + "\n")


def _key(name, side, sides):
    """Quem só tem um lado não o traz no nome."""
    return name if len(sides) == 1 else f"{name}_{side}"


def _moments(count, loop):
    """De 0 a 1: em laço, sem repetir o começo, e sem laço, até o fim."""
    return [i / (count if loop else max(1, count - 1)) for i in range(count)]


def _check(name, width, height):
    assert width % 3 == 0 and height % 3 == 0, f"{name}: {width}x{height} não é múltiplo de 3"
