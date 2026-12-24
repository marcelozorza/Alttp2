class_name SkyTowerData
## Dungeon 6, a Torre suspensa (capítulo 6 desde 2026-12-04): uma torre de pedra
## clara solta no céu, com buracos que dão nas nuvens por toda parte. O item
## daqui são as orelhas de voo (Item.Id.EARS), no baú do meio da torre, na
## sala (2,2). O mapa traz só a geometria e as vagas de bloqueios e de baús,
## na legenda de ChapterMap. O tipo de cada bloqueio e o item de cada baú
## ficam em tabelas separadas do mapa.
##
## São 17 salas numa grade de 5 por 5: 16 de uma tela, de 20 por 10 casas, e
## a sala do chefe, de duas telas (ROOMS). O tema é o "sky" em todas
## (DungeonTheme.sky, pelo número do capítulo). O Giorgino chega com a bomba,
## a chama, a mola, as três melhorias, o osso bumerangue e a ventarola
## (STARTING_TOOLS).
##
## Antes do baú, o buraco é só perigo: bordas estreitas ao lado dele e
## inimigos que empurram, desde a entrada (2,4). O anel (1,4), logo a oeste da
## entrada, é uma arena de levas em volta do poço, e a ventarola joga os
## minions no buraco. A ilha da placa (4,2) é de gelo: quem pousa com
## velocidade escorrega para o buraco. A parte de baixo usa os itens
## anteriores: a ventarola apaga a parede de fogo (1,4), o osso abre o olho do
## outro lado do buraco (0,4), a chama derrete o gelo e a mola sobe o degrau
## (0,3), a primeira chave abre a porta de (0,2) e a bomba forte abre a parede
## com tábua de (1,2). Pelo leste, a chama forte derrete o gelo grosso de
## (3,4), com um baú numa ilha à vista, e a ventarola gira o cata-vento da
## segunda chave em (4,4).
##
## Depois do baú, as orelhas são exigidas de vários jeitos: o corredor
## inteiro de buraco de (2,3), atalho de volta à entrada; o voo do chão mais
## alto ao chão mais alto do outro lado, em (3,2), com a terceira chave; a
## ilha da placa de pressão em (4,2), em que é preciso pousar para pisar a
## placa e voar até a grade verde antes de ela fechar; o corredor com colunas
## e rastros de fogo de (4,3); o vento dos ventiladores, que desvia o voo, em
## (4,1); e a ilha da chave grande em (3,1), de onde o osso alcança o olho. Na
## sala (4,2), com duas chaves, o jogador escolhe entre a porta do norte, que
## segue, e a do sul, que volta pela torre leste. A chave grande abre a porta
## do chefe no fim da rampa de (2,1).
##
## Chefe: a gárgula (enemies/gargoyle.gd), que voa em círculos sobre o poço de
## buracos e só pousa para atacar, numa das plataformas soltas.

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ########################################",
	"                                        #,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#",
	"                                        #...,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,...#",
	"                                        #...,,,,,,,,,,,,,,,,....,,,,,,,,,,,,...#",
	"                                        #,,,,,,,,,,,,,,,,,,,.Ω..,,,,,,,,,,,,,,,#",
	"                                        #,,,,,,,,,,,,,,,,,,,....,,,,,,,,,,,,,,,#",
	"                                        #,,,,,,,,,,,,,,,,,,,....,,,,,,,,,,,,,,,#",
	"                                        #,,,,,,,....,,,,,,,,,,,,,,,,....,,,,,,,#",
	"                                        #,,,,,,,....,,,,,,,,,,,,,,,,....,,,,,,,#",
	"                                        #########..#############################",
	"                                        #########..#################################################",
	"                                        #,,,,,,,#vv#,,,,,,,##,,,,,,,,,◎,,,,,,,,##,,,,,⇓,,,,⇓,,,,,,,#",
	"                                        #,,,,,,,,..,,,,,,,,##,,,,,,,,,,,,,,,,,,##,,,,,,,,,,,,,,,,,,#",
	"                                        #,,..u.....,,,,,,,,####..,,,,...,,,,,..##..,,,,,,,,,,,,,,,,#",
	"                                        #,,.,,,,,,,,,........qr..,,,,.H.,,,,,......,,,,,,,,,,,,,,,,#",
	"                                        #,,.,,,,,,,,,..x.....qr..,,,,...,,,,,......,,,,,,,,,,......#",
	"                                        #,,.,,,,,,,,,.,,,,,####..,,,,...,,,,,..##..,,,,,,,,,,......#",
	"                                        #,,.....m.....,,,,,##,,,,,,,,,,,,,,,,,,##,,,,,,,,,,,,......#",
	"                                        #,,,,,,,,,,,,,,,,,,##,,,,,,,,,,,,,,,,,,##,,,,,,,,,,,,..y...#",
	"                                        ######################################################..####",
	"##############################################################################################..####",
	"#::::::::::::::::::##,,,,,,,,,,,,,,,,,,##..................##^^^^,,,,,,,,^^^^F^##,,,,,,,,,,,,#nn####",
	"#:#333333333333333###,,,,,,,,,,,,,,,,,,##..#............#..##aaaa,,,,,,,,^^^^^^##,,,,,,,,,,,,#..####",
	"#:#...............###,,,,,,,,,,,,,,,,,###.......,,,,.......##aaaa########ddd#####.,,,,,,,,,,,#..####",
	"#:#,,,,,,,,,,,,...l.......y........y..b.......,,,,,,,,............#######ddd......,,,,,,,,,,,g..####",
	"#:#,,,,,,,,,,,,...l.......,,,,,,......b.......,,,,,,,,............#######.........,,,,,,~;~,,g.;####",
	"#:#.....u.........###,,,,,,,,,,,,,,,,,###.......,,,,.......##..u..#######......##.,,,,,,~~~,,#..####",
	"#:###################,,,,,,,,,,,,,,,,,,##..#.....C......#..##.....#######......##,,,,,,,,,,,,#..####",
	"#::::::::::::::::::##,,,,,,,,,,,,,,,,,,##..................##.....#######......##,,,,,,,,,,,,#oo####",
	"#########::######################################..###########################################..####",
	"#########::#########                    #########..#########                    ##############..####",
	"#::::::::::::::::::#                    #..........#########                    ##############.....#",
	"#::,,,,,,,,,,,,,,::#                    #...################                    ################...#",
	"#::,,,,,,,,,,,,,,B:#                    #...,,,,,,,,,,,,...#                    #...,,,,,#,,,,,,..G#",
	"#::,,,,,,,,,,,,,,::#                    #...,,,,,,,,,,,,...#                    #.).,,#,,,,,,#,,...#",
	"#22#################                    #...,,,,,,,,,,,,...#                    #...,,,,,,#,,,,,.).#",
	"#..#...............#                    #...,,,,,,,,,,,,...#                    #...,,,#,,,,,,#,...#",
	"#hh#..y............#                    ################...#                    #...################",
	"#..................#                    #########..........#                    #..........#########",
	"#########..#########                    #########..#########                    #########..#########",
	"#########..######################################..######################################..#########",
	"#,,,,,,,#ee#,,,,,,,##,,,,,,,,,,,,,,,,,,##,,,,,,,,..,,,,,,,,##..................##.......#..#...#.E.#",
	"#,,,,,,,,..,,,,,,,,##,..._........_...,##,,,,,,,,..,,,,,,,,##..############....##..............#...#",
	"#◎,,,,,..........m.###.,,,,,,,,,,,,,,.###,,,,,,,,..,,,,,,,,##..,,,,,,,,,,,,..####..,,,,,,,,,,..#pp##",
	"#,,,,,,..............f.,,,,,,,,,,,,,,.j.......m................,,,,,D.,,,,,..tt....,,,,,,,,,,......#",
	"#,,,,,,..............f.,,,,,,,,,,,,,,.j............m...........,,,,,..,,,,,..tt....,,,,,,,,,,...m..#",
	"#A.,,,,,,,,,,,,,,..###.,,,,,,,,,,,,,,.###,,,,,,,,..,,,,,,,,##..,,,,,..,,,,,..####..,,,,,,,,,,......#",
	"#..,,,,,,,,,,,,,,..##,..._........_...,##,,,,,,,.?..,,,,,,,##..,,,,,,,,,,,,....##..,,,,,,,,,,..✱...#",
	"#..................##,,,,,,,,,,,,,,,,,,##,,,,,,,.@..,,,,,,,##..,,,,,,,,,,,,....##..................#",
	"####################################################################################################",
]
# gdlint: enable=max-line-length

## A sala do chefe tem duas telas de largura.
const ROOMS := [Rect2i(40, 0, 40, 10)]

## Ferramentas com que o personagem chega: as três primeiras, as melhorias e
## os itens das dungeons 4 e 5.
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

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"2": ChapterMap.Block.LEDGE,
	"3": ChapterMap.Block.LEDGE,
	"a": ChapterMap.Block.TALL_LEDGE,
	"b": ChapterMap.Block.BOARDED,
	"d": ChapterMap.Block.TALL_LEDGE,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"g": ChapterMap.Block.TIMED_GATE,
	"h": ChapterMap.Block.ICE,
	"l": ChapterMap.Block.LOCKED,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.LOCKED,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"q": ChapterMap.Block.FIRE_WALL,
	"r": ChapterMap.Block.EYE_DOOR,
	"t": ChapterMap.Block.THICK_ICE,
	"v": ChapterMap.Block.BOSS_DOOR,
	"j": ChapterMap.Block.SHUTTER,
}

## Levas da arena do anel (1,4), em volta do poço: um inimigo por marcador. O
## sopro da ventarola joga os minions no buraco, e os morcegos voam por cima.
const WAVES := {
	Vector2i(20, 40): ["mmmm", "yuyu"],
}

## Item de cada baú. São 3 chaves para 3 portas trancadas, as orelhas de voo
## no meio, a chave grande na ilha de (3,1) e 3 corações, dois deles
## alcançáveis só voando.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.EARS,
	"D": Item.Id.HEART,
	"E": Item.Id.KEY,
	"F": Item.Id.KEY,
	"G": Item.Id.HEART,
	"H": Item.Id.BOSS_KEY,
}

## Texto da placa de mensagem da entrada.
const MESSAGES := {
	Vector2i(49, 47): "A torre flutua sobre as nuvens. Quem cai num buraco volta machucado.",
}

## Casa do alvo da dungeon, a gárgula, e as ferramentas que ela exige: só se
## chega à plataforma em que ela pousa voando.
const GOAL := "Ω"
const GOAL_TOOLS := [Item.Id.EARS]
