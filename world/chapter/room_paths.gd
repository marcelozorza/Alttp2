class_name RoomPaths
extends RefCounted
## Os caminhos dentro da sala atual, para os inimigos comuns darem a volta no que há entre
## eles e o Giorgino (2026-12-24). Nas salas de tamanho livre, quem andava em linha reta
## empurrava a parede ou entrava sozinho no buraco.
##
## Cada jeito de andar tem a sua grade de casas, feita na primeira vez que alguém a pede na
## sala. As casas em que há alguma coisa (porta, degrau, baú, bloco) podem abrir ou fechar
## no meio da luta, e são conferidas de novo de tempos em tempos.

## Quem anda, quem anda e não cabe num corredor de uma casa de largura, e quem voa.
enum Gait { WALK, WIDE, FLY }

## Ticks entre uma conferência e outra das casas que mudam.
const RECHECK_TICKS := 20
## Quanto do meio de uma casa tem de estar livre.
const PROBE_SIDE := 20.0
## Chão que nunca muda, além do liso.
const BARE := MapLegend.ICE + MapLegend.STAIRWAY
const SIDES: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT]
const ROWS: Array[Vector2i] = [Vector2i.UP, Vector2i.ZERO, Vector2i.DOWN]
## Quanto quem é largo se afasta da parede ao lado, em pixels: o corpo dele passa 2 da casa.
const WIDE_BERTH := 3.0

var _chapter: Chapter
var _room := Rect2i()
var _grids: Dictionary[Gait, AStarGrid2D] = {}
## Casas com alguma coisa que sai do caminho ou entra nele, e se estão fechadas agora.
var _shifting: Dictionary[Vector2i, bool] = {}
var _next_check := 0
## Última casa aberta em que o Giorgino esteve, para quem o persegue enquanto ele pula.
var _seen_at: Dictionary[Gait, Vector2i] = {}
var _probe := RectangleShape2D.new()


func _init(chapter: Chapter) -> void:
	_chapter = chapter
	_probe.size = Vector2.ONE * PROBE_SIDE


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
	if Clock.tick >= _next_check:
		_check_shifting()
	if not _grids.has(gait):
		_grids[gait] = _build(gait)
	return _grids[gait]


func _change_room() -> void:
	_room = _chapter.rooms.current
	_grids.clear()
	_shifting.clear()
	_seen_at.clear()
	_next_check = 0
	var map := _chapter.map
	for cell: Vector2i in ChapterMap.cells_in(_room):
		var bare := map.is_clear(cell) or BARE.contains(map.tile(cell))
		if map.is_firm(cell) and not bare:
			_shifting[cell] = false
	for actor: Node in _chapter.rooms.actors.get(_room, []):
		if actor is HeavyBlock:
			for cell: Vector2i in (actor as HeavyBlock).rail:
				_shifting[cell] = false


func _build(gait: Gait) -> AStarGrid2D:
	var grid := AStarGrid2D.new()
	grid.region = _room
	grid.cell_size = Vector2.ONE * ChapterMap.TILE
	grid.offset = grid.cell_size / 2.0
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.update()
	for cell: Vector2i in ChapterMap.cells_in(_room):
		if _is_shut(cell, gait):
			grid.set_point_solid(cell)
	return grid


## Se um jeito de andar não passa numa casa.
func _is_shut(cell: Vector2i, gait: Gait) -> bool:
	var pit := _chapter.map.is_pit(cell)
	if _shifting.get(cell, false) or not (pit or _chapter.map.is_firm(cell)):
		return true
	match gait:
		Gait.FLY:
			return false
		Gait.WIDE:
			return pit or SIDES.all(func(side: Vector2i) -> bool: return _is_solid(cell + side))
	return pit


## Se a casa barra o corpo de quem está na do lado: o buraco não barra.
func _is_solid(cell: Vector2i) -> bool:
	return _shifting.get(cell, false) or not _chapter.map.is_inside(cell)


func _check_shifting() -> void:
	_next_check = Clock.tick + RECHECK_TICKS
	for actor: Node in _chapter.rooms.actors.get(_room, []):
		var enemy := actor as Enemy
		if enemy and enemy.walk_speed == 0.0:
			_shifting.get_or_add(ChapterMap.cell_of(enemy.home()), false)
	for cell: Vector2i in _shifting:
		var shut := _holds_something(cell)
		if shut == _shifting[cell]:
			continue
		_shifting[cell] = shut
		for gait: Gait in _grids:
			for near: Vector2i in [cell + Vector2i.LEFT, cell, cell + Vector2i.RIGHT]:
				if _room.has_point(near):
					_grids[gait].set_point_solid(near, _is_shut(near, gait))


## Se há algo parado no meio da casa, até um inimigo que não sai do lugar. A caixa leve não
## conta, porque sai com um empurrão.
func _holds_something(cell: Vector2i) -> bool:
	var probe := Probe.new(_probe, ChapterMap.center_of(cell))
	probe.collision_mask = Layers.SCENERY | Layers.ANCHORED
	return probe.touched(_chapter, 8).any(
		func(body: Object) -> bool:
			return body is StaticBody2D or body is HeavyBlock or body is Enemy
	)
