class_name FanWind
## A faixa de cada ventilador no mapa (mechanics/fan.gd), em casas. O vento tem uma casa de
## largura, na linha do ventilador. Dois que sopram para o mesmo lado com uma casa entre eles
## sopram também nela, e os três fazem uma faixa só.
##
## Até 2026-12-26 o ventilador de lado soprava na fileira dele e na de baixo, e Marcelo viu: "ele na
## realidade parece que ocupa 2 quadrados em vez de um só".

## Até onde o vento vai, se não há parede antes.
const REACH := 7
const WAYS := {"⇒": Vector2i.RIGHT, "⇐": Vector2i.LEFT, "⇑": Vector2i.UP, "⇓": Vector2i.DOWN}


## Todos os ventiladores do mapa.
static func fans_in(map: ChapterMap) -> Array[Vector2i]:
	var found: Array[Vector2i] = []
	for character: String in WAYS:
		found.append_array(map.find_all(character))
	return found


## A que distância, em casas, está o ventilador igual a este do lado dado, ou zero se não há um
## encostado nele nem com uma casa só no meio.
static func twin_at(map: ChapterMap, fan: Vector2i, side: Vector2i) -> int:
	for gap: int in [1, 2]:
		if map.tile(fan + side * gap) == map.tile(fan):
			return gap
	return 0


## Quantas casas o vento anda até a parede, ou o alcance inteiro.
static func reach_of(map: ChapterMap, fan: Vector2i) -> int:
	var way: Vector2i = WAYS[map.tile(fan)]
	for k: int in range(1, REACH + 1):
		if map.is_wall(fan + way * k):
			return k - 1
	return REACH


## As casas em que ele sopra.
static func cells_of(map: ChapterMap, fan: Vector2i) -> Array[Vector2i]:
	var way: Vector2i = WAYS[map.tile(fan)]
	var across := Vector2i(-way.y, way.x)
	var lanes: Array[Vector2i] = [Vector2i.ZERO]
	for side: Vector2i in [across, -across]:
		if twin_at(map, fan, side) == 2:
			lanes.append(side)
	var found: Array[Vector2i] = []
	for lane: Vector2i in lanes:
		for k: int in range(1, reach_of(map, fan) + 1):
			found.append(fan + lane + way * k)
	return found
