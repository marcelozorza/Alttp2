extends PlayTest
## Teste dos quatro chefes antigos, os que partem de enemies/boss.gd sem regra própria de
## movimento: o guardião de gelo, a sentinela, o guardião antigo e o colosso. Rodado pelo
## Godot sem tela, junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/guardians_test.tscn
##
## Na sala de verdade de cada um, confere que casca cede a que golpe, que a investida
## corre na direção travada, que a onda se pula (a alta, só com a mola forte) e que ele
## luta na sala inteira: a onda chega ao canto mais longe, quem está longe ou no vão da
## porta leva outra pancada no lugar da investida, a porta não prende o chefe, e o golpe
## tomado junto dela não joga o Giorgino para fora. Nos dois que golpeiam quem cola neles
## (enemies/cling.gd), confere que o golpe tem desenho em cada casca, que a região dele é a que a
## espada alcança, que quem insiste apanha, que quem reage ao aviso escapa andando, e que os outros
## não o têm. Confere também que o desenho não pisca de lado enquanto ele anda e que os cacos da
## casca nunca sobram no chão.
## Cada conferência imprime uma linha, e a última diz quantas falharam. Não muda nada no projeto.

## Golpes que tiram a casca de cada chefe, na ordem, por capítulo.
const KEYS := {
	0: [Hit.Kind.FIRE],
	1: [Hit.Kind.BLAST, Hit.Kind.FIRE],
	2: [Hit.Kind.STRONG_FIRE],
	3: [Hit.Kind.BLAST],
}
const COLOSSUS := 3
## Os que golpeiam quem cola neles (Marcelo, 2026-12-27: "vamos vendo um por um").
const SNAPPERS: Array[int] = [1, 2]
## Ticks entre o aviso e o primeiro passo de quem reage a ele.
const REACTION := 15
const JUMP := &"item_a"
## Lado a lado com ele, em pixels: dentro do alcance da investida, sem encostar.
const BESIDE := Vector2(100.0, 0.0)
## Longe o bastante para o pulo caber entre a pancada e a chegada da onda.
const APART := Vector2(200.0, 0.0)
## Velocidade da onda (enemies/shockwave.gd), em pixels por segundo.
const WAVE_SPEED := 240.0
## Ticks do aperto até o meio do pulo, na mola comum e na forte.
const RISE := 16
const STRONG_RISE := 21
## Ticks do aperto até a onda passar, com ela embaixo dele na saída do pulo e no pouso.
const JUST_UP := 10
const JUST_DOWN := 33
## Segundos de uma casca que volta logo, para a conferência dos cacos não esperar a inteira.
const SHORT_REGROW := 1.2
## Ticks que qualquer ciclo de ataque leva, e a volta inteira da onda na sala maior.
const CYCLE := 300
const LONG_WAVE := 480

var _boss: Boss
var _room := Rect2i()
var _name := ""


func _run() -> void:
	for number: int in KEYS:
		RunSettings.chapter = number
		await _open_chapter(ChapterData.load_number(number))
		_boss = _in_chapter(Boss)[0]
		_room = _room_of(ChapterMap.cell_of(_boss.global_position))
		_name = _boss.name
		_player.restore(Item.bits([Item.Id.SPRING]), _player.max_health_cap)
		# A primeira pancada não pode pegar a entrada na sala.
		await _place(_boss.arena.get_center())
		_check_shell(KEYS[number])
		await _check_shards(KEYS[number])
		await _check_charge()
		await _check_turning()
		await _check_waves(number == COLOSSUS)
		await _check_corners()
		await _check_door()
		await _check_cling(number in SNAPPERS)
		await _check_defeat(KEYS[number])
		_chapter.queue_free()
		await _frames(4)
	await _finish_checks("GUARDIÕES")


## Repõe o chefe acordado num ponto, com o Giorgino em outro, e escolhe o próximo ataque.
func _face_off(boss_at: Vector2, hero_at: Vector2, slam: bool) -> void:
	_chapter.rooms.activate(_room, false)
	for wave: Node in _in_chapter(Shockwave):
		wave.queue_free()
	await _place(hero_at, Vector2.ZERO, 1)
	_player.set("_invincible_until_tick", 0)
	_chapter.rooms.activate(_room, true)
	_boss.global_position = boss_at
	_boss.set("_next_is_slam", slam)
	_boss.call("_enter", Boss.State.APPROACH)


## Espera um estado do chefe com o Giorgino preso no lugar.
func _wait_state(state: Boss.State, hero_at: Vector2) -> bool:
	for _i: int in CYCLE:
		if _boss.get("_state") == state:
			return true
		_player.global_position = hero_at
		await get_tree().physics_frame
	return false


## O próximo aviso que ele dá: a pancada ou a investida.
func _next_warning(hero_at: Vector2) -> Boss.State:
	for _i: int in CYCLE:
		_player.global_position = hero_at
		await get_tree().physics_frame
		if _boss.get("_state") in [Boss.State.SLAM_WINDUP, Boss.State.CHARGE_WINDUP]:
			return _boss.get("_state")
	return Boss.State.DORMANT


func _check_shell(keys: Array) -> void:
	var full := _boss.health
	for key: Hit.Kind in keys:
		for kind: Hit.Kind in [Hit.Kind.SWORD, Hit.Kind.FIRE, Hit.Kind.BLAST]:
			if kind != key:
				_boss.take_hit(1, Vector2.UP, kind)
		_expect("%s: com a casca, o golpe errado não fere" % _name, _boss.health == full)
		_boss.take_hit(1, Vector2.UP, key)
	_boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	_expect("%s: sem a casca, a espada fere" % _name, _boss.health == full - 1)


## Com a casca aberta há pouco, os cacos ficam até o tick em que ela fecha. A luta que
## recomeça os leva antes disso.
func _check_shards(keys: Array) -> void:
	_player.invulnerable = true
	var whole_time := _boss.shell_regrow_time
	_boss.shell_regrow_time = SHORT_REGROW
	var steady := true
	while _boss.shell_ticks_left() > 0:
		steady = steady and _shards() == keys.size()
		await get_tree().physics_frame
	_expect("%s: os cacos somem no tick em que a casca fecha" % _name, steady and _shards() == 0)
	_boss.shell_regrow_time = whole_time
	await _break_open(keys)
	_boss.reset()
	await _frames(1)
	_expect("%s: a luta recomeça sem cacos" % _name, _shards() == 0)
	_player.invulnerable = false


func _check_cling(snaps: bool) -> void:
	var middle := _boss.arena.get_center()
	var beside := Vector2(60.0, 0.0)
	await _face_off(middle, middle + beside, true)
	if not snaps:
		var warned := false
		while _boss.get("_state") == Boss.State.APPROACH:
			_player.global_position = _boss.global_position + beside
			await get_tree().physics_frame
			warned = warned or _boss.get("_state") == Boss.State.SNAP_WINDUP
		_expect("%s: não golpeia quem cola nele" % _name, not warned)
		return
	_check_snap_art()
	await _check_sword_region()
	_expect("%s: quem cola por um segundo apanha" % _name, await _cling_at(beside, Vector2.ZERO))
	var caught := 0
	for side: int in 8:
		var way := Vector2.from_angle(side * PI / 4.0)
		var touching := way * _boss_edge(way) + Vector2(0.0, -4.0)
		caught += int(await _cling_at(touching, GameMath.snap_8(way)))
	_expect("%s: quem reage ao aviso escapa andando, %d de 8" % [_name, 8 - caught], caught == 0)
	# Quem bate por menos de um segundo e sai não vê aviso nenhum.
	await _face_off(middle, middle + beside, true)
	_boss.approach_time *= 10.0
	var pace := _boss.walk_speed
	_boss.walk_speed = 0.0
	var alone := true
	for tick: int in CYCLE:
		var away := 1.0 if tick % 70 < 50 else 2.0
		_player.global_position = _boss.global_position + beside * away
		await get_tree().physics_frame
		alone = alone and _boss.get("_state") == Boss.State.APPROACH
	_boss.approach_time /= 10.0
	_boss.walk_speed = pace
	_expect("%s: quem entra e sai não leva o golpe" % _name, alone)


## O aviso e o golpe estão desenhados nas três direções e em cada casca, com o tempo da regra.
func _check_snap_art() -> void:
	var times := {&"snap_windup": GameMath.ticks(Cling.WARNING), &"snap": Boss.SNAP_TICKS}
	var wrong := PackedStringArray()
	for skin: String in ["shell_sheet", "frost_sheet", "core_sheet"]:
		var sheet := _boss.get(skin) as SpriteSheet
		if not sheet:
			continue
		for clip: StringName in times:
			for side: String in SpriteSheet.SIDES:
				var pose := StringName(clip + side)
				if not sheet.clips.has(pose) or sheet.span(pose) != times[clip]:
					wrong.append("%s em %s" % [pose, skin])
	var what := "%s: o golpe tem desenho no tempo certo" % _name
	_expect(what if wrong.is_empty() else "%s, menos %s" % [what, wrong], wrong.is_empty())


## A região do golpe é a mesma de onde a espada o acerta, ponto a ponto, em volta dele.
func _check_sword_region() -> void:
	var base := _boss.get_node("Base") as CollisionShape2D
	var pace := _boss.walk_speed
	_boss.walk_speed = 0.0
	var wrong := PackedVector2Array()
	var points := 0
	for x: int in range(-100, 101, 20):
		for y: int in range(-90, 91, 18):
			var offset := Vector2(x, y)
			await _place(_boss.global_position + offset, Vector2.ZERO, 1)
			var life := _boss.health
			_boss.set("_shell", false)
			_boss.set("_frost", false)
			_boss.set("_shell_break_tick", Clock.tick)
			_boss.call("_enter", Boss.State.APPROACH)
			(_boss.get("_cling") as Cling).reset()
			_player.facing = GameMath.snap_4(_boss.global_position - _player.global_position)
			_player.sword.charged_attack(_player.facing)
			await _frames(_player.sword.charged_ticks + 1)
			points += 1
			if (_boss.health < life) != Cling.reaches(_player, base):
				wrong.append(offset)
			_boss.health = _boss.max_health
	_boss.walk_speed = pace
	var what := "%s: o golpe pega onde a espada alcança, %d pontos" % [_name, points]
	_expect(what if wrong.is_empty() else "%s, menos %s" % [what, wrong], wrong.is_empty())


## Fica colado nele neste ponto até o aviso, e então insiste (flees zero) ou reage e anda para lá.
## Diz se levou o golpe.
func _cling_at(offset: Vector2, flees: Vector2) -> bool:
	var middle := _boss.arena.get_center()
	await _face_off(middle, middle + offset, true)
	for _i: int in CYCLE:
		if _boss.get("_state") == Boss.State.SNAP_WINDUP:
			break
		_player.global_position = _boss.global_position + offset
		await get_tree().physics_frame
	if flees != Vector2.ZERO:
		await _frames(REACTION)
		_head_to(_player.global_position + flees * 200.0)
	while _boss.get("_state") == Boss.State.SNAP_WINDUP:
		await _frames(1)
	await _frames(2)
	_release_all()
	return _player.health < _player.max_health


## Quanto anda, a partir dos pés do chefe, quem encosta nele por um lado.
func _boss_edge(way: Vector2) -> float:
	var base := (_boss.get_node("Base") as CollisionShape2D).shape as RectangleShape2D
	var gap := base.size / 2.0 + Vector2(14.0, 14.0)
	return minf(gap.x / maxf(absf(way.x), 0.01), gap.y / maxf(absf(way.y), 0.01))


## Morto de casca aberta, ele leva os cacos no último estouro.
func _check_defeat(keys: Array) -> void:
	await _break_open(keys)
	_boss.health = 1
	_boss.take_hit(1, Vector2.UP, Hit.Kind.SWORD)
	await _frames(BossFall.LAST_BLAST)
	var waiting := _shards() == keys.size()
	await _frames(BossFall.LAST_BLAST + 2)
	_expect("%s: na derrota, os cacos viram pó" % _name, waiting and _shards() == 0)


func _break_open(keys: Array) -> void:
	for key: Hit.Kind in keys:
		_boss.take_hit(1, Vector2.UP, key)
	await _frames(REST)


## Quantas cascas estão em cacos no chão.
func _shards() -> int:
	return get_tree().get_node_count_in_group(ShellShards.GROUP)


## A direção trava no aviso: parado, ele leva, e com um passo para o lado, não.
func _check_charge() -> void:
	var middle := _boss.arena.get_center()
	for step: Vector2 in [Vector2.ZERO, Vector2(0.0, 48.0)]:
		var hero := middle + BESIDE
		await _face_off(middle, hero, false)
		var warned := await _wait_state(Boss.State.CHARGE_WINDUP, hero)
		await _wait_state(Boss.State.CHARGE_RECOVER, hero + step)
		var hurt := _player.health < _player.max_health
		if step == Vector2.ZERO:
			_expect("%s: investe em quem está perto e parado" % _name, warned and hurt)
		else:
			_expect("%s: um passo para o lado evita a investida" % _name, warned and not hurt)


## Quem anda para o Giorgino na divisa entre duas direções não fica trocando de lado.
func _check_turning() -> void:
	var from := _boss.arena.position + Vector2(60.0, 60.0)
	var hero := from + Vector2.from_angle(PI / 8.0) * 260.0
	await _face_off(from, hero, true)
	var clips: Array[StringName] = []
	while _boss.get("_state") == Boss.State.APPROACH:
		_player.global_position = hero
		await get_tree().physics_frame
		var clip: StringName = _boss.art.get("_clip")
		if clips.is_empty() or clips[-1] != clip:
			clips.append(clip)
	_expect("%s: andando, o desenho não pisca de lado" % _name, clips.size() <= 3)


## A onda comum se pula com a mola. A alta, só com a mola forte. O pulo que vale vale
## inteiro, da saída do chão ao pouso.
func _check_waves(tall: bool) -> void:
	await _check_jump("no alto, a mola", RISE, not tall)
	if tall:
		_player.give_item(Item.Id.STRONG_SPRING)
		await _check_jump("no alto, a mola forte", STRONG_RISE, true)
	await _check_jump("na saída do chão, a mola", JUST_UP, true)
	await _check_jump("no pouso, a mola", JUST_DOWN, true)
	await _check_jump("sem pular a tempo, a mola", 0, false)


## Pula tantos ticks antes de a frente da onda passar.
func _check_jump(spring: String, rise: int, passes: bool) -> void:
	var middle := _boss.arena.get_center()
	var hero := middle + APART
	await _face_off(middle, hero, true)
	await _wait_state(Boss.State.SLAM_RECOVER, hero)
	var pace := WAVE_SPEED * Creature.SPEED_SCALE / Engine.physics_ticks_per_second
	await _frames(roundi(hero.distance_to(_boss.global_position) / pace) - rise)
	await _tap([JUMP])
	await _frames(60)
	var hurt := _player.health < _player.max_health
	_expect("%s: %s %s a onda" % [_name, spring, "pula" if passes else "não pula"], hurt != passes)


## Do outro canto da sala, a onda chega, e no lugar da investida vem outra pancada. Perto,
## os dois ataques se alternam.
func _check_corners() -> void:
	var arena := _boss.arena.grow_individual(-40.0, -40.0, -40.0, -16.0)
	var hero := arena.end
	await _face_off(arena.position, hero, true)
	await _wait_state(Boss.State.SLAM_RECOVER, hero)
	var warning := await _next_warning(hero)
	_expect("%s: de longe, repete a pancada" % _name, warning == Boss.State.SLAM_WINDUP)
	for _i: int in LONG_WAVE:
		if _player.health < _player.max_health:
			break
		_player.global_position = hero
		await get_tree().physics_frame
	_expect("%s: a onda chega ao canto mais longe" % _name, _player.health < _player.max_health)
	hero = _boss.arena.get_center() + BESIDE
	await _face_off(_boss.arena.get_center(), hero, true)
	await _wait_state(Boss.State.SLAM_RECOVER, hero)
	warning = await _next_warning(hero)
	_expect("%s: de perto, depois da pancada investe" % _name, warning == Boss.State.CHARGE_WINDUP)


func _check_door() -> void:
	var sill := Vector2(_boss.arena.get_center().x, _boss.arena.end.y)
	# Atrás do Giorgino, ele desce até a boca da porta, e a pancada é o que alcança o vão.
	var hero := sill + Vector2(0.0, 16.0)
	await _face_off(sill + Vector2(0.0, -20.0), hero, false)
	var warning := await _next_warning(hero)
	_expect("%s: no vão da porta, dá a pancada" % _name, warning == Boss.State.SLAM_WINDUP)
	# Com o Giorgino ao lado, ele sai de lá.
	hero = sill + Vector2(160.0, -10.0)
	var from := _boss.global_position
	_boss.call("_enter", Boss.State.APPROACH)
	await _wait_state(Boss.State.CHARGE_WINDUP, hero)
	var walked := _boss.global_position.x - from.x
	_expect("%s: a boca da porta não o prende" % _name, walked > 40.0)
	# A investida que acerta junto da porta não o joga na outra sala.
	hero = sill + Vector2(0.0, -10.0)
	await _face_off(hero + Vector2(0.0, -100.0), hero, false)
	await _wait_state(Boss.State.CHARGE, hero)
	_boss.health = 1
	await _frames(60)
	_expect("%s: a investida acerta junto da porta" % _name, _player.health < _player.max_health)
	_expect("%s: e o Giorgino não sai da sala" % _name, _room.has_point(_here()))
	_expect("%s: nem o chefe se cura" % _name, _boss.health == 1)
