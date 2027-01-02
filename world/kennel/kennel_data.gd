class_name KennelData
## Dados da dungeon 4, o canil abandonado, a dungeon do frisbee. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero duas vezes em 2026-12-24. Na segunda ("A rua das jaulas"), a rua ficou
## estreita, em três salas, com baias dos dois lados. O golpe em qualquer guizo troca as
## cercas azuis e laranja da dungeon inteira (ONE_CRYSTAL): ele abre o caminho e solta quem
## estava preso atrás da mesma cor, à vista. Toda baia em que o Giorgino entra tem uma saída
## em cada estado: um degrau, gelo ou parede rachada, ou um guizo.
##
## O Giorgino chega com a bomba, a chama forte e a mola forte (STARTING_TOOLS).
##
## - Entrada: a troca sem inimigo. A porteira do norte é azul, a do oeste é laranja, e uma
##   baia tem as duas portas.
## - Rua de baixo: o golpe que abre o portão solta as duas jaulas e tranca o tatu. O gelo e
##   a parede rachada soltam uma jaula de cada vez.
## - Rua do meio: a jaula é a passagem. O mesmo guizo tem uma janela para a rua, que a
##   abre, e uma de dentro dela, que abre a saída. Nas janelas, um buraco com gradil, que só o
##   frisbee passa.
## - Rua de cima: uma matilha solta e outra presa. O golpe escolhe, e quem desce o degrau
##   de uma baia ganha tempo, porque a matilha vem pela escadaria. O guizo fica na parede, ao
##   lado da cerca da arena, e se bate dos dois lados dela.
## - Depósito: dois corredores entre as prateleiras, um com a planta de espinhos e outro
##   que dá no tatu. O coração C.
## - Canis: a casa do gelo, com o guizo na parede que a separa da casa de grades, a casa
##   de grades, com a chave D, e a casa alta.
## - Pátio: a volta com os tatus até o gelo grosso, e a chave A no alto, à vista.
## - Casa do frisbee: o frisbee num palco, de frente para o guizo roxo, numa ilha no meio do
##   buraco. Só o frisbee o alcança, e ele abre o atalho para o pátio.
## - Poço: o guizo roxo num nicho, do outro lado do buraco, como na casa do frisbee. Só se entra
##   pela rua de cima, aonde ninguém chega sem o frisbee.
## - Tochas: duas piras, uma atrás de uma cerca azul e outra de uma laranja, e o guizo que as
##   troca entre as duas, com o gradil na frente. Chama, frisbee e chama, sem pressa: aqui a
##   pira acesa não se apaga (LASTING_TORCHES). A chave F. O desenho é de Marcelo
##   (2026-12-26). Antes o frisbee levava o fogo de uma pira a outra, e nada no jogo ensinava
##   isso.
## - Arena: duas levas (WAVES) saem das quatro casinhas dos cantos e guardam a bomba forte,
##   que abre as tábuas do coração H, na rua do meio.
## - Torre: a prova de tudo, em espiral. A chave grande se vê da porta, pela grade verde, e
##   a volta passa pela chave, pelo guizo das duas janelas e pela bomba forte. Da câmara da
##   chave grande o mesmo guizo se bate com a espada. A placa do fim abre a grade de volta ao
##   salão.

const MAP := [
	"                            ####################                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#                            ",
	"                            #::::::::::::::::::#############################",
	"                            #:::::::::Ç::::::::##::::::#::::::#:::,,,,,::::#",
	"                            #::::::::::::::::::##::::::8::::::l:::::::::y::#",
	"#############################::::::::::::::::::##::::::8::::::l::::::::::::#",
	"#........#####!##############::::::::::::::::::##::##::###########:####::::#",
	"#........##/##,##/###########::::::::::::::::::##::##::#::::::::##‡####::::#",
	"#...F....##l##‡##n###################::##########::##::#:::I::::::!####::::#",
	"#........#.........##################::##########::##::#::::::::##‡####::::#",
	"####kk####.........##################jj##########::::::####ll#####:####nnnn#",
	"#..........................##◎,,,,::::::::::sc###::::x:#::::::::#c::::::m::#",
	"#.............,,,,,,...######,,,,,::::::::::::h::::::::g::::u:::7::::::::::#",
	"#...........y.,,,,,,.......##,,,,,::::::::::::h::::::::g:::;::::7::::u:::::#",
	"######........,,,,,,.....s.#######::::::::#######::::::#::::::::#::::::::::#",
	"######........,,,,,,...######::m:l::::::::n:m::#############################",
	"#...m..................######:m::l::::::::n::x:#                            ",
	"#......................######4444444≡≡≡≡4444444#############################",
	"########..###################..................#####....###..E...###....####",
	"    ####..###################................#######._..###......###.._.####",
	"    #........#####.........###....########...!.##.......###qqqqqq###.......#",
	"    #........#####...........................l...q.........................#",
	"    ####hh#####◎##...........................l...q......##........##.......#",
	"    #.....,,,,,,,,,........###................####......##........##.......#",
	"    #.....,,,,,,,,,...##############....#########c.........................#",
	"    #..y..,,,,,,,,,...##############....#########..........................#",
	"    #.....,,,,,,,,,.y......#########nnnn############....############....####",
	"    #......................#######........##########._..############.._.####",
	"    #......................###!,‡.........#....#############################",
	"    ##########################,###..m..m..#..H.#####################        ",
	"    ##########################‡###....m...#....##.....#:::::,,,,,,##        ",
	"        ######################.###llllllll##55###.....#::B::,,,◎,,##        ",
	"        #....##:::::::##..c##..................##.....#:::::,,,,,,##        ",
	"        #....##::::s::##...##.........y........##.....#44444########        ",
	"        #....##:::::::##...###......,,,,......####...........#.....#        ",
	"        #....##4444444##.....l......,,,,......3..............#.....#        ",
	"        #....................l................3..............#.m...#        ",
	"        #..................#######........########...........#.....#        ",
	"        #..................##..................##.....z............#        ",
	"        #..#############...##..................####hh###############        ",
	"        #..#.....#.....#...#########....###########..###############        ",
	"        #..#.....!...D.#...#########....###########..###################    ",
	"        #..#..i..#.m...#...#########nnnn#########...........x..........#    ",
	"        #..#.....#...m.#...##.....n......n.....##......................#    ",
	"        #..##22###lllll#...##..m..n......n..m..##...################...#    ",
	"        #..................##.m...n......n.....##...#^^^A^^^#..s..##...#    ",
	"        #..........x.......##.....n......n.....##...#^^^^^^^#.....##...#    ",
	"        #..................###aa###..!...###bb###...#ddddddd#.....##...#    ",
	"        ####..###############.....l............##...#ddddddd#.....##...#    ",
	"        ####..###############..x..l.......#######...#.............66...#    ",
	"        ####11####.........##.....l.................#.............66...#    ",
	"        #........#....C....##.....l.................################...#    ",
	"        #..m.....#.........########.......#######......................#    ",
	"        #........####99############.......#######...........x..........#    ",
	"        #..................#########....################################    ",
	"        #..................#########....########                            ",
	"        #....#####....##############llll########                            ",
	"        #....#####.z..#######....#........#....#                            ",
	"        #....#####....#######....#........l....#                            ",
	"        #..................###...#...!....l....#                            ",
	"        #..x.................n............#....#                            ",
	"        #....................n............n....#                            ",
	"        ######################...#....@...n....#                            ",
	"                            #....#........#....#                            ",
	"                            ####################                            ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(28, 0, 20, 10),
	Rect2i(48, 3, 28, 14),
	Rect2i(0, 6, 28, 14),
	Rect2i(28, 10, 20, 16),
	Rect2i(48, 18, 28, 12),
	Rect2i(4, 20, 24, 12),
	Rect2i(28, 26, 20, 16),
	Rect2i(48, 30, 20, 12),
	Rect2i(8, 32, 20, 18),
	Rect2i(28, 42, 20, 14),
	Rect2i(48, 42, 24, 14),
	Rect2i(8, 50, 20, 14),
	Rect2i(28, 56, 20, 10),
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
	"b": ChapterMap.Block.CRACKED,
	"d": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.TIMED_GATE,
	"h": ChapterMap.Block.EYE_DOOR,
	"j": ChapterMap.Block.BOSS_DOOR,
	"k": ChapterMap.Block.TORCH_DOOR,
	"l": ChapterMap.Block.BARRIER,
	"n": ChapterMap.Block.BARRIER_ALT,
	"q": ChapterMap.Block.SHUTTER,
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

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"7576c696ebee82346b5b6fb70a4b786d",
]

## O golpe num guizo troca as cercas azuis e laranja da dungeon inteira.
const ONE_CRYSTAL := true

## A pira acesa não se apaga. A sala das tochas pede a ordem certa, e não pressa.
const LASTING_TORCHES := true

## A porta das tochas pede o frisbee, além da chama: só ele alcança o guizo que troca as cercas
## das duas piras.
const SLOT_TOOLS := {
	"k": [Item.Id.BOOMERANG],
}

## Levas da arena, pela primeira casa da sala: um inimigo por letra.
const WAVES := {
	Vector2i(48, 18): ["uu", "mumu"],
}
