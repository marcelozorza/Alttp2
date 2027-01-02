extends PlayTest
## Teste da música (audio/music.gd), rodado pelo Godot sem tela junto com o
## teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/music_test.tscn
##
## Confere que cada tema de dungeon, cada chefe e cada tela tem a faixa dele,
## sem arquivo sobrando, e que cada faixa, ao chegar ao fim, volta ao ponto de
## repetição sem estalo. Passa por todas as salas de todas as dungeons: a faixa é uma
## só, sem recomeçar, menos na sala do chefe. Depois joga e confere o que toca em cada
## momento: menu, mundo, dungeon, chefe, pausa no meio da troca, vitória e derrota.
## Cada conferência imprime uma linha, e a última diz quantas falharam. Não muda nada
## no projeto.

## Faixas que as telas pedem pelo nome.
const SCREEN_TRACKS: Array[StringName] = [&"title", &"overworld", &"victory", &"ending", &"defeat"]
## A que toca no lugar da luta da pantera enquanto o frisbee está preso.
const GUEST := &"lullaby"
## A única que toca uma vez e termina.
const ONCE := &"ending"
## O canil: tema próprio e um chefe da segunda metade do jogo.
const CHAPTER := 4
## Quadros até a troca de faixa acabar.
const SWITCH := 40
## Quadros até a música da luta sumir, com o chefe vencido ou fora da sala dele.
const BOSS_FADE := 90
## Quadros até a música da tela de fim entrar, depois da comemoração.
const END_SCREEN := 130
## Segundos ouvidos antes e depois da repetição, para procurar estalo.
const EAR := 0.2
## Quantas vezes o salto entre duas amostras na repetição pode passar do maior
## salto em volta dela.
const CLICK := 1.5

var _screen: Node


func _run() -> void:
	_check_files()
	await _check_menu_and_world()
	await _check_rooms()
	await _check_chapter()
	await _check_defeat()
	await _finish_checks("MÚSICA")


## Nome da faixa no ar, mesmo em pausa, ou vazio no silêncio.
func _playing() -> StringName:
	var player: AudioStreamPlayer = Music.get("_player")
	if not player.playing and not player.stream_paused:
		return &""
	return StringName(player.stream.resource_path.get_file().get_basename())


func _expect_track(moment: String, track: StringName) -> void:
	var now := _playing()
	_expect("%s: %s" % [moment, now if now else &"silêncio"], now == track)


# --- Arquivos -------------------------------------------------------------


func _check_files() -> void:
	var asked := {}
	for track: StringName in SCREEN_TRACKS:
		asked[track] = "tela"
	for number: int in ChapterData.count() + 1:
		asked[StringName(DungeonTheme.for_chapter(number).name)] = "dungeon %d" % number
	for path: String in MapLegend.BOSSES.values():
		var boss := (load(path) as PackedScene).instantiate() as Boss
		asked[boss.music] = path
		boss.free()
	asked[Panther.LULLABY] = "a pantera calma"
	var folder: String = Music.FOLDER
	for file: String in ResourceLoader.list_directory(folder):
		if file.get_extension() == "ogg":
			var track := StringName(file.get_basename())
			_expect("%s é pedida por alguém" % track, asked.has(track))
			asked.erase(track)
			_check_end(track, load(folder.path_join(file)) as AudioStreamOggVorbis)
	_expect("nenhuma faixa pedida ficou sem arquivo: %s" % [asked.keys()], asked.is_empty())


## Toca o fim da faixa pelo motor de som do Godot e ouve a passagem.
func _check_end(track: StringName, stream: AudioStreamOggVorbis) -> void:
	if track == ONCE:
		_expect("%s toca uma vez" % track, not stream.loop)
		return
	var rate := AudioServer.get_mix_rate()
	var playback := stream.instantiate_playback()
	playback.start(stream.get_length() - EAR)
	var sound := playback.mix_audio(1.0, int(2.0 * EAR * rate))
	var returned := playback.get_playback_position() - stream.loop_offset
	_expect(
		"%s volta a %.2f s" % [track, stream.loop_offset],
		stream.loop and playback.get_loop_count() == 1 and absf(returned - EAR) < 0.02
	)
	var seam := int(EAR * rate)
	var near := 0.0
	var around := 0.0
	for index: int in range(1, sound.size()):
		var jump := (sound[index] - sound[index - 1]).length()
		if absi(index - seam) < rate * 0.003:
			near = maxf(near, jump)
		else:
			around = maxf(around, jump)
	_expect(
		"%s repete sem estalo (%.3f, em volta %.3f)" % [track, near, around], near <= around * CLICK
	)


# --- Telas ----------------------------------------------------------------


## Abre uma tela no lugar da anterior.
func _open_screen(path: String) -> void:
	_close_screen()
	_screen = (load(path) as PackedScene).instantiate()
	get_tree().root.add_child(_screen)
	await _frames(SWITCH)


func _close_screen() -> void:
	get_tree().paused = false
	if _screen:
		_screen.free()
	_screen = null


func _check_menu_and_world() -> void:
	await _open_screen(Flow.TITLE_SCENE)
	_expect_track("tela de título", &"title")
	var player: AudioStreamPlayer = Music.get("_player")
	var playback := player.get_stream_playback()
	await _open_screen(Flow.SEED_SCENE)
	_expect_track("tela da semente", &"title")
	_expect("a faixa do menu segue sem recomeçar", player.get_stream_playback() == playback)
	Progress.start_new()
	await _open_screen(Flow.OVERWORLD_SCENE)
	_expect_track("mundo", &"overworld")


# --- Dungeon --------------------------------------------------------------


func _open_dungeon(number := CHAPTER) -> void:
	_close_screen()
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_screen = _chapter
	_player.invulnerable = true
	await _frames(SWITCH)


func _check_rooms() -> void:
	for number: int in ChapterData.count() + 1:
		await _check_rooms_of(number)
	for number: int in ChapterData.TEST_NAMES:
		await _check_rooms_of(number)


## Uma faixa só em todas as salas, sem recomeçar, e a do chefe na sala dele, a última.
func _check_rooms_of(number: int) -> void:
	await _open_dungeon(number)
	var track := StringName(_chapter.theme_of(_here()).name)
	_expect_track("dungeon %d" % number, track)
	var player: AudioStreamPlayer = Music.get("_player")
	var playback := player.get_stream_playback()
	var boss := _dungeon_boss()
	var lair := _chapter.rooms.of_point(boss.global_position)
	var others := _chapter.rooms.all_of(_chapter.map).filter(
		func(room: Rect2i) -> bool: return room != lair
	)
	var restarts := 0
	for room: Rect2i in others:
		await _place(_floor_of(room), Vector2.ZERO, 2)
		if _chapter.rooms.current != room or player.get_stream_playback() != playback:
			restarts += 1
	_expect(
		"dungeon %d: a mesma faixa nas %d salas, %d trocas" % [number, others.size(), restarts],
		restarts == 0
	)
	await _place(_floor_of(lair), Vector2.ZERO, SWITCH)
	_expect_track("sala do chefe da dungeon %d" % number, boss.music)
	await _place(_floor_of(others[0]), Vector2.ZERO, BOSS_FADE)
	_expect_track("de volta às outras salas", track)


func _check_chapter() -> void:
	await _open_dungeon()
	_expect_track("dungeon", &"kennel")
	var start := _player.global_position
	var boss := _dungeon_boss()
	var arena := _chapter.rooms.pixels(_chapter.rooms.of_point(boss.global_position))
	var door := arena.get_center() + Vector2(0.0, 96.0)
	await _place(door, Vector2.UP, SWITCH)
	_expect_track("sala do chefe", &"boss_late")
	var player: AudioStreamPlayer = Music.get("_player")
	var fight := player.get_stream_playback()
	await _place(start, Vector2.UP, BOSS_FADE / 2)
	await _place(door, Vector2.UP, SWITCH)
	_expect("quem volta logo ouve a mesma luta", player.get_stream_playback() == fight)
	_expect("e no volume de antes", is_equal_approx(player.volume_linear, 1.0))
	await _place(start, Vector2.UP, BOSS_FADE)
	_expect_track("fora da sala do chefe", &"kennel")
	# A pausa no meio da troca segura a troca, e não só a faixa.
	await _place(door, Vector2.UP, SWITCH / 4)
	Music.set_paused(true)
	await _frames(SWITCH)
	_expect_track("pausa no meio da troca", &"kennel")
	Music.set_paused(false)
	await _frames(SWITCH)
	_expect_track("depois da pausa", &"boss_late")
	await _check_interruption(boss.music)
	boss.call("_die")
	await _frames(BOSS_FADE)
	_expect_track("chefe vencido", &"")
	await _place((_find(Relic) as Relic).global_position, Vector2.UP, SWITCH)
	_expect_track("toque da relíquia", &"")
	await _frames(END_SCREEN)
	_expect_track("dungeon vencida", &"victory")
	var end_screen: EndScreen = _chapter.get("_end_screen")
	end_screen.show_victory("", "", "", 0)
	await _frames(END_SCREEN)
	_expect_track("jogo vencido", &"ending")


## A pantera se acalma: a luta para como um disco que alguém segura, a canção de ninar toca no lugar
## dela, e a luta volta a girar de onde parou.
func _check_interruption(fight: StringName) -> void:
	var player: AudioStreamPlayer = Music.get("_player")
	var guest: AudioStreamPlayer = Music.get("_guest")
	Music.interrupt(&"kennel", GUEST)
	await _frames(SWITCH)
	_expect("só a faixa pedida se interrompe", player.playing and not guest.playing)
	Music.interrupt(fight, GUEST)
	await _frames(SWITCH / 4)
	_expect("interrompida, ela perde a rotação", player.playing and player.pitch_scale < 0.9)
	await _frames(SWITCH)
	var held := player.get_playback_position()
	_expect("e dá a vez à canção", guest.playing and not player.playing)
	Music.set_paused(true)
	await _frames(SWITCH)
	_expect("a pausa cala a canção", not guest.playing and not player.playing)
	Music.set_paused(false)
	_expect("e a devolve, sem a luta", guest.playing and not player.playing)
	var sung := guest.get_playback_position()
	Music.resume()
	await _frames(SWITCH)
	var back := player.get_playback_position()
	_expect("a luta volta de onde parou", player.playing and back >= held and back < held + 5.0)
	_expect(
		"na rotação e no volume de antes, sem a canção",
		(
			is_equal_approx(player.pitch_scale, 1.0)
			and is_equal_approx(player.volume_linear, 1.0)
			and not guest.playing
		)
	)
	Music.interrupt(fight, GUEST)
	await _frames(BOSS_FADE)
	_expect("da outra vez a canção segue adiante", guest.get_playback_position() >= sung)
	Music.play(&"defeat")
	Music.resume()
	await _frames(SWITCH)
	_expect_track("outra faixa no meio da canção", &"defeat")
	_expect("e a canção se cala", not guest.playing)
	Music.interrupt(&"defeat", GUEST)
	Music.stop()
	Music.resume()
	await _frames(SWITCH)
	_expect_track("silêncio pedido no meio da freada", &"")
	_expect("e a canção não entra", not guest.playing)
	Music.play(fight)
	await _frames(SWITCH)
	_expect("a faixa que volta gira inteira", is_equal_approx(player.pitch_scale, 1.0))


func _check_defeat() -> void:
	await _open_dungeon()
	_player.invulnerable = false
	_player.take_hit(_player.health, Vector2.DOWN)
	await _frames(SWITCH)
	_expect_track("queda", &"")
	await _frames(SWITCH)
	_expect_track("tela de derrota", &"defeat")
	_close_screen()
