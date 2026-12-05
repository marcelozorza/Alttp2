"""Cão de guarda, o chefe do canil abandonado (dungeon 4, 2026-12-04).

Provisório: parte dos quadros da forma original da sentinela
(art/source/sentinel_core_*.txt, o Rottweiler decalcado) e troca a pelagem
preta e fogo por um mastim marrom de ferrugem, com o focinho e as patas
creme. A coleira vermelha vira uma coleira de ferro, e cada terceira casa da
borda de trás da coleira ganha um espinho de aço apontado para trás, a marca
do cão de guarda. São os mesmos 8 quadros, do mesmo tamanho, com os pés na
mesma linha, virados para a direita. O chefe tonto usa o quadro da pancada no
chão (cabeça baixa), com estrelas desenhadas pelo código.

Uso, da raiz: python3 tools/art/guard_dog.py && python3 tools/pixel_svg.py
"""

from canvas import SOURCE, Canvas

INK = "#1e181e"
POSES = {
    "walk": "passo 1",
    "walk_step": "passo 2",
    "slam_windup": "empinado",
    "slam": "cabeça baixa, tonto",
    "charge_windup": "agachado, antes da investida",
    "charge": "investida, esticado",
    "charge_step": "investida, recolhido",
    "recover": "cansado depois da investida",
}
# Pelagem: preto vira marrom escuro, o fogo vira creme.
FUR = {
    "#1b1926": "#3b2530",
    "#262335": "#5c4232",
    "#8a5a3c": "#b9824e",
    "#b9824e": "#ddb277",
}
COLLAR = {"#9c2338": "#3a3750", "#d83a3f": "#7c7b99", "#f7c53a": "#d6d8e6"}
SPIKE, SPIKE_TIP = "#a9aac2", "#d6d8e6"


def read(name):
    palette, rows, section = {}, [], None
    for raw in (SOURCE / (name + ".txt")).read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or line.startswith("#"):
            continue
        if line in ("paleta", "pixels"):
            section = line
            continue
        if section == "paleta":
            key, color = line.split()
            palette[key] = color
        elif section == "pixels":
            rows.append(line)
    c = Canvas(max(len(r) for r in rows), len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                c.p[y][x] = palette[ch]
    return c


def build(pose):
    c = read("sentinel_core_" + pose)
    collar = [(x, y) for y in range(c.h) for x in range(c.w) if c.p[y][x] in COLLAR]
    for y in range(c.h):
        for x in range(c.w):
            color = c.p[y][x]
            c.p[y][x] = FUR.get(color, COLLAR.get(color, color))
    # Espinhos na borda de trás da coleira: a primeira casa da coleira de
    # cada linha, vindo da esquerda, numa linha sim e duas não.
    rows = sorted(set(y for _, y in collar))
    for index, y in enumerate(rows):
        if index % 3 != 1:
            continue
        x = min(cx for cx, cy in collar if cy == y)
        for dx, color in ((1, SPIKE), (2, SPIKE), (3, SPIKE), (4, SPIKE_TIP)):
            c.px(x - dx, y, color)
        for dx in (1, 2):
            c.px(x - dx, y - 1, SPIKE_TIP if dx == 1 else SPIKE)
            c.px(x - dx, y + 1, SPIKE)
        ring = [(1, -2), (2, -2), (3, -1), (4, -1), (5, 0), (4, 1), (3, 1), (2, 2), (1, 2)]
        for dx, dy in ring:
            if c.get(x - dx, y + dy) not in (SPIKE, SPIKE_TIP) + tuple(COLLAR.values()):
                c.px(x - dx, y + dy, INK)
    return c


def main():
    for pose, text in POSES.items():
        build(pose).save(
            "guard_dog_" + pose,
            "Cão de guarda, %s. Olha para a direita.\nGerado por tools/art/guard_dog.py a partir"
            " da sentinela (provisório)." % text,
        )


if __name__ == "__main__":
    main()
