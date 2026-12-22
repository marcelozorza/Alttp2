"""Folhas de quadros e desenhos avulsos.

Uma Sheet é uma imagem com todos os quadros de um personagem ou efeito, de
tamanho igual, e uma tabela que diz qual sequência ocupa quais quadros. O jogo
lê a tabela pelo recurso SpriteSheet. Um desenho avulso é um Still.
"""

import json
import pathlib

import numpy as np
from PIL import Image

from . import palette, sdf

SOURCE = pathlib.Path(__file__).resolve().parents[2] / "art" / "source"
YAWS = {"down": 0.0, "up": 180.0, "side": 90.0}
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
    """Um desenho só. frames tem uma função sem argumentos que o desenha."""

    def __init__(self, name, draw):
        self.name = name
        self.frames = [draw]

    def save(self, images):
        image = images[0]
        _check(self.name, image.shape[1], image.shape[0])
        Image.fromarray(snapped(image)).save(SOURCE / f"{self.name}.png")


class Sheet:
    """size e foot em pixels de arte. foot é onde o modelo pisa, e drop, quanto
    a origem do nó fica acima disso, porque a base de colisão do personagem é
    centrada nele."""

    def __init__(self, name, size, foot=None, drop=0, side=90.0, loose=False, **options):
        _check(name, *size)
        self.name = name
        self.size = size
        self.foot = foot or (size[0] // 2, size[1] // 2)
        self.origin = (self.foot[0], self.foot[1] - drop)
        assert self.origin[0] % 3 == 0 and self.origin[1] % 3 == 0, f"{name}: pé fora da grade {self.origin}"
        # Quem tem o rosto chato olha de lado um pouco virado para a câmera.
        self.yaws = dict(YAWS, side=side)
        self.frames = []
        self.clips = {}
        # Fogo e fumaça podem encostar na borda do quadro sem parecer cortados.
        self.loose = loose
        self.options = options

    def clip(self, name, draws, ticks=6, loop=True):
        """Sequência de quadros. Cada draw devolve um Model ou uma imagem."""
        self.clips[name] = [len(self.frames), len(draws), ticks, int(loop)]
        self.frames += [lambda d=d: self._image(d(), 0.0) for d in draws]
        return self

    def turn(self, name, pose, count=1, ticks=6, loop=True, sides=("down", "up", "side"), **values):
        """A mesma pose vista de cada lado. pose(t, yaw) recebe t de 0 a 1:
        em laço, sem repetir o começo, e sem laço, do primeiro ao último."""
        for side in sides:
            yaw = self.yaws[side]
            key = name if len(sides) == 1 else f"{name}_{side}"
            self.clips[key] = [len(self.frames), count, ticks, int(loop)]
            for i in range(count):
                t = i / count if loop else i / max(1, count - 1)
                self.frames.append(lambda t=t, yaw=yaw: self._image(pose(t, yaw, **values), yaw))
        return self

    def _image(self, drawn, yaw):
        if isinstance(drawn, np.ndarray):
            return drawn
        return sdf.render(drawn, self.size, self.foot, yaw=yaw, **self.options)

    def save(self, images):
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
            if not self.loose and len(ys) and (xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1):
                print(f"  aviso: {self.name} quadro {i} encosta na borda")
            box = [0, 0, 0, 0] if not len(ys) else [xs.min(), ys.min(), xs.max() + 1 - xs.min(), ys.max() + 1 - ys.min()]
            painted.append([int(v) for v in box])
        Image.fromarray(snapped(sheet)).save(SOURCE / f"{self.name}.png")
        table = {"cell": [w, h], "foot": list(self.origin), "columns": columns, "clips": self.clips, "painted": painted}
        (SOURCE / f"{self.name}.json").write_text(json.dumps(table, separators=(",", ":")) + "\n")


def _check(name, width, height):
    assert width % 3 == 0 and height % 3 == 0, f"{name}: {width}x{height} não é múltiplo de 3"
