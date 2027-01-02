class_name MineData
## Dados da dungeon 7, a Mina Funda, a dungeon da guia retrátil. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Um poço só, com galerias dos dois lados. O chão escurece conforme se desce: a boca está
## no nível 2, o meio do poço no nível 1, e o fundo no 0. O piso desabado (▽, DROPS)
## derruba numa galeria de baixo, e sempre há volta a pé.
##
## O Giorgino chega com as ferramentas das dungeons 1 a 6 (STARTING_TOOLS).
##
## - Boca: o chão da entrada desabou sobre as escoras. A parede rachada esconde outro
##   buraco, que derruba na prateleira da chave A. Sem ele, ela fica atrás das tábuas. A
##   fornalha, a leste, guarda um coração: do cruzamento das passarelas a chama alcança as
##   duas tochas.
## - Meio: a sala da guia, atrás da porta trancada, e na saída dela a lição: um buraco curto,
##   com lanças nas duas beiras e um gancho só em frente. O guizo do outro lado abre a porta
##   que volta ao alto. A leste, os cata-ventos.
## - As travessias: as lanças (‡, obstacles/pit_railing.gd) barram o pulo e o voo, e só a guia
##   passa por cima. O gancho da volta fica sempre em outra linha que o da ida, para um não
##   se confundir com o outro. Não há ventilador na Mina (Marcelo, 2026-12-27).
## - Descida: três patamares de gancho em gancho, cada puxão para um lado (leste, sul e
##   oeste). Na ventilação, uma tocha de cada lado do buraco, e o que fica ao lado da chave C
##   devolve ao poço.
## - O último patamar tem dois buracos. Um cai no fundo do poço. O outro cai num cercado
##   com um coração, que também tem uma parede rachada.
## - Galerias do oeste: o bloco numa plataforma cercada de buraco, aonde a guia leva, e a
##   corrida contra a grade verde, com a chave grande. Dali se sai no fundo.
## - Fundo: a segunda porta trancada, a arena de levas (WAVES) em volta dos buracos, os dois
##   puxões da antessala e a toupeira (enemies/drill_mole.gd), numa sala só de terra.

const MAP := [
	"          ######################################################################      ",
	"          ###^^^y^^##^^▽▽##^^^######^^^^^^^^^^^^^^^######^^^^^^###.....#########      ",
	"          #^^^^^^^^##^^▽▽##^^^^###^^^^^^^^^^x^^^^^^^#####^^^^^^###..D..#########      ",
	"          #^^m^^^^^###1####^^^^^^^^^^^^^^^^^^^^^^^^^2^^^^^^^^^^###.....####...##      ",
	"          #^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^2^^^^^^^^^^####rr#####.....#      ",
	"          #^^^^▽▽▽▽^^^^^^^^^x^^##^^^^#aaaaaaaaaaa#^^#####ffffff#.............s.#      ",
	"          #^^^▽▽▽▽▽▽^^^^^^^^m^^##^^^^#:::::::::::#^^^####ffffff#..,,,,,.,,,,,..#      ",
	"          #^^^^▽▽▽▽^^^^^##^^^^^##aaaa#:::::::::::#aaa####......#..,,,,,.,,,,,..#      ",
	"          ##^^^^^^^?^@^^^^^^^^###::::::,,,,,,,,,,::::####......#./.........../.#      ",
	"          #######################:::::,,,,,,,,,,,,:::####......#..,,,,,.,,,,,..#      ",
	"                                #:::::,,,,,,,,,,,,::::###......#..,,,,,.,,,,,..#      ",
	"                                #::::::,,,,,,,,,,:::::###..u......y.......)....#      ",
	"  ###############################::::m:::::::::::y:::######............m.....###      ",
	"  #^^^^^^^^,,,,,^^^##^^^^^^^A^^##::::###########################################      ",
	"  #^^^^^^^^,,,,,^x^^^^^^^^^^^^^##::::#,,,,,,,,,,,,,,,,,#############################  ",
	"  #aaa###########################::::#,,,,,,,,,,,,,,,,,##::::::::##::::::##::::::::#  ",
	"  #:::#:,,,,,:::::::::##:::::::::::::#,,,,,,,,,,,,,,,,,##:::✱::::##::::::##::::✱:::#  ",
	"  #:::#:,,,,,:::::::::::::::m::::::::#,,,,,,,,,,,,,,,,,##::::::::##::E:::##::::::::#  ",
	"  #:::#:,,,,,::::::::::::::::::##::::#,,,,,,,,,,,,,,,,,##:::::y::##::::::##:x::::::#  ",
	"  #:::v:,,,,,:::::::::,,,:::::###::::#,,,,,,,,,,,,,,,,,##,,,,,,,,###hh######ee######  ",
	"  #:::v:,,,,,::::##:::,,,:::::####dd##,,,,,,,,,,,,,,,,,##,,,,,,,,::::::::::::::::::#  ",
	"  #:::#::::::::::##::::::::::::##::::::,,,,,,,,,,,,,:::##,,,,,,:::,,,#,,,::::::::::#  ",
	"  ##::#:::x::::::::::::s:::::####::::::::,,,,,,,,,::::::::::::::::,,,◎,,,::::::::::#  ",
	"  ###############################:::::::::::::::::::m:::::::::::::,,,#,,,::::::::::#  ",
	"#################################:::::::::::::::::::::###:::::::::,,,,,,,::::::::::#  ",
	"##,,,,,,,,,,,,,‡::####::::::::####::################jj###:::y::::::::::::::::::u:::#  ",
	"#,,,,,,,,,,,,,,‡:::##::::::::s:##:::::::::‡,,‡::::::::◎###:::::::::##::::::::::::###  ",
	"#,,,::::::+:‡,,‡::::::::::::::###::::L::::‡,,‡:+:::::::#############################  ",
	"#,,,::::::::‡,,‡:::::::,,,,::::##c::::::::‡,,‡::::::+::#                              ",
	"#,,,::0:::=:‡,,‡::::##:,,,,:m::###::::::::‡,,‡::::::::##                              ",
	"#,,,::::::::‡,,‡:+:::::,,:::::###################‡‡‡‡‡################################",
	"#,,,,,,,,,,,,,,‡:::::::::::m:::##################,,,,,####::::::######::::::##:::::::#",
	"##,,,,,,,,,,,,,‡::y::::::::::::##################‡‡‡‡‡###:::::::‡,,‡:+::::::##:::::::#",
	"#########################::::####################:::::###:::::::‡,,‡:::::::::::::::m:#",
	"###############,,:::::::x::::::::::::x::+:‡,,‡::::+:::::::::::+:‡,,‡::::::::::::::m::#",
	"###############::::::::,,:::::::::::::::::‡,,‡:::::::::::::::::/,,,‡:/:::,,:::::::::##",
	"####################gg###########:▽▽::▽▽::‡,,‡:::::::::#####################qq########",
	"####################::###########:▽▽s:▽▽::‡,,‡:+:y::::i##:C:::::+:‡,,‡::::::::::::::##",
	"####################≡≡##################≡≡###############::::y::::‡,,‡:::::::,,,:::::#",
	"#.........####.................##...................s..##:::▽▽::::‡,,‡:+:::::,,,:::::#",
	"#...G.....####...,,,.......m...#######.................##:::▽▽::::‡,,‡::::i::::::i:::#",
	"#.........####...,,,....,,,....##....#....,,,,,,,,.....###############################",
	"####bb########...,,,;...,,,,,..##.B..#...,,,,,,,,,,....#       ####################   ",
	"#.......+.‡,‡k...,,,....,,,,,..##....t...,,,,,,,,,,....#       #..................#   ",
	"#...y.....‡,,#.............u...##....#...,,,,,,,,,,....#       #..................#   ",
	"#.........‡,‡k.+............##########....,,,,,,,,.....#       #..................#   ",
	"#...;.##..####....s..##..;..k..........................#       #..................#   ",
	"#.........####..m....##.....k..................m.......#       #........Ⓣ.........#   ",
	"##..z.....####...............####.........).....m..##u.#       #..................#   ",
	"#################################..................##..#       #..................#   ",
	"                                ###########nn###########       #..................#   ",
	"                                ###########..###########       #########..#########   ",
	"                                ###########..###########################..############",
	"                                ###########pp###########################oo############",
	"                                #..............................########....+.‡,,‡....#",
	"                                #.._........................_..########.s....‡,,‡....#",
	"                                #.....,,,,,,,,,..,,,,,,,,,.....########c.....‡,,‡.+..#",
	"                                #....,,,,,,,,,,..,,,,,,,,,,..######################z.#",
	"                                #....,,,,..............,,,,...p......‡,,‡.+..........#",
	"                                #.............................p......‡,,‡............#",
	"                                #....,,,,..............,,,,..####..+.‡,,‡.......m....#",
	"                                #....,,,,,,,,,,..,,,,,,,,,,...c#######################",
	"                                #.....,,,,,,,,,..,,,,,,,,,.....#                      ",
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
	Rect2i(56, 14, 28, 14),
	Rect2i(0, 24, 32, 14),
	Rect2i(56, 30, 30, 12),
	Rect2i(0, 38, 32, 12),
	Rect2i(63, 42, 20, 10),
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
	"j": ChapterMap.Block.EYE_DOOR,
	"k": ChapterMap.Block.TIMED_GATE,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.BOSS_DOOR,
	"p": ChapterMap.Block.SHUTTER,
	"q": ChapterMap.Block.TORCH_DOOR,
	"r": ChapterMap.Block.TORCH_DOOR,
	"t": ChapterMap.Block.CRACKED,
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

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"988f0c6e18d3e6e481474ea523fe6d08",
	"614c54188c4965085e497d9c72614150",
	"47ba2fa91ca95324442d5afec24d1443",
	"965653499b2ad34065911091bfedad9a",
	"6347c38e764d24acd5e9e5c7f9dc250d",
]

## Ferramentas que uma vaga exige além da regra do tipo dela. Na ventilação, as tochas
## ficam dos dois lados do buraco, e só o puxão da guia leva de uma à outra antes que a
## primeira apague.
const SLOT_TOOLS := {
	"q": [Item.Id.LEASH],
}

## Levas da arena, pela primeira casa da sala: um inimigo por letra. Os leves vêm com a
## guia, e o buraco leva quem passar por cima.
const WAVES := {
	Vector2i(32, 52): ["mmmm", "yimy", "uiiu"],
}

## Quanto se desloca quem cai no piso desabado (▽) de cada sala, em casas.
const DROPS := {
	Vector2i(10, 0): Vector2i(0, 12),
	Vector2i(56, 30): Vector2i(-8, -3),
	Vector2i(32, 0): Vector2i(0, 7),
}

## Segundos da grade verde, pela primeira casa da sala. Sem o vento que segurava quem corria,
## os 4 s de sempre davam para ir andando.
const PLATE_TIMES := {
	Vector2i(0, 38): 2.5,
}

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(19, 8): "Mina Funda. As galerias desabaram, e no fundo cava a toupeira de broca.",
}
