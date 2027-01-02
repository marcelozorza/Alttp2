extends PlayTest
## Teste do gelo do chão que quebra (mechanics/ice_cracks.gd). Rodado pelo Godot sem tela, junto
## com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/ice_test.tscn
##
## Em cada dungeon com um lago de gelo liso, joga pelos botões: andar e pousar do voo não racham, o
## primeiro pulo racha, o segundo na mesma casa quebra, e o Giorgino cai, perde um coração, volta
## ao lado e fica um segundo congelado, sem apanhar. Confere que o gelo se refaz quando ele sai da
## sala e volta, que ninguém fica preso e que os inimigos dão a volta no buraco. Onde embaixo do
## gelo há piso, ele só trinca, e nenhum pulo o fura. Cada conferência imprime uma linha, e a última
## diz quantas falharam. Não muda nada no projeto.

const JUMP := &"item_x"
const FLY := &"item_a"
## Ticks que um pulo leva, com folga.
const AIR := 60
## As vidas do teste: sobra para cair muitas vezes.
const LIFE := 24

var _cracks: IceCracks
var _holes: HoleField
var _name := ""


func _run() -> void:
	var lakes := PackedInt32Array()
	for number: int in ChapterData.count() + 1:
		var data := ChapterData.load_number(number)
		var map := ChapterMap.new(data.rows, data.blocks)
		if map.iced_cells().is_empty():
			continue
		RunSettings.chapter = number
		await _open_chapter(data)
		if _middle_of_lake() != ChapterMap.NO_CELL:
			lakes.append(number)
			await _check_dungeon()
		_chapter.queue_free()
		await _frames(4)
	_expect("há lago de gelo nas dungeons %s" % lakes, lakes == PackedInt32Array([2, 5, 8]))
	await _finish_checks("GELO")


func _check_dungeon() -> void:
	_remove_enemies()
	_name = ChapterData.name_of(_chapter.data.number)
	var theme := (_chapter.get_node("MapView") as MapView).theme
	if not theme.ice_breaks:
		await _check_solid(_middle_of_lake())
		return
	_cracks = _in_chapter(IceCracks)[0]
	_holes = _chapter.holes()
	_player.restore(Item.bits([Item.Id.SPRING, Item.Id.EARS]), LIFE)
	Loadout.assign(JUMP, Item.Id.SPRING)
	Loadout.assign(FLY, Item.Id.EARS)
	var cell := _middle_of_lake()
	await _check_steps(cell)
	if not theme.ice_opens:
		await _check_layer(cell)
		return
	await _check_break(cell)
	await _check_open_hole(cell)
	await _check_mend(cell)
	await _check_shores()


## No moinho o gelo fica sobre as tábuas, e três pulos na mesma casa não fazem nada.
func _check_solid(cell: Vector2i) -> void:
	_player.restore(Item.bits([Item.Id.SPRING]), LIFE)
	Loadout.assign(JUMP, Item.Id.SPRING)
	for lap: int in 3:
		await _go(cell)
		await _jump()
		await _frames(4)
	_expect("%s: o gelo sobre a madeira não racha" % _name, _in_chapter(IceCracks).is_empty())
	_expect(
		"%s: três pulos na mesma casa, e ele segue no chão" % _name,
		not _falling() and _chapter.map.iced_cells().has(_here())
	)


## No castelo final o gelo é uma camada em cima do piso: racha no primeiro pulo e segue rachado, sem
## furar, por mais que ele pule. Ninguém cai, perde vida ou congela, e na volta à sala está inteiro.
func _check_layer(cell: Vector2i) -> void:
	var life := _player.health
	var fell := false
	for lap: int in 5:
		await _go(cell)
		await _jump()
		for tick: int in 10:
			fell = fell or _falling() or _player.state == Player.State.FROZEN
			await _frames(1)
		if lap == 0:
			_expect("%s: o primeiro pulo racha" % _name, _state_of(cell) == "rachado")
	var firm := _state_of(cell) == "rachado" and _chapter.map.is_firm(cell)
	_expect("%s: cinco pulos na mesma casa, e ela só está rachada" % _name, firm)
	_expect("%s: ele não cai, não congela e não perde vida" % _name, not fell)
	_expect("%s: com a vida inteira" % _name, _player.health == life)
	var pierced := _chapter.map.iced_cells().filter(
		func(one: Vector2i) -> bool: return _holes.cells.has(one)
	)
	_expect("%s: nenhuma casa de gelo furou %s" % [_name, pierced], pierced.is_empty())
	var room := _chapter.rooms.current
	await _go(_chapter.map.find("@"))
	var left := _chapter.rooms.current != room
	await _go(cell)
	_expect("%s: na volta, o gelo está inteiro" % _name, left and _state_of(cell) == "inteiro")


## Uma casa com gelo em volta, até duas casas para cada lado, fora do vento.
func _middle_of_lake() -> Vector2i:
	var iced := _chapter.map.iced_cells()
	for cell: Vector2i in iced:
		var around := ChapterMap.cells_in(Rect2i(cell - Vector2i(2, 1), Vector2i(5, 3)))
		if around.all(iced.has) and not _is_windy(cell):
			return cell
	return ChapterMap.NO_CELL


func _is_windy(cell: Vector2i) -> bool:
	return get_tree().get_nodes_in_group(Fan.GROUP).any(
		func(fan: Fan) -> bool: return fan.reaches(_center(cell))
	)


func _state_of(cell: Vector2i) -> String:
	if (_cracks.get("_broken") as Dictionary).has(cell):
		return "quebrado"
	return "rachado" if (_cracks.get("_cracked") as Dictionary).has(cell) else "inteiro"


func _jump() -> void:
	await _tap([JUMP])
	while _player.is_airborne():
		await _frames(1)


## Andar, escorregar e pousar do voo não racham nada.
func _check_steps(cell: Vector2i) -> void:
	await _go(cell)
	for lap: int in 3:
		await _hold(&"move_right", 12)
		await _hold(&"move_left", 12)
	await _frames(60)
	await _go(cell)
	await _tap([FLY])
	await _frames(30)
	await _tap([FLY])
	await _frames(30)
	var iced := _chapter.map.iced_cells()
	var whole := iced.all(func(one: Vector2i) -> bool: return _state_of(one) == "inteiro")
	_expect("%s: andar, escorregar e pousar do voo não racham o gelo" % _name, whole)


## Dois pulos na mesma casa.
func _check_break(cell: Vector2i) -> void:
	await _go(cell)
	await _jump()
	_expect("%s: o primeiro pulo racha" % _name, _state_of(cell) == "rachado" and not _falling())
	await _go(cell + Vector2i.RIGHT)
	await _jump()
	var both := _state_of(cell) == "rachado" and _state_of(_here()) == "rachado"
	_expect("%s: pular na casa do lado racha a do lado" % _name, both)
	await _go(cell)
	var life := _player.health
	await _jump()
	await _frames(2)
	_expect(
		"%s: o segundo pulo quebra, e ele cai" % _name, _state_of(cell) == "quebrado" and _falling()
	)
	while _falling():
		await _frames(1)
	var at := _here()
	_expect("%s: perde um coração" % _name, life - _player.health == _player.hole_damage)
	_expect("%s: volta ao lado, no firme" % _name, _is_beside(at, cell))
	var start := _player.global_position
	var ticks := 0
	life = _player.health
	Input.action_press(&"move_right")
	Input.action_press(&"attack")
	while _player.state == Player.State.FROZEN:
		_player.take_hit(2, Vector2.LEFT)
		_player.add_impact_velocity(Vector2(400.0, 0.0))
		await _frames(1)
		ticks += 1
	var still := _player.global_position.distance_to(start) < 4.0 and _player.health == life
	_expect("%s: congelado, não anda nem apanha" % _name, still)
	_expect("%s: por um segundo, e foram %d ticks" % [_name, ticks], absi(ticks - 60) <= 1)
	_player.take_hit(2, Vector2.LEFT)
	_expect("%s: solto, tem um instante sem apanhar" % _name, _player.health == life)
	await _frames(30)
	_release_all()
	_expect("%s: e volta a andar" % _name, _player.global_position.distance_to(start) > 16.0)


func _is_beside(at: Vector2i, hole: Vector2i) -> bool:
	return absi(at.x - hole.x) + absi(at.y - hole.y) == 1 and _chapter.map.is_firm(at)


## O buraco que ficou aberto: quem pisa nele cai de novo, um pulo passa por cima, inclusive de
## dois seguidos, e o caminho dos inimigos dá a volta.
func _check_open_hole(cell: Vector2i) -> void:
	_mend_all()
	_holes.flood(cell)
	await _go(cell + Vector2i.LEFT)
	Input.action_press(&"move_right")
	var ticks := 0
	while not _falling() and ticks < 120:
		await _frames(1)
		ticks += 1
	_release_all()
	_expect("%s: quem anda para dentro do buraco cai" % _name, _falling())
	while _falling() or _player.state == Player.State.FROZEN:
		await _frames(1)
	var way := _chapter.paths.to_point(
		_center(cell + Vector2i.LEFT), _center(cell + Vector2i.RIGHT), RoomPaths.Gait.WALK
	)
	var avoids := not way.is_empty() and not Array(way).has(_center(cell))
	_expect("%s: os inimigos dão a volta no buraco" % _name, avoids)
	_holes.flood(cell + Vector2i.LEFT)
	await _go(cell + Vector2i.RIGHT)
	_player.on_ice = false
	Input.action_press(&"move_left")
	await _tap([JUMP])
	while _player.is_airborne():
		await _frames(1)
	_release_all()
	await _frames(2)
	_expect("%s: um pulo cruza dois buracos seguidos" % _name, not _falling())
	_holes.dry(cell)
	_holes.dry(cell + Vector2i.LEFT)


func _mend_all() -> void:
	_cracks.set_active(true)


## O que ele quebrou numa sala está inteiro quando ele volta a ela, e só então.
func _check_mend(cell: Vector2i) -> void:
	_mend_all()
	await _go(cell)
	await _jump()
	await _go(cell)
	await _jump()
	await _frames(120)
	var room := _chapter.rooms.current
	var other := _chapter.rooms.of_point(_center(_chapter.map.find("@")))
	for one: Rect2i in _chapter.rooms.all_of(_chapter.map):
		if other == room:
			other = one
	var elsewhere := _firm_in(other)
	_expect("%s: na sala, o buraco segue aberto" % _name, _chapter.map.is_pit(cell))
	await _go(elsewhere)
	var back := _firm_in(room)
	await _go(back)
	var mended := _state_of(cell) == "inteiro" and _chapter.map.is_firm(cell)
	_expect("%s: na volta, o gelo está inteiro" % _name, mended and not _holes.cells.has(cell))


func _firm_in(room: Rect2i) -> Vector2i:
	for cell: Vector2i in ChapterMap.cells_in(room.grow(-2)):
		if _chapter.map.is_plain(cell) and not _is_windy(cell):
			return cell
	return ChapterMap.NO_CELL


## De qualquer casa de gelo, com todas as outras da sala quebradas, há onde voltar, sem parede nem
## vento, e na mesma sala. E nenhuma sala de chefe tem gelo.
func _check_shores() -> void:
	var lost := []
	var rooms := {}
	var iced := _chapter.map.iced_cells()
	for cell: Vector2i in iced:
		rooms[_chapter.rooms.of_cell(cell)] = true
	for cell: Vector2i in iced:
		_holes.flood(cell)
	await _frames(2)
	for cell: Vector2i in iced:
		var shore: Vector2 = _holes.call("_shore", cell, _player)
		var firm := ChapterMap.cell_of(shore)
		var room := _chapter.rooms.of_cell(cell)
		if not _chapter.map.is_firm(firm) or _chapter.rooms.of_cell(firm) != room:
			lost.append(cell)
	for cell: Vector2i in iced:
		_holes.dry(cell)
	_expect("%s: há onde voltar das %d casas %s" % [_name, iced.size(), lost], lost.is_empty())
	var with_boss := rooms.keys().filter(
		func(room: Rect2i) -> bool: return _chapter.rooms.boss_alive(room) != null
	)
	_expect("%s: nenhuma sala de chefe tem gelo no chão" % _name, with_boss.is_empty())
