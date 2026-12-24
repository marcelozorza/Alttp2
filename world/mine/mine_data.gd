class_name MineData
## Dados da dungeon 7, a Mina Funda, a dungeon da guia retrátil. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito do zero em 2026-12-24 ("O poço e as galerias"). Um poço só, da altura de cinco
## telas, desce pelo meio, e as galerias saem dele para os dois lados. Entra-se por cima, e
## a toupeira está no fundo.
##
## O Giorgino chega com as ferramentas das dungeons 1 a 6 (STARTING_TOOLS).
##
## - Boca do poço: um coração numa ilha (orelhas), a fornalha a leste, com outro coração
##   (chama e mola forte), e a passarela que desce pelo oeste, ao lado da ilha da guia, à
##   vista e fora de alcance. As escoras guardam a chave A, bem em cima da porta de entrada.
## - Meio do poço: atrás da porta trancada, voa-se até a guia. A leste, os cata-ventos.
## - Descida: os ventiladores sopram o poço inteiro, e as orelhas não vencem o vento de
##   frente (mechanics/wind.gd). Desce-se em ziguezague, puxado de estaca em estaca. Na
##   ventilação, as duas tochas ficam dos dois lados do vento, e a chave C, atrás delas.
## - Galerias do oeste: o bloco colado na parede, que só a guia tira de lá, e a corrida
##   contra a grade verde, com a chave grande. Dali se sai direto no fundo.
## - Fundo: a segunda porta trancada, a arena de levas (WAVES) e a toupeira
##   (enemies/drill_mole.gd), que a guia arranca da parede.

const MAP := [
	"          ######################################################################      ",
	"          #...........#........##....................####.......##^^^^^^^^^^^^^#      ",
	"          #...........#........##....................####.......##^^^^^^^^^^^^^#      ",
	"          #...........#..............................2..........##^^^^^D^^^^^^^#      ",
	"          #...........1..............................2..........##^^^^^^^^^^^^^#      ",
	"          #...........1........##....................####.......##fffffffffffff#      ",
	"          #..m........#....x...##....................####.......##fffffffffffff#      ",
	"          #...........#........##...,,,,,,,,,,,,,,,,,,,##.......##.............#      ",
	"          #....?.@....#........##...,,,,,,,,,,...,,,,,,##..u....##.............#      ",
	"          #######################...,,,,,,,,,,.B.,,,,,,##.......#######jj#######      ",
	"                                #...,,,,,,,,,,...,,,,,,##......................#      ",
	"                                #...,,,,,,,,,,,,,,,,,,,##...........x..........#      ",
	"  ###############################...#####################................y.....#      ",
	"  #::::::::::::::::::::::::A:::##...#,,,,,,,,,,,,,,,,,,#########################      ",
	"  #::::::::::::::::::::::::::::##...#,,,,,,,,,,,,,,,,,,#                              ",
	"  #aaaaaaaa######################...#,,,,,,,,,....,,,,,#                              ",
	"  #........#........................#,,,,,,,,,.L..,,,,,#############################  ",
	"  #........#........................#,,,,,,,,,....,,,,,##.........#......#.........#  ",
	"  #........#...................##...#,,,,,,,,,,,,,,,,,,##.........#......#....✱....#  ",
	"  #........#....m....##....y...##...#,,,,,,,,,,,,,,,,,,##....✱....#..E...#.........#  ",
	"  #........v.........##........##...#,,,,,,,,,,,,,,,,,,##.........#......#.........#  ",
	"  #........v...................##dd##,,,,,,,,,,,,,,,,,,##.........###hh######ee#####  ",
	"  #........#......x.......m....##......................##..........................#  ",
	"  ###############################......................##.......,,,,,,,,,,,,.......#  ",
	"#################################....................?..........,,,,,,,,,,,,.......#  ",
	"#..............................##...............................,,,,,◎,,,,,,.......#  ",
	"#............................................y.........##.......,,,,,,,,,,,,.......#  ",
	"#......................................................##..........................#  ",
	"#..............................##.......#################.....y............u.......#  ",
	"#.....,,,,,,,,,,,,,,,,,,,,.....##.......,,,,⇐..........#############################  ",
	"#.....,,,,,,,,,,,,,,,,,,,,.....##.....+.,,,,..+........###############################",
	"#.....,,,,,,,,,,,,,,,,,,,,.....##.......,,,,⇐....m.....##.........######....###......#",
	"#..............................##.......,,,,#..........##.........######....###..C...#",
	"#0..............=..............##############..........##.........######....###......#",
	"#....m..................y......##############.....................######....####qq####",
	"#..............................##############.....................,,,,⇐..............#",
	"####################gg########################.........##.......+.,,,,..+............#",
	"####################..###########........⇒,,,,.........##.........,,,,⇐..............#",
	"####################..###########......+..,,,,.+.......##......../,,,,#/.............#",
	"#........#####.................##........⇒,,,,.........##.........####...............#",
	"#...G....#####.................##........#,,,,.........##....m....####....m.....y....#",
	"#........#####.......x.........##........#############################################",
	"####bb########.................##......................#          ####################",
	"#........⇒####...............####......................#          #,,,,,,,,,,,,,,,,,,#",
	"#.......+.,,,k.+.............####......................#          #,................,#",
	"#.........####...............k.................x.......#          #,................,#",
	"#...;.....####....;.......;..k.........................#          #,................,#",
	"#.........####...............####......................#          #,.......Ⓣ........,#",
	"#....y....####........m........##......................#          #,................,#",
	"#################################......................#          #,................,#",
	"                                #########nn#############          #,................,#",
	"                                #########..#############          #########..#########",
	"                                #########..################################..#########",
	"                                #########pp################################oo#########",
	"                                #..............................##....######..........#",
	"                                #.._........................_####....######..........#",
	"                                #....,,,,,,,......,,,,,,,....p........,,,,⇐..........#",
	"                                #....,,,,,,,......,,,,,,,....p......+.,,,,..+........#",
	"                                #....,,,,,,,......,,,,,,,....####.....,,,,⇐..........#",
	"                                #..............................##.....,,,,#..........#",
	"                                #....,,,,,,,......,,,,,,,......##....######......m...#",
	"                                #....,,,,,,,......,,,,,,,......#######################",
	"                                #....,,,,,,,......,,,,,,,......#                      ",
	"                                #.._........................_..#                      ",
	"                                #..............................#                      ",
	"                                ################################                      ",
]

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(10, 0, 22, 10),
	Rect2i(32, 0, 24, 52),
	Rect2i(56, 0, 24, 14),
	Rect2i(2, 12, 30, 12),
	Rect2i(56, 16, 28, 14),
	Rect2i(0, 24, 32, 14),
	Rect2i(56, 30, 30, 12),
	Rect2i(0, 38, 32, 12),
	Rect2i(66, 42, 20, 10),
	Rect2i(32, 52, 32, 14),
	Rect2i(64, 52, 22, 10),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.FIRE_WALL,
	"a": ChapterMap.Block.LEDGE,
	"b": ChapterMap.Block.BOARDED,
	"d": ChapterMap.Block.LOCKED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.GATE,
	"h": ChapterMap.Block.PINWHEEL_DOOR,
	"j": ChapterMap.Block.ICE,
	"k": ChapterMap.Block.TIMED_GATE,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.BOSS_DOOR,
	"p": ChapterMap.Block.SHUTTER,
	"q": ChapterMap.Block.TORCH_DOOR,
	"v": ChapterMap.Block.BOARDED,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.KEY,
	"D": Item.Id.HEART,
	"E": Item.Id.HEART,
	"G": Item.Id.BOSS_KEY,
	"L": Item.Id.LEASH,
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
	Item.Id.EARS,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "Ⓣ"
const GOAL_TOOLS := [Item.Id.LEASH]

## Ferramentas que uma vaga exige além da regra do tipo dela. Na ventilação, as tochas
## ficam dos dois lados do vento, e só o puxão da guia leva de uma à outra antes que a
## primeira apague.
const SLOT_TOOLS := {
	"q": [Item.Id.LEASH],
}

## Levas da arena, pela primeira casa da sala: um inimigo por letra. A guia traz os
## leves para a espada, e o buraco leva quem passar por cima.
const WAVES := {
	Vector2i(32, 52): ["mmmm", "ymym"],
}

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(15, 8): "Mina Funda. As galerias desabaram, e no fundo cava a toupeira de broca.",
	Vector2i(53, 24): "O vento da ventilação derruba quem voa. A guia puxa mais forte que ele.",
}
