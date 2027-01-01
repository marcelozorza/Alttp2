class_name PlayTest
extends Node
## Base dos testes que jogam (tools/*_test.gd): abre uma dungeon ou uma
## bancada, leva o Giorgino de casa em casa, aperta os botões, conta o que
## passou e o que falhou e encerra o Godot. Cada teste escreve o próprio _run,
## que começa em _open e acaba em _finish.

const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Quadros parado depois de levar o personagem a um lugar: a sala liga e a
## janela do toque duplo zera.
const REST := 24
## Distância do ponto, em cada eixo, abaixo da qual o botão é solto.
const SLACK := 2.0
## Quadros que um botão pode levar para aparecer e ligar: a tela de vitória é a mais longa.
const AWAKE_LIMIT := 600
## Os chefes que só caem do jeito deles (o cochilo no alto do pilar, o frisbee preso na parede, o
## anel apagado pela ventarola, pousada, a pedra que a guia derruba), que os testes próprios
## conferem pelos botões.
const OWN_WAY: Array[Script] = [
	preload("res://enemies/gorilla.gd"),
	preload("res://enemies/panther.gd"),
	preload("res://enemies/scarecrow.gd"),
	preload("res://enemies/gargoyle.gd"),
	preload("res://enemies/drill_mole.gd"),
	preload("res://enemies/iron_king.gd"),
]
## Os golpes que derrubam qualquer outro, na ordem: um deles quebra a casca, e outro
## fere o que há dentro.
const BEATING: Array[Hit.Kind] = [
	Hit.Kind.BLAST,
	Hit.Kind.FIRE,
	Hit.Kind.STRONG_FIRE,
	Hit.Kind.SWORD,
	Hit.Kind.SWORD,
	Hit.Kind.BLAST,
]

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# Um arquivo para cada teste, que o fim apaga: nenhum mexe na partida de quem joga.
	SaveGame.path = "user://teste_%d.json" % OS.get_process_id()
	KeyBindings.path = "user://teclas_teste_%d.cfg" % OS.get_process_id()
	SeedDeck.path = "user://sementes_teste_%d.cfg" % OS.get_process_id()
	SeedDeck.forget()
	# Sem tela, a janela do Godot tem 64 pixels de lado, e o que dorme fora dela não
	# acordaria. O teste vê o mesmo tanto do mundo que o jogo mostra.
	var window := get_tree().root
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	window.content_scale_size = Vector2i(Stage.SCREEN)
	_run.call_deferred()


## O teste, escrito por quem herda.
func _run() -> void:
	pass


# --- Começo e fim ---------------------------------------------------------


## Abre um capítulo com estes dados e espera o personagem entrar.
func _open_chapter(data: ChapterData) -> void:
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = data
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()


## Abre uma bancada, que não faz parte do jogo.
func _open_bench(path: String) -> void:
	await _open_chapter(_bench_data(path))


func _bench_data(path: String) -> ChapterData:
	return ChapterData.from_source(load(path) as Script, ChapterData.TUTORIAL)


## Tira os inimigos comuns do mapa: um deles no caminho para o voo e o puxão.
func _remove_enemies() -> void:
	for enemy: Node in _in_chapter(Enemy):
		for list: Array in _chapter.rooms.actors.values():
			list.erase(enemy)
		enemy.queue_free()


func _expect(what: String, passed: bool) -> void:
	_checks += 1
	if not passed:
		_failures += 1
	print("%s: %s" % ["ok" if passed else "FALHOU", what])


## Escreve a última linha do teste e encerra.
func _finish(summary: String) -> void:
	print(summary)
	Loadout.reset()
	_delete_save()
	# Som tocando na saída vira aviso de recurso preso.
	_hush()
	await _frames(10)
	get_tree().quit()


func _delete_save() -> void:
	for path: String in [SaveGame.path, KeyBindings.path, SeedDeck.path]:
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)


## Cala a música e os efeitos.
func _hush() -> void:
	for bus: Node in [Music, Sfx]:
		for voice: Node in bus.find_children("*", "AudioStreamPlayer", true, false):
			(voice as AudioStreamPlayer).stop()


func _finish_checks(test: String) -> void:
	await _finish("%s: %d conferências, %d falhas" % [test, _checks, _failures])


# --- Botões ---------------------------------------------------------------


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame


func _hold(action: StringName, frames: int) -> void:
	await _tap([action], frames)


## Aperta os botões juntos e solta depois de alguns quadros.
func _tap(actions: Array[StringName], frames := 2) -> void:
	for action: StringName in actions:
		Input.action_press(action)
	await _frames(frames)
	for action: StringName in actions:
		Input.action_release(action)


func _release_all() -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	for action: StringName in Loadout.SLOTS:
		Input.action_release(action)
	Input.action_release(&"attack")


## Aperta os botões de direção que levam ao ponto.
func _head_to(target: Vector2) -> void:
	var offset := target - _player.global_position
	for action: StringName in MOVES:
		Input.action_release(action)
	if offset.x < -SLACK:
		Input.action_press(&"move_left")
	if offset.x > SLACK:
		Input.action_press(&"move_right")
	if offset.y < -SLACK:
		Input.action_press(&"move_up")
	if offset.y > SLACK:
		Input.action_press(&"move_down")


## Corre pelos pontos, em casas do mapa com fração, só pelos botões, passando por cada um sem
## parar. Devolve quantos ticks levou, ou limit se não chegou.
func _run_through(points: Array, limit := 600) -> int:
	var ticks := 0
	for point: Vector2 in points:
		var target := point * TILE
		var ahead := (target - _player.global_position).normalized()
		while (target - _player.global_position).dot(ahead) > 2.0 * SLACK:
			if ticks >= limit:
				_release_all()
				return limit
			_head_to(target)
			await _frames(1)
			ticks += 1
	_release_all()
	return ticks


## Uma tecla do teclado que desce, sobe ou, com echo, segue apertada.
func _send_key(key: Key, pressed: bool, echo := false) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = pressed
	event.echo = echo
	Input.parse_input_event(event)
	await _frames(1)


## Uma tecla do teclado, apertada e solta.
func _key(key: Key) -> void:
	for pressed: bool in [true, false]:
		await _send_key(key, pressed)
		await _frames(2)


## Um botão do controle, apertado e solto.
func _joy(button: JoyButton) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = pressed
		Input.parse_input_event(event)
		await _frames(3)


# --- Lugares --------------------------------------------------------------


## Centro de uma casa do mapa, em pixels.
func _center(cell: Vector2i) -> Vector2:
	return ChapterMap.center_of(cell)


## Centro de uma casa do miolo de uma tela, contada a partir de zero. Aceita
## fração.
func _spot(screen: Vector2i, cell: Vector2) -> Vector2:
	var corner := Vector2(screen * ChapterRooms.ROOM_TILES) + Vector2.ONE
	return (corner + cell + Vector2(0.5, 0.5)) * TILE


## Casa em que o personagem está.
func _here() -> Vector2i:
	return ChapterMap.cell_of(_player.global_position)


func _near(cell: Vector2i) -> bool:
	return _player.global_position.distance_to(_center(cell)) < 6.0


func _falling() -> bool:
	return _player.state == Player.State.FALL


## Põe o personagem num ponto, parado, com a vida cheia e virado para facing,
## e espera. Com facing zerado, ele segue olhando para onde olhava. Se a câmera estiver
## mostrando uma grade, espera antes ela voltar.
func _place(point: Vector2, facing := Vector2.ZERO, rest := REST) -> void:
	_release_all()
	while is_instance_valid(_chapter) and _chapter.mechanisms.reveal.is_showing():
		await _frames(1)
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	if facing != Vector2.ZERO:
		_player.facing = facing
	await _frames(rest)


func _go(cell: Vector2i, facing := Vector2.ZERO, rest := REST) -> void:
	await _place(_center(cell), facing, rest)


# --- A tela em andamento --------------------------------------------------


func _scene() -> Node:
	return get_tree().current_scene


## O primeiro botão à vista com o texto, na tela em andamento ou dentro de root.
func _button(text: String, root: Node = null) -> Button:
	var screen := root if root else _scene()
	for button: Button in screen.find_children("*", "Button", true, false):
		if button.text == text and button.is_visible_in_tree():
			return button
	return null


## O mesmo botão, já ligado, no fim da animação da tela em que ele está.
func _awake_button(text: String, root: Node = null) -> Button:
	for _i: int in AWAKE_LIMIT:
		var button := _button(text, root)
		if button and not button.disabled:
			return button
		await _frames(1)
	return null


# --- O que há no capítulo -------------------------------------------------


## Objetos de uma classe no capítulo.
func _in_chapter(script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			found.append(child)
		found.append_array(_in_chapter(script, child))
	return found


## Encosta em cada baú e o abre com a espada. Devolve quantos abriram.
func _open_chests(chapter: Chapter) -> int:
	var player := chapter.player()
	var opened := 0
	for chest: Chest in chapter.chests():
		player.global_position = chest.global_position + Vector2(0, 28)
		player.velocity = Vector2.ZERO
		await _frames(4)
		chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
		await _frames(4)
		if chest.is_open:
			opened += 1
	return opened


## Vence um chefe com golpes de todo tipo. Os que só caem do jeito deles caem direto.
func _beat(boss: Boss) -> void:
	if OWN_WAY.any(func(kind: Script) -> bool: return is_instance_of(boss, kind)):
		boss.health = 0
		boss.call("_die")
		await _frames(2)
		return
	for _round: int in 400:
		for kind: Hit.Kind in BEATING:
			boss.take_hit(1, Vector2.DOWN, kind)
			await _frames(2)
		if boss.health <= 0:
			return


## Primeiro objeto de uma classe no capítulo, ou null.
func _find(script: Script) -> Node:
	var found := _in_chapter(script)
	return null if found.is_empty() else found[0]


## O chefe da dungeon ou, com guard, o miniboss que guarda uma sala do meio dela. Sem ele, null.
func _dungeon_boss(guard := false) -> Boss:
	var lair := _room_of(_chapter.map.find(_chapter.data.goal))
	for boss: Boss in _in_chapter(Boss):
		if (_chapter.rooms.home_of(boss) != lair) == guard:
			return boss
	return null


## Objetos de uma classe dentro de uma tela da grade.
func _in_screen(screen: Vector2i, script: Script) -> Array:
	return _in_room(_room_at(screen), script)


## O frisbee no ar, ou null.
func _bone() -> Boomerang:
	return get_tree().get_first_node_in_group("boomerangs") as Boomerang


## A sala de uma casa.
func _room_of(cell: Vector2i) -> Rect2i:
	return _chapter.rooms.of_cell(cell)


## O chão livre, ou o gelo, mais perto do meio da sala.
func _floor_of(room: Rect2i) -> Vector2:
	var map := _chapter.map
	var middle := room.get_center()
	var cells := ChapterMap.cells_in(room).filter(
		func(cell: Vector2i) -> bool: return map.is_plain(cell) or map.tile(cell) == MapLegend.ICE
	)
	cells.sort_custom(
		func(a: Vector2i, b: Vector2i) -> bool:
			return a.distance_squared_to(middle) < b.distance_squared_to(middle)
	)
	return _center(cells[0])


## Objetos de uma classe dentro de uma sala qualquer.
func _in_room(room: Rect2i, script: Script) -> Array:
	return _in_chapter(script).filter(
		func(node: Node2D) -> bool: return room.has_point(ChapterMap.cell_of(node.global_position))
	)


## A sala de uma tela da grade.
func _room_at(screen: Vector2i) -> Rect2i:
	return _chapter.rooms.of_cell(screen * ChapterRooms.ROOM_TILES)


## Se todas as portas de um tipo, na sala de uma tela, estão abertas ou, com
## open falso, fechadas. Sem porta nenhuma, falso.
func _all_open(screen: Vector2i, kind: ChapterMap.Block, open := true) -> bool:
	return _doors_are(_room_at(screen), kind, open)


## O mesmo, numa sala qualquer.
func _doors_are(room: Rect2i, kind: ChapterMap.Block, open := true) -> bool:
	var doors := _chapter.mechanisms.doors_of(room, kind)
	return (
		not doors.is_empty() and doors.all(func(door: MechDoor) -> bool: return door.open == open)
	)
