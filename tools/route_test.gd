extends PilotTest
# gdlint: disable=max-file-lines
## Piloto automático do tutorial e das dungeons 1 a 8, rodado pelo Godot sem tela:
##
##     godot --headless --fixed-fps 60 --path . res://tools/route_test.tscn
##     godot --headless --fixed-fps 60 --path . res://tools/route_test.tscn -- 8
##
## O número depois de "--" escolhe um capítulo só, 0 para o tutorial. Sem ele, joga os nove.
## Dois extras, fora do teste de fumaça: "varredura" procura, no fim de cada
## capítulo, de toda casa de chão um caminho de volta à entrada e lista as
## salas com casas presas (as barreiras do guizo fechadas no fim dão falso
## alarme), e "inimigos" deixa os inimigos no mapa, que o piloto só tira do
## caminho com a espada quando empaca neles (rudimentar: trava por luta, não
## por mapa). E "mortes" derruba o Giorgino depois de cada baú: ele renasce na entrada,
## com a dungeon como ficou, e tem de chegar ao baú seguinte dali, sem teletransporte,
## para provar que a derrota não prende ninguém.
##
## Para cada capítulo, segue a rota de tools/route_plans.gd, de baú em baú até
## a sala do chefe, só pelos botões, como o jogador faria. O caminho entre dois
## pontos sai de uma busca sobre as casas do mapa, com o estado do jogo naquele
## instante (o que é sólido vem da própria física): andar, descer e subir
## degrau com a mola, a escada e a queda entre andares, voar sobre o buraco com
## as orelhas, o voo planado sobre o abismo, o puxão da guia até uma
## estaca e abrir cada bloqueio com a ferramenta dele (bomba, bomba forte,
## chama, chama forte, ventarola, bazuca, lança-chamas, chave e chave grande).
## Os mecanismos de sala (guizo roxo, guizo, tocha, cata-vento, placa, bloco) são
## passos escritos na rota.
##
## Cada trecho da rota imprime uma linha. Quando o Giorgino não chega, o
## trecho sai como "TRAVA" com o lugar e o motivo, o piloto o põe no destino e
## segue, para uma trava não esconder as outras. Os inimigos comuns saem do
## mapa no começo, e os das levas da arena somem ao nascer: o teste procura
## travas do mapa e dos itens, não de luta. O Giorgino não perde vida, mas as
## quedas no buraco contam. A luta com cada chefe fica com o teste próprio da
## dungeon. Depois de cada baú, o piloto procura um caminho de volta à
## entrada e avisa ("AVISO") quando não acha. A barreira do guizo que
## fecha atrás do Giorgino dá um aviso falso, o do baú F do canil, que a
## rota resolve com o frisbee no passo seguinte. A última linha diz quantos
## trechos travaram. Entra em tools/run_smoke_test.sh. Não muda nada no
## projeto.

## Classes de casa para a busca.
enum Cell { SOLID, FLOOR, HOLE, DROP, ABYSS, OBSTACLE, LEDGE }
## Passos de um caminho.
enum Move { WALK, LEDGE_UP, LEDGE_DOWN, FLY, GLIDE, LEASH, OPEN, STAIRS, FALL }

const CHAPTERS: Array[int] = [0, 1, 2, 3, 4, 5, 6, 7, 8]

## Bloqueios que o piloto abre sozinho, com a ferramenta de cada um.
const OPENERS := {
	ChapterMap.Block.CRACKED: [Item.Id.BOMB],
	ChapterMap.Block.BOARDED: [Item.Id.STRONG_BOMB],
	ChapterMap.Block.ICE: [Item.Id.FIRE],
	ChapterMap.Block.THICK_ICE: [Item.Id.STRONG_FIRE],
	ChapterMap.Block.FIRE_WALL: [Item.Id.FAN],
	ChapterMap.Block.IRON_WALL: [Item.Id.FUSION, Item.Id.FIRE, Item.Id.BOMB],
	ChapterMap.Block.ETERNAL_ICE: [Item.Id.FUSION, Item.Id.FIRE, Item.Id.FAN],
	ChapterMap.Block.LOCKED: [],
	ChapterMap.Block.BOSS_DOOR: [Item.Id.BOSS_KEY],
}
const REPLANS := 4
const GLIDE_CELLS := 12
const LEASH_CELLS := 7
## Em chão firme com menos ticks de voo que isto e mais buraco à frente, o piloto pousa e
## voa de novo.
const LOW_FLIGHT := 150
## Ticks entre um aperto das orelhas e outro: com a coleira de fusão, o aperto demora a sair.
const EARS_GAP := 10

var _map: ChapterMap
var _grid := {}
var _windy := {}
## Onde leva cada escada entre andares, pela casa ao pé dela.
var _stairs := {}
## Motivo da última trava, para o relato.
var _why := ""
var _label := ""
var _legs := 0
var _stalls := 0
var _falls := 0
var _total_legs := 0
var _total_stalls := 0
var _ears_tick := -1000
## Com "inimigos" na linha de comando, os inimigos ficam, e o piloto os tira
## do caminho com a espada.
var _keep_enemies := false
## Com "mortes", o Giorgino cai depois de cada baú.
var _dies := false
## Um passo que não conta como trecho.
var _is_rehearsal := false
## Casas em que o piloto empacou nesta caminhada, como a que o vento não deixa alcançar.
var _avoided := {}


func _run() -> void:
	var chosen: Array[int] = CHAPTERS.duplicate()
	for argument: String in OS.get_cmdline_user_args():
		if argument.is_valid_int():
			chosen = [argument.to_int()]
		elif argument == "inimigos":
			_keep_enemies = true
		elif argument == "mortes":
			_dies = true
	for number: int in chosen:
		await _play(number)
	await _finish("ROTA: %d trechos, %d falhas" % [_total_legs, _total_stalls])


## Joga um capítulo pela rota dele.
func _play(number: int) -> void:
	RunSettings.chapter = number
	Loadout.reset()
	await _begin(number)
	_legs = 0
	_stalls = 0
	_falls = 0
	print("== capítulo %d" % number)
	if _dies:
		await _play_dying(number)
	else:
		for step: Array in RoutePlans.route(number):
			await _step(step)
	if OS.get_cmdline_user_args().has("varredura"):
		_sweep()
	print("CAPÍTULO %d: %d trechos, %d travas, %d quedas" % [number, _legs, _stalls, _falls])
	_total_legs += _legs
	_total_stalls += _stalls
	await _close()


## Abre a dungeon, sem ninguém no caminho do piloto.
func _begin(number: int) -> void:
	await _open_chapter(ChapterData.load_number(number))
	# Sem ossinho sorteado: a guia não pode pegar um no lugar da estaca.
	_chapter.bone_drop_chance = 0
	_chapter.bone_drop_sure_health = -1
	_map = _chapter.map
	_find_stairs()
	_player.invulnerable = true
	# Sem corrida: o piloto solta e aperta direções a toda hora.
	_player.sprint.double_tap_window = 0.0
	_query.exclude = [_player.get_rid()]
	if not _keep_enemies:
		_clear_enemies()


## A rota com uma derrota depois de cada baú. Da entrada, o piloto tenta ir direto ao baú
## seguinte. Sem caminho, repete os passos da rota até ali, como o golpe no guizo, que
## a derrota desfaz.
func _play_dying(number: int) -> void:
	var steps: Array = []
	for step: Array in RoutePlans.route(number):
		if step[0] != "chest" and step[0] != "boss":
			steps.append(step)
			continue
		_is_rehearsal = true
		await _step(step)
		for _try: int in 2:
			if _has_done(step):
				break
			for before: Array in steps:
				await _step(before)
			await _step(step)
		_is_rehearsal = false
		_leg("da entrada até %s" % str(step), _has_done(step), _why)
		if step[0] == "chest":
			DungeonState.keep(_chapter)
			await _close()
			await _begin(number)


func _has_done(step: Array) -> bool:
	if step[0] == "chest":
		return _chapter.chests().any(
			func(chest: Chest) -> bool: return chest.location_id == step[1] and chest.is_open
		)
	return _chapter.rooms.boss_alive(_chapter.rooms.current) != null


func _close() -> void:
	_release_all()
	_chapter.queue_free()
	await _frames(10)


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame
		_tick_watch()


## A cada tick: os inimigos de leva somem, as quedas contam.
func _tick_watch() -> void:
	if _keep_enemies or not is_instance_valid(_chapter):
		return
	for actor: Node in _chapter.rooms.actors.get(_chapter.rooms.current, []):
		if is_instance_valid(actor):
			_drop_enemy(actor)


func _clear_enemies() -> void:
	for enemy: Node in _in_chapter(Enemy):
		_drop_enemy(enemy)


func _drop_enemy(node: Node) -> void:
	var enemy := node as Enemy
	if not enemy or enemy is Trail or enemy.is_dead() or not enemy.is_inside_tree():
		return
	if enemy.get_parent() == null:
		return
	enemy.call("_die")


# --- Passos da rota -----------------------------------------------------


## Um passo da rota: [tipo, argumentos...]. Ver tools/route_plans.gd.
func _step(step: Array) -> void:
	var kind: String = step[0]
	_label = "%s %s" % [kind, str(step.slice(1))]
	match kind:
		"chest":
			await _open_chest(step[1])
		"go":
			await _leg_to([step[1]], "ir a %s" % step[1])
		"boss":
			await _reach_boss()
		"throw":
			# O quarto argumento, se houver, encurta a espera: a corrida até a
			# grade verde que o frisbee abriu.
			var wait: int = step[3] if step.size() > 3 else 90
			await _act_at(step[1], step[2], [Item.Id.BOOMERANG], 2, wait)
		"fire":
			await _act_at(step[1], step[2], [Item.Id.FIRE], 2, 50)
		"flame":
			# Chama sem esperar a recarga: as tochas de 4 s não esperam.
			await _act_at(step[1], step[2], [Item.Id.FIRE], 2, 6, false)
			# Uma bola de fogo de cada vez: a próxima só sai depois desta.
			for _i: int in 60:
				if get_tree().get_first_node_in_group("fireballs") == null:
					break
				await _frames(1)
		"bomb":
			await _act_at(step[1], step[2], [Item.Id.BOMB], 2, 110)
		"blow":
			# Com o quinto argumento, sopra andando para lá, contra o vento.
			var against: Vector2i = step[4] if step.size() > 4 else Vector2i.ZERO
			var pause: int = 20 if against else step[3]
			await _act_at(step[1], step[2], [Item.Id.FAN], step[3], pause, true, against)
		"jet":
			var flame := [Item.Id.FUSION, Item.Id.FAN, Item.Id.FIRE]
			await _act_at(step[1], step[2], flame, step[3], 20)
		"leash":
			var pause: int = step[3] if step.size() > 3 else 90
			await _act_at(step[1], step[2], [Item.Id.LEASH], 2, pause)
		"sword":
			await _sword_at(step[1], step[2])
		"push":
			await _push(step[1], step[2], step[3])
		"hold":
			await _hold_toward(step[1], step[2])
		"race":
			var ticks := await _run_through(step[1])
			_leg("corrida em %.1f s" % (ticks / 60.0), ticks < 600, "não chegou ao fim")
		"until":
			await _hold_until(step[1], step[2])
		"wait":
			await _frames(step[1])
		"expect":
			_expect_open(step[1], step[2])
		"cleared":
			_leg("bloqueio %s aberto" % step[1], _chapter.block_cleared(step[1]), "fechado")
		_:
			push_error("Passo de rota desconhecido: %s" % kind)


## Registra o fim de um trecho.
func _leg(what: String, passed: bool, why := "") -> void:
	if _is_rehearsal:
		if not passed:
			print("  ensaio: %s (%s), Giorgino em %s" % [what, why, _here()])
		return
	_legs += 1
	if passed:
		print("ok: %s" % what)
	else:
		_stalls += 1
		print("TRAVA: %s (%s), Giorgino em %s" % [what, why, _here()])


## Abre o baú: chega a uma casa vizinha, vira para ele e golpeia.
func _open_chest(location: String) -> void:
	var chest: Chest = null
	for candidate: Chest in _chapter.chests():
		if candidate.location_id == location:
			chest = candidate
	if not chest:
		_leg("baú %s" % location, false, "não existe")
		return
	var cell := _map.find(location)
	var spots: Array[Vector2i] = []
	for dir: Vector2i in [Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP]:
		spots.append(cell + dir)
	var reached := await _travel(spots)
	if not reached:
		_teleport_near(spots)
	var side := Vector2(cell - _here()).normalized()
	_player.facing = side
	for _try: int in 3:
		await _hold(&"attack", 3)
		await _frames(12)
		if chest.is_open:
			break
	var what := "baú %s (%s)" % [location, Item.Id.keys()[chest.item]]
	if not reached:
		_leg(what, false, _why)
	elif not chest.is_open:
		_leg(what, false, "a espada não abriu")
	else:
		_leg(what, true)
	await _frames(20)
	_check_way_back(location)


## Depois de cada baú, procura um caminho de volta à entrada, sem andar
## por ele: sem caminho, o Giorgino pode ter ficado preso.
func _check_way_back(location: String) -> void:
	var start := _map.find(MapLegend.PLAYER)
	if _plan([start]).is_empty():
		print("  AVISO: do baú %s não há caminho de volta à entrada" % location)


## Varredura: de cada casa de chão do mapa, com tudo o que a rota deu,
## procura o caminho de volta à entrada. Mostra as casas presas, agrupadas.
func _sweep() -> void:
	var start := _map.find(MapLegend.PLAYER)
	var home := _player.global_position
	_player.global_position = _center(start)
	_scan()
	var stuck: Array[Vector2i] = []
	for cell: Vector2i in _grid.keys():
		if _grid[cell] == Cell.FLOOR and cell != start:
			_player.global_position = _center(cell)
			if _plan([start]).is_empty():
				stuck.append(cell)
	_player.global_position = home
	print("  varredura: %d casas sem volta à entrada" % stuck.size())
	var by_room := {}
	for cell: Vector2i in stuck:
		by_room.get_or_add(_chapter.rooms.of_cell(cell), []).append(cell)
	for room: Rect2i in by_room:
		var cells: Array = by_room[room]
		print("    sala %s: %d casas, como %s" % [room, cells.size(), cells[0]])


## Chega à sala do chefe e confere que ele está lá.
func _reach_boss() -> void:
	var goal := _map.find(_chapter.data.goal)
	var room := _chapter.rooms.of_cell(goal)
	var spots: Array[Vector2i] = [goal + Vector2i.LEFT * 2, goal + Vector2i.RIGHT * 2]
	for k: int in range(2, 5):
		spots.append(goal + Vector2i.DOWN * k)
	# A gárgula dorme numa plataforma no meio do poço.
	spots = spots.filter(_map.is_firm)
	var reached := await _travel(spots)
	var inside := _chapter.rooms.of_point(_player.global_position) == room
	_leg("sala do chefe", reached and inside, _why)


## Trecho até uma das casas.
func _leg_to(cells: Array, what: String) -> void:
	var targets: Array[Vector2i] = []
	for cell: Vector2i in cells:
		targets.append(cell)
	var reached := await _travel(targets)
	if not reached:
		_teleport_near(targets)
	_leg(what, reached, _why)


## Vai à casa, vira para a direção e usa o item (ou a combinação) pelo botão,
## segurando-o por hold ticks, e espera wait ticks.
func _act_at(
	cell: Vector2i,
	dir: Vector2i,
	items: Array,
	hold: int,
	wait: int,
	full := true,
	against := Vector2i.ZERO
) -> void:
	var what := "%s em %s para %s" % [_item_names(items), cell, dir]
	var reached := await _travel([cell])
	if not reached:
		_teleport_near([cell])
	await _stop()
	_player.facing = Vector2(dir)
	if against:
		Input.action_press(_action_for(against))
	await _use(items, hold, full)
	if against:
		Input.action_release(_action_for(against))
	await _frames(wait)
	await _settle_tools()
	_leg("%s, Giorgino em %s" % [what, _here()], reached, _why)


func _sword_at(cell: Vector2i, dir: Vector2i) -> void:
	var reached := await _travel([cell])
	if not reached:
		_teleport_near([cell])
	await _stop()
	_player.facing = Vector2(dir)
	await _hold(&"attack", 3)
	await _frames(20)
	_leg("espada em %s para %s" % [cell, dir], reached, _why)


## Empurra para uma direção por ticks, a partir da casa.
func _push(cell: Vector2i, dir: Vector2i, ticks: int) -> void:
	var reached := await _travel([cell])
	if not reached:
		_teleport_near([cell])
	_release_all()
	var action := _action_for(dir)
	await _hold(action, ticks)
	await _frames(10)
	_leg("empurrar de %s para %s" % [cell, dir], reached, _why)


## Segura uma direção por ticks, de onde o Giorgino estiver, sem andar
## antes: no vento, o caminho até uma casa empaca.
func _hold_toward(dir: Vector2i, ticks: int) -> void:
	_release_all()
	for side: Vector2i in [Vector2i(dir.x, 0), Vector2i(0, dir.y)]:
		if side != Vector2i.ZERO:
			Input.action_press(_action_for(side))
	await _frames(ticks)
	_release_all()
	_leg("segurar %s por %d ticks, Giorgino em %s" % [dir, ticks, _here()], true)


## Segura uma direção até a linha ou a coluna da casa: no gelo e no vento, o embalo da
## chegada muda, e o tempo não diz onde ele está.
func _hold_until(cell: Vector2i, dir: Vector2i) -> void:
	_release_all()
	Input.action_press(_action_for(dir))
	var ahead := Vector2(dir)
	for _i: int in 180:
		if (_player.global_position - _center(cell)).dot(ahead) >= 0.0:
			break
		await _frames(1)
	_release_all()
	_leg("segurar %s até %s, Giorgino em %s" % [dir, cell, _here()], true)


## Confere se as portas de mecanismo de um tipo estão abertas na sala da casa.
func _expect_open(cell: Vector2i, kind: ChapterMap.Block) -> void:
	var room := _chapter.rooms.of_cell(cell)
	_leg(
		"portas %s abertas em %s" % [ChapterMap.Block.keys()[kind], room.position],
		_doors_are(room, kind),
		"nenhuma porta, ou alguma fechada"
	)


func _item_names(items: Array) -> String:
	var names: Array[String] = []
	for id: int in items:
		names.append(Item.Id.keys()[id])
	return "+".join(names)


## Aperta os botões dos itens juntos por hold ticks.
func _use(items: Array, hold: int, full := true) -> void:
	var actions: Array[StringName] = []
	for i: int in items.size():
		var id: int = items[i]
		if id == Item.Id.FUSION or id == Item.Id.BOSS_KEY:
			continue
		var action: StringName = Loadout.SLOTS[actions.size()]
		Loadout.assign(action, id)
		actions.append(action)
	await _wait_charges(items, full)
	for action: StringName in actions:
		Input.action_press(action)
	await _frames(hold)
	for action: StringName in actions:
		Input.action_release(action)


## Espera a recarga da chama e da bomba, se o uso pedir. Sem full, basta
## uma carga da chama.
func _wait_charges(items: Array, full := true) -> void:
	for _i: int in 300:
		var loaded := true
		if Item.Id.FIRE in items:
			# A chama sozinha gasta uma carga, e as tochas de tempo não esperam
			# a recarga toda. As combinações gastam várias.
			var fire := _player.belt.max_charges(Item.Id.FIRE) if full and items.size() > 1 else 1
			loaded = _player.belt.charges_left(Item.Id.FIRE) >= fire
		if Item.Id.BOMB in items:
			loaded = loaded and _player.belt.charges_left(Item.Id.BOMB) >= 1
		if loaded:
			return
		await _frames(1)


## Espera o frisbee, a guia e o voo planado voltarem.
func _settle_tools() -> void:
	for _i: int in 240:
		var busy := (
			Leash.is_out(_player)
			or Fusion.is_gliding(_player)
			or get_tree().get_first_node_in_group("boomerangs") != null
			or _falling()
		)
		if not busy:
			return
		await _frames(1)


## Solta tudo e, de um degrau que acabou de descer, espera o chão: no ar nenhum item sai.
func _stop() -> void:
	_release_all()
	await _frames(4)
	for _i: int in 60:
		if not _player.leap.is_airborne():
			break
		await _frames(1)


func _action_for(dir: Vector2i) -> StringName:
	if dir == Vector2i.LEFT:
		return &"move_left"
	if dir == Vector2i.RIGHT:
		return &"move_right"
	if dir == Vector2i.UP:
		return &"move_up"
	return &"move_down"


## Põe o Giorgino na primeira casa livre da lista, depois de uma trava.
func _teleport_near(cells: Array) -> void:
	_release_all()
	if _dies:
		return
	_scan()
	for cell: Vector2i in cells:
		if _grid.get(cell, Cell.SOLID) == Cell.FLOOR:
			_player.global_position = _center(cell)
			_player.velocity = Vector2.ZERO
			return
	if not cells.is_empty():
		_player.global_position = _center(cells[0])
		_player.velocity = Vector2.ZERO


# --- Busca do caminho ---------------------------------------------------


## Lê a classe de cada casa do mapa, com a física de agora.
func _scan() -> void:
	_grid.clear()
	var space := _player.get_world_2d().direct_space_state
	for cell: Vector2i in _map.cells:
		_grid[cell] = _classify(cell, space)
	_scan_wind()


func _find_stairs() -> void:
	_stairs.clear()
	var landings := Stairwells.landings_in(_map)
	for cell: Vector2i in landings:
		_stairs[cell + Vector2i.DOWN] = landings[cell]


## Casas no vento de um ventilador de sala, que o piloto evita.
func _scan_wind() -> void:
	_windy.clear()
	for fan: Vector2i in FanWind.fans_in(_map):
		for cell: Vector2i in FanWind.cells_of(_map, fan):
			if _grid.get(cell, Cell.SOLID) != Cell.SOLID:
				_windy[cell] = true


## Se o vento pega o Giorgino onde ele está. A faixa do vento passa um pouco da casa.
func _feels_wind() -> bool:
	return _in_chapter(Fan).any(func(fan: Fan) -> bool: return fan.reaches(_player.global_position))


func _classify(cell: Vector2i, space: PhysicsDirectSpaceState2D) -> Cell:
	var character := _map.tile(cell)
	var kind := Cell.FLOOR
	var solid := "# " + MapLegend.TORCH
	if solid.contains(character) or _map.railed.has(cell) or ChapterMap.is_location(character):
		kind = Cell.SOLID
	elif character == MapLegend.HOLE:
		kind = Cell.HOLE
	elif character == MapLegend.DROP:
		kind = Cell.DROP
	elif character == MapLegend.ABYSS:
		kind = Cell.ABYSS
	elif ChapterMap.is_slot(character):
		kind = _classify_slot(character, cell)
	else:
		_query.transform = Transform2D(0.0, _center(cell))
		if not space.intersect_shape(_query, 1).is_empty():
			kind = Cell.SOLID
	return kind


func _classify_slot(character: String, cell: Vector2i) -> Cell:
	var block := _map.block_type(character)
	if block == ChapterMap.Block.LEDGE or block == ChapterMap.Block.TALL_LEDGE:
		return Cell.LEDGE
	if _chapter.block_cleared(character, cell):
		return Cell.FLOOR
	if OPENERS.has(block) and _can_open(block):
		return Cell.OBSTACLE
	return Cell.SOLID


func _can_open(block: int) -> bool:
	if block == ChapterMap.Block.LOCKED:
		return _player.keys > 0
	for id: int in OPENERS[block]:
		if not _player.has_tool(id):
			return false
	return true


func _is_tall(cell: Vector2i) -> bool:
	return _map.block_at(cell) == ChapterMap.Block.TALL_LEDGE


## Passos possíveis a partir de uma casa: [casa, custo, Move, direção].
func _moves(cell: Vector2i, flying: bool) -> Array:
	var result: Array = []
	var ears := _player.has_tool(Item.Id.EARS)
	for dir: Vector2i in DIRS:
		var next := cell + dir
		var kind: int = _grid.get(next, Cell.SOLID)
		if kind == Cell.FLOOR:
			result.append([next, 3 if flying else 1, Move.FLY if flying else Move.WALK, dir])
		elif kind in [Cell.HOLE, Cell.DROP] and ears:
			result.append([next, 3, Move.FLY, dir])
		if flying:
			continue
		if kind == Cell.DROP:
			result.append([_landing_under(next), 4, Move.FALL, dir])
		elif kind == Cell.OBSTACLE:
			result.append([next, 12, Move.OPEN, dir])
		elif kind == Cell.LEDGE and dir.x == 0:
			var far := next
			while _grid.get(far, Cell.SOLID) == Cell.LEDGE:
				far += dir
			if _grid.get(far, Cell.SOLID) != Cell.FLOOR:
				continue
			if dir == Vector2i.DOWN:
				result.append([far, 2, Move.LEDGE_DOWN, dir])
			elif _player.has_tool(Item.Id.STRONG_SPRING if _is_tall(next) else Item.Id.SPRING):
				result.append([far, 4, Move.LEDGE_UP, dir])
	if flying:
		if _grid[cell] == Cell.DROP:
			# Parar de voar em cima do buraco leva ao andar de baixo.
			result.append([_landing_under(cell), 4, Move.FALL, Vector2i.ZERO])
		return result
	if _stairs.has(cell):
		result.append([_stairs[cell], 4, Move.STAIRS, Vector2i.UP])
	if _player.has_tool(Item.Id.LEASH):
		for dir: Vector2i in DIRS:
			var landing := _leash_landing(cell, dir)
			if landing != ChapterMap.NO_CELL:
				result.append([landing, 6, Move.LEASH, dir])
	if (
		_player.has_tool(Item.Id.FUSION)
		and _player.has_tool(Item.Id.EARS)
		and _player.has_tool(Item.Id.FAN)
	):
		for dir: Vector2i in DIRS:
			var landing := _glide_landing(cell, dir)
			if landing != ChapterMap.NO_CELL:
				result.append([landing, 8, Move.GLIDE, dir])
	return result


## Casa em que se cai por um buraco que leva ao andar de baixo.
func _landing_under(cell: Vector2i) -> Vector2i:
	return cell + _chapter.data.drops.get(_chapter.rooms.of_cell(cell).position, Vector2i.ZERO)


## Casa em que o puxão da guia deixa o Giorgino, ou NO_CELL. Só vale quando
## passa por cima de algum buraco, com ou sem lanças na beira.
func _leash_landing(cell: Vector2i, dir: Vector2i) -> Vector2i:
	var gap := false
	for k: int in range(1, LEASH_CELLS + 1):
		var next := cell + dir * k
		var kind: int = _grid.get(next, Cell.SOLID)
		if kind == Cell.HOLE or kind == Cell.ABYSS or _map.railed.has(next):
			gap = true
			continue
		if kind == Cell.FLOOR:
			continue
		if _map.tile(next) == MapLegend.STAKE and gap and k >= 2:
			var landing := next - dir
			return landing if _grid.get(landing) == Cell.FLOOR else ChapterMap.NO_CELL
		break
	return ChapterMap.NO_CELL


## Casa em que o voo planado acaba, ou NO_CELL: depois de cruzar buraco ou
## abismo, a primeira casa firme, a até 12 casas. Sem buraco no caminho, não
## vale: andar basta.
func _glide_landing(cell: Vector2i, dir: Vector2i) -> Vector2i:
	var gap := false
	for k: int in range(1, GLIDE_CELLS + 1):
		var next := cell + dir * k
		var kind: int = _grid.get(next, Cell.SOLID)
		if kind == Cell.HOLE or kind == Cell.ABYSS:
			gap = true
		elif kind == Cell.FLOOR and gap:
			return next
		elif kind != Cell.FLOOR:
			break
	return ChapterMap.NO_CELL


## Caminho mais barato até uma das casas: lista de [casa, Move, direção].
func _plan(targets: Array[Vector2i]) -> Array:
	_scan()
	var start := _here()
	var goal := {}
	for target: Vector2i in targets:
		goal[target] = true
	# Estado: casa e se está voando sobre buraco.
	var start_key := [start, false]
	var cost := {start_key: 0}
	var back := {}
	var buckets: Array = [[start_key]]
	var index := 0
	while index < buckets.size():
		var bucket: Array = buckets[index]
		while not bucket.is_empty():
			var key: Array = bucket.pop_back()
			if cost.get(key, 1 << 30) != index:
				continue
			var cell: Vector2i = key[0]
			if goal.has(cell) and not key[1]:
				return _unwind(back, key)
			var flying: bool = key[1]
			for move: Array in _moves(cell, flying):
				var next: Vector2i = move[0]
				if _avoided.has(next):
					continue
				var above_pit: bool = _grid[next] in [Cell.HOLE, Cell.DROP]
				var next_flying: bool = move[2] == Move.FLY and above_pit
				var next_key := [next, next_flying]
				var total: int = index + move[1] + (12 if _windy.has(next) else 0)
				if total < cost.get(next_key, 1 << 30):
					cost[next_key] = total
					back[next_key] = [key, move[2], move[3]]
					while buckets.size() <= total:
						buckets.append([])
					(buckets[total] as Array).append(next_key)
		index += 1
	return []


func _unwind(back: Dictionary, key: Array) -> Array:
	var path: Array = []
	while back.has(key):
		var link: Array = back[key]
		path.push_front([key[0], link[1], link[2]])
		key = link[0]
	return path


# --- Condução -----------------------------------------------------------


## Leva o Giorgino a uma das casas. Refaz o caminho quando ele empaca ou cai.
func _travel(targets: Array[Vector2i]) -> bool:
	_why = ""
	_avoided.clear()
	for _attempt: int in REPLANS:
		if _here() in targets:
			return true
		var path := _plan(targets)
		if path.is_empty():
			# Uma porta de mecanismo pode estar a caminho de abrir.
			await _frames(120)
			path = _plan(targets)
		if path.is_empty():
			_why = "sem caminho de %s" % _here()
			return false
		var done := await _follow(path)
		await _land()
		if done and _here() in targets:
			return true
	if _why.is_empty():
		_why = "empacou"
	return false


## Segue o caminho. Devolve falso quando algo dá errado, para refazer.
func _follow(path: Array) -> bool:
	var i := 0
	while i < path.size():
		var step: Array = path[i]
		var move: int = step[1]
		var dir: Vector2i = step[2]
		var cell: Vector2i = step[0]
		var ok := true
		match move:
			Move.WALK, Move.FLY, Move.LEDGE_DOWN:
				ok = await _walk_to(cell, path, i)
			Move.LEDGE_UP:
				ok = await _ledge_up(cell, dir)
			Move.OPEN:
				ok = await _open(cell, dir)
			Move.GLIDE:
				ok = await _glide(cell, dir)
			Move.LEASH:
				ok = await _leash(cell, dir)
			Move.STAIRS, Move.FALL:
				ok = await _change_floor(cell, dir)
		if not ok:
			return false
		i += 1
	return true


## Anda (ou voa) até o centro da casa, com as orelhas onde o caminho passa por buraco.
func _walk_to(cell: Vector2i, path: Array, index: int) -> bool:
	var target := _center(cell)
	var best := INF
	var since := 0
	while true:
		if _falling():
			_falls += 1
			_why = "caiu no buraco perto de %s" % cell
			print("  queda: perto de %s, trecho %s" % [cell, _label])
			_release_all()
			await _frames(40)
			return false
		var offset := target - _player.global_position
		var close := ARRIVE if index < path.size() - 1 or _player.on_ice else DEADZONE + 1.0
		if offset.length() <= close:
			return true
		# No vento, vale chegar à linha da casa: o vento empurra de lado, e o
		# piloto segura a diagonal contra ele, como o jogador faria.
		var windy := _windy.has(cell) or _feels_wind()
		var step := Vector2(path[index][2])
		var along := absf(offset.dot(step))
		if windy and along <= ARRIVE and index < path.size() - 1 and offset.length() < TILE * 2.0:
			return true
		_mind_flight(path, index)
		if windy:
			_steer_both(offset)
		elif _player.on_ice:
			_steer_both(offset - _slide(path, index))
		else:
			_steer(offset)
		await _frames(1)
		var distance := along if windy else offset.length()
		if distance < best - 0.5:
			best = distance
			since = 0
		else:
			since += 1
			if since % 20 == 0:
				_major_first = not _major_first
				await _strike_blocker(offset)
			if since > STALL_TICKS:
				_why = (
					"empacou indo para %s, em %s, estado %s"
					% [cell, _player.global_position, _player.state]
				)
				_debug_stall(offset)
				_release_all()
				_avoided[cell] = true
				return false
	return false


## Quanto o Giorgino ainda desliza no gelo se virar agora para o outro lado. No meio de
## uma reta e na última casa antes do chão firme, ele só cuida de não sair da linha.
func _slide(path: Array, index: int) -> Vector2:
	var grip := _player.walk_speed / _player.ice_acceleration_time
	var drift := _player.velocity * _player.velocity.length() / (2.0 * grip)
	var step: Vector2i = path[index][2]
	var goes_on: bool = index < path.size() - 1 and path[index + 1][2] == step
	if goes_on or _map.tile(path[index][0]) != MapLegend.ICE:
		drift -= drift.project(Vector2(step))
	return drift


## Um inimigo no caminho, como o rastro no corredor: a espada o tira.
func _strike_blocker(offset: Vector2) -> void:
	var collision := KinematicCollision2D.new()
	if not _player.test_move(_player.global_transform, offset.normalized() * 4.0, collision):
		return
	var enemy := collision.get_collider() as Enemy
	if not enemy or enemy.is_dead():
		return
	_release_all()
	_player.facing = GameMath.snap_4(enemy.global_position - _player.global_position)
	for _i: int in 3:
		await _hold(&"attack", 3)
		await _frames(12)


func _debug_stall(offset: Vector2) -> void:
	var collision := KinematicCollision2D.new()
	var hit := _player.test_move(_player.global_transform, offset.normalized() * 4.0, collision)
	var what: Object = collision.get_collider() if hit else null
	print(
		(
			"  empacou em %s: velocidade %s, direções %s, batendo em %s"
			% [
				_player.global_position / TILE,
				_player.velocity,
				[
					Input.is_action_pressed(&"move_left"),
					Input.is_action_pressed(&"move_right"),
					Input.is_action_pressed(&"move_up"),
					Input.is_action_pressed(&"move_down"),
				],
				what.get_script().resource_path if what and what.get_script() else str(what),
			]
		)
	)


func _steer_both(offset: Vector2) -> void:
	_press(&"move_right", offset.x > DEADZONE)
	_press(&"move_left", offset.x < -DEADZONE)
	_press(&"move_down", offset.y > DEADZONE)
	_press(&"move_up", offset.y < -DEADZONE)


## Voa quando o caminho, daqui a pouco, passa por buraco, e pousa quando ele acaba.
func _mind_flight(path: Array, index: int) -> void:
	const FLOWN := MapLegend.HOLE + MapLegend.DROP
	var slot := Loadout.slot_of(Item.Id.EARS)
	if not slot.is_empty() and Input.is_action_pressed(slot):
		Input.action_release(slot)
		return
	var above := FLOWN.contains(_map.tile(_here()))
	var ahead := false
	for k: int in range(index, mini(index + 2, path.size())):
		if path[k][1] != Move.FALL and FLOWN.contains(_map.tile(path[k][0])):
			ahead = true
	var changes := above or ahead
	if _is_flying():
		changes = not above and (not ahead or _player.belt.ears.ticks_left() < LOW_FLIGHT)
	if not changes or Clock.tick - _ears_tick <= EARS_GAP:
		return
	if slot.is_empty():
		slot = &"item_a"
		Loadout.assign(slot, Item.Id.EARS)
	Input.action_press(slot)
	_ears_tick = Clock.tick


func _is_flying() -> bool:
	return _player.belt.is_flying()


## Aperta as orelhas para descer, onde quer que ele esteja.
func _stop_flying() -> void:
	if _is_flying():
		_release_all()
		await _frames(1)
		await _hold(Loadout.slot_of(Item.Id.EARS), 2)
		await _frames(ceili(_player.belt.ears.lift_height))


## Pousa, se ele está voando.
func _land() -> void:
	_release_all()
	await _stop_flying()
	if _falling():
		_falls += 1
		print("  queda: ao pousar, trecho %s" % _label)
		await _frames(40)


## Sobe o degrau: pula com a mola e segura para cima.
func _ledge_up(cell: Vector2i, dir: Vector2i) -> bool:
	# Fora do meio da casa, a quina da parede ao lado segura o pulo.
	for _i: int in 30:
		var aside := _center(cell).x - _player.global_position.x
		if absf(aside) <= DEADZONE:
			break
		_steer_both(Vector2(aside, 0.0))
		await _frames(1)
	await _stop()
	Loadout.assign(&"item_x", Item.Id.SPRING)
	await _hold(&"item_x", 2)
	Input.action_press(_action_for(dir))
	for _i: int in 50:
		await _frames(1)
		if _here() == cell or _here().y <= cell.y:
			break
	Input.action_release(_action_for(dir))
	await _frames(20)
	if _here().y > cell.y:
		_why = "não subiu o degrau para %s" % cell
		return false
	return true


## Abre o bloqueio da casa vizinha com a ferramenta dele.
func _open(cell: Vector2i, dir: Vector2i) -> bool:
	var character := _map.tile(cell)
	var block := _map.block_type(character)
	await _stop()
	_player.facing = Vector2(dir)
	match block:
		ChapterMap.Block.CRACKED, ChapterMap.Block.BOARDED:
			await _use([Item.Id.BOMB], 2)
			await _frames(110)
		ChapterMap.Block.ICE, ChapterMap.Block.THICK_ICE:
			await _use([Item.Id.FIRE], 2)
			await _frames(60)
		ChapterMap.Block.FIRE_WALL:
			await _use([Item.Id.FAN], 50)
			await _frames(10)
		ChapterMap.Block.IRON_WALL:
			await _use([Item.Id.FIRE, Item.Id.BOMB], 3)
			await _frames(70)
		ChapterMap.Block.ETERNAL_ICE:
			await _use([Item.Id.FIRE, Item.Id.FAN], GameMath.ticks(EternalIce.SCORCH_TIME) + 10)
			await _frames(50)
		ChapterMap.Block.LOCKED, ChapterMap.Block.BOSS_DOOR:
			var action := _action_for(dir)
			await _hold(action, 20)
			await _frames(20)
	if not _chapter.block_cleared(character, cell):
		_why = (
			"o bloqueio %s (%s) em %s não abriu" % [character, ChapterMap.Block.keys()[block], cell]
		)
		return false
	return true


## Entra na escada ou no buraco que leva a outro andar e espera chegar lá.
func _change_floor(cell: Vector2i, dir: Vector2i) -> bool:
	_release_all()
	await _stop_flying()
	var room := _chapter.rooms.of_cell(cell)
	for _i: int in 90:
		for each: Vector2i in DIRS:
			_press(_action_for(each), each == dir and not _falling() and not get_tree().paused)
		await _frames(1)
		if _chapter.rooms.current == room and not get_tree().paused:
			break
	_release_all()
	await _frames(40)
	if _here() != cell:
		_why = "a passagem para %s deixou o Giorgino em %s" % [cell, _here()]
		return false
	return true


func _glide(cell: Vector2i, dir: Vector2i) -> bool:
	# No meio da casa: rente à parede, a quina seguinte prende o voo.
	for _i: int in 12:
		var aside := (
			(_center(_here()) - _player.global_position) * Vector2(absi(dir.y), absi(dir.x))
		)
		if aside.length() <= DEADZONE:
			break
		_steer_both(aside)
		await _frames(1)
	await _stop()
	_player.facing = Vector2(dir)
	await _use([Item.Id.EARS, Item.Id.FAN], 2)
	await _frames(6)
	await _settle_tools()
	await _frames(10)
	if _falling() or _here() != cell:
		_why = "o voo planado para %s acabou em %s" % [cell, _here()]
		if _falling():
			_falls += 1
			await _frames(40)
		return false
	return true


func _leash(cell: Vector2i, dir: Vector2i) -> bool:
	await _stop()
	_player.facing = Vector2(dir)
	await _use([Item.Id.LEASH], 2)
	await _frames(4)
	await _settle_tools()
	await _frames(6)
	if _here() != cell:
		_why = "a guia para %s deixou o Giorgino em %s" % [cell, _here()]
		return false
	return true
