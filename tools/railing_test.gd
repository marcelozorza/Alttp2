extends PlayTest
## Teste da grade de lanças no alto das paredes (world/railing.gd), rodado pelo Godot sem tela,
## junto com o teste de fumaça (tools/run_smoke_test.sh):
##
##     godot --headless --fixed-fps 60 --path . res://tools/railing_test.tscn
##
## Confere a regra em todas as salas de todas as dungeons: parede que não se pula tem grade,
## degrau não tem, e a travessa segue reta de uma lança à outra. Depois derruba as paredes
## rachadas de uma dungeon e vê a grade sair de cima dos vãos.

const DUNGEONS := 9
## Uma dungeon com paredes rachadas de frente e de lado.
const RUINS := 3
## Quadros até todas as salas aparecerem: a dungeon se desenha aos poucos.
const UNVEIL := 120
## Uma lança no meio de duas casas vale para as duas.
const BETWEEN := 0.5
## Numa parede de duas casas, a grade é uma só e pode estar na casa vizinha.
const NEAR: Array[Vector2i] = [Vector2i.ZERO, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]


func _run() -> void:
	for number: int in range(DUNGEONS) + ChapterData.TEST_SOURCES.keys():
		_check_rule(number)
	await _open_chapter(ChapterData.load_number(RUINS))
	await _check_falls()
	await _finish_checks("GRADE")


func _check_rule(number: int) -> void:
	var data := ChapterData.load_number(number)
	var map := ChapterMap.drawn_from(ChapterMap.new(data.rows, data.blocks))
	var layout := ChapterRooms.new(data.rooms)
	var shape := WallShape.new(map, layout)
	var theme := DungeonTheme.for_chapter(number)
	var others := DungeonTheme.for_rooms(data.room_themes, theme)
	var spears := 0
	var bare: Array[Vector2i] = []
	var wrong: Array[Vector2i] = []
	var broken: Array[Vector2i] = []
	for room: Rect2i in layout.all_of(map):
		var look: DungeonTheme = others.get(room.position, theme)
		var decor := RoomDecor.new(map, room, look, shape)
		var feet := decor.railing.feet()
		var fenced := _cells_of(feet)
		var statues := {}
		for one: Array in decor.pedestals:
			for cell: Vector2i in ChapterMap.cells_in(one[0]):
				statues[cell] = true
		spears += feet.size()
		broken.append_array(_breaks_in(feet))
		for cell: Vector2i in ChapterMap.cells_in(room):
			if map.is_ledge(cell) and fenced.has(cell):
				wrong.append(cell)
			if not shape.is_wall(cell) or shape.ledge_of(cell) != cell or statues.has(cell):
				continue
			var is_edge := ChapterMap.STEPS.any(
				func(step: Vector2i) -> bool: return shape.is_open(cell + step)
			)
			if is_edge and not NEAR.any(func(at: Vector2i) -> bool: return fenced.has(cell + at)):
				bare.append(cell)
	_expect("dungeon %d: %d lanças, parede sem grade %s" % [number, spears, bare], bare.is_empty())
	_expect("dungeon %d: degrau com grade %s" % [number, wrong], wrong.is_empty())
	_expect("dungeon %d: travessa quebrada %s" % [number, broken], broken.is_empty())


## As casas em que uma lança e a vizinha dela, na mesma fileira, têm o pé em alturas diferentes.
func _breaks_in(feet: Array[Vector2]) -> Array[Vector2i]:
	var heights := {}
	for foot: Vector2 in feet:
		heights.get_or_add(roundi(foot.x), []).append(foot.y)
	var breaks: Array[Vector2i] = []
	for foot: Vector2 in feet:
		for y: float in heights.get(roundi(foot.x + Railing.PITCH), []):
			if not is_equal_approx(y, foot.y) and absf(y - foot.y) < Railing.PITCH / 2.0:
				breaks.append(ChapterMap.cell_of(foot))
	return breaks


## As casas em que há uma lança.
func _cells_of(feet: Array[Vector2]) -> Dictionary[Vector2i, bool]:
	var cells: Dictionary[Vector2i, bool] = {}
	for foot: Vector2 in feet:
		for side: float in [-BETWEEN, BETWEEN]:
			cells[ChapterMap.cell_of(foot + Vector2(side, -BETWEEN))] = true
	return cells


func _check_falls() -> void:
	await _frames(UNVEIL)
	var railings := {}
	var painted := {}
	for tips: Railing.Tips in _in_chapter(Railing.Tips):
		railings[tips.railing] = true
		tips.draw.connect(func() -> void: painted[tips.railing] = true)
	for wall: CrackedWall in _in_chapter(CrackedWall):
		var place := Rect2(wall.global_position, wall.size)
		var title := "parede rachada %s" % ChapterMap.cell_of(place.position)
		var before := _count_over(railings.keys(), place)
		if wall.sideways:
			# De lado, a parede cobre as lanças do topo e tem de pintá-las de novo por cima.
			var over := _count_over(wall.railings, place)
			_expect("%s: de lado, repinta %d lanças por cima" % [title, over], over == before)
		painted.clear()
		wall.take_hit(1, Vector2.UP, Hit.Kind.BLAST)
		await _frames(REST)
		var after := _count_over(railings.keys(), place)
		_expect("%s: de pé, com %d lanças" % [title, before], before > 0)
		_expect("%s: caída, com %d" % [title, after], after == 0)
		_expect("%s: as pontas se pintam de novo" % title, not painted.is_empty())


func _count_over(railings: Array, place: Rect2) -> int:
	var count := 0
	for railing: Railing in railings:
		count += railing.feet().filter(place.has_point).size()
	return count
