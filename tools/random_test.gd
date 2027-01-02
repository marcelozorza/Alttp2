extends PlayTest
## Teste ao acaso, rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/random_test.tscn
##     ... res://tools/random_test.tscn -- semente=7 ticks=14400 lugar=6
##
## Aperta botões sorteados no jogo de verdade, com o palco, os menus e a troca
## de telas, para achar o erro que um roteiro não procura. Visita o mundo e cada
## dungeon por 40 s de jogo, ou pelos ticks pedidos. O Giorgino tem todos os
## itens, quase nunca morre e muda de sala de repente, e às vezes um inimigo
## cai sem luta, para passar por tudo em pouco tempo.
##
## O erro de script ou do motor aparece no registro, e tools/run_smoke_test.sh
## acusa. Aqui se confere, a cada lugar, que nada ficou esquecido fora da árvore,
## que o Giorgino não parou dentro de uma parede, que a luz acompanhou a câmera
## em todos os quadros, que a sala que ele deixa não se esvazia à vista e que ninguém fica sem
## lugar na placa de vídeo (tools/slots.gd). A mesma
## semente repete o mesmo jogo. Não muda nada no projeto.

## O número do mundo na lista de lugares. Os outros são os das dungeons.
const WORLD := 99
const TICKS := 2400
## O que se faz num passo e o peso de cada coisa no sorteio.
const DEEDS := {
	&"walk": 40.0,
	&"use": 32.0,
	&"menu": 6.0,
	&"travel": 6.0,
	&"strike": 12.0,
	&"key": 1.0,
	&"wait": 3.0,
}
const USES: Array[StringName] = [&"attack", &"item_y", &"item_x", &"item_a", &"item_l", &"item_r"]
const MENUS: Array[StringName] = [&"pause", &"map", &"item_menu"]
const ARROWS: Array[StringName] = [&"ui_down", &"ui_up", &"ui_left", &"ui_right"]
const CONFIRM: Array[StringName] = [&"ui_accept"]
## Por quantos ticks um botão fica apertado, no máximo, e quantos passam entre
## um passo e o seguinte.
const LONGEST_PRESS := 60
const LONGEST_WAIT := 24
## Passos fora do lugar da visita até voltar a ele.
const AWAY := 30
## Passos seguidos dentro de uma parede que já são um defeito.
const WALLED := 12
## A que distância de um inimigo o Giorgino é posto.
const REACH := 4.0 * TILE
const EVERYTHING := 0x7ffffff
const HEALTH := 12

var _dice := RandomNumberGenerator.new()
## O tick em que cada botão apertado é solto.
var _held := {}
var _away := 0
var _walled := 0
var _longest_walled := 0
## Quadros em que a luz não estava onde a câmera estava.
var _unlit := 0
## O maior número de lugares ocupados na placa durante a visita.
var _slots := 0
## As salas da dungeon no tick anterior, qual delas era a atual e quantos
## inimigos e chefes estavam à vista nela.
var _rooms: ChapterRooms
var _room := Rect2i()
var _foes := 0
## Trocas de sala, e aquelas em que um inimigo sumiu à vista de quem saía.
var _crossings := 0
var _vanished := 0


func _physics_process(_delta: float) -> void:
	var light := Lighting.current
	if light and light._view.has_area() and not _is_dark():
		var corner := Stage.view_of(light).position
		_unlit += int(not light._view.position.is_equal_approx(corner))
	_watch_rooms()


## A troca de andar acontece com a tela escura: nela a luz e a câmera saltam, e os
## inimigos da sala deixada somem de uma vez.
func _is_dark() -> bool:
	var chapter := Chapter.find(get_tree())
	return chapter != null and chapter._stairwells.is_dark()


func _watch_rooms() -> void:
	var chapter := Chapter.find(get_tree())
	var rooms := chapter.rooms if chapter else null
	if rooms and rooms == _rooms and rooms.current != _room and not _is_dark():
		_crossings += 1
		_vanished += int(get_tree().get_nodes_in_group(StillArt.GROUP).size() < _foes)
	_rooms = rooms
	if rooms:
		_room = rooms.current
		_foes = rooms.foe_arts(_room).size()


func _run() -> void:
	_dice.seed = _option("semente", 1)
	seed(_dice.seed)
	var places: Array = [WORLD] + range(ChapterData.SOURCES.size() + 1)
	var only := _option("lugar", -1)
	if only != -1:
		places = [only]
	Progress.start_new()
	for chapter: int in ChapterData.SOURCES.size():
		Progress.chapters_done |= 1 << chapter
	var stage := (load("res://stage/stage.tscn") as PackedScene).instantiate() as Stage
	get_tree().root.add_child(stage)
	await _frames(REST)
	for place: int in places:
		await _visit(place, _option("ticks", TICKS))
	await _finish_checks("ACASO")


func _option(option: String, fallback: int) -> int:
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with(option + "="):
			return int(argument.get_slice("=", 1))
	return fallback


## Passa um tempo num lugar, apertando botões.
func _visit(place: int, ticks: int) -> void:
	await _enter(place)
	_longest_walled = 0
	_unlit = 0
	_slots = 0
	_crossings = 0
	_vanished = 0
	var last := Engine.get_physics_frames() + ticks
	while Engine.get_physics_frames() < last:
		await _step(place)
		_slots = maxi(_slots, Slots.used(get_tree().root))
	_release_held(true)
	await _frames(REST)
	var label := "mundo" if place == WORLD else "dungeon %d" % place
	var orphans := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	_expect("%s, nada esquecido fora da árvore (%d nós)" % [label, orphans], orphans == 0)
	var free := _longest_walled < WALLED
	_expect("%s, nunca preso na parede (%d passos)" % [label, _longest_walled], free)
	_expect("%s, a luz junto com a câmera (%d quadros fora)" % [label, _unlit], _unlit == 0)
	_expect("%s, lugar para todos na placa (pico de %d)" % [label, _slots], _slots < Slots.MOST)
	if place != WORLD:
		var what := "%s, ninguém some à vista na troca de sala (%d de %d)"
		_expect(what % [label, _vanished, _crossings], _vanished == 0)


func _enter(place: int) -> void:
	_away = 0
	RunSettings.chapter = place
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE if place == WORLD else Flow.CHAPTER_SCENE)
	await _frames(REST)


## Um passo: uma coisa sorteada, com o que estava apertado ainda apertado.
func _step(place: int) -> void:
	_release_held()
	_player = Player.find(get_tree())
	_chapter = Chapter.find(get_tree())
	var chapter := RunSettings.chapter if _chapter else WORLD
	_away = 0 if _player and chapter == place else _away + 1
	if _away > AWAY:
		await _enter(place)
	elif not _player or get_tree().paused:
		_press(_any(ARROWS + CONFIRM + MENUS + USES), 2)
		await _frames(4)
	else:
		_act()
		await _frames(_dice.randi_range(1, LONGEST_WAIT))
		_check_walls()


func _act() -> void:
	# Uma vez em dez a vida fica como está, e às vezes ele morre.
	if _dice.randf() < 0.9:
		_player.restore(EVERYTHING, HEALTH)
	match DEEDS.keys()[_dice.rand_weighted(PackedFloat32Array(DEEDS.values()))]:
		&"walk":
			_press(_any(MOVES), _dice.randi_range(1, LONGEST_PRESS))
		&"use":
			_press(_any(USES), _dice.randi_range(1, LONGEST_PRESS))
		&"menu":
			_press(_any(MENUS), 2)
		&"travel":
			_travel()
		&"strike":
			_strike()
		&"key":
			_player.keys += 1


func _any(choices: Array) -> Variant:
	return choices[_dice.randi() % choices.size()]


## Leva o Giorgino a uma casa de chão: perto de um chefe, perto de um inimigo ou
## qualquer uma, um terço das vezes cada.
func _travel() -> void:
	if not _chapter:
		return
	var free := _chapter.map.cells.filter(_chapter.map.is_plain)
	var foes: Array = _any([_in_chapter(Boss), _in_chapter(Enemy), []])
	if not foes.is_empty():
		var there: Vector2 = _any(foes).global_position
		free = free.filter(
			func(cell: Vector2i) -> bool: return _center(cell).distance_to(there) < REACH
		)
	if not free.is_empty():
		_player.global_position = _center(_any(free))


## Acerta um inimigo ou chefe em jogo na sala com um golpe de cada tipo, para algum ser
## o que o fere. Os de uma sala já vencida ficam desligados, e nada os alcança.
func _strike() -> void:
	if not _chapter:
		return
	var rooms := _chapter.rooms
	var foes := (_in_chapter(Enemy) + _in_chapter(Boss)).filter(
		func(foe: Node2D) -> bool:
			return foe.can_process() and rooms.of_point(foe.global_position) == rooms.current
	)
	if not foes.is_empty():
		var foe: Node2D = _any(foes)
		for kind: Hit.Kind in Hit.Kind.values():
			foe.call(&"take_hit", 999, Vector2.UP, kind)


func _check_walls() -> void:
	var inside := false
	if is_instance_valid(_player) and is_instance_valid(_chapter) and _player.is_inside_tree():
		inside = _chapter.map.is_wall(_here())
	_walled = _walled + 1 if inside else 0
	_longest_walled = maxi(_longest_walled, _walled)


# --- Botões pelo caminho do controle, que os menus também escutam ----------


func _press(action: StringName, ticks: int) -> void:
	_send_action(action, true)
	_held[action] = Engine.get_physics_frames() + ticks


func _release_held(all := false) -> void:
	for action: StringName in _held.keys():
		if all or Engine.get_physics_frames() >= _held[action]:
			_send_action(action, false)
			_held.erase(action)


func _send_action(action: StringName, pressed: bool) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = pressed
	Input.parse_input_event(event)
