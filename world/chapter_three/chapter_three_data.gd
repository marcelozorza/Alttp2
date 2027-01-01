class_name ChapterThreeData
## Dados do capítulo 3, as ruínas. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("A pirâmide em degraus"). A pirâmide avança para dentro
## da praça em três alturas: o chão, o patamar e o templo com a porta do chefe, que se vê
## do patamar. Dali para o templo, as escadas ficam nas pontas, e a subida vai em
## zigue-zague debaixo dos atiradores. Os dois terraços dos lados têm a
## altura do templo e nenhuma escada: o degrau duplo deles pede a mola forte.
##
## O Giorgino chega com a bomba, a chama forte e a mola (STARTING_TOOLS).
##
## - Praça: a oeste, casas em L e o estrado da chave A. No meio, a avenida de colunas
##   quebradas. A leste, o chão que desabou em volta da porta trancada. O beco entre o
##   terraço e o templo esconde o coração K.
## - Oficina: o bloco pesado tapa a única passagem para o pátio de baixo. Empurrar abre o
##   caminho e, no fim do trilho, a grade da chave H.
## - Forja: a mola forte dentro da fornalha, com os degraus duplos logo acima dela.
## - Pedreira: a placa no alto do estrado e a corrida até a grade verde, por cima ou por
##   baixo, em volta do buraco.
## - Atiradores: um anel quebrado em volta de um fosso, e a chave J no fundo dele.
## - Cofre: a chave grande do outro lado do vão. A volta desce ao pátio, sobe ao estrado da
##   placa, abre a parede rachada e corre até a grade verde.
## - Arena: quatro buracos nos cantos, três levas (WAVES) e a espada forte. É opcional.
## - Nave: a passarela quebrada sobre o poço, com um tatu vindo de frente. No fim dela, a leste, a
##   sala do gorila (enemies/gorilla.gd), com um pilar em cada canto.

# gdlint: disable=max-line-length
const MAP := [
	"                                                                                                                          ",
	"                                                                                                                          ",
	"                                                                                                                          ",
	"                                                          ######################                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                                          #ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"                                      #####################^^^^^^^^^^^^^^^^^^^^#                                          ",
	"                                      #,,,,,^^^^^^^^^^^^^^^^^^^^^^^^^Ⓖ^^^^^^^^^#                                          ",
	"  ######################              #,,,,,^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^#                                          ",
	"  ###^^^^^^^^^^^^^^^^###              #,,,,,^#y^^^#^,,,,,##^^^^^^^^^^^^^^^^^^^^#                                          ",
	"  ##^^_^^^^^^^^^^^^_^^##              #,,,,,,,^^^^,,,,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  #^^^^^^^######^^^^^^c#              #^^^,,,,,^^^,,,,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  #^^^,,^^^^^^^#^^,,^^^#              #^s^,,,,,^x^,,,,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  #^^^,,^^^^M^^^^^,,^^^#              #^^^,,,,,^^^,,,,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  #^^^^^^^^^^^^^^^^^^^^#              #,,,,,,,,^^^^^^,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  #^^^,,^^^^^^^^^^,,^^^#              #,,,,,,,,^^^^^^,,,,##ΠΠΠΠΠ^^^^^^^^^^ΠΠΠΠΠ#                                          ",
	"  ##^^_^^^^^^^^^^^^_^^##              #,,,,,,,,,,,^^^,,,,##^^^^^^^^^^^^^^^^^^^^#                                          ",
	"  ###^^^^^^^^^^^^^^^^###              #,,,,,,,,,,,^^^,,,,##^^^^^^^^^^^^^^^^^^^^#                                          ",
	"  ##########ee##########              #,,,,,^^^^^^^^^,,,,#######################                                          ",
	"  ##########^^##########              #,,,,,^^^^^^^^^,,,,#                                                                ",
	"############^^######                  #,,,,,^^^,,,,,,,^^^#                                                                ",
	"############55######                  #,,,,,^^^,,,,,,,^s^#                                                                ",
	"#^^^^^^,,^^^^^^^^^^#                  #,,,,,^^^^^^,,,,^^^#                                                                ",
	"#^^^^^,,,^^^^^^^^s^#                  #,,,,,^#^^^^#^,,,,,#                                                                ",
	"#^^^^^,,^^^^^^^^^^^#                  #,,,,,^^^^^^^^,,,,,#                  ####################                          ",
	"#^^^^^^^^^^^##^^^^^#                  #########^^#########                  #^^^^^^^,,,^^^^^^^c#                          ",
	"#pppp#^^^^^^##^^^^^############################^^############################^s^^^^^^,,^^^^^^s^#                          ",
	"#pppp#pppppp##^^m^^##^^^^^^^E^######^^^^^######^^######^^^^^^^#^^^^,,,,,^^^##^^^^^^^^^^^^^^^^^^#                          ",
	"#....#pppppp##^^^^^##^^^^^^^^^#::K:#^^^^^######vv######^^^,,,,#^C^^,,,,,,^^##^^^#pppppppp#^^^^^#                          ",
	"#...........##^^^^^##^^^^^#####::::#^^^^^^#^^#^^uc#^^#^^^^^,,,#^^^,,,,,,,^^##^^^#pppppppp#^^^^^#                          ",
	"#...........##^^^^^^^^^^^^^^^^#:x::#^^^^^^^^s^^^^^^^^s^^^^^^^^#^^^,,,,,,^^^^^^^^#........#^^^^^###########################",
	"#...#####...##^^^^^^^^^^^^^m^^#::::##≡≡≡≡################≡≡≡≡##^^^^,,,,^^^^^^^^^#........#^^^^^##^^^^,,,,,##^^^^##^^^^^^^#",
	"#...#.G.#...#########^^^^^^^^^#:::::::::::::::::::::::::::::::#^^m^^^^^^^y^##^^^#....###.#^^^^###^^^^,,,,,##^I^^##^^^#^;^#",
	"#...#...#..........##ppppppppp#:::::::z:::::::::::::::::::::::#^^^^^^^^^^^^##^^^#..m..J#.#^^^^4^^^^^^,,,,,##^^^;##^^^#^^^#",
	"#.......u..........##ppppppppp#::###::::::::::::::::::,,,,,:::#pppppppppppp##^^^#......#.#^^^^4^^^^^^,,,,,###aa###^^^#####",
	"#............###...##.........#::::#::::::::::::::::::,,,,,:::#pppppppppppp##,,,#.u......#^^^^###^^^^,,,,,^^^^^^^8^^^^^^^#",
	"#...m..............##...#.....#:::::::::::#::::::::::#,,,,,:::#............##,,,##########^^^^^##^^^^,,,,,^^s^^^^8^^^^^^^#",
	"###..################.......#.#ddddddddddd#≡≡≡≡≡≡≡≡≡≡######ddd#..#..#..###.##^^^^^^^^^^^^^^^^^^##^^^^#############^^^^^^^#",
	"###..################......................................................##^s^^^^^^^^^^^^^^^^##pppp#...m.......#ppppppp#",
	"###33################......................................................#################^^###pppp#......##...#ppppppp#",
	"#................#####....##########.....#......x.....#.....,,,,,,,,.......#################^^###........................#",
	"#....................1....#::::::::#......................,,,,,,,,,,,......##:::::::::#::::#^^###..........x.............#",
	"#.....####....#......1....#::A:::m:#.......................,,,,,,,,,,......##:::;:::::::m::#pp###......###......##.......#",
	"#.....#..........#####....#::::::::#.....#.............###......,,,,.......##:::::##:::::::#pp############################",
	"#..m..#............##.....######:::#.......................y....,,,,.......##:::::##:::::::#...#                          ",
	"#.................###..........#:::#......................................###dddd####dddddd#...#                          ",
	"#...........m......#######.....#ddd#.###..............#...........z.......2....................#                          ",
	"########0############....#......................................,,,,.#....2....................#                          ",
	"#..................##...m.................................,,,,,,,,,,.########......,,,,..x.....#                          ",
	"#..................##....................#............#...,,,,,,,,.........##......,,,,....#aa##                          ",
	"#..................##...................................................m..####99###########..;#                          ",
	"#.......=.......u..############################..############################.......##.....B...#                          ",
	"##bb######.........#                  #########..#########                  #.#...F.##.........#                          ",
	"#.....#..#.........#                  #^^^^^#............#                  #...z...##...#.....#                          ",
	"#..H..#L.7....##...#                  #^^D^^#......####..#                  #.#.....##.........#                          ",
	"#.....#..7....##...#                  #^^^^^#.........#..#                  ####################                          ",
	"#.....#..#.........#                  #ppppp#..#......#..#                                                                ",
	"####################                  #ppppp#......жжж...#                                                                ",
	"                                      #...........mжжж...#                                                                ",
	"                                      #..m......#........#                                                                ",
	"                                      #........@.........#                                                                ",
	"                                      ####################                                                                ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(58, 3, 22, 20),
	Rect2i(38, 10, 20, 20),
	Rect2i(2, 12, 22, 12),
	Rect2i(0, 24, 20, 18),
	Rect2i(76, 28, 20, 16),
	Rect2i(20, 30, 56, 26),
	Rect2i(96, 34, 26, 14),
	Rect2i(0, 42, 20, 20),
	Rect2i(76, 44, 20, 16),
	Rect2i(38, 56, 20, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"3": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.LOCKED,
	"7": ChapterMap.Block.CRACKED,
	"8": ChapterMap.Block.CRACKED,
	"9": ChapterMap.Block.CRACKED,
	"a": ChapterMap.Block.TIMED_GATE,
	"b": ChapterMap.Block.GATE,
	"d": ChapterMap.Block.LEDGE,
	"e": ChapterMap.Block.SHUTTER,
	"p": ChapterMap.Block.TALL_LEDGE,
	"v": ChapterMap.Block.BOSS_DOOR,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.KEY,
	"C": Item.Id.HEART,
	"D": Item.Id.HEART,
	"E": Item.Id.KEY,
	"F": Item.Id.KEY,
	"G": Item.Id.STRONG_SPRING,
	"H": Item.Id.KEY,
	"I": Item.Id.BOSS_KEY,
	"J": Item.Id.KEY,
	"K": Item.Id.HEART,
	"L": Item.Id.HEART,
	"M": Item.Id.STRONG_SWORD,
}

## Ferramentas com que o Giorgino chega.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.STRONG_FIRE,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "Ⓖ"
const GOAL_TOOLS := [Item.Id.STRONG_SPRING]

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"93831039d454c831c5b3c00bc41bce7d",
	"290efc558568d282216b13b3beba3f38",
]

## Levas da arena, pela primeira casa da sala: um inimigo por letra. As portas vermelhas
## fecham quando o Giorgino entra, e se abrem depois da última leva.
const WAVES := {
	Vector2i(2, 12): ["us", "muu", "usum"],
}
