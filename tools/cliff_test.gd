extends PlayTest
## O barranco do mundo, rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/cliff_test.tscn
##
## Em cada coluna do mapa, só pelos botões: andando contra a beira ele desce, sem item
## nenhum, também do lago para a frente da mina. De volta para cima, só com a mola forte, onde
## há onde pousar, chão ou água. E nenhum lugar do mundo fica sem caminho até o início, para
## quem desce não ficar preso.

const JUMP := &"item_x"
const WALKABLE := ".,@-~"
## Quadros até o mundo entrar, até descer e até um pulo inteiro acabar.
const ENTER := 14
const DROP := 60
const LEAP := 60
## Da porta da casa de campo até a estrada, pelo prado a leste do lago.
const MEADOW: Array[Vector2i] = [Vector2i(33, 17), Vector2i(30, 18), Vector2i(26, 18)]
const ROAD := Vector2i(22, 18)
const WALK_LIMIT := 400

var _map: ChapterMap
## As casas de moita e de trigo, em que se anda.
var _soft: Dictionary[Vector2i, bool] = {}


func _run() -> void:
	get_tree().current_scene = null
	Progress.start_new()
	Flow.go_to_overworld(get_tree())
	await _frames(ENTER)
	_player = Player.find(get_tree())
	_map = ChapterMap.new(WorldLayout.MAP, {})
	_soft = Scenery.soft_cells()
	Loadout.assign(JUMP, Item.Id.SPRING)
	_check_ways()
	await _check_meadow()
	await _check_down()
	await _check_up("sem a mola", [] as Array[int], false)
	await _check_up("com a mola", [Item.Id.SPRING] as Array[int], false)
	await _check_up("com a mola forte", [Item.Id.SPRING, Item.Id.STRONG_SPRING] as Array[int], true)
	await _finish_checks("BARRANCO")


## As casas de WorldLayout.SHUT, rente à mata, barram desde 2027-01-01.
func _is_open(cell: Vector2i) -> bool:
	if cell in WorldLayout.SHUT:
		return false
	return WALKABLE.contains(_map.tile(cell)) or _soft.has(cell)


func _check_ways() -> void:
	var reached := ChapterMap.spread(_map.find("@"), _is_open)
	var stranded := _map.cells.filter(
		func(cell: Vector2i) -> bool: return _is_open(cell) and not reached.has(cell)
	)
	_expect("todo lugar do mundo tem caminho até o início %s" % [stranded], stranded.is_empty())


func _check_meadow() -> void:
	await _go(MEADOW[0])
	var stops := MEADOW.slice(1)
	stops.append(ROAD)
	for stop: Vector2i in stops:
		for _i: int in WALK_LIMIT:
			if _near(stop):
				break
			_head_to(_center(stop))
			await _frames(1)
	_release_all()
	_expect("do prado a leste do lago se volta andando à estrada", _near(ROAD))


## As colunas do barranco: a casa de cima da beira e a que fica ao pé.
func _columns() -> Array[Rect2i]:
	var found: Array[Rect2i] = []
	for cell: Vector2i in _map.find_all("^"):
		if _map.tile(cell + Vector2i.UP) == "^":
			continue
		var column := Rect2i(cell + Vector2i.UP, Vector2i(1, 2))
		while _map.tile(cell + Vector2i.DOWN) == "^":
			cell += Vector2i.DOWN
			column.size.y += 1
		found.append(column)
	return found


func _check_down() -> void:
	_player.restore(0, _player.max_health_cap)
	var count := 0
	for column: Rect2i in _columns():
		var top := column.position
		var foot := top + Vector2i(0, column.size.y)
		if not _is_open(top):
			continue
		count += 1
		await _go(top, Vector2.DOWN)
		await _hold(&"move_down", DROP)
		await _frames(DROP)
		var fell := _here().y >= foot.y and not _player.is_airborne()
		_expect("da coluna %d se desce andando" % top.x, fell and _is_open(_here()))
	_expect("desce-se em %d colunas" % count, count > 24)


func _check_up(what: String, tools: Array[int], climbs: bool) -> void:
	_player.restore(Item.bits(tools), _player.max_health_cap)
	for column: Rect2i in _columns():
		var top := column.position
		var foot := top + Vector2i(0, column.size.y)
		if not _is_open(foot):
			continue
		await _go(foot, Vector2.UP)
		Input.action_press(&"move_up")
		await _frames(ENTER)
		await _tap([JUMP])
		await _frames(LEAP)
		_release_all()
		await _frames(LEAP)
		var expected := climbs and _is_open(top)
		var above := _here().y <= top.y
		_expect(
			"%s, da coluna %d %s" % [what, foot.x, "se sobe" if expected else "não se sobe"],
			above == expected and _is_open(_here()) and not _player.is_airborne()
		)
