class_name WindmillData
## Dados da dungeon 5, o moinho dos ventos. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("As quatro pás"). O eixo fica no meio, em cruz, e
## quatro alas giram em volta dele como as pás de um moinho. Cada canto do eixo tem um
## cata-vento, e só se chega a ele pela ala daquele lado. Com os quatro girando, abre a
## grade do braço norte, que mostra desde o começo a chave grande e a escada do sótão.
##
## O Giorgino chega com as três ferramentas, as três melhorias e o osso (STARTING_TOOLS).
##
## - Ala sul: a chave A no degrau e, atrás da parede de tábua, um coração. A porta
##   trancada leva à ala oeste, e a parede de fogo, à leste.
## - Ala oeste: a chave B no degrau duplo, e o olho na ilha, que abre o caminho do celeiro.
## - Celeiro: a ventarola, e a primeira parede de fogo.
## - Ala norte: ruas estreitas que os rastros enchem de fogo. A ventania, no fim dela, é
##   uma arena de levas (WAVES) no gelo, com a chave C.
## - Ala leste: o gelo com o vento contra. Entra-se pela porta trancada do sul ou pela
##   parede de tábua do norte: quem escolhe o lado é o jogador.
## - Depósito: a placa na ilha, que só o osso liga, e um coração.
##
## Os quatro cata-ventos: o do sudoeste atrás do fogo, o do noroeste do outro lado do
## buraco, o do nordeste no gelo, em que o sopro empurra para trás e pede as costas na
## parede, e o do sudeste contra o vento, com um buraco atrás.

# gdlint: disable=max-line-length
const MAP := [
	"                                                                            ####################          ",
	"                                                                            #.._............_..#          ",
	"#############################################################################..~~~~~~~~~~~~~~..#          ",
	"#......#...........##..................##..................................##..~~~~~~~~~~~~~~..#          ",
	"#...D..#...........##..##..........##..##..####..######..######..######....##..~~~~~~~~~~~~~~..#          ",
	"#......#..##....##.##..................##..####..######..######..######....##..~~~~~~~~~~~~~~..#          ",
	"###bb###..........####................####.####..######..######..######...####.~~~~~~~~~~~~~~..#          ",
	"#.....................................g......................................q.~~~~~~~~~~~~~~.C#          ",
	"#.....................................g..........................)...........q.~~~~~~~~~~~~~~..#          ",
	"#....##......##...####................####.####..######..######..######...####.~~~~~~~~~~~~~~..#          ",
	"#..................##..................##..####..######..######..######....##..~~~~~~~~~~~~~~..#          ",
	"#........F.........##..##..........##..##..####..######..######..######....##..~~~~~~~~~~~~~~..#          ",
	"#..................##........y.........##..........)....................)..##.._............_..#          ",
	"#....##......##....##########ee############..###########################..######################          ",
	"#..................##..................####..######①①###################..##########                      ",
	"#####################..................##......#........#~~~~~~#########77##########                      ",
	"#####################...,,,,,,,,,,,,...##......#........#~✱~~~~##..................#                      ",
	"#..................##...,,,,,,,,,,,,...##,,,,,,#.K......#~~~~~~....................#                      ",
	"#..................##...,,,,◎,,,,,,,...##,,,,,,#........#~~~~~~....................#                      ",
	"#..................##...,,,,,,,,,,,,...##,,✱,,,#........#~~~~~~##..................#                      ",
	"#.........Ψ........##...,,,,,,,,,,,,...#########pppppppp#########..................#                      ",
	"#..................##..................##......................##...⇓..........⇓...#                      ",
	"#..................##..............u...##......................##.~~~~~~~~~~~~~~~~.#                      ",
	"#..................########............##..........##..........##.~~~~~~~~~~~~~~~~.#                      ",
	"#..................##^^^^^#............##..........##..........##.~~~~~~~~~~~~~~~~.#                      ",
	"#########..##########^^B^^#............##...m..............u...##.~~~~~,,,,,,~~~~~.#                      ",
	"###①①####..##########^^^^^#............##......................##.~~~~~,,,,,,~~~~~.#                      ",
	"#.....###aa###.....##ttttt#............#########........#########.~~~~~,,,,,,~~~~~.#                      ",
	"#.....##....##.....##ttttt#...........###......#........###⇓⇓####.~~~~~,,,,,,~~~~~.#                      ",
	"#......r....l......##.................h........#........###✱.####.~~~~~,,,,,,~~~~~.#                      ",
	"#......r....l......##.................h.....✱..#........#......##.~~~~~,,,,,,~~~~~.#                      ",
	"#.....########.....##.................###......#........#......##.~~~~~,,,,,,~~~~~.#                      ",
	"#..................##..................##......#........#......##.~~~~~~~~~~~~~~~~.#######################",
	"#..##..........##..###########..###################..######..####.~~~~~~~i~~~~~~~~.##.............#......#",
	"#.........)........#        ##..###################..######..####.~~~~~~~~~~~~~~~~.##.............#..E...#",
	"#..................#        ##11####:::::#.............#.......##..................##..,,,,,,,,,..#.....;#",
	"#..................#        #......#::A::#.............#.......##..................##..,,,,,,,,,..##oo####",
	"####################        #......#:::::#..........m..#..,,,,,##..##..........##..##..,,,,;,,,,.........#",
	"                            #......#vvvvv#.............#..,,,,,###................####.,,,,,,,,,.........#",
	"                            #..........................f.........4.....................,,,,,,,,,.........#",
	"                            #..........................f.........4.......................................#",
	"                            #########..................#.......###................####...................#",
	"                            #.......#....##......##....#..##...##..##..........##..##..##........##......#",
	"                            #...H...5..................#.......##..................##.........x..........#",
	"                            #.......5..................#.......##..................##....................#",
	"                            #################..###########################################################",
	"                                    #########..#########                                                  ",
	"                                    #..................#                                                  ",
	"                                    #..................#                                                  ",
	"                                    #..##..........##..#                                                  ",
	"                                    #..................#                                                  ",
	"                                    #..................#                                                  ",
	"                                    #..##..........##..#                                                  ",
	"                                    #.........@........#                                                  ",
	"                                    #..................#                                                  ",
	"                                    ####################                                                  ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(76, 0, 20, 14),
	Rect2i(0, 2, 20, 14),
	Rect2i(20, 2, 20, 32),
	Rect2i(40, 2, 36, 12),
	Rect2i(40, 14, 24, 20),
	Rect2i(64, 14, 20, 32),
	Rect2i(0, 16, 20, 10),
	Rect2i(0, 26, 20, 12),
	Rect2i(84, 32, 22, 14),
	Rect2i(28, 34, 36, 12),
	Rect2i(36, 46, 20, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.BOARDED,
	"7": ChapterMap.Block.BOARDED,
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.FIRE_WALL,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"g": ChapterMap.Block.FIRE_WALL,
	"h": ChapterMap.Block.FIRE_WALL,
	"l": ChapterMap.Block.FIRE_WALL,
	"o": ChapterMap.Block.TIMED_GATE,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"q": ChapterMap.Block.SHUTTER,
	"r": ChapterMap.Block.FIRE_WALL,
	"t": ChapterMap.Block.TALL_LEDGE,
	"v": ChapterMap.Block.LEDGE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.KEY,
	"C": Item.Id.KEY,
	"D": Item.Id.HEART,
	"E": Item.Id.HEART,
	"F": Item.Id.FAN,
	"H": Item.Id.HEART,
	"K": Item.Id.BOSS_KEY,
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
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "Ψ"
const GOAL_TOOLS := [Item.Id.FAN, Item.Id.BOSS_KEY]

## Levas da ventania, pela primeira casa da sala: um inimigo por letra. São leves, e o
## sopro da ventarola os empurra pelo gelo.
const WAVES := {
	Vector2i(76, 0): ["mumu", "iuiu"],
}

## A ponta da escada que leva para baixo, a do sótão.
const WAYS_DOWN := [Vector2i(3, 26)]
