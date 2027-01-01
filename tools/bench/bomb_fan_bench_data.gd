class_name BombFanBenchData
## Bancada da bomba levada pelo sopro da ventarola (items/hand_fan.gd). Não faz parte do
## jogo: fica em tools/, fora do exe, e só o teste tools/bomb_fan_test.gd a abre. Mede o que
## a física deixa fazer, para desenhar as salas de "empurrar a bomba com o leque" (pedido de
## Marcelo em 2026-12-26). São seis salas de uma tela em fila:
##
## 0. Chão livre: até onde o sopro leva a bomba antes de ela estourar, parado e andando atrás,
##    o chute da espada, e a curva de dois sopros.
## 1. Buraco e gradil: a bomba soprada cai no buraco e para no gradil. Atrás de uma casa de
##    gradil, uma parede rachada ("1"); atrás de duas, outra ("2").
## 2. Vento de lado ao pé da parede rachada ("3"), em três fileiras (dois ventiladores com uma
##    casa entre eles): a bomba solta é levada, e o sopro a segura. Com uma fileira só, a bomba
##    solta de lado na fileira de baixo, fora do vento, já abriria a parede.
## 3. Ponte de uma casa sobre o buraco, com vento de través, até a parede rachada ("4").
## 4. O vento de três fileiras ao pé da parede rachada ("5"), com uma fileira de gelo embaixo
##    e o buraco atrás dela, menos numa coluna de parede. No gelo o sopro empurra o Giorgino
##    para trás: só de costas na coluna ele não cai.
## 5. O chefe, alvo da lógica.
##
## Confira com: python3 tools/check_chapter.py tools/bench/bomb_fan_bench_data.gd

# gdlint: disable=max-line-length
const MAP := [
	"########################################################################################################################",
	"#........A.........##..................##..................##..................##..................##..................#",
	"#..................##.........,,.......##..................##########4####################5##########..................#",
	"#..................##..................############3#########,,,,,,,,.,,,,,,,,,##...⇒..............##..................#",
	"#......................................................⇐...##,,⇒,,,,,.,,,,,,,,................................*........#",
	"#..@.......................................................##,,,,,,,,.,,,,,,,,......⇒..................................#",
	"#..................##.........‡1.......##..............⇐.......................##~~~~~~~~~~~~~~~~~~##..................#",
	"#..................##..........#.......##......................................##,,,,,,,,,#,,,,,,,,##..................#",
	"#..................##........‡‡2.......##..................##..................######################..................#",
	"########################################################################################################################",
]
# gdlint: enable=max-line-length

## Tipo de cada vaga de bloqueio do mapa.
const BLOCKS := {
	"1": ChapterMap.Block.CRACKED,
	"2": ChapterMap.Block.CRACKED,
	"3": ChapterMap.Block.CRACKED,
	"4": ChapterMap.Block.CRACKED,
	"5": ChapterMap.Block.CRACKED,
}

## Item de cada baú.
const ITEMS := {
	"A": Item.Id.HEART,
}

const STARTING_TOOLS := [Item.Id.BOMB, Item.Id.FAN]

## Alvo da lógica, para tools/check_chapter.py.
const GOAL := "*"
const GOAL_TOOLS := []
