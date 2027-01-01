class_name HurtBenchData
## Bancada de teste do chão que machuca (mechanics/hurt_floor.gd). Não faz parte do jogo: fica em
## tools/, fora do exe, e só o teste tools/hurt_floor_test.gd a abre. São duas salas de uma tela:
##
## 0. De pedra: a cama de pregos de 4 por 3, com um buraco logo a leste dela, e embaixo um
##    ventilador que sopra para o leste, em cima de uma cama de 2 por 1.
## 1. Das ruínas: o espinheiro de 3 por 2, e o chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/hurt_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"########################################",
	"#..................##..................#",
	"#..................##................*.#",
	"#.......жжжж.......##..................#",
	"#.@.....жжжж,...........жжж............#",
	"#.......жжжж............жжж............#",
	"#..................##..................#",
	"#⇒.....жж..........##..................#",
	"#..................##..................#",
	"########################################",
]
# gdlint: enable=max-line-length

const BLOCKS := {}

const ITEMS := {}

const STARTING_TOOLS := [Item.Id.SPRING]

const ROOM_THEMES := {
	Vector2i(20, 0): "moss",
}

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
