class_name KennelData
## Dados da dungeon 4, o canil abandonado, a dungeon do osso bumerangue. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("A rua das cercas"). Uma rua de quase cinco telas vai
## da entrada ao cão de guarda, cortada de lado a lado por três cercas: azul, laranja e
## azul. O golpe em qualquer cristal troca as cercas da dungeon inteira (ONE_CRYSTAL), e
## por isso nunca há duas seguidas abertas: quem passa por uma precisa de um cristal do
## outro lado. O da entrada a espada alcança. Os outros ficam em casinhas com uma tocha na
## porta, que apara a bola de fogo, e só o osso voa por cima dela.
##
## O Giorgino chega com a bomba, a chama forte e a mola forte (STARTING_TOOLS).
##
## - Pátio: a chave A em cima do degrau duplo, atrás do gelo grosso. A porta é laranja.
## - Depósito e canis: três casinhas fechadas por gelo, a do meio com a chave D.
## - Casa do osso: o osso, e o primeiro olho de pedra, que abre o atalho para o pátio.
## - Poço: a placa numa ilha, que o osso liga de longe, e o bloco que abre a volta para os
##   canis. É a saída de quem ficou preso na rua sem o osso.
## - Tochas: a chama acende a do canto, e o osso em brasa leva o fogo às do fundo dos dois
##   corredores. A chave F.
## - Arena: duas levas (WAVES) guardam a bomba forte. O cristal de dentro é a saída de quem
##   for trancado lá.
## - Torre: a prova de tudo. O olho do alto da rua, e depois três cercas em que o cristal
##   de uma abre a outra, até a chave grande.

const MAP := [
	"                            ####################                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #:::::::::Ç::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"#############################::::::::::::::::::#############################",
	"#........#.......#/#.......##########::##########::::::::#::#!#:::#:::::####",
	"#........#.......#,#.......##########::##########::##::###::#,#:::n:::::/,!#",
	"#...F....#...#####,#.......##########jj##########::::::::#::#/#:::n:::::####",
	"#........#...#/,,,/........##,,,,::::::::::::::##:::x::::#::::::::####77####",
	"#........#...#####.........##◎,,,::::::::::::::##::##::###::::::::#::::::::#",
	"####kk####.................##,,,,::::::::::::#####:::::::#llllllll#::::::::#",
	"#....................m.....##:::::::::::::::::h::::::::::#::::::::#:::u::::#",
	"#..##......##.....###########:::::::::::::::::h::::::::::#::::::::#::::::::#",
	"#.................5........##:::::::::::::::::####:::::::#::y:::::#llllllll#",
	"#...y.............5...H....##:::!::::::::::##::##::##::::8::::::::#::::::::#",
	"#..##......##.....##.......##::::::::::::::::::##::::x:::8::::::::#::I:::!:#",
	"#.................##.......##444444≡≡≡≡≡≡444444##::::::::#::::::::#::::::::#",
	"#########..##################..................#############################",
	"    #####..##################llllllllllllllllll#############################",
	"    #........#.............##..................############..E...###########",
	"    #.......;#.............##..................############......###########",
	"    ####gg####...=.....0...###....####.........##....######qqqqqq######....#",
	"    #.............................#!,/.........##..!.......................#",
	"    #.............................####.........##...._....##....##...._....#",
	"    #....,,,,,,,,,.........###................####........##....##.........#",
	"    #....,,,,,,,,,.........##.................l..q.........................#",
	"    #....,,,,;,,,,.....u...##...m.............l..q............_............#",
	"    #....,,,,,,,,,.........##............u....####...._.............._.....#",
	"    ##################vv#####..................##..........................#",
	"    ##################..#####nnnnnnnnnnnnnnnnnn#############################",
	"######################..#####..................#####################        ",
	"#..........................##...###............##.....#::::::#.....#        ",
	"#..######..######..######..##...#!#...........####....#::B:::#.....#        ",
	"#..#....#..#....#..#....#..##...#,#...........3.......#::::::#.,,,,#        ",
	"#..#.u..#..#..D.#..#..m.#..##...#/#...........3.......#444444#.,,,◎#        ",
	"#..#....#..#....#..#....#..##.................####.............,,,,#        ",
	"#..##22##..##aa##..##bb##..##...........x......##..................#        ",
	"#.........................####.................##..##..........##..#        ",
	"#............................l.................##........y.........#        ",
	"#............................l.................##..................#        ",
	"#.........x...............####.................####hh###############        ",
	"###########..################llllllllllllllllll####..###############        ",
	"      #####..################..................####..###################    ",
	"      #####11####..........##............m.....##....#..#..#..#..#^^^^^#    ",
	"      #.........#....C.....##..##..........##..##....#y.#..#m.#..#^^A^^#    ",
	"      #.cc......#..........##.....!............##................#^^^^^#    ",
	"      #.cc......#####99#######................####...............#ddddd#    ",
	"      #.......................................n..................#ddddd#    ",
	"      #.......................................n..................#.....#    ",
	"      #.........##.........###................####..##....##....##.....#    ",
	"      #..c......##....cc...##..##..........##..##................##66###    ",
	"      #.ccc.....m.....cc...##..................##..!.......x.....##66###    ",
	"      #....................##..................##......................#    ",
	"      ###############################..#################################    ",
	"                            #########..#########                            ",
	"                            #..................#                            ",
	"                            #..................#                            ",
	"                            #..##..........##..#                            ",
	"                            #..................#                            ",
	"                            #..................#                            ",
	"                            #..##..........##..#                            ",
	"                            #.........@........#                            ",
	"                            #..................#                            ",
	"                            ####################                            ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(28, 0, 20, 10),
	Rect2i(0, 8, 28, 14),
	Rect2i(48, 8, 28, 14),
	Rect2i(28, 10, 20, 48),
	Rect2i(4, 22, 24, 12),
	Rect2i(48, 22, 28, 12),
	Rect2i(0, 34, 28, 12),
	Rect2i(48, 34, 20, 12),
	Rect2i(6, 46, 22, 12),
	Rect2i(48, 46, 24, 12),
	Rect2i(28, 58, 20, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.ICE,
	"3": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LEDGE,
	"5": ChapterMap.Block.BOARDED,
	"6": ChapterMap.Block.THICK_ICE,
	"7": ChapterMap.Block.BOARDED,
	"8": ChapterMap.Block.LOCKED,
	"9": ChapterMap.Block.LOCKED,
	"a": ChapterMap.Block.ICE,
	"b": ChapterMap.Block.ICE,
	"d": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.TIMED_GATE,
	"h": ChapterMap.Block.EYE_DOOR,
	"j": ChapterMap.Block.BOSS_DOOR,
	"k": ChapterMap.Block.TORCH_DOOR,
	"l": ChapterMap.Block.BARRIER,
	"n": ChapterMap.Block.BARRIER_ALT,
	"q": ChapterMap.Block.SHUTTER,
	"v": ChapterMap.Block.GATE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.BOOMERANG,
	"C": Item.Id.HEART,
	"D": Item.Id.KEY,
	"E": Item.Id.STRONG_BOMB,
	"F": Item.Id.KEY,
	"H": Item.Id.HEART,
	"I": Item.Id.BOSS_KEY,
}

## Ferramentas com que o Giorgino chega.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.STRONG_FIRE,
	Item.Id.STRONG_SPRING,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "Ç"
const GOAL_TOOLS := [Item.Id.BOOMERANG]

## O golpe num cristal troca as cercas azuis e laranja da dungeon inteira.
const ONE_CRYSTAL := true

## Ferramentas que uma vaga exige além da regra do tipo dela. As tochas do fundo dos
## corredores só acendem com o osso em brasa.
const SLOT_TOOLS := {
	"k": [Item.Id.BOOMERANG],
}

## Levas da arena, pela primeira casa da sala: um inimigo por letra.
const WAVES := {
	Vector2i(48, 22): ["uu", "mumu"],
}
