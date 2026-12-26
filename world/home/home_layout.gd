class_name HomeLayout
## O mapa da casa do Giorgino, no tamanho de uma sala, que cabe inteira na tela.

const MAP := [
	"####################",
	"####################",
	"####............####",
	"####............####",
	"####............####",
	"####............####",
	"####............####",
	"####............####",
	"####.....@......####",
	"#########hh#########",
]
## O chão que cada móvel do desenho (tools/pixel/home.py) barra. O da poltrona, o do cesto e o da
## ração vão até o alto deles, porque a sala é uma imagem só e ninguém passa por trás.
const FURNITURE: Array[Rect2] = [
	Rect2(128.0, 64.0, 68.0, 62.0),  # a cama
	Rect2(220.0, 64.0, 34.0, 18.0),  # o banquinho da planta
	Rect2(291.0, 64.0, 58.0, 14.0),  # a lareira
	Rect2(391.0, 64.0, 72.0, 14.0),  # o aparador
	Rect2(482.0, 64.0, 30.0, 17.0),  # a planta do canto
	Rect2(462.0, 134.0, 50.0, 41.0),  # a poltrona
	Rect2(421.0, 166.0, 42.0, 22.0),  # o pufe
	Rect2(128.0, 160.0, 30.0, 44.0),  # a ração
	Rect2(128.0, 203.0, 52.0, 19.0),  # as tigelas
	Rect2(461.0, 217.0, 51.0, 36.0),  # o cesto de brinquedos
]
