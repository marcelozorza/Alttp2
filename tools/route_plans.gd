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
## - ["expect", tela, tipo]: confere que as portas de mecanismo do tipo, na
##   sala da tela, estão abertas.
## - ["boss"]: chega à sala do chefe.
## O caminho entre os passos, os degraus, os buracos, o abismo, as estacas e
## os bloqueios de ferramenta, o piloto resolve sozinho.

const UP := Vector2i.UP
const DOWN := Vector2i.DOWN
const LEFT := Vector2i.LEFT
const RIGHT := Vector2i.RIGHT

# --- Capítulo 1, o castelo ---------------------------------------------

const CHAPTER_ONE := [
	["chest", "A"],
	["chest", "C"],
	["chest", "D"],
	["chest", "E"],
	["chest", "G"],
	# Galeria oeste (1,4): três tochas de 4 s e a porta amarela do coração.
	["flame", Vector2i(31, 48), RIGHT],
	["flame", Vector2i(21, 45), UP],
	["flame", Vector2i(21, 45), DOWN],
	["wait", 30],
	["expect", Vector2i(1, 4), ChapterMap.Block.TORCH_DOOR],
	["chest", "B"],
	# Nicho da chave (4,3): o bloco vai ao interruptor.
	["push", Vector2i(89, 37), LEFT, 400],
	["chest", "H"],
	["chest", "O"],
	# Sala dos cristais (0,2): pela laranja aberta até o cristal de dentro,
	# que abre a azul da chave; de novo, para sair.
	["sword", Vector2i(13, 24), UP],
	["expect", Vector2i(0, 2), ChapterMap.Block.BARRIER],
	["chest", "P"],
	["sword", Vector2i(13, 24), UP],
	["chest", "I"],
	["chest", "K"],
	["chest", "J"],
	["chest", "N"],
	["chest", "F"],
	["chest", "L"],
	["boss"],
]

# --- Capítulo 2, a geleira ---------------------------------------------

const CHAPTER_TWO := [
	# Galeria oeste (1,4): a placa longe, e três ventiladores levam o Giorgino
	# em volta da ilha até a grade verde, a tempo. Por cima, pelo gelo, o
	# vento contra não deixa chegar.
	["go", Vector2i(37, 42)],
	["hold", DOWN, 52],
	["hold", LEFT, 92],
	["hold", UP, 6],
	["hold", LEFT, 8],
	["hold", UP, 40],
	["chest", "A"],
	# A placa de dentro abre a grade para sair.
	["go", Vector2i(23, 41)],
	["go", Vector2i(23, 45)],
	# Galeria leste (3,4): três tochas, duas de um lado do lago de gelo e
	# uma do outro, e a porta amarela da chave.
	["flame", Vector2i(72, 44), UP],
	["flame", Vector2i(61, 44), UP],
	["flame", Vector2i(61, 44), DOWN],
	["wait", 30],
	["expect", Vector2i(3, 4), ChapterMap.Block.TORCH_DOOR],
	["chest", "B"],
	["chest", "H"],
	["chest", "D"],
	["chest", "E"],
	["chest", "K"],
	["chest", "F"],
	["chest", "C"],
	["chest", "G"],
	["chest", "I"],
	["push", Vector2i(89, 26), LEFT, 400],
	["chest", "J"],
	["boss"],
]

# --- Capítulo 3, a pedreira --------------------------------------------

const CHAPTER_THREE := [
	["chest", "A"],
	# Galeria leste (3,4): a placa no estrado, e a descida até a grade verde.
	["go", Vector2i(77, 41)],
	["chest", "B"],
	# A placa de dentro abre a grade para sair.
	["go", Vector2i(61, 48)],
	["go", Vector2i(67, 46)],
	["chest", "F"],
	["push", Vector2i(30, 35), LEFT, 400],
	["chest", "H"],
	["chest", "C"],
	["chest", "L"],
	["chest", "G"],
	["chest", "J"],
	["chest", "K"],
	["chest", "E"],
	["chest", "D"],
	["chest", "I"],
	# Nicho norte (1,0): a arena das levas guarda a espada forte.
	["chest", "M"],
	["expect", Vector2i(1, 0), ChapterMap.Block.SHUTTER],
	["boss"],
]

# --- Dungeons 4 a 8 ----------------------------------------------------

const KENNEL := [
	["chest", "A"],
	["chest", "D"],
	["chest", "E"],
	["chest", "B"],
	# Canil central (2,2): o olho do outro lado do buraco.
	["throw", Vector2i(41, 24), UP],
	["expect", Vector2i(2, 2), ChapterMap.Block.EYE_DOOR],
	# Depósito (0,2): a chama na tocha do canto, o osso em brasa leva o fogo
	# às duas tochas do fundo dos corredores, uma para cima e outra para o
	# lado, antes que a primeira apague.
	["fire", Vector2i(8, 26), UP],
	["throw", Vector2i(8, 26), UP],
	["throw", Vector2i(7, 25), RIGHT],
	["expect", Vector2i(0, 2), ChapterMap.Block.TORCH_DOOR],
	["chest", "C"],
	# Pátio das tochas (2,1): a chama na boca, o osso leva o fogo ao fundo.
	["fire", Vector2i(55, 16), UP],
	["throw", Vector2i(55, 16), UP],
	["expect", Vector2i(2, 1), ChapterMap.Block.TORCH_DOOR],
	# Sala dos cristais (1,1): o cristal leste abre a azul, o oeste a laranja.
	["throw", Vector2i(35, 15), UP],
	["throw", Vector2i(25, 15), DOWN],
	# Canil dos fundos (0,1): o osso liga a placa da ilha, e a grade verde
	# abre o cercado da chave. A placa de dentro abre a saída.
	["throw", Vector2i(6, 14), RIGHT, 5],
	["go", Vector2i(3, 13)],
	["chest", "F"],
	["go", Vector2i(2, 14)],
	["throw", Vector2i(25, 15), DOWN],
	# Jaula do olho (3,1).
	["throw", Vector2i(77, 14), UP],
	["push", Vector2i(73, 17), LEFT, 360],
	["throw", Vector2i(62, 15), DOWN],
	["expect", Vector2i(3, 1), ChapterMap.Block.EYE_DOOR],
	["chest", "H"],
	["expect", Vector2i(4, 1), ChapterMap.Block.SHUTTER],
	# Torre (3,0): o cristal atrás da barreira laranja.
	["throw", Vector2i(64, 6), UP],
	["chest", "I"],
	["boss"],
]

const WINDMILL := [
	["chest", "A"],
	# Engrenagens (3,3): o olho na ilha de buracos.
	["throw", Vector2i(74, 34), DOWN],
	["expect", Vector2i(3, 3), ChapterMap.Block.EYE_DOOR],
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
	["expect", Vector2i(1, 1), ChapterMap.Block.PINWHEEL_DOOR],
	# Trilhas (2,2): o cata-vento abre a porta do eixo.
	["blow", Vector2i(42, 24), UP, 80],
	["expect", Vector2i(2, 2), ChapterMap.Block.PINWHEEL_DOOR],
	# Polias (3,2): o cata-vento da ilha.
	["blow", Vector2i(75, 21), RIGHT, 80],
	["expect", Vector2i(3, 2), ChapterMap.Block.PINWHEEL_DOOR],
	# Engrenagem leste (4,1): o vento leva a bomba à parede rachada.
	["bomb", Vector2i(88, 16), UP],
	["wait", 60],
	["cleared", "9"],
	["chest", "E"],
	# Sótão (3,0): o cata-vento da ilha e o do nicho atrás da parede de fogo.
	["blow", Vector2i(77, 3), UP, 80],
	["blow", Vector2i(66, 4), DOWN, 50],
	["blow", Vector2i(66, 4), DOWN, 80],
	["expect", Vector2i(3, 0), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "K"],
	["boss"],
]

const SKY_TOWER := [
	["chest", "A"],
	# Entrada oeste (0,4): o olho do outro lado do buraco.
	["throw", Vector2i(7, 43), LEFT],
	["expect", Vector2i(0, 4), ChapterMap.Block.EYE_DOOR],
	["chest", "B"],
	# Sala do cata-vento (4,4).
	["blow", Vector2i(93, 47), RIGHT, 80],
	["expect", Vector2i(4, 4), ChapterMap.Block.PINWHEEL_DOOR],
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
	["expect", Vector2i(3, 1), ChapterMap.Block.EYE_DOOR],
	["chest", "H"],
	["boss"],
]

const MINE := [
	["chest", "A"],
	["chest", "E"],
	["chest", "B"],
	# O olho na ilha de buracos (2,3).
	["throw", Vector2i(49, 37), UP],
	["expect", Vector2i(2, 3), ChapterMap.Block.EYE_DOOR],
	# Os dois cata-ventos (3,3).
	["blow", Vector2i(64, 33), UP, 80],
	["blow", Vector2i(64, 35), DOWN, 80],
	["expect", Vector2i(3, 3), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "D"],
	["chest", "L"],
	# Ventilação (4,2): a chama na tocha do lado de cá, a guia até a ilha e a
	# chama na tocha de lá, antes que a primeira apague.
	["fire", Vector2i(91, 23), UP],
	["leash", Vector2i(91, 25), RIGHT, 5],
	["fire", Vector2i(98, 23), UP],
	["expect", Vector2i(4, 2), ChapterMap.Block.TORCH_DOOR],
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
	["expect", Vector2i(1, 4), ChapterMap.Block.EYE_DOOR],
	["chest", "A"],
	# Galeria do fogo (3,4): dois cata-ventos, um atrás da parede de fogo.
	["blow", Vector2i(64, 44), UP, 80],
	["blow", Vector2i(73, 42), RIGHT, 50],
	["cleared", "5"],
	["blow", Vector2i(73, 42), RIGHT, 80],
	["expect", Vector2i(3, 4), ChapterMap.Block.PINWHEEL_DOOR],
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
	["expect", Vector2i(2, 2), ChapterMap.Block.TORCH_DOOR],
	["boss"],
]


static func route(number: int) -> Array:
	match number:
		1:
			return CHAPTER_ONE
		2:
			return CHAPTER_TWO
		3:
			return CHAPTER_THREE
		4:
			return KENNEL
		5:
			return WINDMILL
		6:
			return SKY_TOWER
		7:
			return MINE
		8:
			return KEEP
	return []
