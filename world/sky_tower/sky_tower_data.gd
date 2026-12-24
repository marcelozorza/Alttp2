class_name SkyTowerData
## Dados da dungeon 6, a torre suspensa, a dungeon das orelhas de voo. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("Quatro andares"). Os quatro andares têm o mesmo tamanho
## e ficam um em cima do outro: a escada sai no mesmo lugar do andar seguinte, e o buraco
## de borda larga (▽) derruba no ponto de baixo, sem ferir (DROPS). O que não se alcança
## andando se alcança caindo do lugar certo. O outro buraco dá nas nuvens, e fere.
##
## O Giorgino chega com as ferramentas das dungeons 1 a 5 (STARTING_TOOLS).
##
## - Andar 1: a chave A num cercado sem entrada. Só cai lá quem salta do buraco certo do
##   andar 2, e a placa de dentro abre a grade de saída. O olho do outro lado do buraco
##   abre a escada. O anel, ao sul, é uma arena de levas (WAVES) em volta do poço.
## - Andar 2: as orelhas numa ilha no meio do poço, à vista desde a chegada, longe demais
##   para o pulo. Os ventos, a leste, guardam a chave E no cata-vento.
## - Andar 3: atrás da parede de tábua, o buraco que cai na ilha das orelhas. Com elas se
##   voa para o lado oeste, para o corredor das colunas, com a chave G, e para a escada.
##   A chave grande está num cercado sem entrada, como a primeira.
## - Andar 4: tudo se faz voando. Uma porta trancada leva ao buraco da chave grande, e a
##   outra, a um coração. A porta do chefe fica na plataforma do meio.

const MAP := [
	"####################################                                                            ",
	"#.......,,,,,##,,,,,,##,,,,,,,.....#                                                            ",
	"#.......,,,,,##,,,,,,##,,,,,,,.....#            ########################################        ",
	"#.......,,,,,,,,....,,,,,,,,,,..G..#            #,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#        ",
	"#.......,,,,,,,,..).,,,,,,,,,,.....#            #...,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,...#        ",
	"#.......,,,,,##,,,,,,##,,,,,,,.....#            #...,,,,,,,,,,,,,,,,....,,,,,,,,,,,,...#        ",
	"#.......,,,,,##,,,,,,##,,,,,,,.....#            #,,,,,,,,,,,,,,,,,,,.Ω..,,,,,,,,,,,,,,,#        ",
	"#.......,,,,,,,,,,,,,,,,⇑,,,,,.....#            #,,,,,,,,,,,,,,,,,,,....,,,,,,,,,,,,,,,#        ",
	"#.......############################            #,,,,,,,,,,,,,,,,,,,....,,,,,,,,,,,,,,,#        ",
	"#.......############################            #,,,,,,,....,,,,,,,,,,,,,,,,....,,,,,,,#        ",
	"#.......############################            #,,,,,,,....,,,,,,,,,,,,,,,,....,,,,,,,#        ",
	"#######..###########################            #########..#############################        ",
	"####③③#..#####################②②####    ####③③###########..#################                    ",
	"#.........,,,,.............#.......#    #.......,,,⇓,,###vv###,,,,..#......#                    ",
	"#.........,,,,.............#.......#    #.......,,,,,,........,,,,..#......#                    ",
	"#.........,,,,.............f.......#    #.......,,,,,,........,,,,..2......#                    ",
	"#.........,,,,.....).......f.......#    #.......,,,,,,........,,,,..2......#                    ",
	"#.........,,,,..########...#.......#    #.......,,,,,,,,,,,,,,,,,,..#......#                    ",
	"#.........,,,,..#......#...#########    #.......,,,,,,,,,,,,,,,,,,,,#......#                    ",
	"#.........,,,,..#......#...........#    #.......,,,,,,,,,,,,,,,,,,,,#,,,,,,#                    ",
	"#.........,,,,..#.▽▽...#.....▽▽....#    #.......,,,,,,,,,,,,,,,,,,,,#,,,,,,#                    ",
	"#.........,,,,..#.▽▽...#.....▽▽....#    #.......,,,,,,,,,,,,,,,,,,,,#,,,,,,#                    ",
	"#.........,,,,..#......#...........#    #.......,,,,,,,,,,,,,,,,,,,,#......#                    ",
	"#.........,,,,..###77###..##########    ####33###,,,,,,,,,,,,,,,,,,,#......#                    ",
	"#.........,,,,............#........#    #.......#,,,,,,....,,,,,,,,,#......#                    ",
	"#.........,,,,............#........#    #.......#,,,,,,.▽▽.,,,,,,,,,#.▽▽...#                    ",
	"#.........,,,,............g........#    #.......#,,,,,,.▽▽.,,,,,,,,,#.▽▽...#                    ",
	"#.........,,,,.......x....g........#    #..F....#,,,,,,....,,,,,,,,,#......#                    ",
	"#.........,,,,............#...H..;.#    #.......#,,,,,,,,,,,,,,,,,,,#....x.#                    ",
	"#.........,,,,............#........#    #.......#,,,,,,,,,,,,,,,,,,,#......#                    ",
	"#.........,,,,............#........#    #.......#,,,,,,,,,,,,,,,,,,,#......#                    ",
	"####################################    ####################################                    ",
	"                                                                                                ",
	"                                                                                                ",
	"                                                                                                ",
	"                                                                                                ",
	"####①①##############################    ####①①########################②②####                    ",
	"#.........#........#,,,,,,,,◎,,,,,,#    #.........................#........#                    ",
	"#.........#........#,,,,,,,,,,,,,,,#    #.........................1........#####################",
	"#.........#..##....#,,,,,,,,,,,,,,,#    #.........................1........##,,,⇓,,,,⇓,,,,#..E.#",
	"#.........#..##....................#    #.........,,,,,,,,,,,,,,,,#........##,,,,,,,,,,,,,#....#",
	"#.........#........................#    #....y....,,,,,,,,,,,,,,,,#........##,,,,,,,,,,,,,#....#",
	"####ee#####........................#    #.........,,,,,,,,,,,,,,,,#.......####,,,,,,,,,,,,##pp##",
	"#..................................#    #......▽▽.,,,,,,,,,,,,,,,,#............................#",
	"#............m.........##......##..#    #......▽▽.,,,,,,....,,,,,,#............................#",
	"#......................##......##..#    #.........,,,,,,.C..,,,,,,#.......####,,,,,,,,,,,,.....#",
	"##########.........................#    #.........,,,,,,....,,,,,,#........##,,,,,,,,,,,,,.....#",
	"#........#..,,,,........,,,,.......#    #.........,,,,,,..▽▽,,,,,,#...x....##,,,,,,,,,,,,,,,,,,#",
	"#........#..,,,,........,,,,.......#    #.........,,,,,,,,,,,,,,,,####55#####,,,,,,,,,,,,,,,✱,,#",
	"#........g..,,,,........,,,,....y..#    #...▽▽....,,,,,,,,,,,,,,,,#........#####################",
	"#........g..,,,,........,,,,.......#    #...▽▽....,,,,,,,,,,,,,,,,#........#                    ",
	"#........#.........................#    #.........,,,,,,,,,,,,,,,,#........#                    ",
	"#...A..;.#.........................#    #.........................#....B...#                    ",
	"#........#.....##....##............#    #...........▽▽......m.....#........#                    ",
	"#........#.........................#    #...........▽▽............#........#                    ",
	"#################..###########..####    ####################################                    ",
	"        #########..###########..################                                                ",
	"        #,,,,,,,,..,,,,,,,,###qq################                                                ",
	"        #,,,,,,,,..,,,,,,,,##.._............_..#                                                ",
	"        #,,,,,,,,..,,,,,,,,##..,,,,,,,,,,,,,,..#                                                ",
	"        #..................##..,,,,,,,,,,,,,,..#                                                ",
	"        #...........m......##..,,,,,,,,,,,,,,..#                                                ",
	"        #,,,,,,,,..,,,,,,,,##..,,,,,,,,,,,,,,..#                                                ",
	"        #,,,,,,,?..,,,,,,,,##..,,,,,,,,,,,,,,..#                                                ",
	"        #,,,,,,,.@.,,,,,,,,##.._............_..#                                                ",
	"        #####################........D.........#                                                ",
	"                            #..................#                                                ",
	"                            ####################                                                ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(0, 0, 36, 12),
	Rect2i(48, 2, 40, 10),
	Rect2i(0, 12, 36, 20),
	Rect2i(40, 12, 36, 20),
	Rect2i(0, 36, 36, 20),
	Rect2i(40, 36, 36, 20),
	Rect2i(76, 38, 20, 12),
	Rect2i(8, 56, 20, 10),
	Rect2i(28, 56, 20, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"3": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.BOARDED,
	"7": ChapterMap.Block.BOARDED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"g": ChapterMap.Block.TIMED_GATE,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"q": ChapterMap.Block.SHUTTER,
	"v": ChapterMap.Block.BOSS_DOOR,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.EARS,
	"D": Item.Id.HEART,
	"E": Item.Id.KEY,
	"F": Item.Id.HEART,
	"G": Item.Id.KEY,
	"H": Item.Id.BOSS_KEY,
}

## Ferramentas com que o Giorgino chega.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.STRONG_BOMB,
	Item.Id.STRONG_FIRE,
	Item.Id.STRONG_SPRING,
	Item.Id.BOOMERANG,
	Item.Id.FAN,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "Ω"
const GOAL_TOOLS := [Item.Id.EARS]

## O que somar à casa de cada buraco que leva ao andar de baixo, pela primeira casa da
## sala dele. O andar de baixo é a mesma planta, noutro lugar do mapa.
const DROPS := {
	Vector2i(40, 36): Vector2i(-40, 0),
	Vector2i(0, 12): Vector2i(40, 24),
	Vector2i(40, 12): Vector2i(-40, 0),
}

## As pontas de escada que levam para baixo.
const WAYS_DOWN := [Vector2i(44, 36), Vector2i(30, 12), Vector2i(44, 12)]

## Levas do anel, pela primeira casa da sala: um inimigo por letra. O sopro da ventarola
## joga os minions no buraco, e os morcegos voam por cima.
const WAVES := {
	Vector2i(28, 56): ["mmmm", "yuyu"],
}

## Texto da placa da entrada.
const MESSAGES := {
	Vector2i(16, 63): "O buraco de borda larga leva ao andar de baixo. O outro, às nuvens.",
}
