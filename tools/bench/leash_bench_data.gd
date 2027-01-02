class_name LeashBenchData
## Bancada de teste da guia retrátil (items/leash.gd), no formato de
## tools/bench/bench_data.gd. Não faz parte do jogo: só o teste
## tools/leash_test.gd a abre. Quatro salas de uma tela em fila:
##
## 0. A estaca, com chão livre na frente, e um corredor vazio para a guia
##    voltar sem prender em nada.
## 1. O bloco pesado no trilho até o interruptor da grade, que a guia não puxa.
## 2. A grade verde de tempo, com a estaca do outro lado, na mesma linha, a 7
##    casas de onde o Giorgino lança. A placa fica do lado de quem lança, a
##    duas casas: pisada, abre a grade por alguns segundos, e a guia puxa o
##    Giorgino pela grade aberta. A placa do lado da estaca serve à volta:
##    sozinha, ela não deixava a grade abrir para quem chega (2026-12-04,
##    dungeon 7).
## 3. Os buracos com gradil nas duas beiras, um de leste a oeste, de alto a baixo da sala, e
##    outro de norte a sul, cada um com a estaca a uma casa do gradil de lá (2026-12-27).
##
## Confira com: python3 tools/check_chapter.py tools/bench/leash_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"################################################################################",
	"#..................##..................##.........#........##.....‡,,‡.....+...#",
	"#..................##..=.....0.........##.........#........##.....‡,,‡.........#",
	"#..............+...##.................###.........#........##.....‡,,‡...‡‡‡‡‡.#",
	"#..@..................................g...........k....+..........‡,,‡.+.,,,,,.#",
	"#.....................................g...........#.....?.........‡,,‡...,,,,,.#",
	"#..................##.................###.....;...#..;.....##...+.‡,,‡...‡‡‡‡‡.#",
	"#..................##..................##.........#........##.....‡,,‡.........#",
	"#..................##..................##.........#........##.....‡,,‡.........#",
	"################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"g": ChapterMap.Block.GATE,
	"k": ChapterMap.Block.TIMED_GATE,
}

## Item de cada baú.
const ITEMS := {
# Sem baús.
}

const STARTING_TOOLS := [Item.Id.LEASH]

## Alvo da lógica, para tools/check_chapter.py: a placa de mensagem do outro
## lado da grade verde.
const GOAL := "?"
const GOAL_TOOLS := []

## Placas de mensagem, pela casa.
const MESSAGES := {
	Vector2i(56, 5): "O outro lado da grade verde.",
}
