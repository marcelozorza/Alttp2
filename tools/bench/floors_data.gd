class_name FloorsData
## Bancada das passagens que não são porta: a escadaria, a escada entre andares e o
## buraco que leva ao andar de baixo. Não faz parte do jogo, e só o teste
## tools/floors_test.gd a abre. São duas salas de tamanho livre, uma o andar de cima e
## a outra o de baixo, com um buraco comum ao lado de onde se cai e outro na ponta de
## uma faixa de vento.
##
## Confira com: python3 tools/check_chapter.py tools/bench/floors_data.gd

const MAP := [
	"########################  ####################",
	"#::::::::::::::::::::A:#  #.....①①...........#",
	"#::::::::::::::::::::::#  #.....①①...........#",
	"#::::::::::::::::::::::#  #.........,,,......#",
	"#dddddddddd≡≡dddddddddd#  #.........,,,......#",
	"#......................#  #..................#",
	"#................①①....#  #..................#",
	"#...@......▽▽▽...①①....#  #.⇒....,,..........#",
	"#..........▽▽▽.........#  #......,,.........*#",
	"#......................#  ####################",
	"#......................#                      ",
	"########################                      ",
]

const ROOMS := [
	Rect2i(0, 0, 24, 12),
	Rect2i(26, 0, 20, 10),
]

## O que somar à casa do buraco para achar a do andar de baixo, por sala.
const DROPS := {
	Vector2i(0, 0): Vector2i(22, -4),
}

## A ponta de escada que desce.
const WAYS_DOWN := [Vector2i(17, 6)]

const BLOCKS := {
	"d": ChapterMap.Block.LEDGE,
}

const ITEMS := {
	"A": Item.Id.HEART,
}

const GOAL := "*"
const GOAL_TOOLS := []
