extends PlayTest
## Sair de uma dungeon e voltar, e cair nela e tentar de novo, rodado pelo Godot sem
## tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/return_test.tscn
##
## "Tudo fica como deixei" (Marcelo, 2026-11-13). Numa semente, em cada dungeon, resolve
## metade do que há nela, sai para o mundo, volta e compara com o que ficou. Depois
## resolve o resto, vence o chefe e compara outra vez. No modo original, em cada dungeon, a
## derrota no meio dela e no chefe, salvar lá dentro, fechar e continuar, e sair pela
## porta, pela pausa e pela derrota, passar por outra dungeon e voltar: tudo fica. A vencida
## também fica, sem o chefe, e a vencida num jogo mais velho volta com os portões abertos. O
## recomeço do zero, guardado em DungeonState.starts_over, também é conferido: no modo
## original volta ao que era ao entrar, e na semente, ao que era ao salvar ou ao começo.

const SEED := 4242
## Quadros até a cena seguinte entrar e até o que foi resolvido assentar.
const CHANGE := 12
const SETTLE := 20
## Quadros da queda à tela de derrota.
const DEFEAT := 80
## Mortes seguidas que esvaziam uma arena de várias levas.
const WAVES := 8
## As cercas que o guizo troca.
const BARRIERS: Array[ChapterMap.Block] = [ChapterMap.Block.BARRIER, ChapterMap.Block.BARRIER_ALT]


func _run() -> void:
	# A primeira troca de cena não pode levar o próprio teste embora.
	get_tree().current_scene = null
	Progress.start_seed(SEED)
	for number: int in range(1, ChapterData.count() + 1):
		await _enter(number)
		var fresh := _portrait()
		await _solve(2)
		await _come_back("metade", fresh)
		await _solve(1)
		_expect("%s: não sobra nada por resolver" % _name(), _unsolved().is_empty())
		Progress.record_chapter(number, _player, _chapter.chests())
		await _come_back("tudo", fresh)
		_expect("%s: o chefe vencido não volta" % _name(), _in_chapter(Boss).is_empty())
		await _check_cleared_room()
	await _check_defeat()
	await _check_old_seed()
	await _check_old_map()
	for number: int in range(ChapterData.TUTORIAL, ChapterData.count() + 1):
		# O tutorial se joga avulso, a partir do menu.
		await _check_kept_defeat(number, number != ChapterData.TUTORIAL)
	await _check_seed_kept_defeat()
	await _finish_checks("VOLTA")


func _name() -> String:
	return "dungeon %d" % _chapter.data.number


# --- Entrar e sair --------------------------------------------------------


func _enter(number: int) -> void:
	RunSettings.chapter = number
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player()
	_player.invulnerable = true


## Uma partida nova, a partir do mundo: a dungeon de onde se sai ainda é gravada
## na partida anterior.
func _begin(seed_value: int) -> void:
	await _leave()
	Progress.start_seed(seed_value)


func _leave() -> void:
	await _settle()
	Flow.leave_chapter(get_tree())
	await _frames(CHANGE)


## Sai para o mundo, volta e compara a dungeon com o que era. fresh é ela intocada.
func _come_back(what: String, fresh: Dictionary) -> void:
	await _settle()
	var before := _portrait()
	await _leave()
	_hush()
	await _enter(_chapter_number())
	_expect("%s, %s: volta sem barulho" % [_name(), what], not _noisy())
	_compare_kept("%s, %s" % [_name(), what], before, fresh)


func _chapter_number() -> int:
	return RunSettings.chapter


# --- Resolver -------------------------------------------------------------


## Resolve uma de cada tantas coisas da dungeon, como o golpe certo faria.
func _solve(each: int) -> void:
	for chest: Chest in _some(_chapter.chests(), each):
		chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	for crate: BoneCrate in _some(_chapter.crates(), each):
		crate.take_hit(1, Vector2.UP)
	for block: Node in _some(_blocks(), each):
		if _is_gone(block):
			continue
		if block is LockedDoor:
			block.call("_try_open", _player, Clock.tick)
		else:
			block.call("_clear")
	for bell: JingleBell in _some(_in_chapter(JingleBell), each):
		bell.take_hit(1, Vector2.UP)
	for block: HeavyBlock in _some(_in_chapter(HeavyBlock), each):
		var room := _chapter.rooms.of_point(block.global_position)
		var switch: FloorSwitch = _chapter.gates.room_switches[room][0]
		block.global_position = switch.global_position + FloorSwitch.BLOCK_OFFSET
	var triggers := _some(_in_chapter(RoomTrigger), each)
	for _tick: int in GameMath.ticks(Pinwheel.SPIN_TIME) + 1:
		for trigger: RoomTrigger in triggers:
			if trigger is Pinwheel:
				(trigger as Pinwheel).blow(Vector2.RIGHT)
		await _frames(1)
	for trigger: RoomTrigger in triggers:
		if trigger is TimedTorch:
			(trigger as TimedTorch).take_hit(1, Vector2.UP, Hit.Kind.FIRE)
		elif trigger is DoorBell:
			(trigger as DoorBell).take_hit(1, Vector2.UP)
	for room: Rect2i in _some(_guarded_rooms(), each):
		await _clear_room(room)
	await _settle()


func _some(list: Array, each: int) -> Array:
	return range(0, list.size(), each).map(func(i: int) -> Variant: return list[i])


## O que um golpe ou uma chave tira do caminho.
func _blocks() -> Array:
	return _chapter.get_node("Obstacles").get_children().filter(
		func(node: Node) -> bool:
			return node is LockedDoor or (node is Obstacle and not node is SwitchDoor)
	)


func _is_gone(block: Node) -> bool:
	return block.get("cleared") or block.get("opened")


## Salas em que ainda há quem derrotar, à vista ou nas levas por vir.
func _guarded_rooms() -> Array:
	var rooms := _chapter.rooms
	return rooms.all_of(_chapter.map).filter(
		func(room: Rect2i) -> bool:
			var waves: int = _chapter.mechanisms.call("_waves_left", room)
			return not rooms.cleared.has(room) and rooms.enemies_alive(room) + waves > 0
	)


## Entra na sala e derrota todos, leva por leva.
func _clear_room(room: Rect2i) -> void:
	await _place(_floor_of(room))
	for _wave: int in WAVES:
		for actor: Node in _chapter.rooms.actors.get(room, []).duplicate():
			if actor is Enemy and not (actor as Enemy).is_dead():
				actor.call("_die")
		await _frames(4)


## O que ficou por resolver depois de resolver tudo.
func _unsolved() -> Array:
	var left: Array = _in_chapter(RoomTrigger).filter(
		func(trigger: RoomTrigger) -> bool: return not trigger.held
	)
	left.append_array(
		_in_chapter(HeavyBlock).filter(func(block: HeavyBlock) -> bool: return not block.locked)
	)
	left.append_array(_blocks().filter(func(block: Node) -> bool: return not _is_gone(block)))
	left.append_array(_guarded_rooms())
	for thing: Variant in left:
		var place: Variant = (thing as Node2D).position if thing is Node2D else thing
		print("  por resolver: %s" % place)
	return left


# --- Comparar -------------------------------------------------------------


## Tudo o que tem de voltar igual, com um nome para cada coisa.
func _portrait() -> Dictionary:
	var shot := {
		"chaves": _player.keys,
		"itens": _player.tool_bits(),
		"vida máxima": _player.max_health,
		"salas limpas": _chapter.rooms.cleared.duplicate(),
		"salas vistas": _chapter.rooms.visited.duplicate(),
	}
	for chest: Chest in _chapter.chests():
		shot["baú " + chest.location_id] = chest.is_open
	shot["caixotes inteiros"] = _chapter.crates().map(
		func(crate: BoneCrate) -> Vector2i: return crate.cell()
	)
	# A trava da sala do chefe só vale durante a luta.
	var locks := _chapter.mechanisms.doors_of(_boss_room(), ChapterMap.Block.SHUTTER)
	for node: Node2D in _chapter.get_node("Obstacles").get_children():
		var shape: CollisionShape2D = node.get("_shape")
		if shape and node not in locks:
			var cell := ChapterMap.cell_of(node.position)
			var gone := _chapter.block_cleared(_chapter.map.tile(cell), cell)
			shot["passagem %s" % cell] = [gone, shape.disabled]
			if node is MechDoor:
				shot["lâmpadas %s" % cell] = (node as MechDoor).lit()
	for trigger: RoomTrigger in _in_chapter(RoomTrigger):
		shot["mecanismo %s" % trigger.position] = trigger.held
	for bell: JingleBell in _in_chapter(JingleBell):
		shot["guizo %s" % bell.position] = bell.lit
	for switch: FloorSwitch in _in_chapter(FloorSwitch):
		shot["interruptor %s" % switch.position] = switch.pressed
	var blocks := _in_chapter(HeavyBlock)
	for i: int in blocks.size():
		shot["bloco %d" % i] = (blocks[i] as HeavyBlock).position
	return shot


func _compare(what: String, before: Dictionary) -> void:
	var after := _portrait()
	var changed := before.keys().filter(
		func(key: String) -> bool: return before[key] != after.get(key)
	)
	for key: String in changed:
		print("  %s: era %s, voltou %s" % [key, before[key], after.get(key)])
	_expect("%s: %d coisas voltam como ficaram" % [what, before.size()], changed.is_empty())


## Numa sala limpa, ninguém volta quando o Giorgino entra.
func _check_cleared_room() -> void:
	for room: Rect2i in _chapter.rooms.cleared:
		await _place(_floor_of(room))
		_expect("%s: sala limpa segue vazia" % _name(), _chapter.rooms.foe_arts(room).is_empty())
		return


## O vento de um ventilador e o de um buraco negro na sala da entrada não contam.
func _noisy() -> bool:
	return Sfx.get_children().any(
		func(voice: AudioStreamPlayer) -> bool:
			return voice.playing and voice.get("sound") not in [&"fan_gust", &"void_pull"]
	)


# --- Derrota --------------------------------------------------------------


func _check_defeat() -> void:
	DungeonState.starts_over = true
	await _begin(SEED)
	await _enter(1)
	var fresh := _portrait()
	await _solve(2)
	var kept := _portrait()
	await _leave()
	SaveGame.save(get_tree())
	var tools := Progress.tools
	await _enter(1)
	await _solve(1)
	await _fall()
	_expect("derrota com a partida salva: as ferramentas de então", Progress.tools == tools)
	await _enter(1)
	_compare_kept("derrota com a partida salva", kept, fresh)
	await _begin(SEED)
	await _enter(1)
	fresh = _portrait()
	await _solve(1)
	await _fall()
	_expect(
		"derrota sem nada salvo: a semente recomeça sem nada",
		Progress.tools == 0 and Progress.opened.is_empty() and Progress.dungeons.is_empty()
	)
	await _enter(1)
	_compare("derrota sem nada salvo", fresh)
	DungeonState.starts_over = false


## O Giorgino cai, a tela de derrota aparece e ele volta ao mundo.
func _fall() -> void:
	_player.invulnerable = false
	_player.take_hit(1000, Vector2.DOWN)
	await _frames(DEFEAT)
	_expect("derrota: a tela aparece", (_find_screen() as CanvasLayer).visible)
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)


func _find_screen() -> Node:
	return _find(DefeatScreen)


## Uma semente salva por um jogo mais velho guarda menos de cada dungeon, e vale igual.
func _check_old_seed() -> void:
	await _begin(SEED)
	await _enter(1)
	var fresh := _portrait()
	await _solve(2)
	var before := _portrait()
	await _leave()
	for key: String in ["tools", "max_health", "ticks", "loot"]:
		Progress.dungeons[1].erase(key)
	await _enter(1)
	_compare_kept("semente de um jogo mais velho", before, fresh)


## Uma dungeon guardada num mapa de antes que ainda vale (SAME_MAPS), em que uma sala era menor,
## volta como ficou. Num mapa que não vale mais, ela recomeça.
func _check_old_map() -> void:
	for number: int in range(1, ChapterData.count() + 1):
		await _begin(SEED)
		await _enter(number)
		var marks := _chapter.data.same_maps
		if marks.is_empty():
			continue
		var fresh := _portrait()
		await _solve(2)
		var before := _portrait()
		var rooms := _chapter.rooms
		await _leave()
		var state: Dictionary = Progress.dungeons[number]
		for key: String in ["cleared", "visited"]:
			var smaller := {}
			for room: Rect2i in state[key]:
				smaller[room.grow_side(SIDE_TOP, -2)] = state[key][room]
			state[key] = smaller
		_move_trigger(state["mechanisms"]["held"], rooms)
		state["map"] = marks[0]
		await _enter(number)
		_compare_kept("%s, de um mapa de antes" % _name(), before, fresh)
		await _leave()
		Progress.dungeons[number]["map"] = "outro"
		await _enter(number)
		var recleared: Dictionary = _portrait()["salas limpas"]
		_expect(
			"%s, de um mapa que não vale mais: recomeça" % _name(),
			recleared == fresh["salas limpas"] and recleared != before["salas limpas"]
		)


## O primeiro mecanismo ligado de vez ficava duas casas mais para o meio da sala.
func _move_trigger(held: Dictionary, rooms: ChapterRooms) -> void:
	if held.is_empty():
		return
	var place: Vector2 = held.keys()[0]
	held.erase(place)
	var middle := rooms.pixels(rooms.of_point(place)).get_center()
	held[place.move_toward(middle, 2.0 * TILE)] = true


# --- Derrota que mantém a dungeon -----------------------------------------


## Quem cai acha tudo como deixou e renasce na entrada com a vida cheia, com metade da
## dungeon resolvida, na sala do chefe e no caminho da outra tentativa. O chefe está inteiro.
## Quem salva, fecha o jogo e continua acha o mesmo que quem cai.
func _check_kept_defeat(number: int, in_run: bool) -> void:
	await _leave()
	Progress.start_new()
	Progress.active = in_run
	await _enter(number)
	var what := "%s, derrota" % _name()
	var start := _player.global_position
	var fresh := _portrait()
	DungeonState.starts_over = true
	await _solve(1)
	await _fall_and_retry()
	_compare("%s com recomeço do zero" % what, fresh)
	if in_run:
		await _solve(1)
		await _leave()
		await _enter(number)
		_compare("%s, saída com recomeço do zero" % _name(), fresh)
	DungeonState.starts_over = false
	await _solve(2)
	var half := _portrait()
	await _fall_and_retry()
	_compare_kept("%s no meio" % what, half, fresh)
	var returns: Array[Callable] = [_fall_and_retry, _fall_and_retry]
	var names := ["no chefe", "no caminho de volta"]
	if in_run:
		await _save_and_resume()
		_compare_kept("%s no meio, e salva" % what, half, fresh)
		returns.append_array([_save_and_resume, _save_over_relic])
		names.append_array(["salva ao voltar", "salva com a relíquia por tocar"])
	await _solve(1)
	await _place(_floor_of(_boss_room()))
	var kept := _portrait()
	for i: int in returns.size():
		var round_name: String = names[i]
		var ticks := _chapter.elapsed_ticks
		await returns[i].call()
		_compare_kept("%s, %s" % [what, round_name], kept, fresh)
		_expect(
			"%s, %s: renasce na entrada, com a vida cheia" % [what, round_name],
			(
				_player.global_position.distance_to(start) < 2.0
				and _player.health == _player.max_health
			)
		)
		_expect("%s, %s: o tempo segue" % [what, round_name], _chapter.elapsed_ticks >= ticks)
		var boss := _dungeon_boss()
		_expect(
			"%s, %s: o chefe está inteiro" % [what, round_name],
			boss != null and boss.health == boss.max_health
		)
	if in_run:
		await _check_ways_out(number, kept, fresh)
		await _check_beaten(number)
	else:
		await _leave()
		await _enter(number)
		_compare("%s: sair do tutorial o recomeça" % _name(), fresh)


## Sai por cada caminho, passa por outra dungeon, salva no mundo, fecha o jogo e continua. De
## volta, tudo está como ele deixou, mais o que achou na outra, e nenhum item muda de botão.
func _check_ways_out(number: int, kept: Dictionary, fresh: Dictionary) -> void:
	var other := number % ChapterData.count() + 1
	var ways: Array[Callable] = [_walk_out, _leave, _fall_and_leave]
	var names := ["pela porta", "pela pausa", "pela derrota"]
	for i: int in ways.size():
		var what := "dungeon %d, sai %s e passa pela %d" % [number, names[i], other]
		var ticks := _chapter.elapsed_ticks
		await ways[i].call()
		_expect("%s: sai no mundo" % what, Chapter.find(get_tree()) == null)
		var found := kept["itens"] as int & ~Item.bit(Item.Id.BOSS_KEY)
		_expect("%s: leva o que achou" % what, Progress.tools & found == found)
		await _enter(other)
		await _solve(2)
		await _leave()
		await _save_and_resume()
		await _enter(number)
		var buttons := Loadout.slots.duplicate()
		var expected := kept.duplicate()
		expected["itens"] |= Progress.tools
		expected["vida máxima"] = Progress.max_health
		_compare_kept(what, expected, fresh)
		_expect("%s: o tempo segue" % what, _chapter.elapsed_ticks >= ticks)
		_expect("%s: cada item no seu botão" % what, Loadout.slots == buttons)


## Anda até a porta por onde entrou.
func _walk_out() -> void:
	await _settle()
	var door := _find(ExitDoor) as ExitDoor
	await _place(door.position + Vector2(ExitDoor.SIZE.x / 2.0, -4.0))
	await _hold(&"move_down", CHANGE)
	await _frames(CHANGE)


## Cai e escolhe sair na tela de derrota.
func _fall_and_leave() -> void:
	await _fall_and_press("Voltar ao mundo")
	await _frames(CHANGE)


## Vencida com metade do que há nela por fazer, a dungeon fica como ele a deixou, sem o chefe,
## também depois de fechar o jogo, de cair lá dentro e de resolver o resto.
func _check_beaten(number: int) -> void:
	await _leave()
	Progress.start_new()
	await _enter(number)
	var fresh := _portrait()
	await _solve(2)
	var den := _boss_room()
	await _place(_floor_of(den))
	_chapter.call("_finish")
	await _awake_button("Salvar")
	var kept := _portrait()
	var guarded := _guarded_rooms()
	await _save_and_resume()
	_expect("dungeon %d: salva na tela de fim, volta ao mundo" % number, _chapter == null)
	await _enter(number)
	var what := "dungeon %d vencida" % number
	_compare_kept(what, kept, fresh)
	await _check_empty_den(what, den)
	_expect("%s: quem ficou vivo segue lá" % what, _guarded_rooms() == guarded)
	await _check_cleared_room()
	var half := _portrait()
	await _fall_and_retry()
	_compare_kept("%s, derrota" % what, half, fresh)
	await _solve(1)
	_expect("%s: não sobra nada por resolver" % what, _unsolved().is_empty())
	kept = _portrait()
	await _save_and_resume()
	_compare_kept("%s, salva lá dentro" % what, kept, fresh)
	await _come_back("vencida e resolvida", fresh)
	await _check_empty_den(what, den)
	await _check_beaten_before(number, den)


## Na sala do chefe vencido não há nada: nem ele, nem a relíquia, nem a música da luta. E ele
## entra e sai dela.
func _check_empty_den(what: String, den: Rect2i) -> void:
	var theme: StringName = Music.get("_track")
	await _place(_floor_of(den))
	await _settle()
	_expect("%s: o chefe não volta" % what, _find(Boss) == null)
	_expect("%s: nem a relíquia" % what, _find(Relic) == null and not _chapter.finished)
	_expect("%s: a sala dele não toca a luta" % what, Music.get("_track") == theme)


## Vencida num jogo mais velho, que não guardava como ela ficou: todo portão está aberto, os
## baús de chave estão vazios, e nada do que ele já tem volta a um baú.
func _check_beaten_before(number: int, den: Rect2i) -> void:
	await _leave()
	Progress.start_new()
	await _enter(number)
	await _solve(2)
	Progress.record_chapter(number, _player, _chapter.chests())
	var had := _portrait()
	await _leave()
	Progress.dungeons.erase(number)
	await _save_and_resume()
	await _enter(number)
	var what := "dungeon %d vencida num jogo mais velho" % number
	await _check_empty_den(what, den)
	_expect("%s: sem chave na mão" % what, _player.keys == 0)
	var owned := had["itens"] as int & ~Item.bit(Item.Id.BOSS_KEY)
	_expect(
		"%s: com os itens e os corações que tinha" % what,
		_player.tool_bits() == owned and _player.max_health == had["vida máxima"]
	)
	for chest: Chest in _chapter.chests():
		var name_of := "baú " + chest.location_id
		var is_key := chest.item in [Item.Id.KEY, Item.Id.BOSS_KEY]
		_expect("%s: %s" % [what, name_of], chest.is_open == (is_key or had[name_of]))
	var shut := _blocks().filter(
		func(block: Node) -> bool: return block is LockedDoor and not _is_gone(block)
	)
	_expect("%s: nenhum portão trancado" % what, shut.is_empty())
	await _come_back("vencida num jogo mais velho", _portrait())


## Numa semente vale o mesmo, e nada volta ao salvamento.
func _check_seed_kept_defeat() -> void:
	await _begin(SEED)
	await _enter(1)
	var fresh := _portrait()
	await _solve(2)
	var kept := _portrait()
	await _fall_and_retry()
	_compare_kept("semente, derrota", kept, fresh)
	await _save_and_resume()
	_compare_kept("semente, salva depois da derrota", kept, fresh)
	await _come_back("semente, depois da derrota", fresh)
	await _fall_and_leave()
	await _enter(1)
	_compare_kept("semente, sai pela derrota", kept, fresh)


## Espera a dungeon assentar, e a câmera voltar se estiver mostrando uma grade.
func _settle() -> void:
	await _frames(SETTLE)
	if get_tree().paused:
		while get_tree().paused:
			await _frames(1)
		await _frames(SETTLE)


func _boss_room() -> Rect2i:
	return _room_of(_chapter.map.find(_chapter.data.goal))


## Cai e aperta o primeiro botão da tela de derrota.
func _fall_and_retry() -> void:
	var buttons := Loadout.slots.duplicate()
	await _fall_and_press("Tentar de novo")
	await _wake_up(buttons)


func _fall_and_press(choice: String) -> void:
	_player.invulnerable = false
	_player.take_hit(1000, Vector2.DOWN)
	var button := await _awake_button(choice)
	_expect("derrota: a tela oferece %s" % choice, button != null)
	button.pressed.emit()


## Salva, fecha o jogo, abre e continua.
func _save_and_resume() -> void:
	_expect("a partida se salva", SaveGame.save(get_tree()))
	var buttons := Loadout.slots.duplicate()
	Progress.start_new()
	Progress.active = false
	Flow.go_to_title(get_tree())
	await _frames(CHANGE)
	SaveGame.resume(get_tree())
	await _wake_up(buttons)


## O mesmo com o chefe já vencido: só a relíquia vence a dungeon, então ele tem de voltar.
func _save_over_relic() -> void:
	_dungeon_boss().call("_die")
	await _frames(SETTLE)
	_expect("vencido o chefe, a relíquia aparece", _find(Relic) != null)
	await _save_and_resume()


## De volta à porta, com os itens nos mesmos botões.
func _wake_up(buttons: Dictionary) -> void:
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = Player.find(get_tree())
	_player.invulnerable = true
	if _chapter and not DungeonState.starts_over:
		_expect("%s: cada item no botão em que estava" % _name(), Loadout.slots == buttons)


## As cercas de guizo voltam ao começo, e o resto fica como estava.
func _compare_kept(what: String, kept: Dictionary, fresh: Dictionary) -> void:
	var expected := kept.duplicate()
	for bell: JingleBell in _in_chapter(JingleBell):
		var key := "guizo %s" % bell.position
		expected[key] = fresh[key]
	for node: Node2D in _chapter.get_node("Obstacles").get_children():
		if node is MechDoor and (node as MechDoor).kind in BARRIERS:
			var key := "passagem %s" % ChapterMap.cell_of(node.position)
			expected[key] = fresh[key]
	_compare(what, expected)
