extends PlayTest
## Salvar, fechar o jogo, abrir e continuar, rodado pelo Godot sem tela junto com o teste de
## fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/save_test.tscn
##
## Salva pelos botões, no mundo, na casa do Giorgino, no meio de cada dungeon e depois de cada
## chefe, esvazia a memória como quem fecha o jogo, e continua pelo título. Depois, os
## arquivos difíceis: o estragado, o de um jogo mais velho, o de outro mapa e o de outra
## partida.

## Quadros até a cena seguinte entrar.
const CHANGE := 14
const SAVE := "Salvar"
const DONE := "Salvo"
const RESUME := "Continuar"
const NEXT := "Continuar a aventura"
const MENU := "Menu principal"
const LEAVING := LeaveButton.ASKING
## Uma casa livre do mundo, longe do início e das entradas.
const SPOT := Vector2i(20, 14)

## A cama da casa que acaba de abrir, e quantos ticks ela mostrou um sono que não houve.
var _watched_bed: HomeBed
var _bed_flickers := 0


func _run() -> void:
	# A primeira troca de cena não pode levar o próprio teste embora.
	get_tree().current_scene = null
	await _open_title()
	_expect("sem partida salva, o título não oferece continuar", _button(RESUME) == null)
	await _check_world()
	await _check_home()
	for number: int in range(1, ChapterData.count() + 1):
		await _check_inside(number)
		await _check_after_boss(number)
	_expect("todas as dungeons vencidas, uma sessão para cada", Progress.all_done())
	await _check_broken()
	await _check_cut_short()
	await _check_old()
	await _check_other_run()
	await _check_no_disk()
	await _check_leave()
	_check_summary()
	await _check_after_tutorial()
	await _finish_checks("SALVAR")


# --- Fechar e abrir -------------------------------------------------------


func _open_title() -> void:
	Flow.go_to_title(get_tree())
	await _frames(CHANGE)


## O que sobra na memória depois de fechar e abrir o jogo: nada.
func _shut() -> void:
	get_tree().paused = false
	Progress.start_new()
	Progress.active = false
	RunSettings.chapter = 1
	RunSettings.hints = true
	await _open_title()


func _resume() -> void:
	_button(RESUME).pressed.emit()
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = Player.find(get_tree())


## Fecha, abre e aperta Continuar.
func _come_back() -> void:
	await _shut()
	_expect("o título abre em Continuar", _focus() == RESUME)
	await _resume()


func _focus() -> String:
	var button := get_viewport().gui_get_focus_owner() as Button
	return button.text if button else ""


## Abre a pausa, desce até Salvar, confirma e fecha.
func _save_by_hand(what: String) -> void:
	await _key(KEY_ESCAPE)
	await _key(KEY_DOWN)
	_expect("%s: na pausa, para baixo leva a Salvar" % what, _focus() == SAVE)
	await _key(KEY_ENTER)
	_expect("%s: o botão diz que salvou" % what, _focus() == DONE)
	await _key(KEY_ESCAPE)
	_expect("%s: a pausa fecha" % what, not get_tree().paused)


# --- No mundo -------------------------------------------------------------


func _check_world() -> void:
	Progress.start_new()
	Progress.tools = Item.bits([Item.Id.FIRE, Item.Id.SPRING] as Array[int])
	Loadout.assign(&"item_x", Item.Id.FIRE)
	RunSettings.hints = false
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)
	_player = Player.find(get_tree())
	await _place(ChapterMap.center_of(SPOT))
	var at := _player.global_position
	await _save_by_hand("mundo")
	var ticks := Progress.run_ticks
	var kept := _progress()
	await _hold(&"move_down", 30)
	await _come_back()
	_expect("mundo: volta ao mundo", _chapter == null and _in_world())
	_expect("mundo: no ponto em que salvou", _player.global_position.distance_to(at) < 1.0)
	_expect("mundo: com o progresso, os botões e as dicas como estavam", _progress() == kept)
	_expect(
		"mundo: o relógio segue de onde estava",
		Progress.run_ticks >= ticks and Progress.run_ticks < ticks + CHANGE * 2
	)
	_expect("mundo: a partida está em curso", Progress.active)


## Apertar contra a cama o põe para dormir nela, com a luz baixa e a canção de ninar, e um
## botão o acorda no lugar de onde subiu. Depois ele volta a at.
func _check_bed(at: Vector2) -> void:
	var bed := _bed()
	var below := Vector2(HomeLayout.BED.get_center().x, HomeLayout.BED.end.y + 12.0)
	await _place(below)
	await _hold(&"move_up", 4)
	_release_all()
	await _frames(2)
	_expect("cama: um esbarrão não o põe para dormir", not bed.is_asleep())
	await _hold(&"move_up", 30)
	_release_all()
	_expect("cama: apertando contra ela, ele dorme", bed.is_asleep())
	_expect("cama: ele sai do chão", _player.process_mode == Node.PROCESS_MODE_DISABLED)
	_expect("cama: e some da sala", is_zero_approx(_player.modulate.a))
	_expect("cama: a cama mostra ele dormindo", int(bed.get("_frame")) >= 0)
	_expect("cama: a luz cai", Lighting.current.get("_is_dusk") == true)
	await _frames(60)
	_expect("cama: a canção de ninar toca", Music.get("_on_air") == Music.get("_guest"))
	var spot := _player.global_position
	await _tap([&"attack"])
	_release_all()
	_expect("cama: a luz volta assim que ele acorda", Lighting.current.get("_is_dusk") == false)
	await _frames(bed.tuck_ticks() + 2)
	_expect("cama: um botão o acorda", not bed.is_asleep())
	_expect("cama: a cama fica vazia", int(bed.get("_frame")) == -1)
	_expect("cama: ele anda de novo", _player.process_mode != Node.PROCESS_MODE_DISABLED)
	_expect("cama: no lugar de onde subiu", _player.global_position.distance_to(spot) < 1.0)
	await _frames(HomeBed.FADE_TICKS)
	_expect("cama: e aparece inteiro", is_equal_approx(_player.modulate.a, 1.0))
	await _place(at)


## A cama da casa em curso.
func _bed() -> HomeBed:
	return _scene().find_children("", "HomeBed", true, false)[0] as HomeBed


## Quem entra na casa a encontra quieta: a cama vazia e ele inteiro desde o primeiro tick, sem
## um sono desfeito que não houve. Vigia cada tick desde que a cama nasce até end_bed_watch.
func _begin_bed_watch() -> void:
	_watched_bed = null
	_bed_flickers = 0
	get_tree().node_added.connect(_watch_bed)
	get_tree().physics_frame.connect(_sample_bed)


func _end_bed_watch(how: String) -> void:
	get_tree().node_added.disconnect(_watch_bed)
	get_tree().physics_frame.disconnect(_sample_bed)
	_expect("casa: %s, a cama nasce" % how, _watched_bed != null)
	_expect("casa: %s, a cama vazia e ele inteiro desde o primeiro tick" % how, _bed_flickers == 0)


func _watch_bed(node: Node) -> void:
	if node is HomeBed:
		_watched_bed = node


func _sample_bed() -> void:
	if not is_instance_valid(_watched_bed) or not _watched_bed.is_inside_tree():
		return
	var hero := _watched_bed.player
	if int(_watched_bed.get("_frame")) != -1:
		_bed_flickers += 1
	elif is_instance_valid(hero) and not is_equal_approx(hero.modulate.a, 1.0):
		_bed_flickers += 1


## A porta da casa leva para dentro, salvar lá volta a ela no mesmo ponto, os móveis e as
## paredes seguram, e a porta do sul dá na frente da casa.
func _check_home() -> void:
	var door: HomeEntrance = _scene().get("_home")
	await _place(door.exit_position())
	_begin_bed_watch()
	await _hold(&"move_up", 20)
	await _frames(CHANGE)
	_expect("casa: a porta leva para dentro", Home.is_open(get_tree()))
	_player = Player.find(get_tree())
	_end_bed_watch("pela porta")
	var inside := _player.global_position
	await _hold(&"move_down", 6)
	_expect("casa: ele entra pela porta e anda", _player.global_position.y > inside.y)
	await _hold(&"move_up", 200)
	var at := _player.global_position
	var top := ChapterMap.cell_of(at).y
	_expect("casa: a parede do fundo segura", top in range(1, HomeLayout.MAP.size() - 1))
	await _save_by_hand("casa")
	var kept := _progress()
	await _check_bed(at)
	await _hold(&"move_left", 30)
	await _place(Vector2(HomeLayout.BED.get_center().x, HomeLayout.BED.end.y + 9.0), Vector2.UP)
	await _hold(&"move_up", 30)
	_release_all()
	await _frames(60)
	_expect("casa: fecha o jogo dormindo", _bed().is_asleep())
	_begin_bed_watch()
	await _come_back()
	_end_bed_watch("ao continuar")
	_expect("casa: a canção de ninar não o segue", Music.get("_on_air") == Music.get("_player"))
	_expect("casa: volta à casa", _chapter == null and Home.is_open(get_tree()))
	_expect("casa: no ponto em que salvou", _player.global_position.distance_to(at) < 1.0)
	_expect("casa: com o que tinha", _progress() == kept)
	await _place(ChapterMap.center_of((_scene().get("map") as ChapterMap).find("@")))
	await _hold(&"move_down", 10)
	await _frames(CHANGE)
	_player = Player.find(get_tree())
	door = _scene().get("_home")
	_expect(
		"casa: a porta dá na frente dela, no mundo",
		door != null and _player.global_position.distance_to(door.exit_position()) < ChapterMap.TILE
	)


func _progress() -> Dictionary:
	var shot := Progress.snapshot()
	shot.erase("run_ticks")
	return {"progress": shot, "loadout": Loadout.snapshot(), "hints": RunSettings.hints}


# --- Dentro de uma dungeon ------------------------------------------------


func _enter(number: int) -> void:
	RunSettings.chapter = number
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	await _frames(CHANGE)
	_chapter = Chapter.find(get_tree())
	_player = _chapter.player()


## Salva com metade dos baús abertos, chave na mão, menos vida e longe da porta. Volta à
## porta, com a vida cheia e o que já tinha feito, e salvar e abrir de novo não muda nada. O
## resto da dungeon, como portas e mecanismos, é conferido em tools/return_test.gd.
func _check_inside(number: int) -> void:
	var what := "dungeon %d" % number
	await _enter(number)
	var start := _portrait()
	for chest: Chest in _chapter.chests().slice(0, ceili(_chapter.chests().size() / 2.0)):
		chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_player.give_item(Item.Id.KEY)
	_chapter.rooms.activate(_chapter.rooms.current, false)
	_player.global_position = _chapter.chests()[0].global_position + Vector2(0.0, 28.0)
	await _frames(REST)
	_player.health = 1
	Loadout.assign(&"item_y", Loadout.slots[&"item_x"])
	var expected := _portrait()
	_expect("%s: lá dentro, já é outra" % what, expected != start)
	expected["lugar"] = start["lugar"]
	expected["vida"] = [_player.max_health, _player.max_health]
	var kept := _progress()
	for round_name: String in ["salva", "salva outra vez"]:
		await _save_by_hand("%s, %s" % [what, round_name])
		var ticks := Progress.run_ticks
		await _come_back()
		_expect("%s: volta à mesma dungeon" % what, _chapter and _chapter.data.number == number)
		_expect_same("%s, %s: na porta, com o que já fez" % [what, round_name], expected)
		_expect("%s: com o progresso e os botões de então" % what, _progress() == kept)
		_expect("%s: o tempo gasto conta" % what, Progress.run_ticks >= ticks)


## A dungeon tem de estar como neste retrato.
func _expect_same(what: String, expected: Dictionary) -> void:
	var now := _portrait()
	for key: String in expected:
		if expected[key] != now[key]:
			print("  %s: era %s, voltou %s" % [key, expected[key], now[key]])
	_expect(what, now == expected)


func _portrait() -> Dictionary:
	var shot := {
		"lugar": _player.global_position.round(),
		"vida": [_player.health, _player.max_health],
		"itens": _player.tool_bits(),
		"chaves": _player.keys,
		"salas vistas": _chapter.rooms.visited.duplicate(),
		"salas limpas": _chapter.rooms.cleared.duplicate(),
	}
	for chest: Chest in _chapter.chests():
		shot["baú " + chest.location_id] = [chest.item, chest.is_open]
	return shot


# --- Depois do chefe ------------------------------------------------------


## Com a dungeon vencida, a tela de fim só oferece salvar e o próximo desafio (pedido de
## Marcelo em 2026-12-26). Salva nela e volta ao mundo, na entrada da dungeon.
func _check_after_boss(number: int) -> void:
	var what := "chefe %d" % number
	await _enter(number)
	for chest: Chest in _chapter.chests():
		chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(REST)
	_chapter.call("_finish")
	var button := await _awake_button(SAVE)
	_expect("%s: a tela de fim oferece salvar" % what, button != null)
	_expect("%s: com o cursor em Salvar" % what, _focus() == SAVE)
	var offers := _offers()
	if Progress.all_done():
		_expect(
			"%s: no fim do jogo, salvar, o convite e o mundo" % what,
			offers == [SAVE, "Jogar randomizado", "Voltar ao mundo"]
		)
		Progress.run_ticks += Engine.physics_ticks_per_second * 5
		await _key(KEY_DOWN)
		await _key(KEY_ENTER)
		_expect("%s: o convite pergunta antes de perder a vitória" % what, _focus() == LEAVING)
		await _key(KEY_UP)
		_expect("%s: e sair dele desiste" % what, _offers() == offers and _focus() == SAVE)
	else:
		_expect("%s: só salvar e o próximo desafio" % what, offers == [SAVE, NEXT])
	await _key(KEY_ENTER)
	_expect("%s: salvou" % what, button.text == DONE)
	_expect("%s: e o cursor desce para o botão seguinte" % what, _focus() == offers[1])
	var kept := _progress()
	await _come_back()
	_expect("%s: volta ao mundo" % what, _chapter == null and _player != null)
	_expect("%s: a dungeon segue vencida" % what, Progress.is_done(number))
	_expect("%s: com o que tinha" % what, _progress() == kept)
	var entrance := _entrance(number)
	_expect(
		"%s: na entrada dela" % what,
		_player.global_position.distance_to(entrance.exit_position()) < 1.0
	)
	var next := _entrance(number + 1)
	_expect(
		"%s: e a dungeon seguinte está aberta" % what,
		next == null or next.mode == DungeonEntrance.Mode.OPEN
	)


## O tutorial é avulso e não grava nada: um botão só, que volta ao menu.
func _check_after_tutorial() -> void:
	Progress.active = false
	await _enter(ChapterData.TUTORIAL)
	_chapter.call("_finish")
	await _awake_button(MENU)
	_expect("tutorial: só a volta ao menu", _offers() == [MENU] and _focus() == MENU)
	await _key(KEY_ENTER)
	await _frames(CHANGE)
	_expect("tutorial: e ela leva ao título", _scene().scene_file_path == Flow.TITLE_SCENE)


## Os botões da tela de fim, de cima para baixo.
func _offers() -> Array:
	var buttons: Array[Button] = _chapter.get("_end_screen").get("_buttons")
	return buttons.map(func(button: Button) -> String: return button.text)


func _entrance(number: int) -> DungeonEntrance:
	for entrance: DungeonEntrance in _scene().get("_entrances"):
		if entrance.chapter == number:
			return entrance
	return null


# --- Arquivos difíceis ----------------------------------------------------


func _write(text: String, path := SaveGame.path) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()


func _in_world() -> bool:
	return _scene().scene_file_path == Flow.OVERWORLD_SCENE


func _saved() -> Dictionary:
	var text := FileAccess.get_file_as_string(SaveGame.path)
	return JSON.to_native(JSON.parse_string(text))


func _write_state(state: Dictionary) -> void:
	_write(JSON.stringify(JSON.from_native(state)))


## Um arquivo que não dá para ler é como nenhum arquivo.
func _check_broken() -> void:
	var good := FileAccess.get_file_as_string(SaveGame.path)
	var newer := _saved()
	newer["version"] = SaveGame.VERSION + 1
	var broken: Array[String] = [
		"",
		"{",
		"[]",
		"null",
		"{}",
		good.left(good.length() / 2),
		JSON.stringify(JSON.from_native({"version": 1})),
		JSON.stringify(JSON.from_native(newer)),
	]
	_remove(SaveGame.path + SaveGame.OLD)
	for text: String in broken:
		_write(text)
		await _shut()
		_expect(
			"arquivo ruim, %d letras: o título segue sem continuar" % text.length(),
			_button(RESUME) == null and _focus() == "Novo jogo"
		)
	_write(good)


## Uma queda no meio da gravação nunca leva as duas partidas: vale a última que se lê, e uma
## sobra pela metade não atrapalha nem a leitura nem a gravação seguinte.
func _check_cut_short() -> void:
	var draft := SaveGame.path + SaveGame.DRAFT
	var old := SaveGame.path + SaveGame.OLD
	var good := FileAccess.get_file_as_string(SaveGame.path)
	var before := _save_at(10)
	var latest := _save_at(20)
	var last := FileAccess.get_file_as_string(SaveGame.path)
	_expect("gravação: a última é a que vale", _kept_time() == latest)
	_expect("gravação: não sobra rascunho", not FileAccess.file_exists(draft))
	for text: String in ["", last.left(last.length() / 2)]:
		_write(text)
		var what := "arquivo de %d letras" % text.length()
		_expect("%s: vale a partida de antes" % what, _kept_time() == before)
		var again := _save_at(30)
		_expect("%s: e dá para salvar de novo" % what, _kept_time() == again)
		_write(text)
		_expect("%s: o estragado não tomou o lugar da de antes" % what, _kept_time() == before)
	# A queda entre apagar o velho e pôr o novo no lugar, como o Windows faz.
	_remove(SaveGame.path)
	await _shut()
	_expect("sem o arquivo, só a de antes: o título oferece continuar", _focus() == RESUME)
	await _resume()
	_expect("e ela abre", PauseMenu.played_text(get_tree()).ends_with(before))
	_write(last)
	_write(last.left(40), draft)
	_expect("sobra de gravação pela metade: vale a partida", _kept_time() == latest)
	var final := _save_at(40)
	_expect("e a gravação seguinte passa por cima dela", _kept_time() == final)
	for path: String in [SaveGame.path, old, draft]:
		_remove(path)
	await _shut()
	_expect("sem nenhum arquivo, não há o que continuar", _button(RESUME) == null)
	_write(good)


## Salva a partida com estes segundos de jogo, e devolve o tempo como o título o escreve.
func _save_at(seconds: int) -> String:
	Progress.run_ticks = seconds * Engine.physics_ticks_per_second
	_expect("a partida se salva", SaveGame.save(get_tree()))
	return GameMath.played_text(Progress.run_ticks)


## O tempo da partida que o título abriria.
func _kept_time() -> String:
	return SaveGame.summary().get_slice("  ", 1)


func _remove(path: String) -> void:
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)


## O arquivo de um jogo mais velho: o que falta fica como num jogo novo, o baú que mudou de
## item volta fechado, e o ponto de outro mapa não vale.
func _check_old() -> void:
	_expect(
		"partida velha: a pasta é a de quando o jogo se chamava Giorgino",
		OS.get_user_data_dir().ends_with("/app_userdata/Giorgino")
	)
	var state := _saved()
	state.erase("loadout")
	state.erase("hints")
	state["progress"].erase("seed_items")
	state["land"] = "outro mapa"
	state["entrance"] = Progress.NO_ENTRANCE
	state["spot"] = Vector2(8.0, 8.0)
	var opened: Dictionary = state["progress"]["opened"][1]
	var changed: String = opened.keys()[0]
	opened[changed] = Item.Id.NONE
	state["progress"]["dungeons"][1]["loot"][changed] = Item.Id.NONE
	_write_state(state)
	await _come_back()
	var start := ChapterMap.center_of(ChapterMap.new(WorldLayout.MAP, {}).find("@"))
	_expect(
		"arquivo velho: o ponto de outro mapa vira o início",
		_player.global_position.distance_to(start) < 1.0
	)
	var buttons := Loadout.DEFAULT.duplicate()
	buttons[&"item_l"] = Item.Id.BOOMERANG
	buttons[&"item_r"] = Item.Id.FAN
	_expect(
		"arquivo velho: os botões de um jogo novo, e os itens a mais no L e no R",
		Loadout.slots == buttons
	)
	_expect("arquivo velho: o progresso vem", Progress.all_done())
	await _enter(1)
	for chest: Chest in _chapter.chests():
		if chest.location_id == changed:
			_expect("arquivo velho: o baú que mudou de item volta fechado", not chest.is_open)
	await _check_old_dungeon()
	for number: int in [ChapterData.TUTORIAL, 99]:
		state["chapter"] = number
		_write_state(state)
		await _come_back()
		_expect("arquivo da dungeon %d: volta ao mundo" % number, _chapter == null and _in_world())


## A dungeon salva por um jogo mais velho só volta como estava se o mapa e os itens dos baús
## abertos ainda são os mesmos. Senão ela recomeça da porta, e as ferramentas ficam com ele.
func _check_old_dungeon() -> void:
	var good := FileAccess.get_file_as_string(SaveGame.path)
	await _shut()
	Progress.start_new()
	await _enter(1)
	var fresh := _portrait()
	var letter := ""
	for chest: Chest in _chapter.chests():
		if chest.item == Item.Id.KEY or chest.item in Item.PERMANENT:
			chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
			letter = chest.location_id
	var full := _portrait()
	SaveGame.save(get_tree())
	var state := _saved()
	var other_map := state.duplicate(true)
	other_map["dungeon"]["map"] = "outro mapa"
	var other_item := state.duplicate(true)
	other_item["dungeon"]["loot"][letter] = Item.Id.NONE
	# Até o décimo segundo exe, o que ele achava só contava ao vencer a dungeon.
	var before_this := state.duplicate(true)
	before_this["progress"]["tools"] = 0
	before_this["progress"]["opened"] = {}
	var tenth := before_this.duplicate(true)
	tenth.erase("dungeon")
	# As ferramentas ficam com ele, e as chaves voltam aos baús.
	var again := fresh.duplicate(true)
	again["itens"] = full["itens"] & Item.bits(Item.PERMANENT) & ~Item.bit(Item.Id.BOSS_KEY)
	for key: String in full:
		if key.begins_with("baú ") and again["itens"] & Item.bit(full[key][0]):
			again[key] = full[key]
	_expect("a dungeon recomeçada tem um baú aberto", again != fresh)
	var files := {
		"de outro mapa": [other_map, again],
		"com outro item num baú aberto": [other_item, again],
		"pelo décimo exe": [tenth, fresh],
		"pelo décimo segundo exe": [before_this, full],
	}
	for kind: String in files:
		_write_state(files[kind][0])
		await _come_back()
		_expect_same("dungeon salva %s" % kind, files[kind][1])
	Flow.leave_chapter(get_tree())
	await _frames(CHANGE)
	_expect("quem sai dela leva o que achou", Progress.tools == again["itens"])
	await _enter(1)
	_expect_same("e, de volta, tudo está como ele deixou", full)
	_write(good)


## Salvar por cima de outra partida pergunta antes. Sair do botão desiste.
func _check_other_run() -> void:
	var before := FileAccess.get_file_as_string(SaveGame.path)
	Progress.start_new()
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)
	await _key(KEY_ESCAPE)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	var question := SaveButton.ASKING + "\n" + SaveGame.summary()
	_expect("outra partida: pergunta dizendo qual some (%s)" % _focus(), _focus() == question)
	await _key(KEY_DOWN)
	await _key(KEY_UP)
	_expect("outra partida: sair do botão desiste", _focus() == SAVE)
	_expect(
		"outra partida: a de antes segue no arquivo",
		FileAccess.get_file_as_string(SaveGame.path) == before
	)
	await _key(KEY_ENTER)
	await _key(KEY_ENTER)
	_expect("outra partida: confirmar salva por cima", _focus() == DONE)
	await _key(KEY_ENTER)
	_expect("salvar de novo a mesma partida não pergunta", _focus() == DONE)
	await _key(KEY_ESCAPE)
	await _come_back()
	_expect("outra partida: continua a nova", Progress.chapters_done == 0)


## Sair da pausa com jogo desde o último salvamento pergunta antes, e sair do botão desiste.
## Logo depois de salvar, sai direto, e o título mostra o resumo da partida.
func _check_leave() -> void:
	Progress.start_new()
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)
	Progress.run_ticks += Engine.physics_ticks_per_second * 5
	await _key(KEY_ESCAPE)
	await _key(KEY_DOWN)
	await _key(KEY_DOWN)
	_expect("sair: para baixo leva a sair", _focus() == MENU)
	await _key(KEY_ENTER)
	_expect("sair sem salvar: o botão pergunta", _focus() == LEAVING)
	_expect("sair sem salvar: e não sai", _in_world())
	await _key(KEY_UP)
	_expect("sair sem salvar: sair do botão desiste", _button(MENU) != null)
	await _key(KEY_ENTER)
	await _key(KEY_ENTER)
	_expect("sair: salvou (%s)" % _focus(), _focus() == DONE)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	await _frames(CHANGE)
	_expect("sair logo depois de salvar: sai direto", _scene().scene_file_path == Flow.TITLE_SCENE)
	var line := "Mundo  " + GameMath.played_text(Progress.run_ticks)
	_expect("título: o resumo é %s" % SaveGame.summary(), SaveGame.summary() == line)
	var shown := _scene().find_children("*", "Label", true, false).filter(
		func(label: Label) -> bool: return label.text == line and label.is_visible_in_tree()
	)
	_expect("título: o resumo aparece", shown.size() == 1)
	await _resume()
	_expect("quem acabou de retomar sai sem pergunta", not SaveGame.unsaved())
	await _check_quick_find()
	await _enter(1)
	Progress.run_ticks += Engine.physics_ticks_per_second * 5
	await _key(KEY_ESCAPE)
	var map_screen := get_tree().get_first_node_in_group("map_screen") as MapScreen
	_button("Voltar ao mundo", map_screen).pressed.emit()
	await _frames(CHANGE)
	_expect("dungeon: voltar ao mundo, onde nada se perde, não pergunta", _in_world())


## Salvar diante do baú, abrir e sair, em menos do que a folga do aviso, também pergunta.
func _check_quick_find() -> void:
	await _enter(1)
	SaveGame.save(get_tree())
	_expect("diante do baú, logo depois de salvar: sai sem pergunta", not SaveGame.unsaved())
	var ticks := Progress.run_ticks
	for chest: Chest in _chapter.chests():
		if chest.item == Item.Id.HEART:
			chest.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(6)
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)
	var spent := Progress.run_ticks - ticks
	_expect("baú aberto: ainda na folga (%d ticks)" % spent, spent < GameMath.ticks(2.0))
	_expect("baú aberto logo depois de salvar: sair pergunta", SaveGame.unsaved())
	await _shut()
	await _resume()
	await _frames(2)
	Flow.go_to_overworld(get_tree())
	await _frames(CHANGE)
	_expect("retomar na porta e voltar ao mundo: sai sem pergunta", not SaveGame.unsaved())


## O resumo de arquivos de jogos mais velhos, sem algum campo, nunca dá erro.
func _check_summary() -> void:
	var state := _saved()
	state["chapter"] = 4
	state["progress"]["seed"] = 0
	state["progress"]["run_ticks"] = Engine.physics_ticks_per_second * 760
	_write_state(state)
	_expect("resumo: dungeon (%s)" % SaveGame.summary(), SaveGame.summary() == "IV Canil  0:12:40")
	state["progress"]["seed"] = 4
	_write_state(state)
	_expect(
		"resumo: semente (%s)" % SaveGame.summary(), SaveGame.summary() == "Semente 000004  0:12:40"
	)
	state["chapter"] = Progress.HOME
	state["progress"].erase("seed")
	state["progress"].erase("run_ticks")
	_write_state(state)
	_expect("resumo: sem relógio (%s)" % SaveGame.summary(), SaveGame.summary() == "Casa  0:00:00")
	state["progress"]["seed"] = "x"
	state.erase("chapter")
	_write_state(state)
	_expect("resumo: campo estranho (%s)" % SaveGame.summary(), SaveGame.summary(false) == "Mundo")
	_remove(SaveGame.path + SaveGame.OLD)
	_write("{")
	_expect("resumo: arquivo estragado, nenhum", SaveGame.summary() == "")


## Sem lugar para gravar, o botão diz que não salvou, e o jogo segue.
func _check_no_disk() -> void:
	var path := SaveGame.path
	SaveGame.path = "user://pasta_que_nao_existe/partida.json"
	await _key(KEY_ESCAPE)
	await _key(KEY_DOWN)
	await _key(KEY_ENTER)
	_expect("sem lugar para gravar: o botão avisa", _focus() == SaveButton.FAILED)
	await _key(KEY_ESCAPE)
	SaveGame.path = path
