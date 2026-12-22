extends PlayTest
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
## Botão em que o teste põe o osso. A chama fica no Y, como num jogo novo.
const BONE_BUTTON := &"item_a"
const FIRE_BUTTON := &"item_y"
const FLIGHT_LIMIT := 240


func _run() -> void:
	await _open_chapter(ChapterData.from_source(load(KENNEL) as Script, 4))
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
	await _finish_checks("CANIL")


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


## Canil central: o olho do outro lado do buraco abre a porta norte.
func _check_center_eye() -> void:
	var screen := Vector2i(2, 2)
	await _place(_spot(screen, Vector2(0, 3)), Vector2.UP)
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
	await _place(_spot(screen, Vector2(14, 5)), Vector2.UP)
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
	await _place(_spot(screen, Vector2(14, 4)), Vector2.UP)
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
	await _place(_spot(screen, Vector2(4, 4)), Vector2.DOWN)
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
	await _place(_spot(screen, Vector2(16, 3)), Vector2.UP)
	await _throw()
	_expect(
		"jaula: um olho só não abre a porta", _all_open(screen, ChapterMap.Block.EYE_DOOR, false)
	)
	await _place(_spot(screen, Vector2(12, 6)), Vector2.LEFT)
	await _hold(&"move_left", 360)
	await _frames(20)
	var gate_open := false
	for gate: Node in _in_screen(screen, SwitchDoor):
		gate_open = (gate as SwitchDoor).open
	_expect("jaula: o bloco no interruptor abre a grade", gate_open)
	await _place(_spot(screen, Vector2(1, 4)), Vector2.DOWN)
	await _throw()
	_expect(
		"jaula: o osso pela grade abre o segundo olho e a porta",
		_all_open(screen, ChapterMap.Block.EYE_DOOR)
	)


## Torre: o cristal atrás da barreira laranja abre a azul do baú.
func _check_tower() -> void:
	var screen := Vector2i(3, 0)
	await _place(_spot(screen, Vector2(3, 5)), Vector2.UP)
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
	await _place(_spot(screen, Vector2(9, 7)), Vector2.UP)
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
	await _place(_spot(screen, Vector2(9, 7)), Vector2.UP)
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
