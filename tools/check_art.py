"""Confere os desenhos do jogo em art/source e os recursos em art.

- Os lados de cada PNG são múltiplos de 3, porque a arte tem uma vez e meia o
  tamanho do mundo (util/art_texture.gd).
- Toda cor vem da paleta mestra (tools/pixel/palette.py).
- Cada folha tem a tabela dela, com os quadros dentro da imagem e a origem em
  pixel par do mundo.
- Nenhum desenho acaba num corte reto na borda do quadro dele.
- As linhas de um piso não caem de novo no mesmo lugar da tela poucos quadros depois, com o
  Giorgino andando: pareceriam paradas, e o resto do piso, piscando.
- Cada desenho tem o recurso art/<nome>.res, e nenhum recurso sobra. Se o
  recurso acompanha o PNG quem confere é o Godot:
  godot --headless --path . -s res://tools/build_art.gd -- conferir
- Todo desenho é usado por algum script, cena ou material.
- O enfeite de dungeon, que não se usa, recua para a parede
  (tools/pixel/backdrop.py): a cor viva é do que se usa.
- A posição dos objetos do mundo (world/overworld/world_layout.gd) é a que
  tools/pixel/world/place.py gera.

Uso: python3 tools/check_art.py
Sai com erro se houver alguma linha ERRO.
"""

import json
import pathlib
import re
import sys

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.pixel import build, palette  # noqa: E402
from tools.pixel.world import place  # noqa: E402

SOURCE = ROOT / "art" / "source"
OUTPUT = ROOT / "art"
# Famílias pedidas pelo nome montado em tempo de execução.
FAMILIES = {
    f"{name}_": f"{name}_%s.res"
    for name in ("tiles", "breach", "rubble", "corners", "patches", "landmarks", "trail", "threshold", "doorway", "stairwell", "tones", "pillar", "railing", "pedestal", "sconce", "den", "fish", "ui")
}
# O chão que machuca, um desenho por tipo e tamanho de trecho (mechanics/hurt_floor.gd).
FAMILIES["hurt_"] = "hurt_%s_%dx%d.res"
# O enfeite pedido pelo nome do tema, e o que um tema usa e não é enfeite: piso, buraco, coluna,
# neve encostada na parede, fogo, luz e a sombra da pá do moinho.
DECOR = ("corners_", "pedestal_", "sconce_")
GROUND = re.compile(r"(arena|pit|pillar|drift|ice|sun)\w+|\w*(light|shaft|flame|track|sail)|burrows|runner")
# Lados em que o desenho encosta na borda do quadro de propósito: o que continua na
# peça vizinha, a chama que sai da tocha e o retrato, que acaba no peito.
OPEN_SIDES = {
    r"fence_sill|threshold_\w+|rail|\w+_loop": ("cima", "baixo", "esquerda", "direita"),
    r"(\w+_)?flame|\w+_hero": ("baixo",),
}
# Quantos pixels, sem contar os escuros do contorno, podem tocar um lado do quadro.
TOUCHING = 3
OUTLINE = 45
# Onde ficam os três pisos na folha do tema (world/tile_atlas.gd), em blocos de doze casas, quantos
# quadros o olho junta, e que parte das linhas pode se repetir neles. O moinho tinha 0,70, e os outros
# temas ficam abaixo de 0,40.
FLOORS, BLOCK, SEEN, REPEATED = ((0, 12), (0, 24), (12, 24)), 12 * 48, 6, 0.5


def codes(rgb):
    return (rgb[..., 0].astype(int) << 16) | (rgb[..., 1].astype(int) << 8) | rgb[..., 2]


def cut_problems(name, image, across, down):
    """Os lados do quadro em que o desenho foi cortado, com o primeiro quadro em que isso acontece."""
    rows, columns = image.shape[0] // down, image.shape[1] // across
    cells = image[: rows * down, : columns * across].reshape(rows, down, columns, across, 4)
    inside = (cells[..., 3] > 0) & (cells[..., :3] @ np.array([0.299, 0.587, 0.114]) > OUTLINE)
    edges = {
        "cima": inside[:, 0],
        "baixo": inside[:, -1],
        "esquerda": inside[..., 0].transpose(0, 2, 1),
        "direita": inside[..., -1].transpose(0, 2, 1),
    }
    meant = [side for family, sides in OPEN_SIDES.items() if re.fullmatch(family, name) for side in sides]
    for side, touching in edges.items():
        cut = np.flatnonzero(touching.sum(axis=2) > TOUCHING)
        if len(cut) and side not in meant:
            yield f"o quadro {cut[0]} está cortado na borda ({side})"


def image_problems(path, allowed):
    image = np.asarray(Image.open(path).convert("RGBA"))
    height, width = image.shape[:2]
    if width % 3 or height % 3:
        yield f"{width}x{height} não é múltiplo de 3"
    strange = np.setdiff1d(codes(image[image[..., 3] > 0]), allowed)
    if len(strange):
        yield "cores fora da paleta mestra: " + ", ".join(f"#{c:06x}" for c in strange[:5])
    table_path = path.with_suffix(".json")
    if not table_path.exists():
        return
    table = json.loads(table_path.read_text(encoding="utf-8"))
    across, down = table["cell"]
    if any(side % 3 for side in table["foot"]):
        yield f"a origem {table['foot']} não é múltipla de 3"
    if table["columns"] * across != width or height % down:
        yield f"a tabela não bate com a imagem de {width}x{height}"
        return
    yield from cut_problems(path.stem, image, across, down)
    count = table["columns"] * (height // down)
    for name, clip in table["clips"].items():
        # O miolo e, em quem tem passagens, a entrada e a saída.
        runs = [clip[:3], *(clip[k : k + 3] for k in range(4, len(clip), 3))]
        if clip[1] < 1 or any(first + frames > count or ticks < 1 for first, frames, ticks in runs):
            yield f"a sequência {name} sai da folha"


def still_lines(image, step):
    """Quanto das linhas de um piso volta ao mesmo lugar da tela, no pior dos quadros seguintes, com
    a câmera andando step pixels por quadro."""
    worst = 0.0
    gray = image[..., :3] @ np.array([0.299, 0.587, 0.114])
    for lines in (gray.mean(axis=1), gray.mean(axis=0)):
        around = np.convolve(np.concatenate([lines[-8:], lines, lines[:8]]), np.ones(17) / 17, "valid")
        again = np.fft.ifft(np.abs(np.fft.fft(lines - around)) ** 2).real
        later = np.interp(step * np.arange(1, SEEN + 1), np.arange(len(again)), again)
        worst = max(worst, later.max() / again[0])
    return worst


def floor_problems(path, step):
    sheet = np.asarray(Image.open(path).convert("RGB")).astype(float)
    for column, row in FLOORS:
        top, left = row * 48, column * 48
        share = still_lines(sheet[top : top + BLOCK, left : left + BLOCK], step)
        if share > REPEATED:
            yield f"o piso da casa {column},{row} pisca andando: {share:.0%} das linhas voltam ao mesmo lugar da tela"


def code_text():
    """Todo o código e as cenas do jogo, para achar desenho sem uso."""
    parts = []
    for path in ROOT.rglob("*"):
        if path.suffix in (".gd", ".tscn", ".tres") and ".godot" not in path.parts:
            parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def loud_decor(names):
    """Os enfeites das dungeons que ficaram com a cor do que se usa."""
    themes = [ROOT / "world" / "dungeon_theme.gd", *(ROOT / "world" / "themes").glob("*.gd")]
    pieces = {name for path in themes for name in re.findall(r"res://art/(\w+)\.res", path.read_text(encoding="utf-8"))}
    pieces |= {name for name in names if name.startswith(DECOR)}
    receding = {item.name for item in build.collect([]) if item.recedes}
    return sorted(name for name in pieces - receding if not GROUND.fullmatch(name))


def main():
    allowed = np.array([int(c.lstrip("#"), 16) for c in palette.COLORS])
    problems = []
    names = sorted(p.stem for p in SOURCE.glob("*.png"))
    text = code_text()
    used = set(re.findall(r"res://art/(\w+)\.res", text))
    for name in names:
        problems += [f"{name}: {problem}" for problem in image_problems(SOURCE / f"{name}.png", allowed)]
        if not (OUTPUT / f"{name}.res").exists():
            problems.append(f"{name}: falta o recurso, rode tools/build_art.gd")
        family = next((f for prefix, f in FAMILIES.items() if name.startswith(prefix)), None)
        if name not in used and not (family and family in text):
            problems.append(f"{name}: nenhum script ou cena usa este desenho")
    player = (ROOT / "player" / "player.gd").read_text(encoding="utf-8")
    # Da velocidade em pixels do mundo por segundo aos pixels da arte por quadro.
    step = float(re.search(r"var walk_speed := ([\d.]+)", player).group(1)) * 1.5 / 60.0
    for path in sorted(SOURCE.glob("tiles_*.png")):
        problems += [f"{path.stem}: {problem}" for problem in floor_problems(path, step)]
    for path in sorted(SOURCE.glob("*.json")):
        if path.stem not in names:
            problems.append(f"{path.stem}: tabela sem desenho")
    for path in sorted(OUTPUT.glob("*.res")):
        if path.stem not in names:
            problems.append(f"{path.stem}: recurso sem desenho em art/source")
    problems += [f"{name}: enfeite sem o recuo para a parede, desenhe com sprites.behind" for name in loud_decor(names)]
    layout = ROOT / "world" / "overworld" / "world_layout.gd"
    if layout.read_text(encoding="utf-8") != place.script(*place.everything()):
        problems.append("world_layout.gd: rode python3 -m tools.pixel.world.place")
    for problem in problems:
        print("ERRO", problem)
    if problems:
        return 1
    print(f"{len(names)} desenhos conferidos, sem erros.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
