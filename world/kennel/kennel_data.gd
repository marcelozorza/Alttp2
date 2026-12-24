class_name KennelData
## Dungeon 4: o canil abandonado, a dungeon do osso bumerangue. O mapa traz só
## a geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap. O
## tipo de cada bloqueio e o item de cada baú ficam em tabelas separadas do
## mapa.
##
## São 16 salas de uma tela, de 20 por 10 casas, numa grade de 5 por 5. O
## Giorgino chega com a bomba, a chama, a mola, a chama forte e a mola forte
## (STARTING_TOOLS), e a bomba forte está no baú da sala dos lobos. Antes do
## osso, o canil pede essas ferramentas: parede rachada, gelo, degrau, gelo
## grosso e degrau duplo, que guardam as duas chaves da porta trancada do
## canil central. A parede com tábua do depósito, com um coração, abre com a
## bomba forte. O osso fica no
## meio, no alto do degrau do canil central (2,2), e dali em diante cada sala
## o pede de um jeito:
##
## - canil central (2,2): o olho do outro lado do buraco abre a porta norte;
## - pátio das tochas (2,1): a chama acende a tocha da boca do corredor, e o
##   osso, por cima dela, leva o fogo às duas tochas do fundo;
## - sala dos cristais (1,1): dois cristais no fundo de corredores, atrás de
##   uma tocha que apara a bola de fogo. Cada um troca as barreiras e muda o
##   caminho até o canil dos fundos (0,1), com a terceira chave;
## - jaula do olho (3,1): um olho do outro lado do buraco e outro numa jaula,
##   atrás da grade que o bloco pesado abre;
## - arena dos lobos (4,1): duas levas, e o osso atordoa;
## - torre (3,0), atrás da segunda porta trancada: o cristal atrás da barreira
##   laranja abre a barreira azul do baú da chave grande, e outro ao lado do baú
##   é a saída de quem for trancado lá dentro;
## - o cão de guarda (2,0): só o osso na cara, durante a investida, o derruba;
## - canil dos fundos (0,1): a chave F fica num cercado de grade verde, e a
##   placa, numa ilha no meio de um poço, que só o osso liga de longe;
## - depósito (0,2): três tochas em L. A chama acende a do canto, e o osso em
##   brasa, lançado duas vezes por cima dela, acende as do fundo dos dois
##   corredores antes que ela apague. A porta amarela abre o cercado do
##   coração C.
##
## A bola de fogo para na primeira coisa sólida, e a tocha é sólida para ela.
## O osso passa por cima da tocha. Por isso os cristais e as tochas do fundo
## ficam em corredores de uma casa de largura, com uma tocha na boca: a chama
## não chega, o osso chega.
##
## Salas: entrada (2,4); canis oeste (1,3), com a chave no alto do degrau,
## pátio (2,3) e canis leste (3,3); depósito (0,2), comedouro (1,2), canil
## central (2,2), canil alto (3,2), com a chave no degrau duplo, e sala dos
## lobos (4,2); canil dos fundos (0,1), sala dos cristais (1,1), pátio das
## tochas (2,1), jaula do olho (3,1) e arena dos lobos (4,1); o cão de guarda
## (2,0) e a torre (3,0).

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ########################################",
	"                                        #..................##..#!#.......#..I.!#",
	"                                        #..................##..#,#.......#.....#",
	"                                        #..................##..#n#.......##ll###",
	"                                        #.........Ç........##..#,#.............#",
	"                                        #..................##..#/#.............#",
	"                                        #..................##..................#",
	"                                        #..................##.......m....m.....#",
	"                                        #..................##..................#",
	"                                        #########..##################..#########",
	"#################################################..##################..#############################",
	"#.F.#..............##.........#...#!#..##.......#jj#..#/#..##.......#88#..,,,◎###..................#",
	"#...#....,,,,,.....##.........#...#,#..##.............#,#..##.............,,,,,##....._......_.....#",
	"#...g....,,,,,.....###........#...#,#..###............#/#..##.............,,,,####.................#",
	"#.;.g....,,;,,.......n........l...#/#....k............#,#.....................h..p.................#",
	"#...#....,,,,,.......n........l..........k............#/#.....................h..p..............H..#",
	"#####....,,,,,.....###..#/#...#........###.................###r##.............####.................#",
	"#.....y.......y....##...#,#...#....y...##....y.............##,,,#...=...0......##....._......_.....#",
	"#..................##...#!#...#........##..................##,◎,#..............##..................#",
	"#################################################..#################################################",
	"#################################################..#################################################",
	"#..C...#/#.........##..#..#..#..#..#...##◎,,,,,,#hh#:::B:::##^^^D^^^#..........##..................#",
	"#......#,#.........##..#..#..#..#..#...##,,,,,,,#..#:::::::##^^^^^^^#..........##...............E..#",
	"###kk###,#.........###.................##,,,,,,,#..#9999999##7777777#.....u....##..................#",
	"#......#,#####.......5.................##..................##7777777#.....................u........#",
	"#......./,,,/#.......5.........x.......##..................##......................................#",
	"#........#####.....###.................##....m........m....##..................##....x.............#",
	"#.....y............##....m.......m.....##..................##.......m..........##..................#",
	"#...........u......##..................##..................##..................##..................#",
	"#############################..##################..##################..#############################",
	"                    #########..##################..##################..#########",
	"                    #:::A:::#..........##.......#33#.......##.......#66#.......#",
	"                    #:::::::#..........##..................##.......#66#.......#",
	"                    #4444444#.....y....###.....m......m...###..................#",
	"                    #....................1................2....................#",
	"                    #....................1................2............x.......#",
	"                    #.....m.......u....###................###..................#",
	"                    #..................##....x........y....##.....y.......m....#",
	"                    #..................##..................##..................#",
	"                    #############################..#############################",
	"                                        #########..#########",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #.........@........#",
	"                                        #..................#",
	"                                        ####################",
]
# gdlint: enable=max-line-length

## Ferramentas com que o personagem chega: as três dos capítulos anteriores e
## as melhorias da chama e da mola. A bomba forte fica no baú E, na sala dos
## lobos, desde que o canil virou o capítulo 4 (2026-12-04): nenhum capítulo
## antes dele a dava, e a parede de tábua do depósito é o uso dela.
const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.STRONG_FIRE,
	Item.Id.STRONG_SPRING,
]

## Tipo de cada vaga de bloqueio do mapa. As portas do olho, as barreiras e a
## porta das tochas são portas de mecanismo: o mesmo caractere serve a uma
## porta em cada sala.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.ICE,
	"3": ChapterMap.Block.LOCKED,
	"4": ChapterMap.Block.LEDGE,
	"5": ChapterMap.Block.BOARDED,
	"6": ChapterMap.Block.THICK_ICE,
	"7": ChapterMap.Block.TALL_LEDGE,
	"8": ChapterMap.Block.LOCKED,
	"9": ChapterMap.Block.LEDGE,
	"h": ChapterMap.Block.EYE_DOOR,
	"j": ChapterMap.Block.BOSS_DOOR,
	"k": ChapterMap.Block.TORCH_DOOR,
	"l": ChapterMap.Block.BARRIER,
	"n": ChapterMap.Block.BARRIER_ALT,
	"p": ChapterMap.Block.SHUTTER,
	"r": ChapterMap.Block.GATE,
	"g": ChapterMap.Block.TIMED_GATE,
}

## Ferramentas que uma vaga exige além da regra do tipo dela. As tochas da
## porta amarela, no pátio das tochas e no depósito, ficam no fundo de
## corredores atrás de outra tocha: só o osso em brasa chega a elas, então a
## porta pede o osso além da chama.
const SLOT_TOOLS := {
	"k": [Item.Id.BOOMERANG],
}

## Item de cada baú. São 3 chaves para 2 portas trancadas, o osso bumerangue
## no canil central, a bomba forte na sala dos lobos, a chave grande na torre
## e 2 corações.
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

## Levas da arena dos lobos, pela tela: um inimigo por marcador.
const WAVES := {
	Vector2i(80, 10): ["uu", "mumu"],
}

## Casa do alvo, o cão de guarda, e o que ele exige: o osso bumerangue, que o
## derruba. Só tools/check_chapter.py e a lógica das seeds leem isto.
const GOAL := "Ç"
const GOAL_TOOLS := [Item.Id.BOOMERANG]
