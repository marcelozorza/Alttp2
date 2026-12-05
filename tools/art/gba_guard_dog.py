"""Cão de guarda, o chefe do canil abandonado, na arte definitiva de GBA
(pedido de Marcelo em 2026-12-04: a arte provisória passa pelo Magnific).

Os 8 quadros são decalcados de duas folhas 2x2 geradas no Magnific com a
folha do Rottweiler da sentinela como referência de estilo e escala: um
mastim enorme, de pelo cor de ferrugem, focinho escuro de bochechas caídas,
peito e patas creme e coleira larga de ferro com espinhos de aço em volta do
pescoço, a marca do cão de guarda. A folha "c" tem o desmaiado de olhos
fechados (o quadro da pancada, que o jogo mostra enquanto ele está tonto, com
as estrelas desenhadas pelo código). O empinado vem da folha "a", porque o da
folha "c" é mais alto que o quadro. A folha "b" tem o agachado rosnando antes
da investida, os dois passos da corrida e o cansado de língua de fora.

Retoque de 2026-12-05: os dois passos da folha "c" eram quase iguais. Saíram
da folha "d" (d1.png, um ciclo de passada pedido com as patas trocando, com a
folha "c" e a "a" de referência): no passo 1 a pata da frente de cá vai
erguida e dobrada, no passo 2 as patas da frente e as de trás se abrem. O olho
de todas as poses acordadas é retocado à mão (EYES), o recolhido da investida
perde a mancha creme entre as patas de trás (PATCHES) e o pelo passa do
laranja vivo para o ocre baixo (FUR_FINAL).

Todos os quadros são de perfil, virados para a direita (o código vira o
desenho para o lado da corrida), com 102 por 98 pixels, os pés na linha 95 e
o meio do desenho na coluna 51, como os provisórios. Todos usam o mesmo
passo de pixel, então têm a mesma escala.

As folhas ficam fora do repositório. Sem elas este script não roda, e o
texto em art/source é a fonte.

Uso, de dentro de tools/art: python3 gba_guard_dog.py && python3 ../pixel_svg.py
"""

import sys
from collections import deque

import enemies
import trace
import world_trace
from canvas import Canvas

SHEETS = "/mnt/project-files/dungeons-gba/magnific/guard_dog/"
INK = "#1e181e"
W, H = 102, 98
CX, GROUND = 51, 95
# Passo de pixel das folhas (1024 px por volta de 200 casas).
PIXEL = 5.12

FUR = ["#f08c2e", "#c85a1e", "#7c1d34", "#5e1830"]
CREAM = ["#f3dfa6", "#ddb277", "#cfa268"]
MUZZLE = ["#5c4232", "#3b2530", "#2a2329"]
IRON = ["#3a3750", "#55526f", "#7c7b99", "#a9aac2", "#d6d8e6"]
EXTRA = ["#f7c53a", "#f4f1ea", "#d9578a", "#e49aa4"]
COLORS = [INK] + FUR + CREAM + MUZZLE + IRON + EXTRA
SOFT = (INK, "#2a2329", "#3b2530", "#5e1830", "#3a3750")
# A folha tem a sombra do pelo puxada para o vinho. O decalque lê com os tons
# de vinho, que separam bem a sombra do focinho, e depois a sombra vira
# marrom, para o pelo ler como ferrugem e não como vermelho.
SHADE = {"#7c1d34": "#8a5a3c", "#5e1830": "#3b2530"}
# Pelo final (retoque de 2026-12-05): o laranja vivo do decalque brigava com
# a sentinela, toda em preto e castanho. Testados areia, fulvo, ocre, mel,
# ferrugem, barro e tijolo sobre o chão do canil; o ocre baixo ficou: mais
# sóbrio, ainda quente, e o único que lê claro sobre as tábuas sem lavar o
# peito creme. Barro e ferrugem somem no chão, areia e fulvo apagam o peito.
FUR_FINAL = {"#f08c2e": "#cfa268", "#c85a1e": "#b87a18"}

# Pose: texto, folha e peça da folha (da esquerda para a direita, de cima
# para baixo).
POSES = {
    "walk": ("passo 1, rosnando, pata da frente erguida", "d1.png", 2),
    "walk_step": ("passo 2, rosnando, patas abertas", "d1.png", 3),
    "slam_windup": ("empinado, rosnando", "a1.png", 2),
    "slam": ("desmaiado no chão, de olhos fechados (o quadro do tonto)", "c1.png", 3),
    "charge_windup": ("agachado rosnando, antes da investida", "b1.png", 0),
    "charge": ("investida, esticado", "b1.png", 1),
    "charge_step": ("investida, recolhido", "b1.png", 2),
    "recover": ("cansado depois da investida, de língua de fora", "b1.png", 3),
}


# Olho retocado à mão: o decalque deixa só um risco creme, que some no
# focinho escuro. Cada pose acordada ganha um olho de 4 por 2 pixels, íris
# amarela clara atrás, pupila de tinta de 2 por 2 na frente (ele olha para
# onde vai) com o brilho branco no canto de cima da frente, e a sobrancelha
# de tinta por cima, caída para o focinho, que dá a cara de bravo. A
# coordenada é a do canto de cima de trás da pupila.
EYES = {
    "walk": (80, 38),
    "walk_step": (79, 38),
    "slam_windup": (66, 11),
    "charge_windup": (82, 52),
    "charge": (84, 49),
    "charge_step": (82, 42),
    "recover": (83, 39),
}
EYE = (
    (-2, -1, INK),
    (-1, -1, INK),
    (0, -1, INK),
    (1, -1, INK),
    (2, 0, INK),
    (-2, 0, "#fff1a8"),
    (-1, 0, "#fff1a8"),
    (0, 0, INK),
    (1, 0, "#f4f1ea"),
    (-2, 1, "#f7c53a"),
    (-1, 1, "#f7c53a"),
    (0, 1, INK),
    (1, 1, INK),
)


# Remendos à mão do decalque: (pose, retângulo x, y, largura, altura, cores
# trocadas, cor nova). No recolhido da investida o decalque deixava manchas
# brancas e um borrão creme entre as patas de trás; viram a sombra escura da
# pata de lá.
PATCHES = (
    ("charge_step", (34, 78, 6, 5), ("#f4f1ea",), "#3b2530"),
    ("charge_step", (57, 74, 5, 7), ("#f4f1ea",), "#3b2530"),
    ("charge_step", (43, 80, 14, 6), ("#f3dfa6", "#ddb277", "#5c4232", "#cfa268"), "#3b2530"),
)


def patch(c, pose):
    for name, (x0, y0, w, h), old, new in PATCHES:
        if name != pose:
            continue
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if c.get(x, y) in old:
                    c.px(x, y, new)


def eye(c, x, y):
    for dx, dy, color in EYE:
        c.px(x + dx, y + dy, color)


def ring(c):
    """Soma 1 pixel de tinta por fora da silhueta, só do lado de fora: os
    vãos fechados dentro do corpo não ganham anel (como em thicken.py)."""
    big = Canvas(c.w + 2, c.h + 2)
    big.blit(c, 1, 1)
    outside = set()
    todo = deque([(0, 0)])
    while todo:
        x, y = todo.popleft()
        if (x, y) in outside or not (0 <= x < big.w and 0 <= y < big.h) or big.p[y][x]:
            continue
        outside.add((x, y))
        todo.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    marks = [
        (x, y)
        for x, y in outside
        if any(big.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    ]
    for x, y in marks:
        big.p[y][x] = INK
    return big


def light(c):
    """Luz do alto à esquerda: o pelo logo abaixo do contorno de cima (ou à
    direita do contorno da esquerda) ganha o tom claro, um filete de 1 pixel
    no lombo, na cabeça e na frente das patas."""
    marks = []
    for y in range(c.h):
        for x in range(c.w):
            if c.p[y][x] != FUR[1]:
                continue
            if c.get(x, y - 1) == INK or (c.get(x - 1, y) == INK and c.get(x - 1, y - 1) == INK):
                marks.append((x, y))
    for x, y in marks:
        c.p[y][x] = FUR[0]


def draw(folder, sheet, index):
    path = folder + sheet
    box = world_trace.pieces(path)[index]
    c = trace.clean(trace.trace(path, box, PIXEL, COLORS), SOFT)
    enemies.despeckle(c)
    c.replace(FUR[0], FUR[1])
    light(c)
    for old, new in SHADE.items():
        c.replace(old, new)
    c = ring(c)
    assert c.w <= W and c.h <= GROUND + 1, "%s %d maior que o quadro" % (sheet, index)
    frame = Canvas(W, H)
    frame.blit(c, CX - c.w // 2, GROUND + 1 - c.h)
    return frame


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else SHEETS
    for pose, (text, sheet, index) in POSES.items():
        frame = draw(folder, sheet, index)
        patch(frame, pose)
        for old, new in FUR_FINAL.items():
            frame.replace(old, new)
        if pose in EYES:
            eye(frame, *EYES[pose])
        frame.save(
            "guard_dog_" + pose,
            "Cão de guarda (mastim de coleira de espinhos), %s. Olha para a direita.\n"
            "Decalcado de uma folha do Magnific por tools/art/gba_guard_dog.py.\n"
            "Contorno de fora engrossado por tools/art/thicken.py." % text,
        )


if __name__ == "__main__":
    main()
