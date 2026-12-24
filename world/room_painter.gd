class_name RoomPainter
extends RefCounted
## Pinta o que é fixo numa sala: chão, paredes, sombras, a beirada dos buracos e os
## enfeites parados. Todas as casas vêm do atlas do tema (TileAtlas), então a sala
## inteira é um pedido de desenho só, montado uma vez.
##
## A câmera olha do meio da sala, como numa caixa aberta: toda parede mostra a face, com
## o pé no chão. As dos lados são mais estreitas onde há chão dos dois lados e nas portas.
## A do sul que é fina não mostra a face: a do outro lado já enche a casa.

## A folha das poças (tools/pixel/water.py).
const POOLS := preload("res://art/pools.res")
## Força do breu a uma casa da beirada da parede e a duas.
const GLOOM_FORCE := [0.55, 1.0]
## A sombra do que pende da parede, nela: quanto cai para o lado e para baixo, e a
## força.
const HUNG_CAST := Vector2(2.0, 3.0) * ArtTexture.PIXEL
const HUNG_SHADE := Color(0.0, 0.0, 0.0, 0.32)
## Onde começa a quina clara na casa da face do norte, em pixels do mundo: acima dela é o
## topo da parede.
const FACE_TOP := 8.0 * ArtTexture.PIXEL
## A largura de uma porta, em casas.
const DOORWAY := 2
const DIAGONALS := {
	Vector2i(1, -1): TileAtlas.SHADOW_NE,
	Vector2i(1, 1): TileAtlas.SHADOW_SE,
	Vector2i(-1, 1): TileAtlas.SHADOW_SW,
	Vector2i(-1, -1): TileAtlas.SHADOW_NW,
}
const SIDE_SHADOWS := {
	Vector2i.UP: TileAtlas.SHADOW_N,
	Vector2i.RIGHT: TileAtlas.SHADOW_E,
	Vector2i.DOWN: TileAtlas.SHADOW_S,
	Vector2i.LEFT: TileAtlas.SHADOW_W,
}

var _map: ChapterMap
var _rooms: ChapterRooms
## A quantas casas do chão fica cada parede (_depth) e se ela é um bloco solto no
## meio da sala (_is_block).
var _depths := {}
var _blocks := {}
## Se cada casa da parede do sul mostra a face de dentro (_shows_back), e a largura das
## paredes dos lados, com o chão a oeste e a leste (_width_of).
var _backs := {}
var _widths := {-1: {}, 1: {}}
## As casas das paredes rachadas que estão de pé. Até caírem, elas são parede.
var _sealed := {}


func _init(map: ChapterMap, rooms: ChapterRooms) -> void:
	_map = map
	_rooms = rooms


## Uma parede rachada se ergue (shut) ou cai, e as casas dela viram parede ou passagem.
func seal(place: Rect2i, shut: bool) -> void:
	for cell: Vector2i in ChapterMap.cells_in(place):
		if shut:
			_sealed[cell] = true
		else:
			_sealed.erase(cell)
	for known: Dictionary in [_depths, _blocks, _backs]:
		known.clear()


## Pinta uma sala: primeiro o chão e as paredes, depois os enfeites.
func paint(canvas: CanvasItem, decor: RoomDecor) -> void:
	var look := decor.look
	var cells := ChapterMap.cells_in(decor.area)
	for cell: Vector2i in cells:
		if _is_wall(cell):
			_paint_wall(canvas, look, cell)
		elif _map.is_pit(cell):
			_paint_pit(canvas, look, cell)
		elif _map.is_firm(cell):
			_paint_floor(canvas, look, cell)
	# Quando a tela treme, ela mostra um pouco do que está em volta da sala. Onde
	# não há outra, a parede continua por mais uma casa.
	for cell: Vector2i in ChapterMap.cells_in(decor.area.grow(1)):
		if _map.tile(cell) == " ":
			_paint_cap(canvas, look.atlas, cell)
	for one: RoomFloor.Emblem in decor.ground.emblems:
		var corner := ArtTexture.snap(one.place.position * TileAtlas.TILE)
		canvas.draw_texture_rect_region(one.texture, Rect2(corner, one.piece.size), one.piece)
	for piece: Array in decor.ground.tracks:
		var from: Rect2 = piece[0]
		canvas.draw_texture_rect_region(look.track, Rect2(piece[1], from.size), from)
	for puddle: Array in decor.ground.puddles:
		var pool := puddle[0] as Rect2i
		var place := ChapterMap.pixels_of(Rect2i(puddle[1], pool.size))
		canvas.draw_texture_rect_region(POOLS, place, ChapterMap.pixels_of(pool))
	for cell: Vector2i in cells:
		if _map.is_firm(cell) and not _sealed.has(cell):
			_paint_shadows(canvas, look, cell)
	for corner: Vector2 in decor.piers:
		TileAtlas.stamp_at(canvas, look.atlas, TileAtlas.PIER, corner)
	for prop: Array in decor.ground.strewn:
		canvas.draw_texture(prop[0], prop[1])
	var torches := decor.torches.map(func(corner: Vector2) -> Array: return [look.sconce, corner])
	for prop: Array in decor.hangings + torches:
		# As janelas e a toca ficam para dentro da parede.
		if not (look.window_lights.has(prop[0]) or prop[0] == look.den):
			canvas.draw_texture(prop[0], prop[1] + HUNG_CAST, HUNG_SHADE)
		if not look.loops.has(prop[0]):
			canvas.draw_texture(prop[0], prop[1])


# ---------------------------------------------------------------- chão


func _paint_floor(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := _map.height_level(cell)
	var atlas := look.atlas
	var from := TileAtlas.pattern(TileAtlas.FLOORS[level], cell, TileAtlas.FLOOR_PATTERNS[level])
	TileAtlas.stamp(canvas, atlas, from, cell)
	if _map.is_plain(cell) and CellLot.chance(cell, 4) < look.decal_chance:
		var index := CellLot.chance(cell, 9) % TileAtlas.DECAL_COUNT
		TileAtlas.stamp(canvas, atlas, TileAtlas.DECALS + Vector2i(index % 4, index / 4), cell)
	_paint_frame(canvas, look, cell, level)
	for step: Vector2i in TileAtlas.LIPS:
		var other := cell + step
		if _map.is_pit(other) or (_map.is_plain(other) and _map.height_level(other) < level):
			TileAtlas.stamp(canvas, atlas, TileAtlas.LIPS[step], cell)


## A moldura junto das paredes. Cada quarto da casa olha as duas casas do lado
## dele e a da quina.
func _paint_frame(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i, level: int) -> void:
	var bounds := {}
	for step: Vector2i in ChapterMap.STEPS:
		bounds[step] = _bounds(cell + step, level)
	for side: Vector2i in DIAGONALS:
		var beside: bool = bounds[Vector2i(side.x, 0)]
		var ahead: bool = bounds[Vector2i(0, side.y)]
		var from := TileAtlas.FRAME_OUTER
		if beside and ahead:
			from = TileAtlas.FRAME_INNER
		elif beside:
			from = TileAtlas.FRAME_DOWN + Vector2i(posmod(cell.y, TileAtlas.PATTERN), 0)
		elif ahead:
			from = TileAtlas.FRAME_ALONG + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
		elif not _bounds(cell + side, level):
			continue
		TileAtlas.stamp_quarter(canvas, look.atlas, from, cell, side)


## Verdadeiro onde o piso acaba: na parede, no buraco ou ao pé de um chão mais alto.
func _bounds(cell: Vector2i, level: int) -> bool:
	return not _map.is_firm(cell) or _sealed.has(cell) or _map.height_level(cell) > level


## Sombra das paredes e do chão mais alto sobre esta casa.
func _paint_shadows(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := _map.height_level(cell)
	var shades := {}
	for step: Vector2i in SIDE_SHADOWS:
		shades[step] = _shades(cell + step, level)
		if shades[step]:
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)
	for side: Vector2i in DIAGONALS:
		if shades[Vector2i(side.x, 0)] or shades[Vector2i(0, side.y)]:
			continue
		if _is_wall(cell + side):
			TileAtlas.stamp(canvas, look.atlas, DIAGONALS[side], cell)


func _shades(cell: Vector2i, level: int) -> bool:
	return _is_wall(cell) or (_map.is_plain(cell) and _map.height_level(cell) > level)


## A parede do buraco, que some no escuro, e a sombra dos lados. O fundo é do
## PitCanvas, que fica embaixo.
func _paint_pit(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var column := Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
	var above := cell + Vector2i.UP
	if not _map.is_pit(above):
		var face := TileAtlas.DEEP_FACE if _is_deep(cell) else TileAtlas.HOLE_FACE
		TileAtlas.stamp(canvas, look.atlas, face + column, cell)
	elif _is_deep(above):
		TileAtlas.stamp(canvas, look.atlas, TileAtlas.DEEP_FACE + column + Vector2i.DOWN, cell)
	for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		if not _map.is_pit(cell + step):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)


## Se a parede que passa por esta casa desce duas: na maior parte do trecho, o
## buraco continua embaixo dela. Num vão raso, a segunda casa faria falta, e ele
## pareceria um degrau.
func _is_deep(cell: Vector2i) -> bool:
	while _is_brink(cell + Vector2i.LEFT):
		cell += Vector2i.LEFT
	var balance := 0
	while _is_brink(cell):
		balance += 1 if _map.is_pit(cell + Vector2i.DOWN) else -1
		cell += Vector2i.RIGHT
	return balance > 0


## A casa de cima de um buraco. O abismo fica de fora: não tem fundo à vista.
func _is_brink(cell: Vector2i) -> bool:
	return _map.tile(cell) == MapLegend.HOLE and not _map.is_pit(cell + Vector2i.UP)


# ---------------------------------------------------------------- paredes


func _paint_wall(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var atlas := look.atlas
	if _is_open(cell + Vector2i.DOWN):
		var face := face_at(cell)
		TileAtlas.stamp(canvas, atlas, face, cell)
		if CellLot.chance(cell, 3) < look.wall_detail_chance:
			var detail := TileAtlas.WALL_DETAILS + Vector2i(face.x - TileAtlas.FACES[0].x, 0)
			TileAtlas.stamp(canvas, atlas, detail, cell)
	else:
		_paint_cap(canvas, atlas, cell)
	if _is_open(cell + Vector2i.UP):
		var back := _back_at(cell) if _shows_back(cell) else TileAtlas.EDGE_N
		TileAtlas.stamp(canvas, atlas, back, cell)
	for side: int in [-1, 1]:
		if _is_open(cell + Vector2i(side, 0)):
			_paint_side(canvas, atlas, cell, side)
		else:
			_paint_nooks(canvas, atlas, cell, side)


## A parede com chão de um lado, na parte da casa que dá para ele. Ela vira na quina com a
## face do norte ou com a do sul.
func _paint_side(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, side: int) -> void:
	var north := _is_open(cell + Vector2i.UP)
	var turn := TileAtlas.Turn.STRAIGHT
	if _is_open(cell + Vector2i.DOWN):
		turn = TileAtlas.Turn.FRONT_CORNER
	elif north and _shows_back(cell):
		turn = TileAtlas.Turn.BACK_CORNER
	var width := _width_of(cell, side)
	TileAtlas.stamp_side(canvas, atlas, _side_at(cell, turn, side, width), cell, side, width)
	if north and not _shows_back(cell):
		TileAtlas.stamp_side(canvas, atlas, TileAtlas.EDGE_END, cell, side, width)


## Os cantos de dentro da sala: as faces das duas casas vizinhas continuam nesta e se
## encontram na diagonal.
func _paint_nooks(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, side: int) -> void:
	var beside := cell + Vector2i(side, 0)
	if not _is_open(cell + Vector2i.DOWN) and _is_open(beside + Vector2i.DOWN):
		var width := _width_of(cell + Vector2i.DOWN, side)
		var nook := _side_at(cell, TileAtlas.Turn.FRONT_NOOK, side, width)
		TileAtlas.stamp_side(canvas, atlas, face_at(cell), cell, side, width, FACE_TOP)
		TileAtlas.stamp_side(canvas, atlas, nook, cell, side, width)
	if not _is_open(cell + Vector2i.UP) and _is_open(beside + Vector2i.UP):
		var width := _width_of(cell + Vector2i.UP, side)
		var nook := _side_at(cell, TileAtlas.Turn.BACK_NOOK, side, width)
		if _shows_back(beside):
			TileAtlas.stamp_side(canvas, atlas, _back_at(cell), cell, side, width)
		elif width == TileAtlas.WIDE:
			nook = TileAtlas.WIDE_EDGE_TURN + Vector2i(maxi(side, 0), 0)
		else:
			nook = TileAtlas.NARROW_EDGE_TURN
		TileAtlas.stamp_side(canvas, atlas, nook, cell, side, width)


## A largura da parede de um lado, a mesma no trecho inteiro. Ela é estreita onde há chão
## também do outro lado, na ponta de uma parede e na ombreira de uma porta. Vale a
## passagem aberta, mesmo com a parede rachada de pé, para nada mudar de largura quando
## ela cai.
func _width_of(cell: Vector2i, side: int) -> float:
	var ahead := Vector2i(side, 0)
	var known: Dictionary = _widths[side]
	if not known.has(cell):
		var run: Array[Vector2i] = [cell]
		for step: Vector2i in [Vector2i.UP, Vector2i.DOWN]:
			var at := cell + step
			while _map.is_wall(at) and _map.is_inside(at + ahead):
				run.append(at)
				at += step
		var is_thin := run.any(func(at: Vector2i) -> bool: return _map.is_inside(at - ahead))
		var sees_room := run.any(func(at: Vector2i) -> bool: return _sees_far(at, ahead))
		var is_wide := run.size() > 1 and sees_room and not is_thin
		for at: Vector2i in run:
			known[at] = TileAtlas.WIDE if is_wide else TileAtlas.NARROW
	return known[cell]


## Verdadeiro se, daquele lado, há mais do que a largura de uma porta até a outra parede.
func _sees_far(cell: Vector2i, ahead: Vector2i) -> bool:
	for reach: int in range(1, DOORWAY + 2):
		if not _map.is_inside(cell + ahead * reach):
			return false
	return true


## Verdadeiro na parede do sul que mostra a face de dentro. Ela aparece no trecho inteiro
## ou em lugar nenhum dele: basta uma casa fina, com chão também do outro lado, para o
## trecho mostrar só a beira do topo.
func _shows_back(cell: Vector2i) -> bool:
	if not _backs.has(cell):
		var run: Array[Vector2i] = [cell]
		for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
			var at := cell + step
			while _is_wall(at) and _is_open(at + Vector2i.UP):
				run.append(at)
				at += step
			# O canto em que o trecho acaba também leva um pedaço da face.
			if _is_wall(at):
				run.append(at)
		var is_thick := not run.any(func(at: Vector2i) -> bool: return _is_open(at + Vector2i.DOWN))
		for at: Vector2i in run:
			if _is_open(at + Vector2i.UP):
				_backs[at] = is_thick
	return _backs[cell]


func _is_wall(cell: Vector2i) -> bool:
	return _map.is_wall(cell) or _sealed.has(cell)


## Verdadeiro onde há sala: chão, buraco ou passagem.
func _is_open(cell: Vector2i) -> bool:
	return _map.is_inside(cell) and not _sealed.has(cell)


## O topo da parede.
func _paint_cap(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.CAP, cell), cell)
	_paint_gloom(canvas, atlas, cell)


## O pedaço da parede do tema que aparece na face desta casa.
static func face_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := CellLot.chance(block, 13) % TileAtlas.FACES.size()
	return TileAtlas.FACES[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


## O pedaço da face de dentro da parede do sul que aparece nesta casa.
static func _back_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := CellLot.chance(block, 14) % TileAtlas.BACKS.size()
	return TileAtlas.BACKS[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


## O pedaço da parede de um lado que aparece nesta casa.
static func _side_at(cell: Vector2i, turn: TileAtlas.Turn, side: int, width: float) -> Vector2i:
	var phase := Vector2i(posmod(cell.y, TileAtlas.PATTERN), 0)
	if width == TileAtlas.WIDE:
		return TileAtlas.WIDE_SIDES + phase + Vector2i(turn * TileAtlas.PATTERN, maxi(side, 0))
	return TileAtlas.NARROW_SIDES[turn] + phase


## O breu no miolo de uma parede grossa, que se fecha aos poucos, de um lado ao
## outro das casas. Cada quarto da casa olha as quatro casas da quina dele, e
## fora do mapa vale a própria casa.
func _paint_gloom(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	var depths: Array[int] = []
	for around: Vector2i in ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i(3, 3))):
		depths.append(_depth(cell if _map.tile(around) == " " else around))
	for level: int in range(1, depths.max()):
		var tint := Color(Color.WHITE, GLOOM_FORCE[level - 1])
		for side: Vector2i in DIAGONALS:
			var first := side.maxi(0)
			var piece := 0
			for i: int in 4:
				if depths[(first.y + i / 2) * 3 + first.x + i % 2] > level:
					piece |= 1 << i
			if piece:
				var from := TileAtlas.GLOOM + Vector2i(piece % 4, piece / 4)
				TileAtlas.stamp_quarter(canvas, atlas, from, cell, side, -side, tint)


## A quantas casas do chão fica uma parede, até 3. Um bloco solto no meio da sala e a
## parede entre dois lados dela são só beirada: com o miolo no breu, pareciam um
## buraco.
func _depth(cell: Vector2i) -> int:
	if not _depths.has(cell):
		var is_rim := _touches_floor(cell, 1) or _is_block(cell) or _is_between(cell)
		_depths[cell] = 1 if is_rim else 2 if _touches_floor(cell, 2) else 3
	return _depths[cell]


## Verdadeiro na parede com chão da mesma sala dos dois lados, ou em cima e embaixo.
func _is_between(cell: Vector2i) -> bool:
	var room := ChapterRooms.cells_of(_rooms.of_cell(cell))
	for side: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
		if _sees_floor(cell, side, room) and _sees_floor(cell, -side, room):
			return true
	return false


## Diz se, andando para um lado, a parede acaba em chão antes de a sala acabar.
func _sees_floor(cell: Vector2i, side: Vector2i, room: Rect2i) -> bool:
	while room.has_point(cell):
		if _is_open(cell):
			return true
		cell += side
	return false


## Verdadeiro na parede que não encosta na borda da sala.
func _is_block(cell: Vector2i) -> bool:
	if not _blocks.has(cell):
		var room := ChapterRooms.cells_of(_rooms.of_cell(cell))
		var wall := ChapterMap.spread(
			cell, func(at: Vector2i) -> bool: return room.has_point(at) and not _is_open(at)
		)
		var is_loose := wall.all(room.grow(-1).has_point)
		for part: Vector2i in wall:
			_blocks[part] = is_loose
	return _blocks[cell]


func _touches_floor(cell: Vector2i, reach: int) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if _is_open(cell + Vector2i(x, y)):
				return true
	return false
