extends Node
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
const TILE := float(ChapterMap.TILE)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Botão em que o teste põe as orelhas.
const EARS_BUTTON := &"item_y"
const SLACK := 2.0
const ARRIVE := 6.0
## Quadros de espera depois de uma queda: a queda e a invencibilidade.
const AFTER_FALL := 90

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	Loadout.reset()
	Loadout.assign(EARS_BUTTON, Item.Id.EARS)
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = ChapterData.from_source(load(BENCH) as Script, ChapterData.TUTORIAL)
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("a bancada abre", _player != null)
	_check_logic()
	await _check_fall_without_ears()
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
	_check_boss()
	print("ORELHAS: %d conferências, %d falhas" % [_checks, _failures])
	Loadout.reset()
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


func _falling() -> bool:
	return _player.get("_state") == Player.State.FALL


func _flying() -> bool:
	var ears: Ears = _player.get("_ears")
	return ears != null and ears.flying


## Centro de uma casa do mapa, em pixels.
func _center(cell: Vector2i) -> Vector2:
	return (Vector2(cell) + Vector2(0.5, 0.5)) * TILE


## Leva o personagem a uma casa, parado, no chão e com a vida cheia.
func _go(cell: Vector2i, frames := 24) -> void:
	_release_all()
	_player.global_position = _center(cell)
	_player.velocity = Vector2.ZERO
	_player.health = _player.max_health
	await _frames(frames)


func _release_all() -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	Input.action_release(EARS_BUTTON)


func _steer(target: Vector2) -> void:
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


## Anda até o alvo sem bater as orelhas. Devolve se o personagem caiu.
func _walk_to(target: Vector2, limit := 200) -> bool:
	return await _fly_to(target, -1, 0, limit)


## Objetos de uma classe na cena do capítulo.
func _find(script: Script, node: Node = _chapter) -> Array:
	var found: Array = []
	for child: Node in node.get_children():
		if is_instance_of(child, script):
			found.append(child)
		found.append_array(_find(script, child))
	return found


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
		_steer(target)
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
	var invincible: bool = _player.get("_invincible_until_tick") > Clock.tick
	print(
		(
			"  queda: volta a %s, vida %d"
			% [ChapterMap.cell_of(_player.global_position), _player.health]
		)
	)
	await _frames(AFTER_FALL)
	return back and hurt and invincible


func _check_logic() -> void:
	var data := ChapterData.from_source(load(BENCH) as Script, ChapterData.TUTORIAL)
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
	var sword: Sword = _player.get("_sword")
	_expect("voando: flutua e a espada não sai", flying and not sword.is_out())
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
		var ears: Ears = _player.get("_ears")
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
		_steer(target)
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


func _check_enemy_and_bomb() -> void:
	await _go(Vector2i(42, 2), 30)
	var minion: Enemy = _find(Enemy)[0]
	_player.health = _player.max_health
	minion.global_position = _center(Vector2i(47, 7))
	await _frames(4)
	var bones := 0
	for node: Node in get_tree().get_first_node_in_group("floor_effects").get_children():
		if node is BoneDrop:
			bones += 1
	_expect("inimigo: cai no buraco e some sem ossinho", minion.is_dead() and bones == 0)
	var bomb := Player.BOMB_SCENE.instantiate() as Bomb
	bomb.position = _center(Vector2i(48, 8))
	_chapter.add_child(bomb)
	await _frames(3)
	_expect("bomba: cai no buraco e some", not is_instance_valid(bomb))


func _check_plate_and_ice() -> void:
	var plates := _find(TimedPlate)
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
		_steer(target)
		await get_tree().physics_frame
		slid = slid or _player.on_ice
	_release_all()
	_expect("gelo: voando por cima, não escorrega", not slid)
	await _frames(50)
	await _go(Vector2i(42, 3))
	await _walk_to(_center(Vector2i(46, 3)))
	_expect("placa: andando, liga", plate != null and plate.active)


func _check_boss() -> void:
	var bosses := _find(Boss)
	var walled := not bosses.is_empty() and ((bosses[0] as Boss).collision_mask & Layers.HOLE) != 0
	_expect("chefe: o buraco é parede para ele", walled)
