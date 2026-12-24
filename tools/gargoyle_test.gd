extends PlayTest
## Teste da gárgula, o chefe da Torre suspensa (enemies/gargoyle.gd), rodado
## pelo Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/gargoyle_test.tscn
##
## Abre o capítulo 6 (world/sky_tower/sky_tower_data.gd, a dungeon de teste
## -10 até 2026-12-04), põe o
## Giorgino na entrada da sala do chefe e confere: o tema do céu, as
## plataformas lidas do mapa, que no ar ela não apanha, que ela mergulha e
## pousa numa plataforma que não é a dele, que decola depois do limite de dano,
## que avisa à vista e pousa ao alcance dele, que mergulha duas vezes com metade da vida,
## que o vento das asas não o leva pela porta, que a vida dá de 3 a 4 ciclos com a espada
## comum e que o Giorgino caído não
## leva a relíquia. Os golpes são chamados direto em take_hit, como a espada
## faria. Cada conferência imprime uma linha, e a última diz quantas falharam. Não
## muda nada no projeto.

const CHAPTER := 6
## Entrada da sala do chefe, em casas.
const ENTRANCE := Vector2i(57, 10)
## Limite de quadros esperando cada fase.
const WAIT := 900


func _run() -> void:
	await _open_chapter(ChapterData.load_number(CHAPTER))
	_expect("a torre abre", _player != null)
	_expect("tema do céu", DungeonTheme.for_chapter(CHAPTER).name == "sky")
	_player.invulnerable = true
	_player.global_position = ChapterMap.center_of(ENTRANCE)
	await _frames(30)
	var boss := _find(Gargoyle) as Gargoyle
	_expect("a gárgula está na sala", boss != null)
	if boss:
		await _check_boss(boss)
	await _finish_checks("GARGULA")


func _check_boss(boss: Gargoyle) -> void:
	_expect("cinco plataformas no mapa", boss.perches().size() == 5)
	_expect("começa visível e no chão", boss.visible and not boss.is_flying())
	await _check_gust(boss)
	var cycles := 0
	var safe := 0
	var aims := 0
	var blind := 0
	while boss.health > 0 and safe < 8:
		safe += 1
		var flew := await _until(func() -> bool: return boss.is_flying())
		if cycles == 0:
			_expect("decola", flew)
			var before := boss.health
			boss.take_hit(1, Vector2.DOWN)
			_expect("no ar não apanha", boss.health == before)
		var before_landing := aims
		var wounded := boss.health * 2 <= boss.max_health
		var landed := false
		var mark: Node = null
		for _i: int in WAIT:
			var aim := _mark()
			if aim and aim != mark:
				aims += 1
				blind += 0 if _in_view(boss.global_position) else 1
			mark = aim
			landed = boss.is_perched()
			if landed:
				break
			await _frames(1)
		if not landed:
			_expect("pousa", false)
			return
		var dives := aims - before_landing
		_expect(
			"mergulha %d vez(es) com vida %d" % [dives, boss.health], dives == (2 if wounded else 1)
		)
		var cell := ChapterMap.cell_of(boss.global_position)
		var tile := _chapter.map.tile(cell)
		var away := boss.global_position.distance_to(_player.global_position) > 64.0
		_expect("pousa em chão firme, longe do Giorgino (%s)" % tile, tile != "," and away)
		_expect(
			"pousa onde ele alcança voando",
			boss.global_position.distance_to(_player.global_position) <= Gargoyle.PERCH_REACH
		)
		cycles += 1
		var hits := 0
		while boss.is_perched() and hits < 10:
			boss.take_hit(1, Vector2.UP)
			hits += 1
			await _frames(8)
		if boss.health > 0:
			_expect("decola depois de 4 golpes (%d)" % hits, hits == boss.perch_damage_limit)
	_expect("todo aviso do mergulho é à vista (%d de %d fora)" % [blind, aims], blind == 0)
	_expect("vencida em 3 a 4 ciclos (%d)" % cycles, boss.health <= 0 and cycles in [3, 4])
	await _frames(20)
	_expect("a relíquia aparece", _find(Relic) != null)
	await _check_fallen()


## Ela decola da plataforma da porta com o Giorgino entre ela e a saída.
func _check_gust(boss: Gargoyle) -> void:
	var room := _chapter.rooms.current
	boss.global_position = boss.perches()[1]
	await _place(boss.global_position + Vector2(16.0, 30.0), Vector2.ZERO, 2)
	boss._take_off()
	await _frames(GameMath.ticks(boss.takeoff_time) + 4)
	_expect("o vento das asas não leva pela porta", _chapter.rooms.current == room)
	await _place(ChapterMap.center_of(ENTRANCE))


## O alvo do mergulho em andamento, ou null.
func _mark() -> Node:
	for child: Node in FloorEffects.of(_player).get_children():
		if child is Gargoyle.Mark and not child.is_queued_for_deletion():
			return child
	return null


func _in_view(point: Vector2) -> bool:
	var middle := get_viewport().get_camera_2d().global_position
	return Rect2(middle - Stage.SCREEN / 2.0, Stage.SCREEN).has_point(point)


## Quem cai com a relíquia ainda no ar, bem onde ela pousa, não a leva. Até
## 2026-12-24 ela o levantava, e a derrota virava capítulo concluído.
func _check_fallen() -> void:
	var taken: Array[Relic] = []
	var relic := Relic.new()
	relic.position = _player.position
	relic.leap_from(_player.global_position)
	relic.collected.connect(taken.append.bind(relic))
	_player.get_parent().add_child(relic)
	await _frames(BossFall.LAST_BLAST)
	_player.invulnerable = false
	_player.take_hit(_player.max_health, Vector2.ZERO)
	_expect("cai com a relíquia no ar", _player.is_dead() and not relic.monitoring)
	await _frames(Relic.LEAP_TICKS + REST / 2)
	_expect("caído, não leva a relíquia", relic.monitoring and taken.is_empty())


func _until(condition: Callable) -> bool:
	for _i: int in WAIT:
		if condition.call():
			return true
		await get_tree().physics_frame
	return false
