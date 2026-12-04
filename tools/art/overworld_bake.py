"""Grava o mundo de chegada que o jogo usa, a partir de overworld_world.py:

- world/overworld/ground.png: o chão inteiro numa imagem (grama, caminhos,
  rio, barranco, escada, pontes, cascata e os enfeites miúdos);
- world/overworld/world_layout.gd: o mapa de casas do jogo e a lista dos
  objetos desenhados por cima do chão (árvores, pedras, ruínas, caverna),
  já na ordem de desenho.

Uso: python3 tools/art/overworld_bake.py && python3 tools/pixel_svg.py
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import overworld_world as Wd  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "world" / "overworld"

Wd.GROUND.save(OUT / "ground.png", optimize=True)
names = sorted({name for _, name, _, _ in Wd.OBJ})
lines = [
    "class_name WorldLayout",
    "## Gerado por tools/art/overworld_bake.py. Não editar à mão: mude",
    "## tools/art/overworld_world.py e rode o script de novo.",
    "##",
    "## MAP é o mapa de casas do mundo de chegada. Legenda: \"#\" mata e barranco,",
    "## \"~\" água, \"o\" objeto (árvore, pedra, ruína), \".\" grama, \",\" caminho,",
    "## ponte e escada, os algarismos as entradas (duas casas cada, com o número",
    "## do capítulo), \"@\" o início, \"S\" a pedra de salvamento e as letras dos",
    "## inimigos de progression/map_legend.gd.",
    "##",
    "## SPRITES são os desenhos dos objetos, em art/. OBJECTS tem três números",
    "## por objeto: o desenho, em SPRITES, e o canto superior esquerdo, em",
    "## pixels. Vem em ordem do pé, de cima para baixo, que é a de desenho.",
    "",
    "const MAP := [",
]
lines += ['\t"%s",' % row for row in Wd.game_map()]
lines += ["]", "", "const SPRITES := ["]
lines += ['\t"%s",' % n for n in names]
lines += ["]", "", "const OBJECTS := ["]
for _, name, left, top in Wd.OBJ:
    lines.append("\t[%d, %d, %d]," % (names.index(name), left, top))
lines += ["]", ""]
(OUT / "world_layout.gd").write_text("\n".join(lines), encoding="utf-8")
print("objetos", len(Wd.OBJ), "desenhos", len(names))
