extends PlayTest
## O que abre se vê abrir (world/chapter/door_reveal.gd), nas nove dungeons, rodado pelo Godot
## sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/reveal_test.tscn
##
## Marcelo ouvia a vinheta e não via nada abrir (2026-12-26). Aqui, com o Giorgino junto de cada
## pira, guizo, cata-vento, botão e interruptor, e no meio de cada arena, ao menos uma
## das grades que o mecanismo moveu aparece na tela enquanto se mexe, o jogo volta a correr e a
## câmera volta a ele. A grade que pede vários acende, à vista, uma lâmpada a cada um. Se de
## perto do mecanismo há um lugar em que uma grade fica embaixo dos botões ou do minimapa, é
## dele que se aciona. E nenhuma pira apagada fica sem porta para abrir, nem um botão de tempo,
## que é maior que a casa, por cima de parede ou de buraco.

## Ticks até a câmera ir, mostrar e voltar.
const PATIENCE := 240
## Levas de uma arena, no máximo.
const WAVES := 6
## A quantas casas do mecanismo se procura o pior lugar para ver as grades.
const AROUND := 4
## Ticks em que a lâmpada que se acende tem de estar à vista.
const LAMP_SEEN := 8
## Em quantos pontos da volta do botão de tempo se confere o chão.
const RIM_POINTS := 24

var _shown := 0


func _run() -> void:
	for number: int in range(0, ChapterData.count() + 1):
		RunSettings.chapter = number
		await _open_chapter(ChapterData.load_number(number))
		_player.invulnerable = true
		await _check_dungeon("dungeon %d" % number)
		_chapter.queue_free()
		await _frames(2)
	_expect("a câmera foi mostrar %d vezes" % _shown, _shown > 0)
	await _finish_checks("CAMERA")


func _check_dungeon(what: String) -> void:
	var mechanisms := _chapter.mechanisms
	for torch: TimedTorch in _in_chapter(TimedTorch):
		var room := _chapter.rooms.of_point(torch.global_position)
		var doors := mechanisms.doors_of(room, ChapterMap.Block.TORCH_DOOR)
		_expect("%s: a pira de %s tem a porta dela" % [what, room], not doors.is_empty())
	for room: Rect2i in _chapter.rooms.all_of(_chapter.map):
		await _check_arena("%s, arena de %s" % [what, room.position], room)
		var at := "%s, sala de %s" % [what, room.position]
		for kind: Script in [TimedTorch, DoorBell, Pinwheel]:
			await _check_group(at, _of_room(kind, room), _set_off)
		for plate: TimedPlate in _of_room(TimedPlate, room):
			_expect("%s: o botão cabe no chão" % at, _fits(plate))
			await _check_group(at, [plate], _press)
		for bell: JingleBell in _of_room(JingleBell, room):
			await _check_group(at, [bell], _strike)
		for switch: FloorSwitch in _of_room(FloorSwitch, room):
			await _check_group(at, [switch], _seat)


## Verdadeiro se há chão embaixo de toda a volta do botão.
func _fits(plate: TimedPlate) -> bool:
	var half := TimedPlate.SHEET.cell * ArtTexture.PIXEL / 2.0
	for i: int in RIM_POINTS:
		var at := plate.position + Vector2.from_angle(TAU * i / RIM_POINTS) * half
		if not _chapter.map.is_firm(ChapterMap.cell_of(at)):
			return false
	return true


func _of_room(script: Script, room: Rect2i) -> Array:
	return _in_chapter(script).filter(
		func(node: Node2D) -> bool: return _chapter.rooms.of_point(node.global_position) == room
	)


## Com o Giorgino ao lado do último, aciona todos e olha.
func _check_group(what: String, group: Array, act: Callable) -> void:
	group = group.filter(func(node: Node) -> bool: return node.get("held") != true)
	if group.is_empty():
		return
	if group[0] is Pinwheel or group[0] is DoorBell:
		for trigger: RoomTrigger in group.slice(0, -1):
			await _check_lamp(what, trigger)
		group = group.slice(-1)
	var last: Node2D = group[-1]
	var cell := ChapterMap.cell_of(last.global_position)
	var spot := _hidden_by_hud(cell)
	await _place(spot if spot != Vector2.INF else _beside(cell))
	if spot != Vector2.INF:
		what += ", com uma grade embaixo do HUD"
	await _watch(
		"%s, %s" % [what, (last.get_script() as Script).get_global_name()], act.bind(group)
	)


## Aciona um dos vários que a grade pede. A lâmpada dele se acende na tela, a grade segue
## fechada, e a câmera volta.
func _check_lamp(what: String, trigger: RoomTrigger) -> void:
	await _place(_beside(ChapterMap.cell_of(trigger.global_position)))
	var doors := _of_room(MechDoor, _chapter.rooms.current).filter(
		func(door: MechDoor) -> bool: return door.asks > 1 and not door.open
	)
	what += ", lâmpada de %s" % ChapterMap.cell_of(trigger.global_position)
	_expect("%s: há grade que a mostre" % what, not doors.is_empty())
	var before := doors.map(func(door: MechDoor) -> int: return door.lit())
	var seen := 0
	var paused := false
	await _set_off([trigger])
	for tick: int in PATIENCE:
		var shining := doors.any(
			func(door: MechDoor) -> bool: return door.call("_is_moving") and _in_view(door)
		)
		seen += int(shining)
		paused = paused or get_tree().paused
		if tick > 2 * DoorReveal.THREAD and not get_tree().paused:
			break
		await _frames(1)
	_shown += int(paused)
	_expect("%s: acende à vista%s" % [what, " (câmera)" if paused else ""], seen >= LAMP_SEEN)
	_expect("%s: o jogo segue" % what, not get_tree().paused)
	for index: int in doors.size():
		var door: MechDoor = doors[index]
		_expect("%s: uma a mais" % what, not door.open and door.lit() == before[index] + 1)


func _check_arena(what: String, room: Rect2i) -> void:
	var foes: Array = _chapter.rooms.actors.get(room, [])
	if foes.all(func(foe: Node) -> bool: return foe is Boss):
		return
	await _place(_floor_of(room))
	for _wave: int in WAVES:
		if _chapter.rooms.cleared.has(room):
			return
		await _watch(what, _beat_all.bind(room))


func _beat_all(room: Rect2i) -> void:
	for foe: Node in _chapter.rooms.actors.get(room, []).duplicate():
		if foe is Enemy and not (foe as Enemy).is_dead():
			foe.call("_die")


## Aciona e acompanha as grades da sala. Se alguma abriu, uma delas, ou uma das que fecharam no
## mesmo golpe, tem de aparecer se mexendo.
func _watch(what: String, act: Callable) -> void:
	var room := _chapter.rooms.current
	var before := {}
	for door: SwitchDoor in _of_room(SwitchDoor, room):
		before[door] = door.open
	var opened := {}
	var seen := false
	var paused := false
	await act.call()
	for tick: int in PATIENCE:
		for door: SwitchDoor in before:
			if door.open == before[door]:
				continue
			if door.open:
				opened[door] = true
			seen = seen or (door.call("_is_moving") and _in_view(door))
		paused = paused or get_tree().paused
		if tick > 2 * DoorReveal.THREAD and not get_tree().paused:
			break
		await _frames(1)
	if opened.is_empty():
		return
	_shown += int(paused)
	_expect("%s: o que abre aparece%s" % [what, " (câmera)" if paused else ""], seen)
	_expect("%s: o jogo segue" % what, not get_tree().paused)
	var view := Stage.view_of(_player).grow(-float(TILE))
	_expect("%s: a câmera volta ao Giorgino" % what, view.has_point(_player.global_position))


func _in_view(door: SwitchDoor) -> bool:
	return _visible_from(Stage.view_of(door), door, not _hud_is_away()) >= 0.5


## Os botões e o minimapa sumiram.
func _hud_is_away() -> bool:
	return _hud().call("_low_panels").all(
		func(panel: HudPanel) -> bool: return panel.modulate.a < 0.1
	)


func _hud() -> Control:
	return _chapter.get_node("HudLayer/Hud")


## A parte de uma grade que se vê neste enquadramento.
func _visible_from(view: Rect2, door: SwitchDoor, under_hud := true) -> float:
	var area := Rect2(door.global_position, door.size)
	var in_view := view.intersection(area).get_area()
	if under_hud:
		for cover: Rect2 in _hud().call("covers"):
			cover.position += view.position
			in_view -= cover.intersection(area).get_area()
	return in_view / area.get_area()


## O lugar perto de uma casa de onde uma grade fechada da sala está na tela, mas embaixo do HUD,
## ou Vector2.INF sem nenhum.
func _hidden_by_hud(cell: Vector2i) -> Vector2:
	var room := _room_of(cell)
	var doors := _of_room(SwitchDoor, room).filter(
		func(door: SwitchDoor) -> bool: return not door.open
	)
	for near: Vector2i in ChapterMap.cells_in(Rect2i(cell, Vector2i.ONE).grow(AROUND)):
		if not _chapter.map.is_clear(near) or _room_of(near) != room:
			continue
		var middle := CameraFollow.centered(_center(near), _chapter.rooms.pixels(room))
		var view := Rect2(middle - Stage.SCREEN / 2.0, Stage.SCREEN)
		for door: SwitchDoor in doors:
			if _visible_from(view, door, false) >= 0.5 and _visible_from(view, door) < 0.5:
				return _center(near)
	return Vector2.INF


## Uma casa livre encostada nesta, de baixo para cima.
func _beside(cell: Vector2i) -> Vector2:
	for side: Vector2i in [Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP]:
		if _chapter.map.is_clear(cell + side):
			return _center(cell + side)
	return _floor_of(_room_of(cell))


func _set_off(triggers: Array) -> void:
	for tick: int in GameMath.ticks(Pinwheel.SPIN_TIME) + 1:
		var wheels := triggers.filter(func(one: RoomTrigger) -> bool: return one is Pinwheel)
		for wheel: Pinwheel in wheels:
			wheel.blow(Vector2.RIGHT)
		if wheels.is_empty() or wheels.all(func(one: Pinwheel) -> bool: return one.held):
			break
		await _frames(1)
	for trigger: RoomTrigger in triggers:
		if trigger is TimedTorch:
			(trigger as TimedTorch).take_hit(1, Vector2.UP, Hit.Kind.FIRE)
		elif trigger is DoorBell:
			(trigger as DoorBell).take_hit(1, Vector2.UP)


func _press(plates: Array) -> void:
	(plates[0] as TimedPlate).press()


func _strike(bells: Array) -> void:
	(bells[0] as JingleBell).take_hit(1, Vector2.UP)


func _seat(switches: Array) -> void:
	var room := _chapter.rooms.of_point((switches[0] as FloorSwitch).global_position)
	var block: HeavyBlock = _of_room(HeavyBlock, room)[0]
	block.global_position = (switches[0] as FloorSwitch).global_position + FloorSwitch.BLOCK_OFFSET
