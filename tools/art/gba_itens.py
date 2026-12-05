"""Arte definitiva dos cinco itens novos e dos efeitos das combinações, no
acabamento de GBA (2026-12-04).

As folhas do Magnific em /mnt/project-files/dungeons-gba/magnific/itens/
(icons_a.png, icons_b.png, fx_a.png, fx_b.png) serviram só de guia de forma e
cor: os desenhos são pequenos demais para decalque, então tudo aqui é
desenhado à mão, pixel a pixel, em grades de texto (Canvas.rows). Luz do alto
à esquerda, três tons e um brilho por material, contorno de tinta de 1 pixel
(com 2 o desenho pequeno some) e, nos ícones, o filete claro dos outros ícones
(tools/art/rim.py).

Desenhos e como o jogo os usa (lido no código, sem mudar nada):
- icon_boomerang, icon_fan, icon_ears, icon_leash, icon_fusion: ícones do HUD
  e dos baús, centrados no botão no tamanho natural (ui/tool_icons.gd).
- boomerang_1 e _2 (e boomerang_fire_1 e _2): o osso em voo.
  items/boomerang.gd alterna os dois quadros e gira o par de 90 em 90 graus em
  volta do centro: o 1 é o osso em L e o 2 é o mesmo osso a 45 graus, em V.
- gust_1 a _3: rajadas da ventarola, apontando para a direita; o jogo gira
  para a frente (items/hand_fan.gd).
- leash_tip: a coleira na ponta da guia, desenhada sem giro e centrada
  (items/leash.gd). A guia em si é uma linha de couro #b9824e de 2 px.
- chain: a corrente pendurada na face da parede do canil
  (world/dungeon_theme.gd, theme.hangings), com a argola embaixo.
- rocket_bomb_1 e _2: a bomba da bazuca para a direita; o código põe a origem
  8 px antes da borda direita, no meio da bomba, e gira para a frente.
- flame_jet_1 a _3: labaredas do lança-chamas para a direita, ampliadas de
  0,7 a 1,5 vez com a distância (items/fusion.gd).
- glide_trail_1 e _2: sopros do rastro do voo planado, encolhidos e
  apagados com a idade.

Uso, de dentro de tools/art: python3 gba_itens.py && python3 ../pixel_svg.py
"""

from canvas import Canvas

INK = "#1e181e"
RIM = "#a9aac2"

# Osso: o creme dos ossos do canil (bones_pile), com brilho branco.
BONE = {"o": INK, "c": "#ffffff", "b": "#f9ecc4", "s": "#e8c98e", "d": "#cfa268"}
# Osso em brasa: a mesma grade, com o contorno vinho e o miolo dourado.
EMBER = {
    "o": "#7c1d34",
    "c": "#fff1a8",
    "b": "#f7c53a",
    "s": "#f08c2e",
    "d": "#c85a1e",
    "f": "#f08c2e",
    "y": "#f7c53a",
    "r": "#d83a3f",
    "w": "#fff1a8",
}
# Papel azul da ventarola, varetas de madeira e rebite dourado.
FAN = {
    "o": INK,
    "c": "#ffffff",
    "w": "#c6efff",
    "l": "#6cc3f2",
    "m": "#3b7bdc",
    "H": "#b9824e",
    "h": "#8a5a3c",
    "e": "#5c4232",
    "y": "#f7c53a",
}
# Orelhas pretas do Giorgino (o mesmo #2a2329), com a dobra marrom, a cara
# branca e o vento claro.
EARS = {
    "e": "#5c4232",
    "o": "#0e0b0d",
    "k": "#2a2329",
    "h": "#433f5a",
    "H": "#615e7c",
    "W": "#ffffff",
    "w": "#f4f1ea",
    "s": "#c7c1cf",
    "v": "#c6efff",
    "b": "#6cc3f2",
}
# Couro da guia (a mesma cor da linha que o jogo desenha) e a coleira.
LEATHER = {"L": "#ddb277", "l": "#b9824e", "m": "#8a5a3c", "e": "#5c4232"}
COLLAR = {
    "o": INK,
    "p": "#f0705c",
    "c": "#d83a3f",
    "r": "#9c2338",
    "d": "#5e1830",
    "Y": "#fff1a8",
    "y": "#f7c53a",
    "g": "#d99a1c",
    "G": "#b87a18",
    "a": "#d6d8e6",
    "s": "#8d8798",
    "W": "#ffffff",
}
# Ferro da corrente, com um ponto de ferrugem do canil.
IRON = {
    "o": INK,
    "H": "#d6d8e6",
    "l": "#a9aac2",
    "m": "#7c7b99",
    "s": "#55526f",
    "f": "#c85a1e",
}
# Bomba da bazuca: o ferro da bomba do jogo (icon_bomb), aletas vermelhas,
# bico de aço e o fogo do rastro.
ROCKET = {
    "o": "#0e0b0d",
    "D": "#262335",
    "d": "#3a3750",
    "m": "#55526f",
    "h": "#7c7b99",
    "w": "#a9aac2",
    "a": "#d6d8e6",
    "s": "#8d8798",
    "p": "#f0705c",
    "c": "#d83a3f",
    "r": "#9c2338",
    "W": "#fff1a8",
    "y": "#f7c53a",
    "f": "#f08c2e",
    "e": "#c85a1e",
}
FIRE = {"r": "#9c2338", "e": "#c85a1e", "f": "#f08c2e", "y": "#f7c53a", "W": "#fff1a8"}
WIND = {"W": "#ffffff", "v": "#c6efff", "b": "#6cc3f2"}


def canvas_of(name, rows, colors, width, height):
    assert len(rows) == height, (name, len(rows))
    for i, row in enumerate(rows):
        assert len(row) == width, (name, i, len(row), row)
    c = Canvas(width, height)
    c.rows(0, 0, rows, colors)
    return c


def rimmed(core):
    """O filete claro de 1 pixel por fora, como rim.py: o desenho cresce 1
    pixel de cada lado e os vãos fechados ficam vazios."""
    out = Canvas(core.w + 2, core.h + 2)
    out.blit(core, 1, 1)
    outside = set()
    stack = [(0, 0)]
    while stack:
        x, y = stack.pop()
        if (x, y) in outside or not (0 <= x < out.w and 0 <= y < out.h):
            continue
        if out.p[y][x] is not None:
            continue
        outside.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    marks = [
        (x, y)
        for x, y in outside
        if any(
            out.get(x + dx, y + dy) is not None and (x + dx, y + dy) not in outside
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
        )
    ]
    for x, y in marks:
        out.p[y][x] = RIM
    return out


# Osso bumerangue -------------------------------------------------------------

# Quadro 1: o osso em L, com dois nós em cada ponta. O braço de pé tem a luz
# na beira esquerda e a sombra na direita; o deitado, a luz em cima.
BOOMERANG_1 = [
    ".oo..oo.............",
    "ocboocbo............",
    "ocbbbbso............",
    "obbbbsdo............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.............",
    ".ocbbso.........ooo.",
    ".ocbbsooooooooooccbo",
    ".ocbbbccccccccccbbso",
    ".ocbbbbbbbbbbbbbbbo.",
    ".osbbbbbbbbbbbbbbbo.",
    "..osssssssssssssbbso",
    "...ooooooooooooossdo",
    "................ooo.",
]

# Quadro 2: o mesmo osso a 45 graus, em V, com o ápice em cima.
BOOMERANG_2 = [
    "....................",
    "........oooo........",
    ".......occbso.......",
    ".......ocbbso.......",
    "......ocbbbbso......",
    "......ocbbbbso......",
    ".....ocbbbbbbso.....",
    ".....ocbbbbbbso.....",
    "....ocbbbssbbbso....",
    "...ocbbbsoocbbbso...",
    "..oocbbbdoosbbbsoo..",
    ".occbbbdo..osbbbcso.",
    "ocbbbbso....ocbbbbso",
    "osbbbbdo....osbbbbdo",
    "..obbso......ocbbo..",
    "..ocbso......ocbso..",
    "..ossdo......ossdo..",
    "...ooo........ooo...",
    "....................",
]

# Labaredas por cima do osso em brasa: só nos vãos de dentro, que giram com
# o osso (letras f, y, r de EMBER; "." deixa o osso como está).
FIRE_1 = [
    "........r...........",
    ".......rfr..........",
    "........fyr.........",
    "........yfr.........",
    ".......ryf..........",
    ".......fyr..........",
    ".......rf...r.......",
    "...........rfr..r...",
    "..........rfyfrrf...",
    ".......r...fyyfry...",
    ".......fr.ryfyfy....",
    "...........r..r.....",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
]
FIRE_2 = [
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    ".........rr.........",
    "........ryfr........",
    ".......rfyyfr.......",
    "........fyf.........",
    ".........r..........",
    "....................",
    "....................",
    "....................",
]


def boomerang():
    note = "Desenhado à mão em tools/art/gba_itens.py (2026-12-04), no creme dos ossos."
    one = canvas_of("boomerang_1", BOOMERANG_1, BONE, 20, 19)
    two = canvas_of("boomerang_2", BOOMERANG_2, BONE, 20, 19)
    one.save(
        "boomerang_1",
        "Osso bumerangue em voo, quadro 1: osso dobrado em L, com dois nós em cada\n"
        "ponta. O código gira o par de quadros de 90 em 90 graus.\n" + note,
    )
    two.save(
        "boomerang_2",
        "Osso bumerangue em voo, quadro 2: o mesmo osso a 45 graus, em V.\n" + note,
    )
    for index, rows, fire in ((1, BOOMERANG_1, FIRE_1), (2, BOOMERANG_2, FIRE_2)):
        burning = canvas_of("fire", rows, EMBER, 20, 19)
        flames = canvas_of("fire", fire, EMBER, 20, 19)
        for y in range(19):
            for x in range(20):
                if flames.p[y][x] and not burning.p[y][x]:
                    burning.p[y][x] = flames.p[y][x]
        burning.save(
            "boomerang_fire_%d" % index,
            "Osso bumerangue em chamas, quadro %d: o osso em brasa, com o contorno\n"
            "vinho e labaredas nos vãos de dentro.\n" % index + note,
        )
    rimmed(one).save(
        "icon_boomerang",
        "Osso bumerangue do HUD e dos baús: o osso em voo (boomerang_1) com o\n"
        "filete claro dos ícones.\n" + note,
    )


# Ventarola -----------------------------------------------------------------

# Leque de papel aberto em leque de 110 graus, inclinado para o alto à
# direita, com o pivô embaixo à esquerda (retoque de 2026-12-05: as varetas de
# antes, riscadas uma a uma, viravam um xadrez a 1x). Cinco dobras largas em
# dois azuis, sem vinco desenhado, a beira de cima com o brilho claro, as duas
# varetas-guarda de madeira nas beiradas, a base de madeira lisa em volta do
# rebite dourado e o cabo curto saindo para baixo à esquerda. A beira reta de
# cada dobra e o cabo é que afastam a leitura de concha.
FAN_CORE = [
    "..ooooooo.............",
    ".oHwwwwwwoo...........",
    ".oHHllwwwwwooo........",
    "..oHllllmmmwwwo.......",
    "..oHllllmmmmmwwo......",
    "..oHllllmmmmmlwwo.....",
    "..oHllllmmmmlllwwo....",
    "..oHlllmmmmmllllwwo...",
    "...oHllmmmmllllllwwo..",
    "...oHllmmmllllllmmwo..",
    "...oHllmmmllllmmmmwo..",
    "...oHllmmllllmmmmmmwo.",
    "...oHHHHlllmmmmmmmmwo.",
    "...oHHHHhlmmmmmmmmmwwo",
    "....oHHhhhmmmmmllllwwo",
    "....oHhhhhlllllllllwwo",
    "....oyHHHhllllllllllwo",
    "...oHhhoHHHHHHllllllwo",
    "..oHhho.ooooooHHHHHHwo",
    ".oHhho........oooooHHo",
    "..oho..............oo.",
    "...o..................",
]


def fan():
    core = canvas_of("icon_fan", FAN_CORE, FAN, 22, 22)
    rimmed(core).save(
        "icon_fan",
        "Ventarola do HUD e dos baús: leque de papel azul aberto, inclinado, com\n"
        "cinco dobras largas, varetas-guarda de madeira, rebite dourado e cabo.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04, refeito em\n"
        "2026-12-05), com o filete claro.",
    )


# Orelhas de voo --------------------------------------------------------------

# Retoque de 2026-12-05: as duas orelhas soltas, de lado de dentro rosa, liam
# como duas gotas. Agora são as orelhas pretas do Giorgino abertas como asas,
# presas na cabeça dele (preta em cima, com a lista e o focinho brancos e as
# manchas dos olhos), com a ponta mole caída como orelha e a dobra marrom por
# baixo, como no desenho dele. A cabeça é o que faz ler "orelha de cachorro"
# de imediato; as asas abertas e os riscos de vento embaixo dão o voo. A
# orelha da direita fica a meia luz (a luz vem da esquerda).
EARS_CORE = [
    "........................",
    "........................",
    "........................",
    "..oooo............oooo..",
    ".oHHHHoo........oohhhho.",
    "ohhhhhHHoo....oohhhhhhho",
    "okkkkkkhHHo..ohhhkkkkkko",
    "okkkkkkkkkhoohkkkkkkkkko",
    "okeooeekkkkookkkkeeooeko",
    "oeeo.ookkkkkkkkkkoo.oeeo",
    ".....okkkkkkkkkkkko.....",
    ".....okkkkkWWkkkkko.....",
    ".....okkkkWWWWkkkko.....",
    ".....okokkWWWWkkoko.....",
    ".....owowwWWWWwwowo.....",
    ".....owwwwwWWwwwwwo.....",
    ".....oswwwoooowwwso.....",
    "......osswwoowwsso......",
    ".......oooooooooo.......",
    "........................",
    "...bvWW..........WWvb...",
    "........................",
    ".....bvW........Wvb.....",
    "........................",
]


def ears():
    core = canvas_of("icon_ears", EARS_CORE, EARS, 24, 24)
    rimmed(core).save(
        "icon_ears",
        "Orelhas de voo do HUD e dos baús: a cabeça do Giorgino com as orelhas\n"
        "pretas abertas como asas, pontas moles caídas, e riscos de vento embaixo.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04, refeito em\n"
        "2026-12-05), com o filete claro dos ícones.",
    )


# Guia retrátil ---------------------------------------------------------------

# A guia de couro enrolada em duas voltas (em cima, à direita) e, na ponta, a
# coleira vermelha com a fivela dourada, que é o que o Giorgino lança.
LEASH_CORE = [
    "..............ooooo.....",
    "............ooLLLLLoo...",
    "...........oLLlllllLlo..",
    "..........oLlmooooomllo.",
    "..........oLmo.....omlo.",
    ".........oLlo.......omlo",
    ".........oLlo.......omlo",
    ".........oLlo.......omlo",
    "..........olmo.....omlo.",
    "..........oLmmooooommlo.",
    "..........oLllmmmmmmlo..",
    "..........oLlooommmoo...",
    "..oooooooolLo..ooo......",
    ".opppcccoaaso...........",
    "opcdoooosaso............",
    "oco......oro............",
    "oco......oro............",
    "occoooooorro............",
    "opccoYyyorro............",
    ".occoyoGoro.............",
    "..oooooooo..............",
]


def leash():
    colors = dict(COLLAR, **LEATHER)
    core = canvas_of("icon_leash", LEASH_CORE, colors, 24, 21)
    rimmed(core).save(
        "icon_leash",
        "Guia retrátil do HUD e dos baús: a guia de couro enrolada em duas voltas\n"
        "e a coleira vermelha com a fivela dourada, com o filete claro em volta.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04).",
    )


# Coleira de fusão ------------------------------------------------------------

# A coleira vermelha fechada, vista do alto e de frente: a faixa de trás
# mostra o lado de dentro, escuro, e a da frente, alta, o lado de fora. Embaixo,
# a argola e a medalha dourada com o brilho.
FUSION_CORE = [
    "........oooooo........",
    "......ooppppppoo......",
    "....ooppccccccccoo....",
    "...oppcccccccccccro...",
    "..oppccddddddddccrro..",
    ".oppcdoooooooooodrrro.",
    ".opcdo..........odrro.",
    "opcco............orrro",
    "opcco............orrro",
    "opcco............orrro",
    ".opcco..........orrro.",
    ".opcccoooooooooorrrro.",
    "..occccccooooorrrrro..",
    "...occcccoaosorrrro...",
    "....oocccosaoorrro....",
    "......ooooooooooo.....",
    ".........oyyyo........",
    "........oyYWyyo.......",
    "........oyWYyygo......",
    "........oyyyggGo......",
    ".........oggGGo.......",
    "..........oooo........",
]


def fusion():
    core = canvas_of("icon_fusion", FUSION_CORE, COLLAR, 22, 22)
    rimmed(core).save(
        "icon_fusion",
        "Coleira de fusão do HUD e dos baús: a coleira vermelha fechada com a\n"
        "argola de aço e a medalha dourada brilhante, com o filete claro.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04).",
    )


# Efeitos --------------------------------------------------------------------

# Rajadas da ventarola, para a direita: o risco nasce curto (1), corre inteiro
# com o rolo na cabeça (2) e se desfaz em pedaços (3). Branco no miolo, azul
# claro na cauda e um azul médio na beira de baixo, para ler no chão claro.
GUST = [
    [
        "................",
        "......bvvWWWW...",
        "................",
        "................",
        "........bvWWW...",
        "................",
    ],
    [
        "...........vWW..",
        "..bvvvWWWWW...W.",
        "...........bWWv.",
        "................",
        "....bvvWWWWWW...",
        "................",
    ],
    [
        "................",
        "....bv..vWW..vW.",
        "................",
        ".............v..",
        ".......bv.vWW...",
        "................",
    ],
]

# Sopros do rastro do voo: uma nuvenzinha que se abre em duas.
GLIDE = [
    [
        "...WW.....",
        ".WWvvWW...",
        "WvvbbvvW..",
        ".bbb.bbb..",
        "..........",
    ],
    [
        "..........",
        "..WW..WW..",
        ".WvvWWvvW.",
        "..bb..bbb.",
        "..........",
    ],
]

# Ponta da guia: a coleira vermelha vista de cima e de frente, com a fivela
# dourada na frente e a argola de aço em cima, onde a guia se prende.
LEASH_TIP = [
    "......oo......",
    "..oooosaoooo..",
    ".oppcccccccro.",
    "opcdoooooodrro",
    "oco........oro",
    "occooooooooroo",
    "opcccoYyorrrro",
    ".occcoyGorrro.",
    "..ooooooooo...",
    "..............",
]

# Corrente na parede: a chapa presa na pedra, elos alternados de frente
# (oval com o vão) e de lado (barra estreita), e a argola grande embaixo.
CHAIN_PLATE = [
    "..oooooo..",
    "..oHllmo..",
    "..ommsso..",
    "...oooo...",
]
CHAIN_FACE = [
    "...oooo...",
    "..oHHlmo..",
    ".oHloolso.",
    ".olo..oso.",
    ".olo..oso.",
    ".omsoosso.",
    "..osssso..",
    "...oooo...",
]
# Elo de lado: barra estreita, com o comprimento de cada trecho.
def chain_edge(height):
    rows = ["...oHlo..."] + ["...olso..."] * (height - 3) + ["...omso..."]
    rows = ["....oo...."] + rows[1:] + ["....oo...."]
    return canvas_of("edge", rows, IRON, 10, height)


CHAIN_RING = [
    "..oooooo..",
    ".oHHllmmo.",
    "oHloooomso",
    "olo....oso",
    "olo....oso",
    "omsooooofo",
    ".omsssssso",
    "..oooooo..",
]


# Bomba da bazuca: a bomba redonda do jogo com bico de aço na frente, aletas
# vermelhas e o bocal atrás, e o rastro de fogo, que muda entre os quadros.
# O miolo da bomba fica 8 px antes da borda direita, onde o código põe a origem.
ROCKET_BODY = [
    "..............................",
    "............ooo.....oooo......",
    "...........opco...oommmmoo....",
    "...........occro.ommhhmmmdo...",
    "............orrooomhwwhmmdo...",
    "...........ossaoomhwwhmmmmdoo.",
    "...........osaoomhhhmmmmmddaso",
    "...........osaoommmmmmmmmddsso",
    "...........ossoommmmmmmmdddoo.",
    "............orrooommmmmddddo..",
    "...........occro.oddmmdddDo...",
    "...........orrro..ooddddoo....",
    "............ooo.....oooo......",
    "..............................",
]
ROCKET_FLAME = [
    [
        "..............................",
        "..............................",
        "..............................",
        "..............................",
        "........eef...................",
        "..e.effyyyyf..................",
        "effyyyWWWWWy..................",
        ".eefyyyWWWWy..................",
        "....effffyyf..................",
        ".......ee.....................",
        "..............................",
        "..............................",
        "..............................",
        "..............................",
    ],
    [
        "..............................",
        "..............................",
        "..............................",
        "..............................",
        "......e.......................",
        "....eefyyyyf..................",
        ".e.efyyWWWWy..................",
        "eeffyyyyWWWy..................",
        "...eeffyyyyf..................",
        ".......eef....................",
        "..............................",
        "..............................",
        "..............................",
        "..............................",
    ],
]

# Labaredas do lança-chamas, para a direita: a cabeça redonda e clara na
# frente, línguas de fogo escuras soltas para trás. Sem contorno de tinta,
# com a beira vermelho-escura.
FLAME = [
    [
        "..................",
        "...........rrr....",
        "......r..rreeerr..",
        "....r..rreffffer..",
        "..r..rreffyyyyfer.",
        ".r.rreffyyyWWyyfr.",
        "r.reffyyyWWWWWyfr.",
        ".rreffyyWWWWWWyfer",
        "..rreffyyyWWWyyfr.",
        "...r.reffyyyyyffr.",
        ".....rreeffffeer..",
        ".......r.rreeerr..",
        "............rr....",
        "..................",
    ],
    [
        "..................",
        "............rr....",
        "..r.....rrreeerr..",
        "......rreeffffer..",
        "...r.reefyyyyyfer.",
        "....reffyyyWWyyfr.",
        ".rrreffyyWWWWWyfr.",
        "r.reffyyWWWWWWyfer",
        "...reffyyyWWWyyfr.",
        "..r.reefyyyyyffer.",
        "......rreffffeer..",
        "....r...rreeerr...",
        "..........rr......",
        "..................",
    ],
    [
        "..................",
        "..........rrr.....",
        ".....r..rreeerr...",
        "...r...reffffeer..",
        ".....rreffyyyyfer.",
        "..rrreffyyyWWyyfr.",
        "rr.reffyyWWWWWyfer",
        "...reffyyWWWWWWyfr",
        ".r.rreffyyWWWyyfr.",
        "....r.reefyyyyffr.",
        "......rreeffffer..",
        "...r.....rreeerr..",
        "...........rr.....",
        "..................",
    ],
]


def combos():
    for i, flame in enumerate(ROCKET_FLAME, 1):
        rocket = canvas_of("rocket", ROCKET_BODY, ROCKET, 30, 14)
        rocket.blit(canvas_of("trail", flame, ROCKET, 30, 14), 0, 0)
        rocket.save(
            "rocket_bomb_%d" % i,
            "Bomba voadora da bazuca, para a direita, quadro %d: a bomba com bico de\n"
            "aço, aletas vermelhas e o rastro de fogo atrás.\n"
            "Desenhado à mão em tools/art/gba_itens.py (2026-12-04)." % i,
        )
    for i, rows in enumerate(FLAME, 1):
        canvas_of("flame", rows, FIRE, 18, 14).save(
            "flame_jet_%d" % i,
            "Labareda do lança-chamas, para a direita, quadro %d: cabeça clara na\n"
            "frente e línguas de fogo para trás.\n"
            "Desenhado à mão em tools/art/gba_itens.py (2026-12-04)." % i,
        )


def effects():
    for i, rows in enumerate(GUST, 1):
        canvas_of("gust", rows, WIND, 16, 6).save(
            "gust_%d" % i,
            "Rajada da ventarola, quadro %d: riscos de vento, branco no miolo e\n"
            "azul na cauda, apontando para a direita. O jogo gira o desenho para a\n"
            "frente. Desenhado à mão em tools/art/gba_itens.py (2026-12-04)." % i,
        )
    for i, rows in enumerate(GLIDE, 1):
        canvas_of("glide", rows, WIND, 10, 5).save(
            "glide_trail_%d" % i,
            "Sopro do rastro do voo planado, quadro %d: nuvenzinha de vento.\n"
            "Desenhado à mão em tools/art/gba_itens.py (2026-12-04)." % i,
        )
    canvas_of("leash_tip", LEASH_TIP, COLLAR, 14, 10).save(
        "leash_tip",
        "Ponta da guia retrátil: a coleira vermelha com a fivela dourada e a\n"
        "argola de aço da guia, que voa à frente do Giorgino e prende na estaca.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04).",
    )
    chain = Canvas(10, 28)
    # Cada elo de lado passa pelo vão dos elos de frente: vai primeiro, por
    # baixo, e as pontas ficam escondidas sob as faixas dos elos de frente.
    chain.blit(chain_edge(14), 0, 3)
    chain.blit(chain_edge(10), 0, 13)
    chain.blit(canvas_of("face", CHAIN_FACE, IRON, 10, 8), 0, 2)
    chain.blit(canvas_of("face", CHAIN_FACE, IRON, 10, 8), 0, 11)
    chain.blit(canvas_of("plate", CHAIN_PLATE, IRON, 10, 4), 0, 0)
    chain.blit(canvas_of("ring", CHAIN_RING, IRON, 10, 8), 0, 20)
    chain.save(
        "chain",
        "Corrente pendurada na face da parede do canil: a chapa presa na pedra,\n"
        "elos de frente e de lado e a argola embaixo, com um ponto de ferrugem.\n"
        "Desenhado à mão em tools/art/gba_itens.py (2026-12-04).",
    )


def save_all():
    boomerang()
    fan()
    ears()
    leash()
    fusion()
    effects()
    combos()


if __name__ == "__main__":
    save_all()
