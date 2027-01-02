class_name ChapterOneData
## Dados do capítulo 1, o castelo. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("O pátio e a muralha") e redesenhado no mesmo dia,
## sala por sala, com uma ideia em cada uma. Um pátio grande no meio, com a muralha no
## lado norte e a porta do chefe em cima dela, uma sala em cada canto e a adega de pedra
## por baixo. A volta é a do castelo inteiro: o arsenal, a adega, a capela, a muralha e a
## torre dos guizos. Com a mola, a muralha se sobe direto do pátio.
##
## - Pátio: quatro fossos fazem um caminho em cruz, da entrada à muralha e do arsenal à
##   cozinha, com a primeira chave no meio. Os baús F e I ficam em cima dos dois
##   bastiões, à vista de baixo, e de cada bastião se salta para o pátio. As duas
##   casamatas são gêmeas: a do leste guarda a escada que volta da adega, no alto de um
##   degrau, e a do oeste está murada e rachada, com o poço que cai no cofre da adega.
## - Arsenal: o bloco, de frente para a entrada, abre a grade da bomba, e a parede rachada
##   ao lado esconde a escada da adega.
## - Cozinha: o guizo que ensina. Ele, a cerca azul e o baú cabem na mesma tela. Um
##   golpe desce a azul da chave D e sobe a laranja do coração O, e o de dentro troca. Ele
##   fica na parede, ao lado da laranja, e se bate dos dois lados dela.
## - Adega: o piso cedeu, e o caminho passa pela ilha da chave G. O coração N fica num
##   cofre alto, sem porta: só se cai nele pelo poço, ou se sobe com a mola.
## - Brasas: a chama no meio de uma ponte em cruz, com uma tocha em cada braço e a
##   terceira na outra margem. Começa-se por ela, porque as três duram 4 s.
## - Capela: a planta em cruz, com os bancos de abrigo contra os atiradores do altar. A
##   escada das brasas sai no braço do norte, do mesmo lado da tela em que se entra nela.
## - Torre dos guizos: um anel de quatro cômodos numa tela só. A mola fica logo na
##   entrada, atrás da azul, e quem acende o guizo fica do lado errado da laranja: é
##   preciso dar a volta inteira com três golpes, na ordem certa. O primeiro guizo fica na
##   parede do cofre da mola e se bate também de dentro dele, para ninguém ficar preso ali.
##   No cômodo do meio, o fundo inteiro é um degrau alto, com a passagem da torre alta no
##   centro: vê-se logo que há aonde subir, e com a mola se volta a ele por mais dois golpes.
##   Até a v0.13.4 o degrau era um canto por cima da mola, e Marcelo passou direto por ele
##   duas vezes.
## - Torre alta: a arena da chave grande, que tranca até o último inimigo cair. Volta-se por
##   baixo, pela torre dos guizos. A escada que saía dela para o pátio não coube no desenho de
##   2026-12-26, com a escada no piso, e poupava poucos passos.
## - Tesouro: um cofre de gelo no meio da sala e uma galeria por cima, só com a mola.
## - Antessala: a última muralha, com tatus embaixo e atiradores em cima. Pede as três
##   ferramentas, e o chefe também.

const MAP := [
	"                              ####################                                 ",
	"                              #^^^^^^^^^^^^^^^^^^#                                 ",
	"                              #^^^^^^^^^^^^^^^^^^#                                 ",
	"####################          #^^^^^^^^^^^^^^^^^^#                                 ",
	"#######^^^^^^#######          #^^^^^^^^&^^^^^^^^^#                                 ",
	"#######^^^^^^#######          #^^^^^^^^^^^^^^^^^^#             ####################",
	"#####^^^^^^^^^^#####          #^^^^^^^^^^^^^^^^^^#             #^^^^^^^^^J^^^^^^^^#",
	"###^^^^^^^^^^^^^^###          #^^^^^^^^^^^^^^^^^^#             #^^^^^^^^^^^^^^^^^^#",
	"##^^^^^^^^^^^^^^^^##          #^^^^^^^^^^^^^^^^^^#             #dddddd######dddddd#",
	"#^^^m^^^^^^^^^^m^^^#          #########^^#########             #::x:::#:Q::#:::x::#",
	"#^^^^^^^^L^^^^^^^^^#          #########^^#########             #::::::#::::#::::::#",
	"#^^y^^^^^^^^^^^^u^^#          #########oo#########             #::::::##qq##::::::#",
	"##^^^^^^^^^^^^^^^^##          #^^^^^^^^^^^^^^^^^c#             #::::::::::::::::::#",
	"###^^^^^^^^^^^^^^###          #^^s^^^^^^^^^^^^s^^#             #::::::::::::::::::#",
	"#####^^^^^^^^^c#####          #dddddd######dddddd#             #########::#########",
	"#########tt#########          #::::::::::::::::::#          ############::######   ",
	"#########^^#########          #:::x::::::::::x:::#          ############55######   ",
	"#########^^#########          #::::::::::::::::::#          ##########c:::②②####   ",
	"#:::::#^^^^^^#:::::#          #::::::::::::::::::#          ##########::::②②####   ",
	"#:!:::#dddddd#::K::#          #########::#########          ##########::::::####   ",
	"#:::::f::::::!:::::####################::#############################::::::####   ",
	"#::m::f::::::#:::::##::::##::::#::::###::###::::#::::::::::##::::::::::::::::::#   ",
	"###hh#####hh####ff###::::##::::#::::###::###::::#::::::::::##::::###::::::::::s#   ",
	"#:!:::#::::::::::::::::::::::::4::::###aa###::::3:::::::::::::::::::::::::::H::#   ",
	"#:::::f::::::::::::::::::::::::4::::::::::::::::3::::::::::::::::::::::::::::::#   ",
	"#:::::f::m:::::::::##::::::######dddddddddddddd######::::::##::::###::::::::::s#   ",
	"#####################::::::#.▽▽.#..............#:③③:#::::::##::::::::::::::::::#   ",
	"#####################::::::#.▽▽.#..............#:③③:#::::::#############≡≡######   ",
	"#.①①.################::F:m:#....#..............#::::#:m::I:#############..######   ",
	"#.①①.################::::::#..?.#..............#::::#::::::#############..######   ",
	"#....###....C.....###dddddd##kk##..............#dddd#dddddd##......#####ee######   ",
	"#....###..........###......................................##......h...........#   ",
	"##bb########gg#######................................m....c##..O...h......D....#   ",
	"#..................###......,,,,,,,,,......,,,,,,,,,......###......!.........m.#   ",
	"#........m.........###......,,,,,,,,,......,,,,,,,,,......#############ff#######   ",
	"#...=.......0........1...........y.....A..................2....................#   ",
	"#....................1........................y...........2..........!.........#   ",
	"#....#########.....###......,,,,,,,,,......,,,,,,,,,......###..................#   ",
	"#........B.........##.......,,,,,,,,,......,,,,,,,,,.......##..................#   ",
	"#...........u......##......u...............................##..................#   ",
	"#####################......................................#####################   ",
	"                    ###################..###################                       ",
	"                              #########..#########                                 ",
	"                              #..................#                                 ",
	"                              #..m............m..#                                 ",
	"                              #..................#                                 ",
	"                              #####..........#####                                 ",
	"                              #####..........#####                                 ",
	"                              #..................#                                 ",
	"                              #........@.........#                                 ",
	"                              #..................#                                 ",
	"                              ####################                                 ",
	"                              ####################                                 ",
	"                              #############②②#####                                 ",
	"###########################################②②#####                                 ",
	"#.①①..,,,,,,,,,,,#::::::#.③③.##############..#####                                 ",
	"#.①①..,,......,,,#::::N:#.③③.##############..#####                                 ",
	"#.........G...,,,#::::::#....##....,/,,,###..#####                                 ",
	"#...........u.,,,#dddddd#....##..,,,.,,,###jj#####                                 ",
	"#.....,,......,,,............##..,,...E.,,,......#                                 ",
	"#.....,,,,,,..,,,......m.........................#                                 ",
	"#.....,,,,,,.....................................#                                 ",
	"#.....,,,,,,.................##..,,....i,,,.....i#                                 ",
	"#.....,,,,,,,,,,,......m.....##..,,,.,,,,,,......#                                 ",
	"#.....,,,,,,,,,,,............##....,/,,......./..#                                 ",
	"##################################################                                 ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(30, 0, 20, 10),
	Rect2i(0, 3, 20, 14),
	Rect2i(63, 5, 20, 10),
	Rect2i(30, 10, 20, 10),
	Rect2i(60, 15, 20, 14),
	Rect2i(0, 17, 20, 10),
	Rect2i(20, 20, 40, 22),
	Rect2i(0, 27, 20, 14),
	Rect2i(60, 29, 20, 12),
	Rect2i(30, 42, 20, 10),
	Rect2i(30, 52, 20, 14),
	Rect2i(0, 54, 30, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"3": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.LOCKED,
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.CRACKED,
	"d": ChapterMap.Block.LEDGE,
	"e": ChapterMap.Block.ICE,
	"f": ChapterMap.Block.BARRIER,
	"g": ChapterMap.Block.GATE,
	"h": ChapterMap.Block.BARRIER_ALT,
	"j": ChapterMap.Block.TORCH_DOOR,
	"k": ChapterMap.Block.CRACKED,
	"o": ChapterMap.Block.ICE,
	"q": ChapterMap.Block.ICE,
	"t": ChapterMap.Block.SHUTTER,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.KEY,
	"C": Item.Id.BOMB,
	"D": Item.Id.KEY,
	"E": Item.Id.FIRE,
	"F": Item.Id.HEART,
	"G": Item.Id.KEY,
	"H": Item.Id.KEY,
	"I": Item.Id.KEY,
	"J": Item.Id.HEART,
	"K": Item.Id.SPRING,
	"L": Item.Id.BOSS_KEY,
	"N": Item.Id.HEART,
	"O": Item.Id.HEART,
	"Q": Item.Id.HEART,
}

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "&"
const GOAL_TOOLS := [Item.Id.BOMB, Item.Id.FIRE, Item.Id.SPRING]

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"c563c7e9f8faed6394d0a342ded77392",
	"237e54ea5b9f245f7db51414970e7d52",
	"c9716e992ef27c4f589caa40aa11d939",
	"d3f6a72c4b675ffb0925f101117ba0a6",
]

## As pontas de escada que descem, pela primeira casa delas: a do arsenal, a da capela e a
## da casamata do leste, no pátio.
const WAYS_DOWN := [Vector2i(2, 28), Vector2i(74, 17), Vector2i(49, 26)]

## O que somar à casa do poço do pátio, pela primeira casa da sala dele: ele cai no
## cofre da adega.
const DROPS := {
	Vector2i(20, 20): Vector2i(-10, 30),
}

## Texto da placa ao pé do poço.
const MESSAGES := {
	Vector2i(30, 29): "O poço leva à adega, sem machucar. Os outros buracos do pátio, não.",
}

## A adega e as brasas são de pedra, por baixo do castelo.
const ROOM_THEMES := {
	Vector2i(0, 54): "stone",
	Vector2i(30, 52): "stone",
}
