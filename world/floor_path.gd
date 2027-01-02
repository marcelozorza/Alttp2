class_name FloorPath
extends RefCounted
## A rede de caminhos pelo chão de uma sala, do tamanho e da forma que ela tiver, para levar
## o olho de porta a porta: por ela correm os trilhos da mina (MineTrack), a passadeira dos
## castelos e, nos outros temas, o piso gasto de tanto passar gente (RoomFloor). É só desenho,
## sem colisão.
##
## O caminho anda na linha entre duas casas, de canto em canto delas (os vértices), com chão
## livre do mesmo nível dos dois lados. Quem o procura é o motor (AStar3D), numa grade de dois
## andares: num se anda em pé, no outro, deitado, e a distância entre eles é o preço de uma
## curva. O que já tem caminho custa pouco, e por isso os trajetos se juntam numa rede.

## Os sentidos de um passo. O contrário de um é ele com o segundo bit trocado, e os deitados
## são ímpares.
enum Way { UP, RIGHT, DOWN, LEFT }
## O que corre pela rede. O piso gasto dobra mais vezes, e com qualquer passo.
enum Kind { RAILS, RUNNER, TRAIL }

const WAYS: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
## As quinas de uma casa, a partir da de cima à direita.
const CORNERS: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.ONE, Vector2i.DOWN, Vector2i.ZERO]
## O preço de uma curva, em casas, e o de cada casa: livre, rente a uma parede e já com
## caminho.
const TURN := 8.0
const FREE := 4.0
const TIGHT := 7.0
const LAID := 1.0
## Quantas curvas um trajeto pode ter, na ordem de Kind, e o que vai até uma porta de dentro da
## sala, e quantas casas ele anda, no mínimo, depois de cada uma.
const MOST_TURNS: Array[int] = [3, 1, 4]
const DOOR_TURNS: Array[int] = [1, 1, 3]
const RUN := 2
## Quanto a peça do centro sai do lugar para ficar na linha de uma passagem, em partes do lado
## menor da sala.
const SLACK := 5
## Quantas casas anda a via que não leva a lugar nenhum.
const STRAY := 6
## A largura das passagens, em casas.
const OPENING := 2
## O piso da escadaria, que só se sobe de frente.
const STAIRS := 9
## Até quantas casas da ponta de um caminho fica o portão que a recolhe, e quantas anda, no
## mínimo, a passadeira ou o piso gasto, com o que segue dele nas outras salas.
const NEAR_GATE := 3
const SHORTEST := 4
## Os sentidos de um vértice na ponta de uma reta, na ordem de Way, e no meio dela.
const PLAIN_ARMS: Array[int] = [1, 2, 4, 8, 5, 10]

## Os sentidos ligados em cada vértice, um bit para cada um, na ordem de Way.
var links: Dictionary[Vector2i, int] = {}
## Onde a rede entra numa peça do centro, com o sentido para dentro dela, e onde uma via acaba
## quebrada.
var docks: Dictionary[Vector2i, int] = {}
var breaks: Dictionary[Vector2i, bool] = {}
## As casas dos dois lados do caminho.
var cells: Dictionary[Vector2i, bool] = {}

var _map: ChapterMap
var _area: Rect2i
var _kind := Kind.RUNNER
## O meio de cada passagem da sala, com o sentido em que o caminho entra por ela, e o de cada
## lado das portas de dentro, com o sentido em que ele a cruza.
var _gates: Array[Vector3i] = []
var _doors: Array[Vector3i] = []
## O nível do chão, mais 1, de cada casa em que se passa, e STAIRS na escadaria.
var _floor: Dictionary[Vector2i, int] = {}
var _graph := AStar3D.new()


## closed são as casas em que não se passa. Só a passadeira vai embaixo dos baús.
func _init(map: ChapterMap, area: Rect2i, closed: Dictionary, kind: Kind) -> void:
	_map = map
	_area = area
	_kind = kind
	for cell: Vector2i in ChapterMap.cells_in(area):
		var footing := _footing(cell)
		if footing > 0 and not closed.has(cell):
			_floor[cell] = footing
	var last := area.end - Vector2i.ONE
	_look_along(Rect2i(area.position, Vector2i(area.size.x, 1)), Way.DOWN)
	_look_along(Rect2i(area.position.x, last.y, area.size.x, 1), Way.UP)
	_look_along(Rect2i(area.position, Vector2i(1, area.size.y)), Way.RIGHT)
	_look_along(Rect2i(last.x, area.position.y, 1, area.size.y), Way.LEFT)
	_look_at_stairs()
	if kind == Kind.TRAIL:
		_look_outside()
	for cell: Vector2i in ChapterMap.cells_in(area.grow(-1)):
		if ChapterMap.is_slot(map.tile(cell)):
			_find_door(cell, Way.DOWN)
			_find_door(cell, Way.RIGHT)


## Verdadeiro se um vértice ligado nesses sentidos é uma curva ou um encontro.
static func bends(arms: int) -> bool:
	return arms not in PLAIN_ARMS


## Um piso livre e os iguais a ele com o meio na linha das passagens mais perto, do que fica
## na linha de duas ao que não sai do lugar.
func line_up(open_floor: Rect2i) -> Array[Rect2i]:
	var half := open_floor.size / 2
	var middle := open_floor.position + half
	var aside := _area.size
	for gate: Vector3i in _gates:
		var axis := gate.z % 2
		if absi(gate[axis] - middle[axis]) < absi(aside[axis]):
			aside[axis] = gate[axis] - middle[axis]
	for axis: int in 2:
		if absi(aside[axis]) > mini(_area.size.x, _area.size.y) / SLACK:
			aside[axis] = 0
	var floors: Array[Rect2i] = []
	for step: Vector2i in [aside, Vector2i(aside.x, 0), Vector2i(0, aside.y), Vector2i.ZERO]:
		floors.append(Rect2i(middle + step - half, half * 2))
	return floors


## Liga cada passagem a uma das peças do centro, que ficam em places, às outras passagens ou à
## porta de dentro mais perto. Com laid, a rede já começa com o que há em outra da mesma sala.
func link(places: Array[Rect2], laid: FloorPath = null) -> void:
	for place: Rect2 in places:
		for cell: Vector2i in ChapterMap.cells_in(_inside_of(place)):
			_floor.erase(cell)
	_build_graph()
	if laid:
		_follow(laid)
	# Uma peça do centro pode ficar bem na frente de uma passagem.
	var is_open := func(one: Vector3i) -> bool: return _graph.has_point(_point_of(one))
	_doors = _doors.filter(is_open)
	var left := _gates.filter(is_open)
	# As outras vão ter com as que já têm caminho.
	left.sort_custom(func(a: Vector3i, b: Vector3i) -> bool: return _is_on(a) and not _is_on(b))
	for place: Rect2 in places:
		left = _join(left, _add_hub(place))
	while left:
		var first: Vector3i = left.pop_front()
		var rest := _join(left, _point_of(first))
		if rest.size() == left.size():
			_seek_door(first)
		left = rest
	_write_down()


func _follow(laid: FloorPath) -> void:
	for vertex: Vector2i in laid.links:
		for way: int in [Way.RIGHT, Way.DOWN]:
			if laid.links[vertex] >> way & 1:
				_lay([vertex, vertex + WAYS[way]])
	docks.merge(laid.docks)


func _is_on(gate: Vector3i) -> bool:
	return links.has(Vector2i(gate.x, gate.y))


## Acerta os caminhos de todas as salas uns com os outros: recolhe as pontas soltas e tira os que
## ficam curtos demais. Devolve os sentidos de cada vértice, com os de todas as salas que o
## dividem.
static func settle(paths: Array[FloorPath]) -> Dictionary[Vector2i, int]:
	for path: FloorPath in paths:
		path._draw_in(paths)
	var whole := _merged(paths)
	var seen: Dictionary[Vector2i, bool] = {}
	for start: Vector2i in whole:
		if seen.has(start):
			continue
		var line := _reached_from(start, whole, seen)
		if line.size() <= SHORTEST:
			for path: FloorPath in paths:
				path._forget(line)
	return _merged(paths)


static func _merged(paths: Array[FloorPath]) -> Dictionary[Vector2i, int]:
	var whole: Dictionary[Vector2i, int] = {}
	for path: FloorPath in paths:
		for vertex: Vector2i in path.links:
			whole[vertex] = whole.get(vertex, 0) | path.links[vertex]
	return whole


## Os vértices ligados a um, com ele, fora os de seen, em que ele os anota.
static func _reached_from(
	start: Vector2i, whole: Dictionary[Vector2i, int], seen: Dictionary[Vector2i, bool]
) -> Array[Vector2i]:
	var line: Array[Vector2i] = [start]
	seen[start] = true
	var at := 0
	while at < line.size():
		for way: int in WAYS.size():
			var next := line[at] + WAYS[way]
			if whole[line[at]] >> way & 1 and not seen.has(next):
				seen[next] = true
				line.append(next)
		at += 1
	return line


func _forget(line: Array[Vector2i]) -> void:
	for vertex: Vector2i in line:
		links.erase(vertex)
		docks.erase(vertex)
	_mark_cells()


## Recolhe a ponta solta que acaba no vão de um portão trancado, atrás dele ou logo depois:
## aberto, ele mostraria a passadeira cortada ali. A que segue por um caminho de outra sala, dos
## de others, fica. O pedaço curto que sobra, solto dos dois lados, sai inteiro. O piso gasto que
## acaba na divisa com uma sala sem ele para uma casa antes, para se desfazer deste lado.
func _draw_in(others: Array[FloorPath]) -> void:
	var inner := Rect2i(_area.position + Vector2i.ONE, _area.size - Vector2i.ONE)
	for vertex: Vector2i in links.keys():
		if not _is_loose(vertex, others):
			continue
		var way := PLAIN_ARMS.find(links[vertex])
		var line := _straight_from(vertex, way)
		var extra := int(_kind == Kind.TRAIL and not inner.has_point(vertex))
		for i: int in mini(NEAR_GATE, line.size() - 1):
			var cell := _beside(line[i], way)[0]
			var is_behind := way == Way.UP and _map.is_locked(cell + Vector2i.DOWN)
			if is_behind or _map.is_locked(cell):
				extra = i + 1
		if extra > 0 and line.size() - extra <= RUN * 2 and _is_loose(line[-1], others):
			extra = line.size() - 1
		for i: int in extra:
			links[line[i]] ^= 1 << way
			links[line[i + 1]] ^= 1 << (way ^ 2)
	_mark_cells()


## Verdadeiro na ponta de um caminho que não chega a uma peça do centro nem segue por outro.
func _is_loose(vertex: Vector2i, others: Array[FloorPath]) -> bool:
	var is_end := PLAIN_ARMS.find(links.get(vertex, 0)) in range(WAYS.size())
	var goes_on := func(other: FloorPath) -> bool: return other != self and other.links.has(vertex)
	return is_end and not docks.has(vertex) and not others.any(goes_on)


## Os vértices que seguem em linha reta de uma ponta, com ela.
func _straight_from(vertex: Vector2i, way: int) -> Array[Vector2i]:
	var line: Array[Vector2i] = [vertex]
	while links[line[-1]] >> way & 1:
		line.append(line[-1] + WAYS[way])
	return line


## Por onde o caminho passa em cada casa da sala: um bit para cada lado dela, na ordem de Way. Na
## que ele só toca pela quina, os bits vêm depois desses, da de cima à direita à de cima à
## esquerda.
func sides_of_cells() -> Dictionary[Vector2i, int]:
	var sides: Dictionary[Vector2i, int] = {}
	for vertex: Vector2i in links:
		for way: int in [Way.RIGHT, Way.DOWN]:
			if links[vertex] >> way & 1:
				var beside := _beside(vertex, way)
				sides[beside[0]] = sides.get(beside[0], 0) | 1 << 3 - way
				sides[beside[1]] = sides.get(beside[1], 0) | 1 << (3 - way ^ 2)
	var corners: Dictionary[Vector2i, int] = {}
	for vertex: Vector2i in links:
		var way := range(WAYS.size()).find_custom(
			func(one: int) -> bool: return links[vertex] >> one & 1
		)
		var level := _map.height_level(_beside(vertex, way)[0])
		for i: int in CORNERS.size():
			var cell := vertex - CORNERS[i]
			if sides.has(cell) or not _area.has_point(cell) or not _map.is_firm(cell):
				continue
			if _map.height_level(cell) == level:
				corners[cell] = corners.get(cell, 0) | 1 << WAYS.size() + i
	sides.merge(corners)
	return sides


# --- O chão ---------------------------------------------------------------


## O caminho passa embaixo das portas e das cercas. A parede rachada é segredo, e nenhum a
## denuncia.
func _footing(cell: Vector2i) -> int:
	var character := _map.tile(cell)
	var level := ChapterMap.PLAIN.find(character)
	if level >= 0:
		return level + 1
	if character == MapLegend.STAIRWAY:
		return STAIRS
	var is_open := _map.is_clear(cell)
	if ChapterMap.is_slot(character):
		is_open = not _map.is_ledge(cell) and _map.block_at(cell) not in ChapterMap.BREAKABLE
	elif ChapterMap.is_location(character):
		is_open = _kind == Kind.RUNNER
	return _map.height_level(cell) + 1 if is_open else 0


## Guarda as passagens de um lado da sala, que acaba sempre em parede.
func _look_along(side: Rect2i, way: int) -> void:
	var gap: Array[Vector2i] = []
	for cell: Vector2i in ChapterMap.cells_in(side):
		if _map.is_inside(cell):
			gap.append(cell)
			continue
		if _is_opening(gap.size()):
			_add_gate(gap[gap.size() / 2] - WAYS[way].mini(0), way)
		gap.clear()


func _add_gate(vertex: Vector2i, way: int) -> void:
	if _passes(vertex, way):
		_gates.append(Vector3i(vertex.x, vertex.y, way))


## O caminho de uma escada entre andares começa ao pé dela, na frente da entrada.
func _look_at_stairs() -> void:
	for character: String in MapLegend.STAIRWELLS:
		for place: Rect2i in _map.slot_groups(character):
			if _area.encloses(place):
				_add_gate(place.end + Vector2i.LEFT, Way.DOWN)


## O piso gasto começa na saída da dungeon, que fica no pé da sala, embaixo de onde o Giorgino
## entra.
func _look_outside() -> void:
	for start: Vector2i in _map.find_all(MapLegend.PLAYER).filter(_area.has_point):
		var foot := start
		while _floor.has(foot + Vector2i.DOWN):
			foot.y += 1
		for side: int in [0, 1]:
			var vertex := foot + Vector2i(side, 1)
			if _passes(vertex, Way.UP):
				_gates.append(Vector3i(vertex.x, vertex.y, Way.UP))
				return


## O piso gasto segue também pelas passagens largas, no meio delas.
func _is_opening(width: int) -> bool:
	return width == OPENING or _kind == Kind.TRAIL and width == OPENING * 2


## Guarda os dois lados de uma porta de duas casas, das quais cell é a primeira, com o chão
## fechado em volta.
func _find_door(cell: Vector2i, way: int) -> void:
	var side := _across(way)
	var is_double := _map.tile(cell) == _map.tile(cell + side) and _passes(cell + side, way)
	if is_double and not (_floor.has(cell - side) or _floor.has(cell + side * 2)):
		var far := cell + side + WAYS[way]
		_doors.append(Vector3i(cell.x + side.x, cell.y + side.y, way))
		_doors.append(Vector3i(far.x, far.y, way ^ 2))


## Verdadeiro se há chão do mesmo nível dos dois lados do passo que sai de um vértice.
func _passes(vertex: Vector2i, way: int) -> bool:
	var cell := vertex + WAYS[way].mini(0)
	var level: int = _floor.get(cell, 0)
	if level == 0 or level != _floor.get(cell - _across(way), 0):
		return false
	return level < STAIRS or way % 2 == 0


## As duas casas dos lados do passo que sai de um vértice.
static func _beside(vertex: Vector2i, way: int) -> Array[Vector2i]:
	var cell := vertex + WAYS[way].mini(0)
	return [cell - _across(way), cell]


## O sentido que cruza o de um passo.
static func _across(way: int) -> Vector2i:
	return Vector2i.RIGHT if way % 2 == 0 else Vector2i.DOWN


## As casas que uma peça do centro cobre inteiras.
static func _inside_of(place: Rect2) -> Rect2i:
	var from := Vector2i(place.position.ceil())
	return Rect2i(from, Vector2i(place.end.floor()) - from)


# --- A procura ------------------------------------------------------------


## Cada vértice em que se passa tem um ponto em cada andar da grade, ligado aos do lado no mesmo
## andar. Quem troca de andar já anda duas casas, para uma curva não encostar na seguinte.
func _build_graph() -> void:
	# Os dois pontos de cada passo para baixo ou para a direita.
	var steps: Dictionary[Vector3i, Vector2i] = {}
	for cell: Vector2i in _floor:
		for way: int in [Way.RIGHT, Way.DOWN]:
			if _passes(cell, way):
				var ends := Vector2i(_add_point(cell, way), _add_point(cell + WAYS[way], way))
				steps[Vector3i(cell.x, cell.y, way)] = ends
				_graph.connect_points(ends.x, ends.y)
	for step: Vector3i in steps:
		var next := step + Vector3i(WAYS[step.z].x, WAYS[step.z].y, 0)
		if steps.has(next):
			_add_turn(steps[step].x, steps[next].y)
			_add_turn(steps[next].y, steps[step].x)


func _add_point(vertex: Vector2i, way: int) -> int:
	var point := _number(vertex, way)
	if not _graph.has_point(point):
		var side := _across(way)
		var is_free := _floor.has(vertex - side * 2) and _floor.has(vertex + side)
		var spot := Vector3(vertex.x, vertex.y, way % 2 * TURN)
		_graph.add_point(point, spot, FREE if is_free else TIGHT)
	return point


## Liga a um ponto o do mesmo vértice de outro, no outro andar.
func _add_turn(from: int, to: int) -> void:
	if _graph.has_point(from ^ 1):
		_graph.connect_points(from ^ 1, to, false)


func _number(vertex: Vector2i, way: int) -> int:
	var place := vertex - _area.position
	return (place.y * (_area.size.x + 1) + place.x) * 2 + way % 2


## O ponto de uma passagem ou de um lado de uma porta.
func _point_of(passage: Vector3i) -> int:
	return _number(Vector2i(passage.x, passage.y), passage.z)


## Põe no meio de uma peça do centro, entre os dois andares, o ponto a que os trajetos chegam,
## pelo meio de cada lado dela que cai num vértice. Devolve o número dele.
func _add_hub(place: Rect2) -> int:
	var hub := _graph.get_available_point_id()
	var middle := place.get_center()
	var inside := Rect2(_inside_of(place))
	_graph.add_point(hub, Vector3(middle.x, middle.y, TURN / 2.0))
	for way: int in WAYS.size():
		var edge := inside.get_center() + Vector2(WAYS[way]) * inside.size / 2.0
		edge[way % 2] = middle[way % 2]
		var point := _number(Vector2i(edge.round()), way)
		if edge.is_equal_approx(edge.round()) and _graph.has_point(point):
			_graph.connect_points(point, hub, false)
	return hub


## Leva a uma raiz as passagens que chegam a ela, da mais perto à mais longe. Devolve as
## outras.
func _join(gates: Array[Vector3i], root: int) -> Array[Vector3i]:
	var goal := _graph.get_point_position(root)
	_sort_by(
		gates, func(gate: Vector3i) -> float: return absf(gate.x - goal.x) + absf(gate.y - goal.y)
	)
	return gates.filter(
		func(gate: Vector3i) -> bool: return not _reach(gate, root, MOST_TURNS[_kind])
	)


## Leva uma passagem à porta de dentro mais perto, de preferência bem em frente a ela. As vias
## seguem um pouco depois da porta, ou da passagem, se não há porta, e acabam quebradas.
func _seek_door(gate: Vector3i) -> void:
	var across := gate.z % 2
	_sort_by(
		_doors,
		func(door: Vector3i) -> float:
			return absi(door[1 - across] - gate[1 - across]) + 3 * absi(door[across] - gate[across])
	)
	var end := gate
	for door: Vector3i in _doors:
		if _reach(gate, _point_of(door), DOOR_TURNS[_kind]):
			end = door
			break
	if _kind == Kind.RAILS:
		_leave_broken(end)


static func _sort_by(passages: Array[Vector3i], worth: Callable) -> void:
	passages.sort_custom(
		func(a: Vector3i, b: Vector3i) -> bool: return worth.call(a) < worth.call(b)
	)


## Traça o caminho de uma passagem à raiz, ou à rede que já chega nela. Falso se não dá ou se
## faria curvas demais.
func _reach(gate: Vector3i, root: int, most: int) -> bool:
	var line: Array[Vector2i] = [Vector2i(gate.x, gate.y)]
	var route := _graph.get_point_path(_point_of(gate), root)
	if route.is_empty():
		return false
	var dock := -1
	for spot: Vector3 in route.slice(1):
		var gap := Vector2(spot.x, spot.y) - Vector2(line[-1])
		var step := Vector2i(gap.sign())
		if spot.z == TURN / 2.0:
			dock = WAYS.find(step)
			break
		for i: int in int(absf(gap.x) + absf(gap.y)):
			# Uma volta de um passo é o desvio de uma casa para o lado.
			if line.size() > 1 and line[-2] == line[-1] + step:
				line.pop_back()
			else:
				line.append(line[-1] + step)
	var contact := line.find_custom(func(vertex: Vector2i) -> bool: return links.has(vertex))
	if contact >= 0:
		line.resize(contact + 1)
		dock = -1
	var turns := _turns_of(line)
	if turns.size() > most or _kind != Kind.TRAIL and not _is_smooth(line, turns):
		return false
	_lay(line)
	if dock >= 0:
		docks[line[-1]] = dock
	return true


# --- A rede ---------------------------------------------------------------


## Os lugares de um trajeto em que ele dobra.
static func _turns_of(line: Array[Vector2i]) -> Array[int]:
	var turns: Array[int] = []
	for i: int in range(1, line.size() - 1):
		if line[i - 1] + line[i + 1] != line[i] * 2:
			turns.append(i)
	return turns


## Verdadeiro se há chão para endireitar depois da última dobra. O desvio de uma casa pede mais
## uma, e nenhuma outra dobra.
static func _is_smooth(line: Array[Vector2i], turns: Array[int]) -> bool:
	if turns.is_empty():
		return true
	var tail := line.size() - 1 - turns[-1]
	for i: int in range(1, turns.size()):
		if turns[i] - turns[i - 1] < RUN:
			return turns.size() == 2 and tail > RUN
	return tail >= RUN


## Põe um trajeto na rede. Outro não corre colado nele, nem o encontra ao lado de uma curva.
func _lay(line: Array[Vector2i]) -> void:
	for i: int in range(1, line.size()):
		var way := WAYS.find(line[i] - line[i - 1])
		links[line[i - 1]] = links.get(line[i - 1], 0) | 1 << way
		links[line[i]] = links.get(line[i], 0) | 1 << (way ^ 2)
		_graph.set_point_weight_scale(_number(line[i], way), LAID)
		_close(line[i] + _across(way), way)
		_close(line[i] - _across(way), way)
	for vertex: Vector2i in line:
		if bends(links[vertex]):
			for way: int in WAYS.size():
				if links[vertex] >> way & 1:
					_close(vertex + WAYS[way], way + 1)


func _close(vertex: Vector2i, way: int) -> void:
	if _graph.has_point(_number(vertex, way)):
		_graph.set_point_disabled(_number(vertex, way))


## Uma via que segue de um lugar em linha reta e acaba quebrada, umas casas adiante.
func _leave_broken(from: Vector3i) -> void:
	var step := WAYS[from.z]
	var line: Array[Vector2i] = [Vector2i(from.x, from.y)]
	while line.size() <= STRAY and _passes(line[-1], from.z) and not links.has(line[-1] + step):
		line.append(line[-1] + step)
	if line.size() > RUN:
		_lay(line)
		breaks[line[-1]] = true


## Tira da rede o que passa pela escadaria, em que o caminho não aparece, e o resto de uma casa
## só que fica entre ela e uma passagem.
func _write_down() -> void:
	for vertex: Vector2i in links:
		for way: int in WAYS.size():
			if links[vertex] >> way & 1 and _floor[_beside(vertex, way)[0]] == STAIRS:
				links[vertex] ^= 1 << way
	for vertex: Vector2i in links:
		var way := PLAIN_ARMS.find(links[vertex])
		if way < 0 or way >= WAYS.size() or docks.has(vertex) or docks.has(vertex + WAYS[way]):
			continue
		if links[vertex + WAYS[way]] == 1 << (way ^ 2):
			links[vertex + WAYS[way]] = 0
			links[vertex] = 0
	_mark_cells()


## Tira os vértices que ficaram sem caminho e marca as casas dos outros.
func _mark_cells() -> void:
	cells.clear()
	for vertex: Vector2i in links.keys():
		if links[vertex] == 0:
			links.erase(vertex)
			continue
		for way: int in WAYS.size():
			if links[vertex] >> way & 1:
				for cell: Vector2i in _beside(vertex, way):
					cells[cell] = true
