class_name FusionBenchData
## Bancada da coleira de fusão e das três combinações (items/fusion.gd). Não
## faz parte do jogo: fica em tools/, fora do exe, e só o teste
## tools/fusion_test.gd a abre. Quatro salas de uma tela em fila:
##
## 0. O início, o baú da coleira e a muralha de ferro na porta, que só a
##    bazuca abre.
## 1. Quatro tochas juntas, para o lança-chamas acender de uma vez, um gelo
##    grosso e o gelo eterno de 2 por 2 na porta.
## 2. Uma faixa de 8 casas de abismo de cima a baixo, que só o voo planado
##    atravessa.
## 3. O chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/fusion_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"################################################################################",
	"#..................##..................##....````````......##..................#",
	"#...A..............##..................##....````````......##..................#",
	"#..................##....//............##....````````......##..................#",
	"#.................1..................22......````````.................*........#",
	"#..@..............1......//..........22......````````..........................#",
	"#..................##..................##....````````......##..................#",
	"#..................##..........33......##....````````......##..................#",
	"#..................##..........33......##....````````......##..................#",
	"################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.IRON_WALL,
	"2": ChapterMap.Block.ETERNAL_ICE,
	"3": ChapterMap.Block.THICK_ICE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.FUSION,
}

const STARTING_TOOLS := [Item.Id.BOMB, Item.Id.FIRE, Item.Id.FAN, Item.Id.EARS]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
