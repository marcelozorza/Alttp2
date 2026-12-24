class_name TutorialData
## Dados do tutorial, a dungeon de teste do mundo de chegada. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap. O tipo
## de cada bloqueio e o item de cada baú ficam em tabelas separadas do mapa.
##
## Refeita do zero em 2026-12-24 ("A volta em espiral") e refinada no mesmo dia, sala
## por sala. Quem entra no salão vê na primeira tela, em cima de um balcão alto, a
## porta de gelo que leva ao chefe, e a dungeon inteira é a volta até lá: a bomba a
## leste, a chama a oeste, a mola a nordeste, e da sala da mola um terraço leva de
## volta ao balcão, por cima de onde se começou.
##
## Cada sala tem uma ideia que se lê numa tela: o cofre com o lobo em volta (bomba), a
## capela guardada por dois cubos de gelo (chama), o nicho do baú de onde só se sobe
## com o que ele guarda (mola), e a antessala, que cobra os três itens em sequência.
## O segredo é o coração F: aparece num quarto fechado ao lado do salão, e o caminho
## até ele começa na parede rachada do alto.
##
## Cada bloqueio aparece antes do item que o resolve, e cada item tem um uso a poucos
## passos do baú. Um bloqueio de porta fica uma casa para dentro da sala, num nicho
## entre duas paredes, para aparecer inteiro na tela.

const MAP := [
	"                        ####################                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^*^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #########^^#########                        ",
	"                        #########^^#########                        ",
	"                        #^^^^^^^#88#^^^^^^^#                        ",
	"                        #^^^^^^^^^^^^^^^^^^#                        ",
	"                        #^^^^^^^^^^u^^^^^^^#                        ",
	"                        #ddddd########ddddd#                        ",
	"                        #:::::#::::::#:::::#                        ",
	"                        #::m::::::::::::m::#                        ",
	"                        #::::::::::::::::::#                        ",
	"                        ###:::::?::::::::###    ####################",
	"                        #########::#########    #::::::::::::::::###",
	"                    #############::##############::::::::::m:::::###",
	"                    #############::#####::::::::::::::m::::::::::###",
	"##########################::::###::#####:::::::::::::::::::::::::###",
	"#....##......##....##::::5::::###99####::::::::##############ddd####",
	"#.D..##..C...##.m..##::::5::::::::::::::m::::::##.........i.#...####",
	"#....##......##....####dd#::::::::::m::::::::::##.............E.####",
	"##33###......###..###.F..#ddd#::::::::#dddddddd##..?.......i#...####",
	"#.......i..i.......##....#...#dddddddd#........######..#############",
	"#..................#######..m...........y......######..#############",
	"#........................1..........................#44#.......#####",
	"#............?...........1..........?..........................#...#",
	"#################################..##############..####..####..2...#",
	"                        #########..#########    #..#......m.#..2.B.#",
	"                        ####....#aa#....####    #...........#..#...#",
	"                        ###..............###    #........A..#..#####",
	"                        #..................#    #..#........#......#",
	"                        #.......=.....0....#    #..##########......#",
	"                        #..................#    #................u.#",
	"                        #..............?...#    #...?..............#",
	"                        #......?..@........#    ####################",
	"                        ###..............###                        ",
	"                        ####################                        ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(24, 0, 20, 10),
	Rect2i(24, 10, 20, 10),
	Rect2i(48, 18, 20, 10),
	Rect2i(20, 20, 28, 12),
	Rect2i(0, 22, 20, 10),
	Rect2i(48, 28, 20, 12),
	Rect2i(24, 32, 20, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.CRACKED,
	"3": ChapterMap.Block.ICE,
	"4": ChapterMap.Block.ICE,
	"5": ChapterMap.Block.CRACKED,
	"8": ChapterMap.Block.CRACKED,
	"9": ChapterMap.Block.ICE,
	"a": ChapterMap.Block.GATE,
	"d": ChapterMap.Block.LEDGE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.BOMB,
	"B": Item.Id.HEART,
	"C": Item.Id.FIRE,
	"D": Item.Id.HEART,
	"E": Item.Id.SPRING,
	"F": Item.Id.HEART,
}

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "*"
const GOAL_TOOLS := [Item.Id.FIRE, Item.Id.SPRING]

## Texto de cada placa de mensagem ("?" no mapa), pela casa dela. As placas
## explicam o jogo passo a passo, sem parar o jogador (pedido de Marcelo em
## 2026-11-10): os bloqueios e os itens, o bloco e o botão, o mapa, o ossinho,
## a diferença entre o jogo original e o Randomizado, e o chefe.
const MESSAGES := {
	Vector2i(31, 39):
	"Toda dungeon tem gelo, porta trancada, parede rachada e lugar alto. Cada um pede um item.",
	Vector2i(39, 38):
	"Empurre o bloco até o botão do chão. Com o bloco em cima, a grade fica aberta.",
	Vector2i(52, 38):
	"Cada item que você achar ganha um botão. Viu um bloqueio antes? Volte lá com o item.",
	Vector2i(36, 30):
	"START abre o mapa, com os baús, as portas e os bloqueios das salas em que você já entrou.",
	Vector2i(13, 30): "Inimigos às vezes deixam um ossinho. O ossinho cura.",
	Vector2i(51, 26):
	"Aqui, cada item fica sempre no mesmo baú. No Randomizado, uma semente embaralha os itens.",
	Vector2i(32, 18): "O chefe pede os itens desta dungeon. Use tudo o que você achou.",
}
