class_name BoomerangBenchData
## Bancada de teste do frisbee (items/boomerang.gd). Não faz parte do
## jogo: fica em tools/, fora do exe, e só o teste tools/boomerang_test.gd a
## abre. São cinco salas de uma tela em fila:
##
## 0. Guizo do outro lado do chão de gelo, e a barreira azul na saída.
## 1. Guizo de uma vez só e a porta do guizo roxo.
## 2. Duas tochas em fila e a porta amarela: o frisbee passa pela acesa sem levar o fogo
##    à apagada.
## 3. Um minion, para o atordoamento e o ossinho de vida, e uma placa de tempo
##    numa ilha de buracos, com a grade verde: o frisbee a liga de longe.
## 4. O chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/boomerang_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"####################################################################################################",
	"#..................##..................##..................##...............g..##..................#",
	"#..................##.........◎........##..................##..................##..............A...#",
	"#....~~~...........##..................##..................##..................##..................#",
	"#..@.~~~.!........f...................e.....././..........h...........m...................*........#",
	"#....~~~..........f...................e...................h........................................#",
	"#..................##..................##..................##.....,,,..........##..................#",
	"#..................##..................##..................##.....,;,..........##..................#",
	"#..................##..................##..................##.....,,,..........##..................#",
	"####################################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"e": ChapterMap.Block.EYE_DOOR,
	"f": ChapterMap.Block.BARRIER,
	"h": ChapterMap.Block.TORCH_DOOR,
	"g": ChapterMap.Block.TIMED_GATE,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.HEART,
}

const STARTING_TOOLS := [Item.Id.BOOMERANG, Item.Id.FIRE, Item.Id.BOMB]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
