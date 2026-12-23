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

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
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
	# Som tocando na saída vira aviso de recurso preso.
	_hush()
	await _frames(10)
	get_tree().quit()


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
## e espera. Com facing zerado, ele segue olhando para onde olhava.
func _place(point: Vector2, facing := Vector2.ZERO, rest := REST) -> void:
	_release_all()
	_player.global_position = point
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	if facing != Vector2.ZERO:
		_player.facing = facing
	await _frames(rest)


func _go(cell: Vector2i, facing := Vector2.ZERO, rest := REST) -> void:
	await _place(_center(cell), facing, rest)


# --- O que há no capítulo -------------------------------------------------


## Objetos de uma classe no capítulo.
func _in_chapter(script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			found.append(child)
		found.append_array(_in_chapter(script, child))
	return found


## Primeiro objeto de uma classe no capítulo, ou null.
func _find(script: Script) -> Node:
	var found := _in_chapter(script)
	return null if found.is_empty() else found[0]


## Objetos de uma classe dentro de uma tela.
func _in_screen(screen: Vector2i, script: Script) -> Array:
	return _in_chapter(script).filter(
		func(node: Node2D) -> bool:
			return ChapterMap.cell_of(node.global_position) / ChapterRooms.ROOM_TILES == screen
	)


## Se todas as portas de um tipo, na sala de uma tela, estão abertas ou, com
## open falso, fechadas. Sem porta nenhuma, falso.
func _all_open(screen: Vector2i, kind: ChapterMap.Block, open := true) -> bool:
	var all: Dictionary = _chapter.mechanisms.get("_doors")
	var doors: Array = all.get([_chapter.rooms.room_at(screen), kind], [])
	return (
		not doors.is_empty() and doors.all(func(door: MechDoor) -> bool: return door.open == open)
	)
