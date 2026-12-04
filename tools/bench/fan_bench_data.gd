class_name FanBenchData
## Bancada de teste da ventarola (items/hand_fan.gd) e dos bloqueios dela. Não
## faz parte do jogo: fica em tools/, fora do exe, e só o teste
## tools/fan_test.gd a abre. São cinco salas de uma tela em fila:
##
## 0. A parede de fogo na porta, um baú e chão livre para a bomba e o fogo
##    no chão.
## 1. O cata-vento e a porta dele.
## 2. Chão de gelo, para a propulsão, e uma caixa leve.
## 3. Um minion, que o sopro empurra, e uma morsa, que ele não empurra.
## 4. O chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/fan_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"####################################################################################################",
	"#........A.........##..................##..................##..................##..................#",
	"#..................##.........✱........##.~~~~~~~...c......##..................##..................#",
	"#..................##..................##.~~~~~~~..........##...............m..##..................#",
	"#.................1...................2...~~~~~~~.........................................*........#",
	"#..@..............1...................2...~~~~~~~..................................................#",
	"#..................##..................##.~~~~~~~..........##..................##..................#",
	"#..................##..................##.~~~~~~~..........##...............w..##..................#",
	"#..................##..................##..................##..................##..................#",
	"####################################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.FIRE_WALL,
	"2": ChapterMap.Block.PINWHEEL_DOOR,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.HEART,
}

const STARTING_TOOLS := [Item.Id.BOMB, Item.Id.FIRE, Item.Id.FAN]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
