extends PlayTest
## Sair de uma dungeon e voltar, e cair nela e tentar de novo, rodado pelo Godot sem
## tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/return_test.tscn
##
## "Tudo fica como deixei" (Marcelo, 2026-11-13). Em cada dungeon, resolve metade
## do que há nela, sai para o mundo, volta e compara com o que ficou. Depois
## resolve o resto, vence o chefe e compara outra vez. Depois, no modo original, a
## derrota em cada dungeon, no meio dela e no chefe, que mantém tudo, e o mesmo com
## salvar lá dentro, fechar e continuar. O recomeço do zero, guardado em
## DungeonState.starts_over, também é conferido: no modo original volta ao que era ao
## entrar, e na semente, ao que era ao salvar ou ao começo.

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
		await _solve(2)
		await _come_back("metade")
		await _solve(1)
		_expect("%s: não sobra nada por resolver" % _name(), _unsolved().is_empty())
		Progress.record_chapter(number, _player, _chapter.chests())
		await _come_back("tudo")
		_expect("%s: o chefe vencido não volta" % _name(), _in_chapter(Boss).is_empty())
		await _check_cleared_room()
	await _check_defeat()
	await _check_original()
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


## Sai para o mundo, volta e compara a dungeon com o que era.
func _come_back(what: String) -> void:
	await _settle()
	var before := _portrait()
	await _leave()
	_hush()
	await _enter(_chapter_number())
	_expect("%s, %s: volta sem barulho" % [_name(), what], not _noisy())
	_compare("%s, %s" % [_name(), what], before)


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
	for node: Node2D in _chapter.get_node("Obstacles").get_children():
		var shape: CollisionShape2D = node.get("_shape")
		if shape:
			var cell := ChapterMap.cell_of(node.position)
			var gone := _chapter.block_cleared(_chapter.map.tile(cell), cell)
			shot["passagem %s" % cell] = [gone, shape.disabled]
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


## O vento de um ventilador na sala da entrada não conta.
func _noisy() -> bool:
	return Sfx.get_children().any(
		func(voice: AudioStreamPlayer) -> bool:
			return voice.playing and voice.get("sound") != &"fan_gust"
	)


# --- Derrota --------------------------------------------------------------


func _check_defeat() -> void:
	DungeonState.starts_over = true
	await _begin(SEED)
	await _enter(1)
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
	_compare("derrota com a partida salva", kept)
	await _begin(SEED)
	await _enter(1)
	var fresh := _portrait()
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


## No modo original, sair no meio perde o que foi feito na dungeon.
func _check_original() -> void:
	await _leave()
	Progress.start_new()
	await _enter(1)
	var fresh := _portrait()
	await _solve(1)
	await _leave()
	await _enter(1)
	_compare("modo original, saída no meio", fresh)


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
	await _solve(1)
	DungeonState.starts_over = true
	await _fall_and_retry()
	DungeonState.starts_over = false
	_compare("%s com recomeço do zero" % what, fresh)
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
		var boss := _find(Boss) as Boss
		_expect(
			"%s, %s: o chefe está inteiro" % [what, round_name],
			boss != null and boss.health == boss.max_health
		)
	await _leave()
	await _enter(number)
	_compare("%s: sair da dungeon ainda a recomeça" % what, fresh)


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
	await _come_back("semente, depois da derrota")


## Espera a dungeon assentar, e a câmera voltar se estiver mostrando uma grade.
func _settle() -> void:
	await _frames(SETTLE)
	if get_tree().paused:
		while get_tree().paused:
			await _frames(1)
		await _frames(SETTLE)


func _boss_room() -> Rect2i:
	return _chapter.rooms.home_of(_find(Boss))


## Cai e aperta o primeiro botão da tela de derrota.
func _fall_and_retry() -> void:
	_player.invulnerable = false
	_player.take_hit(1000, Vector2.DOWN)
	var retry := await _awake_button("Tentar de novo")
	_expect("derrota: a tela oferece tentar de novo", retry != null)
	var buttons := Loadout.slots.duplicate()
	retry.pressed.emit()
	await _wake_up(buttons)


## Salva, fecha o jogo, abre e continua.
func _save_and_resume() -> void:
	_expect("a partida se salva dentro da dungeon", SaveGame.save(get_tree()))
	var buttons := Loadout.slots.duplicate()
	Progress.start_new()
	Progress.active = false
	Flow.go_to_title(get_tree())
	await _frames(CHANGE)
	SaveGame.resume(get_tree())
	await _wake_up(buttons)


## O mesmo com o chefe já vencido: só a relíquia vence a dungeon, então ele tem de voltar.
func _save_over_relic() -> void:
	_find(Boss).call("_die")
	await _frames(SETTLE)
	_expect("vencido o chefe, a relíquia aparece", _find(Relic) != null)
	await _save_and_resume()


## De volta à porta, com os itens nos mesmos botões.
func _wake_up(buttons: Dictionary) -> void:
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player()
	_player.invulnerable = true
	if not DungeonState.starts_over:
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
