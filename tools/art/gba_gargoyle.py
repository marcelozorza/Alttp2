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
e a última linha do contorno na linha 86, como os provisórios. Todos usam o
mesmo passo de pixel (maior que o da folha, para o voo de asas no alto caber
nos 88 de altura), então têm a mesma escala e as mesmas cores.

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
# Passo de pixel do decalque: a folha tem casas de uns 5 px; com 5,8 o voo
# de asas no alto cabe na altura do quadro.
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

# Pose: texto, folha e peça da folha (da esquerda para a direita, de cima
# para baixo).
POSES = {
    "fly_1": ("voando, asas no alto", "d2.png", 0),
    "fly_2": ("voando, asas embaixo", "d2.png", 1),
    "perch": ("pousada, agachada como estátua, asas fechadas: é quando apanha", "b2.png", 0),
    "windup": ("agachada no ar de asas bem abertas, o aviso do mergulho e a decolagem", "c1.png", 1),
    "dive": ("mergulhando de cabeça, asas para trás em V e garras à frente", "c2.png", 0),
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


def draw(folder, sheet, index):
    path = folder + sheet
    box = world_trace.pieces(path)[index]
    c = trace.trace(path, box, PIXEL, COLORS)
    open_gaps(c)
    c = trace.clean(c, SOFT)
    enemies.despeckle(c)
    for old, new in LIFT:
        c.replace(old, new)
    retouch(c)
    c = ring(c)
    if c.w > W or c.h > BOTTOM + 1:
        sys.exit("%s %d: %d por %d não cabe no quadro" % (sheet, index, c.w, c.h))
    frame = Canvas(W, H)
    frame.blit(c, CX - eyes_middle(c), BOTTOM + 1 - c.h)
    return frame


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else SHEETS
    for pose, (text, sheet, index) in POSES.items():
        draw(folder, sheet, index).save(
            "gargoyle_" + pose,
            "Gárgula, chefe da Torre suspensa: %s.\n"
            "Decalcado de uma folha do Magnific por tools/art/gba_gargoyle.py.\n"
            "Contorno de fora engrossado por tools/art/thicken.py." % text,
        )


if __name__ == "__main__":
    main()
