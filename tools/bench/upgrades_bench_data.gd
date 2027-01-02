class_name UpgradesBenchData
## Bancada das três melhorias do castelo final, as Orelhas x2, o Fogo x3 e a Bomba x3. Não faz
## parte do jogo: fica em tools/, fora do exe, e só os testes (tools/upgrades_test.gd e
## tools/sfx_test.gd) a abrem. Quatro salas de uma tela em fila:
##
## 0. O início, os três baús e a muralha de ferro na porta, que só a Bomba x3 abre.
## 1. Um gelo grosso e, na porta, o gelo eterno, que só o Fogo x3 derrete.
## 2. Um buraco negro de 8 casas de cima a baixo, que só as Orelhas x2 atravessam.
## 3. O chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/upgrades_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"################################################################################",
	"#..................##..................##....````````......##..................#",
	"#...A..B..C........##..................##....````````......##..................#",
	"#..................##..................##....````````......##..................#",
	"#.................1..................22......````````.................*........#",
	"#..@..............1..................22......````````..........................#",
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
	"A": Item.Id.STRONG_EARS,
	"B": Item.Id.FIERCE_FIRE,
	"C": Item.Id.HEAVY_BOMB,
}

const STARTING_TOOLS := [
	Item.Id.BOMB,
	Item.Id.STRONG_BOMB,
	Item.Id.FIRE,
	Item.Id.STRONG_FIRE,
	Item.Id.SPRING,
	Item.Id.EARS,
]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
