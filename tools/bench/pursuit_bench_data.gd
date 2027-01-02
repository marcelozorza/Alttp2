class_name PursuitBenchData
## Bancada de teste da perseguição (enemies/pursuit.gd e world/chapter/room_paths.gd). Não
## faz parte do jogo: fica em tools/, fora do exe, e só o teste tools/pursuit_test.gd a
## abre. São sete salas de uma tela em fila:
##
## 0. Um minion atrás de uma parede comprida, com a passagem no canto do sul.
## 1. Um ugly do outro lado de um buraco.
## 2. Uma morsa, mais larga que uma casa, diante de uma fresta de uma casa. A volta larga
##    fica no fim da parede.
## 3. Um minion numa ilha cercada de buraco, e um morcego, que passa por cima.
## 4. Um minion num cercado, com a cerca do cristal na saída e outro cristal
##    dentro. As estacas enchem a lista de casas que os caminhos conferem.
## 5. O chefe, alvo da lógica.
## 6. A planta de espinhos, com um buraco ao lado.
##
## Confira com: python3 tools/check_chapter.py tools/bench/pursuit_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"############################################################################################################################################",
	"#.........#......A.##..................##..................##.....,,,,,,,......##++++++++.#######..##..................##..................#",
	"#.........#........##.......,,,,,......##.........w........##.....,,,,,,,......##.........#....!#..##..................##..................#",
	"#.........#........##.......,,,,,......##..................##.....,,...,,......##.........#.....#..##..................##..................#",
	"#.@.......#..m..............,,,,,..u..............................,,.m.,,...y.......!.....e..m..#.............*............................#",
	"#.........#.................,,,,,.............####.####...........,,...,,.................e.....#......................##.......z..,,......#",
	"#.........#........##.......,,,,,......##..................##.....,,,,,,,......##.........#.....#..##..................##..................#",
	"#.........#........##..................##..................##.....,,,,,,,......##.........#######..##..................##..................#",
	"#..................##..................##..................##..................##++++++++..........##..................##..................#",
	"############################################################################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"e": ChapterMap.Block.BARRIER,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.HEART,
}

const STARTING_TOOLS := []

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
