"""Gera o editor de dungeons, um arquivo HTML único que abre no navegador.

Junta o modelo editor_template.html, os mapas das 4 dungeons (lidos por
extract_dungeons.py) e os desenhos de art/source usados como ícones.

Uso: python3 tools/editor/build_editor.py [arquivo de saída]
"""

import base64
import io
import json
import re
import sys
from pathlib import Path

from extract_dungeons import ROOT, all_dungeons
from PIL import Image

HERE = Path(__file__).resolve().parent
SOURCE = ROOT / "art" / "source"
# Lado de uma casa, em pixels de arte.
TILE = 48
# De que constante de world/tile_atlas.gd sai cada desenho, e qual da lista.
TILES = {
    "wall": ("CAP", 0), "wall_face": ("FACES", 0), "ledge": ("LEDGE", 0), "tall_ledge": ("TALL_LEDGE", 0),
    "floor": ("FLOORS", 0), "high_floor": ("FLOORS", 1), "higher_floor": ("FLOORS", 2),
}
THEMES = {"": "stone", "_castle": "castle", "_ice": "ice", "_moss": "moss"}
# Desenhos avulsos: folha e sequência, ou só a folha, quando ela é um desenho só.
SPRITES = {
    "ice": ("ice_block", "1x1"), "thick_ice": ("ice_thick", "1x1"), "locked_door": ("door_leaves", "locked_front_1"),
    "boss_door": ("door_leaves", "boss_front_1"), "gate": ("fence", "gate_down"), "chest": ("chest", "closed"),
    "icon_bomb": ("icons", "bomb"), "icon_fire": ("icons", "fire"), "icon_spring": ("icons", "spring"),
    "icon_heart": ("icons", "heart"), "icon_key": ("icons", "key"), "icon_boss_key": ("icons", "boss_key"),
    "giorgino_stand_down": ("giorgino", "idle_down"), "heavy_block": ("heavy_block", "still"),
    "floor_switch": ("floor_switch", "up"), "crate": ("crate", None), "message_plate": ("message_plate", "idle"),
    "message_plate_lit": ("message_plate", "lit"),
}


def frame(sheet: str, clip: str | None) -> Image.Image:
    """Primeiro quadro da sequência, sem a sobra transparente em volta."""
    image = Image.open(SOURCE / f"{sheet}.png").convert("RGBA")
    if clip:
        table = json.loads((SOURCE / f"{sheet}.json").read_text(encoding="utf-8"))
        width, height = table["cell"]
        row, column = divmod(table["clips"][clip][0], table["columns"])
        image = image.crop((column * width, row * height, (column + 1) * width, (row + 1) * height))
    return image.crop(image.getbbox())


def actor_sprites() -> dict:
    """Folha de cada inimigo e chefe, pelo caractere do mapa.

    Segue a cena que progression/map_legend.gd liga a cada caractere e pega a
    primeira folha de art/ dessa cena. Assim, um inimigo redesenhado ou com
    desenho de outro nome aparece no editor ao gerar de novo.
    """
    legend = (ROOT / "progression/map_legend.gd").read_text(encoding="utf-8")
    result = {}
    for char, scene in re.findall(r'"(.)": "res://(enemies/\w+\.tscn)"', legend):
        found = re.search(r"res://art/(\w+)\.res", (ROOT / scene).read_text(encoding="utf-8"))
        if found:
            result[char] = found.group(1)
    return result


def atlas_cells() -> dict:
    """Casa de cada desenho de TILES no atlas dos temas. O piso tem mais uma, a
    vizinha da direita, para o editor alternar as duas."""
    source = (ROOT / "world/tile_atlas.gd").read_text(encoding="utf-8")
    result = {}
    for name, (constant, index) in TILES.items():
        line = re.search(rf"^const {constant}\b.*", source, re.M).group(0)
        x, y = map(int, re.findall(r"Vector2i\((\d+), (\d+)\)", line)[index])
        result[name] = (x, y)
        if constant == "FLOORS":
            result[name + "_alt"] = (x + 1, y)
    return result


def images() -> dict:
    result = {name: frame(*where) for name, where in SPRITES.items()}
    for sheet in actor_sprites().values():
        clips = json.loads((SOURCE / f"{sheet}.json").read_text(encoding="utf-8"))["clips"]
        result[sheet] = frame(sheet, "idle_down" if "idle_down" in clips else next(iter(clips)))
    cells = atlas_cells()
    for suffix, theme in THEMES.items():
        atlas = Image.open(SOURCE / f"tiles_{theme}.png").convert("RGBA")
        for name, (x, y) in cells.items():
            result[name + suffix] = atlas.crop((x * TILE, y * TILE, (x + 1) * TILE, (y + 1) * TILE))
        result["cracked_wall" + suffix] = frame(f"breach_{theme}", "1x1").crop((0, 0, TILE, TILE))
    return result


def as_data(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "editor_de_dungeons.html"
    sprites = {name: as_data(image) for name, image in images().items()}
    payload = {"dungeons": all_dungeons(), "sprites": sprites, "actorSprites": actor_sprites()}
    template = (HERE / "editor_template.html").read_text(encoding="utf-8")
    html = template.replace("/*DATA*/null", json.dumps(payload, ensure_ascii=False))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(out, round(len(html) / 1024), "KB")


if __name__ == "__main__":
    main()
