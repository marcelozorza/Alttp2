class_name SkyTowerData
## Dados da dungeon 6, a torre suspensa, a dungeon das orelhas de voo. O mapa traz só a
## geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeita do zero em 2026-12-24 ("Quatro andares, um poço só") e redesenhada sala por
## sala no mesmo dia. Os quatro andares têm a mesma medida, e o poço, o mesmo lugar neles e
## no térreo: a escada sai no mesmo ponto do andar seguinte, e quem cai por um chão que
## se vê lá embaixo (▽) chega ao ponto de baixo, sem ferir (DROPS). O outro buraco dá nas
## nuvens, e fere. O que leva ao andar de baixo fica sempre em chão firme: os do meio do poço
## ficam em ilhas, a que se voa com as orelhas (Marcelo, 2026-12-27).
##
## O Giorgino chega com as ferramentas das dungeons 1 a 5 (STARTING_TOOLS).
##
## - A chaminé: a torrinha sem porta que se vê em todos os andares, no mesmo canto do poço.
##   Do alto do andar 4 se cai dentro dela, e cada andar tem um buraco ao lado de onde se
##   pousa, até o térreo. A chave G está no fundo.
## - Térreo: a ponte sobre o poço e o jardim do coração D, onde só se cai do andar 1.
## - Andar 1: a volta inteira do poço, até a beira de onde se acerta o guizo roxo que abre a
##   escada. A chave E fica no corredor do sul, por onde se passa para chegar lá. A chave A
##   fica num cercado em que se cai do andar 2.
## - Andar 2: a outra volta, com dois cata-ventos, um de cada beira. A ilha das orelhas
##   fica à vista desde a chegada, longe demais para o pulo. Nada atira nem voa até ela:
##   o item novo se pega com calma, com tempo de o pôr num botão (Marcelo, 2026-12-26).
## - Andar 3: um trampolim sobre o poço, com o buraco que cai na ilha das orelhas. Com
##   elas se voa para o oeste. A escada pede duas tochas acesas num voo só. As colunas
##   guardam um coração, e a ilha do poço dá no cercado do outro, no andar 2.
## - Andar 4: tudo se faz voando. As duas portas trancadas ficam em fila, com os ventos no
##   meio, e a segunda dá no buraco que cai na chave grande, no andar 3. A porta do chefe
##   fica na varanda do meio.
## - Duas salas a leste do 2º andar, cada uma com uma parede rachada que se abre com a bomba:
##   o coração I ao norte e o J ao sul. Nasceram com ventiladores e a bomba soprada pelo leque
##   (2027-01-01), e Marcelo mandou tirar: "Esquece ventilador junto com bomba". Ele vai
##   pensar no que pôr no lugar (2027-01-02).

# gdlint: disable=max-line-length
const MAP := [
	"                                        ######################################################      ",
	"                                        #,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#      ",
	"                                        #,,......,,,,,,,,,,,,,,,,,......,,,,,,,,,,,,,,......,#      ",
	"                                        #,,......,,,,,,,,,,,,,,,,,......,,,,,,,,,,,,,,......,#      ",
	"                                        #,,......,,,,,,,,,,,,,,,,,..Ω...,,,,,,,,,,,,,,......,#      ",
	"                                        #,,......,,,,,........,,,,......,,,,......,,,,......,#      ",
	"                                        #,,,,,,,,,,,,,........,,,,,,,,,,,,,,......,,,,,,,,,,,#      ",
	"                                        #,,,,,,,,,,,,,........,,,,,,,,,,,,,,......,,,,,,,,,,,#      ",
	"                                        #,,,,,,,,,,,,,........,,,,,,,,,,,,,,......,,,,,,,,,,,#      ",
	"                                        #################..###################################      ",
	"#########################################################..#####################                    ",
	"#....③③...#,,,,,,,,,....,,,,.....②②....##....③③..,,,⇓,,##vv##,,,⇓,,,..........c#####################",
	"#....③③...#,,,,,,,,,.▽▽.,,,,.?...②②....##....③③..,,,,,,......,,,,,,,...........##.....,,,⇓,,,,.....#",
	"#.........#,,,,,,,,,.▽▽.,,,,...........##........,,,,,,......,,,,,,,..........###.....,,,,,,,,.....#",
	"#.........#,,,,,,,,,....,,,,...........##........,,,,,,......,,,,,,,..........2.......,,,,,,,,.....#",
	"#.........#,,,,,,,,,,,,,,,,,..m.......m##........,,,,,,......,,,,,,,..........2.......,,,,,,,,..s..#",
	"####tt#####,,,,,,,,,,,,,,,,,#####..######,,,,,,,,,,,,,,,,,,,,,,,,,,,..........###.....,,,,,,,,.....#",
	"#.....,,,,,,,,,,,,,,,,,,,,,,...........##,,,,,,,,,,,,,,,,,,,,,,,,,,,,,.........######,,,,,,,,,,,,..#",
	"#.....,,,###,,,,,,,,,,######...........##,,,,,,,,,,,,,,,,,,,,,....,,,,......y..##,,,,,,,,,,,,,,,,,,#",
	"#.....,,,#/#,,,,,,,,,,#....#....,,,,...##....,,,,,,,,,,,,,,,,,.▽▽.,,#############,,,,,,,,,,,,,,,,,,#",
	"#.....,,,...,,,,....,,#..▽▽#....,,,,...##.▽▽.,,,,,,,,,,,,,,,,,.▽▽.,,#..........##,,,,,,,,,,,,,,,,,,#",
	"#.....,,,...,,,,.▽▽.,,#..▽▽#....,,,,...##.▽▽.,,,,,,,,,,,,,,,,,....,,#..........##....,,,,,##,,,,...#",
	"#.....,,,,,,,,,,.▽▽.,,######..x........##....,,,,,,,,,,,....,,,,,,,,#..,,,,...###....,,,,,##,,,,...#",
	"#..u..,,,,,,,,,,.......................##,,,,,,,,,,,,,,,.▽▽.,,,,,,,,#..,,,,...3......⇒,,,,,,,,,,...#",
	"#...,,,,,,,,,,,,......y.....#####gg######,,,,,,,,,,,,,,,.▽▽.,,,,,,,,#..,,,,...3......⇒,,,,,,,,,,...#",
	"#...,,,,,,,,,,,,,,,,,,,,,,,,#.......,,,##,,,,,,,,,,,,,,,....,,,,,,,,#.........###....,,,,,,,,,,,...#",
	"#...,,,,,,,,,,,,,,,,,,,,,,,,#..H....,,,##,,,,,,,...,,,,,,,,,,,...,,,#..........#####################",
	"#.....,,,,,,,,,,,,..##..##..#.......,,,##,,,,,,,.s.,,,,,,,,,,,.s.,,,#....▽▽....#                    ",
	"#.z...,,,,,...,,,,..##u.##..#..........##,,,,,,,y..,,,,,,,,,,,..y,,,#....▽▽....#####################",
	"#.....,,,,,...,,,,..........#.;.....x..##,,,,,,,,,,,,,,,,,,,,,,,,,,,#..u....u..##########I##########",
	"#.....,,,,,#/#,,,,....s.....#..........##,,,,,,,,,,,,,,,,,,,,,,,,,,,#..........#########...#########",
	"##..####################..###############################################################5##########",
	"##..####################..##########    #########################################,,,............,,,#",
	"#....,,,,##,,,,,,,##,,,,...........#    #....①①....,,,,,,#.....◎#,,,#....②②....##,,,............,,,#",
	"#....,,,,##,,,,,,,##,,,,...........#    #....①①....,,,,,,#.B....#,,,#....②②....##,,,............,,,#",
	"#....,,,,##,,,,,,,,,,,,,,....##....#    #..........,,,,,,#......#,,,#..........##,,,............,,,#",
	"#....,,,,##,,...,,,,,,,,,....##....#    #.##.......,,,,,,###ee###,,,#..........##..................#",
	"#....,,,,##,,.).,,##,,,,,..........#    #.##....m..,,,,,,,,.m..,,,,,#........s.##..................#",
	"#....,,,,##,,...,,##,,,,,...x......#    #......,,,,,,,,,,,,,,,,,,,,,#####11######..................#",
	"#....,,,,,,,,,,,,,##,,,,,..........#    #..,,..,,,,,,,,,,,,,,,,,,,,,...............................#",
	"#....,,,,,,,,,,,,,##,,,,,....##....#    #..,,..,,,,,,,,,,,,,,,######..............................c#",
	"#....,,,,##,,.F.,,##,,,,,....##....#    #..,,..,,,,,,,,,,,,,,,#....#......u....#####################",
	"#....,,,,##,,...,,##,,,,,..........#    #......,,,,,,,,,.C..,,#▽▽..#...........#####################",
	"####################################    #......,,,,,,,,,.?..,,#▽▽..#...,,,,....##########J##########",
	"#########################################.y........,,,,,....,,######...,,,,....#########...#########",
	"#....①①....#.......④④.......#::::::::::##..........,,✱,,,,,,,,,,,,,,...,,,,..x.##########6##########",
	"#....①①....#...y...④④.......#::::s:::::##.▽▽.......,,,,,,,,,,,,✱,,,,...,,,,........................#",
	"#..........#....m......m....#hhhhhhhhhh##.▽▽..m....,,,,,,,,,,,,,,,,#...............................#",
	"#..........e................f..........##..........,,,,,,,,,,,,,,,,#.....y.....##..................#",
	"#..........e................f..........##..........................#...........##..................#",
	"#####ee#####,,,,,,,,,,,,,,,,#####..######....##.......)......m.....p....##.....##,,,............,,,#",
	"#..........,,,,,,,,,,,,,,,,,...........##....##....,,,,,,.......m..p....##.....##,,,,,,,,,,,,,,,,,,#",
	"#..........,,,,##,,,,,######...........##..........,,,,,,.........c#...........##,,,,,,,,,,,,,,,,,,#",
	"#..........,,,,,#,,,,,#G...#..▽▽..?....#############################################################",
	"#..........,,,,◎#,,,,,#..▽▽#..▽▽.......#    ############################                            ",
	"#######....,,,,##,,,,,#..▽▽#...........#    #............④④............#                            ",
	"#.....#....,,,,,,,,,,,######....,,,,...#    #..##........④④........##..#                            ",
	"#..A..g....,,,,,,.s.,,,,,,,,..u.,,,,...#    #..##..................##..#                            ",
	"#.....g....,,,,,,,,,,,,,,,,,....,,,,.z.#    #......m............m......#                            ",
	"#....;#....,,,,,,,,,,,,,,,,,....,,,,...#    #.....................######                            ",
	"#######.u..,,,,,,,,,,,,,,,,,....,,,,...#    #...,,,,,,,,....,,,,,,#....#                            ",
	"#......................................#    #...,,,,,,,,....,,,,,,#..D.#                            ",
	"#...##.....,,,,...E..,,,,,........##...#    #...,,,,,,,,....,,....#....#                            ",
	"#...##.....,,,,.y....,,,,,...m....##...#    #...,,,,,,,,....,,....e....#                            ",
	"#......................................#    #...,,,..,,,....,,....e...◎#                            ",
	"########################################    #.z.,,,.s,,,.y..,,....######                            ",
	"                                            #...,,,,,,,,....,,,,..,,,,,#                            ",
	"                                            #...,,,,,,,,....,,,,..,,,,,#                            ",
	"                                            #...,,,,,,,,....,,,,..,,,,,#                            ",
	"                                            #...,,,,,,,,....,,,,..,,,,,#                            ",
	"                                            #..............y...........#                            ",
	"                                            #..##..................##..#                            ",
	"                                            #,,,,,,,,..........,,,,,,,,#                            ",
	"                                            #,,,,,,,,,,......,,,,,,,,,,#                            ",
	"                                            #,,,,,,,,,,,.@..,,,,,,,,,,,#                            ",
	"                                            ############################                            ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(40, 0, 54, 10),
	Rect2i(0, 10, 40, 22),
	Rect2i(40, 10, 40, 22),
	Rect2i(80, 11, 20, 16),
	Rect2i(80, 28, 20, 14),
	Rect2i(0, 32, 36, 12),
	Rect2i(40, 32, 40, 22),
	Rect2i(80, 42, 20, 12),
	Rect2i(0, 44, 40, 22),
	Rect2i(44, 54, 28, 22),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LOCKED,
	"2": ChapterMap.Block.LOCKED,
	"3": ChapterMap.Block.LOCKED,
	"5": ChapterMap.Block.CRACKED,
	"6": ChapterMap.Block.CRACKED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.FIRE_WALL,
	"g": ChapterMap.Block.TIMED_GATE,
	"h": ChapterMap.Block.LEDGE,
	"p": ChapterMap.Block.PINWHEEL_DOOR,
	"t": ChapterMap.Block.TORCH_DOOR,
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
	"I": Item.Id.HEART,
	"J": Item.Id.HEART,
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

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"238af2cfe895b9b8c1e07a595a66c88a",
	"530f57bb6724f6be5f7309cc3200e3d4",
	"546406249f5c4596dcc1382fe5e68d80",
	"7121f947631703c5cb06c804ed2c4b24",
	"8e178144ffed970874730e95559c058b",
]

## O que somar à casa de cada buraco que leva ao andar de baixo, pela primeira casa da
## sala dele. O andar de baixo é a mesma planta, noutro lugar do mapa.
const DROPS := {
	Vector2i(0, 44): Vector2i(38, 10),
	Vector2i(40, 32): Vector2i(-40, 12),
	Vector2i(0, 10): Vector2i(40, 22),
	Vector2i(40, 10): Vector2i(-40, 0),
}

## O andar de cada sala, pela primeira casa dela. O 0 é o térreo.
const FLOORS := {
	Vector2i(40, 0): 4,
	Vector2i(0, 10): 3,
	Vector2i(40, 10): 4,
	Vector2i(80, 11): 4,
	Vector2i(80, 28): 2,
	Vector2i(80, 42): 2,
	Vector2i(0, 32): 3,
	Vector2i(40, 32): 2,
	Vector2i(0, 44): 1,
	Vector2i(44, 54): 0,
}

## Segundos que as duas piras do andar 3 ficam acesas, pela primeira casa da sala. Com os 4 de
## sempre, quem errava a primeira chama não tinha tempo de acertar a segunda (2027-01-02).
const TORCH_TIMES := {
	Vector2i(0, 10): 5.0,
}

## As pontas de escada que levam para baixo.
const WAYS_DOWN := [Vector2i(19, 45), Vector2i(45, 33), Vector2i(33, 11), Vector2i(45, 11)]

## Texto de cada placa.
const MESSAGES := {
	Vector2i(34, 53): "O buraco de borda larga leva ao andar de baixo. O outro, às nuvens.",
	Vector2i(57, 43): "No menu do Select, ponha as Orelhas num botão. Um aperto voa, outro desce.",
	Vector2i(29, 12): "As Orelhas levam à ilha. O buraco dela dá no 2º andar.",
}
