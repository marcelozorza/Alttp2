extends PlayTest
## Teste do gorila das Ruínas (enemies/gorilla.gd) e dos pilares da sala dele (obstacles/perch.gd),
## rodado pelo Godot sem tela junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/gorilla_test.tscn
##
## Pelos botões, confere que só a mola forte sobe no pilar, que dela se sobe e se desce pelos
## quatro lados, que a sala só se tranca para quem tem a mola forte, que o gorila só apanha
## cochilando e de quem subiu, que acorda com o dano do cochilo e dá o tapa em quem ficou, que quem
## reage ao aviso escapa, que sem ninguém ele acorda sozinho e troca de pilar, que quem sobe com
## ele acordado é jogado de volta ao chão da sala, sem perder vida, por mais que insista, e que os
## lances ferem quem fica parado e não quem anda. Cada conferência imprime uma linha, e a última
## diz quantas falharam. Não muda nada no projeto.

const CHAPTER := 3
const JUMP := &"item_x"
const SHUTTER := ChapterMap.Block.SHUTTER
const SPRING: Array[int] = [Item.Id.SPRING]
const STRONG: Array[int] = [Item.Id.SPRING, Item.Id.STRONG_SPRING]
const MOVE_OF := {
	Vector2.UP: &"move_up",
	Vector2.DOWN: &"move_down",
	Vector2.LEFT: &"move_left",
	Vector2.RIGHT: &"move_right",
}
const SIDE_NAMES := {
	Vector2.UP: "do sul",
	Vector2.DOWN: "do norte",
	Vector2.LEFT: "do leste",
	Vector2.RIGHT: "do oeste"
}
## Ticks que qualquer fase leva para chegar, com folga, e os de um pulo com a subida.
const LIMIT := 1500
const LEAP := 70
## Ticks entre o aviso e o primeiro passo de quem reage a ele.
const REACTION := 15
## Ticks que quem sobe com o gorila acordado fica em cima do pilar, no máximo.
const STAY := 30
## Quantas vezes ele insiste em subir por cada lado.
const TRIES := 4
## Metade dos pés dele, com folga, em pixels.
const FEET := 14.0

var _gorilla: Gorilla
var _lair := Rect2i()


func _run() -> void:
	RunSettings.chapter = CHAPTER
	await _open_chapter(ChapterData.load_number(CHAPTER))
	_gorilla = _dungeon_boss() as Gorilla
	_lair = _chapter.rooms.home_of(_gorilla)
	Loadout.assign(JUMP, Item.Id.SPRING)
	_expect("quatro pilares na sala", Perch.all(self).size() == 4)
	await _check_climbs()
	await _check_lock()
	await _check_doze()
	await _check_slap(false)
	await _check_slap(true)
	await _check_shove()
	await _check_shove_everywhere()
	await _check_throws()
	await _check_end()
	await _finish_checks("GORILA")


func _equip(tools: Array[int]) -> void:
	_player.restore(Item.bits(tools), _player.max_health_cap)


## Ao pé do pilar, do lado de onde se vem andando para push, ou em cima dele, junto dessa beira.
func _beside(perch: Perch, push: Vector2, inside: bool) -> Vector2:
	var area := Rect2(perch.global_position, perch.size)
	if inside:
		area = perch.floor_area()
	var away := push if inside else -push
	var out := -24.0 if inside else 24.0
	return area.get_center() + away * (area.size / 2.0 + Vector2(out, out))


func _on_perch() -> Perch:
	return Perch.under(_player)


## Com o gorila ainda dormindo no meio da sala.
func _check_climbs() -> void:
	var wake_time := _gorilla.wake_time
	_gorilla.wake_time = LIMIT
	var perches := Perch.all(self)
	for perch: Perch in perches:
		var label := "pilar %d" % perches.find(perch)
		for push: Vector2 in MOVE_OF:
			var foot := _beside(perch, push, false)
			if not _chapter.map.is_firm(ChapterMap.cell_of(foot)):
				continue
			await _climb(foot, push, SPRING)
			_expect("%s: a mola comum não sobe %s" % [label, SIDE_NAMES[push]], not _on_perch())
			await _climb(foot, push, STRONG)
			var up := _on_perch() == perch and not _player.is_airborne()
			_expect("%s: a mola forte sobe %s" % [label, SIDE_NAMES[push]], up)
			await _place(_beside(perch, push, true), push)
			var landing := _beside(perch, -push, false)
			await _hold(MOVE_OF[push], 40)
			await _frames(30)
			var firm := _chapter.map.is_firm(ChapterMap.cell_of(landing))
			_expect(
				"%s: e se desce para o outro lado %s" % [label, SIDE_NAMES[push]],
				(_on_perch() == null and _chapter.map.is_firm(_here())) == firm
			)
	_gorilla.wake_time = wake_time


func _climb(foot: Vector2, push: Vector2, tools: Array[int]) -> void:
	_equip(tools)
	await _place(foot, push)
	Input.action_press(MOVE_OF[push])
	await _hold(JUMP, 2)
	for _i: int in LEAP:
		if _on_perch():
			break
		await _frames(1)
	_release_all()
	await _frames(LEAP)


## Quem não tem a mola forte, como numa semente, entra e sai: não há como vencer.
func _check_lock() -> void:
	var door := Vector2(_lair.position) + Vector2(0.0, 9.0)
	for tools: Array[int] in [SPRING, STRONG]:
		_equip(tools)
		await _place((door + Vector2(-3.0, 0.0)) * TILE, Vector2.RIGHT)
		await _run_through([door + Vector2(4.0, 0.0)])
		await _frames(4)
		var locked := _doors_are(_lair, SHUTTER, false)
		if tools == STRONG:
			_expect("com a mola forte, a sala se tranca", locked)
		else:
			_expect("sem a mola forte, a sala fica aberta", not locked)


## Espera a fase chegar, com o Giorgino sem apanhar.
func _until(phase: Gorilla.Phase) -> bool:
	_player.invulnerable = true
	for _i: int in LIMIT:
		if _phase() == phase:
			_player.invulnerable = false
			return true
		await _frames(1)
	return false


func _phase() -> Gorilla.Phase:
	return _gorilla.get("_phase")


func _perch() -> Perch:
	return _gorilla.get("_perch")


func _middle() -> Vector2:
	return _center(_lair.get_center())


func _strike() -> void:
	_gorilla.take_hit(1, Vector2.UP, Hit.Kind.SWORD)


## Ninguém sobe: ele não apanha de longe, acorda sozinho e troca de pilar.
func _check_doze() -> void:
	await _place(_middle())
	_strike()
	_expect("no chão, nada o fere", _gorilla.health == _gorilla.max_health)
	var before: Perch = null
	for lap: int in 5:
		_expect("ciclo %d: ele joga" % lap, await _until(Gorilla.Phase.THROW))
		_expect("ciclo %d: de cima de um pilar" % lap, Perch.under(_gorilla) == _perch())
		_expect("ciclo %d: que não é o de antes" % lap, _perch() != before)
		before = _perch()
		_strike()
		_expect("ciclo %d: jogando, ele não apanha" % lap, _full())
		_expect("ciclo %d: cochila" % lap, await _until(Gorilla.Phase.DOZE))
		_strike()
		_expect("ciclo %d: quem está no chão não o fere" % lap, _full())
		_expect("ciclo %d: acorda sozinho" % lap, await _until(Gorilla.Phase.RISE))
		_expect("ciclo %d: e pula sem dar o tapa" % lap, await _wakes_to(Gorilla.Phase.CROUCH))


func _full() -> bool:
	return _gorilla.health == _gorilla.max_health


## A fase que vem depois de ele se levantar.
func _wakes_to(phase: Gorilla.Phase) -> bool:
	while _phase() == Gorilla.Phase.RISE:
		await _frames(1)
	return _phase() == phase


## Sobe pelo botão, bate até ele acordar e fica, ou reage ao aviso e desce.
func _check_slap(escapes: bool) -> void:
	var what := "quem reage" if escapes else "quem fica"
	await _until(Gorilla.Phase.DOZE)
	var perch := _perch()
	var push := Vector2.UP
	await _climb(_beside(perch, push, false), push, STRONG)
	_expect("%s: sobe até ele" % what, _on_perch() == perch)
	await _approach()
	var before := _gorilla.health
	for _i: int in 30:
		if _phase() != Gorilla.Phase.DOZE:
			break
		_player.facing = GameMath.snap_4(_gorilla.global_position - _player.global_position)
		await _hold(&"attack", 2)
		await _frames(18)
	var damage := before - _gorilla.health
	_expect("%s: a espada tira %d e o acorda" % [what, damage], damage == _gorilla.doze_damage_cap)
	_expect("%s: ele arma o tapa" % what, await _wakes_to(Gorilla.Phase.WARN))
	_strike()
	_expect("%s: acordado, não apanha mais" % what, before - _gorilla.health == damage)
	var hearts := _player.health
	if escapes:
		await _frames(REACTION)
		Input.action_press(&"move_down")
	while _phase() == Gorilla.Phase.WARN:
		await _frames(1)
	await _frames(4)
	_release_all()
	_expect(
		"%s: %s" % [what, "escapa" if escapes else "apanha"], (_player.health == hearts) == escapes
	)
	while _phase() == Gorilla.Phase.SNAP:
		await _frames(1)
	_expect("%s: ele vai para outro pilar" % what, _perch() != perch)
	_expect("%s: e o Giorgino está no chão da sala" % what, _is_on_floor())


## Anda até onde a espada alcança.
func _approach() -> void:
	for _i: int in 60:
		var offset := _gorilla.global_position - _player.global_position
		if absf(offset.x) < 24.0 and absf(offset.y) < 40.0:
			break
		_head_to(_gorilla.global_position + Vector2(0.0, 34.0))
		await _frames(1)
	_release_all()


## Com ele acordado, quem insiste em subir, por qualquer lado, volta ao chão da sala a cada vez.
func _check_shove() -> void:
	for push: Vector2 in MOVE_OF:
		await _wait_on_perch(push)
		var perch := _perch()
		var label := "subindo %s" % SIDE_NAMES[push]
		_equip(STRONG)
		_player.invulnerable = true
		await _place(_beside(perch, push, false), push)
		var visits := 0
		var stay := 0
		var longest := 0
		var hearts := _gorilla.health
		for _i: int in TRIES * LEAP * 2:
			if visits == TRIES or _gorilla.is_down():
				break
			_head_back(perch, push)
			var up := _on_perch() == perch
			visits += int(up and stay == 0)
			stay = stay + 1 if up else 0
			longest = maxi(longest, stay)
			if up:
				_strike()
			await _frames(1)
		_release_all()
		await _frames(LEAP)
		_expect("%s, ele o joga para fora %d vezes" % [label, visits], visits >= 2)
		_expect("%s, ninguém fica lá: %d ticks" % [label, longest], longest <= STAY)
		_expect("%s, nada fere o gorila acordado" % label, _gorilla.health == hearts)
		_expect("%s, ele acaba no chão da sala" % label, _is_on_floor())
		_player.invulnerable = false


## Espera por ele de pé num pilar que se sobe andando para push.
func _wait_on_perch(push: Vector2) -> void:
	for _i: int in 2 * Perch.all(self).size():
		await _until(Gorilla.Phase.SIT)
		await _until(Gorilla.Phase.WAIT)
		if _chapter.map.is_firm(ChapterMap.cell_of(_beside(_perch(), push, false))):
			return


## Volta ao pé do pilar, pula de novo e, lá em cima, corre para o gorila.
func _head_back(perch: Perch, push: Vector2) -> void:
	if Input.is_action_pressed(JUMP):
		Input.action_release(JUMP)
	elif not _player.is_airborne():
		Input.action_press(JUMP)
	var foot := _beside(perch, push, false) + push * TILE
	_head_to(_gorilla.global_position if _on_perch() else foot)


func _is_on_floor() -> bool:
	var inside := Rect2(_lair.grow(-1)).has_point(_player.global_position / TILE)
	return inside and _on_perch() == null and _chapter.map.is_firm(_here())


## De qualquer ponto de cima de cada pilar, inclusive de trás dele, o empurrão acaba no chão da
## sala e não tira vida.
func _check_shove_everywhere() -> void:
	var seen: Array[Perch] = []
	for _i: int in 2 * Perch.all(self).size():
		await _until(Gorilla.Phase.SIT)
		await _until(Gorilla.Phase.WAIT)
		var perch := _perch()
		if perch in seen:
			continue
		seen.append(perch)
		var area := perch.floor_area().grow(-FEET)
		var failed := 0
		var hearts := _player.health
		for share: Vector2 in [
			Vector2(0.0, 0.0),
			Vector2(0.5, 0.0),
			Vector2(1.0, 0.0),
			Vector2(0.0, 0.5),
			Vector2(1.0, 0.5),
			Vector2(0.0, 1.0),
			Vector2(0.5, 1.0),
			Vector2(1.0, 1.0)
		]:
			for thrown: Grenade in _in_chapter(Grenade):
				thrown.queue_free()
			_gorilla.set("_volley", "RRRR")
			await _place(area.position + area.size * share, Vector2.UP, 1)
			await _frames(LEAP)
			failed += int(not _is_on_floor())
		var label := "pilar %d" % Perch.all(self).find(perch)
		_expect("%s: de todo canto ele cai no chão da sala" % label, failed == 0)
		_expect("%s: e o empurrão não fere" % label, _player.health == hearts)
	_expect("ele passou pelos quatro pilares", seen.size() == Perch.all(self).size())


## Quem fica parado apanha de cada lance, e quem sai da área marcada no chão, de nenhum.
func _check_throws() -> void:
	for dodges: bool in [false, true]:
		await _until(Gorilla.Phase.SIT)
		await _until(Gorilla.Phase.WAIT)
		await _place(_middle(), Vector2.ZERO, 1)
		var hits := 0
		while _phase() != Gorilla.Phase.SIT:
			if _player.health < _player.max_health:
				hits += 1
				_player.health = _player.max_health
			if dodges:
				_dodge()
			await _frames(1)
		_release_all()
		print("  gorila: %d golpes numa subida, %s" % [hits, "saindo" if dodges else "parado"])
		_expect(
			"saindo, não o acertam" if dodges else "parado, os lances acertam",
			dodges == (hits == 0)
		)


## Anda para fora das áreas que vê marcadas desde REACTION ticks antes, pelo lado mais perto.
func _dodge() -> void:
	var marked: Array[Rect2] = []
	for thrown: Grenade in _in_chapter(Grenade):
		if thrown.get("_burst_tick") < 0 and Clock.tick - thrown.get("_launch_tick") >= REACTION:
			for place: Rect2 in thrown.get("_aimed"):
				marked.append(Rect2(place.position + thrown.global_position, place.size).grow(FEET))
	var here := _player.global_position
	var best := here
	var reach := INF
	for side: Vector2 in MOVE_OF:
		for step: int in range(0, 160, 8):
			var spot := here + side * step
			if not marked.any(func(place: Rect2) -> bool: return place.has_point(spot)):
				if step < reach and _is_open(spot):
					reach = step
					best = spot
				break
	if best == here and here.distance_to(_middle()) > 40.0:
		best = here.move_toward(_middle(), 16.0)
		if marked.any(func(place: Rect2) -> bool: return place.has_point(best)):
			best = here
	_head_to(best)


func _is_open(spot: Vector2) -> bool:
	return Rect2(_middle(), Vector2.ZERO).grow_individual(144.0, 280.0, 144.0, 280.0).has_point(
		spot
	)


func _check_end() -> void:
	await _until(Gorilla.Phase.DOZE)
	await _place(_perch().floor_area().get_center() + Vector2(0.0, 50.0), Vector2.UP, 1)
	_gorilla.health = 1
	_strike()
	_expect("o último golpe o derruba", _gorilla.is_dead())
	await _frames(BossFall.LAST_BLAST + 90)
	_expect("e a porta se abre", _doors_are(_lair, SHUTTER))
	var relic := _find(Relic) as Relic
	_expect("a relíquia sai no chão da sala", relic != null and Perch.under(relic) == null)
