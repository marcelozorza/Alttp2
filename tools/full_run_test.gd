extends Node
## Teste do jogo inteiro, do Novo jogo à tela de vitória, rodado pelo Godot
## sem tela:
##
##     godot --headless --path . --import
##     godot --headless --fixed-fps 60 --path . res://tools/full_run_test.tscn
##
## Leva perto de 40 s. Com "sem-inimigos" depois de "--", os inimigos do mundo
## saem do mapa antes de cada caminhada.
##
## Começa pelo botão Novo jogo da tela de título e joga, na ordem, a dungeon de
## teste e os capítulos 1 a 8. Para cada um:
## - No mundo, confere o modo de cada entrada (a da vez aberta, as seguintes
##   trancadas) e anda até ela pelos botões, por um caminho sobre as casas do
##   mundo, com os inimigos do mundo no lugar e o Giorgino perdendo vida de
##   verdade. Quando um inimigo barra o caminho, o Giorgino o golpeia, como o
##   jogador faria. Encosta na entrada vindo do sul e entra.
## - No capítulo, confere a vida e as ferramentas com que chegou: as que os
##   capítulos anteriores deram, que têm de cobrir as ferramentas de chegada
##   dos dados do capítulo (STARTING_TOOLS) e a vida de
##   ChapterData.hearts_before. Imprime a conta da dificuldade (DIFICULDADE).
## - Completa o capítulo. Nos capítulos 4 a 8, segue a rota do piloto
##   automático (tools/route_plans.gd), pelos botões, de baú em baú até a sala
##   do chefe (tools/full_run_driver.gd). Na dungeon de teste e nos capítulos
##   1 a 3, que estão mudando de mapa, usa um atalho: abre cada baú com a
##   espada, encostado nele, como o teste de fumaça faz, e vai à sala do chefe.
##   O chefe cai como no teste de fumaça (a luta de cada chefe novo tem teste
##   próprio). Vai à relíquia (pelos botões, quando há rota) e confere a tela
##   de fim.
## - De volta ao mundo, confere que o capítulo contou, que a entrada dele
##   mostra a relíquia, que a seguinte abriu, que o Giorgino apareceu na
##   entrada com a vida cheia, e que o menu do Select abre e mostra as
##   ferramentas que ele tem.
## No fim, a tela de vitória. Cada conferência imprime "ok" ou "FALHOU", e a
## última linha diz "INTEIRO: N conferências, M falhas". Não muda nada no
## projeto.

const ORDER: Array[int] = [0, 1, 2, 3, 4, 5, 6, 7, 8]
## A partir deste capítulo, o teste segue a rota do piloto automático:
## desde 2026-12-05 todos os capítulos têm rota em tools/route_plans.gd.
const ROUTED_FROM := 1
const TILE := float(ChapterMap.TILE)
const PROBE := Vector2(20.0, 14.0)
const DIRS: Array[Vector2i] = [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
const ARRIVE := 5.0
const DEADZONE := 3.0
const STALL_TICKS := 90
const REPLANS := 8
const SOLID_WORLD := "#~o"
## Capítulo em que o Giorgino cai logo na chegada e sai pela tela de derrota,
## e depois do qual ele cai no mundo e tenta de novo.
const DEFEAT_CHAPTER := 2
const WORLD_DEFEAT_AFTER := 1

var _checks := 0
var _failures := 0
var _driver: Node
var _query := PhysicsShapeQueryParameters2D.new()
var _major_first := false
var _remove_world_enemies := false
## Por caminhada no mundo: vida perdida, inimigos golpeados e ticks.
var _hurt := 0
var _struck := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var shape := RectangleShape2D.new()
	shape.size = PROBE
	_query.shape = shape
	_query.collision_mask = Layers.SCENERY
	_remove_world_enemies = OS.get_cmdline_user_args().has("sem-inimigos")
	_run.call_deferred()


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame


func _joy(button: int) -> void:
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	ev.pressed = true
	Input.parse_input_event(ev)
	await _frames(3)
	var up := InputEventJoypadButton.new()
	up.button_index = button
	up.pressed = false
	Input.parse_input_event(up)
	await _frames(3)


func _check(what: String, passed: bool, detail := "") -> void:
	_checks += 1
	if passed:
		print("ok: %s" % what)
	else:
		_failures += 1
		print("FALHOU: %s %s" % [what, detail])


func _scene() -> Node:
	return get_tree().current_scene


func _button(text: String, root: Node) -> Button:
	var button := root as Button
	if button and button.text == text and button.visible:
		return button
	for child: Node in root.get_children():
		var found := _button(text, child)
		if found:
			return found
	return null


## Espera a cena atual virar a do caminho, até max ticks.
func _wait_scene(path: String, ticks: int) -> bool:
	for _i: int in ticks:
		var scene := _scene()
		if scene and scene.scene_file_path == path and scene.is_node_ready():
			await _frames(10)
			return true
		await _frames(1)
	return false


func _run() -> void:
	var placeholder := Node.new()
	get_tree().root.add_child(placeholder)
	get_tree().current_scene = placeholder
	_driver = (load("res://tools/full_run_driver.gd") as GDScript).new() as Node
	add_child(_driver)
	get_tree().change_scene_to_file(Flow.TITLE_SCENE)
	await _wait_scene(Flow.TITLE_SCENE, 60)
	var new_game := _button("Novo jogo", _scene())
	_check("botão Novo jogo na tela de título", new_game != null)
	if new_game:
		new_game.pressed.emit()
	var in_world := await _wait_scene(Flow.OVERWORLD_SCENE, 60)
	_check("Novo jogo leva ao mundo, jogo contínuo", in_world and Progress.active)
	if in_world:
		_check_world_reach(_scene())
	for number: int in ORDER:
		if not await _visit(number):
			print("INTEIRO: parou no capítulo %d" % number)
			break
	print("INTEIRO: tempo de jogo %s" % GameMath.time_text(Progress.run_ticks))
	print("INTEIRO: %d conferências, %d falhas" % [_checks, _failures])
	get_tree().paused = false
	Loadout.reset()
	get_tree().root.get_node("Music").get("_player").stop()
	for voice: Node in get_tree().root.get_node("Sfx").get_children():
		(voice as AudioStreamPlayer).stop()
	await _frames(10)
	get_tree().quit()


## Do mundo, entra no capítulo, vence e volta. Falso quando não dá para
## seguir.
func _visit(number: int) -> bool:
	print("== capítulo %d" % number)
	var world := _scene()
	_check_entrance_modes(world, number)
	if not await _walk_to_entrance(world, number):
		return false
	var chapter := _scene() as Chapter
	if number == DEFEAT_CHAPTER:
		if not await _check_chapter_defeat(chapter, number):
			return false
		chapter = _scene() as Chapter
	_check_arrival(chapter, number)
	_print_difficulty(chapter, number)
	if number >= ROUTED_FROM:
		var stalls: int = await _driver.call("drive", chapter, number)
		_check("rota do capítulo %d sem travas" % number, stalls == 0, "%d travas" % stalls)
		# O canil, capítulo 4, dá o osso, o primeiro item além dos três botões.
		if number == 4:
			_check_select_hint(chapter.player())
	else:
		await _shortcut(chapter)
	await _beat_bosses(chapter, number)
	if not await _take_relic(chapter, number):
		return false
	return await _leave(chapter, number)


# --- Mundo --------------------------------------------------------------


func _entrances(world: Node) -> Array:
	return world.get("_entrances")


func _entrance(world: Node, number: int) -> DungeonEntrance:
	for entrance: DungeonEntrance in _entrances(world):
		if entrance.chapter == number:
			return entrance
	return null


## A entrada da vez aberta, as vencidas com a relíquia e as seguintes
## trancadas. A dungeon de teste não tranca o capítulo 1.
func _check_entrance_modes(world: Node, number: int) -> void:
	var modes := []
	var expected := []
	for k: int in ORDER:
		var entrance := _entrance(world, k)
		modes.append(entrance.mode if entrance else -1)
		var want := DungeonEntrance.Mode.LOCKED
		if Progress.is_done(k):
			want = DungeonEntrance.Mode.DONE
		elif k <= 1 or Progress.is_done(k - 1):
			want = DungeonEntrance.Mode.OPEN
		expected.append(want)
	_check(
		"modos das entradas antes do capítulo %d: %s" % [number, modes],
		modes == expected,
		"esperado %s" % [expected]
	)
	var own := _entrance(world, number)
	_check(
		"entrada %d aberta" % number,
		own != null and own.mode == DungeonEntrance.Mode.OPEN,
		"modo %s" % (own.mode if own else -1)
	)


## Do início, sem item nenhum, há caminho a pé até a frente de cada entrada e
## até a pedra.
func _check_world_reach(world: Node) -> void:
	var player: Player = world.get("_player")
	var map: ChapterMap = world.get("map")
	var grid := _world_grid(player, map)
	var start := ChapterMap.cell_of(player.global_position)
	var lengths := []
	for number: int in ORDER:
		var entrance := _entrance(world, number)
		if entrance == null:
			lengths.append(-1)
			continue
		var cell := ChapterMap.cell_of(entrance.global_position)
		var targets: Array[Vector2i] = [cell + Vector2i.DOWN, cell + Vector2i(1, 1)]
		lengths.append(_world_plan(grid, start, targets).size())
	_check(
		"mundo: casas a pé do início até cada entrada, 0 a 8: %s" % [lengths],
		not lengths.has(0) and not lengths.has(-1)
	)


func _walk_to_entrance(world: Node, number: int) -> bool:
	var player: Player = world.get("_player")
	var map: ChapterMap = world.get("map")
	var entrance := _entrance(world, number)
	var cell := ChapterMap.cell_of(entrance.global_position)
	var targets: Array[Vector2i] = [cell + Vector2i.DOWN, cell + Vector2i(1, 1)]
	if _remove_world_enemies:
		for node: Node in (world.get("_objects") as Node).get_children():
			if node is Enemy and not (node as Enemy).is_dead():
				node.call("_die")
	_hurt = 0
	_struck = 0
	var start_tick := Clock.tick
	var health := player.health
	var reached := await _world_travel(player, map, targets)
	var ticks := Clock.tick - start_tick
	_check(
		"caminho a pé até a entrada %d" % number,
		reached,
		"Giorgino parou em %s" % ChapterMap.cell_of(player.global_position)
	)
	print(
		(
			"  caminhada: %.1f s de jogo, vida %d -> %d (perdeu %d), %d golpes em inimigos"
			% [ticks / 60.0, health, player.health, _hurt, _struck]
		)
	)
	_check("vivo na entrada %d" % number, not player.is_dead())
	if not reached or player.is_dead():
		return false
	# Encosta na entrada vindo do sul.
	_release_all()
	Input.action_press(&"move_up")
	var entered := false
	for _i: int in 90:
		await _frames(1)
		if _scene() != world:
			entered = true
			break
	Input.action_release(&"move_up")
	entered = entered and await _wait_scene(Flow.CHAPTER_SCENE, 60)
	_check("entrada %d leva ao capítulo" % number, entered and RunSettings.chapter == number)
	return entered


## Casas sólidas do mundo: o mapa e o que a física diz que é sólido.
func _world_grid(player: Player, map: ChapterMap) -> Dictionary:
	var grid := {}
	var space := player.get_world_2d().direct_space_state
	_query.exclude = [player.get_rid()]
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			var character := map.tile(cell)
			var solid := SOLID_WORLD.contains(character) or character.is_valid_int()
			if not solid:
				_query.transform = Transform2D(0.0, _center(cell))
				solid = not space.intersect_shape(_query, 1).is_empty()
			grid[cell] = solid
	return grid


func _world_plan(grid: Dictionary, start: Vector2i, targets: Array[Vector2i]) -> Array[Vector2i]:
	var back := {start: start}
	var queue: Array[Vector2i] = [start]
	var head := 0
	while head < queue.size():
		var cell := queue[head]
		head += 1
		if cell in targets:
			var path: Array[Vector2i] = []
			while cell != start:
				path.push_front(cell)
				cell = back[cell]
			return path
		for dir: Vector2i in DIRS:
			var next := cell + dir
			if not back.has(next) and grid.get(next, true) == false:
				back[next] = cell
				queue.append(next)
	return []


func _world_travel(player: Player, map: ChapterMap, targets: Array[Vector2i]) -> bool:
	var grid := _world_grid(player, map)
	for _attempt: int in REPLANS:
		var here := ChapterMap.cell_of(player.global_position)
		if here in targets:
			return true
		var path := _world_plan(grid, here, targets)
		if path.is_empty():
			print("  sem caminho no mundo de %s até %s" % [here, targets])
			return false
		if await _world_follow(player, path):
			_release_all()
			if ChapterMap.cell_of(player.global_position) in targets:
				return true
		if player.is_dead():
			return false
	return false


## Segue o caminho. Falso quando empaca ou sai dele, para refazer.
func _world_follow(player: Player, path: Array[Vector2i]) -> bool:
	for index: int in path.size():
		var target := _center(path[index])
		var best := INF
		var since := 0
		var last_health := player.health
		while true:
			if player.is_dead():
				_release_all()
				return false
			if player.health < last_health:
				_hurt += last_health - player.health
			last_health = player.health
			var offset := target - player.global_position
			var close := ARRIVE if index < path.size() - 1 else DEADZONE + 1.0
			if offset.length() <= close:
				break
			if offset.length() > TILE * 2.5:
				# Um empurrão de inimigo tirou o Giorgino do caminho.
				_release_all()
				return false
			_steer(offset)
			await _frames(1)
			if offset.length() < best - 0.5:
				best = offset.length()
				since = 0
			else:
				since += 1
				if since % 20 == 0:
					_major_first = not _major_first
					await _strike_blocker(player, offset)
				if since > STALL_TICKS:
					_release_all()
					return false
	return true


## Um inimigo perto, à frente ou barrando o caminho: a espada o tira.
func _strike_blocker(player: Player, offset: Vector2) -> void:
	var target: Enemy = null
	var collision := KinematicCollision2D.new()
	if player.test_move(player.global_transform, offset.normalized() * 4.0, collision):
		target = collision.get_collider() as Enemy
	if target == null:
		for node: Node in (_scene().get("_objects") as Node).get_children():
			var enemy := node as Enemy
			if enemy and not enemy.is_dead():
				if enemy.global_position.distance_to(player.global_position) < TILE * 1.5:
					target = enemy
	if target == null or target.is_dead():
		return
	_release_all()
	for _i: int in 4:
		if target.is_dead():
			break
		player.facing = GameMath.snap_8(target.global_position - player.global_position)
		Input.action_press(&"attack")
		await _frames(3)
		Input.action_release(&"attack")
		_struck += 1
		await _frames(14)


func _steer(offset: Vector2) -> void:
	if absf(offset.x) > DEADZONE and absf(offset.y) > DEADZONE:
		if (absf(offset.x) < absf(offset.y)) != _major_first:
			offset.y = 0.0
		else:
			offset.x = 0.0
	_press(&"move_right", offset.x > DEADZONE)
	_press(&"move_left", offset.x < -DEADZONE)
	_press(&"move_down", offset.y > DEADZONE)
	_press(&"move_up", offset.y < -DEADZONE)


func _press(action: StringName, on: bool) -> void:
	if on and not Input.is_action_pressed(action):
		Input.action_press(action)
	elif not on and Input.is_action_pressed(action):
		Input.action_release(action)


func _release_all() -> void:
	for action: StringName in MOVES:
		Input.action_release(action)
	for action: StringName in Loadout.SLOTS:
		Input.action_release(action)
	Input.action_release(&"attack")


func _center(cell: Vector2i) -> Vector2:
	return (Vector2(cell) + Vector2(0.5, 0.5)) * TILE


# --- Capítulo -----------------------------------------------------------


## Ferramentas como lista de nomes, para o relato.
func _tool_names(bits: int) -> Array[String]:
	var names: Array[String] = []
	for id: int in Item.Id.values():
		if id != Item.Id.NONE and bits & Item.bit(id) != 0:
			names.append(Item.Id.keys()[id])
	return names


func _bits(ids: Array) -> int:
	var bits := 0
	for id: int in ids:
		bits |= Item.bit(id)
	return bits


## Chega com o que os capítulos anteriores deram: as ferramentas de chegada
## dos dados e a vida de ChapterData.hearts_before.
func _check_arrival(chapter: Chapter, number: int) -> void:
	var player := chapter.player()
	var data := chapter.data
	var want := _bits(data.starting_tools)
	if number == ChapterData.TUTORIAL:
		_check("dungeon de teste é treino", Progress.practice)
		_check(
			"dungeon de teste com as ferramentas dela",
			player.tool_bits() == want,
			"%s" % [_tool_names(player.tool_bits())]
		)
		return
	var missing := want & ~player.tool_bits()
	_check(
		"capítulo %d: chega com as ferramentas de chegada dos dados" % number,
		missing == 0,
		"faltam %s" % [_tool_names(missing)]
	)
	var extra := player.tool_bits() & ~want
	if extra != 0:
		print("  a mais que os dados: %s" % [_tool_names(extra)])
	var hearts := ChapterData.hearts_before(number)
	var health := mini(Progress.BASE_HEALTH + hearts * player.heart_bonus, player.max_health_cap)
	_check(
		"capítulo %d: vida %d/%d, a de hearts_before" % [number, player.health, player.max_health],
		player.max_health == health and player.health == player.max_health,
		"esperado %d" % health
	)


## A conta da dificuldade com a vida da chegada: quantos golpes de 1 e de 2
## pontos ele aguenta, os inimigos pelo dano e os chefes.
func _print_difficulty(chapter: Chapter, number: int) -> void:
	var player := chapter.player()
	var by_damage := {}
	var bosses: Array[String] = []
	for node: Node in _all(chapter):
		if node is Enemy and not node is Trail:
			var damage := (node as Enemy).damage
			by_damage[damage] = by_damage.get(damage, 0) + 1
		elif node is Boss:
			bosses.append("%s %d" % [node.name, (node as Boss).max_health])
	var light := ceili(1 * player.damage_scale)
	var heavy := ceili(2 * player.damage_scale)
	print(
		(
			(
				"DIFICULDADE: capítulo %d, vida %d, escala %.1f, golpe de 1 tira %d (aguenta %d),"
				+ " de 2 tira %d (aguenta %d), inimigos por dano %s, chefes %s"
			)
			% [
				number,
				player.max_health,
				player.damage_scale,
				light,
				(player.max_health - 1) / light,
				heavy,
				(player.max_health - 1) / heavy,
				by_damage,
				bosses,
			]
		)
	)


func _all(node: Node) -> Array[Node]:
	var found: Array[Node] = []
	for child: Node in node.get_children():
		found.append(child)
		found.append_array(_all(child))
	return found


## Atalho da dungeon de teste e dos capítulos 1 a 3: cada baú aberto com a
## espada, encostado nele, como no teste de fumaça, e o Giorgino na sala do
## chefe.
func _shortcut(chapter: Chapter) -> void:
	var player := chapter.player()
	player.invulnerable = true
	var opened := 0
	for chest: Chest in chapter.chests():
		player.global_position = chest.global_position + Vector2(0, 28)
		player.velocity = Vector2.ZERO
		await _frames(4)
		chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
		await _frames(4)
		if chest.is_open:
			opened += 1
	_check(
		"atalho: baús abertos %d/%d" % [opened, chapter.chests().size()],
		opened == chapter.chests().size()
	)
	var goal := chapter.map.find(chapter.data.goal)
	var room := chapter.rooms.of_cell(goal)
	player.global_position = _center(_floor_cell(chapter.map, room, goal))
	player.velocity = Vector2.ZERO
	await _frames(20)


## Casa de chão da sala mais perto da casa dada.
func _floor_cell(map: ChapterMap, room: Rect2i, near: Vector2i) -> Vector2i:
	var origin := room.position * ChapterRooms.ROOM_TILES
	var end := room.end * ChapterRooms.ROOM_TILES
	for radius: int in 30:
		for dy: int in range(-radius, radius + 1):
			for dx: int in range(-radius, radius + 1):
				var cell := near + Vector2i(dx, dy)
				var inside := (
					cell.x > origin.x
					and cell.y > origin.y
					and cell.x < end.x - 1
					and cell.y < end.y - 1
				)
				if inside and absi(dy) >= 2 and map.tile(cell) in [".", ":", "^"]:
					return cell
	return near + Vector2i.DOWN * 3


## Os chefes caem como no teste de fumaça: os antigos pelos golpes, os novos,
## que só caem do jeito deles (testes próprios), direto.
func _beat_bosses(chapter: Chapter, number: int) -> void:
	var player := chapter.player()
	player.invulnerable = true
	var bosses: Array[Boss] = []
	for node: Node in _all(chapter):
		if node is Boss:
			bosses.append(node as Boss)
	_check("capítulo %d tem chefe" % number, not bosses.is_empty())
	var goal_room := chapter.rooms.of_cell(chapter.map.find(chapter.data.goal))
	_check(
		"Giorgino na sala do chefe",
		chapter.rooms.of_point(player.global_position) == goal_room,
		"sala %s" % chapter.rooms.of_point(player.global_position)
	)
	var kinds := [
		Hit.Kind.BLAST,
		Hit.Kind.FIRE,
		Hit.Kind.STRONG_FIRE,
		Hit.Kind.SWORD,
		Hit.Kind.SWORD,
		Hit.Kind.BLAST,
	]
	for boss: Boss in bosses:
		var special := (
			boss is GuardDog
			or boss is Scarecrow
			or boss is Gargoyle
			or boss is DrillMole
			or boss is IronKing
		)
		var guard := 0
		while boss.health > 0 and guard < 400 and not special:
			for kind: int in kinds:
				boss.take_hit(1, Vector2.DOWN, kind)
				await _frames(2)
			guard += 1
		if boss.health > 0:
			boss.health = 0
			boss.call("_die")
		await _frames(2)
		print("  chefe %s vencido" % boss.name)


## Vai à relíquia: pelos botões quando o capítulo tem rota, senão encostado.
func _take_relic(chapter: Chapter, number: int) -> bool:
	var relic: Relic = null
	for _i: int in 180:
		await _frames(1)
		for node: Node in _all(chapter):
			if node is Relic:
				relic = node as Relic
		if relic:
			break
	_check("relíquia apareceu no capítulo %d" % number, relic != null)
	if relic == null:
		return false
	var player := chapter.player()
	if number >= ROUTED_FROM:
		var cell := ChapterMap.cell_of(relic.global_position)
		var spots: Array[Vector2i] = [cell]
		for dir: Vector2i in DIRS:
			spots.append(cell + dir)
		var reached: bool = await _driver.call("walk_to", spots)
		_check("relíquia alcançável a pé no capítulo %d" % number, reached)
	player.global_position = relic.global_position
	var end: EndScreen = chapter.get("_end_screen")
	for _i: int in 120:
		await _frames(1)
		if end.visible:
			break
	_check("tela de fim do capítulo %d" % number, end.visible)
	return end.visible


## Tela de fim e volta ao mundo, com as conferências da volta.
func _leave(chapter: Chapter, number: int) -> bool:
	var end: EndScreen = chapter.get("_end_screen")
	var last := number == ORDER[-1]
	var title: String = (end.get("_title") as Label).text
	if last:
		_check(
			"tela de vitória: %s" % title,
			title == "Você venceu as %d dungeons" % ChapterData.count() and Progress.all_done()
		)
	else:
		_check("tela de fim sem vitória: %s" % title, not title.begins_with("Você venceu"))
	_driver.call("forget")
	await _frames(70)
	var back := _button("Voltar ao mundo", end)
	_check("botão Voltar ao mundo", back != null and not back.disabled)
	if back == null:
		return false
	back.pressed.emit()
	if not await _wait_scene(Flow.OVERWORLD_SCENE, 60):
		_check("volta ao mundo", false)
		return false
	var world := _scene()
	var player: Player = world.get("_player")
	var own := _entrance(world, number)
	_check(
		"capítulo %d vencido, entrada com a relíquia" % number,
		Progress.is_done(number) and own.mode == DungeonEntrance.Mode.DONE
	)
	var next := _entrance(world, number + 1)
	if next and number >= 1:
		_check("entrada %d abriu" % (number + 1), next.mode == DungeonEntrance.Mode.OPEN)
	_check(
		"Giorgino na entrada %d" % number,
		player.global_position.distance_to(own.exit_position()) < 1.0
	)
	_check(
		"vida cheia na volta: %d/%d" % [player.health, player.max_health],
		player.health == player.max_health and player.max_health == Progress.max_health
	)
	print("  ferramentas: %s" % [_tool_names(Progress.tools)])
	if number >= 1 and number < ChapterData.count():
		var following := ChapterData.load_number(number + 1)
		var missing := _bits(following.starting_tools) & ~Progress.tools
		_check(
			"leva ao capítulo %d o que os dados dele pedem" % (number + 1),
			missing == 0,
			"faltam %s" % [_tool_names(missing)]
		)
	await _check_item_menu(world, player)
	if number == WORLD_DEFEAT_AFTER:
		return await _check_world_defeat(world, player)
	return true


## Espera a cena atual dar lugar a outra com o caminho, até max ticks.
func _wait_new_scene(old: Node, path: String, ticks: int) -> bool:
	for _i: int in ticks:
		var scene := _scene()
		if scene and scene != old and scene.scene_file_path == path and scene.is_node_ready():
			await _frames(10)
			return true
		await _frames(1)
	return false


## Cai e aperta o primeiro botão com o texto da tela de derrota.
func _fall(scene: Node, player: Player, button_text: String) -> bool:
	player.invulnerable = false
	player.take_hit(999, Vector2.ZERO)
	var defeat: DefeatScreen = scene.get_node("DefeatScreen")
	await _frames(150)
	var button := _button(button_text, defeat)
	_check(
		"tela de derrota com %s" % button_text,
		defeat.visible and button != null and not button.disabled
	)
	if button == null:
		return false
	button.pressed.emit()
	return true


## Derrota no mundo: tentar de novo recarrega o mundo, com o Giorgino na pedra,
## a vida cheia e o progresso de antes.
func _check_world_defeat(world: Node, player: Player) -> bool:
	var done := Progress.chapters_done
	var health := Progress.max_health
	if not await _fall(world, player, "Tentar de novo"):
		return false
	var again := await _wait_new_scene(world, Flow.OVERWORLD_SCENE, 60)
	_check("derrota no mundo: o mundo recomeça", again)
	if not again:
		return false
	var fresh: Player = _scene().get("_player")
	var stone := ChapterMap.NO_CELL
	var map: ChapterMap = _scene().get("map")
	for y: int in map.height:
		for x: int in map.width:
			if map.tile(Vector2i(x, y)) == "S":
				stone = Vector2i(x, y)
	_check(
		"derrota no mundo: na pedra, vida %d/%d, progresso mantido" % [fresh.health, health],
		(
			ChapterMap.cell_of(fresh.global_position) == stone + Vector2i.DOWN
			and fresh.health == health
			and Progress.chapters_done == done
			and not get_tree().paused
		)
	)
	return true


## Derrota no capítulo: sair do capítulo volta ao mundo, na entrada, sem o
## capítulo contar, e a entrada continua aberta. Depois entra de novo.
func _check_chapter_defeat(chapter: Chapter, number: int) -> bool:
	var tools := Progress.tools
	if not await _fall(chapter, chapter.player(), "Sair do capítulo"):
		return false
	var back := await _wait_scene(Flow.OVERWORLD_SCENE, 60)
	_check("derrota no capítulo %d: volta ao mundo" % number, back)
	if not back:
		return false
	var world := _scene()
	var player: Player = world.get("_player")
	var own := _entrance(world, number)
	_check(
		"derrota no capítulo %d: na entrada, aberta, sem contar, vida cheia" % number,
		(
			player.global_position.distance_to(own.exit_position()) < 1.0
			and own.mode == DungeonEntrance.Mode.OPEN
			and not Progress.is_done(number)
			and Progress.tools == tools
			and player.health == player.max_health
			and not get_tree().paused
		)
	)
	return await _walk_to_entrance(world, number)


## O piloto põe cada item no botão pelo código. Com os botões de um jogo
## novo, o osso do canil, o primeiro item além dos três botões, fica fora
## deles, e o HUD lembra do Select.
func _check_select_hint(player: Player) -> void:
	var slots := Loadout.slots.duplicate()
	Loadout.slots = Loadout.DEFAULT.duplicate()
	var hint := Loadout.unseen_item(player.has_tool)
	Loadout.slots = slots
	_check(
		"lembrete do Select para o osso, fora dos botões",
		hint == Item.Id.BOOMERANG,
		"lembra %s" % Item.Id.keys()[hint]
	)


## Select abre o menu de itens, que mostra as ferramentas que ele tem, e
## fecha.
func _check_item_menu(world: Node, player: Player) -> void:
	var menu: ItemMenu = world.get_node("ItemMenu")
	await _frames(4)
	var hint := Loadout.unseen_item(player.has_tool)
	if hint != Item.Id.NONE:
		print("  lembrete do Select no HUD: %s" % Item.Id.keys()[hint])
	await _joy(JOY_BUTTON_BACK)
	_check(
		"lembrete do Select some com o menu aberto",
		Loadout.unseen_item(player.has_tool) == Item.Id.NONE
	)
	var shown := 0
	var owned := 0
	for id: int in Loadout.GRID:
		if menu.call("_owned", id) != Item.Id.NONE:
			shown += 1
		if player.has_tool(id):
			owned += 1
	_check(
		"menu do Select abre com %d itens" % shown,
		menu.visible and get_tree().paused and shown == owned
	)
	await _joy(JOY_BUTTON_BACK)
	_check("menu do Select fecha", not menu.visible and not get_tree().paused)
