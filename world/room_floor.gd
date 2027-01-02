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
## O menor piso livre, em casas, que pede uma peça no meio, mesmo fora do centro da sala, e o
## menor salão, em que só cabe a comprida, que leva uma se ainda não há outra na tela dele. Para a
## tela ter um foco só, elas ficam a tantas casas para o lado, mais ainda se não há parede entre as
## duas, ou a tantas para baixo, e a meia tela de um trilho ou de uma passadeira. Duas iguais, em
## salas vizinhas, ficam a pelo menos tantas telas uma da outra.
const LANDMARK := 65
const HALL := 28
const APART := Vector2(14.0, 11.0)
const IN_SIGHT := 16.0
const TWIN_GAP := 0.7
## Até quantas casas a peça do centro se afasta do trilho de um bloco pesado.
const DODGE := 2
## Enfeites soltos pelo chão, por tela da sala, e a distância entre eles, em casas.
const LITTER := 3
const LITTER_GAP := 4.0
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
## A folha das peças que não são redondas (tools/pixel/landmarks.py), em casas: a comprida, dos
## salões baixos, e a soleira da porta do chefe, inteira e, onde só há uma fileira de piso, curta.
## Há uma faixa para cada altura do piso, como na dos trechos largos.
const LONG := Rect2i(0, 0, 6, 3)
const DOORSTEPS: Array[Rect2i] = [Rect2i(6, 0, 4, 2), Rect2i(6, 2, 4, 1)]
const LANDMARK_ROW := 3
## Só na folha da mina: o chão pisado em volta de um par de escoras, que são as colunas dela.
const YARD := Rect2i(10, 0, 6, 3)
const PROPS := Vector2i(2, 1)
## Da passagem do chefe ao piso na frente dela, com o portão e o que mais a fecha, em casas, e
## quantas casas de fundo tem o piso em que cabe a peça do centro no lugar da soleira.
const DOOR_DEPTH := 4
const FORECOURT := 5
## Variantes da passadeira, uma por linha da folha (tools/pixel/runner.py).
const RUNNERS := 3
## O que é cada coluna da folha do piso gasto (tools/pixel/trail.py), nos bits de
## FloorPath.sides_of_cells, e o lado do quadrado que o desenho dele repete, em casas.
const WORN: Array[int] = [1, 2, 4, 8, 3, 6, 12, 9, 16, 32, 64, 128]
const WORN_PATTERN := 4
## A soleira de um vão na folha dela (tools/pixel/thresholds.py), pelo lado da sala em que ele está,
## e até quantas casas para dentro da sala uma porta a dispensa.
const THRESHOLDS: Dictionary[Vector2i, Rect2i] = {
	Vector2i.DOWN: Rect2i(0, 0, 2, 1),
	Vector2i.UP: Rect2i(0, 1, 2, 1),
	Vector2i.LEFT: Rect2i(2, 0, 1, 2),
	Vector2i.RIGHT: Rect2i(3, 0, 1, 2),
}
const DOOR_INSIDE := 2

## As peças do centro.
var emblems: Array[Emblem] = []
## Os trilhos da mina ou a passadeira dos castelos: [pedaço da folha, canto], em pixels do
## mundo.
var tracks: Array[Array] = []
## O piso gasto de porta a porta: [casa da folha, casa da sala].
var trail: Array[Array] = []
## As soleiras dos vãos sem porta, do mesmo jeito.
var thresholds: Array[Array] = []
## O canto da terra que o chefe revolveu (DungeonTheme.burrows), em pixels do mundo, na sala dele.
var burrows := Vector2.INF
## Poças: [peça da folha, casa do canto].
var puddles: Array[Array] = []
## As peças dos trechos largos, do mesmo jeito.
var patches: Array[Array] = []
## Os enfeites soltos: [desenho, canto].
var strewn: Array[Array] = []

var _map: ChapterMap
var _area: Rect2i
var _look: DungeonTheme
var _is_lair: bool
## Casas embaixo de uma peça grande, de uma poça, de um caminho ou do trilho de um bloco
## pesado.
var _taken := {}
## Os caminhos de porta a porta: o dos trilhos ou da passadeira e o do piso gasto. Só a mina tem os
## dois.
var _path: FloorPath
var _walk: FloorPath


## Uma peça do centro: o desenho, o pedaço dele, em pixels do mundo, e o lugar, em
## casas. O canto pode cair no meio de uma casa.
class Emblem:
	var texture: Texture2D
	var piece: Rect2
	var place: Rect2
	var is_rug := false

	func covers(cell: Vector2i) -> bool:
		return place.intersects(Rect2(cell, Vector2.ONE))


## boss_ways são as passagens que levam ao chefe, pela casa do oeste de cada uma.
func _init(
	map: ChapterMap,
	area: Rect2i,
	look: DungeonTheme,
	hosts_boss: bool,
	boss_ways: Array[Vector2i] = []
) -> void:
	_map = map
	_area = area
	_look = look
	_is_lair = hosts_boss
	if look.threshold:
		_mark_ways_out()
	for block: Vector2i in map.find_all(MapLegend.HEAVY_BLOCK).filter(area.has_point):
		take(GateMechanism.rail_of(map, block, area))
	_find_way()
	if hosts_boss and look.arena:
		_lay_arena()
	if hosts_boss and look.burrows:
		burrows = Rect2(area).get_center() * TileAtlas.TILE - look.burrows.get_size() / 2.0
	elif not emblems:
		_place_emblems()
	var doorsteps: Array[Emblem] = []
	for way: Vector2i in boss_ways:
		_announce(way, doorsteps)
	# O piso gasto vai até a peça de cada salão. O trilho e a passadeira vêm antes dela, porque
	# já são o foco das telas em que passam.
	if _path:
		_lay_path()
	if _path and _has_rails():
		_tread_yards()
	if not hosts_boss:
		_fill_halls(doorsteps)
	if not _path:
		_lay_path()
	# O caminho passa por elas e vai até a porta. No vão do chefe não cai enfeite solto.
	emblems.append_array(doorsteps)
	for way: Vector2i in boss_ways:
		take([way, way + Vector2i.RIGHT])


## Enche o chão que sobrou. torches são os cantos das tochas da sala, em pixels do mundo.
func scatter(torches: Array[Vector2]) -> void:
	# Na terra que o chefe revolveu a água não empoça.
	if _look.water != DungeonTheme.Water.NONE and not burrows.is_finite():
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
	if character == MapLegend.HEAVY_BLOCK or MapLegend.STAIRWELLS.contains(character):
		return true
	return MapLegend.MECHANISMS.has(character) and MapLegend.MECHANISMS[character][0] in TALL


## Verdadeiro na casa coberta pelo tapete ou pela passadeira, que não refletem.
func has_rug(cell: Vector2i) -> bool:
	if _look.rug and _path and _path.cells.has(cell):
		return true
	return emblems.any(func(one: Emblem) -> bool: return one.is_rug and one.covers(cell))


## Verdadeiro na casa com um pedaço de poça.
func has_puddle(cell: Vector2i) -> bool:
	return puddles.any(
		func(one: Array) -> bool: return Rect2i(one[1], (one[0] as Rect2i).size).has_point(cell)
	)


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
	# O piso gasto é o mesmo chão, fora entre os trilhos.
	var is_worn := _walk and _walk.cells.has(cell) and not (_path and _path.cells.has(cell))
	if _has_emblem(cell) or _taken.has(cell) and not is_worn:
		return PawPrints.HARD
	return _look.soil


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
	var turn := _turn()
	if _look.loose_emblems:
		for open_floor: Rect2i in open_floors():
			var gap := 0.0 if open_floor.size in _look.emblems else EMBLEM_GAP
			turn = _place_emblem(open_floor, turn, gap) + 1
	elif _has_rails():
		_place_emblem(_area, turn, 0.0)
	elif _place_emblem(_area, turn, EMBLEM_GAP) < 0 and not _dodge_rail(turn):
		var least := 0 if _emblem_for(_area, turn, 0.0) >= 0 else LANDMARK
		if least > 0 and _show_off_chest(turn):
			return
		for open_floor: Rect2i in open_floors():
			if open_floor.get_area() >= least:
				_place_emblem(open_floor, turn, EMBLEM_GAP)


## Verdadeiro na mina, em que as passagens se ligam por trilhos, e não por passadeira.
func _has_rails() -> bool:
	return _look.track != null and not _look.rug


## A vez da sala entre as peças do centro.
func _turn() -> int:
	var screen := _area.position / ChapterRooms.ROOM_TILES
	return screen.x + screen.y + _look.first_emblem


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
	var path := _path if _path else _walk
	if path and open_floor.size != Vector2i.ONE:
		spots = path.line_up(open_floor)
	for spot: Rect2i in spots:
		var kind := _emblem_for(spot, turn, gap)
		if kind < 0:
			continue
		var piece := _centrepiece(kind)
		emblems.append(_emblem(piece, _middle_of(spot, piece.size)))
		_look.turns.take(piece, emblems[-1].place.get_center())
		return kind
	return -1


## Onde está, na folha do tema, uma das peças do centro, em casas.
func _centrepiece(kind: int) -> Rect2i:
	return Rect2i(TileAtlas.EMBLEMS[kind], _look.emblems[kind])


## As que não são redondas clareiam com a altura do piso, como ele.
func _emblem(piece: Rect2i, place: Rect2) -> Emblem:
	var one := Emblem.new()
	one.texture = _look.atlas
	one.place = place
	one.is_rug = _look.rug and piece.position != TileAtlas.EMBLEMS[1]
	if piece in [LONG, YARD] or piece in DOORSTEPS:
		one.texture = _look.landmarks
		piece.position.y += LANDMARK_ROW * _map.height_level(Vector2i(place.position.floor()))
	one.piece = ChapterMap.pixels_of(piece)
	return one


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


## Anuncia no piso uma passagem que leva ao chefe, que fica sempre ao norte: com a peça do
## centro, no eixo dela, onde há fundo para isso, ou com a soleira do tema, encostada nela.
func _announce(way: Vector2i, doorsteps: Array[Emblem]) -> void:
	for y: int in range(way.y, way.y + DOOR_DEPTH):
		var front := Rect2i(way.x - 2, y, 6, FORECOURT)
		if is_open(front) and not _is_seen(front, emblems):
			while is_open(front.grow_side(SIDE_BOTTOM, 1)):
				front.size.y += 1
			if _place_emblem(front, _turn(), EMBLEM_GAP) >= 0:
				return
		for piece: Rect2i in DOORSTEPS:
			var place := Rect2i(Vector2i(way.x - 1, y), piece.size)
			if is_open(place) and not ChapterMap.cells_in(place).any(_has_emblem):
				doorsteps.append(_emblem(piece, place))
				return


## Põe uma peça no meio de cada salão que ainda não divide a tela com outra, do maior ao menor. A
## da vez é a que tem a igual mais longe na dungeon, entre as do centro e a comprida.
func _fill_halls(doorsteps: Array[Emblem]) -> void:
	var passed := _taken.duplicate()
	while true:
		var halls := open_floors()
		if halls.is_empty() or halls[0].get_area() < HALL:
			break
		var bare := halls.filter(
			func(hall: Rect2i) -> bool: return not _is_seen(hall, emblems + doorsteps)
		)
		if bare:
			_fill_alike(bare)
		for hall: Rect2i in halls:
			take(ChapterMap.cells_in(hall))
	_taken = passed


## A mesma peça no meio de cada um destes salões, que são um só ou dois em espelho. O tablado
## da mina fica de fora, porque só vai aonde chega uma via.
func _fill_alike(halls: Array[Rect2i]) -> void:
	var pieces: Array[Rect2i] = [LONG]
	if not _has_rails():
		pieces.append_array(range(_look.emblems.size()).map(_centrepiece))
	for i: int in _look.turns.order(pieces, Rect2(halls[0]).get_center(), TWIN_GAP):
		var place := _middle_of(halls[0], pieces[i].size)
		if Rect2(halls[0]).encloses(place.grow(EMBLEM_GAP)):
			for hall: Rect2i in halls:
				emblems.append(_emblem(pieces[i], _middle_of(hall, pieces[i].size)))
				_look.turns.take(pieces[i], Rect2(hall).get_center())
			return


## Verdadeiro no salão de que já se vê uma dessas peças, um trilho ou uma passadeira.
func _is_seen(hall: Rect2i, others: Array[Emblem]) -> bool:
	var middle := Rect2(hall).get_center()
	# Na beirinha da tela o caminho não conta.
	var reach := PieceTurns.VIEW / 2.0 - Vector2.ONE
	# O trecho curto some depois (FloorPath.settle).
	if _path and _path.cells.size() > 2 * FloorPath.SHORTEST:
		for cell: Vector2i in _path.cells:
			if Rect2(middle - reach, 2.0 * reach).has_point(cell):
				return true
	for one: Emblem in others:
		var other := one.place.get_center()
		var apart := (other - middle).abs()
		if apart.y < APART.y and apart.x < IN_SIGHT:
			if apart.x < APART.x or not _is_wall_between(middle, other):
				return true
	return false


func _is_wall_between(from: Vector2, to: Vector2) -> bool:
	var steps := ceili(from.distance_to(to) * 2.0)
	return range(steps).any(
		func(i: int) -> bool: return _map.is_wall(Vector2i(from.lerp(to, float(i) / steps)))
	)


## Pisa o chão em volta das escoras da mina que ficam no meio de um piso livre, um pouco para o
## lado se de um deles há um buraco. O piso gasto pode ir até lá.
func _tread_yards() -> void:
	var is_prop := func(at: Vector2i) -> bool: return _map.tile(at) == ChapterMap.PILLAR
	for cell: Vector2i in ChapterMap.cells_in(_area):
		var props := Rect2i(cell, PROPS)
		if not ChapterMap.cells_in(props).all(is_prop):
			continue
		var level := _map.height_level(cell + Vector2i.LEFT)
		var is_free := func(at: Vector2i) -> bool:
			var is_even := _map.is_clear(at) and _map.height_level(at) == level
			return props.has_point(at) or is_even and not _path.cells.has(at)
		for aside: int in [0, -1, 1]:
			# De baixo, porque o que se vê das escoras no chão é o pé delas.
			var place := Rect2(Vector2(cell) + Vector2(aside - 2.0, -0.5), YARD.size)
			if ChapterMap.cells_in(_cells_under(place)).all(is_free):
				emblems.append(_emblem(YARD, place))
				break


## Um vão sem porta se confunde com o piso, e por isso tem outro. O que já tem uma porta ou uma
## grade do lado de dentro não precisa.
func _mark_ways_out() -> void:
	for doorway: Rect2i in ChapterRooms.doorways(_map, _area):
		for side: Vector2i in THRESHOLDS:
			if _is_way_out(doorway, side):
				var piece := THRESHOLDS[side]
				for cell: Vector2i in ChapterMap.cells_in(doorway):
					if (cell - doorway.position) % piece.size == Vector2i.ZERO:
						thresholds.append([piece, cell])


func _is_way_out(doorway: Rect2i, side: Vector2i) -> bool:
	if _area.encloses(Rect2i(doorway.position + side, doorway.size)):
		return false
	var size := THRESHOLDS[side].size
	if doorway.size % size != Vector2i.ZERO or _map.height_level(doorway.position) > 0:
		return false
	for cell: Vector2i in ChapterMap.cells_in(doorway):
		for step: int in DOOR_INSIDE:
			if ChapterMap.is_slot(_map.tile(cell - side * (step + 1))):
				return false
	return true


## Na sala que o chefe revolveu só há terra, sem trilho nem tablado.
func _find_way() -> void:
	if _look.track and not (_is_lair and _look.burrows):
		var kind := FloorPath.Kind.RUNNER if _look.rug else FloorPath.Kind.RAILS
		_path = FloorPath.new(_map, _area, _taken, kind)
	if _look.trail:
		_walk = FloorPath.new(_map, _area, _taken, FloorPath.Kind.TRAIL)


## Liga as passagens e as peças do centro. O tablado da mina só fica onde chega uma
## via, e o chão batido segue os trilhos e vai também às portas a que eles não chegam.
func _lay_path() -> void:
	var places: Array[Rect2] = []
	places.assign(emblems.map(func(one: Emblem) -> Rect2: return one.place))
	if _path:
		_path.link(places)
	if _path and _has_rails():
		if emblems and not _path.docks:
			emblems.clear()
			places.clear()
			_find_way()
			_path.link(places)
		tracks = MineTrack.new(_path).pieces
	if _walk:
		_walk.link(places, _path)
	for path: FloorPath in [_path, _walk]:
		if path:
			_taken.merge(path.cells)


## Acerta os caminhos das salas uns com os outros, com todas elas já prontas, e põe no lugar as
## peças da passadeira e do piso gasto. Um não segue pelo outro: na divisa de dois temas, os dois
## acabam.
static func tuck_in(floors: Array[RoomFloor]) -> void:
	var rugs: Array[FloorPath] = []
	var walks: Array[FloorPath] = []
	for one: RoomFloor in floors:
		if one._look.rug:
			rugs.append(one._path)
		if one._walk:
			walks.append(one._walk)
	var whole := FloorPath.settle(rugs)
	FloorPath.settle(walks)
	for one: RoomFloor in floors:
		if one._look.rug:
			one._roll_out(whole)
		if one._walk:
			one._wear_down()


## whole são os sentidos de cada vértice com os das outras salas, para a passadeira não ter
## franja na divisa.
func _roll_out(whole: Dictionary[Vector2i, int]) -> void:
	for vertex: Vector2i in _path.links:
		var arms := whole[vertex]
		# Ela continua um pouco embaixo do tapete do centro.
		if _path.docks.has(vertex):
			arms |= 1 << _path.docks[vertex]
		var from := Vector2i(arms, CellLot.pick(vertex, 11, RUNNERS))
		var corner := (Vector2(vertex) - Vector2(0.5, 0.5)) * TileAtlas.TILE
		tracks.append([ChapterMap.pixels_of(Rect2i(from, Vector2i.ONE)), corner])


## Onde o piso gasto passa por dois lados de uma casa que não se tocam, vai uma peça para cada um.
## Nos temas em que ele tem lajes próprias, a folha tem um grupo de linhas para cada altura.
func _wear_down() -> void:
	var sides := _walk.sides_of_cells()
	var rows := WORN_PATTERN * WORN_PATTERN
	var heights := _look.trail.get_height() / int(TileAtlas.TILE) / rows
	for cell: Vector2i in sides:
		var row := posmod(cell.y, WORN_PATTERN) * WORN_PATTERN + posmod(cell.x, WORN_PATTERN)
		row += mini(_map.height_level(cell), heights - 1) * rows
		var parts: Array = [sides[cell]]
		if sides[cell] not in WORN:
			parts = range(WORN.size()).map(func(bit: int) -> int: return sides[cell] & 1 << bit)
		for part: int in parts:
			if part > 0:
				trail.append([Vector2i(WORN.find(part), row), cell])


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
		# O pé da parede passa no meio do desenho.
		var aside := (CellLot.chance(cell, 9) / 99.0 - 0.5) * DRIFT_SWAY
		var spot := Vector2(TileAtlas.TILE / 2.0 + aside, 0.0)
		if _drop(_look.drifts, cell, spot, Vector2(0.5, 0.5)):
			chosen.append(cell)
	return chosen


func _takes_drift(cell: Vector2i) -> bool:
	for x: int in [-1, 0, 1]:
		var beside := cell + Vector2i(x, 0)
		if not _is_bare(beside):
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
	var props := _look.fitting(_look.floor_props, _is_lair)
	var foot := Vector2(TileAtlas.TILE / 2.0, TileAtlas.TILE - LITTER_FOOT)
	for cell: Vector2i in CellLot.in_turn(ChapterMap.cells_in(_area).filter(_takes_litter)):
		if chosen.size() >= most:
			break
		if _is_near(cell, chosen + drifts, LITTER_GAP):
			continue
		if _drop(props, cell, foot, Vector2(0.5, 1.0)):
			chosen.append(cell)


## Põe numa casa o enfeite da vez, ou nenhum, se todos já estão por perto (PieceTurns.fresh).
## spot é o ponto dela em que fica o pé dele, e foot, onde é o pé no desenho, em fração do
## tamanho.
func _drop(props: Array[Texture2D], cell: Vector2i, spot: Vector2, foot: Vector2) -> bool:
	var turn := _look.turns.fresh(props, Vector2(cell))
	if turn.is_empty():
		return false
	var prop := props[turn[0]]
	_look.turns.take(prop, Vector2(cell))
	var corner := ArtTexture.snap(spot - prop.get_size() * foot)
	strewn.append([prop, Vector2(cell) * TileAtlas.TILE + corner])
	return true


static func _is_near(cell: Vector2i, others: Array[Vector2i], gap: float) -> bool:
	return others.any(func(other: Vector2i) -> bool: return other.distance_to(cell) < gap)


## Verdadeiro no piso comum sem nada em cima, nem uma peça grande.
func _is_bare(cell: Vector2i) -> bool:
	return _map.is_plain(cell) and not _taken.has(cell) and not _has_emblem(cell)


func _takes_litter(cell: Vector2i) -> bool:
	if not _is_bare(cell) or _hides_behind(cell + Vector2i.DOWN):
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
	var what := _map.tile(front)
	var is_low := _map.is_ledge(front) or _map.block_at(front) in ChapterMap.BREAKABLE
	var is_high := what == ChapterMap.PILLAR or has_tall(front)
	return is_high or (ChapterMap.is_slot(what) and not is_low)
