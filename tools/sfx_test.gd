extends PlayTest
## Teste dos efeitos sonoros (audio/sfx.gd), rodado pelo Godot sem tela junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/sfx_test.tscn
##
## Confere que cada som da tabela tem a receita, o arquivo e quem o peça, sem sobra em
## nenhum dos três. Confere de que lado e com que volume se ouve o que está na tela e
## fora dela. Depois aciona, nas bancadas, os mecanismos de sala, luta com os chefes que
## têm som próprio e confere o que se ouve e o que tem de ficar em silêncio. Cada
## conferência imprime uma linha, e a última diz quantas falharam. Não muda nada no
## projeto.

const BENCH := "res://tools/bench/bench_data.gd"
const LEASH_BENCH := "res://tools/bench/leash_bench_data.gd"
const FLOORS_BENCH := "res://tools/bench/floors_data.gd"
const RECIPES := "res://tools/sfx.py"
const PLAYER := "res://audio/sfx.gd"
## O som das conferências de lugar, e quanto se perde a três casas da tela, em dB.
const SAMPLE := &"explosion"
const THREE_TILES := 6.0
## Quadros até uma cerca acabar de andar, e segundos de uma tocha e de uma placa.
const TRAVEL := 24
const BURN := 4.0
## Quadros para a tela escurecer, mudar de andar e clarear.
const PASSAGE := 60
## As dungeons dos chefes ouvidos.
const COLOSSUS := 3
const SCARECROW := 5
const KING := 8

## Os sons que começaram desde _listen, na ordem.
var _heard: Array[StringName] = []


## Guarda os sons do tick anterior: os deste ainda podem começar depois deste nó.
func _physics_process(_delta: float) -> void:
	for voice: Node in Sfx.get_children():
		if voice.get("tick") == Engine.get_physics_frames() - 1:
			_heard.append(voice.get("sound"))


func _run() -> void:
	_check_table()
	await _check_places()
	await _open_bench(BENCH)
	_player.invulnerable = true
	await _check_crystal()
	await _check_plate()
	await _check_torches()
	await _check_arena()
	await _check_fan()
	await _check_bomb()
	_chapter.free()
	await _open_bench(LEASH_BENCH)
	await _check_block()
	_chapter.free()
	await _open_bench(FLOORS_BENCH)
	await _check_floors()
	await _check_guardian()
	await _check_colossus()
	await _check_scarecrow()
	await _check_king()
	await _finish_checks("EFEITOS")


# --- Tabela, receitas e arquivos -------------------------------------------


func _check_table() -> void:
	var table: Dictionary = Sfx.SOUNDS
	var recipes := _names_in(FileAccess.get_file_as_string(RECIPES), "@recipe\\ndef (\\w+)\\(")
	var files := {}
	for file: String in ResourceLoader.list_directory(Sfx.FOLDER):
		files[StringName(file.get_basename())] = true
	var asked := {}
	for path: String in _scripts("res://"):
		if path != PLAYER and not path.begins_with("res://tools/"):
			asked.merge(_names_in(FileAccess.get_file_as_string(path), '&"(\\w+)"'))
	_expect("sons sem receita: %s" % [_missing(table, recipes)], table.size() == recipes.size())
	_expect("receitas sem uso: %s" % [_missing(recipes, table)], recipes.size() == table.size())
	_expect("arquivos sem uso: %s" % [_missing(files, table)], files.size() == table.size())
	_expect("sons que ninguém pede: %s" % [_missing(table, asked)], asked.has_all(table.keys()))


## Os nomes que o padrão acha no texto, como chaves.
func _names_in(text: String, pattern: String) -> Dictionary:
	var found := {}
	for result: RegExMatch in RegEx.create_from_string(pattern).search_all(text):
		found[StringName(result.get_string(1))] = true
	return found


func _missing(names: Dictionary, from: Dictionary) -> Array:
	return names.keys().filter(func(sound: StringName) -> bool: return not from.has(sound))


func _scripts(folder: String) -> Array[String]:
	var found: Array[String] = []
	for file: String in DirAccess.get_files_at(folder):
		if file.ends_with(".gd"):
			found.append(folder.path_join(file))
	for child: String in DirAccess.get_directories_at(folder):
		if not child.begins_with("."):
			found.append_array(_scripts(folder.path_join(child)))
	return found


# --- De onde vem o som ------------------------------------------------------


func _check_places() -> void:
	var source := Node2D.new()
	add_child(source)
	var view := Stage.view_of(source)
	var middle := view.get_center()
	var aside := Vector2(view.size.x * 0.4, 0.0)
	var beyond := Vector2(view.size.x / 2.0, 0.0) + Vector2(3.0 * TILE, 0.0)
	await _expect_from("no meio da tela", source, middle, Sfx.MIDDLE)
	await _expect_from("à esquerda", source, middle - aside, Sfx.LEFT)
	await _expect_from("à direita", source, middle + aside, Sfx.RIGHT)
	await _expect_from("a três casas da tela", source, middle + beyond, Sfx.RIGHT, THREE_TILES)
	await _expect_from("longe da tela", source, middle + beyond * 3.0, &"")
	# Uma cerca de 18 casas, com só a ponta à vista.
	var fence := Vector2(18.0 * TILE, TILE)
	var tip := Vector2(view.end.x - TILE, middle.y)
	await _expect_from("só a ponta na tela", source, tip, Sfx.RIGHT, 0.0, fence)
	# No mesmo tick, vale o mais perto, em qualquer ordem.
	await _frames(1)
	for offset: Vector2 in [beyond, aside, beyond]:
		source.global_position = middle + offset
		Sfx.play(SAMPLE, source)
	var playing := _sampled()
	var full: float = Sfx.SOUNDS[SAMPLE][0]
	_expect(
		"o mesmo som três vezes no tick: uma voz, a mais alta",
		playing.size() == 1 and is_equal_approx(playing[0].volume_db, full)
	)
	source.free()


## Toca de um lugar e confere o barramento e a perda. Com bus vazio, nada toca.
func _expect_from(
	what: String, source: Node2D, at: Vector2, bus: StringName, loss := 0.0, size := Vector2.ZERO
) -> void:
	await _frames(1)
	source.global_position = at
	Sfx.play(SAMPLE, source, size)
	var playing := _sampled()
	var full: float = Sfx.SOUNDS[SAMPLE][0]
	if playing.is_empty():
		_expect("som de quem está %s: nenhum" % what, bus == &"")
		return
	var volume := playing[0].volume_db
	_expect(
		"som de quem está %s: %s, %.1f dB" % [what, playing[0].bus, volume - full],
		playing[0].bus == bus and is_equal_approx(volume, full - loss)
	)


## As vozes que começaram a tocar o som da conferência neste tick.
func _sampled() -> Array[AudioStreamPlayer]:
	var playing: Array[AudioStreamPlayer] = []
	for voice: AudioStreamPlayer in Sfx.get_children():
		if voice.get("sound") == SAMPLE and voice.get("tick") == Engine.get_physics_frames():
			playing.append(voice)
	return playing


# --- Mecanismos --------------------------------------------------------------


func _listen() -> void:
	_heard.clear()


## Confere que os sons de expected começaram desde _listen, e os de silent, não.
func _expect_heard(
	what: String, expected: Array[StringName], silent: Array[StringName] = []
) -> void:
	await _frames(1)
	_expect(
		"%s: %s" % [what, _heard],
		(
			expected.all(func(sound: StringName) -> bool: return _heard.has(sound))
			and not silent.any(func(sound: StringName) -> bool: return _heard.has(sound))
		)
	)


func _check_crystal() -> void:
	var screen := Vector2i(0, 0)
	var crystal: Crystal = _in_screen(screen, Crystal)[0]
	await _place(_spot(screen, Vector2(9, 4)))
	_listen()
	crystal.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("cristal golpeado", [&"crystal_orange", &"fence_down", &"fence_up"])
	_listen()
	crystal.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("golpeado de novo", [&"crystal_blue", &"fence_down", &"fence_up"])
	# Em cima da barreira laranja, aberta, ela espera por ele para subir.
	await _go(Vector2i(16, 1))
	_listen()
	crystal.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("com ele na passagem", [&"fence_down"], [&"fence_up"])
	await _place(_spot(screen, Vector2(9, 4)), Vector2.ZERO, TRAVEL)
	await _expect_heard("quando ele sai", [&"fence_up"])


func _check_plate() -> void:
	var screen := Vector2i(1, 0)
	var plate: TimedPlate = _in_screen(screen, TimedPlate)[0]
	await _place(_spot(screen, Vector2(12, 4)))
	_listen()
	plate.press()
	await _frames(GameMath.ticks(BURN) / 2)
	await _expect_heard("placa pisada", [&"switch_press", &"fence_down", &"plate_tick"])
	_listen()
	await _frames(GameMath.ticks(BURN) / 2 + 2)
	await _expect_heard("placa no fim", [&"plate_last", &"switch_release", &"fence_up"])
	_expect("três tiques agudos", _heard.count(&"plate_last") == TimedPlate.LAST_MARKS)


func _check_torches() -> void:
	var screen := Vector2i(2, 0)
	var torches := _in_screen(screen, TimedTorch)
	await _place(_spot(screen, Vector2(9, 4)))
	_listen()
	torches[0].take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	await _frames(GameMath.ticks(BURN) + 2)
	await _expect_heard("tocha acesa que apaga", [&"torch_lit", &"torch_out"], [&"solved"])
	_listen()
	for torch: TimedTorch in torches:
		torch.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	await _frames(2)
	await _expect_heard("todas acesas", [&"torch_lit", &"solved", &"fence_down"])


func _check_arena() -> void:
	var screen := Vector2i(3, 0)
	var room := _room_at(screen)
	_listen()
	await _place(_spot(screen, Vector2(9, 4)))
	await _expect_heard("arena que tranca", [&"ambush", &"fence_up"], [&"solved"])
	for wave: int in 2:
		_listen()
		for actor: Node in (_chapter.rooms.actors.get(room, []) as Array).duplicate():
			if actor is Enemy and not (actor as Enemy).is_dead():
				(actor as Enemy).take_hit(99, Vector2.DOWN, Hit.Kind.BLAST)
		await _frames(TRAVEL)
		if wave == 0:
			await _expect_heard("leva seguinte", [&"enemy_die", &"ambush"], [&"solved"])
	await _expect_heard("arena vencida", [&"enemy_die", &"solved", &"fence_down"], [&"ambush"])


func _check_fan() -> void:
	_listen()
	await _frames(Fan.GUST_TICKS)
	await _expect_heard("ventilador na outra sala", [], [&"fan_gust"])
	await _place(_spot(Vector2i(4, 0), Vector2(1, 3)))
	_listen()
	await _frames(Fan.GUST_TICKS)
	await _expect_heard("ventilador na sala", [&"fan_gust"])


## A bomba avisa uma vez, no tick em que começa a piscar. A que o fogo acende explode na
## hora, sem aviso.
func _check_bomb() -> void:
	await _place(_spot(Vector2i(0, 0), Vector2(9, 4)))
	_player.give_item(Item.Id.BOMB)
	Loadout.assign(&"item_x", Item.Id.BOMB)
	_listen()
	await _hold(&"item_x", 2)
	var bomb := get_tree().get_first_node_in_group(&"bombs") as Bomb
	await _frames(GameMath.ticks(bomb.fuse_time - Bomb.WARNING_TIME) - 6)
	await _expect_heard("bomba posta", [&"bomb_place"], [&"bomb_hiss"])
	await _frames(10)
	await _expect_heard("bomba que pisca", [&"bomb_hiss"], [&"explosion"])
	await _frames(GameMath.ticks(Bomb.WARNING_TIME))
	await _expect_heard("fim do pavio", [&"explosion"])
	_expect("um aviso só", _heard.count(&"bomb_hiss") == 1)
	await _place(_spot(Vector2i(0, 0), Vector2(9, 4)))
	_listen()
	await _hold(&"item_x", 2)
	bomb = get_tree().get_first_node_in_group(&"bombs") as Bomb
	bomb.take_hit(1, Vector2.UP, Hit.Kind.FIRE)
	await _frames(4)
	await _expect_heard("bomba acesa pelo fogo", [&"explosion"], [&"bomb_hiss"])


## O bloco pesado tomba até o interruptor, onde trava.
func _check_block() -> void:
	var block: HeavyBlock = _in_chapter(HeavyBlock)[0]
	await _go(Vector2i(24, 6))
	_listen()
	block.pull(Vector2.LEFT)
	await _frames(HeavyBlock.TUMBLE_TICKS + 4)
	await _expect_heard("bloco que tomba", [&"block_drag", &"block_drop"], [&"solved"])
	for _i: int in 12:
		if block.locked:
			break
		_listen()
		block.pull(Vector2.LEFT)
		await _frames(HeavyBlock.TUMBLE_TICKS + 4)
	await _expect_heard("bloco no interruptor", [&"switch_lock", &"solved", &"fence_down"])


## A escada soa para o lado a que leva. O buraco do andar de baixo, que não fere, soa
## diferente do que fere.
func _check_floors() -> void:
	await _go(Vector2i(8, 2))
	await _expect_steps("escada que desce", [&"stairs_down"], [&"stairs_up"])
	await _expect_steps("escada que sobe", [&"stairs_up"], [&"stairs_down"])
	await _go(Vector2i(9, 8))
	await _expect_fall(
		"queda de um andar", &"move_right", [&"fall_through", &"land_deep"], [&"fall"]
	)
	_player.invulnerable = false
	await _go(Vector2i(37, 6))
	await _expect_fall(
		"queda que fere", &"move_up", [&"fall", &"hurt"], [&"fall_through", &"land_deep"]
	)


func _expect_steps(what: String, expected: Array[StringName], silent: Array[StringName]) -> void:
	_listen()
	await _hold(&"move_up", PASSAGE)
	await _frames(4)
	await _expect_heard(what, expected, silent)


## Anda para um buraco até cair nele.
func _expect_fall(
	what: String, action: StringName, expected: Array[StringName], silent: Array[StringName]
) -> void:
	_listen()
	Input.action_press(action)
	for _i: int in PASSAGE:
		await _frames(1)
		if _falling():
			break
	_release_all()
	await _frames(Player.FALL_TICKS + PASSAGE)
	await _expect_heard(what, expected, silent)


# --- Chefes ------------------------------------------------------------------


## Abre a dungeon e entra na sala do chefe, que acorda.
func _open_lair(number: int) -> Boss:
	_chapter.free()
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_player.invulnerable = true
	var boss := _find(Boss) as Boss
	_listen()
	await _place(_floor_of(_chapter.rooms.of_point(boss.global_position)))
	await _frames(GameMath.ticks(boss.wake_time))
	return boss


## A casca de gelo parte e volta como gelo.
func _check_guardian() -> void:
	var boss := await _open_lair(ChapterData.TUTORIAL)
	await _check_shell("casca de gelo", boss, Hit.Kind.FIRE, &"shell_break", &"shell_regrow")


## A de pedra, como pedra, e a pancada solta a onda que corre a sala.
func _check_colossus() -> void:
	var boss := await _open_lair(COLOSSUS)
	await _check_shell("casca de pedra", boss, Hit.Kind.BLAST, &"armor_break", &"stone_regrow")
	_listen()
	await _frames(GameMath.ticks(boss.approach_time + boss.slam_windup_time) * 3)
	await _expect_heard("pancada do colosso", [&"boss_slam", &"wave_roll"])


## O som da casca que volta começa quando ela pisca, com ela ainda aberta, e só então.
func _check_shell(
	what: String, boss: Boss, kind: Hit.Kind, breaks: StringName, returns: StringName
) -> void:
	var others: Array[StringName] = [
		&"shell_break", &"armor_break", &"shell_regrow", &"stone_regrow"
	]
	others.erase(breaks)
	var warning := GameMath.ticks(Boss.REGROW_WARNING_TIME)
	_listen()
	boss.take_hit(1, Vector2.DOWN, kind)
	await _frames(GameMath.ticks(boss.shell_regrow_time) - warning - 2)
	await _expect_heard("%s que parte" % what, [breaks], others)
	_listen()
	await _frames(4)
	await _expect_heard("%s que pisca" % what, [returns])
	_expect("e ainda aberta", not boss.get("_shell"))
	await _frames(warning)
	_expect("um segundo depois, fechada", boss.get("_shell"))


## O anel do espantalho volta de uma vez, sem o som de casca nenhuma antes.
func _check_scarecrow() -> void:
	var boss := await _open_lair(SCARECROW)
	await _expect_heard("espantalho que acorda", [&"ring_relight", &"boss_wake"])
	_listen()
	boss.call("_break_shell", &"fire_out")
	await _frames(GameMath.ticks(boss.shell_regrow_time) - 2)
	await _expect_heard(
		"anel apagado", [&"fire_out"], [&"ring_relight", &"shell_regrow", &"stone_regrow"]
	)
	_listen()
	await _frames(2)
	await _expect_heard("anel que volta", [&"ring_relight"])


## A armadura do Rei de Ferro parte e se refaz como ferro, e chia quando esfria, que é
## quando o foguete volta a servir.
func _check_king() -> void:
	var boss := await _open_lair(KING) as IronKing
	_listen()
	boss.take_hit(1, Vector2.DOWN, Hit.Kind.HEAVY_BLAST)
	await _frames(2)
	await _expect_heard("armadura que parte", [&"iron_break"], [&"armor_break"])
	_listen()
	boss.take_hit(boss.exposed_damage_cap, Vector2.DOWN)
	await _frames(GameMath.ticks(boss.ember_time) - 2)
	await _expect_heard("armadura em brasa", [&"armor_forge"], [&"shell_regrow", &"armor_cool"])
	_expect("em brasa até o fim", boss.is_ember())
	_listen()
	await _frames(2)
	await _expect_heard("armadura que esfria", [&"armor_cool"])
	_expect("e já fria", not boss.is_ember())
	_listen()
	boss.take_hit(1, Vector2.DOWN, Hit.Kind.HEAVY_BLAST)
	await _frames(GameMath.ticks(boss.shell_regrow_time) + 2)
	await _expect_heard("armadura que volta sozinha", [&"iron_break"], [&"shell_regrow"])
	_expect("um som só para ela voltar", _heard.count(&"armor_forge") == 1 and boss.is_armored())
