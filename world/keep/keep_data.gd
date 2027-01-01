class_name KeepData
## Dados da dungeon 8, o Castelo final, a das Orelhas x2, do Fogo x3, da Bomba x3 e da Espada
## x3, e a última do jogo. O mapa traz só a geometria e as vagas de bloqueios e de baús, na
## legenda de ChapterMap.
##
## Refeito em 2026-12-24 ("A muralha, o fosso e o trono"). A sala do trono fica no meio, e tudo
## dá a volta nela em dois anéis. O eixo é um só: a entrada, o portão do salão, a porta do rei
## e o trono, um ao norte do outro.
##
## O Giorgino chega com as ferramentas das sete dungeons anteriores (STARTING_TOOLS).
##
## Anel de fora, com os itens já ganhos:
## - A entrada, entre a adega (bomba e chama forte) e a guarita (chama e mola forte), com um
##   coração cada.
## - O salão: a muralha ao norte, com o caminho de ronda no alto, o portão trancado e duas
##   escadarias fechadas no topo. No pé dela, os dois primeiros buracos negros, e atrás de um
##   deles, num nicho, um coração à vista.
## - Ala oeste: os guizos roxos na lava (frisbee), as estacas contra o vento (guia) e a torre
##   de três andares (bomba forte e mola), com a chave A.
## - Ala leste: os dois cata-ventos (ventarola), o poço das ilhas (orelhas) e a torre do bloco
##   que atravessa a ponte sobre a lava (guia), com a chave C.
## - Do alto de cada torre desce o caminho de ronda, por cima das salas por onde se subiu, até
##   a muralha do salão. O guizo roxo e o cata-vento lá de cima abrem as escadarias, o atalho.
##
## Anel de dentro, refeito em 2026-12-27 com três melhorias, em que cada uma abre a seguinte:
## - Na cela, sem inimigo, as Orelhas x2. A saída dela dá para os buracos negros da sala: um leva
##   à porta do rei, fechada pelo gelo eterno, e o outro, à ponte quebrada.
## - A ponte quebrada: buracos negros de quatro e de seis casas, até o cais do norte, com o
##   Fogo x3 ao lado do gelo eterno que ele derrete.
## - Pelo gelo eterno da cela, a passarela: a câmara fria e a ilha da Bomba x3, ao lado da
##   muralha de ferro da chave K. Daí o voo de oito casas, da placa à grade verde.
## - Ao norte, atrás do trono, a guarda do rei, em três levas, e o cofre, que pede as Orelhas, o
##   Fogo e a Bomba em seguida. A Bomba x3 abre também a torrinha do coração, na ponte.
## - Do cofre só se passa pela jaula do cão de três cabeças, o miniboss: as portas vermelhas se
##   fecham quando o Giorgino entra e só abrem com ele vencido. Atrás dela, o tesouro, com a
##   Espada x3 e a chave grande.
## De volta, o guizo roxo do norte abre o caminho rente à parede do trono até o terraço do rei.
## O Fogo x3 derrete o gelo, e a chave grande abre a porta do Rei de Ferro
## (enemies/iron_king.gd). A armadura dele só quebra com a Bomba x3.

# gdlint: disable=max-line-length
const MAP := [
	"                        ########################################################################################################",
	"                        #..................####.............c####..............#........##..#####....########..................#",
	"                        #..................####.._........_..####..##......##..#........##..#####.s..########..................#",
	"                        #.........w..........l...............####..##......##..#...i....##..`````....#....c##..................#",
	"                        #....w...............l...............####..............#........qq..`````....#.....##..................#",
	"                        #..................####...............l........u.......p......w.qq..`````....r.........................#",
	"                        ######88###############...............l................p........qq..`````....r.........................#",
	"                        ######88###############.._........_..####..............#........qq..`````....#.....##..................#",
	"                        #.........###########,,,,,,,,,,,,,,,,,,##..##......##..#....i...##..`````....#.....##..................#",
	"                        #.I.......###..H.####,,,,,,,,,,,,,,,,,,##..##......##..#........##..#####.s..########.........$........#",
	"                        #.........###....####,,,,,,,,,,,,,,,,,,##..............#........##..#####....########..................#",
	"                        #.........####77#################################..##################################..................#",
	"                        #.........#........##############################..#########                        #..................#",
	"                        #````````##........##..................##..................#                        #..................#",
	"#########################````````##........##..................##.....◎.....x....;.##########################..................#",
	"#^^^^^^^^^^^^^^^^^^^^^^##````````##````````##..................##..................##^^^^^^^^^^^^^^,,^^^^^^##..................#",
	"#^^^^^^^^^^^^^^^^^^^A^^##````````##````````##.........♚........##ee#############aa###^^^^^^^^^^^^^^,,^C^^^^##..................#",
	"#^^^^^^^^s^^^^^^u^^^^^^##````````##````````##..................##....#..````````...##^^^^^y^^x^^^^,,^^^s^^^##..................#",
	"#^^^^^^^^^^^^^^^^^^^^^^##````````##````````##...#..........#...##....#..````````...##^^^########≡≡###########..................#",
	"##tttt##############^^^##........,,......s.##..................##....#;.````````...##^^^########≡≡###################..#########",
	"#::::::::#:::::::::#^^^##........,,........##..................##````#..````````...##^^^########..###################..#########",
	"#::::::::v:::::::::#^^^##...y....,,........##..................##````#.......########^^^########gg#############..............###",
	"#::::s:::v:::x:::::#,,,##........,,........##..................##````#J......9...K.##^^^#..................##..................#",
	"#::::::::#:::::::::#,,,############````````##..................##````#.......9.....##,,,#.......x.....0....##..................#",
	"##############tttt##^^^############````````##..................##....#.......########,,,#..................##.....#......#.....#",
	"#c.................#^^^############````````##...#..........#...##....####````````####^^^#,,,,,,,,,,,,...,,,##.......L..G.......#",
	"#..................#^^^############````````##..................##....####````````####^^^#,,,,.s,,,,,,...,,,##.....#......#.....#",
	"#.............u....#^^^##..................##..................##````####````````####^^^#,,,,..,,,,,,...,,,##..................#",
	"#...,,,,,,,,,,.....#^z^##...........x......##..................##````####````````####^^^#,,,,,,,,,,,,...,,,####..............###",
	"#.z.,,,,..,,,,.....#^^^##..................##..................##````#.............##^z^#..................#####################",
	"#...,,,,.s,,,,.....#^^^##......m.......m...##..................##````#......x......##^^^#.............=....#                    ",
	"#...,,,,,,,,,,.....#^^^#####..#######################..##########....#.............##^^^#..m...............#                    ",
	"#..................#^^^#####..#######################..##########....#..........y..##^^^#c.........m.......#                    ",
	"#..x........m......#^^^#####..#######################oo##########....#..,,,,.......##^^^##########.........#                    ",
	"#....##.......##...#^y^##........####################kk##########....#..,,,,..m....##^y^##########.........#                    ",
	"#....##.......##...#^^^##........####.....F.#########kk##............#..s..........##^^^##########.........#                    ",
	"#..................#^^^##````````####.......####c....................###########..###^^^##########.........#                    ",
	"###..###############^^###````````####.......####..............##################..####^^################..##                    ",
	"###..###############^^###````````########dd#####````````##############~~~~~~~~~~~~~###^^################..##                    ",
	"#......#####......#^^^^##````````...............````````#########...##~~~##~~~~~~~~##^^^^#,,,,,,,,,,,,.....#                    ",
	"#......#####......#^^^^##.......................````````....44......66~~~##~~i~~~~~##^^^^#,,,,,,,,,,,,.....#                    ",
	"#......#####......#^^^^##..##..........?........````````....44......66~~~~~~~~~~w~~##^^^^#,,,,,,,,,,,,..m..#                    ",
	"#......⇒,,,,......#^^^^##..##..y.........................##...###...##~~~~~~~##~~~~##^^^^#,,,,,,,,,,,,,,,,,#                    ",
	"#....+..,,,,......#^^^^##.....x..,,,,,,..........m.......##.s.########~~~~i~~##~~~~##^^^^#,,,,,,...,,,,,,,,#                    ",
	"#......⇒,,,,......##≡≡###........,,,,,,.......................########~~~~~~~~~~~~~###≡≡##,,,,,,.y.,,,,,,,,#                    ",
	"#......⇒,,,,......#::::##############################..##############################::::#,,,,,,,,,,,,,..,,#                    ",
	"#..m...#####..y...#:z::##############################..##############################::z:#....,,,,,,,,,.s,,#                    ",
	"#......#####......#:::::::::::::::::::::::◎:e::######..######::h:✱:::::::::::::::::::::::#....,,,,,,,,,,,,,#                    ",
	"#......#####......#::::::::::::s::::::s:::::e::##.D.#..#.s.##::h:::::s::::::s::::::::::::#....,,,,,,,,,,,,,#                    ",
	"##############..#############################≡≡##...#nn#...##≡≡############################..###############                    ",
	"##############ee#########,,,,,,,,,,,,,,,,,,,,..`````....`````..,,,,,,,,,,,,,,,,,,,,########hh###############                    ",
	"#,,,,,,,,,,,...........##,,,,,,,,,,,,,,,,,,,,..`````....`````..,,,,,,,,,,,,,,,,,,,,##............,,,,,,,,,,#                    ",
	"#,,.s,,,,,,,...........##......,,,,............`````....`````......................##............,,,✱,,,.s,#                    ",
	"#,,,,,◎,,,,,......m....##......,,,,......##....`````....`````....##.,,,,,,,,....#####............,,,,,,,,,,#                    ",
	"#,,,,,,,,,,,.............................##...m..............m...##.,,,,,,,,....2.......................,,,#                    ",
	"#,,,,,,,,,,,................x.......,,,,................................u.......2.........................,#                    ",
	"############...........##...........,,,,........................................#####.......###55###.......#                    ",
	"######◎,,,,,......m....##############################..##############################.......#......#..x....#                    ",
	"############...........##############################..##############################...m...#..✱...#.......#                    ",
	"#########################..................##..................##^^^^^^^^^^^^^^^^^^#########################                    ",
	"    #####################....####..####....##..s............s..##^^E^^^^^s^^^^^^^^^#                                            ",
	"    #,,,,,,,,,,,,......##....####..####....##..................##^^^^^^^^^^^^^^^^^^#                                            ",
	"    #,,,,,,,,,#,,..........x............x..##,,,,,,......,,,,,,###############ffff##                                            ",
	"    #,,,,,,,~~~~~............####..####....##,,,,,,......,,,,,,###############ffff##                                            ",
	"    #,,,⇒,,,,,.,,,,,,,,##bbbb####жж####....####..............####........z.........#                                            ",
	"    #,,,,,,,,,.,,,,,,,,##bbbb#...жж...........1..............j........,,,,,,.......#                                            ",
	"    #,,,⇒,,,,,.,,,,,,,,##....#...u............1..............j........,,,,,,...m...#                                            ",
	"    ##########3##########.B..####..####....####..m........m..####.....,,,,,,.......#                                            ",
	"    #########...#########....####..####....####......@.?.....####............y.....#                                            ",
	"    #########M..####################################################################                                            ",
	"    #########...########                                                                                                        ",
	"    ####################                                                                                                        ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(24, 0, 20, 32),
	Rect2i(44, 0, 20, 12),
	Rect2i(64, 0, 44, 12),
	Rect2i(108, 0, 20, 20),
	Rect2i(44, 12, 20, 20),
	Rect2i(64, 12, 20, 34),
	Rect2i(0, 14, 24, 24),
	Rect2i(84, 14, 24, 24),
	Rect2i(108, 20, 20, 10),
	Rect2i(24, 32, 40, 14),
	Rect2i(0, 38, 24, 22),
	Rect2i(84, 38, 24, 22),
	Rect2i(24, 46, 60, 12),
	Rect2i(24, 58, 20, 12),
	Rect2i(44, 58, 20, 12),
	Rect2i(64, 58, 20, 12),
	Rect2i(4, 60, 20, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.FIRE_WALL,
	"3": ChapterMap.Block.CRACKED,
	"4": ChapterMap.Block.ETERNAL_ICE,
	"5": ChapterMap.Block.FIRE_WALL,
	"6": ChapterMap.Block.ETERNAL_ICE,
	"7": ChapterMap.Block.IRON_WALL,
	"8": ChapterMap.Block.ETERNAL_ICE,
	"9": ChapterMap.Block.IRON_WALL,
	"a": ChapterMap.Block.TIMED_GATE,
	"b": ChapterMap.Block.THICK_ICE,
	"d": ChapterMap.Block.LOCKED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.GATE,
	"h": ChapterMap.Block.PINWHEEL_DOOR,
	"j": ChapterMap.Block.ICE,
	"k": ChapterMap.Block.ETERNAL_ICE,
	"l": ChapterMap.Block.SHUTTER,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.BOSS_DOOR,
	"p": ChapterMap.Block.LOCKED,
	"q": ChapterMap.Block.ETERNAL_ICE,
	"r": ChapterMap.Block.IRON_WALL,
	"t": ChapterMap.Block.LEDGE,
	"v": ChapterMap.Block.BOARDED,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.KEY,
	"B": Item.Id.HEART,
	"C": Item.Id.KEY,
	"D": Item.Id.HEART,
	"E": Item.Id.HEART,
	"F": Item.Id.STRONG_EARS,
	"G": Item.Id.BOSS_KEY,
	"H": Item.Id.HEART,
	"I": Item.Id.FIERCE_FIRE,
	"J": Item.Id.HEAVY_BOMB,
	"K": Item.Id.KEY,
	"L": Item.Id.FIERCE_SWORD,
	"M": Item.Id.HEART,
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
	Item.Id.LEASH,
]

## Casa do alvo do capítulo, o chefe, e as ferramentas que ele exige. Só
## tools/check_chapter.py lê isto.
const GOAL := "♚"
const GOAL_TOOLS := [Item.Id.HEAVY_BOMB]

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"c271af6ade1633348721abd51a8a2f83",
	"5f0da55f32ab0583d6941a6f72bc0a4f",
	"d8b27843d2f6e5e3227eb132d4de20c0",
	"cd06c806bf7e53436f8d0b614d3cbeb7",
	"e0ba17e31877de0f28b9ec7b37f8a799",
]

## Ferramentas que uma vaga exige além da regra do tipo dela. A rachadura da sala do sopro fica
## no fim de uma ponte cruzada pelo vento: solta ou chutada, a bomba vai para o buraco, e só o
## leque a leva reta até a parede.
const SLOT_TOOLS := {
	"3": [Item.Id.FAN],
}

## Levas da sala da guarda do rei, pela casa de cima à esquerda da sala.
const WAVES := {
	Vector2i(44, 0): ["mmmm", "yuyx", "usus"],
}

## Segundos da grade verde, por sala. O voo sobre o buraco negro é mais lento.
const PLATE_TIMES := {
	Vector2i(64, 12): 5.0,
}

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(55, 68): "Castelo final. O Rei de Ferro espera no trono, no meio de tudo.",
	Vector2i(39, 41): "Orelhas x2: voam mais alto e vencem o puxão do buraco negro.",
}
