extends PlayTest
## O mundo de fora, rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/world_test.tscn
##
## Toda moita se atravessa sem perder velocidade, balança e faz barulho de folha com quem anda
## dentro dela, e cala com quem para ou pula. O trigo também. De cada prédio só a base barra, e
## ele passa por trás, encoberto. Nada disso abre caminho para fora do mapa. E a câmera começa
## a andar às casas certas da borda, nos quatro lados, com uma folga no meio em que ela fica
## parada.

const JUMP := &"item_x"
## Quadros até o mundo entrar, e da caminhada que cruza meia moita.
const ENTER := 14
const STROLL := 10
## Quadros parado dentro da moita, até ela sossegar.
const CALM := 40
## A estrada do planalto, de um lado ao outro, e a que desce dele ao sul.
const WEST := Vector2i(12, 7)
const EAST := Vector2i(28, 7)
const NORTH := Vector2i(20, 7)
const SOUTH := Vector2i(20, 21)
const WALK_LIMIT := 400
## Cada prédio, pela porta dele no mapa, e as casas de onde o Giorgino sai e aonde chega ao
## cruzar por trás. O da mina não tem trás: fica encravado no barranco.
const BACKS: Array[Array] = [
	["1", Vector2i(3, 3), Vector2i(8, 3)],
	["3", Vector2i(12, 3), Vector2i(17, 3)],
	["8", Vector2i(21, 3), Vector2i(28, 3)],
	["2", Vector2i(31, 3), Vector2i(36, 3)],
	["6", Vector2i(34, 8), Vector2i(37, 8)],
	["4", Vector2i(33, 15), Vector2i(36, 15)],
	["5", Vector2i(32, 21), Vector2i(36, 21)],
	["h", Vector2i(9, 21), Vector2i(12, 21)],
]
## A fileira do campo de trigo atrás do moinho, com os quadros para a cruzar.
const FIELD_WEST := Vector2i(32, 19)
const FIELD_EAST := Vector2i(36, 19)
const FIELD_CROSSING := 38

var _camera: Camera2D


func _run() -> void:
	get_tree().current_scene = null
	Progress.start_new()
	Flow.go_to_overworld(get_tree())
	await _frames(ENTER)
	_player = Player.find(get_tree())
	_camera = get_viewport().get_camera_2d()
	Loadout.assign(JUMP, Item.Id.SPRING)
	_player.restore(Item.bits([Item.Id.SPRING] as Array[int]), _player.max_health_cap)
	await _check_bushes()
	await _check_wheat()
	await _check_buildings()
	_check_edges()
	await _check_camera()
	await _finish_checks("MUNDO")


# --- Moitas ---------------------------------------------------------------


func _check_bushes() -> void:
	await _go(NORTH)
	var free := await _stroll()
	var bushes := get_tree().get_nodes_in_group(Bush.GROUP)
	_expect("há %d moitas" % bushes.size(), bushes.size() > 12)
	for bush: Bush in bushes:
		var cell := ChapterMap.cell_of(bush.global_position - Vector2(0.0, Bush.DEPTH + 1.0))
		await _go(cell + Vector2i.UP)
		var before := bush.rustle.count
		var walked := await _stroll()
		var where := "moita %s" % cell
		_expect("%s: ele entra nela" % where, _here() == cell)
		_expect("%s: sem perder velocidade" % where, absf(walked - free) < 0.01)
		_expect("%s: ela farfalha" % where, bush.rustle.count > before)
	await _check_quiet(bushes[0])


## Anda para baixo e devolve quantos pixels andou.
func _stroll() -> float:
	var start := _player.global_position
	Input.action_press(&"move_down")
	await _frames(STROLL)
	var walked := _player.global_position.distance_to(start)
	_release_all()
	await _frames(1)
	return walked


func _check_quiet(bush: Bush) -> void:
	await _place(bush.global_position - Vector2(0.0, Bush.DEPTH), Vector2.ZERO, CALM)
	var before := bush.rustle.count
	await _frames(CALM)
	_expect("parado dentro dela, silêncio", bush.rustle.count == before)
	_expect("e a moita sossega", is_zero_approx(bush.skew))
	await _tap([JUMP])
	Input.action_press(&"move_up")
	await _frames(4)
	_expect("e quem pula não a mexe", _player.is_airborne() and bush.rustle.count == before)
	_release_all()


# --- Trigo ----------------------------------------------------------------


func _check_wheat() -> void:
	# Vem de um pulo, e no ar anda menos.
	await _go(NORTH, Vector2.ZERO, CALM)
	var free := await _stroll()
	var field := get_tree().root.find_children("*", "Wheat", true, false)[0] as Wheat
	var cells: Dictionary = field.get("_cells")
	_expect("há %d casas de trigo" % cells.size(), cells.size() == 16)
	for cell: Vector2i in cells:
		var where := "trigo %s" % cell
		await _go(cell + Vector2i.UP)
		var before := field.rustle.count
		var walked := await _stroll()
		_expect("%s: ele anda nela" % where, _here() == cell)
		_expect("%s: sem perder velocidade" % where, absf(walked - free) < 0.01)
		_expect("%s: ela farfalha" % where, field.rustle.count > before)
	await _go(FIELD_WEST)
	var row := _player.global_position.y
	await _tap([&"move_right"], FIELD_CROSSING)
	_expect("cruza o campo por trás do moinho", _here() == FIELD_EAST)
	_expect("sem sair da fileira", is_equal_approx(_player.global_position.y, row))
	await _frames(CALM)
	var last := field.rustle.count
	await _frames(CALM)
	_expect("parado no trigo, silêncio", field.rustle.count == last)


# --- Prédios --------------------------------------------------------------


func _check_buildings() -> void:
	var doors := get_tree().root.find_children("*", "WorldDoor", true, false)
	_expect("há %d prédios, e a mina" % BACKS.size(), doors.size() == BACKS.size() + 1)
	var map: ChapterMap = _scene().get("map")
	for entry: Array in BACKS:
		var what := "prédio %s" % entry[0]
		var sill := map.find(entry[0])
		var from: Vector2i = entry[1]
		var to: Vector2i = entry[2]
		await _go(from)
		await _walk_to(to)
		_expect("%s: ele passa por trás, de um lado ao outro" % what, _near(to))
		await _go(Vector2i(sill.x, from.y))
		await _hold(&"move_down", STROLL * 2)
		_expect("%s: a base barra" % what, _here().y == sill.y - 1)
		var facade: WorldDoor = doors[doors.find_custom(
			func(door: WorldDoor) -> bool:
				return ChapterMap.cell_of(door.position - Vector2.ONE) == sill
		)]
		_expect(
			"%s: e a fachada o encobre" % what,
			facade.get_parent() == _player.get_parent() and facade.position.y > _player.position.y
		)


# --- Bordas ---------------------------------------------------------------


## Quem anda para todo lado, a partir do início, não chega à borda do mapa.
func _check_edges() -> void:
	var map: ChapterMap = _scene().get("map")
	var seen: Dictionary[Vector2i, bool] = {map.find("@"): true}
	var queue: Array[Vector2i] = [map.find("@")]
	while queue:
		var cell: Vector2i = queue.pop_back()
		for way: Vector2i in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
			var next := cell + way
			if not seen.has(next) and not _bars(next):
				seen[next] = true
				queue.append(next)
	var inside := Rect2i(Vector2i.ZERO, Vector2i(map.width, map.height)).grow(-1)
	_expect(
		"%d casas ao alcance, nenhuma na borda" % seen.size(), seen.keys().all(inside.has_point)
	)


## Verdadeiro na casa em que há parede, pela física.
func _bars(cell: Vector2i) -> bool:
	var query := PhysicsPointQueryParameters2D.new()
	query.position = ChapterMap.center_of(cell)
	query.collision_mask = _player.collision_mask
	return not _player.get_world_2d().direct_space_state.intersect_point(query).is_empty()


# --- Câmera ---------------------------------------------------------------


func _check_camera() -> void:
	var edge := CameraFollow.EDGE_TILES * TILE
	var spare := Stage.SCREEN - edge * 2.0 - Vector2(0.0, CameraFollow.HUD_HEIGHT)
	_expect("a câmera tem folga dos dois jeitos %s" % spare, spare.x >= TILE and spare.y >= TILE)
	await _go(WEST)
	await _walk_to(EAST)
	await _check_turn("para oeste", WEST, Vector2.LEFT, spare.x, edge.x)
	await _check_turn("para leste", EAST, Vector2.RIGHT, spare.x, edge.x)
	await _go(NORTH)
	await _walk_to(SOUTH)
	await _check_turn("para o norte", NORTH, Vector2.UP, spare.y, edge.y + CameraFollow.HUD_HEIGHT)
	await _check_turn("para o sul", SOUTH, Vector2.DOWN, spare.y, edge.y)


## Quem dá meia-volta anda a folga inteira com a tela parada, e daí em diante ela vai junto,
## com ele sempre à mesma distância da borda.
func _check_turn(what: String, goal: Vector2i, way: Vector2, spare: float, edge: float) -> void:
	var still := _camera.position
	var start := _player.global_position
	while _camera.position == still and not _near(goal):
		_head_to(_center(goal))
		await _frames(1)
	var walked := (_player.global_position - start).dot(way)
	_expect(
		"%s, a câmera espera %.0f de %.0f pixels" % [what, walked, spare], _is_step(walked, spare)
	)
	for _i: int in STROLL:
		_head_to(_center(goal))
		await _frames(1)
	var ahead := (
		Stage.SCREEN.dot(way.abs()) / 2.0 - (_player.global_position - _camera.position).dot(way)
	)
	_expect("%s, e segue a %.0f da borda" % [what, ahead], _is_step(ahead, edge))
	await _walk_to(goal)


## A menos de um passo do esperado.
func _is_step(got: float, wanted: float) -> bool:
	return absf(got - wanted) <= _player.walk_speed / Engine.physics_ticks_per_second * 2.0


func _walk_to(goal: Vector2i) -> void:
	for _i: int in WALK_LIMIT:
		if _near(goal):
			break
		_head_to(_center(goal))
		await _frames(1)
	_release_all()
	await _frames(1)
