extends Node
## Teste do osso bumerangue (items/boomerang.gd), rodado pelo Godot sem tela,
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/boomerang_test.tscn
##
## Abre a bancada do osso (tools/bench/boomerang_bench_data.gd), que não faz
## parte do jogo, e joga o osso pelo botão, como o jogador faria. Cada
## conferência imprime uma linha, e a última diz quantas falharam. Não muda
## nada no projeto.

const BENCH := "res://tools/bench/boomerang_bench_data.gd"
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Botão em que o teste põe o osso.
const BUTTON := &"item_a"
## Quadros de espera pelo osso antes de desistir.
const FLIGHT_LIMIT := 240
## Quadros parado depois de pôr o personagem numa casa.
const REST := 24

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = ChapterData.from_source(load(BENCH) as Script, ChapterData.TUTORIAL)
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("a bancada abre", _player != null)
	_expect("o Giorgino tem o osso", _player.has_tool(Item.Id.BOOMERANG))
	Loadout.assign(BUTTON, Item.Id.BOOMERANG)
	_player.invulnerable = true
	await _check_crystal()
	await _check_barrier()
	await _check_eye()
	await _check_torches()
	await _check_bomb()
	await _check_stun()
	await _check_bone_drop()
	await _check_plate()
	print("BUMERANGUE: %d conferências, %d falhas" % [_checks, _failures])
	get_tree().root.get_node("Music").get("_player").stop()
	for voice: Node in get_tree().root.get_node("Sfx").get_children():
		(voice as AudioStreamPlayer).stop()
	await _frames(10)
	get_tree().quit()


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame


func _expect(what: String, passed: bool) -> void:
	_checks += 1
	if not passed:
		_failures += 1
	print("%s: %s" % ["ok" if passed else "FALHOU", what])


## Centro de uma casa do mapa, em pixels.
func _cell(column: int, row: int) -> Vector2:
	return (Vector2(column, row) + Vector2(0.5, 0.5)) * TILE


## Leva o personagem a uma casa, parado e virado para um lado, e espera a sala
## ligar.
func _go(column: int, row: int, facing := Vector2.RIGHT) -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	_player.global_position = _cell(column, row)
	_player.velocity = Vector2.ZERO
	await _frames(REST)
	_player.facing = facing


func _hold(action: StringName, frames: int) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)


func _bone() -> Boomerang:
	return get_tree().get_first_node_in_group("boomerangs") as Boomerang


## Joga o osso pelo botão. Devolve o osso, ou null se nenhum saiu.
func _throw() -> Boomerang:
	await _hold(BUTTON, 2)
	return _bone()


## Espera o osso voltar à mão. Devolve falso se o tempo acabar.
func _wait_return() -> bool:
	for _i: int in FLIGHT_LIMIT:
		if _bone() == null:
			return true
		await get_tree().physics_frame
	return false


func _doors(screen: Vector2i, kind: ChapterMap.Block) -> Array:
	var all: Dictionary = _chapter.mechanisms.get("_doors")
	var by_kind: Dictionary = all.get(_chapter.rooms.room_at(screen), {})
	return by_kind.get(kind, [])


func _all_open(screen: Vector2i, kind: ChapterMap.Block, open := true) -> bool:
	var doors := _doors(screen, kind)
	if doors.is_empty():
		return false
	for door: MechDoor in doors:
		if door.open != open:
			return false
	return true


## Objetos de uma classe dentro de uma tela.
func _in_screen(screen: Vector2i, script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			var cell := ChapterMap.cell_of((child as Node2D).global_position)
			if cell / ChapterRooms.ROOM_TILES == screen:
				found.append(child)
		found.append_array(_in_screen(screen, script, child))
	return found


## O cristal fica do outro lado do chão de gelo, a seis casas.
func _check_crystal() -> void:
	var screen := Vector2i(0, 0)
	await _go(3, 4)
	var crystal: Crystal = _in_screen(screen, Crystal)[0]
	_expect(
		"cristal: barreira azul fechada no início",
		_all_open(screen, ChapterMap.Block.BARRIER, false)
	)
	var bone := await _throw()
	_expect("osso: sai pelo botão", bone != null)
	var second := await _throw()
	_expect("osso: só um de cada vez", second == bone)
	var returned := await _wait_return()
	_expect("osso: volta à mão", returned)
	_expect("cristal: o osso aciona de longe, por cima do gelo", crystal.lit)
	_expect("cristal: troca uma vez só por lance", _all_open(screen, ChapterMap.Block.BARRIER))


## Com a barreira fechada, o osso bate nela e volta.
func _check_barrier() -> void:
	var screen := Vector2i(0, 0)
	var crystal: Crystal = _in_screen(screen, Crystal)[0]
	crystal.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(40)
	_expect("barreira: fechada de novo", _all_open(screen, ChapterMap.Block.BARRIER, false))
	await _go(14, 4)
	var bone := await _throw()
	var farthest := 0.0
	while is_instance_valid(bone):
		farthest = maxf(farthest, bone.global_position.x)
		await get_tree().physics_frame
	var face := 18.0 * TILE
	print("  barreira: o osso chega a x=%d, a barreira começa em x=%d" % [farthest, face])
	_expect("barreira: é sólida para o osso", farthest > 15.0 * TILE and farthest < face)


func _check_eye() -> void:
	var screen := Vector2i(1, 0)
	var eye: EyeSwitch = _in_screen(screen, EyeSwitch)[0]
	await _go(29, 2)
	await _hold(&"attack", 2)
	await _frames(30)
	eye.take_hit(1, Vector2.RIGHT, Hit.Kind.FIRE)
	eye.take_hit(1, Vector2.RIGHT, Hit.Kind.BLAST)
	_expect("olho: espada, chama e bomba não abrem", not eye.open)
	_expect("olho: a porta segue fechada", _all_open(screen, ChapterMap.Block.EYE_DOOR, false))
	await _go(25, 2)
	await _throw()
	await _wait_return()
	await _frames(30)
	_expect("olho: o osso abre", eye.open)
	_expect("olho: a porta do olho abre", _all_open(screen, ChapterMap.Block.EYE_DOOR))


## A chama acende a primeira tocha, e o osso leva o fogo dela à segunda.
func _check_torches() -> void:
	var screen := Vector2i(2, 0)
	var torches := _in_screen(screen, TimedTorch)
	await _go(42, 4)
	await _hold(&"item_y", 2)
	await _frames(20)
	var first: TimedTorch = torches[0]
	var second: TimedTorch = torches[1]
	if first.global_position.x > second.global_position.x:
		var swap := first
		first = second
		second = swap
	_expect("tochas: a chama acende só a primeira", first.lit and not second.lit)
	var bone := await _throw()
	var burned := false
	while is_instance_valid(bone):
		burned = burned or bone.burning
		await get_tree().physics_frame
	_expect("tochas: o osso pega fogo na tocha acesa", burned)
	_expect("tochas: o osso em chamas acende a apagada", second.lit)
	_expect("tochas: a porta amarela abre", _all_open(screen, ChapterMap.Block.TORCH_DOOR))


## Com as tochas acesas de vez, o osso pega fogo e acende o pavio da bomba.
func _check_bomb() -> void:
	await _go(42, 4)
	var bomb := (preload("res://items/bomb.tscn")).instantiate() as Bomb
	_player.get_parent().add_child(bomb)
	bomb.global_position = _cell(48, 4)
	await _frames(2)
	var start := Clock.tick
	await _throw()
	while bomb.is_in_group("bombs") and Clock.tick - start < 80:
		await get_tree().physics_frame
	print("  bomba: explode %d ticks depois do lance" % (Clock.tick - start))
	_expect("bomba: o osso em chamas acende o pavio", not bomb.is_in_group("bombs"))
	await _wait_return()


func _check_stun() -> void:
	var screen := Vector2i(3, 0)
	var enemy: Enemy = _in_screen(screen, Enemy)[0]
	await _go(63, 4)
	await _throw()
	var stunned := false
	for _i: int in 60:
		if enemy.is_stunned():
			stunned = true
			break
		await get_tree().physics_frame
	_expect("atordoa: o osso para o inimigo", stunned)
	_expect("atordoa: sem dano", enemy.health == enemy.max_health)
	var from := enemy.global_position
	await _frames(60)
	_expect("atordoa: segue parado depois de 1 s", enemy.is_stunned())
	var moved := enemy.global_position.distance_to(from)
	print("  atordoa: o inimigo se move %d pixels em 1 s" % moved)
	_expect("atordoa: não anda", moved < 8.0)
	await _frames(50)
	_expect("atordoa: passa em 1,5 s", not enemy.is_stunned())
	await _wait_return()
	var guard := 0
	while not enemy.is_dead() and guard < 60:
		enemy.take_hit(5, Vector2.DOWN, Hit.Kind.BLAST)
		await _frames(2)
		guard += 1


## O osso traz o ossinho de vida que encostar.
func _check_bone_drop() -> void:
	for node: Node in get_tree().get_nodes_in_group("bone_drops"):
		node.queue_free()
	await _go(63, 4)
	var drop := (preload("res://items/bone_drop.tscn")).instantiate() as BoneDrop
	get_tree().get_first_node_in_group("floor_effects").add_child(drop)
	drop.global_position = _cell(68, 4)
	_player.health = _player.max_health - 2
	await _frames(2)
	await _throw()
	await _wait_return()
	await _frames(4)
	_expect("ossinho: o osso traz e o Giorgino pega", _player.health == _player.max_health)
	_expect("ossinho: some depois de pego", not is_instance_valid(drop))


## O osso passa por cima da placa da ilha e a liga de longe: a grade verde
## abre e fecha de novo depois do tempo da placa.
func _check_plate() -> void:
	var screen := Vector2i(3, 0)
	_expect(
		"placa: a grade verde começa fechada", _all_open(screen, ChapterMap.Block.TIMED_GATE, false)
	)
	await _go(63, 7)
	await _throw()
	var opened := false
	for _i: int in 60:
		opened = opened or _all_open(screen, ChapterMap.Block.TIMED_GATE)
		await get_tree().physics_frame
	_expect("placa: o osso liga a placa da ilha", opened)
	await _wait_return()
	await _frames(240)
	_expect("placa: a grade fecha de novo", _all_open(screen, ChapterMap.Block.TIMED_GATE, false))
