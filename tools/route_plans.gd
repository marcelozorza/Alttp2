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
## - ["blow", casa, direção, ticks]: sopra a ventarola. Um quinto argumento, true,
##   sopra andando para o alvo, contra o vento.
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
	# Entrada: o bloco vai ao botão e a grade abre.
	["push", Vector2i(39, 36), LEFT, 400],
	# O cofre da bomba e, com ela, o armário do coração ao lado.
	["chest", "A"],
	["chest", "B"],
	# A capela da chama, a oeste, e o gelo do coração.
	["chest", "C"],
	["chest", "D"],
	# A mola, a leste, e a volta por cima até o terraço do salão. O coração F fica
	# atrás da parede rachada do terraço.
	["chest", "E"],
	["chest", "F"],
	["boss"],
]

# --- Capítulo 1, o castelo ---------------------------------------------

const CHAPTER_ONE := [
	["chest", "A"],
	["chest", "B"],
	# Arsenal: o bloco vai ao interruptor.
	["push", Vector2i(13, 35), LEFT, 400],
	["chest", "C"],
	# Cozinha: o cristal de fora abre a azul, e o de dentro, a laranja.
	["sword", Vector2i(69, 37), UP],
	["expect", Vector2i(60, 29), ChapterMap.Block.BARRIER],
	["chest", "D"],
	["sword", Vector2i(69, 32), DOWN],
	["expect", Vector2i(60, 29), ChapterMap.Block.BARRIER_ALT],
	["chest", "O"],
	["sword", Vector2i(69, 32), DOWN],
	# Adega e brasas: três tochas de 4 s.
	["chest", "G"],
	["chest", "E"],
	["flame", Vector2i(46, 61), DOWN],
	["flame", Vector2i(36, 61), DOWN],
	["flame", Vector2i(36, 60), UP],
	["wait", 30],
	["expect", Vector2i(30, 56), ChapterMap.Block.TORCH_DOOR],
	["chest", "H"],
	["chest", "I"],
	# O poço por trás da parede rachada do pátio.
	["chest", "N"],
	# Torre dos cristais: a volta inteira, três trocas.
	["sword", Vector2i(8, 20), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER],
	["sword", Vector2i(2, 20), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER_ALT],
	["sword", Vector2i(2, 24), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER],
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
	["go", Vector2i(56, 60)],
	["go", Vector2i(57, 60)],
	["hold", Vector2i(1, -1), 42],
	["hold", RIGHT, 120],
	["chest", "A"],
	["go", Vector2i(75, 58)],
	["go", Vector2i(76, 58)],
	["go", Vector2i(72, 62)],
	# Gruta do vento: os três ventiladores levam o Giorgino a tempo.
	["go", Vector2i(22, 62)],
	["go", Vector2i(21, 63)],
	["hold", RIGHT, 90],
	["hold", UP, 60],
	["hold", LEFT, 110],
	["chest", "K"],
	["go", Vector2i(17, 58)],
	["go", Vector2i(18, 58)],
	["go", Vector2i(22, 57)],
	# Lago: uma tocha da ponta do píer, e as outras duas da ilhota do outro lado do
	# gelo.
	["flame", Vector2i(44, 47), LEFT],
	["flame", Vector2i(52, 47), RIGHT],
	["flame", Vector2i(52, 47), DOWN],
	["wait", 30],
	["expect", Vector2i(22, 22), ChapterMap.Block.TORCH_DOOR],
	["chest", "B"],
	# Galeria leste: a volta com o vento a favor, da placa até a grade.
	["go", Vector2i(69, 43)],
	["go", Vector2i(70, 43)],
	["hold", UP, 45],
	["hold", RIGHT, 92],
	["hold", DOWN, 60],
	["chest", "E"],
	["go", Vector2i(86, 47)],
	["go", Vector2i(83, 44)],
	# Galeria oeste: o bloco pesado abre a grade da escadaria.
	["push", Vector2i(4, 36), RIGHT, 480],
	["chest", "J"],
	# Forja: as três tochas numa corrida em volta do altar.
	["flame", Vector2i(4, 21), UP],
	["flame", Vector2i(6, 21), RIGHT],
	["flame", Vector2i(17, 21), UP],
	["wait", 30],
	["expect", Vector2i(0, 12), ChapterMap.Block.TORCH_DOOR],
	["chest", "D"],
	# Do outro lado da muralha.
	["chest", "H"],
	["chest", "I"],
	["chest", "F"],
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
	["chest", "B"],
	# Ala oeste: o olho na ilha.
	["throw", Vector2i(28, 15), DOWN],
	["expect", Vector2i(20, 2), ChapterMap.Block.EYE_DOOR],
	["chest", "F"],
	["chest", "D"],
	# Eixo: os quatro cata-ventos, um por ala. O do sudoeste, atrás da parede de fogo.
	["blow", Vector2i(42, 30), RIGHT, 80],
	# O do noroeste, do outro lado do buraco.
	["blow", Vector2i(43, 16), DOWN, 80],
	["chest", "C"],
	["expect", Vector2i(76, 0), ChapterMap.Block.SHUTTER],
	# O do nordeste, no gelo, com as costas na parede.
	["blow", Vector2i(62, 16), LEFT, 80],
	# Depósito: o osso liga a placa da ilha.
	["throw", Vector2i(96, 37), LEFT, 5],
	["go", Vector2i(100, 35)],
	["chest", "E"],
	["go", Vector2i(104, 35)],
	["go", Vector2i(100, 37)],
	# O do sudeste, contra o vento.
	["blow", Vector2i(59, 30), UP, 80, true],
	["expect", Vector2i(40, 14), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "H"],
	["chest", "K"],
	["boss"],
]

const SKY_TOWER := [
	# Andar 1: o olho do outro lado do buraco abre a escada.
	["throw", Vector2i(28, 40), UP],
	["expect", Vector2i(0, 36), ChapterMap.Block.EYE_DOOR],
	["chest", "D"],
	# Andar 2: o buraco em cima do cercado da chave A.
	["go", Vector2i(4, 49)],
	["chest", "A"],
	["go", Vector2i(7, 52)],
	["go", Vector2i(11, 49)],
	["chest", "B"],
	# Ventos: o cata-vento da ilha.
	["blow", Vector2i(92, 46), DOWN, 80],
	["expect", Vector2i(76, 38), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "E"],
	# Andar 3: a queda na ilha das orelhas.
	["chest", "C"],
	["chest", "G"],
	["chest", "F"],
	["chest", "H"],
	["go", Vector2i(33, 28)],
	["go", Vector2i(24, 26)],
	["boss"],
]

const MINE := [
	["chest", "A"],
	# Fornalha: do cruzamento das passarelas, a chama alcança as duas tochas.
	["flame", Vector2i(71, 8), LEFT],
	["flame", Vector2i(71, 8), RIGHT],
	["expect", Vector2i(56, 0), ChapterMap.Block.TORCH_DOOR],
	["chest", "D"],
	["chest", "L"],
	# Cata-ventos: um depois do buraco, e o outro atrás da porta do olho.
	["blow", Vector2i(60, 18), UP, 80],
	["throw", Vector2i(68, 22), RIGHT],
	["expect", Vector2i(56, 14), ChapterMap.Block.EYE_DOOR],
	["blow", Vector2i(79, 18), UP, 80],
	["expect", Vector2i(56, 14), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "E"],
	# Ventilação: a tocha do lado de cá, a guia por cima do vento e a tocha de lá,
	# antes que a primeira apague.
	["flame", Vector2i(63, 33), DOWN],
	["leash", Vector2i(63, 33), RIGHT, 5],
	["flame", Vector2i(69, 33), DOWN],
	["expect", Vector2i(56, 30), ChapterMap.Block.TORCH_DOOR],
	["leash", Vector2i(70, 38), LEFT],
	["chest", "C"],
	# O último patamar do poço, contra o vento.
	["leash", Vector2i(46, 35), LEFT],
	# O bloco na ponta do píer: a guia o traz, um puxão por casa, até o interruptor.
	["leash", Vector2i(16, 29), LEFT, 30],
	["leash", Vector2i(16, 29), LEFT, 30],
	["leash", Vector2i(16, 29), LEFT, 30],
	["leash", Vector2i(16, 29), LEFT, 30],
	["leash", Vector2i(16, 29), LEFT, 30],
	["cleared", "g"],
	# A corrida: a placa e a guia pela grade verde.
	["go", Vector2i(20, 42)],
	["go", Vector2i(14, 45)],
	["hold", UP, 12],
	["leash", Vector2i(14, 44), LEFT],
	["chest", "G"],
	["go", Vector2i(4, 46)],
	["leash", Vector2i(9, 44), RIGHT],
	["go", Vector2i(25, 46)],
	["go", Vector2i(30, 46)],
	# Do lado de fora, com a grade já fechada, volta-se pelo poço e pela galeria do
	# bloco.
	["wait", 260],
	["go", Vector2i(20, 39)],
	# O cercado do fundo, pelo buraco do último patamar que cai dentro dele.
	["go", Vector2i(33, 36)],
	["hold", RIGHT, 30],
	["wait", 60],
	["chest", "B"],
	["boss"],
]

const KEEP := [
	["chest", "B"],
	["chest", "E"],
	# Galeria oeste: um olho no meio da lava e outro no fundo do corredor. A guia
	# volta contra o vento, e a torre se sobe até a chave.
	["throw", Vector2i(12, 53), LEFT],
	["throw", Vector2i(12, 57), LEFT],
	["expect", Vector2i(0, 38), ChapterMap.Block.EYE_DOOR],
	["chest", "A"],
	# Pelo alto da muralha: o olho abre a escadaria de volta ao salão.
	["throw", Vector2i(42, 48), UP],
	["expect", Vector2i(24, 46), ChapterMap.Block.EYE_DOOR],
	# Galeria leste: dois cata-ventos, um na lava e um atrás da parede de fogo.
	["blow", Vector2i(96, 52), RIGHT, 80],
	["blow", Vector2i(95, 54), DOWN, 50],
	["cleared", "5"],
	["blow", Vector2i(95, 56), DOWN, 80],
	["expect", Vector2i(84, 38), ChapterMap.Block.PINWHEEL_DOOR],
	# Torre leste: a guia puxa o bloco, e ele vai pela ponte ao interruptor.
	["leash", Vector2i(102, 28), UP],
	["push", Vector2i(102, 22), DOWN, 700],
	["cleared", "g"],
	["chest", "C"],
	# Pelo alto da muralha: o cata-vento abre a outra escadaria.
	["blow", Vector2i(65, 48), UP, 80],
	["expect", Vector2i(24, 46), ChapterMap.Block.PINWHEEL_DOOR],
	# A coleira, e o coração à vista desde a primeira passada pelo salão.
	["chest", "F"],
	["chest", "D"],
	# Pela muralha de ferro: a ponte quebrada, com o coração na torrinha.
	["chest", "H"],
	# Pelo gelo eterno: a câmara fria, a chave K, a placa e o voo de dez casas até a
	# grade verde.
	["chest", "K"],
	["go", Vector2i(68, 19)],
	["chest", "G"],
	# De volta pelo fosso: o olho abre o caminho rente ao trono, em três voos até o
	# terraço do rei.
	["throw", Vector2i(70, 15), UP],
	["expect", Vector2i(64, 12), ChapterMap.Block.EYE_DOOR],
	["go", Vector2i(65, 22)],
	["go", Vector2i(65, 27)],
	["go", Vector2i(65, 35)],
	# Do píer, o lança-chamas acende as três tochas juntas.
	["jet", Vector2i(47, 36), LEFT, 40],
	["expect", Vector2i(24, 32), ChapterMap.Block.TORCH_DOOR],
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
