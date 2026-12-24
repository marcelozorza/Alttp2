class_name MineTrack
extends RefCounted
## Os trilhos pelo chão da mina. De cada passagem aberta de uma tela sai uma via
## até o meio dela, e ali as vias entram na plataforma giratória, fazem a curva
## ou seguem em frente. A que encontra um buraco ou alguma coisa do jogo acaba
## quebrada. É só desenho, sem colisão. O canal do bloco pesado é o RailView.

## As peças (tools/pixel/track.py), em casas: quatro retas em pé na primeira
## linha, quatro deitadas na segunda, as pontas na terceira e as curvas embaixo.
const STRAIGHTS := 4
const ENDS_ROW := 2
const CURVES_ROW := 3
## De onde vem cada via, na ordem das pontas. As que entram na plataforma ficam
## depois das quebradas.
const WAYS: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
## As vias que cada curva liga, na ordem da folha, o raio dela e o lado do
## desenho, que passa meia casa do meio da tela.
const TURNS: Array[Vector2i] = [Vector2i(1, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1)]
const CURVE := 2
const BEND := 2.5

## [pedaço da folha, canto no mundo], os dois em pixels do mundo.
var pieces: Array[Array] = []
## As casas por onde a via passa, as chaves de um dicionário de Vector2i.
var cells := {}

var _map: ChapterMap
## Metade da tela que está recebendo as vias, em casas.
var _half := ChapterRooms.ROOM_TILES / 2


## has_table diz se uma casa fica embaixo de uma plataforma giratória.
func _init(map: ChapterMap, area: Rect2i, has_table: Callable) -> void:
	_map = map
	for screen: Rect2i in ChapterRooms.screens_in(area):
		_half = screen.size / 2
		_lay_screen(screen.get_center(), has_table.call(screen.get_center()))


## As vias de uma tela. has_table diz se o meio dela tem a plataforma.
func _lay_screen(middle: Vector2i, has_table: bool) -> void:
	# Até que distância do meio cada via chega, em casas. Zero é o meio.
	var ends := {}
	for way: Vector2i in WAYS:
		var from := _reach(way)
		var to := from
		while to > 0 and _carries(_spot(middle, way, to - 1)):
			to -= 1
		if to < from:
			ends[way] = to
	var whole := WAYS.filter(func(way: Vector2i) -> bool: return ends.get(way, -1) == 0)
	var turns := false
	if whole.size() == 2 and whole[0] != -whole[1] and not has_table:
		turns = _is_open(middle, whole[0] + whole[1])
	if turns:
		_bend(middle, whole[0] + whole[1])
	for way: Vector2i in ends:
		var end := WAYS.find(way)
		if ends[way] > 0:
			_lay(middle, way, ends[way], end)
		elif has_table:
			_lay(middle, way, 1, WAYS.size() + end)
		elif turns:
			_lay(middle, way, CURVE)
		elif _passes(way, whole):
			_lay(middle, way, 0)
		else:
			# Sozinha, ou de lado para uma via que passa direto.
			_lay(middle, way, mini(whole.size() - 1, 1), end)


## Verdadeiro na via que segue em frente pelo meio. Quando duas se cruzam, só a
## deitada passa.
static func _passes(way: Vector2i, whole: Array[Vector2i]) -> bool:
	var crosses := whole.has(Vector2i.LEFT) and whole.has(Vector2i.RIGHT)
	return whole.has(-way) and (way.x != 0 or not crosses)


## Do meio da tela à borda dela, em casas.
func _reach(way: Vector2i) -> int:
	return _half.x if way.x != 0 else _half.y


## O canto da peça que fica a away casas do meio, em casas do mapa. A via tem uma
## casa de largura e corre em cima da linha entre duas.
static func _spot(middle: Vector2i, way: Vector2i, away: int) -> Vector2:
	return Vector2(middle) + Vector2(way) * (away + 0.5) - Vector2(0.5, 0.5)


## Verdadeiro onde as duas casas embaixo da peça são chão comum, sem nada do
## jogo. As portas ficam por cima da via.
func _carries(spot: Vector2) -> bool:
	for cell: Vector2i in [Vector2i(spot.floor()), Vector2i(spot.ceil())]:
		var is_door := ChapterMap.is_slot(_map.tile(cell)) and not _map.is_ledge(cell)
		if not (is_door or _map.is_clear(cell)) or _map.height_level(cell) != 0:
			return false
	return true


## Verdadeiro se a curva cabe no chão entre as duas vias.
func _is_open(middle: Vector2i, turn: Vector2i) -> bool:
	return ChapterMap.cells_in(_corner_of(middle, turn)).all(
		func(cell: Vector2i) -> bool: return _map.is_clear(cell) and _map.height_level(cell) == 0
	)


static func _corner_of(middle: Vector2i, turn: Vector2i) -> Rect2i:
	return Rect2i(middle + turn.mini(0) * CURVE, Vector2i(CURVE, CURVE))


## As retas da borda da tela até to casas do meio. Com end, a última peça é essa
## ponta da folha.
func _lay(middle: Vector2i, way: Vector2i, to: int, end := -1) -> void:
	for away: int in range(to, _reach(way)):
		var spot := _spot(middle, way, away)
		var cell := Vector2i(spot.floor())
		var from := Vector2i(CellLot.chance(cell, 11) % STRAIGHTS, 0 if way.x == 0 else 1)
		if end >= 0 and away == to:
			from = Vector2i(end, ENDS_ROW)
		_add(Rect2(from, Vector2.ONE), spot)
		cells[cell] = true
		cells[Vector2i(spot.ceil())] = true


func _bend(middle: Vector2i, turn: Vector2i) -> void:
	var from := Vector2(TURNS.find(turn) * BEND, CURVES_ROW)
	var spot := Vector2(middle) - Vector2(0.5, 0.5) + Vector2(turn.mini(0)) * (CURVE - 0.5)
	_add(Rect2(from, Vector2(BEND, BEND)), spot)
	for cell: Vector2i in ChapterMap.cells_in(_corner_of(middle, turn)):
		cells[cell] = true


func _add(piece: Rect2, spot: Vector2) -> void:
	var tile := TileAtlas.TILE
	pieces.append([Rect2(piece.position * tile, piece.size * tile), spot * tile])
