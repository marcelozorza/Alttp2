extends PlayTest
## Teste dos bichinhos que não lutam (world/wildlife/), rodado pelo Godot sem tela,
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/wildlife_test.tscn
##
## Confere o lugar deles em todas as salas das nove dungeons: piso livre, caminho reto
## até a toca ou a poça sem nada no meio, e nenhum na sala do chefe. Depois abre a
## dungeon de teste e vê o rato fugir do Giorgino e de um tremor, ficar escondido
## enquanto ele está perto e voltar quando ele se afasta.

const DUNGEONS := 9
## Pixels entre dois pontos conferidos de um caminho.
const STEP := 4.0
## Quadros que o rato leva, no máximo, para entrar na toca e para sair dela.
const HIDE_LIMIT := 90
const LEAVE_LIMIT := 1200
## Quanto o Giorgino fica embaixo da toca, em pixels, e o tempo que ele espera ali.
const DOORSTEP := Vector2(0.0, 40.0)
const STAY := 600


func _run() -> void:
	for number: int in DUNGEONS:
		_check_places(number)
	await _open_chapter(ChapterData.load_number(ChapterData.TUTORIAL))
	_remove_enemies()
	await _check_mouse()
	await _finish_checks("BICHOS")


func _check_places(number: int) -> void:
	var data := ChapterData.load_number(number)
	var map := ChapterMap.new(data.rows, data.blocks).to_draw()
	var theme := DungeonTheme.for_chapter(number)
	var rooms := 0
	var homes := 0
	var mistakes: Array[String] = []
	for room: Rect2i in ChapterRooms.new(data.rooms).all_of(map):
		var area := ChapterRooms.cells_of(room)
		var cells := ChapterMap.cells_in(area)
		if not cells.any(map.is_firm):
			continue
		rooms += 1
		var habitat := RoomDecor.new(map, area, theme).habitat
		if not (habitat.haunts or habitat.flock or habitat.lake.has_area()):
			continue
		homes += 1
		if cells.any(func(cell: Vector2i) -> bool: return MapLegend.BOSSES.has(map.tile(cell))):
			mistakes.append("sala do chefe %s" % room)
		for haunt: Vector2 in habitat.haunts:
			if not _is_way_free(map, haunt, habitat.home):
				mistakes.append("caminho na sala %s" % room)
		if not ChapterMap.cells_in(habitat.lake).all(map.is_clear):
			mistakes.append("peixe embaixo de algo na sala %s" % room)
		if habitat.flock and not map.is_clear(ChapterMap.cell_of(habitat.perch)):
			mistakes.append("bando fora do piso na sala %s" % room)
	_expect("dungeon %d: %d de %d salas com bichos" % [number, homes, rooms], homes * 4 >= rooms)
	_expect("dungeon %d: lugares livres %s" % [number, mistakes], mistakes.is_empty())


## A toca fica na linha entre a parede e o piso, e por isso a ponta não conta.
func _is_way_free(map: ChapterMap, haunt: Vector2, home: Vector2) -> bool:
	for i: int in int(haunt.distance_to(home) / STEP):
		if not map.is_clear(ChapterMap.cell_of(haunt.move_toward(home, i * STEP))):
			return false
	return true


func _check_mouse() -> void:
	var mouse := _in_chapter(Critter)[0] as Critter
	var far := _far_from(mouse.home)
	await _place(far)
	_expect("longe do Giorgino, o rato sai da toca", await _waits_until(mouse, false, LEAVE_LIMIT))
	await _place(mouse.position + DOORSTEP, Vector2.ZERO, 0)
	_expect("com ele perto, o rato foge", await _waits_until(mouse, true, HIDE_LIMIT))
	await _frames(STAY)
	_expect("com ele na porta, não sai", mouse.is_home())
	await _place(far)
	_expect("quando ele se afasta, volta", await _waits_until(mouse, false, LEAVE_LIMIT))
	Shake.start(mouse, 1.0)
	_expect("um tremor também assusta", await _waits_until(mouse, true, HIDE_LIMIT))


## O piso liso mais longe de um ponto, na mesma sala e fora das passagens.
func _far_from(point: Vector2) -> Vector2:
	var room := ChapterRooms.cells_of(_chapter.rooms.of_point(point)).grow(-2)
	var spots := ChapterMap.cells_in(room).filter(_chapter.map.is_plain).map(ChapterMap.center_of)
	var farthest: Vector2 = spots[0]
	for spot: Vector2 in spots:
		if spot.distance_to(point) > farthest.distance_to(point):
			farthest = spot
	return farthest


func _waits_until(mouse: Critter, home: bool, limit: int) -> bool:
	for _i: int in limit:
		if mouse.is_home() == home:
			return true
		await get_tree().physics_frame
	return false
