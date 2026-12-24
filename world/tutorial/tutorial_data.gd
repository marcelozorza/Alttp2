class_name TutorialData
## Dados do tutorial, a dungeon de teste do mundo de chegada. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap. O tipo
## de cada bloqueio e o item de cada baú ficam em tabelas separadas do mapa.
##
## Refeita do zero em 2026-12-24 ("A volta em espiral"). Quem entra no salão vê logo
## à frente, em cima de um terraço alto, a porta do chefe, e a dungeon inteira é a
## volta até lá: a bomba a leste, a chama a oeste, a mola a nordeste, e da sala da
## mola um corredor alto desce de volta ao terraço, por cima de onde se começou.
##
## Cada bloqueio aparece antes do item que o resolve, e cada item tem um uso a poucos
## passos do baú: a parede rachada do coração B, o gelo do coração D e o degrau da
## própria sala da mola. Um bloqueio de porta fica uma casa para dentro da sala, num
## nicho entre duas paredes, para aparecer inteiro na tela.

const MAP := [
	"                         ####################                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #:::::::::*::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #::::::::::::::::::#                             ",
	"                         #########::#########                             ",
	"                         #########::#########     ########################",
	"                         #:::::::#88#:::::::#     #::::::::::::::::::::::#",
	"                         #:::::::?::::::::::#     #:::::::::::m::::::::F:#",
	"                         #::::##::::::##::::#     #::::::::::::::::::::::#",
	"                         #::m::::::::::::m::#     #::::::::::::::::::::::#",
	"                         #::::::::::::::::::#     #:::::#dddddddddddddddd#",
	"                         #::::##::::::##::::#     #:::::#................#",
	"                         #:::::::::u::::::::#     #:::::#..############..#",
	"                         #::::::::::::::::::#     #:::::#..#..........#..#",
	"                         #########::#########     #:::::#..#....E.....#..#",
	"                    ##############::###############:::::#..#..........#..#",
	"                    #::::::::::::#99#::::::::::::##:::::#..#####..#####..#",
	"                    #:::::::::::::::::::::::::::::::::::#................#",
	"                    #:::::::::::::::::::::::::::::::::::#..........i.....#",
	"#####################::::::::::::::::::::::::::::##:::::#..?.............#",
	"#....#.............##dddddd##dddddddddddd##dddddd##########..#############",
	"#.D..#.....m.......##......##............##......##########..#########    ",
	"#....#....##..##...##............................##.......#44#....####    ",
	"#....#.............##......m............y........##...............2..#    ",
	"##33##.............##....##....##....##....##....##...##..........2B.#    ",
	"#..................##............................##...............#..#    ",
	"#....i............####..........................####.........?....####    ",
	"#....................1.....................................A.........#    ",
	"#....................1...............................................#    ",
	"#.................####..........................####.................#    ",
	"#....########..?...##............................##............u.....#    ",
	"#....#......#......##....##....##....##....##....##...##........##...#    ",
	"#....#...C..#...m..##.................?.....m....##..................#    ",
	"#...........#......##............................##..................#    ",
	"##################################..##################################    ",
	"                         #########..#########                             ",
	"                         ###.....#aa#.....###                             ",
	"                         #..................#                             ",
	"                         #.....=......0...?.#                             ",
	"                         #....##......##....#                             ",
	"                         #..................#                             ",
	"                         #......?...........#                             ",
	"                         #.........@........#                             ",
	"                         ###..............###                             ",
	"                         ####################                             ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(25, 0, 20, 10),
	Rect2i(25, 10, 20, 10),
	Rect2i(50, 10, 24, 16),
	Rect2i(20, 20, 30, 20),
	Rect2i(0, 24, 20, 16),
	Rect2i(50, 26, 20, 14),
	Rect2i(25, 40, 20, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.CRACKED,
	"3": ChapterMap.Block.ICE,
	"4": ChapterMap.Block.ICE,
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
	Vector2i(32, 46):
	"Toda dungeon tem gelo, porta trancada, parede rachada e lugar alto. Cada um pede um item.",
	Vector2i(42, 43):
	"Empurre o bloco até o botão do chão. Com o bloco em cima, a grade fica aberta.",
	Vector2i(61, 31):
	"Cada item que você achar ganha um botão. Viu um bloqueio antes? Volte lá com o item.",
	Vector2i(38, 37):
	"START abre o mapa, com os baús, as portas e os bloqueios das salas em que você já entrou.",
	Vector2i(15, 35): "Inimigos às vezes deixam um ossinho. O ossinho cura.",
	Vector2i(59, 24):
	"Aqui, cada item fica sempre no mesmo baú. No Randomizado, uma semente embaralha os itens.",
	Vector2i(33, 12): "O chefe pede os itens desta dungeon. Use tudo o que você achou.",
}
