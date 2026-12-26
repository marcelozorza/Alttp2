"""Gera os desenhos do jogo em art/source/.

    python3 -m tools.pixel.build              gera tudo
    python3 -m tools.pixel.build giorgino     só os que começam com o nome
    python3 -m tools.pixel.build --folha f.png giorgino
                                              e monta uma folha para olhar

Depois, tools/build_art.gd monta os recursos do Godot.
"""

import importlib
import multiprocessing
import pkgutil
import sys
import time

import numpy as np
from PIL import Image

from . import sprites

ITEMS = []


def collect(prefixes):
    """Junta os desenhos de cada módulo de tools/pixel/sprites."""
    found = {}
    for module in pkgutil.iter_modules(sprites.__path__):
        for item in importlib.import_module(f"{sprites.__name__}.{module.name}").items():
            assert item.name not in found, f"dois desenhos com o nome {item.name}"
            found[item.name] = item
    chosen = [i for n, i in sorted(found.items()) if not prefixes or any(n.startswith(p) for p in prefixes)]
    return chosen


def _work(job):
    item, frame = job
    return item, frame, ITEMS[item].frames[frame]()


def _contact(results, path, zoom=2):
    """Folha de contato com todos os quadros, sobre um fundo neutro."""
    images = [im for frames in results for im in frames]
    width, x, y, row = 1500 // zoom, 0, 0, 0
    places = []
    for im in images:
        h, w = im.shape[:2]
        if x + w > width and x:
            x, y, row = 0, y + row + 2, 0
        places.append((x, y))
        x, row = x + w + 2, max(row, h)
    out = Image.new("RGBA", (max(width, max(i.shape[1] for i in images)), y + row), (76, 85, 115, 255))
    for im, place in zip(images, places):
        out.alpha_composite(Image.fromarray(im), place)
    out.resize((out.width * zoom, out.height * zoom), 0).convert("RGB").save(path)


def main():
    args = sys.argv[1:]
    sheet, zoom = None, 2
    if "--folha" in args:
        at = args.index("--folha")
        sheet = args[at + 1]
        del args[at : at + 2]
    if "--zoom" in args:
        at = args.index("--zoom")
        zoom = int(args[at + 1])
        del args[at : at + 2]
    start = time.time()
    ITEMS[:] = collect(args)
    jobs = [(i, f) for i, item in enumerate(ITEMS) for f in range(len(item.frames))]
    results = [[None] * len(item.frames) for item in ITEMS]
    missing = [len(item.frames) for item in ITEMS]
    with multiprocessing.get_context("fork").Pool() as pool:
        for i, f, image in pool.imap_unordered(_work, jobs, chunksize=2):
            results[i][f] = np.asarray(image)
            missing[i] -= 1
            # Cada desenho é gravado assim que fica pronto.
            if not missing[i]:
                ITEMS[i].save(results[i])
    if sheet:
        _contact(results, sheet, zoom)
    print(f"{len(ITEMS)} desenhos, {len(jobs)} quadros em {time.time() - start:.1f} s")


if __name__ == "__main__":
    main()
