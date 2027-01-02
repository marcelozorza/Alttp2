"""A letra grande do Giorgino, a dos títulos e das opções do menu.

Ela tem 28 pixels de maiúscula e é desenhada na própria grade, traço a traço, sem
ampliar a letra pequena: o traço em pé é mais grosso que o deitado, e as quinas de
fora são redondas. As medidas contam do alto da maiúscula: a minúscula começa na
linha LOW, as duas pousam na BASE, e as pernas vão até a DEEP."""

import numpy as np

# Linhas acima da maiúscula, para os acentos, e o alto da grade.
ABOVE, TALL = 12, 48
LOW, BASE, DEEP = 8, 28, 36
# Grossura do traço em pé, do deitado e do inclinado, na horizontal.
STEM, BAR, SLANT = 5, 4, 6
# Raio da quina por fora e por dentro.
OUTER, INNER = 7, 3
ALL = ("tl", "tr", "bl", "br")


class Pen:
    """Uma letra em construção. Os intervalos são abertos no fim, como os do Python."""

    def __init__(self, width):
        self.ink = np.zeros((TALL, width), bool)
        self.down, self.across = np.mgrid[0:TALL, 0:width]
        self.down = self.down - ABOVE

    def _box(self, x0, y0, x1, y1, radius=0, corners=()):
        inside = (self.across >= x0) & (self.across < x1) & (self.down >= y0) & (self.down < y1)
        for corner in corners:
            dx = x0 + radius - self.across - 0.5 if corner[1] == "l" else self.across + 0.5 - x1 + radius
            dy = y0 + radius - self.down - 0.5 if corner[0] == "t" else self.down + 0.5 - y1 + radius
            inside &= ~((dx > 0) & (dy > 0) & (dx**2 + dy**2 > radius**2))
        return inside

    def bar(self, x0, y0, x1, y1):
        self.ink |= self._box(x0, y0, x1, y1)
        return self

    def cut(self, x0, y0, x1, y1):
        self.ink &= ~self._box(x0, y0, x1, y1)
        return self

    def loop(self, x0, y0, x1, y1, corners=ALL, hollow=None):
        """Uma volta fechada. hollow estica o miolo para fora de um lado, que fica aberto."""
        hx0, hy0, hx1, hy1 = hollow or (x0 + STEM, y0 + BAR, x1 - STEM, y1 - BAR)
        hole = self._box(hx0, hy0, hx1, hy1, INNER, corners)
        self.ink |= self._box(x0, y0, x1, y1, OUTER, corners) & ~hole
        return self

    def arch(self, x0, y0, x1, y1, corners=("tl", "tr")):
        """Volta aberta embaixo."""
        return self.loop(x0, y0, x1, y1, corners, (x0 + STEM, y0 + BAR, x1 - STEM, y1))

    def cup(self, x0, y0, x1, y1, corners=("bl", "br")):
        """Volta aberta em cima."""
        return self.loop(x0, y0, x1, y1, corners, (x0 + STEM, y0, x1 - STEM, y1 - BAR))

    def slope(self, x0, y0, x1, y1, wide=SLANT):
        """Traço inclinado, com o lado esquerdo em x0 no alto e em x1 embaixo."""
        way = (self.down + 0.5 - y0) / (y1 - y0)
        left = np.floor(x0 + (x1 - x0) * way + 0.5)
        self.ink |= (self.down >= y0) & (self.down < y1) & (self.across >= left) & (self.across < left + wide)
        return self

    def dots(self, x0, y0, rows):
        """Pixel a pixel, para o que é pequeno demais para os traços."""
        for dy, row in enumerate(rows.split("/")):
            for dx, bit in enumerate(row):
                self.ink[ABOVE + y0 + dy, x0 + dx] |= bit == "#"
        return self

    def add(self, other, flip_x=False, flip_y=False):
        """Junta outra letra, espelhada ou de cabeça para baixo entre o alto e a base."""
        ink = other.ink[:, ::-1] if flip_x else other.ink
        if flip_y:
            ink = np.vstack([np.zeros_like(ink[:ABOVE]), ink[ABOVE : ABOVE + BASE][::-1], np.zeros_like(ink[ABOVE + BASE :])])
        self.ink |= ink
        return self


def _snake(width, top, half):
    """O S: a volta de cima abre à direita, e a de baixo, à esquerda."""
    middle = (top + BASE - BAR) // 2
    upper = Pen(width).loop(0, top, width, middle + BAR, ("tl", "tr", "bl")).cut(width - STEM - 2, top + half, width, BASE)
    lower = Pen(width).loop(0, middle, width, BASE, ("tr", "bl", "br")).cut(0, 0, STEM + 2, BASE - half)
    return upper.add(lower)


def _twice(pen):
    """Um traço e o espelho dele."""
    return pen.add(pen, flip_x=True)


def _tail(pen):
    """A perna do g e do y, que volta para a esquerda."""
    return pen.loop(0, 18, 17, DEEP, ("bl", "br"), (0, 18, 17 - STEM, DEEP - BAR))


def _capitals():
    m = _twice(Pen(25).slope(1, 0, 10, 17, 5)).bar(0, 0, STEM, BASE).bar(20, 0, 25, BASE)
    return {
        "A": Pen(19).arch(0, 0, 19, BASE).bar(0, 15, 19, 19),
        "B": Pen(19).loop(0, 0, 18, 16, ("tr", "br")).loop(0, 12, 19, BASE, ("tr", "br")),
        "C": Pen(18).loop(0, 0, 18, BASE).cut(12, 9, 18, 19),
        "D": Pen(19).loop(0, 0, 19, BASE, ("tr", "br")),
        "E": Pen(17).bar(0, 0, STEM, BASE).bar(0, 0, 17, BAR).bar(0, 12, 14, 16).bar(0, 24, 17, BASE),
        "F": Pen(17).bar(0, 0, STEM, BASE).bar(0, 0, 17, BAR).bar(0, 12, 14, 16),
        "G": Pen(19).loop(0, 0, 19, BASE).cut(13, 9, 19, 14).bar(10, 14, 19, 18),
        "H": Pen(19).bar(0, 0, STEM, BASE).bar(14, 0, 19, BASE).bar(0, 12, 19, 16),
        "I": Pen(13).bar(4, 0, 9, BASE).bar(0, 0, 13, BAR).bar(0, 24, 13, BASE),
        "J": Pen(17).cup(0, 0, 17, BASE).cut(0, 0, STEM, 18).bar(7, 0, 17, BAR),
        "K": Pen(19).bar(0, 0, STEM, BASE).slope(13, 0, 4, 15).slope(4, 12, 13, BASE),
        "L": Pen(17).bar(0, 0, STEM, BASE).bar(0, 24, 17, BASE),
        "M": m,
        "N": Pen(20).bar(0, 0, STEM, BASE).bar(15, 0, 20, BASE).slope(0, 0, 14, BASE),
        "O": Pen(19).loop(0, 0, 19, BASE),
        "P": Pen(19).loop(0, 0, 19, 17, ("tr", "br")).bar(0, 0, STEM, BASE),
        "Q": Pen(20).loop(0, 0, 19, BASE).slope(8, 17, 15, 32),
        "R": Pen(19).loop(0, 0, 19, 17, ("tr", "br")).bar(0, 0, STEM, BASE).slope(6, 15, 13, BASE),
        "S": _snake(19, 0, 9),
        "T": Pen(19).bar(0, 0, 19, BAR).bar(7, 0, 12, BASE),
        "U": Pen(19).cup(0, 0, 19, BASE),
        "V": _twice(Pen(19).slope(0, 0, 7, BASE, 5)),
        "W": Pen(25).add(m, flip_y=True),
        "X": _twice(Pen(19).slope(0, 0, 13, BASE)),
        "Y": _twice(Pen(19).slope(0, 0, 7, 15, 5)).bar(7, 13, 12, BASE),
        "Z": Pen(18).bar(0, 0, 18, BAR).bar(0, 24, 18, BASE).slope(12, 2, 0, 26),
    }


def _small():
    stem_i = Pen(5).bar(0, LOW, STEM, BASE)
    n = Pen(17).arch(0, LOW, 17, BASE, ("tr",))
    p = Pen(17).loop(0, LOW, 17, BASE, ("tr", "br")).bar(0, LOW, STEM, DEEP)
    b = Pen(17).loop(0, LOW, 17, BASE, ("tr", "br")).bar(0, 0, STEM, BASE)
    u = Pen(17).cup(0, LOW, 17, BASE, ("bl",))
    return {
        "a": Pen(17).arch(0, LOW, 17, BASE).cut(0, 12, 12, BASE).cut(0, 0, 2, 14).loop(0, 16, 17, BASE, ("tl", "bl")),
        "b": b,
        "c": Pen(16).loop(0, LOW, 16, BASE).cut(11, 14, 16, 22),
        "d": Pen(17).add(b, flip_x=True),
        "e": Pen(17).loop(0, LOW, 17, BASE).bar(0, 16, 17, 20).cut(12, 20, 17, 23),
        "f": Pen(13).arch(3, 0, 22, BASE, ("tl",)).bar(0, LOW, 12, 12),
        "g": _tail(Pen(17).loop(0, LOW, 17, BASE, ("tl", "bl"))),
        "h": Pen(17).arch(0, LOW, 17, BASE, ("tr",)).bar(0, 0, STEM, BASE),
        "i": Pen(5).add(stem_i).bar(0, 0, STEM, STEM),
        "j": Pen(10).loop(-8, LOW, 10, DEEP, ("br",), (-8, 0, STEM, DEEP - BAR)).bar(5, 0, 10, STEM),
        "k": Pen(17).bar(0, 0, STEM, BASE).slope(11, LOW, 4, 20).slope(5, 16, 11, BASE),
        "l": Pen(9).cup(0, 0, 20, BASE, ("bl",)),
        "m": Pen(27).arch(0, LOW, 16, BASE, ("tr",)).arch(11, LOW, 27, BASE, ("tr",)),
        "n": n,
        "o": Pen(17).loop(0, LOW, 17, BASE),
        "p": p,
        "q": Pen(17).add(p, flip_x=True),
        "r": Pen(13).arch(0, LOW, 18, BASE, ("tr",)).cut(STEM, 14, 13, BASE),
        "s": _snake(16, LOW, 6),
        "t": Pen(13).cup(3, 2, 24, BASE, ("bl",)).bar(0, LOW, 12, 12),
        "u": u,
        "v": _twice(Pen(17).slope(0, LOW, 6, BASE, 5)),
        "w": Pen(27).cup(0, LOW, 16, BASE).cup(11, LOW, 27, BASE),
        "x": _twice(Pen(17).slope(0, LOW, 11, BASE)),
        "y": _tail(Pen(17).cup(0, LOW, 17, BASE, ("bl",))),
        "z": Pen(16).bar(0, LOW, 16, 12).bar(0, 24, 16, BASE).slope(10, 10, 0, 26),
    }


def _figures():
    six = Pen(18).loop(0, 0, 18, BASE).cut(12, 9, 18, 14).loop(0, 11, 18, BASE)
    return {
        "0": Pen(18).loop(0, 0, 18, BASE),
        "1": Pen(18).bar(7, 0, 12, BASE).slope(6, 0, 2, 8, 5).bar(2, 24, 17, BASE),
        "2": Pen(18).loop(0, 0, 18, 30, ("tl", "tr")).cut(0, 9, 12, 40).cut(0, 14, 18, 40).slope(12, 13, 0, 27).bar(0, 24, 18, BASE),
        "3": Pen(18).loop(0, 0, 18, 16, ("tl", "tr", "br")).loop(0, 12, 18, BASE, ("tr", "br", "bl")).cut(0, 8, 6, 20),
        "4": Pen(19).slope(9, 0, 0, 20).bar(0, 17, 19, 21).bar(11, 9, 16, BASE),
        "5": Pen(18).loop(0, 11, 18, BASE, ("tr", "br", "bl")).cut(0, 15, 6, 20).bar(0, 0, STEM, 15).bar(0, 0, 17, BAR),
        "6": six,
        "7": Pen(18).bar(0, 0, 18, BAR).slope(12, 2, 4, BASE),
        "8": Pen(18).loop(0, 0, 18, 16).loop(0, 12, 18, BASE),
        "9": Pen(18).add(Pen(18).add(six, flip_y=True), flip_x=True),
    }


def _marks():
    dot = (0, 23, STEM, BASE)
    less = Pen(14).slope(8, 6, 0, 15).slope(0, 14, 8, 23)
    return {
        ".": Pen(5).bar(*dot),
        ",": Pen(6).bar(1, 23, 6, BASE).slope(1, BASE, -1, 33, 4),
        ":": Pen(5).bar(*dot).bar(0, 10, STEM, 15),
        "!": Pen(5).bar(*dot).bar(0, 0, STEM, 19),
        "?": Pen(17).loop(0, 0, 17, 30, ("tl", "tr")).cut(0, 8, 12, 40).cut(0, 11, 17, 40).slope(11, 10, 6, 17, 6).bar(6, 16, 11, 19).bar(6, 23, 11, BASE),
        "-": Pen(11).bar(0, 14, 11, 18),
        "'": Pen(5).bar(0, 0, STEM, 9),
        '"': Pen(14).bar(0, 0, STEM, 9).bar(9, 0, 14, 9),
        "(": Pen(9).loop(0, -2, 20, 32, ("tl", "bl")),
        ")": Pen(9).add(Pen(9).loop(0, -2, 20, 32, ("tl", "bl")), flip_x=True),
        "/": Pen(17).slope(12, 0, 0, BASE, 5),
        "+": Pen(17).bar(0, 14, 17, 18).bar(6, 7, 11, 25),
        "=": Pen(16).bar(0, 10, 16, 14).bar(0, 18, 16, 22),
        "%": Pen(24).loop(0, 0, 12, 13, ALL, (4, 4, 8, 9)).loop(12, 15, 24, BASE, ALL, (16, 19, 20, 24)).slope(16, 0, 3, BASE, 5),
        "<": less,
        ">": Pen(14).add(less, flip_x=True),
        "º": Pen(12).loop(0, 0, 12, 12, ALL, (4, 4, 8, 8)).bar(0, 16, 12, 19),
    }


GLYPHS = {**_capitals(), **_small(), **_figures(), **_marks()}

ACCENTS = {
    "acute": ".....####/....####./...####../..####.../.####....",
    "grave": "####...../.####..../..####.../...####../....####.",
    "circ": "....###..../...#####.../..#######../.####.####./####...####",
    "tilde": "..#####......./.########...##/##############/##...########./.......#####..",
}
CEDILLA = ".###./..###/..###/####."


def glyph(base, accent=None, cedilla=False):
    """A letra como máscara de TALL linhas. O acento fica no meio dela, com pelo menos um
    pixel livre acima do corpo."""
    pen = GLYPHS[base]
    if not (accent or cedilla):
        return pen.ink
    if cedilla:
        out = Pen(pen.ink.shape[1]).add(pen)
        return out.dots(pen.ink.shape[1] // 2 - 2, BASE, CEDILLA).ink
    rows = ACCENTS[accent].split("/")
    wide = max(pen.ink.shape[1], len(rows[0]))
    out = Pen(wide)
    left = (wide - pen.ink.shape[1]) // 2
    out.ink[:, left : left + pen.ink.shape[1]] = pen.ink
    top = (0 if base.isupper() else LOW) - len(rows) - 3
    if base == "i":
        out.cut(0, -ABOVE, wide, LOW)
    return out.dots((wide - len(rows[0])) // 2, top, "/".join(rows)).ink
