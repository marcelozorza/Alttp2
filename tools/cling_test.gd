extends PlayTest
## Teste do golpe em quem cola no chefe (enemies/cling.gd), nos nove chefes. Rodado pelo Godot sem
## tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/cling_test.tscn
##
## A regra é a mesma para todos (Marcelo, 2026-12-27): mais de um segundo na região de onde a espada
## alcança o chefe, meio segundo de aviso, e um golpe nessa mesma região. Na sala de verdade de
## cada um, confere que o golpe tem desenho em cada folha, que a região dele é a que a espada
## alcança, que quem insiste apanha, que quem reage ao aviso escapa andando (ou voando, na torre),
## que quem entra e sai não vê aviso, e que é um golpe de cada vez: o que o chefe fosse fazer no
## meio do aviso, como refazer a armadura ou decolar, espera o golpe acabar. O Rei de Ferro passa
## por tudo duas vezes, de pé e de joelhos.
## Cada conferência imprime uma linha, e a última diz quantas falharam. Não muda nada no projeto.

const CHAPTERS := 9
## Ticks entre o aviso e o primeiro passo de quem reage a ele.
const REACTION := 15
## O mesmo para quem só tem buraco por perto e sai voando: o pulo leva 5 ticks a mais que o passo.
const QUICK_REACTION := 12
## O mais longe, em pixels, que alguém anda para sair, no tempo que sobra do aviso.
const WALKABLE := 48.0
const FLY := &"item_a"
## Ao lado do chefe, em pixels, dentro da região.
const BESIDE := Vector2(60.0, 0.0)
## Ticks que qualquer espera por um aviso leva, com folga.
const LIMIT := 300
## Quanto o descanso do chefe estica aqui, para o ataque dele não vir no meio da conferência.
const LONG_REST := 100.0
## Até onde a conferência da região vai em volta do chefe, e de quanto em quanto, em pixels.
const FAR := Vector2i(100, 90)
const STEP := Vector2i(20, 18)
## Os nomes das folhas de desenho que um chefe pode ter com ele à vista.
const SKINS: Array[String] = ["shell_sheet", "frost_sheet", "core_sheet", "ruffled_sheet"]

var _boss: Boss
var _name := ""
var _room := Rect2i()
## Onde o chefe fica durante as conferências.
var _lair := Vector2.ZERO
var _kneeling := false


func _run() -> void:
	for number: int in CHAPTERS:
		RunSettings.chapter = number
		await _open_chapter(ChapterData.load_number(number))
		_boss = _dungeon_boss()
		_room = _room_of(ChapterMap.cell_of(_boss.global_position))
		_name = _boss.name
		_kneeling = false
		_player.restore(Item.bits([Item.Id.SPRING, Item.Id.EARS]), _player.max_health_cap)
		Loadout.assign(FLY, Item.Id.EARS)
		_stretch_rest()
		await _place(_boss.arena.get_center())
		_chapter.rooms.activate(_room, true)
		_lair = _resting_spot()
		_check_art()
		# O do gorila só pega em cima do pilar, e quem o confere é tools/gorilla_test.gd.
		if _boss is Gorilla:
			_chapter.queue_free()
			await _frames(4)
			continue
		await _check_region()
		await _check_blow()
		await _check_visits()
		if _boss is IronKing:
			_kneeling = true
			_name += " de joelhos"
			await _check_blow()
			await _check_visits()
			await _check_wait(&"_exposed_damage", &"exposed_damage_cap", _is_forging)
		elif _boss is Gargoyle:
			await _check_wait(&"_perch_damage", &"perch_damage_limit", _is_leaving)
			await _check_corners()
		elif _boss is DrillMole:
			await _check_wait(&"_fall_damage", &"fall_damage_cap", _is_rolling)
		_chapter.queue_free()
		await _frames(4)
	await _finish_checks("COLADO")


# --- Cada chefe em descanso -----------------------------------------------


## O tempo de descanso de cada um, esticado.
func _stretch_rest() -> void:
	for time: StringName in [&"approach_time", &"perch_time", &"belly_time", &"stagger_time"]:
		if time in _boss:
			_boss.set(time, _boss.get(time) * LONG_REST)
	_boss.shell_regrow_time *= LONG_REST
	_boss.walk_speed = 0.0


## A gárgula descansa no meio de uma plataforma, e os outros, no meio da sala.
func _resting_spot() -> Vector2:
	if _boss is Gargoyle:
		return (_boss as Gargoyle).footings()[0].get_center()
	return _boss.arena.get_center()


## Põe o chefe no lugar dele, em descanso e aberto à espada, e o Giorgino a esta distância.
func _face_off(offset: Vector2) -> void:
	_release_all()
	_boss.global_position = _lair
	_boss.velocity = Vector2.ZERO
	await _place(_lair + offset, Vector2.ZERO, 1)
	_player.set("_invincible_until_tick", 0)
	_rest()


## Abre o chefe à espada, como a sala faria, e o põe em descanso.
func _rest() -> void:
	var now := Clock.tick
	_boss.health = _boss.max_health
	_boss.set("_shell", false)
	_boss.set("_frost", false)
	_boss.set("_shell_break_tick", now)
	(_boss.get("_cling") as Cling).reset()
	# Passado o tempo entre dois golpes que valem.
	_boss.set("_hit_tick", now - LIMIT)
	if _boss is Gargoyle:
		_boss.set("_perch_damage", 0)
		_boss.set("_perch_tick", now)
		_boss.set("_altitude", 0.0)
		_boss.call("_set_phase", Gargoyle.Phase.PERCH)
	elif _boss is DrillMole:
		_boss.set("_fall_damage", 0)
		_boss.set("_belly_tick", now)
		_boss.call("_set_phase", DrillMole.Phase.BELLY)
	elif _boss is IronKing:
		_boss.set("_exposed_damage", 0)
		_boss.set("_stagger_until_tick", now + LIMIT * 10 if _kneeling else -1)
		_boss.call("_enter", Boss.State.CHARGE_RECOVER if _kneeling else Boss.State.APPROACH)
	else:
		if _boss is Panther:
			# Tomando distância, ela não agacha.
			_boss.set("_charm_until_tick", now + LIMIT * 10)
			_boss.set("_retreat_until_tick", now + LIMIT * 10)
		_boss.set("_cycle_taken", 0)
		_boss.call("_enter", Boss.State.APPROACH)


func _is_warning() -> bool:
	if _boss is Gargoyle:
		return _boss.get("_phase") == Gargoyle.Phase.SNAP_WINDUP
	if _boss is DrillMole:
		return _boss.get("_phase") == DrillMole.Phase.SNAP_WINDUP
	return _boss.get("_state") == Boss.State.SNAP_WINDUP


func _is_striking() -> bool:
	if _boss is Gargoyle:
		return _boss.get("_phase") == Gargoyle.Phase.SNAP
	if _boss is DrillMole:
		return _boss.get("_phase") == DrillMole.Phase.SNAP
	return _boss.get("_state") == Boss.State.SNAP


## O que cada um faz quando já levou tudo o que aceita.
func _is_forging() -> bool:
	return _boss.get("_state") == Boss.State.SLAM_WINDUP and (_boss as IronKing).is_armored()


func _is_leaving() -> bool:
	return _boss.get("_phase") == Gargoyle.Phase.TAKEOFF


func _is_rolling() -> bool:
	return _boss.get("_phase") == DrillMole.Phase.ROLL


func _is_pit(point: Vector2) -> bool:
	return _chapter.map.is_pit(ChapterMap.cell_of(point))


# --- As conferências ------------------------------------------------------


## O aviso e o golpe estão desenhados nas três direções e em cada folha, com o tempo da regra.
func _check_art() -> void:
	var times := {&"snap_windup": GameMath.ticks(Cling.WARNING), &"snap": Boss.SNAP_TICKS}
	var wrong := PackedStringArray()
	for skin: String in SKINS:
		var sheet := _boss.get(skin) as SpriteSheet
		if not sheet:
			continue
		wrong.append_array(_missing(sheet, skin, "", times))
		if _boss is IronKing and skin == "core_sheet":
			wrong.append_array(_missing(sheet, skin, "kneel_", times))
	var what := "%s: o golpe tem desenho no tempo certo" % _name
	_expect(what if wrong.is_empty() else "%s, menos %s" % [what, wrong], wrong.is_empty())


## As poses que faltam numa folha, ou que têm outro tempo.
func _missing(sheet: SpriteSheet, skin: String, stance: String, times: Dictionary) -> Array:
	var wrong := []
	for clip: StringName in times:
		for side: String in SpriteSheet.SIDES:
			var pose := StringName(stance + clip + side)
			# De barriga para cima, a toupeira tem um lado só, e o nome vem sem ele.
			if sheet.clips.has(stance + clip):
				pose = stance + clip
			if not sheet.clips.has(pose) or sheet.span(pose) != times[clip]:
				wrong.append("%s em %s" % [pose, skin])
	return wrong


## A região do golpe é a mesma de onde a espada o acerta, ponto a ponto, em volta dele.
func _check_region() -> void:
	var base := _boss.get_node("Base") as CollisionShape2D
	var wrong := PackedVector2Array()
	var points := 0
	# O golpe carregado pode espantar a gárgula, e o vento da decolagem levaria o Giorgino
	# para longe antes da conta do alcance.
	var gust: Variant = _boss.get("gust_speed")
	if gust != null:
		_boss.set("gust_speed", 0.0)
	for x: int in range(-FAR.x, FAR.x + 1, STEP.x):
		for y: int in range(-FAR.y, FAR.y + 1, STEP.y):
			var offset := Vector2(x, y)
			if _is_pit(_lair + offset):
				continue
			await _face_off(offset)
			var life := _boss.health
			_player.facing = GameMath.snap_4(_boss.global_position - _player.global_position)
			_player.sword.charged_attack(_player.facing)
			await _frames(_player.sword.charged_ticks + 1)
			points += 1
			if (_boss.health < life) != Cling.reaches(_player, base):
				wrong.append(offset)
	if gust != null:
		_boss.set("gust_speed", gust)
	var what := "%s: o golpe pega onde a espada alcança, %d pontos" % [_name, points]
	_expect(what if wrong.is_empty() else "%s, menos %s" % [what, wrong], wrong.is_empty())


## Quem insiste apanha, e quem reage ao aviso escapa, de qualquer lado em que esteja encostado.
func _check_blow() -> void:
	_expect("%s: quem cola por um segundo apanha" % _name, await _cling_at(BESIDE, false))
	var caught := PackedStringArray()
	var tried := 0
	for side: int in 8:
		var way := Vector2.from_angle(side * PI / 4.0)
		var touching := way * _boss_edge(way) + Vector2(0.0, -4.0)
		if _is_pit(_lair + touching) or _is_in_wall(touching):
			continue
		tried += 1
		if await _cling_at(touching, true):
			caught.append(str(GameMath.snap_8(way)))
	var what := "%s: quem reage ao aviso escapa, %d lados" % [_name, tried]
	_expect(what if caught.is_empty() else "%s, menos %s" % [what, caught], caught.is_empty())


## Fica colado nele neste ponto até o aviso, e então insiste ou reage e sai para fora. Diz se
## levou o golpe ou caiu.
func _cling_at(offset: Vector2, flees: bool) -> bool:
	await _face_off(offset)
	await _wait_warning(offset)
	var refuge := _player.global_position
	if flees:
		refuge = _way_out(offset)
		var flies := _player.global_position.distance_to(refuge) > WALKABLE
		await _frames(QUICK_REACTION if flies else REACTION)
		if flies:
			refuge = _player.global_position + GameMath.snap_8(offset) * 2.0 * WALKABLE
			_head_to(refuge)
			await _tap([FLY])
	var fell := false
	while _is_warning():
		if flees:
			_head_to(refuge)
		await _frames(1)
		fell = fell or _falling()
	await _frames(2)
	var hurt := _player.health < _player.max_health
	_release_all()
	# De volta ao chão firme, para a conferência seguinte não começar no ar.
	_player.global_position = _lair
	if _player.belt.is_flying():
		await _tap([FLY])
	while _player.is_floating() or _falling():
		await _frames(1)
	return hurt or fell


## O ponto mais perto fora da região aonde se chega andando reto em chão firme.
func _way_out(offset: Vector2) -> Vector2:
	var best := offset
	var shortest := INF
	for side: int in 8:
		var way := Vector2.from_angle(side * PI / 4.0)
		var run := 0.0
		while run < shortest and _reaches(offset + way * run):
			run = INF if _is_barred(way) else run + 2.0
		if run < shortest:
			best = offset + way * (run + 2.0 * SLACK)
			shortest = run
	_player.global_position = _lair + offset
	return _lair + best


## Se, de onde o Giorgino está, não se anda mais para lá: buraco ou parede.
func _is_barred(way: Vector2) -> bool:
	var ahead := way * 4.0
	return _is_pit(_player.global_position + ahead) or _player.test_move(_player.transform, ahead)


## Espera o aviso com o Giorgino preso neste ponto. Diz se ele veio.
func _wait_warning(offset: Vector2) -> bool:
	for _i: int in LIMIT:
		if _is_warning():
			return true
		_player.global_position = _boss.global_position + offset
		await get_tree().physics_frame
	return false


## Se a esta distância do chefe só há parede.
func _is_in_wall(offset: Vector2) -> bool:
	return _player.test_move(Transform2D(0.0, _lair + offset), Vector2.ZERO)


## Quanto anda, a partir dos pés do chefe, quem encosta nele por um lado.
func _boss_edge(way: Vector2) -> float:
	var base := (_boss.get_node("Base") as CollisionShape2D).shape as RectangleShape2D
	var gap := base.size / 2.0 + Vector2(14.0, 14.0)
	return minf(gap.x / maxf(absf(way.x), 0.01), gap.y / maxf(absf(way.y), 0.01))


## Quem bate por menos de um segundo e sai não vê aviso nenhum.
func _check_visits() -> void:
	await _face_off(BESIDE)
	var alone := true
	for tick: int in LIMIT:
		var away := 1.0 if tick % 70 < 50 else 2.0
		_player.global_position = _boss.global_position + BESIDE * away
		await get_tree().physics_frame
		alone = alone and not _is_warning()
	_expect("%s: quem entra e sai não leva o golpe" % _name, alone)


## Com o aviso dado, o golpe vem antes de tudo: ele leva o que faltava para o limite, segue no
## aviso, recusa o resto, golpeia, e só então faz o que faria.
func _check_wait(taken: StringName, limit: StringName, answers: Callable) -> void:
	await _face_off(BESIDE)
	await _wait_warning(BESIDE)
	_boss.set(taken, _boss.get(limit) - 1)
	var life := _boss.health
	for _i: int in 3:
		_boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("%s: no aviso, leva só até o limite" % _name, _boss.health == life - 1)
	var ticks := 0
	while _is_warning() and ticks < LIMIT:
		_player.global_position = _boss.global_position + BESIDE
		await get_tree().physics_frame
		ticks += 1
	var whole := ticks >= GameMath.ticks(Cling.WARNING) - 1
	_expect("%s: o limite não encurta o aviso" % _name, whole and _is_striking())
	while _is_striking():
		await get_tree().physics_frame
	_expect("%s: e só depois do golpe ele responde" % _name, answers.call())


## Nas pontas de cada plataforma, que são os lugares com menos chão em volta, quem reage também
## escapa. Na beira do buraco, o golpe fere sem jogar o Giorgino nele. Com chão atrás, joga.
func _check_corners() -> void:
	var boss_name := _name
	for footing: Rect2 in (_boss as Gargoyle).footings():
		for share: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN, Vector2.ONE]:
			_lair = footing.position + footing.size * share
			_name = "%s em %s" % [boss_name, ChapterMap.cell_of(_lair)]
			await _check_blow()
			await _check_edges()
	_name = boss_name
	_lair = (_boss as Gargoyle).footings()[0].position
	await _face_off(BESIDE)
	await _wait_warning(BESIDE)
	while _is_warning():
		await _frames(1)
	await _frames(REST)
	var thrown := _player.global_position.distance_to(_boss.global_position)
	_expect("%s: com chão atrás, joga para longe" % _name, thrown > BESIDE.x + 16.0)


## Encosta em cada ponto da região que dá para um buraco e insiste.
func _check_edges() -> void:
	var fell := PackedVector2Array()
	var hurt := 0
	var edges := 0
	for side: int in 32:
		var way := Vector2.from_angle(side * PI / 16.0)
		var offset := way * _boss_edge(way) + Vector2(0.0, -4.0)
		while not _is_pit(_lair + offset + way * 4.0) and _reaches(offset + way * 4.0):
			offset += way * 4.0
		if _is_pit(_lair + offset) or not _is_pit(_lair + offset + way * 4.0):
			continue
		edges += 1
		await _face_off(offset)
		await _wait_warning(offset)
		while _is_warning():
			await _frames(1)
		hurt += int(_player.health < _player.max_health)
		for _i: int in REST:
			await _frames(1)
			if _falling():
				fell.append(offset)
				break
	var what := "%s: na beira, %d feridos de %d, e no buraco %s" % [_name, hurt, edges, fell]
	_expect(what, edges > 0 and hurt == edges and fell.is_empty())


## Se, a esta distância dos pés dele, o Giorgino está na região do golpe.
func _reaches(offset: Vector2) -> bool:
	_player.global_position = _boss.global_position + offset
	return Cling.reaches(_player, _boss.get_node("Base") as CollisionShape2D)
