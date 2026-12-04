extends Node
## Teste da gárgula, o chefe da Torre suspensa (enemies/gargoyle.gd), rodado
## pelo Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/gargoyle_test.tscn
##
## Abre o capítulo 6 (world/sky_tower/sky_tower_data.gd, a dungeon de teste
## -10 até 2026-12-04), põe o
## Giorgino na entrada da sala do chefe e confere: o tema do céu, as
## plataformas lidas do mapa, que no ar ela não apanha, que ela mergulha e
## pousa numa plataforma que não é a dele, que decola depois do limite de dano
## e que a vida dá de 3 a 4 ciclos com a espada comum. Os golpes são chamados
## direto em take_hit, como a espada faria. Cada conferência imprime uma
## linha, e a última diz quantas falharam. Não muda nada no projeto.

const CHAPTER := 6
## Entrada da sala do chefe, em casas.
const ENTRANCE := Vector2i(49, 8)
## Limite de quadros esperando cada fase.
const WAIT := 900

var _chapter: Chapter
var _player: Player
var _checks := 0
var _failures := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run.call_deferred()


func _run() -> void:
	_chapter = (load(Flow.CHAPTER_SCENE) as PackedScene).instantiate() as Chapter
	_chapter.data = ChapterData.load_number(CHAPTER)
	get_tree().root.add_child(_chapter)
	get_tree().current_scene = _chapter
	await _frames(20)
	_player = _chapter.player()
	_expect("a torre abre", _player != null)
	_expect("tema do céu", DungeonTheme.for_chapter(CHAPTER).name == "sky")
	_player.invulnerable = true
	_player.global_position = (Vector2(ENTRANCE) + Vector2(0.5, 0.5)) * ChapterMap.TILE
	await _frames(30)
	var boss := _find_boss()
	_expect("a gárgula está na sala", boss != null)
	if boss:
		await _check_boss(boss)
	print("GARGULA: %d conferências, %d falhas" % [_checks, _failures])
	get_tree().root.get_node("Music").get("_player").stop()
	for voice: Node in get_tree().root.get_node("Sfx").get_children():
		(voice as AudioStreamPlayer).stop()
	await _frames(10)
	get_tree().quit()


func _check_boss(boss: Gargoyle) -> void:
	_expect("cinco plataformas no mapa", boss.perches().size() == 5)
	_expect("começa visível e no chão", boss.visible and not boss.is_flying())
	var cycles := 0
	var safe := 0
	while boss.health > 0 and safe < 8:
		safe += 1
		var flew := await _until(func() -> bool: return boss.is_flying())
		if cycles == 0:
			_expect("decola", flew)
			var before := boss.health
			boss.take_hit(1, Vector2.DOWN)
			_expect("no ar não apanha", boss.health == before)
		var landed := await _until(func() -> bool: return boss.is_perched())
		if not landed:
			_expect("pousa", false)
			return
		var cell := ChapterMap.cell_of(boss.global_position)
		var tile := _chapter.map.tile(cell)
		var away := boss.global_position.distance_to(_player.global_position) > 64.0
		_expect("pousa em chão firme, longe do Giorgino (%s)" % tile, tile != "," and away)
		cycles += 1
		var hits := 0
		while boss.is_perched() and hits < 10:
			boss.take_hit(1, Vector2.UP)
			hits += 1
			await _frames(8)
		if boss.health > 0:
			_expect("decola depois de 4 golpes (%d)" % hits, hits == boss.perch_damage_limit)
	_expect("vencida em 3 a 4 ciclos (%d)" % cycles, boss.health <= 0 and cycles in [3, 4])
	await _frames(20)
	_expect("a relíquia aparece", _find_relic() != null)


func _until(condition: Callable) -> bool:
	for _i: int in WAIT:
		if condition.call():
			return true
		await get_tree().physics_frame
	return false


func _find_boss() -> Gargoyle:
	for node: Node in _chapter.find_children("*", "", true, false):
		if node is Gargoyle:
			return node as Gargoyle
	return null


func _find_relic() -> Node:
	for node: Node in _chapter.find_children("*", "", true, false):
		if node is Relic:
			return node
	return null


func _frames(n: int) -> void:
	for _i: int in n:
		await get_tree().physics_frame


func _expect(what: String, passed: bool) -> void:
	_checks += 1
	if not passed:
		_failures += 1
	print("%s: %s" % ["ok" if passed else "FALHOU", what])
