"""Espantalho de palha em chamas, o chefe do moinho (dungeon 5), decalcado das
folhas do Magnific no estilo de GBA (pedido de Marcelo em 2026-12-04, com a
folha do Rottweiler como referência de estilo).

Segunda rodada (2026-12-05): a primeira saiu pequena (uns 70 por 90 num
quadro de 88 por 118), de cara miúda, e os passos eram o mesmo quadro
deslocado. As folhas novas têm duas poses por imagem, o espantalho alto e
magro ocupando a altura toda, com os braços caídos em vez de abertos em cruz.
Isso dá mais pixels de folha por pixel de jogo: o decalque é feito com um
passo maior que o pixel da folha, e sai mais firme e com mais detalhe.

Terceira rodada (2026-12-05): a investida, o preparo dela e o cansaço não
liam. A investida era o espantalho parado de braços abertos, o preparo
parecia mãos na cintura e o rosto do cansaço embolava. As folhas novas
(pasta scarecrow3, geradas só com o quadro parado como referência de
personagem, e as do apagado editadas a partir delas) dão o espantalho
lançado para a frente com os braços jogados para trás, encolhido na vara
envergada como mola, e curvado de cansaço com o rosto legível. Nessas
poses a vara decalcada fica como veio (envergada ou inclinada), a palha
voando é desenhada à mão e os olhos do cansaço são os meio fechados. Os
outros quadros não mudaram.

As folhas ficam fora do repositório, em
/mnt/project-files/dungeons-gba/magnific/scarecrow2/ e .../scarecrow3/. As do espantalho
apagado (core) são as mesmas imagens do aceso (shell) editadas no Magnific:
mesmas poses, sem as chamas, a palha chamuscada e os olhos de brasa.

A leitura de jogo do gerador provisório (tools/art/scarecrow.py) continua:
aceso (shell) tem fogo no chapéu e nas mãos e os olhos amarelos, enquanto o
anel de fogo está em volta e nada o fere; apagado (core) está chamuscado,
soltando fumaça, com olhos de brasa vermelha, e é quando a espada acerta. As
labaredas do anel (scarecrow_flame_1 e _2) são desenhadas à mão aqui.

A vara da folha é comprida demais para o quadro: o decalque corta a vara
logo abaixo do corpo e a desenha de novo à mão, com o mesmo ângulo, no
comprimento de cada pose. Os olhos também são redesenhados à mão, maiores
que os do decalque, para ler de longe.

Todos os quadros têm 88x118, a ponta da vara na última linha (ou acima, no
pulo) e o meio entre a ponta da vara e o corpo em x = 44. O contorno de fora
tem 2 pixels de tinta, já feito aqui: thicken.py não deve ser rodado nestes
quadros.

Sem as folhas este script não roda, e o texto em art/source é a fonte.

Uso: cd tools/art && python3 gba_scarecrow.py && python3 ../pixel_svg.py
"""

import pathlib
import pickle
from collections import deque

import trace
import world_trace
from canvas import Canvas

SHEETS = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/scarecrow2")
# Folhas da terceira rodada (investida, preparo e cansaço), com o prefixo "3/".
SHEETS3 = pathlib.Path("/mnt/project-files/dungeons-gba/magnific/scarecrow3")
CACHE = pathlib.Path("/tmp/gba_scarecrow_cache")
W, H = 88, 118
CX = 44
INK = "#1e181e"
DARK = "#0e0b0d"
WHITE = "#ffffff"
MARK = "Contorno de fora engrossado por tools/art/thicken.py."

# Cores do decalque: palha, madeira, camisa vermelha, remendos e fogo.
STRAW = ["#3b2530", "#5c4232", "#8a5a3c", "#b9824e", "#ddb277", "#f3dfa6"]
SHIRT = ["#5e1830", "#9c2338", "#d83a3f"]
PATCH = ["#4a5f3a", "#63794b"]
FIRE = ["#c85a1e", "#f08c2e", "#f7c53a", "#fff1a8"]
SMOKE = ["#7c7b99", "#a9aac2", "#c7c1cf"]
EMBER = ["#5e1830", "#9c2338", "#d83a3f", "#f0705c"]
# A fumaça não entra no decalque: o cinza da franja do fundo branco virava
# fumaça em volta de tudo. Ela é desenhada à mão nos quadros apagados.
COLORS = [INK] + STRAW + SHIRT + PATCH + FIRE

# Passo do decalque, em pixels da folha (o pixel da folha mede uns 5).
# O mesmo para todas, para a escala ser uma só.
STEP = 7.0

# Vara decalcada como veio da folha (a envergada do preparo e a inclinada da
# investida cabem no quadro e não são retas o bastante para redesenhar).
KEEP = "keep"
# Quadro: (imagens, lado, vara, pulo, texto). Imagens: a do aceso e a do
# apagado. Lado 0 é a pose da esquerda.
# Altura é a altura do espantalho apagado do chapéu à ponta da vara, em
# pixels de jogo: a vara desenhada à mão tem o comprimento que falta (None
# deixa a peça como está: na pancada a vara some no estouro). O aceso usa a
# mesma vara do apagado, e a chama do chapéu sobra para cima. Pulo levanta o
# quadro todo.
POSES = {
    "walk": (("p1", "pc1"), 0, 106, 0, "parado na vara"),
    "walk_step": (("p1", "pc1"), 1, 104, 5, "pulo na vara, a ponta balançando para o lado"),
    "slam_windup": (("s2", "sc1"), 0, 108, 0, "braços erguidos, preparando a pancada"),
    "slam": (("s2", "sc1"), 1, None, 0, "pancada no chão"),
    "charge_windup": (("3/w2a", "3/w2a_core"), 0, KEEP, 0, "encolhido para trás na vara envergada, armando o bote"),
    "charge": (("3/c1a", "3/c1a_core"), 0, KEEP, 0, "investida, passo 1, lançado para a direita"),
    "charge_step": (("3/c1a", "3/c1a_core"), 1, KEEP, 0, "investida, passo 2, lançado para a esquerda"),
    "recover": (("3/w1a", "3/w1a_core"), 1, 104, 0, "cansado, curvado, os braços caídos"),
}
# Olhos retocados à mão: o pixel de olho do decalque do aceso, (esquerdo,
# direito). No apagado, o lugar é o mesmo, corrigido pelo deslocamento entre
# as duas folhas (a edição do Magnific mexe uns pixels).
EYES = {
    "walk": ((40, 35), (48, 35)),
    "walk_step": ((44, 29), (50, 27)),
    "slam_windup": ((40, 40), (48, 40)),
    "slam": ((48, 41), (55, 41)),
    "charge_windup": ((62, 28), (69, 30)),
    "charge": ((62, 34), (69, 35)),
    "charge_step": ((40, 38), (46, 34)),
    "recover": ((48, 33), (55, 36)),
}
# Linhas cortadas do pé da vara decalcada: no preparo, a folha põe um tufo
# de chão na ponta da vara.
TRIM = {"charge_windup": 3}
# Palha voando na investida, desenhada à mão do lado de trás (o contrário
# do lado para onde o espantalho se lança): o canto de cima à esquerda de
# cada fiapo e a forma. s é a palha clara, d a escura.
STRAW_BITS = {
    "charge": [(3, 38, 0), (12, 49, 1), (2, 58, 2), (16, 66, 0), (6, 74, 1), (22, 80, 2)],
    "charge_step": [(79, 40, 2), (68, 51, 1), (80, 60, 0), (62, 68, 2), (76, 76, 1), (58, 82, 0)],
}
STRAW_SHAPES = [
    ["kk....", "ksk...", ".kdsk.", "..kssk", "...kk."],
    [".kkkk.", "kssddk", ".kkkk."],
    ["....kk", "...ksk", ".ksdk.", "ksdk..", ".kk..."],
]
# Olho esquerdo, 5 por 4, com a órbita em tinta e a sobrancelha descendo
# para o meio da cara (cara de mau). O direito é o espelho. w é o brilho, y o
# miolo, o a borda de baixo.
EYE = [
    "kkk..",
    "kwyyk",
    "kyyok",
    ".kkk.",
]
# No cansaço, o olho meio fechado: a pálpebra em tinta cobre o alto.
EYE_TIRED = [
    "kkkk.",
    "kkkkk",
    "kyyok",
    ".kkk.",
]
EYE_COLORS = {
    "shell": {"k": INK, "w": FIRE[3], "y": FIRE[2], "o": FIRE[1]},
    "core": {"k": INK, "w": EMBER[3], "y": EMBER[2], "o": EMBER[1]},
}
STATES = {
    "shell": (0, "aceso, com fogo no chapéu e nas mãos"),
    "core": (1, "apagado e chamuscado"),
}


def piece_box(path, side):
    """Caixa da pose da esquerda (0) ou da direita (1) da imagem."""
    boxes = sorted(world_trace.pieces(path, 4000)[:2])
    return boxes[side]


def traced(path, side):
    """Decalque da pose, guardado em /tmp para refazer o retoque depressa."""
    CACHE.mkdir(exist_ok=True)
    key = CACHE / ("%s_%d_%s.pickle" % (path.stem, side, STEP))
    if key.exists():
        return pickle.loads(key.read_bytes())
    c = trace_sheet(path, piece_box(path, side))
    key.write_bytes(pickle.dumps(c))
    return c


def trace_sheet(path, box):
    """Decalca a peça com o branco como cor a mais. Manchas brancas grandes
    presas dentro do desenho viram transparente; o branco pequeno, no miolo
    das chamas, vira o amarelo mais claro. O decalque de trace.py só tira o
    fundo ligado à borda."""
    c = trace.trace(path, box, STEP, COLORS + [DARK, WHITE])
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
            fill = None if len(group) >= 4 else FIRE[-1]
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


def drop_specks(c, smallest=6):
    """Tira as manchas soltas pequenas (sujeira do decalque, fiapos de
    fumaça e farelo de palha da folha)."""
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


def keep_largest(c):
    """Fica só com a maior peça (o espantalho) e as peças grandes perto dela
    (o estouro da pancada)."""
    seen, groups = set(), []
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
            groups.append(group)
    groups.sort(key=len, reverse=True)
    for group in groups[1:]:
        if len(group) < 30:
            for px, py in group:
                c.p[py][px] = None
    return c


def span(c, y):
    xs = [x for x in range(c.w) if c.p[y][x]]
    return (min(xs), max(xs)) if xs else None


def split_pole(c):
    """Corta a vara logo abaixo do corpo. Devolve o corpo, o ponto de onde a
    vara sai (x, y no corpo) e a inclinação da vara (pixels de x por linha)."""
    y = c.h - 1
    while y > 0 and span(c, y - 1) and span(c, y - 1)[1] - span(c, y - 1)[0] <= 6:
        y -= 1
    top = y
    centers = []
    for yy in range(top, c.h):
        a, b = span(c, yy)
        centers.append(((a + b) / 2, yy))
    n = len(centers)
    mx = sum(p[0] for p in centers) / n
    my = sum(p[1] for p in centers) / n
    var = sum((p[1] - my) ** 2 for p in centers) or 1
    slope = sum((p[0] - mx) * (p[1] - my) for p in centers) / var
    # Duas linhas de vara decalcada ficam presas no corpo, para a emenda.
    cut = min(top + 2, c.h)
    body = Canvas(c.w, cut)
    for yy in range(cut):
        body.p[yy] = c.p[yy][:]
    a, b = span(c, cut - 1)
    return body, ((a + b) / 2, cut - 1), slope


def draw_pole(c, x0, y0, slope, length):
    """Vara de madeira desenhada à mão: dois pixels de madeira, o da
    esquerda mais claro (luz do alto à esquerda), com tinta dos lados."""
    for i in range(1, length + 1):
        x = round(x0 + slope * i)
        y = y0 + i
        c.px(x - 2, y, INK)
        c.px(x - 1, y, STRAW[2])
        c.px(x, y, STRAW[1])
        c.px(x + 1, y, INK)
    # Ponta da vara: fecha embaixo.
    x = round(x0 + slope * length)
    c.px(x - 1, y0 + length + 1, INK)
    c.px(x, y0 + length + 1, INK)


def sheet_path(sheet):
    if sheet.startswith("3/"):
        return SHEETS3 / (sheet[2:] + ".png")
    return SHEETS / (sheet + ".png")


def cleaned(sheet, side):
    c = traced(sheet_path(sheet), side)
    c = keep_largest(drop_specks(drop_fringe(c.copy())))
    c.replace(DARK, INK)
    return c.crop()


def pose_canvas(state, pose):
    sheets, side, height, lift, _ = POSES[pose]
    c = cleaned(sheets[STATES[state][0]], side)
    if height is None:
        return c, c.w / 2, lift
    if height == KEEP:
        cut = TRIM.get(pose, 0)
        if cut:
            for y in range(c.h - cut, c.h):
                c.p[y] = [None] * c.w
            c = c.crop()
        fill_specks(c, FIRE if state == "core" else [FIRE[-1]])
        return c, pole_center(c), lift
    body, (ax, ay), slope = split_pole(c)
    core_body = split_pole(cleaned(sheets[1], side))[0]
    pole = height - core_body.h - 1
    big = Canvas(body.w + 60, body.h + pole + 4)
    big.blit(body, 30, 0)
    draw_pole(big, ax + 30, ay, slope, pole)
    big = big.crop()
    tip = span(big, big.h - 1)
    tip_x = (tip[0] + tip[1]) / 2
    rows = [span(big, y) for y in range(body.h)]
    body_x = sum((r[0] + r[1]) / 2 for r in rows if r) / len([r for r in rows if r])
    return big, (tip_x + body_x) / 2, lift


def fill_specks(c, loose):
    """O amarelo mais claro solto, fora das chamas, é furo do fundo branco
    no meio do desenho: vira a cor que mais aparece em volta. No apagado,
    qualquer cor de fogo que sobrou da edição da folha é sujeira e sai do
    mesmo jeito. Só nas poses da terceira rodada (as outras ficam como
    estavam)."""
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] not in loose:
                continue
            around = [c.get(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            if len(loose) == 1 and any(v in FIRE for v in around):
                continue
            solid = [v for v in around if v and v not in loose]
            c.p[y][x] = max(set(solid), key=solid.count) if solid else None


def flying_straw(c, pose):
    """Fiapos de palha soltos atrás do espantalho na investida, com o
    próprio contorno de um pixel nas pontas (desenhados depois do contorno
    de fora, só onde o quadro está vazio)."""
    colors = {"k": INK, "s": STRAW[4], "d": STRAW[2]}
    for x0, y0, shape in STRAW_BITS.get(pose, []):
        for dy, row in enumerate(STRAW_SHAPES[shape]):
            for dx, ch in enumerate(row):
                if ch != "." and c.get(x0 + dx, y0 + dy) is None:
                    c.px(x0 + dx, y0 + dy, colors[ch])


def pole_center(c):
    """Meio entre a ponta da vara (última linha) e o corpo (as linhas largas
    de cima)."""
    tip = span(c, c.h - 1)
    rows = [span(c, y) for y in range(c.h * 2 // 3)]
    rows = [r for r in rows if r and r[1] - r[0] > 8]
    body_x = sum((r[0] + r[1]) / 2 for r in rows) / len(rows)
    return ((tip[0] + tip[1]) / 2 + body_x) / 2


def frame(state, pose):
    c, center, lift = pose_canvas(state, pose)
    out = Canvas(W, H)
    x0 = round(CX - center)
    x0 = max(1, min(W - 1 - c.w, x0))
    out.blit(c, x0, H - 1 - c.h - lift)
    out.outline(INK)
    flying_straw(out, pose)
    return out


def offset(shell, core):
    """Deslocamento do apagado em relação ao aceso, pela cabeça e o tronco."""
    best = None
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            score = 0
            for y in range(15, 70):
                for x in range(88):
                    if (shell.p[y][x] is not None) == (core.get(x + dx, y + dy) is not None):
                        score += 1
            if best is None or score > best[0]:
                best = (score, dx, dy)
    return best[1], best[2]


def eyes(c, pose, state, shift=(0, 0)):
    """Olhos grandes desenhados à mão por cima dos do decalque."""
    shape = EYE_TIRED if pose == "recover" else EYE
    colors = EYE_COLORS[state]
    for side, (x, y) in enumerate(EYES[pose]):
        rows = shape if side == 0 else [row[::-1] for row in shape]
        c.rows(x - 2 + shift[0], y - 1 + shift[1], rows, colors)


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
            if shape.p[y][x] and c.get(x0 + x - 1, y0 + y) is None:
                c.px(x0 + x - 1, y0 + y, shape.p[y][x])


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
    for pose, (_s, _side, _p, _l, pose_text) in POSES.items():
        shell = frame("shell", pose)
        core = frame("core", pose)
        eyes(core, pose, "core", offset(shell, core))
        eyes(shell, pose, "shell")
        smoke(core)
        for state, out in (("shell", shell), ("core", core)):
            text = STATES[state][1]
            out.save(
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
