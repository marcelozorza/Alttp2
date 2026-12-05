"""Gárgula, o chefe da Torre suspensa (dungeon 6), na arte definitiva de GBA
(pedido de Marcelo em 2026-12-04: a arte provisória passa pelo Magnific).

Os 5 quadros são decalcados de folhas 2x2 geradas no Magnific com a folha do
Rottweiler da sentinela como referência de estilo: uma gárgula de pedra
cinza-azulada, atarracada, com chifres curvos, orelhas pontudas, olhos em
brasa, presas, garras escuras, cauda curta e asas de morcego de membrana
roxa. A folha "b2" (a primeira gerada com esse personagem, e referência das
outras) tem a pousada; a "c2" o mergulho; a "c1" (da mesma rodada) o
preparo do mergulho, rugindo de asas bem abertas; e a "d2", pedida de frente
e simétrica para o bater de asas não virar o corpo, os dois quadros do voo.

Retoque de 2026-12-05: a envergadura era pequena (asas de uns 88 pixels
num quadro de 112) e o aviso e o mergulho viravam o corpo cada um para um
lado. O voo passou para a folha "f1" (a mesma gárgula duas vezes, de corpo
igual, asas bem abertas e quase horizontais, no alto e embaixo), e o aviso
e o mergulho para a folha "j3" (os dois na mesma folha, de frente e
simétricos, pedida com a "i3" de referência). O voo usa um só corpo nos dois
quadros (same_body), para o bater de asas não sacudir a gárgula. As folhas
"f" e "i" partiram de um recorte da pousada como referência do personagem.

Leitura de jogo, como na arte provisória (tools/art/gargoyle.py):

- gargoyle_fly_1 e gargoyle_fly_2: voando, asas no alto e embaixo.
- gargoyle_windup: o aviso do mergulho e a decolagem, agachada no ar com as
  asas bem abertas para os lados (o código ainda pisca em amarelo).
- gargoyle_dive: o mergulho, de cabeça baixa, asas recolhidas para trás em
  V e garras à frente.
- gargoyle_perch: pousada, agachada como estátua, de asas fechadas atrás
  dos ombros. É a única silhueta sem asas abertas: é quando apanha. Serve
  também para o sono antes da luta e para as nuvens da derrota.

Todos os quadros são de frente, com 112 por 88 pixels, o meio na coluna 56
e a última linha do contorno na linha 86, como os provisórios. O passo de
pixel de cada folha (POSES) deixa os olhos a uns 8 pixels um do outro, então
todos têm a mesma escala de corpo e as mesmas cores.

As folhas ficam fora do repositório. Sem elas este script não roda, e o
texto em art/source é a fonte.

Uso, de dentro de tools/art: python3 gba_gargoyle.py && python3 ../pixel_svg.py
"""

import sys

import enemies
import trace
import world_trace
from canvas import Canvas
from gba_guard_dog import ring

SHEETS = "/mnt/project-files/dungeons-gba/magnific/gargoyle/"
INK = "#1e181e"
W, H = 112, 88
CX, BOTTOM = 56, 86
# Passo de pixel do decalque da pousada (folha "b2", de casas de uns 5 px).
PIXEL = 5.8

# Pedra cinza-azulada, do escuro ao claro.
STONE = ["#262335", "#3a4259", "#465068", "#566079", "#66718b", "#77839c", "#8a95ad", "#bfc0d4"]
# Membrana das asas, roxo apagado.
MEMBRANE = ["#211a33", "#2d2440", "#40335c", "#574779"]
EYES = ["#d83a3f", "#f0705c", "#9c2338"]
FANG = ["#f4f1ea"]
COLORS = [INK] + STONE + MEMBRANE + EYES + FANG
SOFT = (INK, "#262335", "#211a33", "#2d2440", "#3a4259")

# A folha é escura e a pedra se perdia no chão da torre: cada tom do meio sobe
# um degrau (do claro para o escuro, para não subir duas vezes).
LIFT = [
    ("#8a95ad", "#9a9ab5"),
    ("#77839c", "#8a95ad"),
    ("#66718b", "#77839c"),
    ("#566079", "#66718b"),
    ("#465068", "#566079"),
]
# A membrana da folha nova é quase tinta e a asa aberta virava uma mancha
# escura no céu: o roxo sobe um degrau, e o mais escuro fica para as dobras.
MEMBRANE_LIFT = [("#40335c", "#574779"), ("#2d2440", "#40335c")]

# Pose: texto, folha, peça da folha (da esquerda para a direita, de cima
# para baixo) e passo de pixel do decalque. As folhas novas desenham a
# gárgula um pouco maior; o passo de cada uma deixa a distância entre os
# olhos em uns 8 pixels, como na pousada, então o corpo tem a mesma escala em
# todos os quadros.
POSES = {
    "fly_1": ("voando, asas no alto", "f1.png", 0, 7.2),
    "fly_2": ("voando, asas embaixo", "f1.png", 1, 7.2),
    "perch": ("pousada, agachada como estátua, asas fechadas: é quando apanha", "b2.png", 0, PIXEL),
    "windup": ("agachada no ar de asas bem abertas, o aviso do mergulho e a decolagem", "j3.png", 0, 7.3),
    "dive": ("mergulhando de cabeça, asas para trás em V e garras à frente", "j3.png", 1, 7.4),
}


def open_gaps(c):
    """Os vãos fechados entre o braço e o corpo vêm da folha com o branco do
    fundo, que o decalque lê como o branco das presas. Toda mancha branca
    maior que uma presa vira vão transparente (e ganha contorno no clean)."""
    seen = set()
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] != FANG[0] or (x, y) in seen:
                continue
            blob, todo = [], [(x, y)]
            seen.add((x, y))
            while todo:
                px, py = todo.pop()
                blob.append((px, py))
                for near in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if near not in seen and c.get(*near) == FANG[0]:
                        seen.add(near)
                        todo.append(near)
            if len(blob) > 4:
                for px, py in blob:
                    c.p[py][px] = None


def eyes_middle(c):
    """Coluna do meio entre os olhos: as folhas viram um pouco o corpo e
    abrem uma asa mais que a outra, e é a cabeça que fica na coluna 56 em
    todos os quadros, para o bater de asas não sacudir o corpo."""
    xs = [x for y in range(c.h) for x in range(c.w) if c.p[y][x] in EYES]
    return (min(xs) + max(xs) + 1) // 2


def retouch(c):
    """Retoque à mão do que o decalque borra. Brancos soltos fora da boca
    (reflexo da folha) viram a pedra em volta; os olhos ficam em brasa, com o
    vermelho cheio e um ponto claro no alto à esquerda de cada olho."""
    eyes = [(x, y) for y in range(c.h) for x in range(c.w) if c.p[y][x] in EYES]
    top = min(y for _, y in eyes)
    left, right = min(x for x, _ in eyes), max(x for x, _ in eyes)
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] != FANG[0]:
                continue
            if top + 1 <= y <= top + 9 and left - 3 <= x <= right + 3:
                continue
            around = [c.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            around = [a for a in around if a and a != INK and a != FANG[0]]
            c.p[y][x] = max(set(around), key=around.count) if around else INK
    middle = (left + right) // 2
    for side in (lambda x: x <= middle, lambda x: x > middle):
        mine = sorted((y, x) for x, y in eyes if side(x))
        for y, x in mine:
            c.p[y][x] = EYES[0]
        y, x = mine[0]
        c.p[y][x] = EYES[1]


def only_largest(c):
    """Fica só a maior peça ligada: o decalque deixa respingos soltos em
    volta das pontas das asas."""
    seen, best = set(), []
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] is None or (x, y) in seen:
                continue
            piece, todo = [], [(x, y)]
            seen.add((x, y))
            while todo:
                px, py = todo.pop()
                piece.append((px, py))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        near = (px + dx, py + dy)
                        if near not in seen and c.get(*near):
                            seen.add(near)
                            todo.append(near)
            if len(piece) > len(best):
                best = piece
    keep = set(best)
    for y in range(c.h):
        for x in range(c.w):
            if (x, y) not in keep:
                c.p[y][x] = None


def draw(folder, sheet, index, pixel=PIXEL):
    path = folder + sheet
    box = world_trace.pieces(path)[index]
    c = trace.trace(path, box, pixel, COLORS)
    open_gaps(c)
    c = trace.clean(c, SOFT)
    enemies.despeckle(c)
    for old, new in LIFT + MEMBRANE_LIFT:
        c.replace(old, new)
    retouch(c)
    only_largest(c)
    c = ring(c)
    if c.w > W or c.h > BOTTOM + 1:
        sys.exit("%s %d: %d por %d não cabe no quadro" % (sheet, index, c.w, c.h))
    frame = Canvas(W, H)
    frame.blit(c, CX - eyes_middle(c), BOTTOM + 1 - c.h)
    return frame


def body_cols(y):
    """Colunas do corpo no voo, sem as asas: o tronco e a cabeça no alto, e
    embaixo também os braços, as garras e as pernas."""
    return range(41, 72) if y < 50 else range(29, 84)


def same_body(up, down):
    """O voo vem de uma folha com a gárgula desenhada duas vezes, de corpo
    igual e só as asas mudando; mas o decalque de cada cópia sai com as
    sombras um pouco diferentes, e o corpo tremia no bater de asas. O corpo
    da asa embaixo passa a ser o mesmo da asa no alto, pixel a pixel."""
    for y in range(H):
        for x in body_cols(y):
            a, b = up.p[y][x], down.p[y][x]
            if a and b and a not in MEMBRANE and b not in MEMBRANE:
                down.p[y][x] = a


def build(folder=SHEETS):
    frames = {}
    for pose, (_, sheet, index, pixel) in POSES.items():
        frames[pose] = draw(folder, sheet, index, pixel)
    same_body(frames["fly_1"], frames["fly_2"])
    return frames


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else SHEETS
    for pose, c in build(folder).items():
        text = POSES[pose][0]
        c.save(
            "gargoyle_" + pose,
            "Gárgula, chefe da Torre suspensa: %s.\n"
            "Decalcado de uma folha do Magnific por tools/art/gba_gargoyle.py.\n"
            "Contorno de fora engrossado por tools/art/thicken.py." % text,
        )


if __name__ == "__main__":
    main()
