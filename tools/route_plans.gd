class_name RoutePlans
## Rotas do piloto automático (tools/route_test.gd), uma por capítulo, de baú
## em baú até o chefe, na ordem em que um jogador faria. Cada passo é um
## Array:
## - ["chest", "A"]: abre o baú com a espada.
## - ["go", casa]: anda até a casa.
## - ["throw", casa, direção]: joga o osso daquela casa. Um quarto argumento,
##   em ticks, encurta a espera depois do lance (a corrida até a grade verde
##   que o osso abriu na placa).
## - ["fire", casa, direção], ["bomb", casa, direção]: chama e bomba.
## - ["flame", casa, direção]: chama sem esperar a recarga, nas tochas.
## - ["blow", casa, direção, ticks]: sopra a ventarola.
## - ["leash", casa, direção]: lança a guia. Um quarto argumento encurta a
##   espera, como no osso.
## - ["jet", casa, direção, ticks]: o lança-chamas (coleira, ventarola e
##   chama).
## - ["sword", casa, direção]: golpe da espada, nos cristais.
## - ["push", casa, direção, ticks]: segura a direção, no bloco pesado.
## - ["hold", direção, ticks]: segura a direção de onde estiver, no vento.
## - ["wait", ticks].
## - ["expect", casa, tipo]: confere que as portas de mecanismo do tipo, na
##   sala da casa, estão abertas.
## - ["boss"]: chega à sala do chefe.
## O caminho entre os passos, os degraus, os buracos, o abismo, as estacas e
## os bloqueios de ferramenta, o piloto resolve sozinho.

const UP := Vector2i.UP
const DOWN := Vector2i.DOWN
const LEFT := Vector2i.LEFT
const RIGHT := Vector2i.RIGHT

# --- Tutorial, a pedra --------------------------------------------------

const TUTORIAL := [
	["push", Vector2i(39, 43), LEFT, 400],
	["chest", "A"],
	["chest", "B"],
	["chest", "C"],
	["chest", "D"],
	["chest", "E"],
	["chest", "F"],
	["boss"],
]

# --- Capítulo 1, o castelo ---------------------------------------------

const CHAPTER_ONE := [
	["chest", "A"],
	["chest", "B"],
	# Arsenal: o bloco vai ao interruptor.
	["push", Vector2i(10, 30), RIGHT, 400],
	["chest", "C"],
	# Cozinha: o cristal de fora abre a azul, e o de dentro, a laranja.
	["sword", Vector2i(65, 32), UP],
	["expect", Vector2i(62, 28), ChapterMap.Block.BARRIER],
	["chest", "D"],
	["sword", Vector2i(79, 32), RIGHT],
	["expect", Vector2i(62, 28), ChapterMap.Block.BARRIER_ALT],
	["chest", "O"],
	["sword", Vector2i(79, 32), RIGHT],
	# Adega e brasas: três tochas de 4 s.
	["chest", "G"],
	["chest", "N"],
	["chest", "E"],
	["flame", Vector2i(58, 64), RIGHT],
	["flame", Vector2i(56, 59), UP],
	["flame", Vector2i(56, 59), DOWN],
	["wait", 30],
	["expect", Vector2i(42, 54), ChapterMap.Block.TORCH_DOOR],
	["chest", "H"],
	["chest", "I"],
	# Torre dos cristais: laranja, troca, azul, troca, laranja.
	["sword", Vector2i(6, 24), DOWN],
	["expect", Vector2i(0, 14), ChapterMap.Block.BARRIER],
	["sword", Vector2i(3, 19), DOWN],
	["expect", Vector2i(0, 14), ChapterMap.Block.BARRIER_ALT],
	["chest", "K"],
	["chest", "L"],
	["chest", "F"],
	["chest", "J"],
	["chest", "Q"],
	["boss"],
]

# --- Capítulo 2, a geleira ---------------------------------------------

const CHAPTER_TWO := [
	# Gruta da geada: da placa, por cima do lago, até a grade verde.
	["go", Vector2i(58, 56)],
	["go", Vector2i(59, 56)],
	["hold", Vector2i(1, -1), 42],
	["hold", RIGHT, 120],
	["chest", "A"],
	["go", Vector2i(77, 54)],
	["go", Vector2i(78, 54)],
	["go", Vector2i(74, 58)],
	# Gruta do vento: os três ventiladores levam o Giorgino a tempo.
	["go", Vector2i(24, 58)],
	["go", Vector2i(23, 59)],
	["hold", RIGHT, 90],
	["hold", UP, 60],
	["hold", LEFT, 110],
	["chest", "K"],
	["go", Vector2i(19, 54)],
	["go", Vector2i(20, 54)],
	["go", Vector2i(24, 53)],
	# Lago: as três tochas de um lugar só.
	["flame", Vector2i(45, 41), LEFT],
	["flame", Vector2i(45, 41), RIGHT],
	["flame", Vector2i(45, 41), DOWN],
	["wait", 30],
	["expect", Vector2i(24, 22), ChapterMap.Block.TORCH_DOOR],
	["chest", "B"],
	# Galeria leste: as três tochas longe umas das outras, por cima do gelo.
	["flame", Vector2i(81, 38), RIGHT],
	["flame", Vector2i(76, 38), DOWN],
	["flame", Vector2i(76, 34), LEFT],
	["wait", 30],
	["expect", Vector2i(68, 22), ChapterMap.Block.TORCH_DOOR],
	["chest", "E"],
	# Galeria oeste: o bloco pesado abre a grade do coração.
	["push", Vector2i(13, 34), RIGHT, 400],
	["chest", "J"],
	# Do outro lado da muralha.
	["chest", "D"],
	["chest", "H"],
	["chest", "F"],
	["chest", "I"],
	["chest", "G"],
	["chest", "C"],
	["boss"],
]

# --- Capítulo 3, a pedreira --------------------------------------------

const CHAPTER_THREE := [
	["chest", "A"],
	["chest", "K"],
	# Pedreira: a placa no estrado, e a descida até a grade verde.
	["go", Vector2i(78, 38)],
	["chest", "B"],
	["go", Vector2i(88, 39)],
	["go", Vector2i(87, 39)],
	["go", Vector2i(86, 42)],
	["chest", "F"],
	# Oficina: o bloco desce até o interruptor.
	["push", Vector2i(5, 38), DOWN, 400],
	["chest", "H"],
	["chest", "L"],
	["chest", "G"],
	["chest", "E"],
	["chest", "C"],
	["chest", "D"],
	["chest", "J"],
	["chest", "I"],
	# Arena: as levas guardam a espada forte.
	["chest", "M"],
	["expect", Vector2i(8, 4), ChapterMap.Block.SHUTTER],
	["boss"],
]

# --- Dungeons 4 a 8 ----------------------------------------------------

const KENNEL := [
	["chest", "A"],
	["chest", "D"],
	# Rua: o cristal da entrada abre a cerca azul.
	["sword", Vector2i(34, 50), UP],
	["expect", Vector2i(28, 10), ChapterMap.Block.BARRIER],
	["chest", "B"],
	# Casa do osso: o olho do outro lado do buraco.
	["throw", Vector2i(62, 38), RIGHT],
	["expect", Vector2i(48, 34), ChapterMap.Block.EYE_DOOR],
	# Rua: o osso por cima da tocha da casinha. Abre a laranja, e depois a azul do
	# norte.
	["throw", Vector2i(33, 40), UP],
	["expect", Vector2i(28, 10), ChapterMap.Block.BARRIER_ALT],
	["throw", Vector2i(39, 26), LEFT],
	["expect", Vector2i(28, 10), ChapterMap.Block.BARRIER],
	["chest", "E"],
	["expect", Vector2i(48, 22), ChapterMap.Block.SHUTTER],
	# Poço: o bloco abre a volta para os canis, e o osso liga a placa da ilha.
	["push", Vector2i(24, 25), LEFT, 400],
	["throw", Vector2i(13, 27), DOWN, 5],
	["go", Vector2i(9, 24)],
	# Tochas: a chama na do canto, e o osso leva o fogo às duas do fundo.
	["fire", Vector2i(18, 14), UP],
	["throw", Vector2i(18, 14), UP],
	["throw", Vector2i(20, 12), LEFT],
	["expect", Vector2i(0, 8), ChapterMap.Block.TORCH_DOOR],
	["chest", "F"],
	["chest", "H"],
	["go", Vector2i(11, 24)],
	["go", Vector2i(12, 24)],
	["go", Vector2i(9, 26)],
	["chest", "C"],
	# Torre: o olho, e um cristal depois de cada cerca.
	["throw", Vector2i(33, 13), LEFT],
	["expect", Vector2i(28, 10), ChapterMap.Block.EYE_DOOR],
	["throw", Vector2i(61, 13), UP],
	["expect", Vector2i(48, 8), ChapterMap.Block.BARRIER_ALT],
	["throw", Vector2i(70, 10), RIGHT],
	["expect", Vector2i(48, 8), ChapterMap.Block.BARRIER],
	["chest", "I"],
	["throw", Vector2i(70, 10), RIGHT],
	["throw", Vector2i(61, 13), UP],
	["boss"],
]

const WINDMILL := [
	["chest", "A"],
	# Engrenagens (3,3): o olho na ilha de buracos.
	["throw", Vector2i(74, 34), DOWN],
	["expect", Vector2i(60, 30), ChapterMap.Block.EYE_DOOR],
	["chest", "B"],
	["chest", "H"],
	["chest", "F"],
	["chest", "D"],
	# Depósito (0,1): o osso liga a placa da ilha no meio do gelo, e a volta
	# pelo chão firme chega à grade verde a tempo.
	["throw", Vector2i(9, 18), UP, 5],
	["go", Vector2i(3, 12)],
	["chest", "C"],
	["go", Vector2i(1, 13)],
	# Cata-ventos (1,1): um atrás da parede de fogo, outro na ilha.
	["blow", Vector2i(22, 14), UP, 50],
	["blow", Vector2i(22, 14), UP, 80],
	["blow", Vector2i(35, 11), RIGHT, 80],
	["expect", Vector2i(20, 10), ChapterMap.Block.PINWHEEL_DOOR],
	# Trilhas (2,2): o cata-vento abre a porta do eixo.
	["blow", Vector2i(42, 24), UP, 80],
	["expect", Vector2i(40, 20), ChapterMap.Block.PINWHEEL_DOOR],
	# Polias (3,2): o cata-vento da ilha.
	["blow", Vector2i(75, 21), RIGHT, 80],
	["expect", Vector2i(60, 20), ChapterMap.Block.PINWHEEL_DOOR],
	# Engrenagem leste (4,1): o vento leva a bomba à parede rachada.
	["bomb", Vector2i(88, 16), UP],
	["wait", 60],
	["cleared", "9"],
	["chest", "E"],
	# Sótão (3,0): o cata-vento da ilha e o do nicho atrás da parede de fogo.
	["blow", Vector2i(77, 3), UP, 80],
	["blow", Vector2i(66, 4), DOWN, 50],
	["blow", Vector2i(66, 4), DOWN, 80],
	["expect", Vector2i(60, 0), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "K"],
	["boss"],
]

const SKY_TOWER := [
	["chest", "A"],
	# Entrada oeste (0,4): o olho do outro lado do buraco.
	["throw", Vector2i(7, 43), LEFT],
	["expect", Vector2i(0, 40), ChapterMap.Block.EYE_DOOR],
	["chest", "B"],
	# Sala do cata-vento (4,4).
	["blow", Vector2i(93, 47), RIGHT, 80],
	["expect", Vector2i(80, 40), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "E"],
	["chest", "C"],
	["chest", "D"],
	["chest", "F"],
	# A ilha da placa (4,2): pousar nela e voar até a grade verde aberta.
	["go", Vector2i(89, 25)],
	["go", Vector2i(94, 25)],
	["chest", "G"],
	# O olho do outro lado do buraco (3,1) abre a porta do olho.
	["throw", Vector2i(70, 13), UP],
	["expect", Vector2i(60, 10), ChapterMap.Block.EYE_DOOR],
	["chest", "H"],
	["boss"],
]

const MINE := [
	["chest", "A"],
	["chest", "E"],
	["chest", "B"],
	# O olho na ilha de buracos (2,3).
	["throw", Vector2i(49, 37), UP],
	["expect", Vector2i(40, 30), ChapterMap.Block.EYE_DOOR],
	# Os dois cata-ventos (3,3).
	["blow", Vector2i(64, 33), UP, 80],
	["blow", Vector2i(64, 35), DOWN, 80],
	["expect", Vector2i(60, 30), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "D"],
	["chest", "L"],
	# Ventilação (4,2): a chama na tocha do lado de cá, a guia até a ilha e a
	# chama na tocha de lá, antes que a primeira apague.
	["fire", Vector2i(91, 23), UP],
	["leash", Vector2i(91, 25), RIGHT, 5],
	["fire", Vector2i(98, 23), UP],
	["expect", Vector2i(80, 20), ChapterMap.Block.TORCH_DOOR],
	["chest", "C"],
	# O bloco encostado (4,3): a guia o puxa, e ele vai ao interruptor.
	["leash", Vector2i(92, 34), RIGHT],
	["push", Vector2i(98, 34), LEFT, 700],
	["cleared", "g"],
	# A corrida (1,2): a placa longe e a guia pela grade verde.
	["go", Vector2i(35, 27)],
	["leash", Vector2i(30, 25), LEFT],
	["chest", "G"],
	["boss"],
]

const KEEP := [
	["chest", "B"],
	["chest", "E"],
	# Galeria dos olhos (1,4).
	["throw", Vector2i(28, 44), UP],
	["throw", Vector2i(26, 48), LEFT],
	["expect", Vector2i(20, 40), ChapterMap.Block.EYE_DOOR],
	["chest", "A"],
	# Galeria do fogo (3,4): dois cata-ventos, um atrás da parede de fogo.
	["blow", Vector2i(64, 44), UP, 80],
	["blow", Vector2i(73, 42), RIGHT, 50],
	["cleared", "5"],
	["blow", Vector2i(73, 42), RIGHT, 80],
	["expect", Vector2i(60, 40), ChapterMap.Block.PINWHEEL_DOOR],
	# Torre leste (4,3): a guia puxa o bloco, e ele vai ao interruptor.
	["leash", Vector2i(92, 34), RIGHT],
	["push", Vector2i(98, 34), LEFT, 700],
	["chest", "C"],
	["chest", "F"],
	["chest", "D"],
	["chest", "H"],
	["chest", "K"],
	# Passarela (3,2): a placa do alto da coluna oeste abre a grade verde da
	# saída leste, e o voo planado de dez casas chega a ela a tempo. A placa
	# do corredor abre a volta.
	["go", Vector2i(61, 21)],
	["chest", "G"],
	["go", Vector2i(77, 25)],
	# Antessala (2,2): do píer, o lança-chamas acende as três tochas juntas.
	["jet", Vector2i(43, 24), UP, 40],
	["expect", Vector2i(40, 20), ChapterMap.Block.TORCH_DOOR],
	["boss"],
]

const ROUTES := {
	0: TUTORIAL,
	1: CHAPTER_ONE,
	2: CHAPTER_TWO,
	3: CHAPTER_THREE,
	4: KENNEL,
	5: WINDMILL,
	6: SKY_TOWER,
	7: MINE,
	8: KEEP,
}


static func route(number: int) -> Array:
	return ROUTES.get(number, [])
