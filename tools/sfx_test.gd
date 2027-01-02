extends PlayTest
## Teste dos efeitos sonoros (audio/sfx.gd), rodado pelo Godot sem tela junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/sfx_test.tscn
##
## Confere que cada som da tabela tem a receita, o arquivo e quem o peça, sem sobra em
## nenhum dos três, que todos abrem e que as tomadas de um som se revezam. Confere de
## que lado e com que volume se ouve o que está na tela e fora dela. Depois aciona, nas
## bancadas, os mecanismos de sala, pula e voa, ouve a voz de cada inimigo e de cada chefe,
## luta com os que têm som próprio e confere o que se ouve e o que tem de ficar em silêncio.
## Cada conferência imprime uma linha, e a última diz quantas falharam. Não muda nada
## no projeto.

const BENCH := "res://tools/bench/bench_data.gd"
const LEASH_BENCH := "res://tools/bench/leash_bench_data.gd"
const FLOORS_BENCH := "res://tools/bench/floors_data.gd"
const UPGRADES_BENCH := "res://tools/bench/upgrades_bench_data.gd"
const RECIPES := "res://tools/sfx.py"
const PLAYER := "res://audio/sfx.gd"
const ENEMIES := "res://enemies/"
## O som das conferências de lugar, e quanto se perde a três casas da tela, em dB.
const SAMPLE := &"explosion"
const THREE_TILES := 6.0
## Quadros até uma cerca acabar de andar, e segundos de uma tocha e de uma placa.
const TRAVEL := 24
const BURN := 4.0
## Quadros para a tela escurecer, mudar de andar e clarear.
const PASSAGE := 60
## As dungeons dos chefes que têm uma conferência só deles, e as dos outros, de que se ouve
## a voz. O colosso é o miniboss da última.
const GORILLA := 3
const PANTHER := 4
const SCARECROW := 5
const GARGOYLE := 6
const MOLE := 7
const KING := 8
const OTHER_LAIRS: Array[int] = [1, 2]
## O som da pancada e o da corrida de cada chefe que solta a onda.
const BODIES := {
	"boss": [&"slam_ice", &"charge_legs"],
	"elder_guardian": [&"slam_ice", &"charge_legs"],
	"sentinel": [&"boss_slam", &"boss_charge"],
	"colossus": [&"boss_slam", &"boss_charge"],
	"scarecrow": [&"slam_wood", &"charge_stake"],
	"iron_king": [&"slam_iron", &"charge_boots"],
}
## Ticks até um chefe acordado avisar o primeiro golpe: a gárgula é a que mais demora.
const FIRST_WARNING := 240
## Ticks que qualquer fase do gorila leva para chegar.
const LONG_WAIT := 900
## Ticks parado até o Giorgino acabar de reclamar da espera (HABITS, em player/player_art.gd).
const COMPLAINT := 700

## Os sons que começaram desde _listen, na ordem.
var _heard: Array[StringName] = []


## Guarda os sons do tick anterior: os deste ainda podem começar depois deste nó.
func _physics_process(_delta: float) -> void:
	for voice: Node in Sfx.get_children():
		if voice.get("tick") == Engine.get_physics_frames() - 1:
			_heard.append(voice.get("sound"))


func _run() -> void:
	_check_table()
	await _check_takes()
	await _check_places()
	await _open_bench(BENCH)
	_player.invulnerable = true
	await _check_bell()
	await _check_plate()
	await _check_torches()
	await _check_arena()
	await _check_fan()
	await _check_bomb()
	await _check_bump()
	await _check_enemies()
	await _check_bursts()
	await _check_lava()
	await _check_menus()
	_chapter.free()
	await _open_bench(LEASH_BENCH)
	await _check_block()
	_chapter.free()
	await _open_bench(UPGRADES_BENCH)
	await _check_ice()
	await _check_black_hole()
	_chapter.free()
	await _open_bench(FLOORS_BENCH)
	await _check_floors()
	await _check_landings()
	await _check_wait()
	await _check_guardian()
	await _check_colossus()
	await _check_gorilla()
	await _check_panther()
	await _check_scarecrow()
	await _check_gargoyle()
	await _check_mole()
	await _check_king()
	for number: int in OTHER_LAIRS:
		await _expect_warnings(await _open_lair(number))
	await _finish_checks("EFEITOS")


# --- Tabela, receitas e arquivos -------------------------------------------


func _check_table() -> void:
	var table: Dictionary = Sfx.SOUNDS
	var takes := {}
	for sound: StringName in table:
		for file: StringName in Sfx.files(sound):
			takes[file] = true
	var recipes := _names_in(FileAccess.get_file_as_string(RECIPES), "@recipe\\ndef (\\w+)\\(")
	var files := {}
	for file: String in ResourceLoader.list_directory(Sfx.FOLDER):
		files[StringName(file.get_basename())] = true
	var asked := {}
	for path: String in _askers("res://"):
		if path != PLAYER and not path.begins_with("res://tools/"):
			asked.merge(_names_in(FileAccess.get_file_as_string(path), '&"(\\w+)"'))
	_expect("sons sem receita: %s" % [_missing(takes, recipes)], recipes.has_all(takes.keys()))
	_expect("receitas sem uso: %s" % [_missing(recipes, takes)], takes.has_all(recipes.keys()))
	_expect("sons sem arquivo: %s" % [_missing(takes, files)], files.has_all(takes.keys()))
	_expect("arquivos sem uso: %s" % [_missing(files, takes)], takes.has_all(files.keys()))
	_expect("sons que ninguém pede: %s" % [_missing(table, asked)], asked.has_all(table.keys()))
	var silent: Array = takes.keys().filter(_is_silent)
	_expect("sons que não abrem: %s" % [silent], silent.is_empty())


## A importação do Godot pode cair no meio e deixar o WAV na lista sem o som dele.
func _is_silent(file: StringName) -> bool:
	var stream := load("%s%s.wav" % [Sfx.FOLDER, file]) as AudioStream
	return stream == null or stream.get_length() == 0.0


## Os nomes que o padrão acha no texto, como chaves.
func _names_in(text: String, pattern: String) -> Dictionary:
	var found := {}
	for result: RegExMatch in RegEx.create_from_string(pattern).search_all(text):
		found[StringName(result.get_string(1))] = true
	return found


func _missing(names: Dictionary, from: Dictionary) -> Array:
	return names.keys().filter(func(sound: StringName) -> bool: return not from.has(sound))


## Os scripts e as cenas da pasta e das que há nela: a voz de cada bicho está na cena dele.
func _askers(folder: String) -> Array[String]:
	var found: Array[String] = []
	for file: String in DirAccess.get_files_at(folder):
		if file.get_extension() in ["gd", "tscn"]:
			found.append(folder.path_join(file))
	for child: String in DirAccess.get_directories_at(folder):
		if not child.begins_with("."):
			found.append_array(_askers(folder.path_join(child)))
	return found


## Um som só repete uma tomada depois de tocar todas.
func _check_takes() -> void:
	for sound: StringName in Sfx.TAKES:
		var count: int = Sfx.TAKES[sound]
		var played: Array[AudioStream] = []
		for _i: int in count + 1:
			await _frames(1)
			Sfx.play(sound)
			played.append(_started(sound)[0].stream)
		var different := {}
		for take: AudioStream in played:
			different[take] = true
		_expect(
			"%s: %d tomadas que se revezam" % [sound, different.size()],
			different.size() == count and played[count] == played[0]
		)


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
	var playing := _started(SAMPLE)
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
	var playing := _started(SAMPLE)
	var full: float = Sfx.SOUNDS[SAMPLE][0]
	if playing.is_empty():
		_expect("som de quem está %s: nenhum" % what, bus == &"")
		return
	var volume := playing[0].volume_db
	_expect(
		"som de quem está %s: %s, %.1f dB" % [what, playing[0].bus, volume - full],
		playing[0].bus == bus and is_equal_approx(volume, full - loss)
	)


## As vozes que começaram a tocar o som neste tick.
func _started(sound: StringName) -> Array[AudioStreamPlayer]:
	var playing: Array[AudioStreamPlayer] = []
	for voice: AudioStreamPlayer in Sfx.get_children():
		if voice.get("sound") == sound and voice.get("tick") == Engine.get_physics_frames():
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


func _stream(sound: StringName) -> AudioStream:
	return load("%s%s.wav" % [Sfx.FOLDER, sound])


func _is_playing(sound: StringName) -> bool:
	for voice: AudioStreamPlayer in Sfx.get_children():
		if voice.playing and voice.get("sound") == sound:
			return true
	return false


func _check_bell() -> void:
	var screen := Vector2i(0, 0)
	var bell: JingleBell = _in_screen(screen, JingleBell)[0]
	await _place(_spot(screen, Vector2(9, 4)))
	_listen()
	bell.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("guizo golpeado", [&"jingle_orange", &"fence_down", &"fence_up"])
	_listen()
	bell.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("golpeado de novo", [&"jingle_blue", &"fence_down", &"fence_up"])
	# Em cima da barreira laranja, aberta, ela espera por ele para subir.
	await _go(Vector2i(16, 1))
	_listen()
	bell.take_hit(1, Vector2.UP)
	await _frames(TRAVEL)
	await _expect_heard("com ele na passagem", [&"fence_down"], [&"fence_up"])
	_listen()
	await _frames(SwitchDoor.KNOCK_TICKS)
	await _expect_heard("a ponta das estacas bate", [&"fence_knock"], [&"fence_up"])
	await _frames(SwitchDoor.KNOCK_HEARD)
	_listen()
	await _frames(SwitchDoor.KNOCK_TICKS)
	await _expect_heard("e cansa de bater", [], [&"fence_knock", &"fence_up"])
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
	for sound: StringName in [&"plate_last", &"fence_knock"]:
		_expect("%s nas três últimas marcas" % sound, _heard.count(sound) == TimedPlate.LAST_MARKS)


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
	await _push_left(block)
	await _expect_heard("bloco que tomba", [&"block_drag", &"block_drop"], [&"solved"])
	for _i: int in 12:
		if block.locked:
			break
		await _push_left(block)
	await _expect_heard("bloco no interruptor", [&"switch_lock", &"solved", &"fence_down"])


## Encosta no bloco pela direita e o empurra uma casa.
func _push_left(block: HeavyBlock) -> void:
	var side := Vector2(HeavyBlock.TOUCH_DISTANCE.x, -HeavyBlock.CENTER_HEIGHT)
	await _place(block.global_position + side, Vector2.LEFT, 2)
	_listen()
	await _hold(&"move_left", HeavyBlock.EFFORT_TICKS + HeavyBlock.TUMBLE_TICKS + 4)


## A escada soa para o lado a que leva. O buraco do andar de baixo, que não fere, soa
## diferente do que fere.
func _check_floors() -> void:
	await _go(Vector2i(17, 8))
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


## O pouso soa quando as patas encostam, e não quando o voo acaba. O da mola forte é mais fundo, e
## sobre um buraco não há pouso.
func _check_landings() -> void:
	await _go(Vector2i(30, 2))
	await _expect_jump(false, [&"jump", &"land"], [&"land_strong"])
	await _expect_jump(true, [&"jump_strong", &"land_strong"], [&"land"])
	_player.give_item(Item.Id.EARS)
	Loadout.assign(&"item_x", Item.Id.EARS)
	_listen()
	await _hold(&"item_x", 2)
	var ears := _player.belt.ears
	while ears.flying:
		await _frames(1)
	await _expect_heard("voo que acaba", [&"ears_flap", &"ears_warning", &"ears_spent"], [&"land"])
	await _frames(ceili(ears.lift_height))
	await _expect_heard("e patas no chão", [&"land"])
	_listen()
	_player.leap.jump(false)
	await _frames(2)
	_player.global_position = _center(Vector2i(37, 4))
	await _frames(PASSAGE)
	await _expect_heard("pulo que acaba num buraco", [&"jump", &"fall"], [&"land"])


func _expect_jump(strong: bool, expected: Array[StringName], silent: Array[StringName]) -> void:
	_listen()
	_player.leap.jump(strong)
	while _player.is_airborne():
		await _frames(1)
	_expect("no ar, ainda sem pouso", not _heard.has(expected[1]))
	await _expect_heard("e patas no chão", expected, silent)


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


## Parado, ele bate a pata e late duas vezes para quem joga. Um botão o cala na hora, e com
## inimigo na sala ele não reclama.
func _check_wait() -> void:
	var cell := Vector2i(4, 6)
	await _go(cell)
	await _hold(&"move_down", 2)
	_listen()
	await _frames(COMPLAINT)
	for sound: StringName in [&"paw_tap", &"hero_bark"]:
		var times := (PlayerArt.NAG_TAPS if sound == &"paw_tap" else PlayerArt.NAG_BARKS).size()
		_expect("espera: %d de %s" % [times, sound], _heard.count(sound) == times)
	await _hold(&"move_down", 2)
	_listen()
	for _i: int in COMPLAINT:
		if &"hero_bark" in _heard:
			break
		await _frames(1)
	await _hold(&"move_up", 2)
	_listen()
	await _frames(PASSAGE)
	await _expect_heard("um botão o cala", [], [&"hero_bark", &"paw_tap"])
	var foe := (load(ENEMIES + "minion.tscn") as PackedScene).instantiate() as Enemy
	_chapter.add_child(foe)
	_chapter.rooms.register(foe, cell)
	await _frames(COMPLAINT)
	await _expect_heard("com inimigo na sala", [], [&"hero_bark", &"paw_tap"])


## Prensado contra a parede, um corpo bate nela a cada tick, e só a primeira batida soa.
## Solto por um instante, ele volta a soar.
func _check_bump() -> void:
	var body := MomentumBody.new()
	body.motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	body.collision_mask = Layers.SCENERY
	var wall := StaticBody2D.new()
	wall.collision_layer = Layers.SCENERY
	for side: CollisionObject2D in [body, wall]:
		var shape := CollisionShape2D.new()
		shape.shape = RectangleShape2D.new()
		side.add_child(shape)
		_chapter.add_child(side)
	body.global_position = _player.global_position
	wall.global_position = body.global_position + Vector2(24.0, 0.0)
	for times: int in [1, 2]:
		if times == 1:
			_listen()
		for _i: int in 5:
			body.velocity = Vector2(600.0, 0.0)
			body.move_with_impacts()
			await _frames(1)
		await _frames(MomentumBody.BUMP_REST)
		_expect("prensado na parede, %d batida" % times, _heard.count(&"bump") == times)
	body.free()
	wall.free()


# --- Vozes -------------------------------------------------------------------


## Cada inimigo avisa o bote ou a granada com a voz dele, e nenhum bicho tem a de outro, nem
## a de um chefe. O tatu não avisa, porque só machuca ao encostar.
func _check_enemies() -> void:
	await _place(_spot(Vector2i(0, 0), Vector2(9, 4)))
	var owners := {}
	for file: String in ResourceLoader.list_directory(ENEMIES):
		if file.get_extension() != "tscn":
			continue
		var actor := (load(ENEMIES + file) as PackedScene).instantiate()
		if actor is Boss:
			var boss := actor as Boss
			_claim(owners, boss.wake_sound, boss.core_sheet)
			_claim(owners, boss.warning_sound, boss.core_sheet)
			if BODIES.has(file.get_basename()):
				_claim(owners, boss.charge_warning_sound, boss.core_sheet)
				_expect_body(boss, BODIES[file.get_basename()])
		elif actor is Enemy and not (actor as Enemy).contact_damage:
			await _expect_voice(actor as Enemy, owners)
		actor.free()


## A corrida soa uma vez por volta do desenho dela, nas duas folhas dele.
func _expect_body(boss: Boss, sounds: Array) -> void:
	_expect("%s bate com %s" % [boss.name, sounds[0]], boss.call("_slam_sound") == sounds[0])
	_expect("e corre com %s" % sounds[1], boss.charge_sound == sounds[1])
	for sheet: SpriteSheet in [boss.shell_sheet, boss.core_sheet]:
		_expect("uma volta de cada vez", sheet.duration(&"charge_down") == Boss.STRIDE_TICKS)


func _expect_voice(enemy: Enemy, owners: Dictionary) -> void:
	_chapter.add_child(enemy)
	enemy.global_position = _player.global_position + Vector2(0.0, TILE)
	_listen()
	enemy.call("_enter", Enemy.State.WINDUP)
	await _frames(1)
	await _expect_heard("aviso de %s" % enemy.name, [enemy.warning_sound])
	_claim(owners, enemy.warning_sound, enemy.art.sheet)


## A gosma estoura molhada, e o coco do macaco parte seco.
func _check_bursts() -> void:
	await _expect_burst("grenade.tscn", &"grenade_burst", &"coconut_crack")
	await _expect_burst("rock.tscn", &"coconut_crack", &"grenade_burst")


func _expect_burst(scene: String, sound: StringName, other: StringName) -> void:
	var thrown := (load(ENEMIES + scene) as PackedScene).instantiate() as Grenade
	_chapter.add_child(thrown)
	_listen()
	var target := _player.global_position + Vector2(0.0, 3.0 * TILE)
	thrown.launch(_player.global_position, 0.0, target)
	await _frames(GameMath.ticks(thrown.flight_time) + 1)
	await _expect_heard("estouro de %s" % scene, [sound], [other])


## A bolha de lava borbulha enquanto anda e, parada, cala.
func _check_lava() -> void:
	var trail := (load("res://mechanics/trail.tscn") as PackedScene).instantiate() as Trail
	trail.position = _player.position + Vector2(5.0 * TILE, 0.0)
	_player.get_parent().add_child(trail)
	var round_ticks := Trail.DROP_TICKS * Trail.BUBBLE_EVERY
	_listen()
	await _frames(2 * round_ticks)
	await _expect_heard("bolha de lava que anda", [&"lava_bubble"])
	_expect("uma vez a cada %d ticks" % round_ticks, _heard.count(&"lava_bubble") == 2)
	trail.walk_speed = 0.0
	await _frames(2)
	_listen()
	await _frames(round_ticks)
	await _expect_heard("bolha de lava parada", [], [&"lava_bubble"])
	trail.free()


## O gelo eterno estala enquanto esquenta, e cala quando cede.
func _check_ice() -> void:
	var ice := _chapter.obstacle_at("2") as EternalIce
	await _place(_center(Vector2i(34, 4)))
	_listen()
	ice.take_hit(1, Vector2.RIGHT, Hit.Kind.FIERCE_FIRE)
	await _frames(EternalIce.HEAT_TICKS + 4)
	_expect("cedendo, ele cala", not _is_playing(&"ice_strain"))
	await _expect_heard("gelo eterno que cede", [&"ice_strain", &"ice_melt"])


## O buraco negro sopra na sala dele. Quem pula ali é sugado, com um som mais longo que o da queda
## comum, e as Orelhas x2, que lutam contra ele, batem mais fundo que as comuns.
func _check_black_hole() -> void:
	await _place(_center(Vector2i(34, 4)))
	_listen()
	await _frames(BlackHole.DRONE_TICKS)
	await _expect_heard("buraco negro na outra sala", [], [&"void_pull"])
	await _place(_center(Vector2i(43, 4)))
	_listen()
	await _frames(BlackHole.DRONE_TICKS)
	await _expect_heard("buraco negro na sala", [&"void_pull"])
	_listen()
	_player.leap.jump(false)
	_player.global_position = _center(Vector2i(45, 4))
	await _frames(PitFall.SUCKED_TICKS)
	await _expect_heard("pulo sugado", [&"sucked"], [&"fall", &"land"])
	await _place(_center(Vector2i(43, 4)))
	_player.give_item(Item.Id.STRONG_EARS)
	Loadout.assign(&"item_x", Item.Id.EARS)
	_listen()
	await _hold(&"item_x", 2)
	await _expect_heard("voo das x2", [&"ears_flap_strong"], [&"ears_flap"])
	await _tap([&"item_x"])


## O botão que abre um menu também o fecha, e cada um dos dois soa. O Continuar soa uma vez.
func _check_menus() -> void:
	for key: Key in [KEY_ESCAPE, KEY_M, KEY_TAB]:
		var menu := OS.get_keycode_string(key)
		_listen()
		await _key(key)
		await _expect_heard("%s abre" % menu, [&"menu_confirm"], [&"menu_close"])
		_listen()
		await _key(key)
		await _expect_heard("%s fecha" % menu, [&"menu_close"], [&"menu_confirm"])
	await _key(KEY_ESCAPE)
	_listen()
	await _key(KEY_ENTER)
	await _expect_heard("Continuar", [&"menu_confirm"], [&"menu_close"])
	_expect("e solta o jogo", not get_tree().paused)


## Uma voz é de um desenho só. Os dois guardiões de gelo são o mesmo caranguejo.
func _claim(owners: Dictionary, sound: StringName, sheet: SpriteSheet) -> void:
	_expect("%s é só dele" % sound, owners.get_or_add(sound, sheet) == sheet)


# --- Chefes ------------------------------------------------------------------


## Abre a dungeon e entra na sala do chefe ou, com guard, na do miniboss, que acorda.
func _open_lair(number: int, guard := false) -> Boss:
	_chapter.free()
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_player.invulnerable = true
	var boss := _dungeon_boss(guard)
	_listen()
	await _place(_floor_of(_chapter.rooms.of_point(boss.global_position)))
	await _frames(GameMath.ticks(boss.wake_time))
	await _expect_heard("%s que acorda" % boss.name, [boss.wake_sound])
	return boss


## Espera o primeiro golpe que ele avisa. O da pantera vem logo que ela acorda.
func _expect_warning(boss: Boss) -> void:
	for _i: int in FIRST_WARNING:
		if boss.warning_sound in _heard:
			break
		await _frames(1)
	await _expect_heard("aviso de %s" % boss.name, [boss.warning_sound])


## A pancada pede um pulo, e a investida, sair da frente: cada uma avisa com o som dela. O da
## investida acaba quando ela parte.
func _expect_warnings(boss: Boss) -> void:
	var sounds := {
		Boss.State.SLAM_WINDUP: boss.warning_sound,
		Boss.State.CHARGE_WINDUP: boss.charge_warning_sound,
	}
	for state: Boss.State in sounds:
		var sound: StringName = sounds[state]
		var other: Array[StringName] = [boss.warning_sound, boss.charge_warning_sound]
		other.erase(sound)
		boss.call("_enter", Boss.State.APPROACH)
		_listen()
		boss.call("_enter", state)
		await _frames(1)
		await _expect_heard("aviso de %s" % boss.name, [sound], other)
	var length := _stream(boss.charge_warning_sound).get_length()
	_expect("e o da investida cabe nela: %.2f s" % length, length <= boss.charge_windup_time)


## O galope soa a cada volta enquanto a pantera corre, e cala quando ela bate na parede. O
## frisbee que trava, ela que ronrona, o tremor e a volta soam nessa ordem.
func _check_panther() -> void:
	var boss := await _open_lair(PANTHER) as Panther
	await _expect_warning(boss)
	while boss.get("_state") != Boss.State.CHARGE:
		await _frames(1)
	_listen()
	var ticks := 0
	while boss.get("_state") == Boss.State.CHARGE:
		ticks += 1
		await _frames(1)
	await _expect_heard("pantera que corre e bate", [&"boss_charge", &"wall_slam"])
	var strides := _heard.count(&"boss_charge")
	_expect(
		"galope em %d ticks: %d voltas" % [ticks, strides],
		absi(strides - ceili(float(ticks) / Boss.STRIDE_TICKS)) <= 1
	)
	_listen()
	await _frames(Boss.STRIDE_TICKS)
	await _expect_heard("e parada", [], [&"boss_charge"])
	var socket := _find(DiscSocket) as DiscSocket
	var disc := Boomerang.new()
	disc.thrower = _player
	_player.get_parent().add_child(disc)
	# Preso, ele não voa. Solto na sala, voltaria à mão antes de o encaixe se abrir.
	disc.set("_socket", socket)
	_listen()
	socket.take(disc)
	await _frames(1)
	await _expect_heard("frisbee que trava", [&"disc_lock"], [&"panther_charmed"])
	await _frames(Panther.PURR_LAG + 1)
	await _expect_heard("e ela ronrona", [&"panther_charmed"], [&"disc_loose"])
	_listen()
	await _frames(socket.ticks_left() - DiscSocket.LOOSE_TICKS + 1)
	await _expect_heard("ele treme", [&"disc_loose"], [&"disc_free"])
	_listen()
	await _frames(DiscSocket.LOOSE_TICKS)
	await _expect_heard("e se solta", [&"disc_free"])


## A casca de gelo parte e volta como gelo, e só com ela a pancada das pinças tem gelo.
func _check_guardian() -> void:
	var boss := await _open_lair(ChapterData.TUTORIAL)
	await _check_shell("casca de gelo", boss, Hit.Kind.FIRE, &"shell_break", &"shell_regrow")
	await _expect_slam(boss, "com a casca", [&"slam_ice", &"wave_roll"], [&"boss_slam"])
	boss.take_hit(1, Vector2.DOWN, Hit.Kind.FIRE)
	await _expect_slam(boss, "e sem ela", [&"boss_slam", &"wave_roll"], [&"slam_ice"])
	await _expect_warnings(boss)


func _expect_slam(
	boss: Boss, what: String, expected: Array[StringName], silent: Array[StringName]
) -> void:
	_listen()
	boss.call("_slam")
	await _frames(1)
	await _expect_heard("pancada %s" % what, expected, silent)


## A de pedra, como pedra, e a pancada solta a onda que corre a sala.
func _check_colossus() -> void:
	var boss := await _open_lair(KING, true)
	await _check_shell("casca de pedra", boss, Hit.Kind.BLAST, &"armor_break", &"stone_regrow")
	await _expect_slam(boss, "do colosso", [&"boss_slam", &"wave_roll"], [&"slam_ice"])
	await _expect_warnings(boss)


## A pedra e os cocos têm avisos diferentes. O ronco diz que dá para subir, engasga no fim, e o tapa
## avisa com uma voz só dele.
func _check_gorilla() -> void:
	var boss := await _open_lair(GORILLA) as Gorilla
	var volley: String = Gorilla.VOLLEYS[0]
	var rock: Array[StringName] = [&"ape_throw_warn", &"ape_throw"]
	var nuts: Array[StringName] = [&"ape_coco_warn", &"ape_throw"]
	await _until_phase(boss, Gorilla.Phase.WAIT)
	await _expect_heard("gorila que pula para o pilar", [&"ape_leap", &"ape_land"])
	for what: String in volley:
		_listen()
		await _until_phase(boss, Gorilla.Phase.WINDUP)
		await _until_phase(boss, Gorilla.Phase.THROW)
		await _frames(Gorilla.THROW_TICKS - 2)
		var other := &"ape_coco_warn" if what == "R" else &"ape_throw_warn"
		await _expect_heard("lance %s" % what, rock if what == "R" else nuts, [other])
	_listen()
	await _until_phase(boss, Gorilla.Phase.DOZE)
	await _frames(Gorilla.SNORE_TICKS * 2)
	await _expect_heard("ele se cansa e ronca", [&"ape_tired", &"ape_snore"], [&"ape_stir"])
	_listen()
	await _until_phase(boss, Gorilla.Phase.RISE)
	await _expect_heard("e engasga antes de acordar", [&"ape_stir"], [boss.snap_warning_sound])
	await _until_phase(boss, Gorilla.Phase.WAIT)
	await _climb_to(boss)
	await _until_phase(boss, Gorilla.Phase.SHOVE)
	await _frames(Gorilla.SHOVE_RELEASE)
	await _expect_heard("o empurrão", [boss.snap_sound], [boss.snap_warning_sound])
	await _until_phase(boss, Gorilla.Phase.DOZE)
	await _climb_to(boss)
	boss.take_hit(boss.doze_damage_cap, Vector2.UP, Hit.Kind.SWORD)
	await _until_phase(boss, Gorilla.Phase.SNAP)
	await _expect_heard("o tapa", [boss.snap_warning_sound, boss.snap_sound], [&"ape_throw"])


func _climb_to(boss: Gorilla) -> void:
	_listen()
	var perch: Perch = boss.get("_perch")
	await _place(perch.floor_area().get_center() + Vector2(0.0, 50.0), Vector2.ZERO, 1)


func _until_phase(boss: Gorilla, phase: Gorilla.Phase) -> void:
	for _i: int in LONG_WAIT:
		if boss.get("_phase") == phase:
			return
		await _frames(1)
	_expect("o gorila chega à fase %s" % Gorilla.Phase.keys()[phase], false)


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


## O fogo do anel já está no som de acordar. O anel apagado volta de uma vez, sem o som de casca
## nenhuma antes.
func _check_scarecrow() -> void:
	var boss := await _open_lair(SCARECROW)
	await _expect_heard("anel que acende com ele", [], [&"ring_relight"])
	_listen()
	boss.call("_break_shell", &"fire_out")
	await _frames(GameMath.ticks(boss.shell_regrow_time) - 2)
	await _expect_heard(
		"anel apagado", [&"fire_out"], [&"ring_relight", &"shell_regrow", &"stone_regrow"]
	)
	_listen()
	await _frames(2)
	await _expect_heard("anel que volta", [&"ring_relight"])
	await _expect_warnings(boss)


## As asas soam a cada volta do desenho enquanto a gárgula voa, e calam quando ela pousa.
func _check_gargoyle() -> void:
	var boss := await _open_lair(GARGOYLE) as Gargoyle
	var cycle := boss.core_sheet.duration(&"fly_down")
	_expect("uma batida por volta do desenho", cycle == Gargoyle.WING_TICKS)
	await _expect_warning(boss)
	var flaps := _heard.count(&"wing_flap")
	_expect(
		"%d batidas de asa em círculos" % flaps, flaps == GameMath.ticks(boss.circle_time) / cycle
	)
	while not boss.is_perched():
		await _frames(1)
	_listen()
	await _frames(2 * cycle)
	await _expect_heard("gárgula pousada", [], [&"wing_flap"])


## A terra soa enquanto o monte corre, e cala quando ele para e o capacete sobe. A manivela
## range, trava e solta a pedra, que soa até a batida.
func _check_mole() -> void:
	var boss := await _open_lair(MOLE) as DrillMole
	await _expect_warning(boss)
	var rounds := _heard.count(&"tunnel")
	_expect("%d voltas da terra que corre" % rounds, rounds >= 1)
	_listen()
	await _frames(GameMath.ticks(boss.warn_time) - 2)
	await _expect_heard("monte que treme", [], [&"tunnel"])
	_listen()
	(_find(WallCrank) as WallCrank).turn()
	await _frames(WallCrank.TURN_TICKS + 4)
	await _expect_heard("manivela", [&"switch_lock", &"rock_fall"], [&"rock_crash"])
	FallingHazard.clear(get_tree())
	await _expect_drop(boss, "_on_crank_turned", Boulder.TICKS, &"rock_fall", &"rock_crash")


## A queda soa do alvo no chão até a batida, e cala se a coisa some antes.
func _expect_drop(
	boss: Boss, drop: String, ticks: int, fall: StringName, crash: StringName
) -> void:
	var length := _stream(fall).get_length()
	_expect("%s dura %d ticks" % [fall, ticks], absf(length * 60.0 - ticks) <= 1.0)
	_listen()
	boss.call(drop)
	await _frames(ticks - 2)
	await _expect_heard("%s de %s" % [drop, boss.name], [fall], [crash])
	await _frames(2)
	await _expect_heard("e a batida", [crash])
	boss.call(drop)
	await _frames(2)
	FallingHazard.clear(get_tree())
	_expect("sumiu no ar, calou", not _is_playing(fall))


## A armadura do Rei de Ferro parte e se refaz como ferro, e chia quando esfria, que é
## quando o foguete volta a servir.
func _check_king() -> void:
	var boss := await _open_lair(KING) as IronKing
	await _expect_drop(boss, "_drop_blade", IronKing.BLADE_TICKS, &"blade_fall", &"blade_stick")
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
	await _expect_warnings(boss)
