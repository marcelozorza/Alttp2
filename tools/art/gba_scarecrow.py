"""Espantalho de palha em chamas, o chefe do moinho (dungeon 5), decalcado das
folhas do Magnific no estilo de GBA (pedido de Marcelo em 2026-12-04, com a
folha do Rottweiler como referência de estilo).

As folhas ficam fora do repositório, em
/mnt/project-files/dungeons-gba/magnific/scarecrow/. Cada folha tem 4 poses
(2x2). As folhas do espantalho apagado (core) são a mesma folha do aceso
(shell) editada no Magnific: mesmas poses, sem as chamas, a palha
chamuscada, fumaça na ponta do chapéu e os olhos de brasa vermelha fraca.

A leitura de jogo do gerador provisório (tools/art/scarecrow.py) continua:
aceso (shell) tem fogo no chapéu e nas mãos e os olhos amarelos, enquanto o
anel de fogo está em volta e nada o fere; apagado (core) está chamuscado,
soltando fumaça, e é quando a espada acerta. As labaredas do anel
(scarecrow_flame_1 e _2) são desenhadas à mão aqui, no mesmo traço.

Todos os quadros têm 88x118, a ponta da vara na última linha e a vara no
meio do quadro (x = 44). O contorno de fora tem 2 pixels de tinta, já feito
aqui: thicken.py não deve ser rodado nestes quadros.

Sem as folhas este script não roda, e o texto em art/source é a fonte.

Uso: cd tools/art && python3 gba_scarecrow.py && python3 ../pixel_svg.py
"""

import pathlib
from collections import deque

import trace
import world_trace
from canvas import Canvas

SHEETS = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/scarecrow")
W, H = 88, 118
CX = 44
INK = "#1e181e"
DARK = "#0e0b0d"
WHITE = "#ffffff"
MARK = "Contorno de fora engrossado por tools/art/thicken.py."

# Cores do decalque: palha, madeira, camisa vermelha, remendos, fogo e
# fumaça.
STRAW = ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"]
SHIRT = ["#5e1830", "#9c2338", "#d83a3f"]
PATCH = ["#4a5f3a", "#63794b"]
FIRE = ["#c85a1e", "#f08c2e", "#f7c53a", "#fff1a8"]
SMOKE = ["#7c7b99", "#a9aac2", "#c7c1cf"]
# A fumaça não entra no decalque: o cinza da franja do fundo branco virava
# fumaça em volta de tudo. Ela é desenhada à mão nos quadros apagados.
COLORS = [INK] + STRAW + SHIRT + PATCH + FIRE

# Passo de pixel da folha: o mesmo para todas, para a escala ser uma só.
PIXEL = 5.25

# Quadro: (folha, peça, deslocamento para cima, texto).
POSES = {
    "walk": (0, 0, "pulo 1"),
    "walk_step": (0, 5, "pulo 2, no alto"),
    "slam_windup": (2, 0, "braços erguidos, preparando a pancada"),
    "slam": (4, 0, "pancada no chão"),
    "charge_windup": (5, 0, "agachado, preparando a investida"),
    "charge": (6, 2, "investida, passo 1"),
    "charge_step": (6, 6, "investida, passo 2"),
    "recover": (7, 0, "cansado, a cabeça caída"),
}
# Folha de cada estado e peças dela, na ordem: as quatro da folha A e as
# quatro da folha B.
STATES = {
    "shell": (["a2.png", "b1.png"], "aceso, com fogo no chapéu e nas mãos"),
    "core": (["c1.png", "e1.png"], "apagado e chamuscado"),
}


# Ganho de brilho por folha: a folha B apagada saiu mais escura que a folha A
# apagada (chapéu marrom em vez de palha queimada), e o ganho deixa os
# quadros apagados com o mesmo tom.
GAIN = {"e1.png": 1.15}


def gained(path):
    """Caminho da folha com o ganho de brilho aplicado (cópia em /tmp)."""
    gain = GAIN.get(path.name)
    if not gain:
        return path
    import numpy as np
    from PIL import Image

    out = pathlib.Path("/tmp/gba_scarecrow_" + path.name)
    if not out.exists():
        image = np.asarray(Image.open(path).convert("RGB")).astype(float)
        Image.fromarray(np.clip(image * gain, 0, 255).astype("uint8")).save(out)
    return out


def pieces(state):
    sheets, _ = STATES[state]
    out = []
    for sheet in sheets:
        path = SHEETS / sheet
        for box in world_trace.pieces(path, 4000)[:4]:
            out.append((gained(path), box))
    return out


def trace_sheet(path, box):
    """Decalca a peça com o branco como cor a mais. Manchas brancas grandes
    presas dentro do desenho (o fundo entre as labaredas da pancada) viram
    transparente; o branco pequeno, no miolo das chamas, vira o amarelo mais
    claro. O decalque de trace.py só tira o fundo ligado à borda."""
    c = trace.trace(path, box, PIXEL, COLORS + [DARK, WHITE])
    seen = set()
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] != WHITE or (x, y) in seen:
                continue
            group, todo = [], deque([(x, y)])
            seen.add((x, y))
            while todo:
                px, py = todo.popleft()
                group.append((px, py))
                for q in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if q not in seen and c.get(*q) == WHITE:
                        seen.add(q)
                        todo.append(q)
            fill = None if len(group) >= 6 else FIRE[-1]
            for px, py in group:
                c.p[py][px] = fill
    return c


def drop_fringe(c):
    """Tira a franja de fora: a folha tem contorno escuro, então o que está
    na borda e não é escuro é mistura com o fundo branco."""
    edge = [
        (x, y)
        for y in range(c.h)
        for x in range(c.w)
        if c.p[y][x] and c.p[y][x] not in (INK, DARK, STRAW[0], SHIRT[0]) and trace.is_edge(c, x, y)
    ]
    for x, y in edge:
        c.p[y][x] = None
    return c


def drop_specks(c, smallest=4):
    """Tira as manchas soltas pequenas (sujeira do decalque)."""
    seen = set()
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] is None or (x, y) in seen:
                continue
            group, todo = [], deque([(x, y)])
            seen.add((x, y))
            while todo:
                px, py = todo.popleft()
                group.append((px, py))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (px + dx, py + dy)
                        if q not in seen and c.get(*q) is not None:
                            seen.add(q)
                            todo.append(q)
            if len(group) < smallest:
                for px, py in group:
                    c.p[py][px] = None
    return c


def pole_center(c):
    """Meio da vara: a média dos pixels das 6 últimas linhas."""
    xs = [x for y in range(c.h - 6, c.h) for x in range(c.w) if c.p[y][x]]
    return round(sum(xs) / len(xs))


def smoke(c):
    """Fiapo de fumaça subindo da ponta do chapéu chamuscado, desenhado à mão
    (a pista do espantalho apagado no provisório)."""
    top = next(y for y in range(c.h) if any(c.p[y]))
    xs = [x for x in range(c.w) if c.p[top][x]]
    x0 = xs[len(xs) // 2]
    # Sem contorno: com tinta em volta, o fiapo fino parecia uma letra.
    wisp = [
        "..aab",
        ".aabb",
        "..bb.",
        ".....",
        ".ab..",
        ".b...",
        "..a..",
    ]
    rows = len(wisp)
    y0 = max(0, top - rows - 1)
    shape = Canvas(5, rows)
    shape.rows(0, 0, wisp, {"a": SMOKE[2], "b": SMOKE[1]})
    for y in range(shape.h):
        for x in range(shape.w):
            # Só onde está vazio: a fumaça passa por trás do chapéu.
            if shape.p[y][x] and c.get(x0 + x - 1, y0 + y) is None:
                c.px(x0 + x - 1, y0 + y, shape.p[y][x])


def frame(state, pose):
    index, lift, _ = POSES[pose]
    path, box = pieces(state)[index]
    c = trace_sheet(path, box)
    c = drop_specks(drop_fringe(c))
    c.replace(DARK, INK)
    c = c.crop()
    out = Canvas(W, H)
    # Um pixel de folga embaixo para o contorno de fora, que fica na última
    # linha, como a ponta da vara do provisório.
    out.blit(c, CX - pole_center(c), H - 1 - c.h - lift)
    out.outline(INK)
    if state == "core":
        smoke(out)
    return out


def ring_flame(phase):
    """Labareda do anel, 12 por 18, no traço das chamas do decalque."""
    c = Canvas(12, 18)
    big = [
        "....r.....",
        "...rr.....",
        "...ror....",
        "..roor....",
        "..royor...",
        ".rroyor...",
        ".royyyor..",
        ".roywyorr.",
        "rroywwyor.",
        "royywwyyor",
        "roywwwwyor",
        "royywwyyor",
        ".roywwyor.",
    ]
    if phase:
        big = [row[::-1] for row in big]
    colors = {"r": "#c85a1e", "o": "#f08c2e", "y": "#f7c53a", "w": "#fff1a8"}
    c.rows(1, 3, big, colors)
    # Lingueta solta acima, que troca de lado entre os quadros.
    c.px(7 if not phase else 4, 2, "#f08c2e")
    c.outline(INK)
    return c


def main():
    for state, (_, text) in STATES.items():
        for pose, (_i, _l, pose_text) in POSES.items():
            frame(state, pose).save(
                "scarecrow_%s_%s" % (state, pose),
                "Espantalho de palha, %s: %s.\n"
                "Decalcado da folha do Magnific por tools/art/gba_scarecrow.py.\n%s" % (text, pose_text, MARK),
            )
    for phase in (0, 1):
        ring_flame(phase).save(
            "scarecrow_flame_%d" % (phase + 1),
            "Labareda do anel de fogo do espantalho, quadro %d.\n"
            "Desenhada à mão por tools/art/gba_scarecrow.py.\n%s" % (phase + 1, MARK),
        )


if __name__ == "__main__":
    main()
