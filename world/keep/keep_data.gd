class_name KeepData
## Dungeon 8, o Castelo final, de 2026-12-04: 18 salas de uma tela, de 20 por
## 10 casas, e a sala do trono, de duas telas de altura (ROOMS), numa grade
## de 5 por 6. É a última dungeon do jogo. Por enquanto é dungeon de teste,
## aberta só pelo menu de título (ChapterData.TEST_SOURCES, número -12,
## "Castelo final"). O mapa traz só a geometria e as vagas de bloqueios e de
## baús, na legenda de ChapterMap.
##
## O Giorgino chega com tudo o que as sete dungeons anteriores dão
## (STARTING_TOOLS): a bomba, a chama, a mola, as três melhorias, o osso
## bumerangue, a ventarola, as orelhas de voo e a guia retrátil. O item daqui
## é a coleira de fusão, passiva, no baú F, numa cela trancada no meio do
## castelo, a sala (2,3).
##
## Primeira metade, antes da coleira, com os itens já ganhos misturados. Da
## entrada (2,5) saem a adega (1,5), pela parede rachada (bomba), com um
## coração atrás do gelo grosso (chama forte), e a guarita (3,5), pelo gelo
## (chama), com um coração no alto do degrau duplo (mola forte). O salão
## (2,4) abre para as duas alas, e cada ala guarda uma chave:
## - Ala oeste. A galeria dos olhos (1,4): dois olhos de pedra, um do outro
##   lado do buraco e um no fundo de um corredor de buraco, que só o osso
##   abre. O pátio das estacas (0,4): um poço no vento de um ventilador, que
##   as orelhas não vencem, com uma estaca de cada lado para a guia ir e
##   voltar. A torre oeste (0,3): a parede com tábua (bomba forte) e o degrau
##   (mola) até a chave A.
## - Ala leste. A parede de fogo do salão (ventarola). A galeria do fogo
##   (3,4): dois cata-ventos, um deles atrás de outra parede de fogo, abrem a
##   porta verde-água. O poço das orelhas (4,4): quase tudo buraco, com ilhas
##   pequenas, atravessado no ritmo das orelhas. A torre leste (4,3): o bloco
##   encostado na parede, que só a guia puxa de volta ao trilho, abre a grade
##   da chave C.
## A chave A abre a porta do salão para a sala da coleira (2,3), e a chave C,
## a cela do baú F.
##
## Segunda metade, depois da coleira, com as três combinações
## (items/fusion.gd). A sala da coleira tem três saídas, uma por combinação:
## a muralha de ferro a oeste (bazuca), o gelo eterno a leste (lança-chamas)
## e a faixa de abismo ao norte (voo planado).
## - Ala oeste, até a chave K. O arsenal (1,3): seis casas de abismo de
##   parede a parede, e um coração atrás de outra muralha de ferro. A ponte
##   quebrada (1,2): dois voos seguidos, para o norte e para o oeste, entre
##   plataformas soltas no abismo, e um terceiro, para o leste, até um
##   coração. O cofre de gelo (0,2): a chave K atrás do gelo eterno, com
##   gosmas e uma morsa de gelo para o lança-chamas.
## - Ala leste, até a chave grande. A câmara fria (3,3): a muralha de ferro
##   na porta do norte. A passarela (3,2): um voo curto para o oeste e um de
##   dez casas para o leste. A torre da chave grande (4,2): a muralha de
##   ferro e, atrás dela, o gelo eterno do baú G.
## - Ao norte, o voo planado sobre a faixa de abismo leva à antessala (2,2),
##   com a porta trancada da chave K, a porta amarela, cujas três tochas só o
##   lança-chamas acende juntas, do píer diante do abismo, e a porta do chefe.
## - Na passarela, a saída leste tem uma grade verde: a placa fica no alto da
##   coluna oeste, e só o voo planado chega à grade antes que ela feche.
##
## O chefe é o Rei de Ferro (enemies/iron_king.gd), na sala do trono (2,0) e
## (2,1). A armadura só quebra com o foguete da bazuca. Sem ela, a espada
## fere.
##
## Confira com: python3 tools/check_chapter.py world/keep/keep_data.gd

# O mapa tem 100 casas de largura, uma linha por fileira de casas.
# gdlint: disable=max-line-length
const MAP := [
	"                                        ####################                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #.........♚........#                                        ",
	"                                        #..................#                                        ",
	"                                        #...#..........#...#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #...#..........#...#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #..................#                                        ",
	"                                        #########..#########                                        ",
	"#################################################..#################################################",
	"#K....88...........##..`````....`````.H###///#..#oo#.......##;``````````.......##...........#G.....#",
	"#.....88...........##..`````....`````..###```#..#kk#.......##.``````````.......##...........#......#",
	"########....i......##..````````````````###```#.............##.``````````````#aa##...........#qq#####",
	"#......................````````````````####.#####pp##########.```````````````...............#qq....#",
	"#......................````````````````##..................##.```````````````;..............#......#",
	"#..........w.......##..````````````````##..................##.`````````````````##...........r......#",
	"#....i.............##``````......``````##...x..........x...##.``````....```````##...........#......#",
	"#..................##``````......``````##..................##.``````....```````##...s......s#......#",
	"#############################..##################..##################..#############################",
	"#############################..##################..##################..#############################",
	"#::::::#...........##..........``````..##..................##.......#99#.......##C.#...............#",
	"#::A:::#...........##..........``````..##``````````````````##..................##..#...............#",
	"#::::::#...........##..........``````..###```````````````####....i........i....##gg#...............#",
	"#tttttt#...........##..........``````....3....########...44....................##........=........0#",
	"#......v...........##..........``````....3....#..F...#...44....................##..................#",
	"#......#....u......#####6#.....``````..###....#......#...####..................##..................#",
	"#......#...........##D...#.....``````..##.....###dd###.....##....w........w....##....m.......m.....#",
	"#......#...........##....#..x..``````..##.........?........##..................##..................#",
	"#########..######################################..######################################..#########",
	"#########..######################################..######################################..#########",
	"#...........#......##,,,,,,,◎,,,,,,,,,,##.......#nn#.......##.............#....##,,,,,,,....,,,,,,,#",
	"#...y.......#....?.##,,,,,,,,,,,,,,,,,,##..................##...✱.........5.✱..##,,,,,,,....,,,,,,,#",
	"#...........#......###,,,,,,,,,,,,,,,,,##.................###.............#######,,,,,,,,,,,,,,,,,,#",
	"#...........#........e.............................x......2...................h....,,,,,,,,,,,..,,,#",
	"#......#⇒####........e....................................2...................h....,,,,,,,,,,,.y,,,#",
	"#......+.,,,,.+....###.................##.................###.................###..,,,,,,,,,,,,,,,,#",
	"#........####...m..#######........y....##...s.........s....##....)........)....##..,,,,..,,,,,,,,,,#",
	"#...y.......#......##◎,,,,.............##..................##..................##..,,,,..,,,,,,,,,,#",
	"#################################################..#################################################",
	"                    #############################..#############################                    ",
	"                    #B.#...............##..................##..........#^^^E^^^#                    ",
	"                    #..#...............##..................##..........#^^^^^^^#                    ",
	"                    #bb#...............###................###..........#fffffff#                    ",
	"                    #bb#.................1................j............#fffffff#                    ",
	"                    #....................1................j....................#                    ",
	"                    #..................###................###..................#                    ",
	"                    #.....u.......x....##...m.....@....m...##....m.......y.....#                    ",
	"                    #..................##..........?.......##..................#                    ",
	"                    ############################################################                    ",
]
# gdlint: enable=max-line-length

## A sala do trono tem duas telas de altura.
const ROOMS := [Rect2i(2, 0, 1, 2)]

## Ferramentas com que o personagem chega, das sete dungeons anteriores.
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

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.FIRE_WALL,
	"3": ChapterMap.Block.IRON_WALL,
	"4": ChapterMap.Block.ETERNAL_ICE,
	"5": ChapterMap.Block.FIRE_WALL,
	"6": ChapterMap.Block.IRON_WALL,
	"8": ChapterMap.Block.ETERNAL_ICE,
	"9": ChapterMap.Block.IRON_WALL,
	"b": ChapterMap.Block.THICK_ICE,
	"d": ChapterMap.Block.LOCKED,
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.TALL_LEDGE,
	"g": ChapterMap.Block.GATE,
	"h": ChapterMap.Block.PINWHEEL_DOOR,
	"j": ChapterMap.Block.ICE,
	"n": ChapterMap.Block.LOCKED,
	"o": ChapterMap.Block.BOSS_DOOR,
	"p": ChapterMap.Block.LOCKED,
	"q": ChapterMap.Block.ETERNAL_ICE,
	"r": ChapterMap.Block.IRON_WALL,
	"t": ChapterMap.Block.LEDGE,
	"v": ChapterMap.Block.BOARDED,
	"a": ChapterMap.Block.TIMED_GATE,
	"k": ChapterMap.Block.TORCH_DOOR,
}

## Ferramentas que uma vaga exige além da regra do tipo dela. As três tochas
## da antessala (2,2) ficam do outro lado do abismo, diante de um píer de uma
## casa: a bola de fogo só alcança a do meio, e só o cone do lança-chamas
## (coleira, ventarola e chama) acende as três juntas.
const SLOT_TOOLS := {
	"k": [Item.Id.FUSION, Item.Id.FAN],
}

## Item de cada baú. A chave A, na torre oeste, abre a porta do salão para a
## sala da coleira. A chave C, na torre leste, abre a cela do baú F, a
## coleira de fusão. A chave K, no cofre de gelo, abre a porta da antessala.
## A chave grande G fica na torre do leste, atrás da muralha de ferro e do
## gelo eterno. Os corações: B atrás do gelo grosso da adega, E no alto do
## degrau duplo da guarita, D atrás da muralha de ferro do arsenal e H na
## plataforma do leste da ponte quebrada.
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

## Casa do alvo, o Rei de Ferro, e as ferramentas que ele exige: a bazuca,
## que é a coleira com a chama e a bomba. Só tools/check_chapter.py e a
## lógica do jogo leem isto.
const GOAL := "♚"
const GOAL_TOOLS := [Item.Id.FUSION, Item.Id.FIRE, Item.Id.BOMB]

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(51, 58): "Castelo final. O Rei de Ferro espera no trono, no alto.",
	Vector2i(17, 42): "O vento derruba quem voa. A guia vai e volta pelas estacas.",
	Vector2i(50, 38): "Coleira de fusão: dois botões juntos. Ferro, gelo eterno e abismo cedem.",
}
