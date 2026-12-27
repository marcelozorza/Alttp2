class_name KeepData
## Dados da dungeon 8, o Castelo final, a dungeon da coleira de fusão e a última do jogo.
## O mapa traz só a geometria e as vagas de bloqueios e de baús, na legenda de ChapterMap.
##
## Refeito em 2026-12-24 ("A muralha, o fosso e o trono"). A sala do trono fica no meio, com
## um fosso de abismo em volta, e tudo dá a volta nela em dois anéis. O eixo é um só: a
## entrada, o portão do salão, o fosso, a porta do rei e o trono, um ao norte do outro.
##
## O Giorgino chega com as ferramentas das sete dungeons anteriores (STARTING_TOOLS).
##
## Anel de fora, com os itens já ganhos:
## - A entrada, entre a adega (bomba e chama forte) e a guarita (chama e mola forte), com um
##   coração cada.
## - O salão: a muralha ao norte, com o caminho de ronda no alto, o fosso no pé dela, o portão
##   trancado e duas escadarias fechadas no topo. Num nicho da muralha, um coração à vista
##   que só o voo planado alcança.
## - Ala oeste: os guizos roxos na lava (frisbee), as estacas contra o vento (guia) e a torre
##   de três andares (bomba forte e mola), com a chave A.
## - Ala leste: os dois cata-ventos (ventarola), o poço das ilhas (orelhas) e a torre do bloco
##   que atravessa a ponte sobre a lava (guia), com a chave C.
## - Do alto de cada torre desce o caminho de ronda, por cima das salas por onde se subiu, até
##   a muralha do salão. O guizo roxo e o cata-vento lá de cima abrem as escadarias, o atalho.
##
## Anel de dentro, com as três combinações da coleira (items/fusion.gd). Da cela da coleira se
## vê a porta do rei do outro lado do fosso. As três saídas da sala são a muralha de ferro
## (bazuca), o gelo eterno (lança-chamas) e o abismo (voo planado):
## - Pela muralha, a ponte quebrada: voos de ilha em ilha, com um desvio até a torrinha do
##   coração, que o foguete abre do outro lado do abismo.
## - Pelo gelo, a passarela: a câmara fria, a chave K e o voo de dez casas até a grade verde.
## - As duas se encontram ao norte, atrás do trono: a guarda do rei, em três levas, e o cofre
##   da chave grande, que pede as três combinações em seguida.
## De volta, o guizo roxo do norte abre o fosso rente à parede do trono, em três voos até o terraço
## do rei. Lá, o lança-chamas acende as três tochas juntas, e a chave grande abre a porta do
## Rei de Ferro (enemies/iron_king.gd). A armadura dele só quebra com o foguete da bazuca.

# gdlint: disable=max-line-length
const MAP := [
	"                        ####################################################################################",
	"                        #..................####.............c####..............#........##....```````#######",
	"                        #..................####.._........_..####..##......##..#........##....``.s```#######",
	"                        #.........w..........l...............####..##......##..#...i....##....```````#.....#",
	"                        #....w...............l...............####..............#........qq....```````#..G..#",
	"                        #..................####...............l........u.......p......w.qq....`````..r.....#",
	"                        ######88###############...............l................p........qq....`````..r.....#",
	"                        ######88###############.._........_..####..............#........qq....```````#.....#",
	"                        #..............````##``````````````````##..##......##..#....i...##....```````#.....#",
	"                        #..............````##``````````````````##..##......##..#........##....``s.```#######",
	"                        #``````````````````##``````````````````##..............#........##....```````#######",
	"                        #``````````````##################################..#################################",
	"                        #...````````...#...##############################..#########                        ",
	"                        #...````````..s#.H.##..................##..................#                        ",
	"#########################...````````...#...##..................##.....◎.....x....;.#########################",
	"#^^^^^^^^^^^^^^^^^^^^^^##...```````````#77###..................##..................##^^^^^^^^^^^^^^,,^^^^^^#",
	"#^^^^^^^^^^^^^^^^^^^A^^##```````````````...##.........♚........##ee#############aa###^^^^^^^^^^^^^^,,^C^^^^#",
	"#^^^^^^^^s^^^^^^u^^^^^^##```````````````...##..................##..`````````````...##^^^^^y^^x^^^^,,^^^s^^^#",
	"#^^^^^^^^^^^^^^^^^^^^^^##....``````````````##...#..........#...##..`````````````...##^^^########≡≡##########",
	"##tttt##############^^^##.y..``````````````##..................##..`;.``````````...##^^^########≡≡##########",
	"#::::::::#:::::::::#^^^##....```....```....##..................##```..``````````...##^^^########..##########",
	"#::::::::v:::::::::#^^^##....```....```.y..##..................##```..``````#########^^^########gg##########",
	"#::::s:::v:::x:::::#,,,##```````....```....##..................##..`..````..9...K..##^^^#..................#",
	"#::::::::#:::::::::#,,,##```````....```````##..................##..`..````..9......##,,,#.......x.....0....#",
	"##############tttt##^^^##``````````````````##..................##..`..``````#########,,,#..................#",
	"#c.................#^^^##``````````````````##...#..........#...##``````````````````##^^^#,,,,,,,,,,,,...,,,#",
	"#..................#^^^##``````````````````##..................##``````````````````##^^^#,,,,.s,,,,,,...,,,#",
	"#.............u....#^^^##`````........`````##..................##..`....````..`````##^^^#,,,,..,,,,,,...,,,#",
	"#...,,,,,,,,,,.....#^z^##...........x......##..................##..`....````.s`````##^^^#,,,,,,,,,,,,...,,,#",
	"#.z.,,,,..,,,,.....#^^^##..................##..................##..`....```````````##^z^#..................#",
	"#...,,,,.s,,,,.....#^^^##......m.......m...##..................##``````````````````##^^^#.............=....#",
	"#...,,,,,,,,,,.....#^^^#####..#######################..##########``````````````````##^^^#..m...............#",
	"#..................#^^^#####..#######################..##########..`.............y.##^^^#c.........m.......#",
	"#..x........m......#^^^#####33#######################oo##########..`......m........##^^^##########.........#",
	"#....##.......##...#^y^##......````##################kk##########..`............x..##^y^##########.........#",
	"#....##.......##...#^^^##......````#.....F.#/``#c..................`...............##^^^##########.........#",
	"#..................#^^^##..y...````#.......#/``....m........s......`############..###^^^##########.........#",
	"###..###############^^###......````#.......#/``#..............##################..####^^################..##",
	"###..###############^^###......````#####dd######``````````````########~~~~~~~~~~~~~###^^################..##",
	"#......#####......#^^^^##......```````......``````````````````###...##~~~##~~~~~~~~##^^^^#,,,,,,,,,,,,.....#",
	"#......#####......#^^^^##...................................44......66~~~##~~i~~~~~##^^^^#,,,,,,,,,,,,.....#",
	"#......#####......#^^^^##..##........?......................44......66~~~~~~~~~~w~~##^^^^#,,,,,,,,,,,,..m..#",
	"#......⇒,,,,......#^^^^##..##....``````````````...##....##....###...##~~~~~~~##~~~~##^^^^#,,,,,,,,,,,,,,,,,#",
	"#....+..,,,,......#^^^^##.....x..``````````````...##....##....########~~~~i~~##~~~~##^^^^#,,,,,,...,,,,,,,,#",
	"#......⇒,,,,......##≡≡###........``````````````...............########~~~~~~~~~~~~~###≡≡##,,,,,,.y.,,,,,,,,#",
	"#......⇒,,,,......#::::##############################..##############################::::#,,,,,,,,,,,,,..,,#",
	"#..m...#####..y...#:z::##############################..##############################::z:#....,,,,,,,,,.s,,#",
	"#......#####......#:::::::::::::::::::::::◎:e::######..######::h:✱:::::::::::::::::::::::#....,,,,,,,,,,,,,#",
	"#......#####......#::::::::::::s::::::s:::::e::##.D.#..#.s.##::h:::::s::::::s::::::::::::#....,,,,,,,,,,,,,#",
	"##############..#########ttttttttttttttttt###≡≡##...#nn#...##≡≡###ttttttttttttttttt########..###############",
	"##############ee#########````````````````````..`````....`````..````````````````````########hh###############",
	"#,,,,,,,,,,,...........##````````````````````..`````....`````..````````````````````##............,,,,,,,,,,#",
	"#,,.s,,,,,,,...........##......````................................................##............,,,✱,,,.s,#",
	"#,,,,,◎,,,,,......m....##......````......##......................##.````````....#####............,,,,,,,,,,#",
	"#,,,,,,,,,,,.............................##...m..............m...##.````````....2.......................,,,#",
	"#,,,,,,,,,,,................x.......````................................u.......2.........................,#",
	"############...........##...........````........................................#####.......###55###.......#",
	"######◎,,,,,......m....##############################..##############################.......#......#..x....#",
	"############...........##############################..##############################...m...#..✱...#.......#",
	"#########################..................##..................##^^^^^^^^^^^^^^^^^^#########################",
	"                        #....####..####....##..s............s..##^^E^^^^^s^^^^^^^^^#                        ",
	"                        #....####..####....##..................##^^^^^^^^^^^^^^^^^^#                        ",
	"                        #..x............x..##``````......``````###############ffff##                        ",
	"                        #....####..####....##``````......``````###############ffff##                        ",
	"                        #bbbb####..####....####..............####........z.........#                        ",
	"                        #bbbb#................1..............j........,,,,,,.......#                        ",
	"                        #....#...u............1..............j........,,,,,,...m...#                        ",
	"                        #.B..####..####....####..m........m..####.....,,,,,,.......#                        ",
	"                        #....####..####....####......@.?.....####............y.....#                        ",
	"                        ############################################################                        ",
]
# gdlint: enable=max-line-length

## As salas, em casas, com as paredes delas.
const ROOMS := [
	Rect2i(24, 0, 20, 32),
	Rect2i(44, 0, 20, 12),
	Rect2i(64, 0, 44, 12),
	Rect2i(44, 12, 20, 20),
	Rect2i(64, 12, 20, 34),
	Rect2i(0, 14, 24, 24),
	Rect2i(84, 14, 24, 24),
	Rect2i(24, 32, 40, 14),
	Rect2i(0, 38, 24, 22),
	Rect2i(84, 38, 24, 22),
	Rect2i(24, 46, 60, 12),
	Rect2i(24, 58, 20, 12),
	Rect2i(44, 58, 20, 12),
	Rect2i(64, 58, 20, 12),
]

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.FIRE_WALL,
	"3": ChapterMap.Block.IRON_WALL,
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
	"k": ChapterMap.Block.TORCH_DOOR,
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
	"F": Item.Id.FUSION,
	"G": Item.Id.BOSS_KEY,
	"H": Item.Id.HEART,
	"K": Item.Id.KEY,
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
const GOAL_TOOLS := [Item.Id.FUSION, Item.Id.FIRE, Item.Id.BOMB]

## Mapas de antes em que a partida salva ainda vale (world/chapter/dungeon_state.gd).
const SAME_MAPS := [
	"c271af6ade1633348721abd51a8a2f83",
	"5f0da55f32ab0583d6941a6f72bc0a4f",
]

## Levas da sala da guarda do rei, pela casa de cima à esquerda da sala.
const WAVES := {
	Vector2i(44, 0): ["mmmm", "yuyx", "usus"],
}

## Ferramentas que uma vaga exige além da regra do tipo dela. As três tochas da porta do
## rei ficam do outro lado do abismo, diante de um píer de uma casa: a bola de fogo sai em
## linha reta, e só o cone do lança-chamas (coleira, ventarola e chama) acende as três juntas.
const SLOT_TOOLS := {
	"k": [Item.Id.FUSION, Item.Id.FAN],
}

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(55, 68): "Castelo final. O Rei de Ferro espera no trono, no meio de tudo.",
	Vector2i(37, 41): "Coleira de fusão: dois botões juntos. Ferro, gelo eterno e abismo cedem.",
}
