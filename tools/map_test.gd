extends PlayTest
## Teste do que os dois mapas dizem das salas (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/map_test.tscn
##
## Nas oito dungeons, passa por todas as salas e vence quem há em cada uma. A patinha não pode
## aparecer com inimigo, leva por vir ou chefe vivo, tem de aparecer logo depois, também na sala
## que nunca teve ninguém, e não some mais. No mapa da pausa, nada tapa nada.
## Na torre, confere o nome dos andares e o alinhamento entre eles, pelos buracos e pelas escadas.

const TOWER := 6
## Quadros para uma leva nascer, e quantas passadas de golpes vencem a sala mais cheia.
const BREATH := 30
const PASSES := 8


func _run() -> void:
	for number: int in range(1, ChapterData.count() + 1):
		await _check_paws(number)
	await _check_floors()
	await _finish_checks("MAPA")


func _check_paws(number: int) -> void:
	await _open_dungeon(number)
	_expect("%d: nenhuma patinha onde ele não esteve" % number, _chapter.safe_rooms().size() <= 1)
	var late: Array[Rect2i] = []
	var early: Array[Rect2i] = []
	# A relíquia do chefe acaba com a dungeon: a sala dele fica para o fim.
	var rooms := _chapter.rooms.all_of(_chapter.map)
	rooms.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return _boss_in(b) and not _boss_in(a))
	for room: Rect2i in rooms:
		if _boss_in(room):
			await _place(_floor_of(rooms[0]), Vector2.ZERO, BREATH)
			_expect("%d: nenhuma some" % number, _chapter.safe_rooms().size() == rooms.size() - 1)
		await _place(_floor_of(room), Vector2.ZERO, BREATH)
		for _pass: int in PASSES:
			if not _has_foes(room):
				break
			if _chapter.is_safe(room):
				early.append(room)
			await _strike_all(room)
		if not _chapter.is_safe(room):
			late.append(room)
	_expect("%d: sem patinha enquanto há quem vencer, %s" % [number, early], early.is_empty())
	_expect("%d: patinha em toda sala vencida, %s" % [number, late], late.is_empty())
	_check_drawn(number, rooms.size())


func _boss_in(room: Rect2i) -> bool:
	return _chapter.rooms.boss_alive(room) != null


func _open_dungeon(number: int) -> void:
	if _chapter:
		_chapter.free()
	get_tree().paused = false
	RunSettings.chapter = number
	await _open_chapter(ChapterData.load_number(number))
	_player.invulnerable = true


func _has_foes(room: Rect2i) -> bool:
	return _chapter.mechanisms.has_foes(room) or _boss_in(room)


## Golpes de todo tipo em todos da sala. O chefe cai de uma vez.
func _strike_all(room: Rect2i) -> void:
	for actor: Node in _chapter.rooms.actors.get(room, []).duplicate():
		if actor is Boss and not (actor as Boss).is_dead():
			actor.call(&"_die")
		elif actor is Enemy:
			for kind: Hit.Kind in BEATING:
				if not (actor as Enemy).is_dead():
					(actor as Enemy).take_hit(99, Vector2.DOWN, kind)
	await _frames(BREATH)


## O mapa da pausa com tudo visitado: uma patinha por sala, e nenhum sinal ou etiqueta por cima
## de outro.
func _check_drawn(number: int, count: int) -> void:
	var painter := MapPainter.new(_chapter, MapScreen.scale_for(_chapter.map))
	var paws := painter.marks.filter(func(mark: Array) -> bool: return mark[0] == &"paw")
	_expect("%d: uma patinha por sala no mapa, %d" % [number, paws.size()], paws.size() == count)
	var half := Vector2.ONE * MapPainter.MARK_ROOM / ArtTexture.DENSITY / 2.0
	var covered: Array[Vector2] = []
	for paw: Array in paws:
		var place := Rect2(paw[1] - half, half * 2.0)
		for mark: Array in painter.marks:
			if mark != paw and place.has_point(mark[1]):
				covered.append(mark[1])
		for label: Array in painter.labels:
			if place.intersects(label[1]):
				covered.append(paw[1])
	for label: Array in painter.labels:
		for mark: Array in painter.marks:
			if (label[1] as Rect2).has_point(mark[1]):
				covered.append(mark[1])
	_expect("%d: nada tapa nada, %s" % [number, covered], covered.is_empty())


func _check_floors() -> void:
	await _open_dungeon(TOWER)
	var floors := _chapter.floors
	_expect(
		"torre: na entrada, %s" % _chapter.mode_text(), _chapter.mode_text() == "VI Torre  Térreo"
	)
	var nameless := _chapter.rooms.all_of(_chapter.map).filter(
		func(room: Rect2i) -> bool: return floors.name_of(room).is_empty()
	)
	_expect("torre: toda sala tem andar, %s" % [nameless], nameless.is_empty())
	var landings := _chapter.rooms.drop_landings(_chapter.map, _chapter.data.drops)
	var astray := landings.keys().filter(
		func(hole: Vector2i) -> bool: return not _is_under(hole, landings[hole])
	)
	_expect("torre: quem cai pousa no lugar de baixo, %s" % [astray], astray.is_empty())
	for stairs: String in MapLegend.STAIRWELLS:
		var ends := _chapter.map.slot_groups(stairs)
		if ends.size() == 2:
			var aligned := _is_under(ends[0].position, ends[1].position)
			_expect("torre: a escada %s sai no lugar de cima, %s" % [stairs, ends], aligned)
	await _open_dungeon(1)
	_expect("castelo: sem andares, só o nome", _chapter.mode_text() == ChapterData.name_of(1))


## Se as duas casas ficam no mesmo lugar, em andares diferentes.
func _is_under(one: Vector2i, other: Vector2i) -> bool:
	return (
		Vector2(other) + Vector2.ONE / 2.0
		in _chapter.floors.above_and_below(Vector2(one) + Vector2.ONE / 2.0)
	)
