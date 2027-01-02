extends PlayTest
## O mundo de fora, rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/world_test.tscn
##
## Toda moita se atravessa sem perder velocidade, balança e faz barulho de folha com quem anda
## dentro dela, e cala com quem para ou pula. O trigo também. De cada prédio só a base barra, e
## ele passa por trás, encoberto. No rio e no lago ele cai de qualquer margem, anda dentro com a
## mesma velocidade, sai por onde entrou, sem perder vida, e fica molhado por alguns segundos.
## Nada disso abre caminho para fora do mapa. E a câmera começa a andar às casas certas da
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
## Dos lados da casa e a oeste do moinho é chão (a leste dele, a casa rente à mata barra desde
## 2027-01-01, em WorldLayout.SHUT), e a parede do desenho passa das duas casas da porta:
## quem anda contra ela, de cada lado, para rente à parede, sem entrar nela.
const SIDES: Array[Array] = [
	["h", Vector2i(8, 22), &"move_right"],
	["h", Vector2i(13, 22), &"move_left"],
	["5", Vector2i(32, 22), &"move_right"],
]
## Meia largura dos pés do Giorgino.
const FEET := 12.0
## A fileira do campo de trigo atrás do moinho, com os quadros para a cruzar.
const FIELD_WEST := Vector2i(32, 19)
const FIELD_EAST := Vector2i(36, 19)
const FIELD_CROSSING := 38

## As margens: a casa de terra de onde ele entra na água, para que lado e o de volta.
const BANKS: Array[Array] = [
	["lago, pelo norte", Vector2i(9, 7), &"move_down", &"move_up"],
	["lago, pelo oeste", Vector2i(5, 9), &"move_right", &"move_left"],
	["lago, pelo leste", Vector2i(12, 8), &"move_left", &"move_right"],
	["rio, pelo norte", Vector2i(15, 15), &"move_down", &"move_up"],
	["rio, pelo sul", Vector2i(15, 19), &"move_up", &"move_down"],
	["rio a leste da ponte, pelo norte", Vector2i(25, 14), &"move_down", &"move_up"],
	["rio a leste da ponte, pelo sul", Vector2i(24, 18), &"move_up", &"move_down"],
]
## Os dois lados de cada mureta da ponte, com o botão que leva contra ela.
const RAILS: Array[Array] = [
	[Vector2i(18, 17), &"move_right"],
	[Vector2i(19, 17), &"move_left"],
	[Vector2i(20, 17), &"move_right"],
	[Vector2i(21, 17), &"move_left"],
]
const WATER := "~"
const RIVER := Vector2i(6, 18)
## Quadros da margem ao meio da água, com a queda, e até ele parar de balançar nela.
const DIP := 36
const SETTLE := 40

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
	await _check_water()
	await _check_edges()
	await _check_camera()
	await _check_signs()
	await _check_names()
	await _check_leash()
	await _check_return()
	await _check_shut_save()
	await _check_held_way()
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
	for entry: Array in SIDES:
		var sill := map.find(entry[0])
		var door: WorldDoor = doors[doors.find_custom(
			func(one: WorldDoor) -> bool:
				return ChapterMap.cell_of(one.position - Vector2.ONE) == sill
		)]
		await _go(entry[1])
		await _hold(entry[2], STROLL * 4)
		var base: Vector2 = door.call("_base")
		var gap := absf(_player.global_position.x - door.position.x) - FEET
		var wall := -base.x if _player.global_position.x < door.position.x else base.y
		_expect(
			"prédio %s, %s: para rente à parede (%.0f de %.0f)" % [entry[0], entry[2], gap, wall],
			gap >= wall - 1.0 and gap <= wall + 2.0
		)


# --- Água -----------------------------------------------------------------


func _check_water() -> void:
	await _go(NORTH)
	var free := await _stroll()
	var wading := _player.wading
	for bank: Array in BANKS:
		var start: Vector2i = bank[1]
		await _go(start)
		var health := _player.health
		await _hold(bank[2], DIP)
		await _frames(SETTLE)
		_expect("%s: ele cai na água, até a barriga" % bank[0], _is_afloat())
		Input.action_press(bank[3])
		for _i: int in WALK_LIMIT:
			await _frames(1)
			if not wading.is_in and not _player.is_floating():
				break
		_release_all()
		var back := (_here() - start).length() <= 1.0 and not wading.is_over_water()
		_expect(
			"%s: sai por onde entrou, sem perder vida" % bank[0], back and _player.health == health
		)
	await _frames(Wading.WET_TICKS / 2)
	_expect("quem sai fica molhado", wading.soak().z > 0.0)
	await _frames(Wading.WET_TICKS / 2)
	_expect("e seca", wading.soak() == Vector4.ZERO)

	await _go(RIVER)
	await _frames(SETTLE)
	var waded := await _stroll()
	_expect("na água ele anda %.0f, e na estrada, %.0f" % [waded, free], _is_step(waded, free))
	await _tap([JUMP], ENTER)
	_expect("da água se pula com a mola", not wading.is_in and _player.is_airborne())
	await _frames(SETTLE * 2)
	_expect("e se cai nela de novo", _is_afloat())
	for rail: Array in RAILS:
		var cell: Vector2i = rail[0]
		await _go(cell)
		await _hold(rail[1], DIP)
		_expect("a mureta da ponte barra na coluna %d" % cell.x, _here() == cell)
	var bomb := Bomb.new()
	_scene().add_child(bomb)
	bomb.global_position = _center(RIVER)
	await _frames(2)
	_expect("a bomba afunda", not is_instance_valid(bomb))


## Dentro da água, sem balançar mais.
func _is_afloat() -> bool:
	return _player.wading.is_in and is_equal_approx(roundf(_player.wading.sunk), Wading.DEPTH)


## Quem salvou dentro da água continua dentro dela.
func _check_return() -> void:
	Progress.return_spot = _center(RIVER)
	Flow.go_to_overworld(get_tree())
	await _frames(ENTER)
	_player = Player.find(get_tree())
	_expect("a partida salva na água continua nela", _here() == RIVER and _is_afloat())


## Quem salvou numa casa que passou a barrar volta na casa livre mais perto, e anda.
func _check_shut_save() -> void:
	var shut := WorldLayout.SHUT[0]
	Progress.return_spot = _center(shut)
	Flow.go_to_overworld(get_tree())
	await _frames(ENTER)
	_player = Player.find(get_tree())
	var here := _here()
	var near := absi(here.x - shut.x) + absi(here.y - shut.y) == 1
	_expect(
		"salvo em %s, volta ao lado, em %s" % [shut, here], near and not here in WorldLayout.SHUT
	)
	var walked := 0.0
	for way: StringName in MOVES:
		var start := _player.global_position
		await _hold(way, STROLL)
		walked = maxf(walked, _player.global_position.distance_to(start))
	_expect("e anda dali (%.0f px)" % walked, walked > FEET)


## Quem volta de um desafio com uma direção apertada fica parado até soltá-la: na VI Torre, a
## meia casa do barranco, ele não cai.
func _check_held_way() -> void:
	for chapter: int in [6, Progress.HOME]:
		Progress.return_entrance = chapter
		Input.action_press(&"move_down")
		Flow.go_to_overworld(get_tree())
		await _frames(ENTER)
		_player = Player.find(get_tree())
		var arrived := _player.global_position
		await _frames(SETTLE)
		var what := "de volta de %d com o botão para baixo" % chapter
		_expect("%s, ele espera" % what, _player.global_position == arrived)
		_release_all()
		await _frames(1)
		await _hold(&"move_left", STROLL)
		_expect("%s, solto, ele anda" % what, _player.global_position.x < arrived.x - FEET)


# --- Bordas ---------------------------------------------------------------


## Quem anda para todo lado, a partir do início, só chega à borda do mapa pelo rio, que barra
## antes dela.
func _check_edges() -> void:
	var map: ChapterMap = _scene().get("map")
	var seen: Dictionary[Vector2i, bool] = {map.find("@"): true}
	var queue: Array[Vector2i] = [map.find("@")]
	var whole := Rect2i(Vector2i.ZERO, Vector2i(map.width, map.height))
	while queue:
		var cell: Vector2i = queue.pop_back()
		for way: Vector2i in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
			var next := cell + way
			if whole.has_point(next) and not seen.has(next) and not _bars(next):
				seen[next] = true
				queue.append(next)
	var inside := whole.grow(-1)
	var rim := seen.keys().filter(func(cell: Vector2i) -> bool: return not inside.has_point(cell))
	_expect(
		"%d casas ao alcance, e na borda só as do rio %s" % [seen.size(), rim],
		rim.all(func(cell: Vector2i) -> bool: return map.tile(cell) == WATER)
	)
	for cell: Vector2i in rim:
		await _go(cell)
		await _hold(&"move_left", DIP)
		_expect("na linha %d ele não sai do mapa" % cell.y, _player.area().position.x >= 0.0)
	_check_shut(seen)


## As casas da beira da mata em que as copas o cobriam barram, e nada ficou fechado por elas:
## as portas, a casa e a água seguem ao alcance.
func _check_shut(seen: Dictionary[Vector2i, bool]) -> void:
	var map: ChapterMap = _scene().get("map")
	var open := WorldLayout.SHUT.filter(func(cell: Vector2i) -> bool: return not _bars(cell))
	_expect("as casas escondidas barram (livres: %s)" % [open], open.is_empty())
	var doors: Array[WorldDoor] = [_scene().get("_home")]
	doors.append_array(_scene().get("_entrances"))
	var shut_out := doors.filter(
		func(door: WorldDoor) -> bool: return not seen.has(ChapterMap.cell_of(door.exit_position()))
	)
	_expect("%d portas ao alcance" % (doors.size() - shut_out.size()), shut_out.is_empty())
	# A mureta da ponte passa do meio da casa de água rente a ela, que a física dá por parede.
	var water := map.find_all(WATER).filter(
		func(cell: Vector2i) -> bool: return map.tile(cell + Vector2i.RIGHT) != ","
	)
	var dry := water.filter(func(cell: Vector2i) -> bool: return not seen.has(cell))
	_expect("a água toda ao alcance (fora: %s)" % [dry], dry.is_empty())


# --- Placas de madeira ----------------------------------------------------


## Encostado em cada placa de madeira, a caixa dela aparece, com ou sem as dicas.
func _check_signs() -> void:
	for entry: Array in OverworldData.SIGNS:
		var cell := Vector2i(entry[0] as Vector2)
		var below := not _bars(cell + Vector2i.DOWN)
		await _go(cell + (Vector2i.DOWN if below else Vector2i.UP))
		await _hold(&"move_up" if below else &"move_down", STROLL)
		var plates := _scene().find_children("*", "MessagePlate", true, false)
		var read := plates.any(
			func(plate: MessagePlate) -> bool:
				return plate.bare and plate.text == entry[1] and plate.get("_shown") > 0
		)
		_expect("a placa de madeira %s diz para onde a seta aponta" % cell, read)


## Entre duas entradas vizinhas, o nome no alto é o da mais próxima. A entrada vai sem o tipo dela:
## com DungeonEntrance escrito aqui, o Godot não solta os scripts ao fechar e acusa erro.
func _check_names() -> void:
	var near_tower: Node2D
	for entrance: Node2D in _scene().get("_entrances"):
		if entrance.get("chapter") == 6:
			near_tower = entrance
	await _place(near_tower.global_position + Vector2(-48.0, -58.0))
	var told: String = near_tower.call("name_near", _player)
	_expect("ao lado da torre, o nome é o dela (%s)" % told, told == ChapterData.name_of(6))


## Lançada por trás da casa dele, a guia se ordena antes dela, que a tapa.
func _check_leash() -> void:
	var home: HomeEntrance = _scene().get("_home")
	await _place(home.global_position + Vector2(-100.0, -60.0), Vector2.RIGHT)
	var leash := Leash.launch(_player)
	await _frames(8)
	var ordered := leash.z_index == 0 and not leash.top_level
	var behind := leash.global_position.y < home.global_position.y
	_expect("a guia passa por trás dos prédios", ordered and behind)
	while is_instance_valid(leash):
		await _frames(1)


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
