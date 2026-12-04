extends Node
## Teste do canil abandonado (world/kennel/kennel_data.gd) e do cão de guarda
## (enemies/guard_dog.gd), rodado pelo Godot sem tela, junto com o teste de
## fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/kennel_test.tscn
##
## Abre o canil, dá o osso ao Giorgino e resolve, pelos botões, cada sala que
## pede o osso: o olho do canil central, as tochas do pátio (a chama para na
## tocha da boca do corredor e só o osso leva o fogo ao fundo), os dois
## cristais da sala dos cristais (a chama não passa da tocha), a jaula do
## olho com a grade do bloco e o cristal da torre. Depois confere o cão de
## guarda: de pé a espada não fere, o osso de costas não o derruba, o osso na
## cara durante a investida derruba, e derrubado a espada fere. Cada
## conferência imprime uma linha, e a última diz quantas falharam. Não muda
## nada no projeto.

const KENNEL := "res://world/kennel/kennel_data.gd"
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Botão em que o teste põe o osso. A chama fica no Y, como num jogo novo.
const BONE_BUTTON := &"item_a"
const FIRE_BUTTON := &"item_y"
const FLIGHT_LIMIT := 240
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
	_chapter.data = ChapterData.from_source(load(KENNEL) as Script, -8)
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("o canil abre", _player != null)
	_expect("o Giorgino chega sem o osso", not _player.has_tool(Item.Id.BOOMERANG))
	_player.give_item(Item.Id.BOOMERANG)
	Loadout.assign(FIRE_BUTTON, Item.Id.FIRE)
	Loadout.assign(BONE_BUTTON, Item.Id.BOOMERANG)
	_player.invulnerable = true
	await _check_center_eye()
	await _check_torches()
	await _check_crystals()
	await _check_cage()
	await _check_tower()
	await _check_boss()
	print("CANIL: %d conferências, %d falhas" % [_checks, _failures])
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


func _cell(column: int, row: int) -> Vector2:
	return (Vector2(column, row) + Vector2(0.5, 0.5)) * TILE


## Leva o personagem a uma casa da sala, parado e virado para um lado. A casa
## é contada a partir do canto da sala.
func _go(screen: Vector2i, column: int, row: int, facing: Vector2) -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	var origin := screen * ChapterRooms.ROOM_TILES
	_player.global_position = _cell(origin.x + column, origin.y + row)
	_player.velocity = Vector2.ZERO
	await _frames(REST)
	_player.facing = facing


func _hold(action: StringName, frames: int) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)


func _bone() -> Boomerang:
	return get_tree().get_first_node_in_group("boomerangs") as Boomerang


## Joga o osso pelo botão e espera ele voltar à mão.
func _throw() -> void:
	await _hold(BONE_BUTTON, 2)
	for _i: int in FLIGHT_LIMIT:
		if _bone() == null:
			return
		await get_tree().physics_frame


## Solta a chama pelo botão e espera a bola sumir.
func _fire() -> void:
	await _hold(FIRE_BUTTON, 2)
	await _frames(45)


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


func _in_screen(screen: Vector2i, script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			var cell := ChapterMap.cell_of((child as Node2D).global_position)
			if cell / ChapterRooms.ROOM_TILES == screen:
				found.append(child)
		found.append_array(_in_screen(screen, script, child))
	return found


## Canil central: o olho do outro lado do buraco abre a porta norte.
func _check_center_eye() -> void:
	var screen := Vector2i(2, 2)
	await _go(screen, 1, 4, Vector2.UP)
	_expect(
		"canil central: a porta do olho começa fechada",
		_all_open(screen, ChapterMap.Block.EYE_DOOR, false)
	)
	await _hold(&"attack", 2)
	await _frames(20)
	_expect(
		"canil central: a espada não abre o olho",
		_all_open(screen, ChapterMap.Block.EYE_DOOR, false)
	)
	await _throw()
	_expect(
		"canil central: o osso abre o olho e a porta", _all_open(screen, ChapterMap.Block.EYE_DOOR)
	)


## Pátio das tochas: a chama acende só a tocha da boca do corredor, e o osso
## leva o fogo às duas do fundo.
func _check_torches() -> void:
	var screen := Vector2i(2, 1)
	var torches := _in_screen(screen, TimedTorch)
	torches.sort_custom(
		func(a: Node2D, b: Node2D) -> bool: return a.global_position.y > b.global_position.y
	)
	_expect("tochas: três no corredor", torches.size() == 3)
	await _go(screen, 15, 6, Vector2.UP)
	await _fire()
	var mouth: TimedTorch = torches[0]
	var deep := torches.slice(1)
	_expect("tochas: a chama acende a da boca", mouth.lit)
	_expect(
		"tochas: a chama não chega às do fundo",
		not (deep[0] as TimedTorch).lit and not (deep[1] as TimedTorch).lit
	)
	_expect("tochas: a porta segue fechada", _all_open(screen, ChapterMap.Block.TORCH_DOOR, false))
	await _throw()
	_expect(
		"tochas: o osso acende as do fundo",
		(deep[0] as TimedTorch).lit and (deep[1] as TimedTorch).lit
	)
	_expect("tochas: a porta amarela abre", _all_open(screen, ChapterMap.Block.TORCH_DOOR))


## Sala dos cristais: do lado leste, o cristal abre a barreira azul e fecha a
## laranja; do lado oeste, o outro cristal faz o contrário.
func _check_crystals() -> void:
	var screen := Vector2i(1, 1)
	_expect(
		"cristais: azul fechada e laranja aberta no início",
		(
			_all_open(screen, ChapterMap.Block.BARRIER, false)
			and _all_open(screen, ChapterMap.Block.BARRIER_ALT)
		)
	)
	await _go(screen, 15, 5, Vector2.UP)
	await _fire()
	_expect(
		"cristais: a chama para na tocha e não troca o cristal",
		_all_open(screen, ChapterMap.Block.BARRIER, false)
	)
	await _throw()
	_expect(
		"cristais: o osso troca, a azul abre e a laranja fecha",
		(
			_all_open(screen, ChapterMap.Block.BARRIER)
			and _all_open(screen, ChapterMap.Block.BARRIER_ALT, false)
		)
	)
	await _go(screen, 5, 5, Vector2.DOWN)
	await _throw()
	_expect(
		"cristais: o cristal oeste abre a saída laranja",
		(
			_all_open(screen, ChapterMap.Block.BARRIER, false)
			and _all_open(screen, ChapterMap.Block.BARRIER_ALT)
		)
	)


## Jaula do olho: um olho do outro lado do buraco e outro atrás da grade, que
## o bloco pesado abre.
func _check_cage() -> void:
	var screen := Vector2i(3, 1)
	await _go(screen, 17, 4, Vector2.UP)
	await _throw()
	_expect(
		"jaula: um olho só não abre a porta", _all_open(screen, ChapterMap.Block.EYE_DOOR, false)
	)
	await _go(screen, 13, 7, Vector2.LEFT)
	await _hold(&"move_left", 360)
	await _frames(20)
	var gate_open := false
	for gate: Node in _in_screen(screen, SwitchDoor):
		gate_open = (gate as SwitchDoor).open
	_expect("jaula: o bloco no interruptor abre a grade", gate_open)
	await _go(screen, 2, 5, Vector2.DOWN)
	await _throw()
	_expect(
		"jaula: o osso pela grade abre o segundo olho e a porta",
		_all_open(screen, ChapterMap.Block.EYE_DOOR)
	)


## Torre: o cristal atrás da barreira laranja abre a azul do baú.
func _check_tower() -> void:
	var screen := Vector2i(3, 0)
	await _go(screen, 4, 6, Vector2.UP)
	await _fire()
	_expect(
		"torre: a chama não chega ao cristal", _all_open(screen, ChapterMap.Block.BARRIER, false)
	)
	await _throw()
	_expect("torre: o osso abre a barreira azul", _all_open(screen, ChapterMap.Block.BARRIER))


## Espera o cão chegar a um estado, até um limite de quadros.
func _wait_state(dog: GuardDog, state: Boss.State, limit: int) -> bool:
	for _i: int in limit:
		if dog.get("_state") == state:
			return true
		await get_tree().physics_frame
	return false


func _check_boss() -> void:
	var screen := Vector2i(2, 0)
	await _go(screen, 10, 8, Vector2.UP)
	var dogs := _in_screen(screen, GuardDog)
	_expect("cão: está na sala", dogs.size() == 1)
	if dogs.is_empty():
		return
	var dog: GuardDog = dogs[0]
	var full := dog.health
	dog.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	dog.take_hit(1, Vector2.UP, Hit.Kind.BLAST)
	_expect("cão: de pé, espada e bomba não ferem", dog.health == full)
	# O osso de costas: com o cão correndo para baixo, um osso que vem de
	# cima, na mesma direção da corrida, não derruba.
	_expect("cão: agacha para investir", await _wait_state(dog, Boss.State.CHARGE_WINDUP, 180))
	var bone := (load("res://items/boomerang.tscn") as PackedScene).instantiate() as Boomerang
	bone.direction = Vector2.DOWN
	bone.thrower = _player
	_player.get_parent().add_child(bone)
	bone.global_position = dog.global_position + Vector2(0.0, -40.0)
	await _frames(12)
	_expect("cão: o osso de costas não derruba", not dog.is_stunned())
	await _frames(60)
	# Agora de frente: o Giorgino embaixo, virado para cima, joga no aviso.
	await _go(screen, 10, 8, Vector2.UP)
	var stunned := false
	if await _wait_state(dog, Boss.State.CHARGE_WINDUP, 240):
		var direction: Vector2 = dog.get("_charge_direction")
		_expect("cão: investe na direção do Giorgino", direction == Vector2.DOWN)
		await _hold(BONE_BUTTON, 2)
		for _i: int in 90:
			if dog.is_stunned():
				stunned = true
				break
			await get_tree().physics_frame
	_expect("cão: o osso na cara derruba", stunned)
	dog.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("cão: derrubado, a espada fere", dog.health == full - 1)
	dog.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("cão: um golpe por vez", dog.health == full - 1)
	await _frames(GameMath.ticks(dog.stun_time) + 10)
	_expect("cão: levanta depois do tempo", not dog.is_stunned())
