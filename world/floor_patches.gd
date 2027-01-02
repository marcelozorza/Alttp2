class_name FloorPatches
extends RefCounted
## As peças médias dos trechos largos de uma sala, para os salões não ficarem vazios: um selo
## gasto, uma grelha antiga, uma rachadura com capim. São só desenho, rente ao piso, e cada
## tema tem as suas (DungeonTheme.PATCHES).
##
## Elas vão para onde sobra chão, primeiro nos trechos mais largos, longe umas das outras e da
## peça do centro, e a da vez é sempre a que menos saiu na dungeon. Na sala igual dos dois
## lados, dois terços são das que alguém assentou ali, em pares, em espelho, e o resto é do que
## o tempo fez, que fica onde o sorteio cair. Nas outras, todas se revezam. A sala pequena não
## leva nenhuma.

## Menos casas que isto, com as paredes, é uma sala pequena.
const SMALL := 300
## Uma casa é larga se dela sai um quadrado livre deste lado, e há uma peça para cada tantas
## casas largas. A sala com metade disso já leva uma.
const WIDE := 4
const SHARE := 15
## Casas livres em volta de uma peça, do trecho mais largo ao mais justo.
const AIR: Array[int] = [3, 2, 1]
## Casas entre duas peças e entre duas iguais.
const GAP := 3
const REPEAT_GAP := 12
## Quanto do chão livre tem outro igual do lado oposto, na sala simétrica.
const MIRRORED := 0.9

## [pedaço da folha, canto], em casas.
var pieces: Array[Array] = []

var _map: ChapterMap
var _area: Rect2i
var _look: DungeonTheme
var _centres: Array[Rect2i]
## O lado do maior quadrado livre, numa altura só, que começa em cada casa e vai para o
## sudeste, linha por linha.
var _squares := PackedInt32Array()
var _in_pairs := false


## taken são as casas já ocupadas da sala, e centres os lugares das peças do centro.
func _init(
	map: ChapterMap, area: Rect2i, look: DungeonTheme, taken: Dictionary, centres: Array[Rect2i]
) -> void:
	if area.get_area() < SMALL:
		return
	_map = map
	_area = area
	_look = look
	_centres = centres
	var blocked := taken.duplicate()
	for centre: Rect2i in centres:
		for cell: Vector2i in ChapterMap.cells_in(centre):
			blocked[cell] = true
	var wide := _measure(blocked)
	var most := (wide.size() + SHARE / 2) / SHARE
	if most == 0:
		return
	var order := CellLot.in_turn(wide)
	var kinds := range(look.patch_pieces.size())
	_in_pairs = _is_mirrored()
	if _in_pairs:
		_fill(kinds.slice(0, look.patch_pairs), (most + 1) / 3 * 2, order)
		kinds = kinds.slice(look.patch_pairs)
	_fill(kinds, most, order)


## Mede os quadrados e devolve as casas largas. A beira da sala é parede ou passagem, e não
## conta.
func _measure(blocked: Dictionary) -> Array[Vector2i]:
	var row := _area.size.x
	var levels := PackedInt32Array()
	levels.resize(_area.get_area())
	_squares.resize(_area.get_area())
	var wide: Array[Vector2i] = []
	for y: int in range(_area.size.y - 2, 0, -1):
		for x: int in range(row - 2, 0, -1):
			var cell := _area.position + Vector2i(x, y)
			if blocked.has(cell) or not _map.is_clear(cell):
				continue
			var at := y * row + x
			var level := _map.height_level(cell)
			var side := _area.size.y
			for next: int in [at + 1, at + row, at + row + 1]:
				side = mini(side, _squares[next] if levels[next] == level else 0)
			levels[at] = level
			_squares[at] = side + 1
			if side + 1 >= WIDE:
				wide.append(cell)
	return wide


func _is_mirrored() -> bool:
	var free := 0
	var matched := 0
	var row := _area.size.x
	for at: int in _squares.size():
		if _squares[at] > 0:
			free += 1
			if _squares[at - at % row * 2 + row - 1] > 0:
				matched += 1
	return matched >= free * MIRRORED


## O lugar igual do lado oposto da sala.
func _across(place: Rect2i) -> Rect2i:
	var left := _area.position.x + _area.end.x - place.end.x
	return Rect2i(Vector2i(left, place.position.y), place.size)


## Põe peças até haver until na sala, enquanto couber alguma.
func _fill(kinds: Array, until: int, order: Array[Vector2i]) -> void:
	var places := _look.patch_places
	while pieces.size() < until and kinds:
		var rarest: int = kinds.reduce(
			func(a: int, b: int) -> int: return b if places[b].size() < places[a].size() else a
		)
		if not _settle(rarest, order):
			kinds.erase(rarest)


## Acha um lugar para uma peça, no trecho mais largo que houver.
func _settle(kind: int, order: Array[Vector2i]) -> bool:
	for air: int in AIR:
		for cell: Vector2i in order:
			if _lay(kind, cell, air):
				return true
	return false


## Põe uma peça com o canto numa casa, se ela cabe ali com air casas livres em volta. A que vai
## aos pares só fica se a outra também cabe, ou se está bem no meio da sala.
func _lay(kind: int, cell: Vector2i, air: int) -> bool:
	var piece := _look.patch_pieces[kind]
	var place := Rect2i(cell, piece.size)
	if not _has_air(place.grow(air)) or _is_crowded(place, kind):
		return false
	var twin := _across(place)
	if _in_pairs and kind < _look.patch_pairs and twin != place:
		if twin.grow(GAP).intersects(place):
			return false
		if not _has_air(twin.grow(air)) or _is_crowded(twin, kind):
			return false
		pieces.append([piece, twin.position])
		_look.patch_places[kind].append(twin)
	pieces.append([piece, cell])
	_look.patch_places[kind].append(place)
	return true


## Verdadeiro no lugar todo livre, numa altura só. A largura dele nunca é menor que a altura
## nem chega ao dobro dela, e dois quadrados que se encontram o cobrem.
func _has_air(place: Rect2i) -> bool:
	if not _area.encloses(place):
		return false
	var corner := place.position - _area.position
	var at := corner.y * _area.size.x + corner.x
	var tall := place.size.y
	return _squares[at] >= tall and _squares[at + place.size.x - tall] >= tall


## Verdadeiro perto demais da peça do centro, de outra destas ou de uma igual, que pode estar na
## sala do lado.
func _is_crowded(place: Rect2i, kind: int) -> bool:
	var others := pieces.map(
		func(other: Array) -> Rect2i: return Rect2i(other[1], (other[0] as Rect2i).size)
	)
	return (
		(_centres + others).any(place.grow(GAP).intersects)
		or _look.patch_places[kind].any(place.grow(REPEAT_GAP).intersects)
	)
