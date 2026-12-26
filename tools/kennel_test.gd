extends PlayTest
## Teste do canil abandonado (world/kennel/kennel_data.gd) e do cão de guarda
## (enemies/guard_dog.gd), rodado pelo Godot sem tela, junto com o teste de
## fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/kennel_test.tscn
##
## Abre o canil e confere as jaulas da rua: a cerca fechada prende os inimigos mesmo com o
## Giorgino à vista, a aberta solta, e a que fecha com alguém embaixo espera ele sair.
## Depois, sem inimigos, dá o frisbee ao Giorgino e resolve, pelos botões, o que pede o frisbee:
## o guizo da casa do frisbee, o da rua do meio, que tem uma janela para a rua e outra
## para dentro da jaula (a chama para nas tochas delas), as tochas (a chama acende só a do
## canto e o frisbee leva o fogo ao fundo dos corredores), o do nicho do poço e o das duas
## janelas da torre. Cada golpe troca as cercas da dungeon inteira. Por fim, confere
## o cão de guarda: de pé a espada não fere, o frisbee de costas não o derruba, o frisbee na
## cara durante a investida derruba, derrubado a espada fere, levantado o aviso é mais
## curto, e parado em nenhum canto o Giorgino escapa dele. Cada conferência imprime uma
## linha, e a última diz quantas falharam. Não muda nada no projeto.

const KENNEL := "res://world/kennel/kennel_data.gd"
## Botão em que o teste põe o frisbee. A chama fica no Y, como num jogo novo.
const BONE_BUTTON := &"item_a"
const FIRE_BUTTON := &"item_y"
const SPRING_BUTTON := &"item_x"
const FLIGHT_LIMIT := 240
## Primeira casa de cada sala (ROOMS, nos dados).
const STREET_SOUTH := Vector2i(28, 42)
const STREET_MIDDLE := Vector2i(28, 26)
const STREET_NORTH := Vector2i(28, 10)
## Ticks para a matilha dar a volta pela escadaria.
const WAY_DOWN := 600
const BONE_HOUSE := Vector2i(48, 30)
const WELL := Vector2i(4, 20)
const TORCHES := Vector2i(0, 6)
const TOWER := Vector2i(48, 3)
const DEN := Vector2i(28, 0)


func _run() -> void:
	await _open_chapter(ChapterData.from_source(load(KENNEL) as Script, 4))
	_expect("o canil abre", _player != null)
	_expect("o Giorgino chega sem o frisbee", not _player.has_tool(Item.Id.BOOMERANG))
	_player.invulnerable = true
	await _check_cages()
	_player.give_item(Item.Id.BOOMERANG)
	Loadout.assign(FIRE_BUTTON, Item.Id.FIRE)
	Loadout.assign(BONE_BUTTON, Item.Id.BOOMERANG)
	_remove_enemies()
	await _check_fence_foot()
	await _check_door_bell()
	await _check_street()
	await _check_well()
	await _check_torches()
	await _check_tower()
	await _check_boss()
	await _finish_checks("CANIL")


## Joga o frisbee pelo botão e espera ele voltar à mão.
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


## Se as cercas estão no estado do guizo: a azul e a laranja nunca ficam iguais.
func _fences(corner: Vector2i, blue_open: bool) -> bool:
	return (
		_doors(corner, ChapterMap.Block.BARRIER, blue_open)
		and _doors(corner, ChapterMap.Block.BARRIER_ALT, not blue_open)
	)


## Os inimigos vivos da sala que estão num retângulo dela, em casas.
func _pack(corner: Vector2i, pen: Rect2i) -> Array:
	return _in_room(_room_of(corner), Enemy).filter(
		func(enemy: Enemy) -> bool:
			return pen.has_point(ChapterMap.cell_of(enemy.global_position) - corner)
	)


func _caged(corner: Vector2i, pen: Rect2i) -> int:
	return _pack(corner, pen).size()


## Rua de baixo: com a azul aberta, as baias de cerca laranja prendem a matilha, e o golpe
## no guizo a solta. Rua de cima: quem está na passagem de uma cerca que fecha não fica
## preso nela.
func _check_cages() -> void:
	var west := Rect2i(1, 2, 5, 4)
	var east := Rect2i(14, 2, 5, 4)
	_expect("rua de baixo: azul fechada e laranja aberta no início", _fences(STREET_SOUTH, false))
	_strike_bell(STREET_NORTH)
	await _go(STREET_SOUTH + Vector2i(9, 9), Vector2.UP)
	await _frames(240)
	_expect("jaulas: a cerca laranja fechada prende os três", _held(west, east) == 3)
	await _go(STREET_SOUTH + Vector2i(9, 7), Vector2.UP)
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("jaulas: a espada no guizo troca as cercas", _fences(STREET_SOUTH, false))
	await _go(STREET_SOUTH + Vector2i(9, 4), Vector2.UP)
	await _frames(120)
	_expect("jaulas: a laranja aberta solta a matilha", _held(west, east) == 0)
	var foe: Enemy = _in_room(_room_of(STREET_SOUTH), Enemy)[0]
	foe.global_position = _center(STREET_SOUTH + Vector2i(6, 4))
	_strike_bell(STREET_SOUTH)
	await _frames(180)
	var cell := ChapterMap.cell_of(foe.global_position) - STREET_SOUTH
	_expect("jaulas: quem estava na passagem sai dela", cell.x != 6 or foe.is_queued_for_deletion())
	_expect(
		"jaulas: a cerca fecha depois", _doors(STREET_SOUTH, ChapterMap.Block.BARRIER_ALT, false)
	)
	_strike_bell(STREET_SOUTH)
	await _frames(20)
	await _check_terrace()


## Rua de cima: o golpe no guizo tranca a matilha do leste e solta a do oeste. Solta, a
## do leste não pula o degrau da baia dela: vem pela escadaria, e quem desceu ganha tempo.
## Ela sai assim que o Giorgino chega, e por isso volta à baia na hora do golpe.
func _check_terrace() -> void:
	var west := Rect2i(1, 6, 5, 2)
	var east := Rect2i(14, 6, 5, 2)
	await _go(STREET_NORTH + Vector2i(9, 12), Vector2.UP)
	_expect("rua de cima: a laranja começa aberta", _fences(STREET_NORTH, false))
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("jaulas: o golpe na rua de cima troca as cercas", _fences(STREET_NORTH, true))
	for foe: Enemy in _pack(STREET_NORTH, east):
		foe.reset()
	await _go(STREET_NORTH + Vector2i(9, 7), Vector2.LEFT)
	await _frames(150)
	_expect("jaulas: a matilha do leste fica trancada", _caged(STREET_NORTH, east) == 2)
	_expect("jaulas: a do oeste sai", _caged(STREET_NORTH, west) == 0)
	_strike_bell(STREET_NORTH)
	await _check_way_down(east)
	await _frames(20)


## Com o Giorgino embaixo do degrau, segue a matilha até um deles preparar o bote.
func _check_way_down(pen: Rect2i) -> void:
	var stand := STREET_NORTH + Vector2i(16, 10)
	var face := Rect2i(STREET_NORTH + Vector2i(13, 8), Vector2i(6, 1))
	var pack := _pack(STREET_NORTH, pen)
	var jumped := false
	var ticks := 0
	while ticks < WAY_DOWN and not pack.any(_is_striking):
		await _place(_center(stand), Vector2.UP, 1)
		for foe: Enemy in pack:
			jumped = jumped or face.has_point(ChapterMap.cell_of(foe.global_position))
		ticks += 1
	print("  matilha pela escadaria: %d ticks" % ticks)
	_expect("jaulas: a matilha solta não pula o degrau", not jumped)
	_expect("jaulas: ela vem pela escadaria, com atraso", ticks > 90 and ticks < WAY_DOWN)


## O degrau segue por baixo da cerca: baixa, ela deixa subir com a mola, e erguida barra.
func _check_fence_foot() -> void:
	var blue := STREET_NORTH + Vector2i(5, 9)
	Loadout.assign(SPRING_BUTTON, Item.Id.SPRING)
	_player.give_item(Item.Id.SPRING)
	for _i: int in 2:
		var is_open := _doors(STREET_NORTH, ChapterMap.Block.BARRIER)
		await _go(blue, Vector2.UP)
		await _tap([&"move_up", SPRING_BUTTON], 30)
		await _frames(20)
		var is_up := _here().y < blue.y - 1
		_expect("cerca no degrau: aberta %s, sobe %s" % [is_open, is_up], is_up == is_open)
		await _go(STREET_NORTH + Vector2i(9, 12))
		_strike_bell(STREET_NORTH)
		await _frames(30)


func _is_striking(foe: Enemy) -> bool:
	return foe.get("_state") == Enemy.State.WINDUP


func _held(west: Rect2i, east: Rect2i) -> int:
	return _caged(STREET_SOUTH, west) + _caged(STREET_SOUTH, east)


## Um golpe no guizo de uma sala, sem passar pelos botões.
func _strike_bell(corner: Vector2i) -> void:
	var bell: JingleBell = _in_room(_room_of(corner), JingleBell)[0]
	bell.take_hit(0, Vector2.UP)


## Casa do frisbee: do palco do frisbee, o guizo do outro lado do buraco abre a porta do atalho.
func _check_door_bell() -> void:
	await _go(BONE_HOUSE + Vector2i(11, 3), Vector2.RIGHT)
	var kind := ChapterMap.Block.EYE_DOOR
	_expect("casa do frisbee: a porta do guizo começa fechada", _doors(BONE_HOUSE, kind, false))
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("casa do frisbee: a espada não abre pelo guizo", _doors(BONE_HOUSE, kind, false))
	await _throw()
	_expect("casa do frisbee: o frisbee toca o guizo e abre a porta", _doors(BONE_HOUSE, kind))
	_expect("casa do frisbee: a porta da rua segue fechada", _doors(STREET_NORTH, kind, false))


## Rua do meio: só o frisbee alcança o guizo, pela janela da rua, que abre a jaula, e pela de
## dentro dela, que abre a saída do norte.
func _check_street() -> void:
	var street := STREET_MIDDLE
	_expect("rua do meio: a jaula começa fechada", _fences(street, false))
	_expect("rua do meio: as piras das janelas já nascem acesas", _all_lit(street))
	_expect("torre: as piras das janelas já nascem acesas", _all_lit(TOWER))
	await _go(street + Vector2i(2, 7), Vector2.UP)
	await _fire()
	await _hold(&"attack", 2)
	await _frames(20)
	_expect("rua do meio: a chama e a espada param na tocha", _fences(street, false))
	await _throw()
	_expect("rua do meio: o frisbee passa por cima da tocha e abre a jaula", _fences(street, true))
	_expect("rua do meio: o golpe vale para a torre", _fences(TOWER, true))
	await _go(street + Vector2i(6, 3), Vector2.LEFT)
	await _fire()
	_expect("rua do meio: a chama para na tocha de dentro", _fences(street, true))
	await _throw()
	_expect("rua do meio: o frisbee de dentro da jaula abre a saída dela", _fences(street, false))


## As piras que só guardam uma janela não abrem nada, e por isso ninguém tem de acendê-las.
func _all_lit(corner: Vector2i) -> bool:
	var torches := _in_room(_room_of(corner), TimedTorch)
	return torches.size() == 2 and torches.all(func(one: TimedTorch) -> bool: return one.held)


## Poço: só o frisbee alcança o guizo do nicho, do outro lado do buraco.
func _check_well() -> void:
	await _go(WELL + Vector2i(11, 8), Vector2.UP)
	await _fire()
	_expect("poço: a chama não abre pelo guizo", _doors(WELL, ChapterMap.Block.EYE_DOOR, false))
	await _throw()
	_expect("poço: o frisbee toca o guizo do nicho", _doors(WELL, ChapterMap.Block.EYE_DOOR))


## Tochas: a chama acende só a do canto, e o frisbee em brasa leva o fogo às do fundo dos
## dois corredores.
func _check_torches() -> void:
	var kind := ChapterMap.Block.TORCH_DOOR
	var torches := {}
	for torch: TimedTorch in _in_room(_room_of(TORCHES), TimedTorch):
		torches[ChapterMap.cell_of(torch.global_position) - TORCHES] = torch
	_expect("tochas: três nos corredores", torches.size() == 3)
	var corner: TimedTorch = torches[Vector2i(14, 4)]
	var north: TimedTorch = torches[Vector2i(14, 1)]
	var west: TimedTorch = torches[Vector2i(10, 4)]
	await _go(TORCHES + Vector2i(14, 6), Vector2.UP)
	await _fire()
	_expect("tochas: a chama acende a do canto", corner.lit)
	_expect("tochas: a chama não chega às do fundo", not north.lit and not west.lit)
	await _throw()
	_expect("tochas: o frisbee acende a do norte", north.lit)
	_expect("tochas: a porta segue fechada", _doors(TORCHES, kind, false))
	await _go(TORCHES + Vector2i(16, 4), Vector2.LEFT, 2)
	await _throw()
	_expect("tochas: o frisbee acende a do oeste e a porta abre", _doors(TORCHES, kind))


## Torre: o guizo roxo do alto da rua abre a porta, e o das cercas se acerta pelas duas
## janelas, a do corredor do norte e a do sul.
func _check_tower() -> void:
	await _go(STREET_NORTH + Vector2i(6, 2), Vector2.LEFT)
	await _throw()
	_expect("torre: o guizo da rua abre a porta", _doors(STREET_NORTH, ChapterMap.Block.EYE_DOOR))
	await _go(TOWER + Vector2i(18, 3), Vector2.DOWN)
	await _throw()
	_expect("torre: a janela do norte abre a cerca azul", _fences(TOWER, true))
	await _go(TOWER + Vector2i(18, 9), Vector2.UP)
	await _throw()
	_expect("torre: a janela do sul a fecha de novo", _fences(TOWER, false))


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
	# O frisbee de costas: com o cão correndo para baixo, um disco que vem de
	# cima, na mesma direção da corrida, não derruba.
	_expect("cão: agacha para investir", await _wait_state(dog, Boss.State.CHARGE_WINDUP, 180))
	var bone := Boomerang.new()
	bone.direction = Vector2.DOWN
	bone.thrower = _player
	_player.get_parent().add_child(bone)
	bone.global_position = dog.global_position + Vector2(0.0, -40.0)
	await _frames(12)
	_expect("cão: o frisbee de costas não derruba", not dog.is_stunned())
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
	_expect("cão: o frisbee na cara derruba", stunned)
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
