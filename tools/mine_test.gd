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
	await _check_collapse()
	await _check_windy_pit()
	await _check_descent()
	await _check_bottom()
	await _check_block()
	await _check_race()
	await _check_leap()
	await _check_antechamber()
	await _check_boss()
	await _finish_checks("MINA")


## Lança a guia pelo botão e espera ela voltar ou acabar o puxão.
func _throw() -> int:
	await _hold(LEASH_SLOT, 2)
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


## O piso desabado da entrada: o buraco grande cai na galeria das escoras, e o do
## quartinho atrás da parede rachada, na prateleira da chave A. Cair não fere.
func _check_collapse() -> void:
	await _fall(Vector2i(16, 6), Vector2i(16, 18), "entrada: o piso desabado cai na galeria")
	await _fall(Vector2i(23, 1), Vector2i(23, 13), "entrada: o buraco escondido cai na prateleira")


## Solta o Giorgino numa casa de buraco e confere onde ele cai, sem perder vida.
func _fall(from: Vector2i, to: Vector2i, what: String) -> void:
	await _go(from, Vector2.DOWN, 90)
	_expect(what, _here() == to and _player.health == _player.max_health)


## O primeiro patamar do poço: os ventiladores em (46, 26) e (46, 28) sopram para oeste
## sobre os buracos de (42, 27) a (45, 27). Voando com as orelhas, o Giorgino não passa.
## A guia, lançada de (41, 27), o puxa até (47, 27), diante da estaca.
func _check_windy_pit() -> void:
	# No vento, o Giorgino parado é empurrado para oeste: o teste lança logo
	# depois de chegar, como o jogador que segue segurando a direção.
	await _go(Vector2i(41, 27), Vector2.RIGHT, 2)
	var best := _player.global_position.x
	var flew := false
	Input.action_press(&"move_right")
	for beat: int in 8:
		await _hold(EARS_SLOT, 2)
		for _i: int in 28:
			best = maxf(best, _player.global_position.x)
			flew = flew or _player.is_floating()
			await _frames(1)
	Input.action_release(&"move_right")
	await _frames(60)
	print("  vento: as orelhas chegaram até x=%.0f" % best)
	_expect(
		"vento: as orelhas voam, mas não atravessam o poço",
		flew and best < _center(Vector2i(43, 27)).x
	)
	await _go(Vector2i(41, 27), Vector2.RIGHT, 2)
	var frames := await _throw()
	print("  vento: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("vento: a guia puxa o Giorgino contra o vento até a estaca", _near(Vector2i(47, 27)))


## A galeria do bloco: o bloco em (10, 29), na ponta de um píer, com buraco atrás, e o
## interruptor em (15, 29). De (16, 29), a guia o traz uma casa por puxão até travar.
func _check_block() -> void:
	var gate := _chapter.obstacle_at("g") as SwitchDoor
	var block := _find(HeavyBlock) as HeavyBlock
	await _pull_block()
	var cell := ChapterMap.cell_of(block.global_position - Vector2(0.0, HeavyBlock.CENTER_HEIGHT))
	print("  bloco: na casa %s" % cell)
	_expect("bloco: a guia o tira da ponta do píer", cell == Vector2i(11, 29))
	for _i: int in 4:
		_expect("bloco: longe do interruptor, a grade segue fechada", not gate.open)
		await _pull_block()
	_expect("bloco: puxado até o interruptor, a grade abre", block.locked and gate.open)


func _pull_block() -> void:
	await _go(Vector2i(16, 29), Vector2.LEFT)
	await _throw()
	await _frames(HeavyBlock.TUMBLE_TICKS + 10)


## A corrida: placa em (20, 42), grade verde em (13, 44), estaca em (8, 44). Pisa-se na
## placa, corre-se por fora do vento e lança-se a guia de (14, 44).
func _check_race() -> void:
	await _go(Vector2i(20, 42), Vector2.DOWN, 12)
	var door := _chapter.obstacle_at("k") as MechDoor
	_expect("corrida: a placa abre a grade verde", door != null and door.open)
	await _walk(&"move_down", Vector2i(20, 45))
	await _walk(&"move_left", Vector2i(14, 45))
	await _walk(&"move_up", Vector2i(14, 44))
	_player.facing = Vector2.LEFT
	print("  corrida: %s ao chegar à grade" % ("aberta" if door.open else "fechada"))
	await _throw()
	_expect("corrida: a guia passa pela grade aberta até a estaca", _near(Vector2i(9, 44)))


## A corrida sem a guia: a mola forte também vence os três buracos. Do outro lado, com
## a grade já fechada, a placa em (4, 46) a abre, e ele volta voando, com o vento a favor.
func _check_leap() -> void:
	var door := _chapter.obstacle_at("k") as MechDoor
	await _go(Vector2i(20, 42), Vector2.LEFT, 12)
	await _go(Vector2i(14, 44), Vector2.LEFT, 4)
	Input.action_press(&"move_left")
	while _player.global_position.x > 13.4 * TILE:
		await _frames(1)
	await _tap([&"move_left", SPRING_SLOT])
	await _hold(&"move_left", 50)
	_expect("corrida: a mola forte passa o poço sem a guia", _here() == Vector2i(9, 44))
	await _go(Vector2i(5, 48), Vector2.LEFT, GameMath.ticks(4.0))
	_expect("corrida: a grade fecha com ele do outro lado", not door.open)
	await _go(Vector2i(4, 46), Vector2.UP, 12)
	_expect("corrida: a placa de lá abre a grade", door.open)
	await _go(Vector2i(9, 44), Vector2.RIGHT, 4)
	await _tap([EARS_SLOT])
	await _hold(&"move_right", 40)
	_expect("corrida: e ele volta para o lado de onde veio", _here().x >= 13)


## O resto da descida: do primeiro patamar para o sul, de (48, 29) a (48, 34), e do segundo
## para oeste, contra o vento, de (46, 35) a (40, 35).
func _check_descent() -> void:
	await _go(Vector2i(48, 29), Vector2.DOWN, 2)
	await _throw()
	_expect("descida: o puxão para o sul chega ao segundo patamar", _near(Vector2i(48, 34)))
	await _go(Vector2i(46, 35), Vector2.LEFT, 2)
	var frames := await _throw()
	print("  descida: %d ticks com a guia fora, em %s" % [frames, _player.global_position / TILE])
	_expect("descida: o puxão para oeste chega ao último patamar", _near(Vector2i(40, 35)))


## Os dois buracos do último patamar: um cai no fundo do poço, e o outro, no cercado do
## coração. O da ventilação devolve ao segundo patamar.
func _check_bottom() -> void:
	await _fall(Vector2i(38, 36), Vector2i(38, 43), "último patamar: um buraco cai no fundo")
	await _fall(Vector2i(34, 36), Vector2i(34, 43), "último patamar: o outro cai no cercado")
	await _fall(Vector2i(58, 39), Vector2i(52, 36), "ventilação: o buraco devolve ao poço")


## Anda numa direção até o meio da casa.
func _walk(action: StringName, cell: Vector2i) -> void:
	Input.action_press(action)
	for _i: int in 200:
		var way := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		if (_center(cell) - _player.global_position).dot(way) <= 2.0 and way != Vector2.ZERO:
			break
		await _frames(1)
	Input.action_release(action)


## A antessala: a guia puxa da estaca do leste, contra o vento, até a do oeste, e a frente
## da porta do chefe, em (72, 53) e (73, 53), fica livre. Quem cai no buraco volta fora do
## vento, de qualquer lado que tenha caído.
func _check_antechamber() -> void:
	await _go(Vector2i(81, 55), Vector2.LEFT, 2)
	await _throw()
	_expect("antessala: a guia vence o vento até a estaca", _near(Vector2i(75, 55)))
	for x: int in [72, 73]:
		var cell := Vector2i(x, 54)
		_expect("antessala: a porta do chefe tem a frente livre", _chapter.map.is_plain(cell))
	await _check_windy_fall(Vector2i(75, 55), Vector2i(77, 55))
	await _go(Vector2i(83, 57))
	await _walk(&"move_up", Vector2i(83, 55))
	await _check_windy_fall(Vector2i(83, 55), Vector2i(80, 55))


## Anda de uma casa até o buraco, cai e confere que o vento não leva quem voltou.
func _check_windy_fall(from: Vector2i, hole: Vector2i) -> void:
	await _walk(&"move_right" if from.x < hole.x else &"move_left", hole)
	await _frames(90)
	print("  antessala: de %s, quem cai em %s volta em %s" % [from, hole, _here()])
	var back := _player.global_position
	await _frames(60)
	_expect(
		"antessala: a queda devolve o Giorgino fora do vento",
		not _falling() and back.distance_to(_player.global_position) < 1.0
	)


## A toupeira: espera ela se agarrar à parede, lança a guia alinhado
## com ela, confere que ela fica tonta no meio da sala e que só então a
## espada fere. Repete até vencer, em no máximo 5 ciclos.
func _check_boss() -> void:
	await _go(Vector2i(72, 49), Vector2.UP, 30)
	var mole := _find(DrillMole) as DrillMole
	_expect("chefe: a toupeira está na sala", mole != null)
	if not mole:
		return
	await _check_eruption(mole)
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
			await _hold(&"attack", 3)
			await _frames(9)
		print("  chefe: ciclo %d, vida %d" % [cycles, mole.health])
		_expect("chefe: tonta, a espada fere", mole.health < before)
		await _place(_center(Vector2i(72, 49)), Vector2.UP, 2)
	print("  chefe: vencido em %d ciclos" % cycles)
	_expect("chefe: vencido em 3 a 4 ciclos", mole.health <= 0 and cycles >= 3 and cycles <= 4)


## Encostado na parede do sul, sem fosso, o Giorgino também é alcançado pela broca, e o
## tranco da saída solta uma pedra do teto sobre ele.
func _check_eruption(mole: DrillMole) -> void:
	await _place(Vector2(mole.arena.get_center().x + TILE * 3.0, mole.arena.end.y - 8.5))
	_player.invulnerable = false
	for _i: int in 600:
		if mole.get("_phase") == DrillMole.Phase.ERUPT:
			break
		await _frames(1)
	_expect("chefe: a broca alcança quem está na parede", _player.health < _player.max_health)
	var rocks := get_tree().get_nodes_in_group(FallingHazard.GROUP).size()
	_expect("chefe: ao sair do chão, solta uma pedra do teto", rocks == 1)
	_player.invulnerable = true
