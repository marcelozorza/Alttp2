class_name RoomFloor
extends RefCounted
## O que fica rente ao chão de uma sala: a peça do centro, o caminho de porta a porta, as
## poças, as peças dos trechos largos e os enfeites soltos. Guarda também as casas já
## ocupadas, para uma coisa não cair em cima da outra. O RoomDecor o cria antes de compor
## as paredes, põe as peças grandes com take e pede o resto no fim (scatter), porque as
## grandes ficam aos pés das tochas.

## Altura do rodapé que corre pelo piso ao pé das paredes e a folga da peça do centro, em
## casas.
const SKIRT := 0.4
const EMBLEM_GAP := 0.5
## O menor piso livre, em casas, que pede uma peça no meio, mesmo fora do centro da sala.
const LANDMARK := 65
## Até quantas casas a peça do centro se afasta do trilho de um bloco pesado.
const DODGE := 2
## Enfeites soltos pelo chão, por tela da sala, e a distância entre eles e entre dois iguais,
## em casas.
const LITTER := 3
const LITTER_GAP := 4.0
const ALIKE_GAP := 8.0
## Do pé do enfeite ao fim da casa, em pixels do mundo.
const LITTER_FOOT := 4.0
## A distância entre dois montes de neve, em casas, e em quantos pixels do mundo cada um sai do
## meio da casa dele, para um lado ou para o outro.
const DRIFT_GAP := 8.0
const DRIFT_SWAY := 12.0
## Os mecanismos (MapLegend.MECHANISMS) mais altos que a casa deles.
const TALL: Array[StringName] = [&"crystal", &"eye", &"fan", &"pinwheel"]
## Faixas de casas por onde se passa de uma sala à outra, dentro da tela.
const PATH_COLUMNS := Vector2i(8, 11)
const PATH_ROWS := Vector2i(3, 6)
## As poças na folha delas, em casas: as grandes e as pequenas, na ordem de
## tools/pixel/water.py. Cada água do tema tem as suas linhas da folha. E a
## distância mínima entre duas na sala.
const WIDE_POOLS: Array[Rect2i] = [Rect2i(0, 0, 3, 2), Rect2i(3, 0, 3, 2)]
const SMALL_POOLS: Array[Rect2i] = [Rect2i(6, 0, 2, 1), Rect2i(6, 1, 2, 1)]
const POOL_ROWS := 2
const POOL_GAP := 5.0
## Quanto a goteira cai ao lado do meio da poça, em fração da largura dela,
## para não passar na frente da tocha.
const LEAK_SIDE := 0.22
## Variantes da passadeira, uma por linha da folha (tools/pixel/runner.py).
const RUNNERS := 3

## As peças do centro.
var emblems: Array[Emblem] = []
## Os trilhos da mina ou a passadeira dos castelos: [pedaço da folha, canto], em pixels do
## mundo.
var tracks: Array[Array] = []
## Poças: [peça da folha, casa do canto].
var puddles: Array[Array] = []
## As peças dos trechos largos, do mesmo jeito.
var patches: Array[Array] = []
## Os enfeites soltos: [desenho, canto, casa].
var strewn: Array[Array] = []

var _map: ChapterMap
var _area: Rect2i
var _look: DungeonTheme
var _is_lair: bool
## Casas embaixo de uma peça grande, de uma poça, de um caminho ou do trilho de um bloco
## pesado.
var _taken := {}
## O caminho de porta a porta, nos temas que têm um.
var _path: FloorPath


## Uma peça do centro: o desenho, o pedaço dele, em pixels do mundo, e o lugar, em
## casas. O canto pode cair no meio de uma casa.
class Emblem:
	var texture: Texture2D
	var piece: Rect2
	var place: Rect2
	var is_rug := false

	func covers(cell: Vector2i) -> bool:
		return place.intersects(Rect2(cell, Vector2.ONE))


func _init(map: ChapterMap, area: Rect2i, look: DungeonTheme, hosts_boss: bool) -> void:
	_map = map
	_area = area
	_look = look
	_is_lair = hosts_boss
	for block: Vector2i in map.find_all(MapLegend.HEAVY_BLOCK).filter(area.has_point):
		take(GateMechanism.rail_of(map, block, area))
	if look.track:
		_path = FloorPath.new(map, area, _taken, not look.rug)
	if hosts_boss and look.arena:
		_lay_arena()
	if not emblems:
		_place_emblems()
	if _path:
		_lay_path()


## Enche o chão que sobrou. torches são os cantos das tochas da sala, em pixels do mundo.
func scatter(torches: Array[Vector2]) -> void:
	if _look.water != DungeonTheme.Water.NONE:
		_flood(torches)
	# O chão da luta com o chefe fica limpo.
	if not _is_lair:
		_lay_patches()
	var drifts: Array[Vector2i] = []
	if _look.drifts:
		drifts = _pile_up(torches)
	if _look.floor_props:
		_strew(drifts)


## Marca as casas como ocupadas.
func take(cells: Array[Vector2i]) -> void:
	for cell: Vector2i in cells:
		_taken[cell] = true


## Verdadeiro onde o chão está livre, sem nada posto, e todo na mesma altura. chest é a
## casa do baú que pode ficar em cima do que for posto ali.
func is_open(place: Rect2i, chest := ChapterMap.NO_CELL) -> bool:
	var level := _map.height_level(place.position)
	for y: int in range(place.position.y, place.end.y):
		for x: int in range(place.position.x, place.end.x):
			var cell := Vector2i(x, y)
			if not _map.is_clear(cell) and cell != chest:
				return false
			if _taken.has(cell) or _map.height_level(cell) != level:
				return false
	return true


## Verdadeiro na casa de um objeto mais alto que ela, que tapa o que fica logo atrás.
func has_tall(cell: Vector2i) -> bool:
	var character := _map.tile(cell)
	if character == MapLegend.HEAVY_BLOCK:
		return true
	return MapLegend.MECHANISMS.has(character) and MapLegend.MECHANISMS[character][0] in TALL


## Verdadeiro na casa coberta pelo tapete ou pela passadeira, que não refletem.
func has_rug(cell: Vector2i) -> bool:
	if _look.rug and _path and _path.cells.has(cell):
		return true
	return emblems.any(func(one: Emblem) -> bool: return one.is_rug and one.covers(cell))


## O maior pedaço de piso livre em que cabe a menor das peças, e o igual a ele do outro
## lado da sala, se houver.
func open_floors() -> Array[Rect2i]:
	var least: Vector2i = _look.emblems.back()
	var spans := _spans()
	var widest := Rect2i()
	for corner: Vector2i in ChapterMap.cells_in(_area):
		var span: Vector2i = spans.get(corner, Vector2i.ZERO)
		if span.y < least.y:
			continue
		# Ele cresce para o leste com a altura da menor peça e, dessa largura, para o sul.
		var size := Vector2i(span.x, least.y)
		for y: int in range(1, least.y):
			size.x = mini(size.x, spans[corner + Vector2i(0, y)].x)
		if size.x < least.x:
			continue
		while size.y < span.y and spans[corner + Vector2i(0, size.y)].x >= size.x:
			size.y += 1
		if size.x * size.y > widest.get_area():
			widest = Rect2i(corner, size)
	if not widest.has_area():
		return []
	var across := _area.position.x + _area.end.x - widest.end.x
	var twin := Rect2i(Vector2i(across, widest.position.y), widest.size)
	if twin.intersects(widest) or not is_open(twin):
		return [widest]
	return [widest, twin]


## Quantas casas livres da mesma altura seguem de cada uma para o leste e para o sul, com
## ela. Conferir de novo cada pedaço de cada canto pesava na entrada da dungeon.
func _spans() -> Dictionary[Vector2i, Vector2i]:
	var spans: Dictionary[Vector2i, Vector2i] = {}
	var cells := ChapterMap.cells_in(_area)
	cells.reverse()
	for cell: Vector2i in cells:
		if not _map.is_clear(cell) or _taken.has(cell):
			continue
		var level := _map.height_level(cell)
		var span := Vector2i.ONE
		var east := cell + Vector2i.RIGHT
		if spans.has(east) and _map.height_level(east) == level:
			span.x += spans[east].x
		var south := cell + Vector2i.DOWN
		if spans.has(south) and _map.height_level(south) == level:
			span.y += spans[south].y
		spans[cell] = span
	return spans


## Onde bate a gota de cada poça.
func leaks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for puddle: Array in puddles:
		var size := Vector2((puddle[0] as Rect2i).size)
		var spot := Vector2(puddle[1]) + size * Vector2(0.5 + LEAK_SIDE, 0.5)
		points.append(ArtTexture.snap(spot * TileAtlas.TILE))
	return points


## De que é o chão num ponto da sala, para as pegadas. pools é a imagem da folha das
## poças.
func soil_at(point: Vector2, pools: Image) -> StringName:
	for puddle: Array in puddles:
		var pool := ChapterMap.pixels_of(puddle[0])
		var inside := point - Vector2(puddle[1]) * TileAtlas.TILE
		if Rect2(Vector2.ZERO, pool.size).has_point(inside):
			if pools.get_pixelv((pool.position + inside) * ArtTexture.DENSITY).a > 0.0:
				return PawPrints.WATER
	var cell := ChapterMap.cell_of(point)
	if not _map.is_clear(cell):
		return PawPrints.NONE
	return PawPrints.HARD if _taken.has(cell) or _has_emblem(cell) else _look.soil


# --- A peça do centro -----------------------------------------------------


## A da sala do chefe, entre o pé da que está na parede do fundo e o da parede do sul.
func _lay_arena() -> void:
	var middle := _area.position.x + _area.size.x / 2.0
	var north := _area.position.y + 1.0 + RoomDecor.LAIR_STAND
	var south := _area.end.y - 1.0 - SKIRT
	var size := _look.arena.get_size() / TileAtlas.TILE
	var one := Emblem.new()
	one.texture = _look.arena
	one.piece = Rect2(Vector2.ZERO, _look.arena.get_size())
	one.place = Rect2(Vector2(middle, (north + south) / 2.0) - size / 2.0, size)
	one.is_rug = _look.rug
	if is_open(_cells_under(one.place)):
		emblems.append(one)


## A peça do centro troca de uma sala para a vizinha. Se a da vez não cabe no meio, tenta a
## outra, e se é por uma parede ou um buraco encostado nela, as duas tentam o meio do maior
## piso livre e do igual a ele do outro lado. Se é por outra coisa, a peça vai para baixo de
## um baú e, sem baú para isso, para o meio do piso livre, se ele é bem largo. Nas ilhas da
## torre, cada uma leva a dela, que só cobre a moldura do chão se for do tamanho da ilha. A da
## mina não sai de onde os trilhos se cruzam.
func _place_emblems() -> void:
	var screen := _area.position / ChapterRooms.ROOM_TILES
	var turn := screen.x + screen.y + _look.first_emblem
	if _look.loose_emblems:
		for open_floor: Rect2i in open_floors():
			var gap := 0.0 if open_floor.size in _look.emblems else EMBLEM_GAP
			turn = _place_emblem(open_floor, turn, gap) + 1
	elif _look.track and not _look.rug:
		_place_emblem(_area, turn, 0.0)
	elif _place_emblem(_area, turn, EMBLEM_GAP) < 0 and not _dodge_rail(turn):
		var least := 0 if _emblem_for(_area, turn, 0.0) >= 0 else LANDMARK
		if least > 0 and _show_off_chest(turn):
			return
		for open_floor: Rect2i in open_floors():
			if open_floor.get_area() >= least:
				_place_emblem(open_floor, turn, EMBLEM_GAP)


## Põe a peça ao lado do trilho que passa pelo meio da sala, se houver um.
func _dodge_rail(turn: int) -> bool:
	if _taken.is_empty():
		return false
	for reach: int in range(1, DODGE + 1):
		for side: Vector2i in ChapterMap.STEPS:
			var aside := Rect2i(_area.position + side * reach, _area.size)
			if _place_emblem(aside, turn, EMBLEM_GAP) >= 0:
				return true
	return false


## Põe a peça embaixo do primeiro baú da sala que tem chão livre em toda a volta, se houver.
func _show_off_chest(turn: int) -> bool:
	for cell: Vector2i in ChapterMap.cells_in(_area):
		if ChapterMap.is_location(_map.tile(cell)):
			if _place_emblem(Rect2i(cell, Vector2i.ONE), turn, EMBLEM_GAP) >= 0:
				return true
	return false


## Põe no meio de um piso a peça que cabe nele. Devolve qual, ou -1. Nos temas com caminho,
## ela sai um pouco do meio para ficar na linha das passagens.
func _place_emblem(open_floor: Rect2i, turn: int, gap: float) -> int:
	var spots: Array[Rect2i] = [open_floor]
	if _path and open_floor.size != Vector2i.ONE:
		spots = _path.line_up(open_floor)
	for spot: Rect2i in spots:
		var kind := _emblem_for(spot, turn, gap)
		if kind < 0:
			continue
		var one := Emblem.new()
		one.texture = _look.atlas
		one.piece = ChapterMap.pixels_of(Rect2i(TileAtlas.EMBLEMS[kind], _look.emblems[kind]))
		one.place = _middle_of(spot, _look.emblems[kind])
		one.is_rug = _look.rug and kind == 0
		emblems.append(one)
		return kind
	return -1


## A primeira peça, a partir da vez, que cabe no meio de um piso com gap casas de folga até
## o que não é piso, ou -1. O piso de uma casa só é o de um baú, que fica em cima da peça.
func _emblem_for(open_floor: Rect2i, turn: int, gap: float) -> int:
	for i: int in _look.emblems.size():
		var kind := (turn + i) % _look.emblems.size()
		var place := _middle_of(open_floor, _look.emblems[kind])
		var around := ChapterMap.cells_in(_cells_under(place.grow(gap)))
		if is_open(_cells_under(place), open_floor.position) and around.all(_map.is_firm):
			return kind
	return -1


## Liga as passagens e as peças do centro, com os trilhos ou com a passadeira. A plataforma
## giratória da mina só fica onde chega uma via.
func _lay_path() -> void:
	var places: Array[Rect2] = []
	places.assign(emblems.map(func(one: Emblem) -> Rect2: return one.place))
	_path.link(places)
	if emblems and not _look.rug and not _path.docks:
		emblems.clear()
		_path = FloorPath.new(_map, _area, _taken, true)
		_path.link([])
	_taken.merge(_path.cells)
	if _look.rug:
		_roll_out()
	else:
		tracks = MineTrack.new(_path).pieces


## Recolhe a passadeira que acabaria cortada no vão de um portão aberto. floors são os chãos de
## todas as salas.
func tuck_in(floors: Array[RoomFloor]) -> void:
	if not (_look.rug and _path):
		return
	var others: Array[FloorPath] = []
	for other: RoomFloor in floors:
		if other._look.rug and other._path:
			others.append(other._path)
	_path.draw_in(others)
	_roll_out()


func _roll_out() -> void:
	tracks.clear()
	for vertex: Vector2i in _path.links:
		var arms := _path.links[vertex]
		# Ela continua um pouco embaixo do tapete do centro.
		if _path.docks.has(vertex):
			arms |= 1 << _path.docks[vertex]
		var from := Vector2i(arms, CellLot.pick(vertex, 11, RUNNERS))
		var corner := (Vector2(vertex) - Vector2(0.5, 0.5)) * TileAtlas.TILE
		tracks.append([ChapterMap.pixels_of(Rect2i(from, Vector2i.ONE)), corner])


func _has_emblem(cell: Vector2i) -> bool:
	return emblems.any(func(one: Emblem) -> bool: return one.covers(cell))


static func _middle_of(open_floor: Rect2i, size: Vector2i) -> Rect2:
	return Rect2(Vector2(open_floor.position) + Vector2(open_floor.size - size) / 2.0, size)


## As casas em que um lugar encosta, que pode começar no meio de uma.
static func _cells_under(place: Rect2) -> Rect2i:
	var from := Vector2i(place.position.floor())
	return Rect2i(from, Vector2i(place.end.ceil()) - from)


# --- Poças e enfeites soltos ----------------------------------------------


## Duas poças por tela: a grande aos pés de uma tocha, que se vê nela, e a
## pequena em qualquer lugar.
func _flood(torches: Array[Vector2]) -> void:
	for screen: Rect2i in ChapterRooms.screens_in(_area):
		var lit: Array[Vector2i] = []
		for corner: Vector2 in torches:
			var cell := ChapterMap.cell_of(corner)
			if screen.has_point(cell):
				lit.append(cell + Vector2i(-1, 1))
		_pour(lit, WIDE_POOLS)
		_pour(ChapterMap.cells_in(screen), SMALL_POOLS)


## Abre uma poça na primeira casa sorteada em que ela cabe inteira.
func _pour(corners: Array[Vector2i], pools: Array[Rect2i]) -> void:
	for corner: Vector2i in CellLot.in_turn(corners):
		var pool := pools[CellLot.chance(corner, 6) % pools.size()]
		var place := Rect2i(corner, pool.size)
		if not is_open(place) or ChapterMap.cells_in(place).any(_has_emblem):
			continue
		if puddles.all(func(other: Array) -> bool: return corner.distance_to(other[1]) >= POOL_GAP):
			pool.position.y += _look.water * POOL_ROWS
			puddles.append([pool, corner])
			take(ChapterMap.cells_in(place))
			return


func _lay_patches() -> void:
	var centres: Array[Rect2i] = []
	for one: Emblem in emblems:
		centres.append(_cells_under(one.place))
	patches = FloorPatches.new(_map, _area, _look, _taken, centres).pieces
	for patch: Array in patches:
		take(ChapterMap.cells_in(Rect2i(patch[1], (patch[0] as Rect2i).size)))


## A neve que o vento encostou no pé da parede do norte: um monte por trecho, longe dos cantos,
## das portas, das peças grandes e do calor das tochas. Devolve as casas deles.
func _pile_up(torches: Array[Vector2]) -> Array[Vector2i]:
	var warm: Array[Vector2i] = []
	for corner: Vector2 in torches:
		warm.append(ChapterMap.cell_of(corner) + Vector2i.DOWN)
	var chosen: Array[Vector2i] = []
	for cell: Vector2i in CellLot.in_turn(ChapterMap.cells_in(_area).filter(_takes_drift)):
		if cell in warm or _is_near(cell, chosen, DRIFT_GAP):
			continue
		chosen.append(cell)
		var prop := _pick(cell, _look.drifts)
		# O pé da parede passa no meio do desenho.
		var aside := (CellLot.chance(cell, 9) / 99.0 - 0.5) * DRIFT_SWAY
		var corner := Vector2(TileAtlas.TILE / 2.0 + aside, 0.0) - prop.get_size() / 2.0
		_drop(prop, cell, corner)
	return chosen


func _takes_drift(cell: Vector2i) -> bool:
	for x: int in [-1, 0, 1]:
		var beside := cell + Vector2i(x, 0)
		if not _map.is_plain(beside) or _taken.has(beside):
			return false
		if not _map.is_wall(beside + Vector2i.UP):
			return false
		if _map.height_level(beside) != _map.height_level(cell):
			return false
	return true


## Ossos, galhos e afins: poucos, junto das paredes, fora do caminho e longe dos montes de neve.
func _strew(drifts: Array[Vector2i]) -> void:
	var chosen: Array[Vector2i] = []
	var most := LITTER * ChapterRooms.screens_in(_area).size()
	for cell: Vector2i in CellLot.in_turn(ChapterMap.cells_in(_area).filter(_takes_litter)):
		if chosen.size() >= most:
			break
		if not _is_near(cell, chosen + drifts, LITTER_GAP):
			chosen.append(cell)
	for cell: Vector2i in chosen:
		var prop := _pick(cell, _look.floor_props)
		var size := prop.get_size()
		_drop(
			prop,
			cell,
			Vector2((TileAtlas.TILE - size.x) / 2.0, TileAtlas.TILE - size.y - LITTER_FOOT)
		)


## O desenho de uma casa, sorteado entre os que não têm outro igual por perto.
func _pick(cell: Vector2i, props: Array[Texture2D]) -> Texture2D:
	var first := CellLot.chance(cell, 8) % props.size()
	for i: int in props.size():
		var prop := props[(first + i) % props.size()]
		var alike := strewn.filter(func(other: Array) -> bool: return other[0] == prop)
		var cells: Array[Vector2i] = []
		cells.assign(alike.map(func(other: Array) -> Vector2i: return other[2]))
		if not _is_near(cell, cells, ALIKE_GAP):
			return prop
	return props[first]


## Põe um enfeite numa casa. corner é o canto dele, a partir do dela.
func _drop(prop: Texture2D, cell: Vector2i, corner: Vector2) -> void:
	strewn.append([prop, Vector2(cell) * TileAtlas.TILE + ArtTexture.snap(corner), cell])


static func _is_near(cell: Vector2i, others: Array[Vector2i], gap: float) -> bool:
	return others.any(func(other: Vector2i) -> bool: return other.distance_to(cell) < gap)


func _takes_litter(cell: Vector2i) -> bool:
	if not _map.is_plain(cell) or _taken.has(cell) or _hides_behind(cell + Vector2i.DOWN):
		return false
	var place := Vector2i(
		posmod(cell.x - _area.position.x, ChapterRooms.ROOM_TILES.x),
		posmod(cell.y - _area.position.y, ChapterRooms.ROOM_TILES.y)
	)
	if place.x >= PATH_COLUMNS.x and place.x <= PATH_COLUMNS.y:
		return false
	if place.y >= PATH_ROWS.x and place.y <= PATH_ROWS.y:
		return false
	var around: Array[Vector2i] = [cell + Vector2i.UP, cell + Vector2i.LEFT, cell + Vector2i.RIGHT]
	# Um portão de lado se inclina para as casas vizinhas.
	return around.any(_map.is_wall) and not around.any(_map.is_locked)


## Verdadeiro na casa de algo em pé, que tapa a casa logo ao norte. A parede que quebra e o
## degrau não passam da altura da casa deles.
func _hides_behind(front: Vector2i) -> bool:
	var is_low := _map.is_ledge(front) or _map.block_at(front) in ChapterMap.BREAKABLE
	return has_tall(front) or (ChapterMap.is_slot(_map.tile(front)) and not is_low)
