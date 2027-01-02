class_name PieceTurns
extends RefCounted
## O revezamento das peças de um tema: as de parede, as grandes e os pedestais (RoomDecor), as
## dos cantos (RoomCorners) e as do chão (RoomFloor). Guarda onde cada uma já está no mapa e põe
## na frente a que tem a igual mais longe. A que o tema lista mais de uma vez volta mais cedo.
##
## As pequenas têm também um limite (fresh), porque a mesma peça três vezes na tela, ou duas uma
## do lado da outra, parece um carimbo. Quem não acha nenhuma dentro dele deixa o lugar vazio.

## A menor distância entre duas pequenas iguais e quanto do mapa a tela mostra, em casas.
const NEAR := 8.0
const VIEW := Vector2(20.0, 11.25)

## Onde cada peça já está, em casas, pelo desenho, pelo nome ou pelo número dela.
var _places := {}


## Os índices das peças na ordem da vez de cada uma em place, em casas. As que ainda não
## apareceram vêm primeiro, na ordem em que o tema as lista, e as que têm a igual a menos de
## gap telas ficam de fora.
func order(pieces: Array, place: Vector2, gap := 0.0) -> Array[int]:
	var ranks: Array[Vector2] = []
	for i: int in pieces.size():
		var apart := _apart(pieces[i], place)
		if apart >= gap:
			ranks.append(Vector2(-apart * pieces.count(pieces[i]), i))
	ranks.sort()
	var turns: Array[int] = []
	for rank: Vector2 in ranks:
		turns.append(int(rank.y))
	return turns


## A mesma ordem, só com as peças pequenas que cabem em place: nenhuma igual a menos de NEAR
## casas, nem duas que já apareçam com ela numa mesma tela.
func fresh(pieces: Array, place: Vector2) -> Array[int]:
	return order(pieces, place).filter(
		func(i: int) -> bool: return not _tires(_places.get(pieces[i], []), place)
	)


## A peça da vez que cabe em dois lugares ao mesmo tempo, em espelho, ou -1.
func twin(pieces: Array, here: Vector2, there: Vector2) -> int:
	for i: int in fresh(pieces, here):
		if not _tires(_places.get(pieces[i], []) + [here], there):
			return i
	return -1


## Anota que a peça está em place, em casas.
func take(piece: Variant, place: Vector2) -> void:
	_places.get_or_add(piece, []).append(place)


## Da igual mais perto até at, em telas.
func _apart(piece: Variant, at: Vector2) -> float:
	var nearest := INF
	for other: Vector2 in _places.get(piece, []):
		nearest = minf(nearest, ((other - at) / Vector2(ChapterRooms.ROOM_TILES)).length())
	return nearest


## Verdadeiro se mais uma em at, com as iguais em others, pareceria um carimbo.
static func _tires(others: Array, at: Vector2) -> bool:
	for i: int in others.size():
		if at.distance_to(others[i]) < NEAR:
			return true
		var seen := Rect2(at, Vector2.ZERO).expand(others[i])
		for j: int in i:
			var all := seen.expand(others[j]).size
			if all.x < VIEW.x and all.y < VIEW.y:
				return true
	return false
