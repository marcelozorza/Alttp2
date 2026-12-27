extends PlayTest
## Teste das orelhas de voo e do buraco (items/ears.gd, world/hole_field.gd),
## rodado pelo Godot sem tela, junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/ears_test.tscn
##
## Abre a bancada tools/bench/ears_bench_data.gd, que não faz parte do jogo.
## Um piloto anda e voa só pelos botões, como o jogador faria: sem o item ele cai no
## buraco, um aperto o leva ao outro lado, outro aperto o faz descer onde estiver, o voo
## acaba sozinho em 4 segundos, com aviso no último, e arremessado no meio do voo o tempo
## espera. Cada conferência imprime uma linha, e a última diz quantas falharam. Não muda
## nada no projeto.

const BENCH := "res://tools/bench/ears_bench_data.gd"
## Botão em que o teste põe as orelhas.
const EARS_BUTTON := &"item_y"
const ARRIVE := 6.0
## Quadros de espera depois de uma queda: a queda e a invencibilidade.
const AFTER_FALL := 90


func _run() -> void:
	Loadout.reset()
	Loadout.assign(EARS_BUTTON, Item.Id.EARS)
	await _open_bench(BENCH)
	_expect("a bancada abre", _player != null)
	_check_logic()
	await _check_fall_without_ears()
	_player.give_item(Item.Id.EARS)
	await _check_no_sword()
	await _check_crossing()
	await _check_landing()
	await _check_time()
	await _check_fall_on_time()
	await _check_knockback()
	await _check_high_ground()
	await _check_enemy_and_bomb()
	await _check_plate_and_ice()
	await _check_gate_edge()
	_check_boss()
	await _finish_checks("ORELHAS")


func _flying() -> bool:
	return _player.belt.is_flying()


## Anda até o alvo. Devolve se o personagem caiu.
func _walk_to(target: Vector2, limit := 300) -> bool:
	for _i: int in limit:
		if _player.global_position.distance_to(target) < ARRIVE or _falling():
			break
		_head_to(target)
		await _frames(1)
	_release_all()
	return _falling()


## Voa até o alvo e desce nele. Devolve se o personagem caiu no caminho.
func _fly_to(target: Vector2) -> bool:
	await _tap([EARS_BUTTON])
	var fell := await _walk_to(target)
	if _flying():
		await _tap([EARS_BUTTON])
		await _frames(REST)
	return fell or _falling()


## Espera a queda acabar e diz se o personagem voltou à casa, com hole_damage
## a menos e invencível.
func _fell_back_to(cell: Vector2i) -> bool:
	for _i: int in Player.FALL_TICKS + 4:
		if not _falling():
			break
		await get_tree().physics_frame
	var back := _player.global_position.distance_to(_center(cell)) < 1.0
	var hurt := _player.health == _player.max_health - _player.hole_damage
	var invincible := _player.is_invincible()
	print(
		(
			"  queda: volta a %s, vida %d"
			% [ChapterMap.cell_of(_player.global_position), _player.health]
		)
	)
	await _frames(AFTER_FALL)
	return back and hurt and invincible


func _check_logic() -> void:
	var data := _bench_data(BENCH)
	var logic := ChapterLogic.new(data)
	var spring := Item.bit(Item.Id.SPRING)
	_expect("lógica: com as orelhas no baú, vence", logic.is_beatable(data.items, spring))
	_expect("lógica: sem as orelhas, o buraco fecha", not logic.is_beatable({}, spring))
	# A guia: estaca ao leste da faixa de buracos da sala 0, com a casa de
	# chão diante dela, onde o puxão deixa o Giorgino.
	var rows: Array = data.rows.duplicate()
	var row: String = rows[5]
	rows[5] = row.substr(0, 13) + "+" + row.substr(14)
	data.rows = rows
	logic = ChapterLogic.new(data)
	var leash := {"A": Item.Id.LEASH}
	_expect("lógica: com a guia e a estaca, vence", logic.is_beatable(leash, spring))
	_expect("lógica: a estaca sem a guia não passa", not logic.is_beatable({}, spring))


func _check_fall_without_ears() -> void:
	await _go(Vector2i(6, 5))
	var fell := await _walk_to(_center(Vector2i(9, 5)), 120)
	_expect("sem as orelhas: cai no buraco", fell)
	_expect("queda: perde vida e volta à última casa firme", await _fell_back_to(Vector2i(7, 5)))


func _check_no_sword() -> void:
	await _go(Vector2i(3, 7))
	await _tap([EARS_BUTTON])
	await _frames(3)
	var flying := _flying() and _player.is_floating()
	await _hold(&"attack", 2)
	var denied := Clock.tick - _player.belt.denied_tick <= 3
	_expect("voando: flutua, e a espada não sai", flying and not _player.sword.is_out())
	_expect("voando: a espada é negada, com som", denied)
	await _tap([EARS_BUTTON])
	_expect("outro aperto: ele desce", not _flying() and not _player.is_floating())


func _check_crossing() -> void:
	await _go(Vector2i(6, 4))
	var start := Clock.tick
	var fell := await _fly_to(_center(Vector2i(13, 4)))
	print("  voo: atravessa em %d ticks" % (Clock.tick - start))
	_expect("um aperto: atravessa 4 casas de buraco", _here() == Vector2i(13, 4) and not fell)
	_expect("um aperto: sem perder vida", _player.health == _player.max_health)


## O segundo aperto em cima do buraco: ele desce ali mesmo.
func _check_landing() -> void:
	await _go(Vector2i(7, 3))
	var fell := await _fly_to(_center(Vector2i(10, 3)))
	_expect("outro aperto em cima do buraco: ele cai", fell)
	_expect("queda do voo: volta à casa firme", await _fell_back_to(Vector2i(7, 3)))


## Parado no ar, o voo dura flight_time, o aviso toma o último segundo, e ele desce sozinho.
func _check_time() -> void:
	await _go(Vector2i(3, 5))
	await _tap([EARS_BUTTON])
	var start := Clock.tick
	var warned := 0
	while _flying():
		warned += int(_player.belt.ears.is_ending())
		await _frames(1)
	var lasted := (Clock.tick - start) / 60.0
	print("  voo: dura %.2f s, com aviso em %.2f s" % [lasted, warned / 60.0])
	_expect("tempo: o voo dura 4 segundos", absf(lasted - 4.0) < 0.1)
	_expect("tempo: o aviso toma o último segundo", absf(warned / 60.0 - 1.0) < 0.1)
	await _frames(REST)
	await _tap([EARS_BUTTON])
	_expect("tempo: de volta ao chão, ele voa de novo na hora", _flying())
	await _tap([EARS_BUTTON])


func _check_fall_on_time() -> void:
	await _go(Vector2i(7, 2))
	await _tap([EARS_BUTTON])
	await _walk_to(_center(Vector2i(10, 2)))
	while _flying():
		await _frames(1)
	await _frames(2)
	_expect("tempo: acabando em cima do buraco, ele cai", _falling())
	await _fell_back_to(Vector2i(7, 2))


## Arremessado por uma batida no meio do voo, sobre o buraco, o Giorgino não controla nada:
## o tempo de voo espera, e ele não cai por ter apanhado.
func _check_knockback() -> void:
	await _go(Vector2i(7, 3))
	await _tap([EARS_BUTTON])
	await _walk_to(_center(Vector2i(9, 3)))
	var left := _player.belt.ears.ticks_left()
	_player.add_impact_velocity(Vector2(260.0, 0.0))
	_expect("arremesso: voando, o golpe arremessa", _player.is_knocked_back())
	while _player.is_knocked_back():
		await _frames(1)
	_expect("arremesso: o tempo de voo espera", left - _player.belt.ears.ticks_left() <= 2)
	var fell := await _walk_to(_center(Vector2i(13, 3)))
	_expect("arremesso: ele segue voando e não cai", _flying() and not fell)
	await _tap([EARS_BUTTON])


func _check_high_ground() -> void:
	var from := Vector2i(25, 2)
	await _go(from)
	var map := _chapter.map
	var fell := await _fly_to(_center(Vector2i(34, 2)))
	var cell := ChapterMap.cell_of(_player.global_position)
	await _frames(50)
	var high := map.height_level(from) == 1 and map.height_level(cell) == 1
	_expect("chão alto: atravessa e chega ao chão alto do outro lado", high and not fell)
	_expect("chão alto: desce lá sem cair", not _falling() and not _flying())


func _check_enemy_and_bomb() -> void:
	await _go(Vector2i(42, 2), Vector2.ZERO, 30)
	var minion: Enemy = _in_chapter(Enemy)[0]
	_player.health = _player.max_health
	minion.global_position = _center(Vector2i(47, 7))
	await _frames(4)
	var bones := 0
	for node: Node in FloorEffects.of(self).get_children():
		if node is BoneDrop:
			bones += 1
	_expect("inimigo: cai no buraco e some sem ossinho", minion.is_dead() and bones == 0)
	var bomb := Bomb.new()
	bomb.position = _center(Vector2i(48, 8))
	_chapter.add_child(bomb)
	await _frames(3)
	_expect("bomba: cai no buraco e some", not is_instance_valid(bomb))


func _check_plate_and_ice() -> void:
	var plates := _in_chapter(TimedPlate)
	var plate: TimedPlate = plates[0] if not plates.is_empty() else null
	await _go(Vector2i(42, 3))
	await _fly_to(_center(Vector2i(48, 3)))
	_expect("placa: voando por cima, não liga", plate != null and not plate.active)
	await _go(Vector2i(48, 2))
	var slid := false
	var target := _center(Vector2i(54, 2))
	await _tap([EARS_BUTTON])
	while _player.global_position.distance_to(target) >= ARRIVE and _flying():
		_head_to(target)
		await _frames(1)
		slid = slid or _player.on_ice
	_release_all()
	_expect("gelo: voando por cima, não escorrega", _flying() and not slid)
	await _tap([EARS_BUTTON])
	await _go(Vector2i(42, 3))
	await _walk_to(_center(Vector2i(46, 3)))
	_expect("placa: andando, liga", plate != null and plate.active)


## Passa a porta verde, cai no buraco que vem logo depois, e ela fecha durante a queda.
func _check_gate_edge() -> void:
	var plate := _in_chapter(TimedPlate)[0] as TimedPlate
	var room := _chapter.rooms.of_point(plate.global_position)
	var gate: MechDoor = _chapter.mechanisms.doors_of(room, ChapterMap.Block.TIMED_GATE)[0]
	await _frames(GameMath.ticks(plate.hold_time))
	plate.press()
	var closing := Clock.tick + GameMath.ticks(plate.hold_time)
	await _go(Vector2i(59, 6))
	await _go(Vector2i(58, 6), Vector2.LEFT)
	_expect("porta na beira: aberta, ele está na passagem", gate.open and _here().x == 58)
	await _frames(closing - Clock.tick - Player.FALL_TICKS / 2)
	_player.global_position = _center(Vector2i(57, 6))
	await _frames(2)
	_expect("porta na beira: volta ao chão antes dela", await _fell_back_to(Vector2i(59, 6)))
	_expect("porta na beira: ela fechou", not gate.open)


func _check_boss() -> void:
	var bosses := _in_chapter(Boss)
	var walled := not bosses.is_empty() and ((bosses[0] as Boss).collision_mask & Layers.HOLE) != 0
	_expect("chefe: o buraco é parede para ele", walled)
