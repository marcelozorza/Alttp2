"""Folha de contato: monta desenhos de art/source lado a lado, ampliados,
sobre um fundo de tile, para olhar a arte sem abrir o jogo.

Uso: python3 tools/art/sheet.py saida.png [--bg floor] [--scale 4] nome...

Um nome com "+" empilha desenhos na mesma casa (ex.: wall_face+torch).
Precisa do Pillow. Só para conferência, não faz parte do jogo.
"""

import sys

from PIL import Image

from canvas import load
from palette import rgb


def stamp(image, canvas, x0, y0):
    for y in range(canvas.h):
        for x in range(canvas.w):
            color = canvas.p[y][x]
            if color and 0 <= x0 + x < image.width and 0 <= y0 + y < image.height:
                image.putpixel((x0 + x, y0 + y), rgb(color) + (255,))


def main():
    args = sys.argv[1:]
    output = args.pop(0)
    bg, scale = None, 4
    names = []
    while args:
        arg = args.pop(0)
        if arg == "--bg":
            bg = load(args.pop(0))
        elif arg == "--scale":
            scale = int(args.pop(0))
        else:
            names.append(arg)
    groups = [[load(n) for n in name.split("+")] for name in names]
    cell_w = max(max(c.w for c in g) for g in groups) + 8
    cell_h = max(max(c.h for c in g) for g in groups) + 8
    cell_w += -cell_w % 32
    cell_h += -cell_h % 32
    image = Image.new("RGBA", (cell_w * len(groups), cell_h), (30, 24, 30, 255))
    if bg:
        for y in range(0, image.height, bg.h):
            for x in range(0, image.width, bg.w):
                stamp(image, bg, x, y)
    for i, group in enumerate(groups):
        for canvas in group:
            stamp(image, canvas, i * cell_w + (cell_w - canvas.w) // 2, cell_h - 4 - canvas.h)
    image = image.resize((image.width * scale, image.height * scale), Image.NEAREST)
    image.save(output)


if __name__ == "__main__":
    main()
