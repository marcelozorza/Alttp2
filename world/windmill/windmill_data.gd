class_name WindmillData
## Dados da dungeon 5, o moinho dos ventos. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("O vento em volta da mó"). A mó é um bloco redondo de
## muro no meio de um anel, e o vento corre nele num sentido só, o do relógio: a favor é
## rápido, contra é difícil. As quatro alas saem do anel em ângulo, como pás. Em cada
## canto do anel há um cata-vento num quarto que só abre para a ala daquele lado. Com os
## quatro girando, abre a grade da mó, que mostra desde a entrada a chave grande e a
## escada do sótão.
##
## O Giorgino chega com as três ferramentas, as três melhorias e o frisbee (STARTING_TOOLS).
##
## - Entrada: o vento atravessa a sala por cima de um buraco e guarda o coração H. Quem só
##   anda é empurrado para o buraco, e quem segura contra o vento passa.
## - Ala sul: a placa e a grade verde longe demais para quem anda. Só o vento nas costas
##   chega a tempo. Atrás dela, a chave A.
## - Ala oeste: o guizo roxo numa ilha, no meio de um redemoinho de quatro ventiladores. Dá a
##   chave B e, pela porta trancada, o celeiro, com a ventarola.
## - Ala norte: ruas em zigue-zague que os rastros enchem de fogo. No fim dela, a ventania,
##   uma arena de levas (WAVES) no gelo em volta de um poço, com a chave C e um atalho para
##   o lago. Dela se chega ao nicho, com o coração G atrás de uma parede rachada. Ele nasceu
##   com ventiladores e a bomba soprada pelo leque (2027-01-01), que Marcelo mandou tirar.
## - Ala leste: o lago, três faixas de vento sobre o gelo com uma parada entre elas, o
##   corredor contra o vento, com a cama de pregos no vento (2027-01-01), e o depósito,
##   com o guizo roxo no meio do buraco.
##
## Da mó se entra na ala sul pelo quarto do cata-vento do sudoeste, por uma porta na parede
## da esquerda, com a parede de fogo dele logo ao lado. Até 2027-01-02 era um vão na parede de
## baixo, no canto, que Marcelo só achou olhando o mapa: um vão embaixo se confunde com o chão.
##
## Os quatro cata-ventos: o do sudoeste atrás do fogo, o do noroeste do outro lado do
## buraco, o do nordeste no gelo, em que o sopro empurra para trás, e o do sudeste ao lado de
## um ventilador que sopra para baixo e atrapalha quem chega perto demais. Quem para na boca
## do corredor ou à direita dela sopra sem vento.
##
## Entre o fim de uma faixa de vento e uma parede de fogo há sempre uma casa sem vento. O
## buraco pode ficar no vento, porque quem cai volta à última casa de chão fora dele. No
## lago, os três ventiladores sopram para dentro do buraco: só passa quem anda rente a eles ou
## compensa o empurrão, e o gradil segura quem entra na sala com o botão apertado.

# gdlint: disable=max-line-length
const MAP := [
	"####################                                                                                    ",
	"#....##.....##....##                                                                                    ",
	"#....##.....##....##                                            ########################################",
	"#..D.##..F..##....##                                            #.._............_..#########G###########",
	"#....##.....##.✱..###############################################..................########...##########",
	"#....##.....##....###.....###.........###.....................###.....~~~~~~~~.....#########5###########",
	"##dd###.....##....###.....###......)..###........).....m......###....~~~~~~~~~~....##..................#",
	"#................####.....###.........###.....................####...~~~,,,,~~~....##..................#",
	"#.................p.......###...............######...######......q...~~~,,,,~~~...C##..................#",
	"#.................p.......###...###.........######...######......q...~~~,,,,~~~....##..................#",
	"#...####.........####.....###...###.........####.......####....###...~~~~~~~~~~...q....................#",
	"#...####..####.....##...........###.........####.......####....##c....~~~~~~~~....q....................#",
	"#..m............m..##...........###...##gg##............)......##.._............_..##..................#",
	"####..###############.........).###c..##..##...................#########77###########..................#",
	"####..###############...........########..##...................#########qq###########..................#",
	"####22##################################..#########..###################..##############################",
	"#..................#####################..#########..###################..##                            ",
	"#..................##,,,,,,#############..#######~~~~~~##..###..###..###...#                            ",
	"#....####...####...##...,,,#........##........,,#~~~~~~##..###.i###.i###...#                            ",
	"#....####...#####.......,,✱#⇒.......⇒........,,,#~~~~,,##..#⇓#..#⇓#..#⇓#...#                            ",
	"#....####...#####.......,,,#.................,,,#~✱~~,,##..~~~~~~~~~~~~~...#                            ",
	"#..................##.y.,,,#.................,,,#~~~~,,##..~~~~~~~~~~~~~...#                            ",
	"#..................##,,,,,,#....m...............#~~~~,,##..~~~~~~~~~~~~~...#                            ",
	"#..................#########....................#########..~~~~~~~~~~~~~...#                            ",
	"#....⇒.............###,,,,,,.....##########c..⇓.⇓..#######.‡,,~~,,,~~,,,...#                            ",
	"#..................###,,,,,,...##############......f.......‡,,~~,,,~~,,,...#                            ",
	"#.................⇓###,,,,,,...####..①①..####......f.......‡,,~~,,,~~,,,...#                            ",
	"#.....,,,,,,,,,....#####......####...①①...####.....#######.‡,,~~,,,~~,,,...#                            ",
	"#....,,,,,,,,,,,...#####......###..........###.....######..‡,,~~,,,~~,,,...#                            ",
	"#.y..,,,,,◎,,,,,...###........###..........###..x.....###..‡,,##,,,##,,,...#                            ",
	"#....,,,,,,,,,,,.....1........###....K.....###........##################44########################      ",
	"#.....,,,,,,,,,......1.....u..###..........###......####################..###.............##.....#      ",
	"#.⇑................###........####........####......####################..###..,,,,,,,,,..##..E..#      ",
	"#..................###.........####pppppp####...,,,,,,###...⇒....жж..,,....##s.,,,,,,,,,..##.....#      ",
	"#..................###.........####......####...,,,,,,###........жж..,,....##..,,,,◎,,,,..##.....#      ",
	"#..............⇐...###..⇑.⇑......##......##.....,,,,,,###...⇒....жж........##..,,,,,,,,,..##.....#      ",
	"#..................#########....................#########..................##..,,,,,,,,,..###ee###      ",
	"#..u...............##..✱...#....................###⇓#####...############...##.............###..###      ",
	"#########ee##########......#,,,.................##✱...###...############.......####..####........#      ",
	"#####.....B....#######bbbb##,,,........⇐.......⇐####..###......................####..####..x.....#      ",
	"#####..........######...........................###................x.......###...................#      ",
	"#####################.............##......##....###........................##..####..####..####..#      ",
	"                    #......#......##......##....#########..................##.................#..#      ",
	"                    ##....###########..###########################################################      ",
	"######################....###########..###############  ####################                            ",
	"#.....##........,,,,,.....##....###..........⇓.⇓.⇓...#  #..................#                            ",
	"#.....##........,,,,,.....##....###..................#  #..................#                            ",
	"#......z.....A..,,,,,.....##....#########............#  #..................#                            ",
	"#.........##....,,,,,...........###..........,,,,,.H.#  #.........Ψ........#                            ",
	"#.........##....,,,,,...........###..........,,,,,...#  #..................#                            ",
	"#......####################.....###....####..#########  #..................#                            ",
	"#.;....####################..m..###...........@......#  #..................#                            ",
	"#......#.........................##..................#  #..................#                            ",
	"#......o......⇐.......⇐.......⇐;.#####################  #########..#########                            ",
	"#......o..........##.............#                      #########..#########                            ",
	"##################################                      #..①①.###aa###..⇓.⇓#                            ",
	"                                                        #..①①.##....l......#                            ",
	"                                                        #.....##c...l......#                            ",
	"                                                        #.....#########....#                            ",
	"                                                        #,,...#########....#                            ",
	"                                                        #,,....,,,..r......#                            ",
	"                                                        #..⇒........r......#                            ",
	"                                                        #...........r...)..#                            ",
	"                                                        #..⇒........r......#                            ",
	"                                                        #...........r......#                            ",
	"                                                        ####################                            ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(0, 0, 20, 14),
	Rect2i(64, 2, 20, 14),
	Rect2i(84, 2, 20, 14),
	Rect2i(20, 4, 44, 12),
	Rect2i(0, 14, 20, 28),
	Rect2i(20, 16, 36, 28),
	Rect2i(56, 16, 20, 16),
	Rect2i(76, 30, 22, 14),
	Rect2i(56, 32, 20, 12),
	Rect2i(0, 44, 34, 12),
	Rect2i(34, 44, 20, 10),
	Rect2i(56, 44, 20, 10),
	Rect2i(56, 54, 20, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.CRACKED,
	"7": ChapterMap.Block.BOARDED,
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.FIRE_WALL,
	"d": ChapterMap.Block.FIRE_WALL,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"g": ChapterMap.Block.FIRE_WALL,
	"l": ChapterMap.Block.FIRE_WALL,
	"o": ChapterMap.Block.TIMED_GATE,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"q": ChapterMap.Block.SHUTTER,
	"r": ChapterMap.Block.FIRE_WALL,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.KEY,
	"C": Item.Id.KEY,
	"D": Item.Id.HEART,
	"E": Item.Id.HEART,
	"F": Item.Id.FAN,
	"G": Item.Id.HEART,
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

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"cccad80dcf23d6c9d8070ce43490eda6",
	"fdf89927fcf7e10e8cffde65261c47e4",
	"226c6aefb123e6d1cc25c7482071d7ff",
	"b10a51a02d2128c8ebc2ab1aebcf5a9d",
]

## Levas da ventania, pela primeira casa da sala: um inimigo por letra. São leves, e o
## sopro da ventarola os empurra pelo gelo.
const WAVES := {
	Vector2i(64, 2): ["mmmm", "iuiu"],
}

## A ponta da escada que leva para baixo, a do sótão.
const WAYS_DOWN := [Vector2i(59, 55)]

## Segundos da grade verde da ala sul, que só o vento deixa ganhar, pela primeira casa da sala
## (tools/plate_test.gd).
const PLATE_TIMES := {
	Vector2i(0, 44): 3.0,
}
