class_name ChapterTwoData
## Dados do capítulo 2, a geleira. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## "O lago congelado", redesenhado em 2026-12-24. Uma muralha de gelo grosso corta o lago
## em dois e segue pela galeria leste. A chama comum só a faz tremer. Do lado de cá ficam
## as duas grutas, as duas galerias e o cofre do lago. Do lado de lá, a porta do chefe, a
## toca das morsas e um coração numa ilha.
##
## O Giorgino chega com a bomba, a chama e a mola (STARTING_TOOLS). A volta é pelo oeste:
## a galeria sobe para a forja, atrás da muralha, e a chama forte está lá. A saída da
## forja é o primeiro gelo grosso que ela derrete, e dá no alto do lago, de onde a muralha
## se abre. Derretida no meio, sobra uma linha reta da entrada até a porta do chefe.
##
## - Entrada: o primeiro gelo, pequeno e sem perigo, e o coração C atrás do gelo grosso.
## - Gruta da geada: a grade verde de tempo na versão que ensina, com um lago no caminho.
## - Gruta do vento: a mesma grade no fim de uma volta longa. Os três ventiladores levam o
##   Giorgino a tempo. A chave K só se alcança pela grade, e a placa de dentro a abre para
##   sair (Marcelo achou um vão por baixo em 2026-12-26).
## - Lago: a ponta do píer alcança uma tocha, e a ilhota do outro lado do gelo alcança as
##   outras duas. É um escorregão entre elas, em frente ao cofre da chave B.
## - Galeria leste: as duas grutas juntas, numa volta em torno do bloco. A placa e a grade ficam em
##   cantos opostos: por cima e por baixo a distância é a mesma, e só por cima o vento leva. Quem
##   não chega a tempo volta livre pelos dois lados (Marcelo, 2027-01-02). O coração F fica atrás
##   da rachada.
## - Galeria oeste: o bloco pesado abre a grade da escadaria que sobe para a forja. A chave
##   G espera na casa de gelo grosso do meio do lago pequeno, à vista de quem passa cedo.
## - Forja: a chama forte num altar. As três tochas se acendem numa corrida só, em volta
##   dele, e o caminho já deixa o Giorgino virado para cada uma.
## - Toca das morsas: três tocas na parede do norte, e a do meio guarda a chave grande. A
##   porta trancada chega por cima, e a muralha derretida chega por baixo.
## - Antessala: dois caminhos até o chefe. O da esquerda pede a chama forte e tem duas
##   morsas. O da direita é um degrau à beira do gelo, embaixo de dois atiradores.

const MAP := [
	"                                  ####################                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^%^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #^^^^^^^^^^^^^^^^^^#                                  ",
	"                                  #########^^#########                                  ",
	"                              #############^^#############                              ",
	"                              #^^^^^^^^^^^^^^^^^^^^^^^^^^#                              ",
	"######################        #^^^^^^^##^^m^^^##^^s^^^s^^#                              ",
	"#::::##^^^^^^^^##::::#        #^^^^^^^^^^^^^^^^^^^^^^^^^c#                              ",
	"#::::#^##^^^^##^#::::#        ###≡≡###########dddddddddd##                              ",
	"#:::/#^^^^D^^^^^#/:::#        #:::::::##::::::~~~~~~~~~~:#                              ",
	"#::::#^^^^^^^^^^#::::#        #:::::::88:::::~~~~~y~~~~~:#                              ",
	"#::::####tttt####::::#        #:w:::::88:::::~~~~~~i~~~~:#                              ",
	"#:w::####≡≡≡≡####::w:#        #:::::::##::::::~~~~~~~~~::#                              ",
	"#::::::::::::::::::::#        #::##:::##:::::::~~~~~~::::#                              ",
	"#:::::::::u::::::::::#        #:::::w:##:::::::::::::::::#                              ",
	"#:::::::::/::::::::::#        #############::#############                              ",
	"#::::::::::::::############################::###########################################",
	"#::::##::::::::::66::::::::::::::::::######aa######:::::::::::::::::4:::##...##...##...#",
	"#::::::::::::::::66:::::::::::::::::::::::::::::::::::::::::::::::::4::::#.w.##.I.##.w.#",
	"##########::###########::::##:::s:::::::##::::##:::::::s:::##::::####::::#...##...##...#",
	"##########::###########::::::::::::::::::::::::::::::::::::::::::##::::::#...##777##...#",
	"#::::#####33####::::###dddddddddddd########≡≡########dddddddddddd##::::::##..##777##..##",
	"#::::::::::::::#:::::##.....~~~~~~~~~~~~~~....~~~~~~~~~~~~~~.....##ddddd##.....w......##",
	"#::u::##:::::::n::J::##...~~~~~~~~~~~~~~~~~..~~~~~~~~~~~~~~~~~...##.....~~~~~~~~~~~~.mc#",
	"#::::::::::::::n:::::##..~~~~..~~~~~~~~~~~~..~~~~~~~y~~~~~~~~~~..##....~~~~~.y..~~~~~..#",
	"#::::::::::::::#:::::##..~~~....~~w~~~~~~~~~~~~~~~~....~~w~~~~~..##....~~~~~....~~~~~..#",
	"##########≡≡###########...~~~~..~~~~~~~~~~~~~~~~~~..H...~~~~~~...##.....~~~~~~~~~~~~...#",
	"#.......##..##.......##....~~~~~~~~~~~~~~~..~~~~~~......~~~~~....#####..............####",
	"#.......##kk##.......##..........................................#####..............####",
	"#....................###gggggggggg##hhhhhhhhhhhhhhhh##jjjjjjjjjj######pppppppppppppp####",
	"#....0.......=.......###gggggggggg##hhhhhhhhhhhhhhhh##jjjjjjjjjj######pppppppppppppp####",
	"#...~~~~~......~~~...##....~~~~~~........~~~.......~~~~~~~~......##..;....m.....m......#",
	"#..~~~~~~~~~~~~~~~~..##..~~~~~~~~~~~..~~~~~~~~~..~~~~~~~~~~~~~...##.⇒.......⇒~~~~~~..⇓.#",
	"#..~~~~######~~~~~~..##.~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~..##....############~...#",
	"#..~i~~#.G..#~~~~~~..##.~~~~~...##~~~~~##.y~########~~~~~.##.~~~.##....############~..u#",
	"#..~~~~#....#~~~~~~..##.~~~~..u...~~~~....~~#......#~~~~~....~~~.##....############~...#",
	"#..~~~~##ee##~~w~~~.####~~~~......~~~~~..~~~#..B...#~~~~~~..~~~.####...############~...#",
	"#..~~~~##ee##~~~~~.....1..~~~....~~~~~~~~~~~#......#~~~i~~~~~~..2....⇑..~~~~~~~~~~~....#",
	"#...~~~......~~~~......1...~~~~~~~~~~~~~~~~~###tt###~~~~~~~~~~..2.......~i~~~~~~~~~....#",
	"#....~~~....~~~~....####...~~~~~~~~~~~~~~~~~~......~~~~~~~~~~~..#########bb#########ff##",
	"#....................##...~~~~~~~~~~~..~~~~~~~....~~.~~~~~......c########..##..........#",
	"#######################..~~~~~~~~~~~~./~~~~...~~~~~...~~~~./.....##.....F..##.E.......;#",
	"                      #.~~~~~##~~~~~~..~~~~...~~~~~...~~~~.......##........##..........#",
	"                      #.~~~~~~~~~~i~~~~~~~.....~~~~~~~~~~~~~~~...#######################",
	"                      #..~~~~~~~~~~~~~~~~~.....~~~i~~~~~~~~~~....#                      ",
	"                      #..m.~~~~~~~~~~~~~........~~~./..~~~...m...#                      ",
	"                      #......~~~~~~..............................#                      ",
	"                      #####################..#####################                      ",
	"            ###############################..#################################          ",
	"            #....f.....⇐........⇐##............##....##................##....#          ",
	"            #.K..f......~~~......##...m........##.C..##........m.......##..A.#          ",
	"            #....#......~~~......##...~~~~..~~.##....##....~~~~~~~~~~~.f.....#          ",
	"            #..;.##############..##..~~~~~~~~~~##5555##...~~~~~~~~~~~~.f....;#          ",
	"            ###################..##..~~##~~~~~~##5555##...~~~~~~~~~~~~.#######          ",
	"            #.........................~~~~~##~~~.........;~~~~##~~~~~........#          ",
	"            #..........................~~~~~~~~...........~~~~~~~~~~~~.......#          ",
	"            #;.⇒......⇒..~~~.....##........@.........##...~~~~~~~##~~~~...i..#          ",
	"            #............~~~~....######################....~~~~~~~~~~~.......#          ",
	"            #......i.....~~~~...⇑#                    #......................#          ",
	"            ######################                    ########################          ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(34, 0, 20, 10),
	Rect2i(30, 10, 28, 12),
	Rect2i(0, 12, 22, 14),
	Rect2i(22, 22, 44, 32),
	Rect2i(66, 22, 22, 12),
	Rect2i(0, 26, 22, 22),
	Rect2i(66, 34, 22, 16),
	Rect2i(12, 54, 22, 12),
	Rect2i(34, 54, 20, 10),
	Rect2i(54, 54, 24, 12),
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
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.CRACKED,
	"d": ChapterMap.Block.LEDGE,
	"e": ChapterMap.Block.THICK_ICE,
	"f": ChapterMap.Block.TIMED_GATE,
	"g": ChapterMap.Block.THICK_ICE,
	"h": ChapterMap.Block.THICK_ICE,
	"j": ChapterMap.Block.THICK_ICE,
	"k": ChapterMap.Block.GATE,
	"n": ChapterMap.Block.CRACKED,
	"p": ChapterMap.Block.THICK_ICE,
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

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"383ce94b64f11fdc294fce967bcfbc93",
	"0bb6614cd8bb84a71e1831135dd08b0c",
	"adcb10d2a2abaa1426038ccefecf43a9",
]

## Segundos que cada pira da forja fica acesa, pela primeira casa da sala: a volta pelas três é a
## mais longa do jogo, e com os 4 s de sempre não sobrava tempo para errar (2026-12-27).
const TORCH_TIMES := {Vector2i(0, 12): 5.0}

## Segundos da grade verde nas duas corridas que só o vento deixa ganhar, pela primeira casa
## da sala (tools/plate_test.gd).
const PLATE_TIMES := {
	Vector2i(66, 34): 2.7,
	Vector2i(12, 54): 4.4,
}
