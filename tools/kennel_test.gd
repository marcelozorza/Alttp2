extends PlayTest
## Teste do canil abandonado (world/kennel/kennel_data.gd) e do cão de guarda
## (enemies/guard_dog.gd), rodado pelo Godot sem tela, junto com o teste de
## fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/kennel_test.tscn
##
## Abre o canil, dá o osso ao Giorgino e resolve, pelos botões, o que pede o osso: o
## olho da casa do osso, o cristal da rua, que troca as cercas da dungeon inteira (a
## chama para na tocha da casinha), as tochas (a chama acende só a do canto e o osso leva
## o fogo ao fundo dos corredores), a placa da ilha e os cristais da torre. Depois confere
## o cão de guarda: de pé a espada não fere, o osso de costas não o derruba, o osso na
## cara durante a investida derruba, derrubado a espada fere, levantado o aviso é mais
## curto, e parado em nenhum canto o Giorgino escapa dele. Cada conferência imprime uma
## linha, e a última diz quantas falharam. Não muda nada no projeto.

const KENNEL := "res://world/kennel/kennel_data.gd"
## Botão em que o teste põe o osso. A chama fica no Y, como num jogo novo.
const BONE_BUTTON := &"item_a"
const FIRE_BUTTON := &"item_y"
const FLIGHT_LIMIT := 240
## Primeira casa de cada sala (ROOMS, nos dados).
const STREET := Vector2i(28, 10)
const BONE_HOUSE := Vector2i(48, 34)
const WELL := Vector2i(4, 22)
const TORCHES := Vector2i(0, 8)
const TOWER := Vector2i(48, 8)
const DEN := Vector2i(28, 0)


func _run() -> void:
	await _open_chapter(ChapterData.from_source(load(KENNEL) as Script, 4))
	_expect("o canil abre", _player != null)
	_expect("o Giorgino chega sem o osso", not _player.has_tool(Item.Id.BOOMERANG))
	_player.give_item(Item.Id.BOOMERANG)
	Loadout.assign(FIRE_BUTTON, Item.Id.FIRE)
	Loadout.assign(BONE_BUTTON, Item.Id.BOOMERANG)
	_player.invulnerable = true
	_remove_enemies()
	await _check_eye()
	await _check_street()
	await _check_well()
	await _check_torches()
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


## Se as portas de um tipo, na sala que começa numa casa, estão abertas ou fechadas.
func _doors(corner: Vector2i, kind: ChapterMap.Block, open := true) -> bool:
	return _doors_are(_room_of(corner), kind, open)


## Se as cercas estão no estado do cristal: a azul e a laranja nunca ficam iguais.
func _fences(corner: Vector2i, blue_open: bool) -> bool:
	return (
		_doors(corner, ChapterMap.Block.BARRIER, blue_open)
		and _doors(corner, ChapterMap.Block.BARRIER_ALT, not blue_open)
	)


## Casa do osso: o olho do outro lado do buraco abre a porta do atalho.
func _check_eye() -> void:
	await _go(BONE_HOUSE + Vector2i(14, 4), Vector2.RIGHT)
	var kind := ChapterMap.Block.EYE_DOOR
	_expect("casa do osso: a porta do olho começa fechada", _doors(BONE_HOUSE, kind, false))
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("casa do osso: a espada não abre o olho", _doors(BONE_HOUSE, kind, false))
	await _throw()
	_expect("casa do osso: o osso abre o olho e a porta", _doors(BONE_HOUSE, kind))
	_expect("casa do osso: a porta do olho da rua segue fechada", _doors(STREET, kind, false))


## Rua: a espada bate no cristal da entrada e só o osso alcança o da casinha. Cada golpe
## troca as cercas das outras salas também.
func _check_street() -> void:
	_expect("rua: azul fechada e laranja aberta no início", _fences(STREET, false))
	await _go(STREET + Vector2i(6, 40), Vector2.UP)
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("rua: a espada no cristal abre a azul e fecha a laranja", _fences(STREET, true))
	_expect("rua: o golpe vale para a torre", _fences(TOWER, true))
	await _go(STREET + Vector2i(5, 30), Vector2.UP)
	await _fire()
	_expect("rua: a chama para na tocha da casinha", _fences(STREET, true))
	await _throw()
	_expect("rua: o osso passa por cima da tocha e troca as cercas", _fences(STREET, false))
	_expect("rua: o golpe de longe também vale para a torre", _fences(TOWER, false))


## Poço: o osso liga de longe a placa da ilha, e a grade verde fecha sozinha.
func _check_well() -> void:
	await _go(WELL + Vector2i(9, 5), Vector2.DOWN)
	await _throw()
	_expect("poço: o osso liga a placa da ilha", _doors(WELL, ChapterMap.Block.TIMED_GATE))
	await _frames(300)
	_expect("poço: a grade verde fecha", _doors(WELL, ChapterMap.Block.TIMED_GATE, false))


## Tochas: a chama acende só a do canto, e o osso em brasa leva o fogo às do fundo dos
## dois corredores.
func _check_torches() -> void:
	var kind := ChapterMap.Block.TORCH_DOOR
	var torches := {}
	for torch: TimedTorch in _in_room(_room_of(TORCHES), TimedTorch):
		torches[ChapterMap.cell_of(torch.global_position) - TORCHES] = torch
	_expect("tochas: três nos corredores", torches.size() == 3)
	var corner: TimedTorch = torches[Vector2i(18, 4)]
	var north: TimedTorch = torches[Vector2i(18, 1)]
	var west: TimedTorch = torches[Vector2i(14, 4)]
	await _go(TORCHES + Vector2i(18, 6), Vector2.UP)
	await _fire()
	_expect("tochas: a chama acende a do canto", corner.lit)
	_expect("tochas: a chama não chega às do fundo", not north.lit and not west.lit)
	await _throw()
	_expect("tochas: o osso acende a do norte", north.lit)
	_expect("tochas: a porta segue fechada", _doors(TORCHES, kind, false))
	await _go(TORCHES + Vector2i(20, 4), Vector2.LEFT, 2)
	await _throw()
	_expect("tochas: o osso acende a do oeste e a porta abre", _doors(TORCHES, kind))


## Torre: o olho do alto da rua abre a porta, e o cristal de cada cerca abre a seguinte.
func _check_tower() -> void:
	await _go(STREET + Vector2i(6, 3), Vector2.LEFT)
	await _throw()
	_expect("torre: o olho da rua abre a porta", _doors(STREET, ChapterMap.Block.EYE_DOOR))
	await _go(TOWER + Vector2i(22, 2), Vector2.RIGHT)
	await _throw()
	_expect("torre: o cristal do leste abre a cerca azul", _fences(TOWER, true))
	await _go(TOWER + Vector2i(13, 5), Vector2.UP)
	await _throw()
	_expect("torre: o cristal do meio a fecha de novo", _fences(TOWER, false))


## Espera o cão chegar a um estado, até um limite de quadros.
func _wait_state(dog: GuardDog, state: Boss.State, limit: int) -> bool:
	for _i: int in limit:
		if dog.get("_state") == state:
			return true
		await get_tree().physics_frame
	return false


func _check_boss() -> void:
	var front := DEN + Vector2i(10, 8)
	await _go(front, Vector2.UP)
	var dogs := _in_room(_room_of(DEN), GuardDog)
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
	var bone := Boomerang.new()
	bone.direction = Vector2.DOWN
	bone.thrower = _player
	_player.get_parent().add_child(bone)
	bone.global_position = dog.global_position + Vector2(0.0, -40.0)
	await _frames(12)
	_expect("cão: o osso de costas não derruba", not dog.is_stunned())
	await _frames(60)
	# Agora de frente: o Giorgino embaixo, virado para cima, joga no aviso.
	await _go(front, Vector2.UP)
	var stunned := false
	var warning := 0
	if await _wait_state(dog, Boss.State.CHARGE_WINDUP, 240):
		var direction: Vector2 = dog.get("_charge_direction")
		_expect("cão: investe na direção do Giorgino", direction == Vector2.DOWN)
		warning = dog.call("_state_ticks")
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
	await _wait_state(dog, Boss.State.CHARGE_WINDUP, 240)
	var shorter: int = dog.call("_state_ticks")
	print("  cão: aviso de %d ticks, e depois de cair, %d" % [warning, shorter])
	_expect("cão: depois de cair, avisa por menos tempo", shorter < warning and shorter >= 36)
	await _check_reach(dog)


## Parado de lado, longe da linha em que o cão corre, ou encolhido no vão da porta, o
## Giorgino apanha: o cão trota até a reta dele, e o focinho entra no vão.
func _check_reach(dog: GuardDog) -> void:
	_player.invulnerable = false
	var corner := Vector2(DEN) * TILE
	var spots := {
		"de lado": corner + Vector2(4.5, 7.5) * TILE,
		"no canto": corner + Vector2(1.5, 1.5) * TILE,
		"no vão da porta": corner + Vector2(10.0, 9.9) * TILE,
	}
	for spot: String in spots:
		dog.reset()
		await _place(spots[spot])
		var waited := 0
		while _player.health == _player.max_health and waited < 600:
			waited += 1
			await _frames(1)
		_expect("cão: alcança quem fica parado %s" % spot, _player.health < _player.max_health)
		await _frames(GameMath.ticks(_player.invincibility_time))
	_player.invulnerable = true
