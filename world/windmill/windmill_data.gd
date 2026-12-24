class_name WindmillData
## Dungeon 5, o moinho dos ventos. O mapa traz só a geometria e as vagas de
## bloqueios e de baús, na legenda de ChapterMap. O tipo de cada bloqueio e o
## item de cada baú ficam em tabelas separadas do mapa.
##
## São 16 salas de uma tela, de 20 por 10 casas, numa grade de 5 por 5. O
## personagem chega com a bomba, a chama, a mola, as três melhorias e o osso
## bumerangue (STARTING_TOOLS). O item do moinho é a ventarola, num baú no
## meio da dungeon (sala (1,2)). Antes dela, o caminho pede as ferramentas
## antigas: a bomba na parede rachada do salão, o osso no olho de pedra, a
## mola no estrado da primeira chave e a mola forte no estrado da segunda. A
## parede de fogo do salão e o cata-vento das polias aparecem antes do baú,
## para o jogador voltar a eles.
##
## Depois do baú, o moinho pede a ventarola de formas diferentes: parede de
## fogo logo ao sair do baú (as duas saídas da sala dela), cata-vento numa
## ilha do outro lado de buracos, que só o sopro alcança (polias, cata-ventos
## e sótão), cata-vento atrás de uma parede de fogo (cata-ventos e sótão),
## rastros que enchem de fogo os corredores estreitos (trilhas, moenda,
## cata-ventos e galeria), chão de gelo com ventiladores de sala, em que o
## sopro para trás é a propulsão (eixo, depósito e ventania), e o ventilador
## de sala que leva a bomba até a parede rachada do baú de coração (engrenagem
## leste). Com os mecanismos de sala (2026-12-05): a chave C do depósito fica
## num cercado de grade verde, cuja placa, numa ilha no meio de um poço, só o
## osso liga, e a ventania é uma arena de levas no gelo. O chefe, o
## espantalho de palha em chamas, só apanha com o anel de fogo apagado pelo
## sopro.
##
## Salas: entrada (2,4); salão das mós (2,3), com a chave no estrado; celeiro
## (1,3); engrenagens (3,3), com o olho na ilha de buracos; polias (3,2), com
## a chave no estrado duplo; sala da ventarola (1,2); trilhas (2,2); eixo
## (2,1), com a porta do chefe; moenda (0,2); depósito (0,1), com a chave a
## mais; cata-ventos (1,1); galeria (3,1); engrenagem leste (4,1); ventania
## (4,2); sótão (3,0), com a chave grande; e o espantalho (2,0).
##
## São 3 chaves para 2 portas trancadas: a da sala da ventarola, antes dela,
## e o atalho do eixo para a galeria, depois.

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ########################################",
	"                                        #..................##.K.#..........,,✱,#",
	"                                        #..................##...#..........,,,,#",
	"                                        #..................##ppp#..............#",
	"                                        #.........Ψ........##..................#",
	"                                        #..................##..................#",
	"                                        #..................##....#h#...........#",
	"                                        #..................##....#✱#...........#",
	"                                        #..................##....###...........#",
	"                                        #########..##################..#########",
	"#################################################..##################..#############################",
	"#...#..............##.✱#............,,✱##.......#aa#.......##.......#ff#.......##.....#.E.#........#",
	"#.C.#.......~~~~..⇐##..#............,,,##....⇓........⇓....##..................##.....#...#........#",
	"#;..#....#..~~~~...##bb#..............###..~~~~~~~~~~~~~..###..######..######..##.....##9##........#",
	"#...#...,,,.~~~~......................p....~~~~~~~~~~~~~..7....######..######......................#",
	"##gg#..#,;,.~~~~......................p....~~~~~~~~~~~~~..7....######..######......................#",
	"#.......,,,.~~~~...##.................###..~~~~~~~~~~~~~..###..######..######..##..................#",
	"#...........~~~~...##.......)..........##..~~~~~~~~~~~~~...##..######..######..##.....m............#",
	"#..................##..................##...m..........u...##....)........)....##.......⇑..........#",
	"#########..######################################..######################################..#########",
	"#########..######################################..######################################..#########",
	"#.......#88#.......##..................##.......#pp#.......##^B^^^#.........,,✱##..._...#oo#..._...#",
	"#..................##..................##.✱................##^^^^^#.........,,,##..~~~~~~~~~~~~~~..#",
	"#...)..............###................###..##############..##ttttt#...........####.~~~~~~~~~~~~~~..#",
	"#....................6.......F........5....##############..##ttttt#...........p..o.~~~~~~~~~~~~~~.⇐#",
	"#....................6................5....##############..##.................p..o.~~~~~~~~~~~~~~..#",
	"##d##..............###................###..##############..##.................####.~~~~~~~~~~~~~~..#",
	"#.D.#..........)...##..................##..)............)..##....i.........y...##..~~~~~~~~~~~~~~..#",
	"#...#..............##..................##..................##..................##...._........._...#",
	"#############################..##################..##################..#############################",
	"                    #########..##################..##################..#########",
	"                    #H.#....#44#.......##:A:::#.#11#.......##.......#ee#.......#",
	"                    #..#...............##:::::#............##..................#",
	"                    #33#...............##vvvvv#...........###....x.............#",
	"                    #.....................................2....................#",
	"                    #.....................................2.............,,,,,..#",
	"                    #.............m....##.................###...........,,◎,,..#",
	"                    #....s.............##..u...............##...........,,,,,..#",
	"                    #..................##..............m...##.....m............#",
	"                    #############################..#############################",
	"                                        #########..#########",
	"                                        #..................#",
	"                                        #..m............m..#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #.........@........#",
	"                                        #..................#",
	"                                        ####################",
]
# gdlint: enable=max-line-length

## Ferramentas com que o personagem chega: as três ferramentas, as três
## melhorias e o osso bumerangue, da dungeon 4.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.STRONG_BOMB,
	Item.Id.STRONG_FIRE,
	Item.Id.STRONG_SPRING,
	Item.Id.BOOMERANG,
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.FIRE_WALL,
	"2": ChapterMap.Block.CRACKED,
	"3": ChapterMap.Block.ICE,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.FIRE_WALL,
	"6": ChapterMap.Block.FIRE_WALL,
	"7": ChapterMap.Block.LOCKED,
	"8": ChapterMap.Block.FIRE_WALL,
	"9": ChapterMap.Block.CRACKED,
	"a": ChapterMap.Block.BOSS_DOOR,
	"b": ChapterMap.Block.FIRE_WALL,
	"d": ChapterMap.Block.BOARDED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"h": ChapterMap.Block.FIRE_WALL,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"t": ChapterMap.Block.TALL_LEDGE,
	"v": ChapterMap.Block.LEDGE,
	"g": ChapterMap.Block.TIMED_GATE,
	"o": ChapterMap.Block.SHUTTER,
}

## Levas da arena da ventania (4,2), no chão de gelo: um inimigo por marcador.
## Os inimigos são leves, e o sopro da ventarola os empurra pelo gelo.
const WAVES := {
	Vector2i(80, 20): ["mumu", "iuiu"],
}

## Item de cada baú. A ventarola no meio, três chaves para duas portas, a
## chave grande no sótão e três corações.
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

## Casa do alvo, o espantalho, e as ferramentas que ele exige: só a ventarola
## apaga o anel de fogo dele. Só tools/check_chapter.py lê isto.
const GOAL := "Ψ"
const GOAL_TOOLS := [Item.Id.FAN, Item.Id.BOSS_KEY]
