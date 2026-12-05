"""Prévia do mundo de chegada (overworld_world.py) com os inimigos, as placas
e o Giorgino no início: grava o mapa inteiro e recorta telas de 640x360.

Uso: python3 tools/art/overworld_lush_preview.py pasta/
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

import overworld_world as Wd  # noqa: E402
from canvas import load  # noqa: E402

T = Wd.T
OUT = pathlib.Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

img = Wd.GROUND.copy()
plate = Wd.to_img(load("message_plate"))
for px_, py_ in Wd.PLATES:
    img.alpha_composite(plate, (int(px_ * T - plate.width / 2), int(py_ * T - plate.height / 2)))
layer = [(base, Wd.spr(name), left, top) for base, name, left, top in Wd.OBJ]
for _, x, y, name, enabled in Wd.ENTRANCES:
    if not enabled:
        continue
    sp = Wd.spr(name)
    base = (y + 1) * T + 6
    layer.append((base, sp, int((x + 1) * T - sp.width / 2), base - sp.height))
for name, (x, y), dy in (("save_stone", Wd.SAVE_STONE, 12), ("giorgino_down", Wd.START, 12)):
    sp = Wd.to_img(load(name))
    layer.append(((y + 0.5) * T + dy, sp, int((x + 0.5) * T - sp.width / 2), int((y + 0.5) * T + dy - sp.height)))
for name, x, y in Wd.ENEMIES:
    sp = Wd.to_img(load(name))
    layer.append(((y + 1) * T, sp, int(x * T + 16 - sp.width / 2), (y + 1) * T - sp.height))
layer.sort(key=lambda o: o[0])
for _, sp, ox, oy in layer:
    img.alpha_composite(sp, (ox, oy))

img.save(OUT / "mapa_completo.png")
img.resize((Wd.PW // 2, Wd.PH // 2), Image.LANCZOS).save(OUT / "mapa_completo_metade.png")
for name, (cx, cy) in {
    "tela_inicio": (40, 40),
    "tela_encruzilhada": (44, 30),
    "tela_caverna": (58, 23),
    "tela_ruinas": (16, 32),
    "tela_planalto": (40, 13),
    "tela_dungeons": (40, 6),
}.items():
    x0 = max(0, min(Wd.PW - 640, cx * T - 320))
    y0 = max(0, min(Wd.PH - 360, cy * T - 180))
    img.crop((x0, y0, x0 + 640, y0 + 360)).resize((1280, 720), Image.NEAREST).save(OUT / (name + ".png"))
print("\n".join(Wd.game_map()))
