class_name WallDevice
extends Node2D
## O que ocupa a parede da sala de um chefe e serve para abri-lo, um no meio de cada parede
## sem porta: o encaixe do frisbee, na da pantera (mechanics/disc_socket.gd), e a manivela da
## guia, na da toupeira (mechanics/wall_crank.gd). Usado, cada um fica travado até os três
## terem sido usados, e aí os três voltam juntos: a luta anda pela sala, e sempre há um livre.
##
## A origem é o meio das duas casas de parede que ele ocupa.

## Casas de parede que ele ocupa.
const TILES := 2
## Largura, em pixels, em que se acerta nele, e a distância da face da parede em que já se
## acertou. Quem fica de frente para qualquer uma das duas casas acerta.
const MOUTH := 52.0
const REACH := 14.0
## O começo do nome das sequências de desenho nas paredes dos lados.
const WALLS: Dictionary[Vector2, String] = {Vector2.LEFT: "west_", Vector2.RIGHT: "east_"}

## O lado da sala em que ele fica.
var side := Vector2.UP


## As duas casas do meio de cada parede da sala de um desses chefes, pelo lado dela. A parede
## com porta fica de fora, e as outras salas não têm nenhuma.
static func places_in(map: ChapterMap, room: Rect2i) -> Dictionary[Vector2i, Rect2i]:
	var places: Dictionary[Vector2i, Rect2i] = {}
	var bosses := [MapLegend.PANTHER, MapLegend.MOLE]
	if not bosses.any(func(boss: String) -> bool: return room.has_point(map.find(boss))):
		return places
	var middle := room.position + room.size / 2 - Vector2i.ONE
	var last := room.end - Vector2i.ONE
	var sides := {
		Vector2i.UP: Rect2i(middle.x, room.position.y, TILES, 1),
		Vector2i.LEFT: Rect2i(room.position.x, middle.y, 1, TILES),
		Vector2i.RIGHT: Rect2i(last.x, middle.y, 1, TILES),
		Vector2i.DOWN: Rect2i(middle.x, last.y, TILES, 1),
	}
	for way: Vector2i in sides:
		if ChapterMap.cells_in(sides[way]).all(map.is_wall):
			places[way] = sides[way]
	return places


## O meio dele, na face da parede.
func heart() -> Vector2:
	return global_position - side * ChapterMap.TILE / 4.0


## Se o que voa para way, em point, chegou à parede dele, na altura da boca.
func meets(point: Vector2, way: Vector2) -> bool:
	if not way.is_equal_approx(side):
		return false
	var gap := global_position - point
	var depth := gap.dot(side) - ChapterMap.TILE / 2.0
	return depth <= REACH and absf(gap.dot(side.orthogonal())) <= MOUTH / 2.0


## A sequência de uma pose, conforme a parede. Cada uma tem o desenho dela: a do fundo de frente,
## e as dos lados em pé e viradas para a sala, a do leste espelhada e com a luz do mesmo lado que
## as outras.
func _clip(pose: StringName) -> StringName:
	return StringName(WALLS.get(side, "front_") + pose)
