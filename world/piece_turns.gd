class_name PieceTurns
extends RefCounted
## O revezamento das peças de um tema: as de parede e os pedestais (RoomDecor) e as do chão
## (RoomFloor). Guarda onde cada uma já está no mapa e põe na frente a que tem a igual mais
## longe. Assim uma peça só se repete em paredes vizinhas quando nenhuma outra cabe. A que o tema
## lista mais de uma vez volta mais cedo.

## Onde cada peça já está, em telas, pelo desenho ou pelo número dela.
var _places := {}


## Os índices das peças na ordem da vez de cada uma em place, em casas. As que ainda não
## apareceram vêm primeiro, na ordem em que o tema as lista, e as que têm a igual a menos de
## gap telas ficam de fora.
func order(pieces: Array, place: Vector2, gap := 0.0) -> Array[int]:
	var ranks: Array[Vector2] = []
	for i: int in pieces.size():
		var apart := _apart(pieces[i], _on_screens(place))
		if apart >= gap:
			ranks.append(Vector2(-apart * pieces.count(pieces[i]), i))
	ranks.sort()
	var turns: Array[int] = []
	for rank: Vector2 in ranks:
		turns.append(int(rank.y))
	return turns


## Anota que a peça está em place, em casas.
func take(piece: Variant, place: Vector2) -> void:
	_places.get_or_add(piece, []).append(_on_screens(place))


## Da igual mais perto até at, em telas.
func _apart(piece: Variant, at: Vector2) -> float:
	var nearest := INF
	for other: Vector2 in _places.get(piece, []):
		nearest = minf(nearest, other.distance_to(at))
	return nearest


static func _on_screens(place: Vector2) -> Vector2:
	return place / Vector2(ChapterRooms.ROOM_TILES)
