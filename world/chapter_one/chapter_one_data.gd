class_name ChapterOneData
## Dados do capítulo 1, a dungeon grande (o antigo capítulo 2, renumerado em
## 2026-11-06, quando o antigo capítulo 1 virou o tutorial). O mapa traz só a geometria e as vagas
## de bloqueios e de baús, na legenda de ChapterMap. O tipo de cada bloqueio e
## o item de cada baú ficam em tabelas separadas do mapa.
##
## São 17 salas de uma tela, de 20 por 10 casas, numa grade de 5 por 5. Além
## das 3 ferramentas, a dungeon tem chaves pequenas, que abrem as portas
## trancadas e se gastam, e a chave grande, que abre a porta do chefe. Como no
## tutorial, cada bloqueio de porta fica uma casa para dentro da sala, num
## nicho.
##
## Mecanismos de sala (2026-12-05): na sala (0,2), a chave P fica atrás de
## duas barreiras de cristal em série. A laranja começa aberta e leva a um
## cristal que abre a azul da chave (e fecha a laranja). O cristal de fora
## só troca as duas de volta, e o que fica ao lado da chave é a saída de quem
## for trancado lá dentro. Na galeria oeste (1,4), o coração B fica atrás da
## porta amarela de três tochas de 4 s, em cantos que não se acertam de um
## lugar só. No corredor do meio da antessala (2,1), um rastro deixa fogo no
## chão antes do chefe.

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ####################",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #........&.........#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #..................#",
	"                                        #########..#########",
	"                                        #########..#############################",
	"                                        #..................#####################",
	"                                        #....m........m....#####################",
	"                                        #########hh################::::::#######",
	"                                        #..................########::N:::#######",
	"                                        #...i..........i...########::::::#######",
	"                                        #########jj################::::::#######",
	"                                        #........).........########::::::#######",
	"                                        #..................########::::::#######",
	"                                        #########..##################::#########",
	"#################################################..##################::#############################",
	"#.P.....#..........##::::::::L:::::::::##.......#ff#.......##::::::::::::::::::#####################",
	"#.......#..........##::::::::::::::::::##..#............#..##::::::::::::::::::#######.......#######",
	"#...!...#....!.....##gggggggggggggggggg###.................###dddddddddddddddd########...J...#######",
	"#.......l.....m....##....................e........K..........a................b..............#######",
	"#.......l..........##....................e...................a..I.............b..............#######",
	"##########nn#########...u..........m...###.m............m..###.............i..########.......#######",
	"#..................##.........y........##..#............#..##......m...........#######.......#######",
	"#...!..............##..................##..................##..................#####################",
	"#########..##########################################################..#############################",
	"#########..##########################################################..#############################",
	"#..................##..................##.....#F:::::#.....##.......#88#.......##..................#",
	"#..................##..#....#..#....#..##.....#::::::#.....##..................##..........#####...#",
	"#.....##....##.....###.................##.....#666666#....###...i..........i...##..........#H..#...#",
	"#.....#O....m#.......9.........u..........................7................................#...#...#",
	"#.....#......#.......9....................................7..........G..............u......#kkk#...#",
	"#.....##....##.....###.................##.E.......m.......###.........x........##..................#",
	"#...........x......##..#....#..#....#..##....m.........m...##..##..........##..##...=...0..m.......#",
	"#..................##..................##..................##..##..........##..##..................#",
	"#############################..##################..#################################################",
	"                    #########..##################..#################################################",
	"                    #/......#33#.......##.......#11#.......##..................#####################",
	"                    #..###.............##..#............#..##.##....##....##...#####################",
	"                    #..#B#.......u.....##.................###.................############....######",
	"                    #..#.#................................4..........m........5...........D...######",
	"                    #..#2#.....................A..........4.............m.....5...............######",
	"                    #..................##..m...........m..###.................############....######",
	"                    #..................##..#............#..##.##....C#....##...#####################",
	"                    #/................/##.........@........##........#.........#####################",
	"                    ################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.TORCH_DOOR,
	"3": ChapterMap.Block.ICE,
	"4": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.CRACKED,
	"6": ChapterMap.Block.LEDGE,
	"7": ChapterMap.Block.LOCKED,
	"8": ChapterMap.Block.ICE,
	"9": ChapterMap.Block.LOCKED,
	"a": ChapterMap.Block.LOCKED,
	"b": ChapterMap.Block.CRACKED,
	"d": ChapterMap.Block.LEDGE,
	"e": ChapterMap.Block.LOCKED,
	"f": ChapterMap.Block.BOSS_DOOR,
	"g": ChapterMap.Block.LEDGE,
	"h": ChapterMap.Block.CRACKED,
	"j": ChapterMap.Block.ICE,
	"k": ChapterMap.Block.GATE,
	"l": ChapterMap.Block.BARRIER,
	"n": ChapterMap.Block.BARRIER_ALT,
}

## Item de cada baú: chave, bomba, chama, mola e a chave grande, nessa ordem.
## Cada bloqueio aparece antes da ferramenta que o resolve.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.BOMB,
	"D": Item.Id.HEART,
	"E": Item.Id.KEY,
	"F": Item.Id.HEART,
	"G": Item.Id.FIRE,
	"H": Item.Id.KEY,
	"I": Item.Id.KEY,
	"J": Item.Id.HEART,
	"K": Item.Id.SPRING,
	"L": Item.Id.BOSS_KEY,
	"N": Item.Id.KEY,
	"O": Item.Id.HEART,
	"P": Item.Id.KEY,
}

## Casa do alvo do capítulo, a sentinela, e as ferramentas que ela exige: a
## bomba abre a armadura, a chama derrete o núcleo e a mola escapa das ondas.
## Só tools/check_chapter.py lê isto.
const GOAL := "&"
const GOAL_TOOLS := [Item.Id.BOMB, Item.Id.FIRE, Item.Id.SPRING]
