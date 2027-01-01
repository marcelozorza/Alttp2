class_name ChapterFloors
extends RefCounted
## Os andares de uma dungeon que os tem (FLOORS, nos dados): o nome de cada um, por extenso,
## porque as escadas já usam algarismo no mapa, e que lugar de um fica em cima de que lugar dos
## outros (Marcelo, 2026-12-27: "eu nem sei quantos andares tem. Eu não sei quais partes do mapa
## estão alinhadas"). No mapa em texto os andares ficam lado a lado, e quem diz quanto um está
## deslocado do de baixo é o buraco que leva a ele (DROPS).

const NONE := -1

var _rooms: ChapterRooms
## O andar de cada sala, pela primeira casa dela.
var _levels: Dictionary
## O que somar à casa de cada andar para achar o lugar dela no térreo, em casas.
var _shifts: Array[Vector2] = [Vector2.ZERO]


func _init(all: ChapterRooms, data: ChapterData) -> void:
	_rooms = all
	_levels = data.floors
	var steps := {}
	for corner: Vector2i in data.drops:
		steps[level_of(corner)] = Vector2(data.drops[corner])
	while steps.has(_shifts.size()):
		_shifts.append(_shifts[-1] + steps[_shifts.size()])


## O andar da sala que começa em corner, de zero, o térreo, para cima, ou NONE.
func level_of(corner: Vector2i) -> int:
	return _levels.get(corner, NONE)


## O nome do andar de uma sala, ou vazio numa dungeon sem andares.
func name_of(room: Rect2i) -> String:
	var level := level_of(room.position)
	if level == NONE:
		return ""
	return "%dº andar" % level if level else "Térreo"


## As salas que têm andar.
func rooms() -> Array[Rect2i]:
	var found: Array[Rect2i] = []
	found.assign(_levels.keys().map(_rooms.of_cell))
	return found


## Os lugares que ficam bem em cima ou bem embaixo de um, nos outros andares, em casas do mapa.
func above_and_below(place: Vector2) -> Array[Vector2]:
	var places: Array[Vector2] = []
	var here := level_of(_rooms.of_cell(Vector2i(place.floor())).position)
	if here == NONE:
		return places
	for level: int in _shifts.size():
		var other := place + _shifts[here] - _shifts[level]
		if level != here and level_of(_rooms.of_cell(Vector2i(other.floor())).position) == level:
			places.append(other)
	return places


## O que somar a uma casa de um andar para achar o lugar dela no térreo, em casas.
func shift_of(level: int) -> Vector2:
	return _shifts[level] if level >= 0 and level < _shifts.size() else Vector2.ZERO
