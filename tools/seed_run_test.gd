extends PilotTest
## O piloto joga as sementes da cartela (progression/seed_deck.gd) do começo ao fim, rodado
## pelo Godot sem tela:
##
##     godot --headless --fixed-fps 60 --path . res://tools/seed_run_test.tscn -- 3 7
##
## Os números escolhem as sementes. Sem eles, joga as 20, uma depois da outra (uns minutos
## cada). Fica fora de tools/run_smoke_test.sh pela demora: rode quando um mapa mudar.
##
## Para cada semente, começa a partida como o jogador, e repete: escolhe a primeira dungeon
## em que a lógica garante baú novo com o que o Giorgino tem, ou que já se vence; entra pela
## porta; o piloto (tools/seed_run_driver.gd) decide sozinho aonde ir lá dentro para abrir esses
## baús, pelos botões e sem teletransporte; se a dungeon se vence, o chefe cai como no teste do
## jogo inteiro e o Giorgino toca a relíquia; e volta ao mundo, pela pausa ou pela tela de fim.
## No fim, a vitória da semente e o check dela na cartela. Um número de fora da cartela joga a
## semente do gerador, para provar uma candidata. Com "conta", o piloto escreve cada passo.
##
## Quando o piloto se prende, sai pela pausa e entra de novo, como o jogador pode fazer. Se
## nem assim abre nada, sai uma linha "FALHOU" com a dungeon e o que ficou. Uma linha "SEMENTE"
## resume cada uma: visitas, voltas pela pausa e o tempo de jogo do piloto, que anda sem
## lutar. A última linha diz "SEMENTES: N conferências, M falhas".

## Visitas antes de desistir de uma semente.
const MAX_VISITS := 90
## Voltas seguidas à mesma dungeon sem abrir nada, antes de chamar de trava.
const IDLE_RETURNS := 2

var _driver: Node
var _logics := {}


func _run() -> void:
	var placeholder := Node.new()
	get_tree().root.add_child(placeholder)
	get_tree().current_scene = placeholder
	_driver = (load("res://tools/seed_run_driver.gd") as GDScript).new() as Node
	add_child(_driver)
	for chapter: int in range(1, ChapterData.count() + 1):
		_logics[chapter] = ChapterLogic.new(ChapterData.load_number(chapter))
	var chosen: Array[int] = []
	for argument: String in OS.get_cmdline_user_args():
		if argument.is_valid_int():
			chosen.append(argument.to_int())
	if chosen.is_empty():
		chosen.assign(range(1, SeedDeck.count() + 1))
	for number: int in chosen:
		await _play_seed(number)
	get_tree().paused = false
	await _finish_checks("SEMENTES")


func _check(what: String, passed: bool, detail := "") -> void:
	_checks += 1
	if passed:
		print("ok: %s" % what)
	else:
		_failures += 1
		print("FALHOU: %s %s" % [what, detail])


## Espera a cena atual virar a do caminho, até max ticks.
func _wait_scene(path: String, ticks: int) -> bool:
	for _i: int in ticks:
		var scene := _scene()
		if scene and scene.scene_file_path == path and scene.is_node_ready():
			await _frames(10)
			return true
		await _frames(1)
	return false


func _play_seed(number: int) -> void:
	print("== semente %d" % number)
	var failures := _failures
	get_tree().paused = false
	Progress.start_seed(number)
	Flow.open(get_tree(), Flow.OVERWORLD_SCENE)
	await _wait_scene(Flow.OVERWORLD_SCENE, 120)
	var visits := 0
	var returns := 0
	var idle := 0
	var last := 0
	while visits + returns < MAX_VISITS and not Progress.all_done():
		var plan := _next_visit()
		if plan.is_empty():
			break
		var again: bool = plan[0] == last
		visits += int(not again)
		returns += int(again)
		last = plan[0]
		var missed := await _visit(visits, plan)
		if missed.is_empty() or missed.size() < plan[1].size() + int(plan[2]):
			idle = 0
			continue
		idle += 1
		if idle > IDLE_RETURNS:
			_check(
				"semente %d, %s" % [number, ChapterData.name_of(plan[0])],
				false,
				"ficaram %s" % ",".join(missed)
			)
			break
	_check("semente %d vencida" % number, Progress.all_done(), "em %d visitas" % visits)
	if SeedDeck.has(number):
		_check("semente %d com o check na cartela" % number, SeedDeck.is_beaten(number))
	print(
		(
			"SEMENTE %d: %d visitas, %d voltas pela pausa, %s de piloto, %d falhas"
			% [
				number,
				visits,
				returns,
				GameMath.played_text(Progress.run_ticks),
				_failures - failures
			]
		)
	)


## Uma ida a uma dungeon, pela porta, com o que a lógica promete. Devolve o que ficou.
func _visit(visit: int, plan: Array) -> Array[String]:
	var chapter_number: int = plan[0]
	var expected: Array = plan[1]
	var boss: bool = plan[2]
	var since := Progress.run_ticks
	RunSettings.chapter = chapter_number
	Flow.open(get_tree(), Flow.CHAPTER_SCENE)
	if not await _wait_scene(Flow.CHAPTER_SCENE, 120):
		_check("entrada em %s" % ChapterData.name_of(chapter_number), false)
		return ["porta"]
	var chapter := _scene() as Chapter
	var missed: Array[String] = await _driver.call("visit", chapter, chapter_number, expected, boss)
	if boss and "chefe" not in missed:
		await _win(chapter)
	_driver.call("forget")
	var found := expected.filter(func(letter: String) -> bool: return letter not in missed)
	var tools := (
		found
		. map(func(letter: String) -> int: return Progress.seed_items[chapter_number][letter])
		. filter(func(item: int) -> bool: return item in Randomizer.PROGRESSION)
	)
	print(
		(
			"  visita %d: %s, %s, baús %s%s%s%s"
			% [
				visit,
				ChapterData.name_of(chapter_number),
				GameMath.time_text(Progress.run_ticks - since),
				",".join(found) if found else "-",
				", chefe" if boss and "chefe" not in missed else "",
				", ganhou " + ",".join(tools.map(_item_name)) if tools else "",
				", ficaram " + ",".join(missed) if missed else ""
			]
		)
	)
	if Progress.all_done():
		return missed
	get_tree().paused = false
	Flow.leave_chapter(get_tree())
	if not await _wait_scene(Flow.OVERWORLD_SCENE, 120):
		_check("volta ao mundo", false)
	return missed


static func _item_name(item: int) -> String:
	return Item.Id.keys()[item]


## A próxima visita: [capítulo, baús, chefe], a primeira dungeon em que a lógica garante baú
## novo com as ferramentas achadas nas outras, ou que já se vence. Vazio quando não há. A uma
## dungeon vencida ele só volta quando as outras não dão mais nada, atrás de ferramenta.
func _next_visit() -> Array:
	var back: Array = []
	for chapter: int in range(1, ChapterData.count() + 1):
		if Progress.is_done(chapter) and not back.is_empty():
			continue
		var logic: ChapterLogic = _logics[chapter]
		var tools := _tools_outside(chapter)
		var items: Dictionary = Progress.seed_items[chapter]
		var opened: Dictionary = Progress.dungeon_state(chapter).get("loot", {})
		var expected: Array = []
		for letter: String in logic.guaranteed(items, tools):
			if not _was_opened(chapter, letter, opened):
				expected.append(letter)
		if Progress.is_done(chapter):
			expected = expected.filter(
				func(letter: String) -> bool: return items[letter] in Randomizer.PROGRESSION
			)
			if not expected.is_empty():
				back = [chapter, expected, false]
			continue
		var boss := logic.is_beatable(items, tools)
		if not expected.is_empty() or boss:
			return [chapter, expected, boss]
	return back


## As ferramentas dos baús abertos nas outras dungeons, que a lógica soma às da visita.
func _tools_outside(chapter: int) -> int:
	var tools := 0
	for other: int in Progress.opened:
		if other == chapter:
			continue
		for item: int in Progress.opened[other].values():
			if item in Randomizer.PROGRESSION:
				tools = Item.collect(tools, item)
	return tools


## Se o baú já foi aberto numa visita anterior: o item gravado na hora, ou o baú aberto do
## estado da dungeon.
func _was_opened(chapter: int, letter: String, opened: Variant) -> bool:
	if Progress.opened.get(chapter, {}).has(letter):
		return true
	return opened is Dictionary and (opened as Dictionary).has(letter)


## O chefe cai, o Giorgino toca a relíquia e a tela de fim aparece.
func _win(chapter: Chapter) -> void:
	var player := chapter.player()
	player.invulnerable = true
	for boss: Boss in _in_chapter(Boss, chapter):
		await _beat(boss)
	var relics := []
	for _i: int in 240:
		await _frames(1)
		relics = _in_chapter(Relic, chapter)
		if not relics.is_empty():
			break
	_check("relíquia de %d" % chapter.data.number, not relics.is_empty())
	if relics.is_empty():
		return
	player.global_position = (relics[0] as Relic).global_position
	var end: EndScreen = chapter.get("_end_screen")
	for _i: int in 180:
		await _frames(1)
		if end.visible:
			break
	_check("tela de fim de %d" % chapter.data.number, end.visible)
