class_name SaveGame
## A partida guardada em arquivo, uma só, que o jogador grava quando quer: na pausa, em
## qualquer lugar, e na tela de fim de cada dungeon. O título a retoma com "Continuar"
## (pedidos de Marcelo em 2026-12-26, no lugar da decisão de 2026-11-13, de não haver
## salvamento).
##
## Quem salva dentro de uma dungeon volta à porta dela com tudo o que já fez lá dentro, igual a
## quem morre ou sai dela (world/chapter/dungeon_state.gd): itens, chaves, portas, baús e
## mecanismos. Na primeira regra, a dungeon voltava como ao entrar, e desligar o jogo custava
## mais que morrer. Marcelo a trocou no mesmo dia. Como ele renasce na porta, nenhum arquivo o
## prende num canto sem saída. No mundo e na casa dele, o Giorgino volta ao ponto em que estava.
##
## Com DungeonState.starts_over, o modo mais duro que ainda não existe, a dungeon salva volta
## como estava ao entrar.
##
## No modo randomizado, a derrota também volta ao último salvamento da partida (rewind).
##
## Um exe mais novo abre o arquivo de um mais velho. O que falta no arquivo, ou não se
## entende, fica como num jogo novo. O item vai gravado com a letra do baú, e o ponto do
## mundo, com o mapa dele, para uma mudança de mapa não fechar um baú nem pôr o Giorgino
## dentro de uma parede. VERSION só sobe se um arquivo velho deixar de servir.

const VERSION := 1
## Jogo que se perde sem aviso: quem retoma a partida e logo pausa para sair ainda não fez nada.
const SLACK_TIME := 2.0
## Fora de qualquer dungeon.
const IN_WORLD := -1
## O que segue o nome do arquivo na gravação em curso e na partida de antes da última.
const DRAFT := ".novo"
const OLD := ".antes"

## Os testes trocam o arquivo, para não mexer na partida de quem joga.
static var path := "user://partida.json"
## A partida como estava ao entrar na dungeon em curso.
static var _entry := {}
## O último salvamento desta partida, gravado ou retomado, para a derrota numa semente.
static var _last := {}


## Uma partida nova começa sem salvamento nenhum a que voltar. O arquivo da anterior fica.
static func forget() -> void:
	_entry = {}
	_last = {}


## Chamado pela dungeon antes de qualquer coisa mudar lá dentro.
static func enter(chapter: int) -> void:
	_entry = _capture(chapter)


## Se há uma partida que este jogo consegue retomar.
static func exists() -> bool:
	return not _read().is_empty()


## Se salvar agora apagaria outra partida.
static func would_replace() -> bool:
	var saved := _read()
	return not saved.is_empty() and saved["progress"].get("run") != Progress.run


## Se houve jogo desde o último salvamento ou desde que a partida foi retomada, para a saída
## avisar antes de perder o que foi feito. Os primeiros SLACK_TIME segundos não contam, a não
## ser que ele já tenha achado um item ou vencido um chefe: quem salva diante do baú o abre em
## menos que isso. Numa partida nova, sem salvamento, conta desde o começo dela. Fora do jogo
## contínuo, nada se salva, e nada se perde.
static func unsaved() -> bool:
	if not Progress.active:
		return false
	var fresh := {"run_ticks": 0, "opened": {}, "chapters_done": 0}
	var saved := known_only(_last.get("progress", {}), fresh)
	if saved["opened"] != Progress.opened or saved["chapters_done"] != Progress.chapters_done:
		return true
	var since: int = Progress.run_ticks - saved["run_ticks"]
	return absi(since) > SLACK_TIME * Engine.physics_ticks_per_second


## A partida do arquivo em poucas palavras, lida sem carregá-la: o lugar e o tempo jogado,
## como "IV Canil  0:12:40", "Mundo  0:03:10" ou "Semente 4  0:20:00". Com with_time falso,
## só o lugar. Vazio sem partida. Um arquivo velho sem algum campo dá o que der com o resto.
static func summary(with_time := true) -> String:
	var state := _read()
	if state.is_empty():
		return ""
	var progress := known_only(state["progress"], {"seed": 0, "run_ticks": 0})
	var chapter: int = state["chapter"]
	var place := "Mundo"
	if progress["seed"] != 0:
		place = "Semente %06d" % progress["seed"]
	elif chapter == Progress.HOME:
		place = "Casa"
	elif chapter != IN_WORLD:
		place = ChapterData.name_of(chapter)
	if not with_time:
		return place
	return "%s  %s" % [place, GameMath.played_text(maxi(progress["run_ticks"], 0))]


## Grava a partida. Devolve falso se o arquivo não pôde ser escrito.
static func save(tree: SceneTree) -> bool:
	var chapter := Chapter.find(tree)
	var state: Dictionary
	if chapter and not chapter.finished:
		if DungeonState.starts_over:
			state = _entry.duplicate(true)
			state["progress"]["run_ticks"] = Progress.run_ticks
		else:
			state = _capture(chapter.data.number)
			state["dungeon"] = DungeonState.record(chapter)
	else:
		state = _capture(Progress.HOME if Home.is_open(tree) else IN_WORLD)
		var player := Player.find(tree)
		if player and not chapter:
			state["spot"] = player.global_position
	if not _write(state):
		return false
	_last = state
	return true


## Retoma a partida do arquivo.
static func resume(tree: SceneTree) -> void:
	_restore(_read())
	DungeonState.await_scene(_last["dungeon"])
	reopen(tree)


## Derrota numa semente: tudo volta ao último salvamento, menos o relógio, ou ao começo da
## semente se não houve nenhum.
static func rewind() -> void:
	if _last.is_empty():
		Progress.restart_seed()
		return
	var ticks := Progress.run_ticks
	_restore(_last)
	Progress.run_ticks = ticks


static func has_rewind() -> bool:
	return not _last.is_empty()


## Abre o lugar em que a partida foi salva: a dungeon, desde a porta, a casa ou o mundo.
static func reopen(tree: SceneTree) -> void:
	var chapter: int = _last.get("chapter", IN_WORLD)
	if chapter == IN_WORLD:
		Flow.go_to_overworld(tree)
		return
	if chapter == Progress.HOME:
		Flow.open(tree, Flow.HOME_SCENE)
		return
	RunSettings.chapter = chapter
	Flow.open(tree, Flow.CHAPTER_SCENE)


static func _capture(chapter: int) -> Dictionary:
	return {
		"version": VERSION,
		"chapter": chapter,
		"entrance": Progress.return_entrance,
		"spot": Progress.NO_SPOT,
		"land": _land(chapter),
		"hints": RunSettings.hints,
		"progress": Progress.snapshot(),
		"loadout": Loadout.snapshot(),
		"dungeon": {},
	}


static func _restore(state: Dictionary) -> void:
	Progress.restore(state["progress"])
	Loadout.restore(state["loadout"])
	RunSettings.hints = state["hints"]
	Progress.return_entrance = state["entrance"]
	Progress.return_spot = (
		state["spot"] if state["land"] == _land(state["chapter"]) else Progress.NO_SPOT
	)
	_last = state


## O mapa do mundo, ou o da casa, resumido: um ponto salvo só vale no mapa em que foi salvo.
static func _land(chapter: int) -> String:
	var map: Array = HomeLayout.MAP if chapter == Progress.HOME else WorldLayout.MAP
	return "\n".join(map).md5_text()


## Escreve ao lado, confere, guarda a partida de antes em OLD e só então troca. No Windows a
## troca apaga o arquivo velho e depois põe o novo no lugar, e uma queda entre as duas coisas
## deixava o jogador sem nenhum. Um arquivo que já não se lê não toma o lugar do OLD bom.
static func _write(state: Dictionary) -> bool:
	var draft := path + DRAFT
	var file := FileAccess.open(draft, FileAccess.WRITE)
	if file == null:
		return false
	var stored := file.store_string(JSON.stringify(JSON.from_native(state)))
	file.close()
	if not stored or _read_file(draft).is_empty():
		return false
	if not _read_file(path).is_empty():
		DirAccess.rename_absolute(path, path + OLD)
	return DirAccess.rename_absolute(draft, path) == OK


## A partida do arquivo ou, se ele falta ou não se lê, a de antes dela. Vazio sem nenhuma.
static func _read() -> Dictionary:
	var state := _read_file(path)
	return state if not state.is_empty() else _read_file(path + OLD)


## O estado de um arquivo, ou vazio se não há arquivo, se ele está estragado ou se é de um
## jogo mais novo que mudou de formato.
static func _read_file(from: String) -> Dictionary:
	if not FileAccess.file_exists(from):
		return {}
	var parser := JSON.new()
	if parser.parse(FileAccess.get_file_as_string(from)) != OK:
		return {}
	# Um dicionário do Godot em JSON diz o próprio tipo.
	if not parser.data is Dictionary or parser.data.get("type") != "Dictionary":
		return {}
	var found: Variant = JSON.to_native(parser.data)
	if not found is Dictionary or not found.get("progress") is Dictionary:
		return {}
	var state := known_only(found, _capture(IN_WORLD))
	if state["version"] > VERSION:
		return {}
	# O tutorial, que já teve porta no mundo, também volta ao mundo.
	var chapter: int = state["chapter"]
	if chapter != Progress.HOME and not chapter in range(1, ChapterData.count() + 1):
		state["chapter"] = IN_WORLD
	return state


## O que foi lido, só com os campos que este jogo conhece e do tipo que ele espera. O que
## falta vem de defaults.
static func known_only(found: Dictionary, defaults: Dictionary) -> Dictionary:
	var result := defaults.duplicate(true)
	for key: String in defaults:
		if typeof(found.get(key)) == typeof(defaults[key]):
			result[key] = found[key]
	return result
