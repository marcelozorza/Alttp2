extends PlayTest
## O mundo de fora, rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/world_test.tscn
##
## Toda moita se atravessa sem perder velocidade, balança e faz barulho de folha com quem anda
## dentro dela, e cala com quem para ou pula. E a câmera começa a andar às casas certas da
## borda, nos quatro lados, com uma folga no meio em que ela fica parada.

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
	await _check_camera()
	await _finish_checks("MUNDO")


# --- Moitas ---------------------------------------------------------------


func _check_bushes() -> void:
	await _go(NORTH)
	var free := await _stroll()
	var bushes := get_tree().get_nodes_in_group(Bush.GROUP)
	var cells := Scenery.bush_cells()
	_expect("há %d moitas" % bushes.size(), bushes.size() == cells.size() and cells.size() > 12)
	for bush: Bush in bushes:
		var cell := ChapterMap.cell_of(bush.global_position - Vector2(0.0, Bush.DEPTH + 1.0))
		await _go(cell + Vector2i.UP)
		var before := bush.rustles
		var walked := await _stroll()
		var where := "moita %s" % cell
		_expect("%s: ele entra nela" % where, _here() == cell)
		_expect("%s: sem perder velocidade" % where, is_equal_approx(walked, free))
		_expect("%s: ela farfalha" % where, bush.rustles > before)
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
	var before := bush.rustles
	await _frames(CALM)
	_expect("parado dentro dela, silêncio", bush.rustles == before)
	_expect("e a moita sossega", is_zero_approx(bush.skew))
	await _tap([JUMP])
	Input.action_press(&"move_up")
	await _frames(4)
	_expect("e quem pula não a mexe", _player.is_airborne() and bush.rustles == before)
	_release_all()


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
