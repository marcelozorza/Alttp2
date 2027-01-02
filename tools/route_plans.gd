class_name RoutePlans
## Rotas do piloto automático (tools/route_test.gd), uma por capítulo, de baú
## em baú até o chefe, na ordem em que um jogador faria. Cada passo é um
## Array:
## - ["chest", "A"]: abre o baú com a espada.
## - ["go", casa]: anda até a casa.
## - ["throw", casa, direção]: joga o frisbee daquela casa. Um quarto argumento,
##   em ticks, encurta a espera depois do lance (a corrida até a grade verde
##   que o frisbee abriu na placa).
## - ["fire", casa, direção], ["bomb", casa, direção]: chama e bomba.
## - ["flame", casa, direção]: chama sem esperar a recarga, nas tochas.
## - ["blow", casa, direção, ticks]: sopra a ventarola. Um quinto argumento, a
##   direção em que ele anda enquanto sopra, contra o vento.
## - ["leash", casa, direção]: lança a guia. Um quarto argumento encurta a
##   espera, como no frisbee.
## - ["sword", casa, direção]: golpe da espada, nos guizos.
## - ["push", casa, direção, ticks]: segura a direção, no bloco pesado.
## - ["hold", direção, ticks]: segura a direção de onde estiver, no vento.
## - ["race", [pontos]]: corre pelos pontos, em casas com fração, sem parar em nenhum.
## - ["until", casa, direção]: segura a direção até a linha ou a coluna da casa.
## - ["wait", ticks].
## - ["expect", casa, tipo]: confere que as portas de mecanismo do tipo, na
##   sala da casa, estão abertas.
## - ["boss"]: chega à sala do chefe.
## O caminho entre os passos, os degraus, os buracos, as estacas e os
## bloqueios de ferramenta, o piloto resolve sozinho.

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
	# Cozinha: o guizo de fora abre a azul, e o de dentro, a laranja.
	["sword", Vector2i(69, 37), UP],
	["expect", Vector2i(60, 29), ChapterMap.Block.BARRIER],
	["chest", "D"],
	["sword", Vector2i(68, 33), LEFT],
	["expect", Vector2i(60, 29), ChapterMap.Block.BARRIER_ALT],
	["chest", "O"],
	["sword", Vector2i(68, 33), LEFT],
	# Adega e brasas: três tochas de 4 s.
	["chest", "G"],
	["chest", "E"],
	["flame", Vector2i(46, 61), DOWN],
	["flame", Vector2i(36, 61), DOWN],
	["flame", Vector2i(36, 60), UP],
	["wait", 30],
	["expect", Vector2i(30, 52), ChapterMap.Block.TORCH_DOOR],
	["chest", "H"],
	["chest", "I"],
	# O poço por trás da parede rachada do pátio.
	["chest", "N"],
	# Torre dos guizos: a volta inteira, três trocas.
	["sword", Vector2i(12, 20), RIGHT],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER],
	["sword", Vector2i(2, 20), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER_ALT],
	["sword", Vector2i(2, 24), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER],
	["chest", "K"],
	# Com a mola, de volta ao cômodo do meio, que é o do degrau: mais dois golpes.
	["sword", Vector2i(2, 24), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER_ALT],
	["sword", Vector2i(2, 20), UP],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER],
	["chest", "L"],
	["sword", Vector2i(12, 20), RIGHT],
	["expect", Vector2i(0, 17), ChapterMap.Block.BARRIER_ALT],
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
	# Gruta do vento: os ventiladores levam o Giorgino a tempo.
	["go", Vector2i(13, 62)],
	["race", [Vector2(14.4, 61.9), Vector2(32.4, 61.9), Vector2(32.4, 56.2), Vector2(16.4, 56.2)]],
	["chest", "K"],
	["go", Vector2i(14, 58)],
	["go", Vector2i(15, 58)],
	["go", Vector2i(19, 56)],
	# Lago: uma tocha da ponta do píer, e as outras duas da ilhota do outro lado do
	# gelo.
	["flame", Vector2i(44, 47), LEFT],
	["flame", Vector2i(52, 47), RIGHT],
	["flame", Vector2i(52, 47), DOWN],
	["wait", 30],
	["expect", Vector2i(22, 22), ChapterMap.Block.TORCH_DOOR],
	["chest", "B"],
	# Galeria leste: a volta com o vento a favor, da placa até a grade.
	["go", Vector2i(69, 44)],
	[
		"race",
		[
			Vector2(70.3, 43.6),
			Vector2(70.3, 42.8),
			Vector2(69.8, 41.5),
			Vector2(69.8, 37.85),
			Vector2(84.4, 37.85),
			Vector2(84.4, 46.2)
		]
	],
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
	# A saída da forja, o primeiro gelo grosso que a chama forte derrete.
	["go", Vector2i(14, 23)],
	["go", Vector2i(20, 23)],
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
	["go", Vector2i(80, 46)],
	["go", Vector2i(94, 54)],
	["chest", "B"],
	["go", Vector2i(94, 54)],
	["go", Vector2i(92, 51)],
	["chest", "F"],
	# Oficina: o bloco desce até o interruptor.
	["push", Vector2i(8, 50), DOWN, 400],
	["chest", "H"],
	["chest", "L"],
	["chest", "G"],
	["chest", "E"],
	["chest", "C"],
	["chest", "D"],
	["chest", "J"],
	# Cofre: abre a parede rachada, liga a placa e corre até a chave grande.
	["go", Vector2i(111, 39)],
	["go", Vector2i(119, 36)],
	["chest", "I"],
	# Arena: as levas guardam a espada forte.
	["chest", "M"],
	["expect", Vector2i(2, 12), ChapterMap.Block.SHUTTER],
	["boss"],
]

# --- Dungeons 4 a 8 ----------------------------------------------------

const KENNEL := [
	# Entrada: a porteira do oeste está aberta. Canis: o guizo da casa do gelo abre a
	# azul.
	["sword", Vector2i(16, 42), RIGHT],
	["expect", Vector2i(8, 32), ChapterMap.Block.BARRIER],
	["chest", "D"],
	["chest", "B"],
	# Casa do frisbee: o guizo roxo do outro lado do buraco abre o atalho para o
	# pátio.
	["throw", Vector2i(59, 32), RIGHT],
	["expect", Vector2i(48, 30), ChapterMap.Block.EYE_DOOR],
	["chest", "A"],
	# Rua de baixo: a espada no guizo abre o portão laranja e as baias.
	["sword", Vector2i(37, 49), UP],
	["expect", Vector2i(28, 42), ChapterMap.Block.BARRIER_ALT],
	# Rua do meio: o frisbee pela janela de fora abre a jaula, e pela de dentro, a
	# saída dela.
	["throw", Vector2i(30, 32), UP],
	["expect", Vector2i(28, 26), ChapterMap.Block.BARRIER],
	["throw", Vector2i(33, 29), LEFT],
	["expect", Vector2i(28, 26), ChapterMap.Block.BARRIER_ALT],
	# Rua de cima: o guizo ao lado da cerca azul abre a arena.
	["sword", Vector2i(44, 21), RIGHT],
	["expect", Vector2i(28, 10), ChapterMap.Block.BARRIER],
	["chest", "E"],
	["expect", Vector2i(48, 18), ChapterMap.Block.SHUTTER],
	# Poço: o guizo roxo do nicho abre a passagem para as tochas.
	["throw", Vector2i(15, 28), UP],
	["expect", Vector2i(4, 20), ChapterMap.Block.EYE_DOOR],
	# Tochas: a pira atrás da azul, o guizo, que só o frisbee alcança, e a pira atrás
	# da laranja.
	["flame", Vector2i(11, 10), UP],
	["throw", Vector2i(14, 10), UP],
	["expect", Vector2i(0, 6), ChapterMap.Block.BARRIER_ALT],
	["flame", Vector2i(17, 10), UP],
	["wait", 30],
	["expect", Vector2i(0, 6), ChapterMap.Block.TORCH_DOOR],
	["chest", "F"],
	# Rua do meio: na volta, a jaula está aberta por cima, e o frisbee pela janela de
	# dentro abre por baixo.
	["throw", Vector2i(33, 29), LEFT],
	["expect", Vector2i(28, 26), ChapterMap.Block.BARRIER],
	["chest", "H"],
	["chest", "C"],
	# De volta para cima: o guizo da rua de baixo, e os dois da jaula, como na
	# primeira vez.
	["sword", Vector2i(37, 49), UP],
	["expect", Vector2i(28, 42), ChapterMap.Block.BARRIER_ALT],
	["throw", Vector2i(30, 32), UP],
	["expect", Vector2i(28, 26), ChapterMap.Block.BARRIER],
	["throw", Vector2i(33, 29), LEFT],
	["expect", Vector2i(28, 26), ChapterMap.Block.BARRIER_ALT],
	["sword", Vector2i(44, 21), RIGHT],
	["expect", Vector2i(28, 10), ChapterMap.Block.BARRIER],
	# Torre: o guizo roxo, e o das cercas pela janela do norte, que abre a laranja, e
	# pela do sul.
	["throw", Vector2i(34, 12), LEFT],
	["expect", Vector2i(28, 10), ChapterMap.Block.EYE_DOOR],
	["throw", Vector2i(66, 7), DOWN],
	["expect", Vector2i(48, 3), ChapterMap.Block.BARRIER_ALT],
	["throw", Vector2i(66, 11), UP],
	["expect", Vector2i(48, 3), ChapterMap.Block.BARRIER],
	["chest", "I"],
	# A placa abre a grade verde, de volta ao salão.
	["go", Vector2i(59, 14)],
	["go", Vector2i(53, 13)],
	["boss"],
]

const WINDMILL := [
	# Entrada: o coração do outro lado do vento, segurando para cima contra ele.
	["go", Vector2i(43, 46)],
	["race", [Vector2(51.2, 46.3)]],
	["chest", "H"],
	["go", Vector2i(51, 46)],
	["race", [Vector2(43.5, 46.3)]],
	# Ala sul: a placa, e a corrida com o vento nas costas até a grade.
	["go", Vector2i(31, 53)],
	["race", [Vector2(30.4, 52.9), Vector2(12, 52.9), Vector2(11.4, 53.4), Vector2(6.4, 53.4)]],
	["go", Vector2i(2, 51)],
	["chest", "A"],
	["go", Vector2i(2, 51)],
	# Ala oeste: o guizo roxo no meio do redemoinho.
	["throw", Vector2i(10, 23), DOWN],
	["expect", Vector2i(0, 14), ChapterMap.Block.EYE_DOOR],
	["chest", "B"],
	["chest", "F"],
	# Celeiro: o primeiro cata-vento abre a grade, e o primeiro fogo.
	["blow", Vector2i(16, 7), UP, 80],
	["expect", Vector2i(0, 0), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "D"],
	["chest", "C"],
	["expect", Vector2i(64, 2), ChapterMap.Block.SHUTTER],
	["go", Vector2i(76, 12)],
	# Os quatro cata-ventos da mó, um por ala. O do nordeste, no gelo, com as costas
	# na parede.
	["blow", Vector2i(50, 17), DOWN, 80],
	# O do noroeste, do outro lado do buraco.
	["blow", Vector2i(23, 19), RIGHT, 80],
	# O do sudoeste, atrás da parede de fogo.
	["blow", Vector2i(23, 40), UP, 110],
	# Lago: atravessar as três faixas longe dos buracos.
	["go", Vector2i(58, 21)],
	["go", Vector2i(63, 20)],
	["go", Vector2i(68, 20)],
	["go", Vector2i(73, 21)],
	# Depósito: o guizo roxo no meio do buraco.
	["throw", Vector2i(88, 34), LEFT],
	["expect", Vector2i(76, 30), ChapterMap.Block.EYE_DOOR],
	["chest", "E"],
	# O do sudeste, no canto em que o vento segura quem sopra contra a parede.
	["go", Vector2i(53, 38)],
	["hold", DOWN, 10],
	["blow", Vector2i(53, 38), LEFT, 80],
	["hold", DOWN, 30],
	["expect", Vector2i(20, 16), ChapterMap.Block.PINWHEEL_DOOR],
	["go", Vector2i(73, 21)],
	["go", Vector2i(68, 20)],
	["go", Vector2i(63, 20)],
	["go", Vector2i(58, 21)],
	["chest", "K"],
	# Sótão: apagar o fogo antes de o vento levar até ele.
	["blow", Vector2i(66, 60), RIGHT, 50],
	["go", Vector2i(72, 63)],
	["hold", UP, 200],
	["blow", Vector2i(70, 56), LEFT, 50],
	["boss"],
]

const SKY_TOWER := [
	# Andar 1: a parede de fogo, e a primeira queda, para o jardim do térreo.
	["chest", "D"],
	["throw", Vector2i(68, 64), RIGHT],
	["expect", Vector2i(44, 54), ChapterMap.Block.EYE_DOOR],
	# A chave do corredor do sul, e o guizo roxo da torrinha, que abre a escada.
	["chest", "E"],
	["throw", Vector2i(10, 54), RIGHT],
	["expect", Vector2i(0, 44), ChapterMap.Block.EYE_DOOR],
	# Andar 2: a queda no cercado da chave A.
	["chest", "A"],
	["go", Vector2i(5, 59)],
	["go", Vector2i(8, 58)],
	# Os dois cata-ventos, um de cada beira do poço.
	["blow", Vector2i(50, 45), RIGHT, 80],
	["blow", Vector2i(63, 49), UP, 80],
	["expect", Vector2i(40, 32), ChapterMap.Block.PINWHEEL_DOOR],
	# Andar 3: do trampolim se cai na ilha das orelhas.
	["chest", "C"],
	# Das nuvens do andar 3, o cercado do coração do andar 2.
	["chest", "B"],
	["throw", Vector2i(58, 33), RIGHT],
	["expect", Vector2i(40, 32), ChapterMap.Block.EYE_DOOR],
	# As colunas, e as duas tochas do andar 3 num voo só.
	["chest", "F"],
	["flame", Vector2i(10, 20), UP],
	["flame", Vector2i(12, 29), DOWN],
	["expect", Vector2i(0, 10), ChapterMap.Block.TORCH_DOOR],
	# Andar 4: a queda do alto da torre até o chão, pela chaminé, com um pouso na
	# varanda do meio.
	["go", Vector2i(58, 14)],
	["chest", "G"],
	# As duas portas e os ventos, até a chave grande.
	["chest", "H"],
	["go", Vector2i(30, 29)],
	["go", Vector2i(34, 22)],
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
	# Cata-ventos: um depois do buraco, e o outro atrás da porta do guizo roxo.
	["blow", Vector2i(60, 18), UP, 80],
	["throw", Vector2i(65, 22), RIGHT],
	["expect", Vector2i(56, 14), ChapterMap.Block.EYE_DOOR],
	["blow", Vector2i(79, 18), UP, 80],
	["expect", Vector2i(56, 14), ChapterMap.Block.PINWHEEL_DOOR],
	["chest", "E"],
	# A lição da guia, na saída da sala dela, e o guizo que abre a volta.
	["leash", Vector2i(41, 27), RIGHT],
	["throw", Vector2i(52, 26), RIGHT],
	["expect", Vector2i(32, 0), ChapterMap.Block.EYE_DOOR],
	# Ventilação: a tocha do lado de cá, a guia e a tocha de lá, antes que a primeira
	# apague.
	["flame", Vector2i(63, 34), DOWN],
	["leash", Vector2i(63, 32), RIGHT, 5],
	["flame", Vector2i(69, 34), DOWN],
	["expect", Vector2i(56, 30), ChapterMap.Block.TORCH_DOOR],
	["leash", Vector2i(70, 37), LEFT],
	["chest", "C"],
	# O último patamar do poço.
	["leash", Vector2i(46, 34), LEFT],
	# O bloco na plataforma: chega-se com a guia, e ele se empurra até o interruptor.
	["leash", Vector2i(16, 27), LEFT],
	["go", Vector2i(5, 29)],
	["hold", RIGHT, 220],
	["cleared", "g"],
	["leash", Vector2i(11, 30), RIGHT],
	# A corrida: a placa e a guia pela grade verde.
	["go", Vector2i(20, 42)],
	["go", Vector2i(14, 43)],
	["leash", Vector2i(14, 43), LEFT],
	["chest", "G"],
	["go", Vector2i(4, 46)],
	["leash", Vector2i(9, 45), RIGHT],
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
	# A oeste da adega, a bomba abre a parede rachada na frente do coração.
	["chest", "M"],
	["chest", "E"],
	# Galeria oeste: um guizo roxo no meio da lava e outro no fundo do corredor. A
	# guia volta contra o vento, e a torre se sobe até a chave.
	["throw", Vector2i(12, 53), LEFT],
	["throw", Vector2i(12, 57), LEFT],
	["expect", Vector2i(0, 38), ChapterMap.Block.EYE_DOOR],
	["chest", "A"],
	# Pelo alto da muralha: o guizo roxo abre a escadaria de volta ao salão.
	["throw", Vector2i(42, 48), UP],
	["expect", Vector2i(24, 46), ChapterMap.Block.EYE_DOOR],
	# Galeria leste: dois cata-ventos, um na lava e um atrás da parede de fogo.
	["blow", Vector2i(96, 52), RIGHT, 80],
	["blow", Vector2i(95, 54), DOWN, 50],
	["cleared", "5"],
	["blow", Vector2i(95, 56), DOWN, 80],
	["expect", Vector2i(84, 38), ChapterMap.Block.PINWHEEL_DOOR],
	# Torre leste: a guia puxa o bloco, e ele vai pela ponte ao interruptor.
	["push", Vector2i(102, 22), DOWN, 900],
	["cleared", "g"],
	["chest", "C"],
	# Pelo alto da muralha: o cata-vento abre a outra escadaria.
	["blow", Vector2i(65, 48), UP, 80],
	["expect", Vector2i(24, 46), ChapterMap.Block.PINWHEEL_DOOR],
	# As Orelhas x2, e o coração à vista desde a primeira passada pelo salão.
	["chest", "F"],
	["chest", "D"],
	# A ponte quebrada: três buracos negros até o Fogo x3.
	["chest", "I"],
	# Pelo gelo eterno: a câmara fria, a Bomba x3 na ilha e a chave K atrás do ferro.
	["chest", "J"],
	["chest", "K"],
	# O coração da torrinha da ponte, que a Bomba x3 abre.
	["chest", "H"],
	# A placa e o voo de oito casas até a grade verde, o cofre, e o tesouro atrás do
	# cão de três cabeças.
	["go", Vector2i(70, 19)],
	["chest", "L"],
	["expect", Vector2i(108, 0), ChapterMap.Block.SHUTTER],
	["chest", "G"],
	# De volta: o guizo roxo abre o caminho rente ao trono, até o terraço do rei.
	["throw", Vector2i(70, 15), UP],
	["expect", Vector2i(64, 12), ChapterMap.Block.EYE_DOOR],
	["go", Vector2i(66, 18)],
	["go", Vector2i(66, 25)],
	["go", Vector2i(66, 33)],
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
