class_name WallShape
extends RefCounted
## A forma das paredes de uma dungeon, para quem as desenha: quais estão de pé, a largura
## da face de cada lado, onde a do sul aparece e a quantas casas do chão cada uma fica.
## Cada resposta é calculada uma vez.

## A largura de uma porta, em casas.
const DOORWAY := 2
## Um bloco solto com tantas casas de fundo é baixo. Não há nele lugar para a face dos quatro
## lados: do topo sobraria um quadradinho escuro, como o de um alçapão.
const LOW_BLOCK := 2
## Ao lado de uma parede fina, a do sul mostra a face inteira a partir de tantas casas.
const BACK_RUN := 3

var _map: ChapterMap
var _rooms: ChapterRooms
## As casas que são parede, com as rachadas de pé, as que são sala (chão, buraco ou passagem) e,
## destas, as de chão, com o que fica em volta e embaixo de uma escada entre andares. A pintura
## pergunta por elas milhares de vezes por sala.
var _walls := {}
var _opens := {}
var _floors := {}
## O que já se sabe de cada casa: a distância do chão, o bloco solto de que ela faz parte, se
## mostra a face de dentro da parede do sul e a largura da face, com o chão a oeste e a
## leste.
var _depths := {}
var _blocks := {}
var _backs := {}
var _widths := {-1: {}, 1: {}}


func _init(map: ChapterMap, rooms: ChapterRooms) -> void:
	_map = map
	_rooms = rooms
	for cell: Vector2i in map.cells:
		_sort(cell, map.is_wall(cell))


## A sala de uma casa.
func room_of(cell: Vector2i) -> Rect2i:
	return _rooms.of_cell(cell)


## Uma parede rachada se ergue (shut) ou cai, e as casas dela viram parede ou passagem.
func seal(place: Rect2i, shut: bool) -> void:
	for cell: Vector2i in ChapterMap.cells_in(place):
		_sort(cell, shut)
	for known: Dictionary in [_depths, _blocks, _backs]:
		known.clear()


## Põe uma casa no grupo dela: o das paredes ou, se não é o lado de fora, o das salas.
func _sort(cell: Vector2i, walled: bool) -> void:
	for group: Dictionary in [_walls, _opens, _floors]:
		group.erase(cell)
	if walled:
		_walls[cell] = true
	elif _map.is_inside(cell):
		_opens[cell] = true
		if _map.is_firm(cell) or MapLegend.STAIRWELLS.contains(_map.tile(cell)):
			_floors[cell] = true


## Verdadeiro na parede, com as rachadas que estão de pé.
func is_wall(cell: Vector2i) -> bool:
	return _walls.has(cell)


## Verdadeiro onde há sala: chão, buraco ou passagem.
func is_open(cell: Vector2i) -> bool:
	return _opens.has(cell)


## Verdadeiro no chão livre de parede.
func is_floor(cell: Vector2i) -> bool:
	return _floors.has(cell)


## Verdadeiro onde um piso nesse nível acaba: na parede, no buraco ou ao pé de um chão mais alto.
func ends_floor(cell: Vector2i, level: int) -> bool:
	var at := ledge_of(cell)
	return not is_floor(at) or _map.height_level(at) > level


## Verdadeiro na casa de piso com moldura em algum lado, que cortaria uma mancha ao meio.
func is_framed(cell: Vector2i) -> bool:
	var around := ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i(3, 3)))
	return around.any(ends_floor.bind(_map.height_level(cell)))


## A largura da parede de um lado, a mesma no trecho inteiro. Ela é estreita onde há chão
## também do outro lado, na ponta de uma parede e na ombreira de uma porta. Vale a
## passagem aberta, mesmo com a parede rachada de pé, para nada mudar de largura quando
## ela cai.
func width_of(cell: Vector2i, side: int) -> float:
	var ahead := Vector2i(side, 0)
	var known: Dictionary = _widths[side]
	if not known.has(cell):
		var run: Array[Vector2i] = [cell]
		for step: Vector2i in [Vector2i.UP, Vector2i.DOWN]:
			var at := cell + step
			while _map.is_wall(at) and _map.is_inside(at + ahead):
				run.append(at)
				at += step
		var is_thin := run.any(func(at: Vector2i) -> bool: return _map.is_inside(at - ahead))
		var sees_room := run.any(func(at: Vector2i) -> bool: return _sees_far(at, ahead))
		var is_wide := run.size() > 1 and sees_room and not is_thin
		for at: Vector2i in run:
			known[at] = TileAtlas.WIDE if is_wide else TileAtlas.NARROW
	return known[cell]


## Verdadeiro se, daquele lado, há mais do que a largura de uma porta até a outra parede.
func _sees_far(cell: Vector2i, ahead: Vector2i) -> bool:
	for reach: int in range(1, DOORWAY + 2):
		if not _map.is_inside(cell + ahead * reach):
			return false
	return true


## Verdadeiro na parede do sul que mostra a face de dentro inteira. A fina, com chão também do
## outro lado, só tem lugar para a face baixa. Entre duas finas, um trecho curto fica baixo
## como elas: a quina da parede iria e voltaria em zigue-zague.
func shows_back(cell: Vector2i) -> bool:
	if is_open(cell + Vector2i.DOWN):
		return false
	if not _backs.has(cell):
		var run: Array[Vector2i] = [cell]
		var meets_thin := false
		for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
			var at := cell + step
			while is_wall(at) and is_open(at + Vector2i.UP) and not is_open(at + Vector2i.DOWN):
				run.append(at)
				at += step
			meets_thin = meets_thin or (is_wall(at) and is_open(at + Vector2i.DOWN))
		for at: Vector2i in run:
			_backs[at] = not meets_thin or run.size() >= BACK_RUN
	return _backs[cell]


## Quanto da casa de uma parede, de um lado dela, fica com o canto da sala que há mais abaixo,
## em pixels do mundo.
func nook_below(cell: Vector2i, side: int) -> float:
	var beside := cell + Vector2i(side, 0)
	if is_open(beside) or is_open(cell + Vector2i.DOWN) or not is_open(beside + Vector2i.DOWN):
		return 0.0
	return width_of(cell + Vector2i.DOWN, side)


## Verdadeiro se a face inteira da parede do sul chega a esse lado da casa. Em cima do canto de
## outra sala ela é baixa.
func shows_back_beside(cell: Vector2i, side: int) -> bool:
	return shows_back(cell) and not nook_below(cell, side)


## A quantas casas do chão fica uma parede, até 3. Um bloco solto no meio da sala e a
## parede entre dois lados dela são só beirada: com o miolo no breu, pareciam um
## buraco.
func depth_of(cell: Vector2i) -> int:
	if not _depths.has(cell):
		var is_rim := _touches_floor(cell, 1) or _block_of(cell).has_area() or _is_between(cell)
		_depths[cell] = 1 if is_rim else 2 if _touches_floor(cell, 2) else 3
	return _depths[cell]


## Verdadeiro na parede com chão da mesma sala dos dois lados, ou em cima e embaixo. A da
## beirada da sala segue a casa ao lado dela, mais para dentro.
func _is_between(cell: Vector2i) -> bool:
	var room := _rooms.of_cell(cell)
	var inner := cell.clamp(room.position + Vector2i.ONE, room.end - Vector2i.ONE * 2)
	for side: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
		if _sees_floor(inner, side, room) and _sees_floor(inner, -side, room):
			return true
	return false


## Diz se, andando para um lado, a parede acaba em chão antes de a sala acabar.
func _sees_floor(cell: Vector2i, side: Vector2i, room: Rect2i) -> bool:
	while room.has_point(cell):
		if is_open(cell):
			return true
		cell += side
	return false


## Verdadeiro no bloco solto, sem recortes, de LOW_BLOCK casas de fundo. Ele mostra uma laje
## por cima e a face na frente (RoomPainter).
func is_low(cell: Vector2i) -> bool:
	var block := _block_of(cell)
	return block.size.y == LOW_BLOCK and ChapterMap.cells_in(block).all(is_wall)


## Verdadeiro no bloco solto, com sala em toda a volta. À vista pelos quatro lados, ele pede
## outra luz que a das paredes em volta da sala (RoomPainter).
func is_loose(cell: Vector2i) -> bool:
	return is_wall(cell) and _block_of(cell).has_area()


## O bloco solto e quadrado de LOW_BLOCK casas de lado de que a parede faz parte, ou nada. Ele
## não encosta em outra parede nem na borda da sala, e nele cabe um pedestal (Pedestal).
func pedestal_at(cell: Vector2i) -> Rect2i:
	if not is_wall(cell):
		return Rect2i()
	var block := _block_of(cell)
	var fits := block.size == Vector2i.ONE * LOW_BLOCK and is_low(cell) and not _walls_in(block)
	return block if fits else Rect2i()


## Verdadeiro no bloco entre dois bloqueios, como o gelo grosso do lago da geleira: ele é um
## trecho da barreira, e o pedestal sem grade ali parecia um degrau que a mola sobe.
func _walls_in(block: Rect2i) -> bool:
	for y: int in range(block.position.y, block.end.y):
		var west := Vector2i(block.position.x - 1, y)
		var east := Vector2i(block.end.x, y)
		if _map.block_at(west) != -1 and _map.block_at(east) != -1:
			return true
	return false


## Verdadeiro na casa de parede sozinha, entre dois degraus ou duas grades. Sem espaço para a
## face dos lados, ela só mostra a da frente.
func is_stub(cell: Vector2i) -> bool:
	return _block_of(cell).size == Vector2i.ONE


## A casa de degrau alto que uma casa de parede sozinha entre dois deles continua: a do oeste. Em
## qualquer outra, é a própria casa.
func ledge_of(cell: Vector2i) -> Vector2i:
	var west := cell + Vector2i.LEFT
	if not (_map.is_ledge(west) and _map.is_ledge(cell + Vector2i.RIGHT)):
		return cell
	return west if is_wall(cell) and is_stub(cell) else cell


## As casas em volta do bloco solto de que a parede faz parte, ou nada, na que encosta na
## borda da sala.
func _block_of(cell: Vector2i) -> Rect2i:
	if not _blocks.has(cell):
		var room := _rooms.of_cell(cell)
		var wall := ChapterMap.spread(
			cell, func(at: Vector2i) -> bool: return room.has_point(at) and not is_open(at)
		)
		var block := Rect2i()
		if wall.all(room.grow(-1).has_point):
			block = Rect2i(cell, Vector2i.ONE)
			for part: Vector2i in wall:
				block = block.merge(Rect2i(part, Vector2i.ONE))
		for part: Vector2i in wall:
			_blocks[part] = block
	return _blocks[cell]


func _touches_floor(cell: Vector2i, reach: int) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if is_open(cell + Vector2i(x, y)):
				return true
	return false
