class_name ChapterTwoData
## Dados do capítulo 2, a geleira. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("O lago congelado"). Um lago de gelo do tamanho de
## seis telas fica no meio da dungeon, e uma muralha de gelo grosso atravessa o lago e a
## galeria leste de ponta a ponta. A metade de cá se explora com a chama comum, que só a
## faz tremer. Do outro lado se veem a porta do chefe, um coração e as morsas.
##
## O Giorgino chega com a bomba, a chama e a mola (STARTING_TOOLS). A volta é pelo oeste:
## a galeria sobe para a forja, atrás da muralha, e a chama forte está lá. A saída da
## forja é o primeiro gelo grosso que ela derrete, e dá na margem de cima do lago, de onde
## a muralha se abre pelo lado de lá.
##
## - Lago: as três tochas em volta de um ponto só, na frente do cofre da chave B. As duas
##   portas trancadas ficam uma em cada margem, para o jogador escolher.
## - Gruta da geada: a grade verde de tempo na versão que ensina, com um lago no caminho.
## - Gruta do vento: a mesma grade no fim de uma volta longa. Os três ventiladores levam o
##   Giorgino a tempo. A placa de dentro abre a grade para sair.
## - Galeria oeste: o bloco pesado abre a grade do coração J, e a chave G espera no gelo
##   grosso, à vista de quem passa cedo.
## - Galeria leste: as tochas de novo, agora longe umas das outras. As três ilhotas de neve
##   no meio do gelo são os lugares de onde se acerta cada uma.
## - Toca das morsas: a chave grande, no lado de lá da muralha.

const MAP := [
	"                                    ####################                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^%^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                    #########^^#########                                  ",
	"                            #################^^#########################################  ",
	"                            #^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^##::::::##::::::::::::::#  ",
	"########################    #^^^^w^^^^^^^^^^^^^^^^^^^^^^^^w^^^^##::I:::##:::w::::::w:::#  ",
	"#:::::#^^^^^^^^^^#:::::#    #^^^^^^^^^^##^^^^^^^^^^##^^^^^^^^^^##::::::77::::::::::::::#  ",
	"#:::::#^^^^D^^^^^#:::::#    #dddddddddd##############dddddddddd##::::::77:::##::::##:::#  ",
	"#::w::#^^^^^^^^^^#::w::#    #::::::::::##::::::::::##::::::::::##::::::##::::::::::::::#  ",
	"#:::::#dddddddddd#:::::#    #::::::::::88::::::::::99::::::::::#########:::::::::::::::#  ",
	"#::::::::::::::::::::::#    #:::i::::::88:::m::::::99:::::::i::##::::::::::##::::##::::#  ",
	"#::::::::::::::::::::::#    #::::::::::##::::::::::##::::::::::##::::i:::::::::::::::u:#  ",
	"#:::##::::::::::::##:::#    #::::##::::##::::::::::##::::##::::##::::::::::::::::::::::#  ",
	"#::::::::::i:::::::::::#    #::::::::::##::::::::::##::::::::::##::::::::::##::::##::::#  ",
	"#:::##::::::::::::##:::#    #################::###############################::########  ",
	"#:::::::::::::::#############################::###############################::##########",
	"#:::::::::::::::##66:::::::::::::::::::######aa######::::::::::::::::::::::###44###:::::##",
	"#:::::::::::::::##66::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::#::F:::#",
	"######::#################::::::::::::::::::::::::::::::::::::::::::##:::::::::::::b::::::#",
	"  ####::#################:::::w::::::::::::::::::::::::::::::w:::::##::::w::::::::b::::::#",
	"  ####33#################dddddddddd######################dddddddddd##ddddd################",
	"  #::::::::::#:::::::::##..............H...........................##....................#",
	"  #::::::::::#:::::::::##..........................................##..........u.........#",
	"  #::::w:::::#::::J::::#######gggggg#####hhhhhhhhhh#####jjjjjj#########pppp########qqqq###",
	"  #::::::::::#:::::::::#######gggggg#####hhhhhhhhhh#####jjjjjj#########pppp########qqqq###",
	"  #:::##:::::####kk######..........................................##....................#",
	"  #::::::::::::::::::::##......~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~......##.....~~~~~~~~~~.....#",
	"  #:::::::::::0:::::=::##....~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~....##/...~~..~~~~~~~~....#",
	"  #::::::::::::::::::::##...~~~~~~~~~~~~~##########~~~~~~~~~~~~~...##....~~~~~~~~~~~~..w.#",
	"  #dddddddd##############...~~~~##~~w~~~~#........#~~~~~~~##~~~~...##....~~~~##~~~~~~....#",
	"  #...............~~~..##...~~~~##~~~~~~~#...B....#~~~~~~~##~~~~...##....~~~~##~~~~~~....#",
	"  #..~~~~~~~~~~~~~~~~..##...~~~~~~~~~~~~~#........#~~~~~~~~~~~~~...##....~~..~~~~..~~.../#",
	"  #..~~~~~~~~~~~~~~~~..###..~~~~~~~~~~~~~####tt####~~~~~~~~i~~~~..####...~~~~~~~~~~~~...##",
	"  #..~~~~~##~~i~~~##~....1..~~~~~~~~~~~............~~~~~~~~~~~~~..2.....~~~~~~~~~~~~~...##",
	"  #..~~~~~##~~~~~~##~....1..~~~~~~~~~~./............/.~~~~~~~~~~..2.....~~~~~~~~##tt######",
	"  #..~~~~~~~~~~~~~~~~..###..~~~~~~~~~~~............~~~~~~~~~~~~~..####...~~~~~..##.......#",
	"  #...~~~~~~~~~~~~~~...##...~~~~##~~~~~~~~~~~..~~~~~~~~~~~##~~~~...##...........##....E..#",
	"  ##########ee###########...~~~~##~~i~~~~~~~~..~~~~~~~~~~~##~~~~...##..i..../...##.......#",
	"  ##########ee###########....~~~~~~~~~~~~~~~~..~~~~~~~~~~~~~~~~....#######################",
	"  #....................##......~~~~~~~~~~~~~~/.~~~~~~~~~~~~~~......#                      ",
	"  #........G....m......##..........................................#                      ",
	"  #....................##....m...............................u.....#                      ",
	"  ###########################################..#####################                      ",
	"              ###############################..#################################          ",
	"              #.......f...........⇐##.............#....##................##....#          ",
	"              #.K.....f...~~~~.....##..##.........#.C..##................##..A.#          ",
	"              #.......#...~~~~.....##.............#....##...~~~~~~~~~~~~.f.....#          ",
	"              #.....;.##########...##......m......##55###...~~~~~~~~~~~~.f....;#          ",
	"              #.......##########...##..##.........##55###...~~~##~~~~~~~.#######          ",
	"              ######.......................................;~~~##~~~~~~~.......#          ",
	"              #.............................................~~~~~~~##~~~.......#          ",
	"              #..##.......~~~~~....##........@.........##...~~~~~~~##~~~....i..#          ",
	"              #.......⇒;..~~~~~....######################...~~~~~~~~~~~~.......#          ",
	"              #....i......~~~~~...⇑#                    #......................#          ",
	"              ######################                    ########################          ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(36, 0, 20, 10),
	Rect2i(28, 10, 36, 12),
	Rect2i(64, 10, 24, 12),
	Rect2i(0, 12, 24, 14),
	Rect2i(24, 22, 44, 28),
	Rect2i(68, 22, 22, 24),
	Rect2i(2, 26, 22, 24),
	Rect2i(14, 50, 22, 12),
	Rect2i(36, 50, 20, 10),
	Rect2i(56, 50, 24, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"3": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.THICK_ICE,
	"6": ChapterMap.Block.THICK_ICE,
	"7": ChapterMap.Block.THICK_ICE,
	"8": ChapterMap.Block.THICK_ICE,
	"9": ChapterMap.Block.THICK_ICE,
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.CRACKED,
	"d": ChapterMap.Block.LEDGE,
	"e": ChapterMap.Block.THICK_ICE,
	"f": ChapterMap.Block.TIMED_GATE,
	"g": ChapterMap.Block.THICK_ICE,
	"h": ChapterMap.Block.THICK_ICE,
	"j": ChapterMap.Block.THICK_ICE,
	"k": ChapterMap.Block.GATE,
	"p": ChapterMap.Block.THICK_ICE,
	"q": ChapterMap.Block.THICK_ICE,
	"t": ChapterMap.Block.TORCH_DOOR,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.KEY,
	"C": Item.Id.HEART,
	"D": Item.Id.STRONG_FIRE,
	"E": Item.Id.KEY,
	"F": Item.Id.HEART,
	"G": Item.Id.KEY,
	"H": Item.Id.HEART,
	"I": Item.Id.BOSS_KEY,
	"J": Item.Id.HEART,
	"K": Item.Id.KEY,
}

## Ferramentas com que o Giorgino chega.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "%"
const GOAL_TOOLS := [Item.Id.STRONG_FIRE, Item.Id.SPRING]
