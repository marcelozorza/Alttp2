extends PlayTest
## Os menus do jogo inteiro, a partir da tela de título, com teclas e mouse de
## verdade. Rodado pelo Godot sem tela junto com o teste de fumaça
## (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/menu_test.tscn
##
## Confere em que botão está o foco depois de cada tecla, movimento e clique, e
## que uma direção que já vinha apertada do jogo não anda no menu que abre.

const STAGE := preload("res://stage/stage.tscn")
## Quadros da cortina que fecha, da tela que entra e da cortina que abre.
const CHANGE := 70
## Quadros da queda até os botões da derrota responderem.
const DEFEAT := 130
## As opções do título sem partida salva (pedido de Marcelo em 2026-12-26).
const TITLE_OPTIONS := ["Novo jogo", "Randomizado", "Opções", "Sair"]
const TEMPLE := -4
## Vezes que uma tecla segurada se repete.
const REPEATS := 8
## Uma partida do modo randomizado.
const SEED := 123456
## Um ponto da tela sem botão nenhum.
const NOWHERE := Vector2(40.0, 330.0)
## Os shaders que já estão na tela quando a cortina abre: os da janela, do título, do mundo
## e da luz.
const AT_OPENING: Array[String] = [
	"res://stage/present.gdshader",
	"res://ui/clouds.gdshader",
	"res://ui/gleam.gdshader",
	"res://ui/spotlight.gdshader",
	"res://world/lighting/body.gdshader",
	"res://world/lighting/lighting.gdshader",
	"res://world/lighting/wall_shadows.gdshader",
	"res://world/overworld/fish.gdshader",
	"res://world/overworld/ground.gdshader",
	"res://world/overworld/sway.gdshader",
]

var _stage := STAGE.instantiate() as Stage


func _scene() -> Node:
	return _stage.scene()


func _run() -> void:
	get_tree().root.add_child(_stage)
	await _frames(CHANGE)
	_check_first_looks("res://")
	await _check_title()
	await _check_way_out()
	await _check_pause()
	await _check_volume()
	_check_saved_volume()
	await _check_start_button()
	await _check_cancel_button()
	await _check_lost_pad()
	await _check_held_sword()
	await _check_held_sound()
	await _check_close()
	await _check_defeat()
	await _check_seed()
	await _check_hints()
	for number: int in [0, SEED]:
		await _check_clock(number)
	await _finish_checks("MENUS")


# --- As telas -------------------------------------------------------------


## Um shader novo entra em FirstLooks ou, se já aparece com a cortina fechada, em AT_OPENING.
func _check_first_looks(folder: String) -> void:
	for file: String in DirAccess.get_files_at(folder):
		var path := folder.path_join(file)
		if file.ends_with(".gdshader") and not path in AT_OPENING:
			_expect("%s é montado antes de aparecer" % file, load(path) in FirstLooks.SHADERS)
	for child: String in DirAccess.get_directories_at(folder):
		if not child.begins_with("."):
			_check_first_looks(folder.path_join(child))


func _check_title() -> void:
	_focus_is("o título abre em", "Novo jogo")
	await _key(KEY_DOWN)
	_focus_is("para baixo leva a", "Randomizado")
	await _key(KEY_UP)
	_focus_is("para cima volta a", "Novo jogo")
	await _point_at("Randomizado")
	_focus_is("o mouse leva o foco a", "Randomizado")
	await _click(NOWHERE)
	_focus_is("o clique fora dos botões deixa o foco em", "Randomizado")
	await _key(KEY_DOWN)
	_focus_is("e as teclas seguem dali para", "Opções")
	var options := _scene().find_children("*", "Button", true, false).filter(
		func(button: Button) -> bool: return button.is_visible_in_tree()
	)
	var texts := options.map(func(button: Button) -> String: return button.text)
	_expect("o título só tem %s" % [TITLE_OPTIONS], texts == TITLE_OPTIONS)
	var version := "v%s" % ProjectSettings.get_setting("application/config/version")
	var labels := _scene().find_children("*", "Label", true, false).filter(
		func(label: Label) -> bool: return label.is_visible_in_tree() and label.text == version
	)
	var screen := Rect2(Vector2.ZERO, _scene().get_viewport_rect().size)
	_expect(
		"e a versão do projeto, %s, inteira na tela" % version,
		labels.size() == 1 and screen.encloses((labels[0] as Label).get_global_rect())
	)
	await _click(_middle_of("Randomizado"))
	await _frames(CHANGE)
	_expect("o clique abre a tela da semente", _button("Sortear de novo") != null)


## A saída do templo fica logo abaixo de onde o Giorgino entra. O S anda e, no título, desce.
func _check_way_out() -> void:
	await _open_temple()
	await _send_key(KEY_S, true)
	for _i: int in CHANGE * 4:
		if not is_instance_valid(_chapter):
			break
		await _send_key(KEY_S, true, true)
	await _repeat(KEY_S, CHANGE)
	_focus_is("quem sai segurando para baixo acha o título em", "Novo jogo")
	await _send_key(KEY_S, false)
	await _send_key(KEY_S, true)
	await _repeat(KEY_S, TITLE_OPTIONS.size() - 2)
	await _send_key(KEY_S, false)
	await _frames(2)
	_focus_is("a tecla apertada de novo anda e se repete até", "Sair")


func _check_pause() -> void:
	await _open_temple()
	await _key(KEY_ESCAPE)
	_expect("a pausa para o jogo", get_tree().paused)
	_focus_is("a pausa abre em", "Continuar")
	await _key(KEY_ESCAPE)
	_expect("a mesma tecla solta o jogo", not get_tree().paused)
	await _key(KEY_ESCAPE)
	await _key(KEY_ENTER)
	_expect("Continuar solta o jogo", not get_tree().paused)


## A pausa acerta o volume da música e o dos efeitos, e a música só toca, com o jogo
## parado, enquanto a linha dela é a escolhida.
func _check_volume() -> void:
	var mix := _loudness(Levels.MUSIC)
	await _key(KEY_ESCAPE)
	_expect("a pausa para a música", _music_waits())
	await _key(KEY_DOWN)
	await _key(KEY_DOWN)
	_focus_is("duas vezes para baixo leva a", OptionsRows.TEXT)
	await _key(KEY_ENTER)
	_focus_is("e as opções abrem em", "Música")
	_expect("na linha dela a música se ouve", not _music_waits())
	await _key(KEY_LEFT)
	_expect("para a esquerda baixa um passo", Levels.of(Levels.MUSIC) == Levels.TOP - 1)
	_expect("e a música sai mais baixa", _loudness(Levels.MUSIC) < mix)
	await _key(KEY_RIGHT)
	await _key(KEY_RIGHT)
	_expect("no dez a música volta à mixagem", is_equal_approx(_loudness(Levels.MUSIC), mix))
	await _key(KEY_DOWN)
	_focus_is("para baixo leva a", "Efeitos")
	_expect("e a música para de novo", _music_waits())
	await _key(KEY_ENTER)
	_expect("confirmar no dez leva os efeitos ao zero", _loudness(Levels.SOUNDS) == 0.0)
	await _key(KEY_LEFT)
	_expect("e abaixo do zero não há nada", Levels.of(Levels.SOUNDS) == 0)
	var row := _button("Efeitos").get_global_rect()
	await _click(Vector2(row.end.x - 2.0, row.get_center().y))
	_expect("o clique na última barra volta ao dez", Levels.of(Levels.SOUNDS) == Levels.TOP)
	await _key(KEY_ESCAPE)
	_focus_is("Esc nas opções volta à pausa, em", OptionsRows.TEXT)
	_expect("e o jogo segue parado", get_tree().paused and _music_waits())
	await _key(KEY_ESCAPE)
	_expect("fechar a pausa devolve a música", not _music_waits())


## As opções são as mesmas na pausa do mundo. O Start do controle, que também confirma nos
## menus, fecha a pausa em qualquer botão, e nas opções volta um passo.
func _check_start_button() -> void:
	Progress.start_new()
	for path: String in [Flow.OVERWORLD_SCENE, Flow.CHAPTER_SCENE]:
		RunSettings.chapter = 1
		Flow.open(get_tree(), path)
		await _frames(CHANGE)
		_enter_chapter()
		var where := path.get_file()
		await _pad(JOY_BUTTON_START)
		_focus_is("%s: o Start abre a pausa em" % where, "Continuar")
		for _i: int in 3:
			await _pad(JOY_BUTTON_DPAD_DOWN)
		_focus_is("%s: a última da pausa é" % where, OptionsRows.TEXT)
		await _pad(JOY_BUTTON_A)
		_focus_is("%s: as opções abrem em" % where, "Música")
		for _i: int in 2:
			await _pad(JOY_BUTTON_DPAD_DOWN)
		_focus_is("%s: nelas está o" % where, "Teclado")
		await _pad(JOY_BUTTON_START)
		_focus_is("%s: o Start nas opções volta a" % where, OptionsRows.TEXT)
		await _pad(JOY_BUTTON_DPAD_UP)
		var leave := Flow.leave_text(_chapter == null)
		_focus_is("%s: acima está" % where, leave)
		await _pad(JOY_BUTTON_START)
		_expect("%s: o Start em %s só fecha a pausa" % [where, leave], not get_tree().paused)
		await _frames(CHANGE)
		_expect("%s: e não sai" % where, _scene().scene_file_path == path)


## O botão que cancela, o A do SNES, volta um passo em toda tela: das opções à pausa, da
## pergunta ao botão e da pausa ao jogo. O A também é botão de item, e fechar a pausa não o usa.
func _check_cancel_button() -> void:
	Flow.open(get_tree(), Flow.TITLE_SCENE)
	await _frames(CHANGE)
	await _pad(JOY_BUTTON_A)
	_focus_is("no controle, novo jogo pergunta em", "Com dicas")
	await _pad(JOY_BUTTON_B)
	_focus_is("e o cancelar volta a", "Novo jogo")
	Progress.start_new()
	for path: String in [Flow.OVERWORLD_SCENE, Flow.CHAPTER_SCENE]:
		Flow.open(get_tree(), path)
		await _frames(CHANGE)
		_enter_chapter()
		var where := path.get_file()
		var player := Player.find(get_tree())
		player.restore(Item.bit(Item.Id.SPRING), player.max_health)
		Progress.run_ticks += 60 * Engine.physics_ticks_per_second
		await _pad(JOY_BUTTON_START)
		for _i: int in 3:
			await _pad(JOY_BUTTON_DPAD_DOWN)
		await _pad(JOY_BUTTON_A)
		await _pad(JOY_BUTTON_B)
		_focus_is("%s: o cancelar nas opções volta a" % where, OptionsRows.TEXT)
		if _chapter == null:
			await _pad(JOY_BUTTON_DPAD_UP)
			await _pad(JOY_BUTTON_A)
			_focus_is("%s: sair sem ter salvo pergunta" % where, LeaveButton.ASKING)
			await _pad(JOY_BUTTON_B)
			_focus_is("%s: e o cancelar volta a" % where, Flow.leave_text(true))
		_expect("%s: com a pausa aberta" % where, get_tree().paused)
		var jumped := await _jumps_after(player, JOY_BUTTON_B)
		_expect("%s: o cancelar fecha a pausa" % where, not get_tree().paused)
		_expect("%s: e não usa o item do A" % where, not jumped)
		_expect("%s: que no jogo pula" % where, await _jumps_after(player, JOY_BUTTON_B))
		await _frames(CHANGE)


## Se o Giorgino sai do chão logo depois do botão.
func _jumps_after(player: Player, button: JoyButton) -> bool:
	await _pad(button)
	var jumped := player.is_airborne()
	for _i: int in 4:
		await _frames(1)
		jumped = jumped or player.is_airborne()
	return jumped


## O controle que cai e a janela que perde o foco param o jogo, e o controle que volta não o
## solta. Com o Giorgino sem vida, quem aparece é a derrota.
func _check_lost_pad() -> void:
	Progress.start_new()
	for path: String in [Flow.OVERWORLD_SCENE, Flow.CHAPTER_SCENE]:
		Flow.open(get_tree(), path)
		await _frames(CHANGE)
		_enter_chapter()
		var where := path.get_file()
		Input.joy_connection_changed.emit(0, false)
		await _frames(2)
		_expect("%s: o controle que cai para o jogo" % where, get_tree().paused)
		_focus_is("%s: na pausa, em" % where, "Continuar")
		Input.joy_connection_changed.emit(0, true)
		await _frames(2)
		_expect("%s: e volta com o jogo parado" % where, get_tree().paused)
		await _pad(JOY_BUTTON_START)
		get_tree().root.propagate_notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
		await _frames(2)
		_expect("%s: a janela sem foco também" % where, get_tree().paused)
		await _pad(JOY_BUTTON_START)
		_expect("%s: e o Start solta" % where, not get_tree().paused)
	_player.take_hit(1000, Vector2.DOWN)
	await _frames(2)
	Input.joy_connection_changed.emit(0, false)
	_expect("caído, ele não abre a pausa", not get_tree().paused)
	await _frames(DEFEAT)
	_focus_is("e a derrota abre em", "Tentar de novo")


## O botão da espada solto com a pausa aberta não solta o giro ao voltar.
func _check_held_sword() -> void:
	await _open_temple()
	_player.waits_release = false
	await _send_pad(JOY_BUTTON_A, true)
	await _frames(GameMath.ticks(_player.sword.charge_time) + 4)
	_expect("segurando, a espada carrega", _player.sword.is_charged())
	await _pad(JOY_BUTTON_START)
	await _send_pad(JOY_BUTTON_A, false)
	await _pad(JOY_BUTTON_START)
	_expect("o botão solto na pausa desfaz a carga", not _player.sword.is_charging())
	_expect("e nenhum golpe sai", not get_tree().paused and not _player.sword.is_out())


## O som do jogo para com a pausa e segue de onde parou, e o do menu toca por cima dela.
func _check_held_sound() -> void:
	await _open_temple()
	Sfx.play(&"explosion")
	var boom := _voice_of(&"explosion")
	for key: Key in [KEY_ESCAPE, KEY_TAB]:
		var what := "pausa" if key == KEY_ESCAPE else "menu de itens"
		await _key(key)
		_expect("%s: a explosão espera" % what, get_tree().paused and boom.stream_paused)
		var loud := func(voice: AudioStreamPlayer) -> bool: return voice.playing
		_expect("%s: o som do menu toca" % what, Sfx.get_children().any(loud))
		await _key(key)
		_expect("%s: fechada, a explosão segue" % what, not boom.stream_paused and boom.playing)
		_expect("%s: e é a mesma" % what, boom == _voice_of(&"explosion"))
	await _key(KEY_ESCAPE)
	Flow.restart_scene(get_tree())
	_expect("quem sai da pausa não ouve o resto", not boom.stream_paused and not boom.playing)
	await _frames(CHANGE)


## Fechar a janela pergunta a quem tem algo por salvar, por cima do jogo correndo ou de um menu,
## e volta a ele como estava. Sem nada a perder, fecha.
func _check_close() -> void:
	var closed := [0]
	_stage.closed.disconnect(get_tree().quit)
	_stage.closed.connect(func() -> void: closed[0] += 1)
	Flow.open(get_tree(), Flow.TITLE_SCENE)
	await _frames(CHANGE)
	await _close_window()
	_expect("no título, a janela fecha", closed[0] == 1 and _asked() == null)
	Progress.start_new()
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)
	await _close_window()
	_expect("na troca de tela, espera", closed[0] == 1 and _asked() == null)
	await _frames(CHANGE)
	_expect("e no mundo, sem ter jogado, fecha", closed[0] == 2 and _asked() == null)
	Progress.run_ticks += 60 * Engine.physics_ticks_per_second
	var player := Player.find(get_tree())
	player.restore(Item.bit(Item.Id.SPRING), player.max_health)
	await _close_window()
	_expect("com jogo por salvar, não fecha", closed[0] == 2 and get_tree().paused)
	_expect("a música espera", _music_waits())
	_asked_is("pergunta, em", QuitScreen.BACK)
	await _close_window()
	_asked_is("outro toque no X não muda nada, em", QuitScreen.BACK)
	await _key(KEY_TAB)
	_expect("o menu de itens não abre embaixo", not _scene().get_node("ItemMenu").visible)
	_expect("voltar com o A não pula", not await _jumps_after(player, JOY_BUTTON_B))
	_expect("e solta o jogo", _asked() == null and not get_tree().paused and not _music_waits())
	_expect("que volta a ouvir o A", await _jumps_after(player, JOY_BUTTON_B))
	await _frames(CHANGE)
	await _pad(JOY_BUTTON_START)
	await _pad(JOY_BUTTON_DPAD_DOWN)
	await _close_window()
	await _pad(JOY_BUTTON_DPAD_DOWN)
	_asked_is("sobre a pausa, para baixo leva a", QuitScreen.SAVE)
	await _pad(JOY_BUTTON_START)
	await _frames(2)
	_focus_is("o Start volta à pausa, em", "Salvar")
	_expect("com o jogo parado", get_tree().paused and _music_waits())
	await _pad(JOY_BUTTON_DPAD_DOWN)
	_focus_is("e a pausa volta a andar, até", Flow.leave_text(true))
	await _close_window()
	await _pad(JOY_BUTTON_DPAD_UP)
	_asked_is("nada acima de", QuitScreen.BACK)
	for _i: int in 3:
		await _pad(JOY_BUTTON_DPAD_DOWN)
	_asked_is("a última é", QuitScreen.LEAVE)
	await _pad(JOY_BUTTON_A)
	_expect("que fecha sem salvar", closed[0] == 3 and SaveGame.unsaved())
	await _pad(JOY_BUTTON_DPAD_UP)
	await _pad(JOY_BUTTON_A)
	_expect("salvar e sair salva e fecha", closed[0] == 4 and not SaveGame.unsaved())
	await _pad(JOY_BUTTON_B)
	await _pad(JOY_BUTTON_START)
	Progress.start_new()
	Progress.run_ticks += 60 * Engine.physics_ticks_per_second
	await _close_window()
	var back := _button(QuitScreen.BACK, _asked()).get_global_rect().get_center()
	await _click(NOWHERE)
	_asked_is("um clique fora deixa o cursor em", QuitScreen.BACK)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	var asks := _asked_focus().begins_with(SaveButton.ASKING)
	_expect("sobre outra partida, salvar pergunta", closed[0] == 4 and asks)
	await _pad(JOY_BUTTON_B)
	_asked_is("e cancelar volta a", QuitScreen.SAVE)
	await _click(back)
	await _frames(2)
	_expect("o mouse volta ao jogo", _asked() == null and not get_tree().paused)
	_delete_save()
	await _close_in_a_fall(closed)
	for link: Dictionary in _stage.closed.get_connections():
		_stage.closed.disconnect(link["callable"])


## Entre a queda e a tela de derrota a pergunta espera por ela, que não abre com o jogo parado.
func _close_in_a_fall(closed: Array) -> void:
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	await _frames(CHANGE)
	_enter_chapter()
	Progress.run_ticks += 60 * Engine.physics_ticks_per_second
	_player.take_hit(1000, Vector2.DOWN)
	await _frames(2)
	await _close_window()
	_expect("caindo, a pergunta espera", _asked() == null)
	await _frames(DEFEAT)
	_asked_is("e abre sobre a derrota, em", QuitScreen.BACK)
	await _pad(JOY_BUTTON_B)
	await _frames(2)
	_focus_is("que fica como estava, em", "Tentar de novo")
	_expect("sem fechar", closed[0] == 4 and get_tree().paused)


func _close_window() -> void:
	get_tree().root.propagate_notification(NOTIFICATION_WM_CLOSE_REQUEST)
	await _frames(2)


## A pergunta aberta pelo X, ou nada.
func _asked() -> QuitScreen:
	var open := _stage.find_children("*", "QuitScreen", true, false)
	return open[0] as QuitScreen if open else null


func _asked_focus() -> String:
	var focused := _stage.get_node("Over/View").gui_get_focus_owner() as Button
	return focused.text if focused else "nada"


func _asked_is(what: String, text: String) -> void:
	_expect("%s %s (%s)" % [what, text, _asked_focus()], _asked_focus() == text)


func _voice_of(sound: StringName) -> AudioStreamPlayer:
	for voice: AudioStreamPlayer in Sfx.get_children():
		if voice.get("sound") == sound:
			return voice
	return null


## O volume fica num arquivo fora da partida salva e volta ao abrir o jogo. Arquivo
## ausente, vazio ou com nível que não é número vale o máximo.
func _check_saved_volume() -> void:
	Levels.choose(Levels.MUSIC, 4)
	var file := ConfigFile.new()
	file.load(Levels.path)
	_expect("o volume fica gravado", file.get_value(Levels.SECTION, Levels.MUSIC) == 4)
	file.set_value(Levels.SECTION, Levels.SOUNDS, "alto")
	file.save(Levels.path)
	Levels.choose(Levels.MUSIC, Levels.TOP)
	file.save(Levels.path)
	Levels.load_saved()
	_expect("e volta ao abrir o jogo", Levels.of(Levels.MUSIC) == 4)
	_expect("o nível que não é número vale o máximo", Levels.of(Levels.SOUNDS) == Levels.TOP)
	# O arquivo que nem se lê vale o máximo também, mas o Godot reclama dele no log.
	FileAccess.open(Levels.path, FileAccess.WRITE).close()
	Levels.load_saved()
	_expect("o arquivo vazio vale o máximo", Levels.of(Levels.MUSIC) == Levels.TOP)
	DirAccess.remove_absolute(Levels.path)
	Levels.choose(Levels.MUSIC, 2)
	DirAccess.remove_absolute(Levels.path)
	Levels.load_saved()
	_expect("e sem arquivo também", Levels.of(Levels.MUSIC) == Levels.TOP)


func _loudness(bus: StringName) -> float:
	return AudioServer.get_bus_volume_linear(AudioServer.get_bus_index(bus))


func _music_waits() -> bool:
	return (Music.get_child(0) as AudioStreamPlayer).stream_paused


func _check_defeat() -> void:
	Progress.active = false
	await _open_temple()
	await _send_key(KEY_DOWN, true)
	_player.take_hit(1000, Vector2.DOWN)
	await _repeat(KEY_DOWN, DEFEAT)
	_focus_is("quem cai segurando para baixo acha a derrota em", "Tentar de novo")
	await _send_key(KEY_DOWN, false)
	await _key(KEY_ENTER)
	await _frames(CHANGE)
	_enter_chapter()
	_expect("tentar de novo recomeça a dungeon", _player != null and _player.health > 0)
	await _key(KEY_ESCAPE)
	await _key(KEY_DOWN)
	_focus_is("na pausa, para baixo leva a", "Menu principal")
	await _key(KEY_ENTER)
	await _frames(CHANGE)
	_focus_is("e sair volta ao título, em", "Novo jogo")


func _check_seed() -> void:
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	await _frames(CHANGE)
	_focus_is("o randomizado abre em", "Jogar")
	var field := _scene().find_children("*", "SeedField", true, false)[0] as SeedField
	var before := field.value
	await _key(KEY_DOWN)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	_expect("digitar põe o foco nos dígitos", field.has_focus())
	await _key(KEY_UP)
	_expect("para cima muda o primeiro dígito", absi(field.value - before) >= 100000)
	await _key(KEY_ESCAPE)
	_expect("cancelar devolve a semente", field.value == before)
	_focus_is("e o foco volta a", "Jogar")
	await _key(KEY_ESCAPE)
	await _frames(CHANGE)
	_focus_is("cancelar de novo volta ao título, em", "Randomizado")
	await _key(KEY_UP)


## Novo jogo pergunta pelas dicas. Sem elas, nem o mundo nem a dungeon têm placa no chão, e
## o título as devolve para o que se abrir depois.
func _check_hints() -> void:
	await _key(KEY_ENTER)
	_focus_is("novo jogo pergunta pelas dicas, em", "Com dicas")
	await _key(KEY_ESCAPE)
	_focus_is("cancelar volta a", "Novo jogo")
	for wanted: bool in [true, false]:
		await _key(KEY_ENTER)
		if not wanted:
			await _key(KEY_DOWN)
			_focus_is("para baixo leva a", "Sem dicas")
		await _key(KEY_ENTER)
		await _frames(CHANGE)
		var told := "com dicas" if wanted else "sem dicas"
		_expect("%s, o mundo" % told, Progress.active and _has_plates() == wanted)
		RunSettings.chapter = ChapterData.TUTORIAL
		Flow.open(get_tree(), Flow.CHAPTER_SCENE)
		await _frames(CHANGE)
		_expect("%s, a dungeon" % told, _has_plates() == wanted)
		Flow.open(get_tree(), Flow.TITLE_SCENE)
		await _frames(CHANGE)
		_expect("o título devolve as dicas", RunSettings.hints)
	# Com partida salva, o título abre em Continuar, e quem desiste do jogo novo volta a ele.
	Progress.start_new()
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)
	await _frames(CHANGE)
	SaveGame.save(get_tree())
	Flow.open(get_tree(), Flow.TITLE_SCENE)
	await _frames(CHANGE)
	_focus_is("com partida salva, o título abre em", "Continuar")
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	await _key(KEY_ESCAPE)
	_focus_is("e cancelar o jogo novo volta a", "Novo jogo")
	_delete_save()


## O cronômetro só fica na tela no modo randomizado, à esquerda das chaves, e a pausa mostra
## o tempo jogado nos dois modos, parado (pedidos de Marcelo em 2026-12-26).
func _check_clock(number: int) -> void:
	if number:
		Progress.start_seed(number)
	else:
		Progress.start_new()
	RunSettings.chapter = 1
	for path: String in [Flow.OVERWORLD_SCENE, Flow.CHAPTER_SCENE]:
		var what := "%s, %s" % ["randomizado" if number else "jogo normal", path.get_file()]
		Progress.run_ticks = 3725 * Engine.physics_ticks_per_second
		Flow.open(get_tree(), path)
		await _frames(CHANGE)
		_enter_chapter()
		var hud := _scene().get_node(^"HudLayer/Hud")
		var hundredths: Array = hud.get("_hundredths").get("_shown")
		_expect("%s: cronômetro na tela" % what, hundredths.is_empty() == (number == 0))
		if _chapter:
			var clock: Array = hud.get("_clock").get("_shown")
			var keys: float = hud.call("_keys_width", 0, 0)
			_expect("%s: à esquerda das chaves" % what, clock[1] < hud.get("BAR_END").x - keys)
		elif number == 0:
			await _check_entrance_name(hud)
		await _key(KEY_ESCAPE)
		var told := _told_time()
		_expect("%s: a pausa diz o tempo jogado: %s" % [what, told], told.contains("1:02:0"))
		await _frames(CHANGE)
		_expect("%s: e ele fica parado" % what, _told_time() == told)
		await _key(KEY_ESCAPE)


## No mundo, a barra diz o nome da entrada de que o Giorgino está perto, e nada longe dela.
func _check_entrance_name(hud: Node) -> void:
	var player := Player.find(get_tree())
	var start := player.global_position
	var entrance := get_tree().get_nodes_in_group(DungeonEntrance.GROUP)[0] as DungeonEntrance
	player.global_position = entrance.global_position + Vector2(0.0, TILE)
	await _frames(4)
	var near: Array = hud.get("_clock").get("_shown")
	var place := ChapterData.name_of(entrance.chapter)
	_expect("perto da entrada, a barra diz %s" % place, not near.is_empty() and near[0] == place)
	player.global_position = start
	await _frames(4)
	var far: Array = hud.get("_clock").get("_shown")
	_expect("e longe dela, nada", far.is_empty())


## O tempo que a pausa mostra, no mundo ou ao lado do mapa da dungeon.
func _told_time() -> String:
	if _chapter:
		var map := get_tree().get_first_node_in_group("map_screen") as MapScreen
		return map.call("_subtitles")[-1] if map.visible else ""
	var menu := _scene().find_children("*", "PauseMenu", true, false)[0] as PauseMenu
	return (menu.get("_played") as Label).text if menu.visible else ""


## As placas de dica. As de madeira do mundo (bare) falam também sem as dicas.
func _has_plates() -> bool:
	var plates := _scene().find_children("*", "MessagePlate", true, false)
	return plates.any(func(plate: Node) -> bool: return not (plate as MessagePlate).bare)


## Uma dungeon de teste, que não está no menu.
func _open_temple() -> void:
	RunSettings.chapter = TEMPLE
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	await _frames(CHANGE)
	_enter_chapter()


func _enter_chapter() -> void:
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player() if _chapter else null


# --- O foco ---------------------------------------------------------------


func _focus_is(what: String, text: String) -> void:
	var focused := _scene().get_viewport().gui_get_focus_owner() as Button
	var found := focused.text if focused else "nada"
	_expect("%s %s (%s)" % [what, text, found], found == text)


## O meio de um botão, em pixels do mundo.
func _middle_of(text: String) -> Vector2:
	var button := _button(text)
	return button.get_global_rect().get_center() if button else NOWHERE


# --- Teclas e mouse -------------------------------------------------------


## O sistema repete a tecla que segue apertada.
func _repeat(key: Key, times := REPEATS) -> void:
	for _i: int in times:
		await _send_key(key, true, true)


## Um botão do controle, apertado e solto.
func _pad(button: JoyButton) -> void:
	for pressed: bool in [true, false]:
		await _send_pad(button, pressed)


func _send_pad(button: JoyButton, pressed: bool) -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.pressed = pressed
	Input.parse_input_event(event)
	await _frames(2)


func _point_at(text: String) -> void:
	await _move_mouse(_middle_of(text))


## Um ponto da tela, em pixels do mundo.
func _move_mouse(at: Vector2) -> void:
	var event := InputEventMouseMotion.new()
	event.position = _on_window(at)
	event.relative = Vector2.ONE
	Input.parse_input_event(event)
	await _frames(2)


func _click(at: Vector2) -> void:
	await _move_mouse(at)
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = _on_window(at)
		event.pressed = pressed
		Input.parse_input_event(event)
		await _frames(2)


func _on_window(at: Vector2) -> Vector2:
	var frame := _stage.get_node("Frame") as Control
	var on_stage := frame.get_global_transform() * (at * Vector2(Stage.RENDER) / Stage.SCREEN)
	return get_tree().root.get_final_transform() * on_stage
