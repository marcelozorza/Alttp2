class_name RoomPaths
extends RefCounted
## Os caminhos dentro da sala atual, para os inimigos comuns darem a volta no que há entre
## eles e o Giorgino (2026-12-24). Nas salas de tamanho livre, quem andava em linha reta
## empurrava a parede ou entrava sozinho no buraco.
##
## Cada jeito de andar tem a sua grade de casas, feita na primeira vez que alguém a pede na
## sala. As casas em que há alguma coisa (porta, degrau, baú, bloco) podem abrir ou fechar
## no meio da luta, e são conferidas de novo: todas na entrada da sala e, depois, algumas por
## tick que passou desde a última pergunta.

## Quem anda, quem anda e não cabe num corredor de uma casa de largura, e quem voa.
enum Gait { WALK, WIDE, FLY }

## Quantas das casas que mudam são conferidas por tick.
const CHECKS_PER_TICK := 4
## Quanto do meio de uma casa tem de estar livre.
const PROBE_SIDE := 20.0
## Chão que nunca muda, além do liso.
const BARE := MapLegend.ICE + MapLegend.STAIRWAY
const SIDES: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT]
const ROWS: Array[Vector2i] = [Vector2i.UP, Vector2i.ZERO, Vector2i.DOWN]
## Quanto quem é largo se afasta da parede ao lado, em pixels: o corpo dele passa 2 da casa.
const WIDE_BERTH := 3.0

var _chapter: Chapter
## Por sala: as casas de parede, as de buraco e aquelas em que há alguma coisa.
var _walls: Dictionary[Rect2i, Array] = {}
var _pits: Dictionary[Rect2i, Array] = {}
var _things: Dictionary[Rect2i, Array] = {}

## O que vale para a sala atual.
var _room := Rect2i()
var _grids: Dictionary[Gait, AStarGrid2D] = {}
## Casas com alguma coisa que sai do caminho ou entra nele, e se estão fechadas agora.
var _shifting: Dictionary[Vector2i, bool] = {}
var _turn := 0
var _checked_tick := -1
## Última casa aberta em que o Giorgino esteve, para quem o persegue enquanto ele pula.
var _seen_at: Dictionary[Gait, Vector2i] = {}
var _probe := RectangleShape2D.new()


func _init(chapter: Chapter) -> void:
	_chapter = chapter
	_probe.size = Vector2.ONE * PROBE_SIDE


## Separa por sala as casas do mapa que não são chão liso. É feito ao abrir a dungeon, para
## a entrada numa sala não custar nada.
func survey() -> void:
	var map := _chapter.map
	for cell: Vector2i in map.cells:
		var character := map.tile(cell)
		if ChapterMap.PLAIN.contains(character) or BARE.contains(character):
			continue
		var kind := _things
		if map.is_pit(cell):
			kind = _pits
		elif not map.is_firm(cell):
			kind = _walls
		elif map.is_clear(cell):
			continue
		kind.get_or_add(_chapter.rooms.of_cell(cell), []).append(cell)


## Os meios das casas do caminho até o Giorgino, da casa de from à dele. Vazio, não há
## caminho.
func to_player(from: Vector2, gait: Gait) -> PackedVector2Array:
	var grid := _grid(gait)
	var cell := ChapterMap.cell_of(_chapter.player().global_position)
	if _is_open(grid, cell):
		_seen_at[gait] = cell
	return _route(grid, from, _seen_at.get(gait, ChapterMap.NO_CELL))


## O mesmo, até um ponto qualquer da sala.
func to_point(from: Vector2, target: Vector2, gait: Gait) -> PackedVector2Array:
	return _route(_grid(gait), from, ChapterMap.cell_of(target))


## O meio da casa em que alguém está, já com a folga de quem é largo.
func spot(from: Vector2, gait: Gait) -> Vector2:
	var cell := ChapterMap.cell_of(from)
	var center := ChapterMap.center_of(cell)
	return center + Vector2(_berth(cell), 0.0) if gait == Gait.WIDE else center


func _route(grid: AStarGrid2D, from: Vector2, goal: Vector2i) -> PackedVector2Array:
	var start := ChapterMap.cell_of(from).clamp(_room.position, _room.end - Vector2i.ONE)
	if not _is_open(grid, goal):
		return PackedVector2Array()
	var way := grid.get_point_path(start, goal)
	if grid == _grids.get(Gait.WIDE):
		for index: int in way.size():
			way[index] = spot(way[index], Gait.WIDE)
	return way


## Para que lado quem é largo se afasta do que está encostado numa casa.
func _berth(cell: Vector2i) -> float:
	var berth := 0.0
	for side: Vector2i in SIDES:
		if ROWS.any(func(row: Vector2i) -> bool: return _is_solid(cell + side + row)):
			berth -= side.x * WIDE_BERTH
	return berth


func _is_open(grid: AStarGrid2D, cell: Vector2i) -> bool:
	return grid.is_in_boundsv(cell) and not grid.is_point_solid(cell)


func _grid(gait: Gait) -> AStarGrid2D:
	if _room != _chapter.rooms.current:
		_change_room()
	elif _checked_tick != Clock.tick:
		_mark_anchored()
		_check(CHECKS_PER_TICK * (Clock.tick - _checked_tick))
	_checked_tick = Clock.tick
	if not _grids.has(gait):
		_grids[gait] = _build(gait)
	return _grids[gait]


func _change_room() -> void:
	_room = _chapter.rooms.current
	_grids.clear()
	_shifting.clear()
	_seen_at.clear()
	for cell: Vector2i in _things.get(_room, []):
		_shifting[cell] = false
	for actor: Node in _chapter.rooms.actors.get(_room, []):
		if actor is HeavyBlock:
			for cell: Vector2i in (actor as HeavyBlock).rail:
				_shifting[cell] = false
	_mark_anchored()
	_check(_shifting.size())


## Quem não sai do lugar tapa a casa dele. Numa arena, um deles pode chegar com a leva.
func _mark_anchored() -> void:
	for actor: Node in _chapter.rooms.actors.get(_room, []):
		var enemy := actor as Enemy
		if enemy and enemy.walk_speed == 0.0:
			_shifting.get_or_add(ChapterMap.cell_of(enemy.home()), false)


func _build(gait: Gait) -> AStarGrid2D:
	var grid := AStarGrid2D.new()
	grid.region = _room
	grid.cell_size = Vector2.ONE * ChapterMap.TILE
	grid.offset = grid.cell_size / 2.0
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.update()
	for cell: Vector2i in _walls.get(_room, []):
		grid.set_point_solid(cell)
		var beside := cell + Vector2i.RIGHT
		if gait == Gait.WIDE and _room.has_point(beside) and _is_pinched(beside):
			grid.set_point_solid(beside)
	if gait != Gait.FLY:
		for cell: Vector2i in _pits.get(_room, []):
			grid.set_point_solid(cell)
	var map := _chapter.map
	for cell: Vector2i in _shifting.keys() + map.flooded.keys() + map.fallen.keys():
		_refresh(grid, gait, cell)
	return grid


## O chão de uma casa abriu ou se refez (HoleField.changed).
func recheck(cell: Vector2i) -> void:
	for gait: Gait in _grids:
		_refresh(_grids[gait], gait, cell)


## Confere algumas das casas que mudam, em rodízio, cada uma no máximo uma vez.
func _check(count: int) -> void:
	var cells := _shifting.keys()
	for _i: int in mini(count, cells.size()):
		_turn = (_turn + 1) % cells.size()
		var cell: Vector2i = cells[_turn]
		var shut := _holds_something(cell)
		if shut != _shifting[cell]:
			_shifting[cell] = shut
			for gait: Gait in _grids:
				_refresh(_grids[gait], gait, cell)


## Põe na grade uma casa que mudou e as do lado, que podem ter ficado estreitas.
func _refresh(grid: AStarGrid2D, gait: Gait, cell: Vector2i) -> void:
	for near: Vector2i in [cell + Vector2i.LEFT, cell, cell + Vector2i.RIGHT]:
		if _room.has_point(near):
			var pit := gait != Gait.FLY and _chapter.map.is_pit(near)
			var narrow := gait == Gait.WIDE and _is_pinched(near)
			grid.set_point_solid(near, pit or narrow or _is_solid(near))


func _is_pinched(cell: Vector2i) -> bool:
	return _is_solid(cell + Vector2i.LEFT) and _is_solid(cell + Vector2i.RIGHT)


## Se a casa barra o corpo de quem está na do lado: o buraco não barra, a não ser com gradil.
func _is_solid(cell: Vector2i) -> bool:
	if _shifting.get(cell, false) or _chapter.map.railed.has(cell):
		return true
	return not (_chapter.map.is_firm(cell) or _chapter.map.is_pit(cell))


## Se há algo parado no meio da casa, até um inimigo que não sai do lugar.
func _holds_something(cell: Vector2i) -> bool:
	var probe := Probe.new(_probe, ChapterMap.center_of(cell))
	probe.collision_mask = Layers.SCENERY | Layers.ANCHORED
	return probe.touched(_chapter, 8).any(
		func(body: Object) -> bool:
			return body is StaticBody2D or body is HeavyBlock or body is Enemy
	)
