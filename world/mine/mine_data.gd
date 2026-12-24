class_name MineData
## Dungeon 7, a Mina Funda, de 2026-12-04: 16 salas de uma tela, de 20 por 10
## casas, numa grade de 5 por 5. É o capítulo 7 do mundo desde o mesmo dia
## (antes, a dungeon de teste -11 do menu de título). O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## O Giorgino chega com a bomba, a chama, a mola, as três melhorias, o osso
## bumerangue, a ventarola e as orelhas de voo (STARTING_TOOLS). O item da
## dungeon é a guia retrátil, no baú L, numa ilha no meio de um poço da
## galeria central (2,2), que só as orelhas alcançam.
##
## Antes da guia, a mina usa os itens anteriores: a parede rachada da entrada
## (bomba), a parede de fogo do leste (ventarola), o degrau das escoras
## (mola) com a chave A, o gelo da fornalha (chama), o degrau duplo com um
## coração (mola forte), o gelo grosso da forja (chama forte), o olho de pedra
## no poço do salão (osso) e os cata-ventos (ventarola). A chave A abre a
## porta da galeria da guia.
##
## Depois da guia, ela é exigida de cinco formas, além do chefe:
## 1. O poço do vento (3,2): um ventilador de ventilação sopra sobre uma
##    faixa de buraco entre paredes. As orelhas não vencem o vento, e a guia
##    puxa o Giorgino até a estaca do outro lado. Na ventilação (4,2) fica a
##    chave C.
## 2. O bloco encostado (4,3): o bloco pesado está colado na parede, sem
##    chão atrás para empurrar. Só a guia o puxa de volta ao trilho. A grade
##    leva de volta ao salão.
## 3. A corrida (1,2): placa de tempo do lado de quem lança, grade verde no
##    meio do buraco ventado e a estaca do outro lado. Pisa-se na placa e
##    lança-se a guia antes que a grade feche. Do outro lado, o depósito (0,2)
##    guarda a chave grande atrás da parede com tábua (bomba forte). Quem pula
##    o poço com a mola forte, sem a guia, acha lá outra placa para voltar.
## 4. A escadaria de estacas (0,1): dois puxões seguidos, em ziguezague, cada
##    um sobre um buraco ventado, até a encruzilhada (1,1), que leva de volta
##    à corrida e, pela porta da chave C, à antessala (2,1) e ao chefe.
## 5. A ventilação (4,2): as duas tochas da porta amarela do cercado da chave
##    C ficam dos dois lados de um poço, e só o puxão da guia leva de uma à
##    outra antes que a primeira apague.
## A encruzilhada (1,1) é uma arena de levas em volta de um poço, e a guia
## traz os inimigos leves. Pelo caminho há morcegos e minions para puxar com a
## guia, alguns perto dos buracos.
##
## O chefe é a toupeira gigante de broca (enemies/drill_mole.gd), na sala
## (2,0), com um fosso de buraco junto das paredes. Ela se enterra, sai do
## chão com a broca e se agarra à parede, fora do alcance da espada. A guia
## presa no capacete a arranca para o meio da sala, tonta, e aí a espada fere.
##
## Salas: entrada (2,4), escoras (1,4), forja (1,3), salão do poço (2,3),
## cata-ventos (3,3), fornalha (3,4), galeria da guia (2,2), poço do vento
## (3,2), ventilação (4,2), bloco encostado (4,3), corrida (1,2), depósito
## (0,2), escadaria de estacas (0,1), encruzilhada (1,1), antessala (2,1) e a
## toupeira (2,0).
##
## Confira com: python3 tools/check_chapter.py world/mine/mine_data.gd

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ####################                                        ",
	"                                        #,,,,,,,,,,,,,,,,,,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #,.......Ⓣ........,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #,................,#                                        ",
	"                                        #########..#########                                        ",
	"#################################################..#########                                        ",
	"#########..........##..................##.......#oo#.......#                                        ",
	"#######⇐#..........##..._.........._...##..................#                                        ",
	"#..,,,,.+.....y....###......,,,,......###..................#                                        ",
	"#.#####..............p......,,,,......n....................#                                        ",
	"#.#####..............p......,,,,......n....................#                                        ",
	"#.##⇒#################......,,,,......###..................#                                        ",
	"#..+.,,,...........##..._.........._...##....x........x....#                                        ",
	"#....###...........##............#pp#..##..................#                                        ",
	"#########..#######################..########################                                        ",
	"#########..#######################..################################################################",
	"#.............#G#..##....#####.........##..................##......#...........##.C.#.......,,,,...#",
	"#..,,,,,,.....#.#..##....#####.........##.....,,,,,,,,.....##.?....#.......y...##...#....../#,,,../#",
	"#..,,,,,,.....#v#..##....#####.........##.....,,,L.,,,.....##......#...........###qq#.......,,,,...#",
	"#........................⇒#####...............,,,..,,,.+...........#........................,,,,...#",
	"#.......................+.,,,k................,,,,,,,,.............####⇐#...................,,,,..+#",
	"#....m.......m.....##.....####.........##.....,,,,,,,,.....##......,,,,.+......##.........+.,,,,...#",
	"#..................##...;#####.....;...##..y...........y...##..m...####........##....s......,,,,...#",
	"#.........u........##....#####..?......##..................##......#.......y...##...........,,,,...#",
	"#################################################..######################################..#########",
	"                    #############################..######################################..#########",
	"                    #B.#...............##.......#dd#.......##...✱..........#D..##..?...............#",
	"                    #..#...............##..................##..............#...##..................#",
	"                    #bb#...............##.......,,,,......###..............#hh####.................#",
	"                    #bb#........................,◎,,......e......................g.......=........0#",
	"                    #...........................,,,,......e......................g.................#",
	"                    #..................##.......,,,,......###..................###.................#",
	"                    #.....u.......x....##..................##...✱......u.......##....m.......m.....#",
	"                    #..................##...m..........m...##..................##..................#",
	"                    #########..##################..##################..#############################",
	"                    #########..##################..##################..#########                    ",
	"                    #::::::#...........##.......#11#.......##.......#jj#^^^E^^^#                    ",
	"                    #::A:::#...........##..................##..........#^^^^^^^#                    ",
	"                    #::::::#...........##.................###..........#fffffff#                    ",
	"                    #aaaaaa#..............................2............#fffffff#                    ",
	"                    #.....................................2....................#                    ",
	"                    #..................##.................###..................#                    ",
	"                    #....y.......m.....##...m.....@....m...##....m.......y.....#                    ",
	"                    #..................##..........?.......##..................#                    ",
	"                    ############################################################                    ",
]
# gdlint: enable=max-line-length

## Ferramentas com que o personagem chega, das dungeons anteriores.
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

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.FIRE_WALL,
	"a": ChapterMap.Block.LEDGE,
	"b": ChapterMap.Block.THICK_ICE,
	"d": ChapterMap.Block.LOCKED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.GATE,
	"h": ChapterMap.Block.PINWHEEL_DOOR,
	"j": ChapterMap.Block.ICE,
	"k": ChapterMap.Block.TIMED_GATE,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.BOSS_DOOR,
	"v": ChapterMap.Block.BOARDED,
	"p": ChapterMap.Block.SHUTTER,
	"q": ChapterMap.Block.TORCH_DOOR,
}

## Ferramentas que uma vaga exige além da regra do tipo dela. Na ventilação
## (4,2), as duas tochas ficam dos dois lados do poço, e só o puxão da guia
## leva o Giorgino de uma à outra antes que a primeira apague.
const SLOT_TOOLS := {
	"q": [Item.Id.LEASH],
}

## Levas da arena da encruzilhada (1,1), em volta do poço: um inimigo por
## marcador. A guia traz os minions e os morcegos para a espada.
const WAVES := {
	Vector2i(20, 10): ["mmmm", "ymym"],
}

## Item de cada baú. A chave A, no alto das escoras, abre a porta da galeria
## da guia. A chave C, na ventilação, depois do poço do vento, abre a porta
## da encruzilhada para a antessala. A chave grande G fica no depósito, depois
## da corrida. Os corações: B atrás do gelo grosso da forja, D atrás da porta
## dos cata-ventos e E no alto do degrau duplo da fornalha.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.KEY,
	"D": Item.Id.HEART,
	"E": Item.Id.HEART,
	"G": Item.Id.BOSS_KEY,
	"L": Item.Id.LEASH,
}

## Casa do alvo, a toupeira, e as ferramentas que ela exige: a guia, que a
## arranca da parede. Só tools/check_chapter.py lê isto.
const GOAL := "Ⓣ"
const GOAL_TOOLS := [Item.Id.LEASH]

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(51, 48): "Mina Funda. As galerias desabaram, e no fundo cava a toupeira de broca.",
	Vector2i(62, 22): "O vento da ventilação derruba quem voa. A guia puxa mais forte que ele.",
	Vector2i(83, 31): "Bloco colado na parede não se empurra. A guia o puxa de volta ao trilho.",
	Vector2i(32, 28): "Pise na placa e lance a guia antes que a grade verde feche.",
}
