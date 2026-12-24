extends PlayTest
## Teste das orelhas de voo e do buraco (items/ears.gd, world/hole_field.gd),
## rodado pelo Godot sem tela, junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/ears_test.tscn
##
## Abre a bancada tools/bench/ears_bench_data.gd, que não faz parte do jogo.
## Um piloto anda e bate as orelhas só pelos botões, como o jogador faria:
## sem o item ele cai no buraco, com o ritmo certo atravessa, batendo nas
## bordas da janela atravessa, batendo fora dela cai, e arremessado no meio
## do voo o ritmo espera. Cada conferência imprime uma linha, e a última diz quantas
## falharam. Não muda nada no projeto.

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
	await _check_fire_over_hole()
	_player.give_item(Item.Id.EARS)
	await _check_no_sword()
	await _check_rhythm()
	await _check_early_beat()
	await _check_missed_beat()
	await _check_window_edges()
	await _check_knockback()
	await _check_high_ground()
	await _check_enemy_and_bomb()
	await _check_plate_and_ice()
	await _check_gate_edge()
	_check_boss()
	await _finish_checks("ORELHAS")


func _flying() -> bool:
	var ears: Ears = _player.belt.ears
	return ears != null and ears.flying


## Anda até o alvo sem bater as orelhas. Devolve se o personagem caiu.
func _walk_to(target: Vector2, limit := 200) -> bool:
	return await _fly_to(target, -1, 0, limit)


## Anda até o alvo batendo as orelhas a cada interval ticks: a primeira
## batida no primeiro tick, e early_at, se maior que zero, põe a segunda
## batida nesse tick. Com interval zero, só a primeira batida, e negativo,
## nenhuma. Devolve se o
## personagem caiu no caminho.
func _fly_to(target: Vector2, interval: int, early_at := 0, limit := 300) -> bool:
	var fell := false
	for frame: int in limit:
		if _player.global_position.distance_to(target) < ARRIVE or _falling():
			fell = fell or _falling()
			break
		var beat := interval >= 0 and frame == 0
		beat = beat or (interval > 0 and frame % interval == 0) or frame == early_at
		if beat:
			Input.action_press(EARS_BUTTON)
		elif Input.is_action_pressed(EARS_BUTTON):
			Input.action_release(EARS_BUTTON)
		_head_to(target)
		await get_tree().physics_frame
	_release_all()
	return fell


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
	await _fly_to(_center(Vector2i(4, 7)), 0, 0, 2)
	await _frames(3)
	var flying := _flying() and _player.is_floating()
	Input.action_press(&"attack")
	await _frames(2)
	Input.action_release(&"attack")
	_expect("voando: flutua e a espada não sai", flying and not _player.sword.is_out())
	await _frames(60)
	_expect("sem batida: o voo acaba", not _flying() and not _player.is_floating())


func _check_rhythm() -> void:
	await _go(Vector2i(6, 4))
	var target := _center(Vector2i(13, 4))
	var start := Clock.tick
	var fell := await _fly_to(target, 30)
	print("  ritmo: atravessa em %d ticks" % (Clock.tick - start))
	var across := ChapterMap.cell_of(_player.global_position) == Vector2i(13, 4)
	_expect("ritmo: batendo a cada 30 ticks atravessa 4 casas de buraco", across and not fell)
	_expect("ritmo: sem perder vida", _player.health == _player.max_health)
	await _frames(50)
	_expect("ritmo: o voo acaba em chão firme", not _flying() and not _falling())


func _check_early_beat() -> void:
	await _go(Vector2i(7, 3))
	var fell := await _fly_to(_center(Vector2i(13, 3)), 30, 20)
	_expect("batida cedo: o voo acaba e ele cai", fell)
	_expect("batida cedo: volta à casa firme", await _fell_back_to(Vector2i(7, 3)))


func _check_missed_beat() -> void:
	await _go(Vector2i(7, 2))
	var fell := await _fly_to(_center(Vector2i(13, 2)), 0)
	_expect("sem a segunda batida: cai no fim da janela", fell)
	await _fell_back_to(Vector2i(7, 2))


## As bordas da janela de ritmo (24 e 36 ticks com a janela de 12): batendo
## sempre no começo ou sempre no fim dela, o voo segue.
func _check_window_edges() -> void:
	var ears := Ears.new()
	var early := ears.beat_ticks - ears.window_ticks / 2
	var late := ears.beat_ticks + ears.window_ticks / 2
	ears.free()
	await _go(Vector2i(7, 3))
	var fell := await _fly_to(_center(Vector2i(13, 3)), early)
	_expect("janela: batendo a cada %d ticks, atravessa" % early, not fell)
	await _frames(50)
	await _go(Vector2i(7, 3))
	fell = await _fly_to(_center(Vector2i(13, 3)), late)
	_expect("janela: batendo a cada %d ticks, atravessa" % late, not fell)
	await _frames(50)


## Arremessado por uma batida no meio do voo, sobre o buraco, o Giorgino não
## controla nada: o ritmo espera, e ele não cai por ter apanhado. O piloto bate
## quando o ponto acende, como um jogador olhando para ele.
func _check_knockback() -> void:
	await _go(Vector2i(7, 3))
	var target := _center(Vector2i(13, 3))
	var fell := false
	var knocked := false
	for frame: int in 300:
		if _player.global_position.distance_to(target) < ARRIVE or _falling():
			fell = _falling()
			break
		var ears: Ears = _player.belt.ears
		var beat := frame == 0 or (ears != null and ears.flying and ears.in_window())
		if not knocked and ears != null and ears.flying:
			var since: int = Clock.tick - int(ears.get("_last_flap_tick"))
			if since == ears.beat_ticks - ears.window_ticks / 2 - 2:
				# Logo antes da janela: o arremesso dura mais que a folga dela.
				_player.add_impact_velocity(Vector2(260.0, 0.0))
				knocked = _player.is_knocked_back()
				beat = false
		if beat and not Input.is_action_pressed(EARS_BUTTON):
			Input.action_press(EARS_BUTTON)
		elif Input.is_action_pressed(EARS_BUTTON):
			Input.action_release(EARS_BUTTON)
		_head_to(target)
		await get_tree().physics_frame
	_release_all()
	_expect("arremesso: voando, o golpe arremessa", knocked)
	_expect("arremesso: o ritmo espera e ele não cai", not fell)
	await _frames(50)


func _check_high_ground() -> void:
	var from := Vector2i(25, 2)
	await _go(from)
	var map := _chapter.map
	var fell := await _fly_to(_center(Vector2i(34, 2)), 30)
	var cell := ChapterMap.cell_of(_player.global_position)
	await _frames(50)
	var high := map.height_level(from) == 1 and map.height_level(cell) == 1
	_expect("chão alto: atravessa e chega ao chão alto do outro lado", high and not fell)
	_expect("chão alto: desce lá sem cair", not _falling() and not _flying())


## A bola de fogo passa por cima do buraco, como o osso e a bomba da bazuca. Até 2026-12-24
## ela se apagava na beira, e a lógica contava com ela do outro lado.
func _check_fire_over_hole() -> void:
	var fireball := Fireball.new()
	fireball.shooter = _player
	fireball.position = _center(Vector2i(6, 3))
	_chapter.add_child(fireball)
	var farthest := 0
	while is_instance_valid(fireball) and not fireball.is_queued_for_deletion():
		farthest = ChapterMap.cell_of(fireball.global_position).x
		await get_tree().physics_frame
	_expect("chama: passa por cima do buraco (até a casa %d)" % farthest, farthest > 11)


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
	await _fly_to(_center(Vector2i(48, 3)), 30)
	_expect("placa: voando por cima, não liga", plate != null and not plate.active)
	await _frames(50)
	await _go(Vector2i(48, 2))
	var slid := false
	var target := _center(Vector2i(54, 2))
	for frame: int in 120:
		if _player.global_position.distance_to(target) < ARRIVE:
			break
		if frame % 30 == 0:
			Input.action_press(EARS_BUTTON)
		else:
			Input.action_release(EARS_BUTTON)
		_head_to(target)
		await get_tree().physics_frame
		slid = slid or _player.on_ice
	_release_all()
	_expect("gelo: voando por cima, não escorrega", not slid)
	await _frames(50)
	await _go(Vector2i(42, 3))
	await _walk_to(_center(Vector2i(46, 3)))
	_expect("placa: andando, liga", plate != null and plate.active)


## Passa a porta verde, cai no buraco que vem logo depois, e ela fecha durante a queda.
func _check_gate_edge() -> void:
	var plate := _in_chapter(TimedPlate)[0] as TimedPlate
	var gate := _in_chapter(MechDoor)[0] as MechDoor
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
