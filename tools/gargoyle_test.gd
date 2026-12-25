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
## faria. Antes da luta, confere no jogo o que só a torre tem: as quatro quedas seguidas
## pela chaminé, do alto ao térreo, e o voo de uma tocha à outra no andar 3. Cada
## conferência imprime uma linha, e a última diz quantas falharam. Não muda nada no
## projeto.

const CHAPTER := 6
## Entrada da sala do chefe, em casas.
const ENTRANCE := Vector2i(57, 8)
## Limite de quadros esperando cada fase.
const WAIT := 900
const EARS_SLOT := &"item_a"
const FIRE_SLOT := &"item_y"
## Quadros entre uma batida de orelhas e a outra, e o limite de um voo.
const BEAT := 30
const FLIGHT_LIMIT := 400


func _run() -> void:
	await _open_chapter(ChapterData.load_number(CHAPTER))
	_expect("a torre abre", _player != null)
	_expect("tema do céu", DungeonTheme.for_chapter(CHAPTER).name == "sky")
	_player.invulnerable = true
	_remove_enemies()
	_player.give_item(Item.Id.EARS)
	Loadout.assign(EARS_SLOT, Item.Id.EARS)
	Loadout.assign(FIRE_SLOT, Item.Id.FIRE)
	await _check_chimney()
	await _check_torches()
	_player.global_position = ChapterMap.center_of(ENTRANCE)
	await _frames(30)
	var boss := _find(Gargoyle) as Gargoyle
	_expect("a gárgula está na sala", boss != null)
	if boss:
		await _check_boss(boss)
	await _finish_checks("GARGULA")


## A chaminé: da plataforma do chefe se voa até a janela em (63, 20), e parar de bater
## as orelhas em cima dela leva ao andar 3. Dali cada buraco fica ao lado do lugar onde
## se cai, até o térreo.
func _check_chimney() -> void:
	await _go(Vector2i(60, 15), Vector2.DOWN)
	var flew := await _fly_to(Vector2i(63, 20))
	await _frames(REST * 4)
	_expect("chaminé: a queda do andar 4, vindo do voo", flew and _here() == Vector2i(23, 20))
	for step: Array in [
		[&"move_right", Vector2i(65, 42), "do andar 3"],
		[&"move_left", Vector2i(24, 54), "do andar 2"],
		[&"move_right", Vector2i(63, 64), "do andar 1, no térreo"],
	]:
		await _hold(step[0], REST)
		await _frames(REST * 4)
		_expect("chaminé: a queda %s" % step[2], _here() == step[1])
	_expect("chaminé: cair não fere", _player.health == _player.max_health)


## As tochas do andar 3, em (10, 19) e (12, 30), cada uma com paredes dos três lados: só
## se acende cada uma da ilha dela, e o voo entre as duas cabe nos 4 s.
func _check_torches() -> void:
	var torches := _in_room(_room_of(Vector2i(10, 19)), TimedTorch)
	for cell: Vector2i in [Vector2i(5, 19), Vector2i(5, 30)]:
		await _go(cell, Vector2.RIGHT, REST * 3)
		await _tap([FIRE_SLOT])
		await _frames(REST * 2)
	var dark := torches.all(func(torch: TimedTorch) -> bool: return not torch.lit)
	_expect("tochas: da varanda não se acende nenhuma", torches.size() == 2 and dark)
	await _go(Vector2i(10, 20), Vector2.UP, REST * 4)
	await _tap([FIRE_SLOT])
	await _hold(&"move_down", 10)
	var start := Clock.tick
	var flew := await _fly_to(Vector2i(12, 29))
	# As orelhas pousam antes de a chama sair.
	await _frames(REST)
	await _hold(&"move_down", 4)
	await _tap([FIRE_SLOT])
	print("  tochas: voo %s, %d ticks de uma à outra" % [flew, Clock.tick - start])
	await _frames(REST)
	var held := torches.all(func(torch: TimedTorch) -> bool: return torch.held)
	_expect("tochas: num voo só, acendem as duas e a porta abre", flew and held)


## Voa em linha reta até a casa, batendo as orelhas no ritmo. Falso se caiu ou não chegou.
func _fly_to(cell: Vector2i) -> bool:
	for frame: int in FLIGHT_LIMIT:
		if _falling() or _near(cell):
			break
		if frame % BEAT == 0:
			Input.action_press(EARS_SLOT)
		elif frame % BEAT == 2:
			Input.action_release(EARS_SLOT)
		_head_to(_center(cell))
		await _frames(1)
	var there := _near(cell)
	_release_all()
	return there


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
