class_name EarsBenchData
## Bancada das orelhas de voo e do buraco (items/ears.gd, world/hole_field.gd).
## Não faz parte do jogo: fica em tools/, fora do exe, e só o teste
## tools/ears_test.gd a abre. Quatro salas de uma tela em fila:
##
## 0. O início, o baú das orelhas e uma faixa de 4 casas de buraco de cima a
##    baixo, que só as orelhas atravessam.
## 1. Dois chãos altos com 6 casas de buraco entre eles, no mesmo nível, e os
##    degraus para o chão de baixo.
## 2. Placa de pressão, chão de gelo, um buraco de 4 por 2 e um minion, para
##    ver o voo por cima da placa e do gelo e o inimigo que cai. A porta verde
##    da placa fica na beira de outro buraco, com uma placa também do lado de lá.
## 3. O chefe, alvo da lógica, que nunca entra em buraco.
##
## Confira com: python3 tools/check_chapter.py tools/bench/ears_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"################################################################################",
	"#.......,,,,.......##::::::,,,,,,::::::##..................##..................#",
	"#..A....,,,,.......##::::::,,,,,,::::::##.........~~~......##..................#",
	"#.......,,,,.......##::::::,,,,,,::::::##....;....~~~......##..................#",
	"#.......,,,,.......##::::::,,,,,,::::::##..................##.........*........#",
	"#..@....,,,,.......##111111######222222##.................###..................#",
	"#.......,,,,............................................,,3....................#",
	"#.......,,,,..................................,,,,........3;...................#",
	"#.......,,,,.......##..................##.....,,,,.....m..###..................#",
	"################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.LEDGE,
	"2": ChapterMap.Block.LEDGE,
	"3": ChapterMap.Block.TIMED_GATE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.EARS,
}

## A mola sobe ao chão alto da sala 1.
const STARTING_TOOLS := [Item.Id.SPRING]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
