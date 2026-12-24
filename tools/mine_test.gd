extends PlayTest
const LEASH_SLOT := &"item_a"
const EARS_SLOT := &"item_y"
const SPRING_SLOT := &"item_x"
const LEASH_LIMIT := 240


func _run() -> void:
	RunSettings.chapter = 7
	var data := ChapterData.load_number(7)
	_check_logic(data)
	var tools: Array = data.starting_tools.duplicate()
	tools.append(Item.Id.LEASH)
	data.starting_tools = tools
	await _open_chapter(data)
	_expect("a mina abre com a guia", _player != null and _player.has_tool(Item.Id.LEASH))
	_player.invulnerable = true
	_remove_enemies()
	Loadout.assign(LEASH_SLOT, Item.Id.LEASH)
	Loadout.assign(EARS_SLOT, Item.Id.EARS)
	Loadout.assign(SPRING_SLOT, Item.Id.SPRING)
	await _check_windy_pit()
	await _check_block()
	await _check_race()
	await _check_leap()
	await _check_stairs()
	await _check_boss()
	await _finish_checks("MINA")


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> int:
	Input.action_press(LEASH_SLOT)
	await _frames(2)
	Input.action_release(LEASH_SLOT)
	if not Leash.is_out(_player):
		return -1
	for frame: int in LEASH_LIMIT:
		if not Leash.is_out(_player):
			return frame
		await _frames(1)
	return -1


func _check_logic(data: ChapterData) -> void:
	var tools := Item.bits(data.starting_tools)
	var logic := ChapterLogic.new(data)
	_expect("lógica do jogo: com a guia no baú, vence", logic.is_beatable(data.items, tools))
	var without: Dictionary = data.items.duplicate()
	without["L"] = Item.Id.HEART
	_expect(
		"lógica do jogo: sem a guia, a mina não é vencível", not logic.is_beatable(without, tools)
	)


## O poço do vento (3,2): o ventilador em (71, 25) sopra para oeste sobre os
## buracos de (67, 26) a (70, 26). Voando com as orelhas, o Giorgino não
## passa. A guia, lançada de (66, 26), o puxa até (71, 26), diante da estaca.
func _check_windy_pit() -> void:
	# No vento, o Giorgino parado é empurrado para oeste: o teste lança logo
	# depois de chegar, como o jogador que segue segurando a direção.
	await _go(Vector2i(66, 26), Vector2.RIGHT, 2)
	var best := _player.global_position.x
	var flew := false
	Input.action_press(&"move_right")
	for beat: int in 8:
		Input.action_press(EARS_SLOT)
		await _frames(2)
		Input.action_release(EARS_SLOT)
		for _i: int in 28:
			best = maxf(best, _player.global_position.x)
			flew = flew or _player.is_floating()
			await _frames(1)
	Input.action_release(&"move_right")
	await _frames(60)
	print("  vento: as orelhas chegaram até x=%.0f" % best)
	_expect(
		"vento: as orelhas voam, mas não atravessam o poço",
		flew and best < _center(Vector2i(68, 26)).x
	)
	await _go(Vector2i(66, 26), Vector2.RIGHT, 2)
	var frames := await _throw()
	print("  vento: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("vento: a guia puxa o Giorgino contra o vento até a estaca", _near(Vector2i(71, 26)))


## O bloco encostado (4,3): o bloco em (98, 34), colado na parede, o
## interruptor em (89, 34) e a grade em (81, 34). A guia o puxa uma casa, e
## aí ele se empurra até o interruptor.
func _check_block() -> void:
	var gate := _chapter.obstacle_at("g") as SwitchDoor
	var block: HeavyBlock = null
	for node: Node in _in_chapter(HeavyBlock):
		if (node as HeavyBlock).global_position.x > 80.0 * TILE:
			block = node
	await _go(Vector2i(93, 34), Vector2.RIGHT)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)
	var cell := ChapterMap.cell_of(block.global_position - Vector2(0.0, HeavyBlock.CENTER_HEIGHT))
	print("  bloco: na casa %s" % cell)
	_expect("bloco: a guia o tira de perto da parede", cell == Vector2i(97, 34))
	await _go(Vector2i(98, 34), Vector2.LEFT)
	Input.action_press(&"move_left")
	for _i: int in 900:
		if block.locked:
			break
		await _frames(1)
	Input.action_release(&"move_left")
	await _frames(30)
	_expect("bloco: empurrado até o interruptor, a grade abre", block.locked and gate.open)


## A corrida (1,2): placa em (35, 27), grade verde em (29, 25), estaca em
## (24, 25). Pisa-se na placa e lança-se a guia de (31, 25).
func _check_race() -> void:
	await _go(Vector2i(35, 27), Vector2.LEFT, 12)
	var door := _chapter.obstacle_at("k") as MechDoor
	_expect("corrida: a placa abre a grade verde", door != null and door.open)
	await _go(Vector2i(31, 25), Vector2.LEFT, 4)
	await _throw()
	_expect("corrida: a guia passa pela grade aberta até a estaca", _near(Vector2i(25, 25)))


## A corrida sem a guia: a mola forte também vence os três buracos. Do outro lado, com
## a grade já fechada, a placa em (24, 27) a abre, e ele volta voando, com o vento a favor.
func _check_leap() -> void:
	var door := _chapter.obstacle_at("k") as MechDoor
	await _go(Vector2i(35, 27), Vector2.LEFT, 12)
	await _go(Vector2i(31, 25), Vector2.LEFT, 4)
	Input.action_press(&"move_left")
	while _player.global_position.x > 29.4 * TILE:
		await _frames(1)
	await _tap([&"move_left", SPRING_SLOT])
	await _hold(&"move_left", 50)
	_expect("corrida: a mola forte passa o poço sem a guia", _here() == Vector2i(25, 25))
	await _go(Vector2i(22, 26), Vector2.LEFT, GameMath.ticks(4.0))
	_expect("corrida: a grade fecha com ele do outro lado", not door.open)
	await _go(Vector2i(24, 27), Vector2.UP, 12)
	_expect("corrida: a placa de lá abre a grade", door.open)
	await _go(Vector2i(25, 25), Vector2.RIGHT, 4)
	await _tap([EARS_SLOT])
	await _hold(&"move_right", 40)
	_expect("corrida: e ele volta para o lado de onde veio", _here().x > 29)


## A escadaria de estacas (0,1): de (9, 17) para oeste até (4, 17), e de
## (2, 13) para leste até (7, 13).
func _check_stairs() -> void:
	await _go(Vector2i(9, 17), Vector2.LEFT, 2)
	await _throw()
	_expect("escadaria: o primeiro puxão chega à ilha", _near(Vector2i(4, 17)))
	await _go(Vector2i(2, 13), Vector2.RIGHT, 2)
	var frames := await _throw()
	print("  escadaria: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("escadaria: o segundo puxão chega ao outro lado", _near(Vector2i(7, 13)))


## A toupeira (2,0): espera ela se agarrar à parede, lança a guia alinhado
## com ela, confere que ela fica tonta no meio da sala e que só então a
## espada fere. Repete até vencer, em no máximo 5 ciclos.
func _check_boss() -> void:
	await _go(Vector2i(49, 7), Vector2.UP, 30)
	var mole := _find(DrillMole) as DrillMole
	_expect("chefe: a toupeira está na sala", mole != null)
	if not mole:
		return
	var cycles := 0
	var immune_checked := false
	while not mole.is_queued_for_deletion() and mole.health > 0 and cycles < 5:
		cycles += 1
		for _i: int in 1200:
			if mole.is_clinging():
				break
			await _frames(1)
		if not mole.is_clinging():
			_expect("chefe: ela se agarra à parede", false)
			return
		var before := mole.health
		if not immune_checked:
			mole.take_hit(3, Vector2.UP)
			_expect("chefe: agarrada, a espada não fere", mole.health == before)
		var spot := mole.global_position
		var floor_point := Vector2(spot.x, mole.arena.position.y + TILE * 1.5)
		var facing := Vector2.UP
		if spot.x < mole.arena.position.x + TILE:
			floor_point = Vector2(mole.arena.position.x + TILE * 1.5, spot.y)
			facing = Vector2.LEFT
		elif spot.x > mole.arena.end.x - TILE:
			floor_point = Vector2(mole.arena.end.x - TILE * 1.5, spot.y)
			facing = Vector2.RIGHT
		await _place(floor_point, facing, 2)
		await _throw()
		for _i: int in 60:
			if mole.is_dizzy():
				break
			await _frames(1)
		_expect("chefe: a guia a arranca da parede e ela fica tonta", mole.is_dizzy())
		if not mole.is_dizzy():
			return
		if not immune_checked:
			_expect("chefe: o Giorgino não sai do lugar", _player.global_position == floor_point)
			immune_checked = true
		await _place(mole.global_position + Vector2(0.0, 30.0), Vector2.UP, 2)
		for _i: int in 12:
			if not mole.is_dizzy():
				break
			Input.action_press(&"attack")
			await _frames(3)
			Input.action_release(&"attack")
			await _frames(9)
		print("  chefe: ciclo %d, vida %d" % [cycles, mole.health])
		_expect("chefe: tonta, a espada fere", mole.health < before)
		await _place(_center(Vector2i(49, 7)), Vector2.UP, 2)
	print("  chefe: vencido em %d ciclos" % cycles)
	_expect("chefe: vencido em 3 a 4 ciclos", mole.health <= 0 and cycles >= 3 and cycles <= 4)
