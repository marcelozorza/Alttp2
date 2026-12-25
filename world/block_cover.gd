class_name BlockCover
extends RefCounted
## A beira do que cobre um bloco solto: o telhado do canil, a hera das ruínas e a neve da geleira
## (tools/pixel/covers.py). O miolo é a laje do atlas desses temas, que o RoomPainter já pôs. Aqui
## vão uma faixa para cada lado e um remate para cada quina, que passam do bloco e caem por cima da
## face do sul.
##
## O topo que se vê é o que as faces deixam livre em cada casa, e pode ter recortes. Por isso as
## beiras saem dele, e não da caixa do bloco. As medidas são em pixels da arte.

const TILE := 48
## As peças no atlas: a faixa do sul, a do norte, os quatro remates numa linha e as faixas dos
## lados, em pé. As faixas se repetem a cada LONG.
const PLACE := Vector2i(20, 0) * TILE
const LONG := 4 * TILE
const BAND := 36
const SIDE := 24
## Da quina do bloco ao alto da faixa do sul e ao da faixa do norte.
const SOUTH_AT := 18
const NORTH_AT := 8
## No topo mais estreito que isto não cabe a cumeeira, com um nó em cada ponta: fica só a telha.
const THIN := 32

var _shape: WallShape
## O topo à vista em cada casa, em até três retângulos.
var _tops: Dictionary[Vector2i, Array] = {}
## As beiras de cada lado do topo. Em cada uma, x é onde ela está, e y e z, onde começa e acaba.
var _edges: Dictionary[Vector2i, Array] = {}


func _init(shape: WallShape, cells: Array) -> void:
	_shape = shape
	for cell: Vector2i in cells:
		if shape.is_loose(cell) and not (shape.is_stub(cell) or shape.pedestal_at(cell).has_area()):
			_tops[cell] = _top_of(cell)
	for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
		_edges[side] = []
		for cell: Vector2i in _tops:
			for top: Rect2i in _tops[cell]:
				_edges[side].append_array(
					_edges_of(top, side, _tops[cell] + _tops.get(cell + side, []))
				)


## Desenha as beiras, as dos lados primeiro e a do sul por último, que é a da frente.
func paint(canvas: CanvasItem, atlas: Texture2D) -> void:
	for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		for edge: Vector3i in _edges[side]:
			var corner := Vector2i(SIDE * maxi(side.x, 0), 3 * BAND + posmod(edge.y, LONG))
			var from := Rect2i(corner, Vector2i(SIDE, edge.z - edge.y))
			_stamp(canvas, atlas, from, Vector2i(edge.x - SIDE / 2, edge.y))
	for edge: Vector3i in _edges[Vector2i.UP]:
		var middle := Vector2i((edge.y + edge.z) / 2, edge.x)
		if _reach(Vector2i.LEFT, middle) + _reach(Vector2i.RIGHT, middle) < THIN:
			continue
		var deep := _reach(Vector2i.DOWN, middle)
		var last := mini(BAND, NORTH_AT + deep)
		_lay(canvas, atlas, edge, Vector2i.UP, Vector2i(0, last))
		_turn(canvas, atlas, edge, Vector2i.UP, Vector2i(0, mini(BAND, NORTH_AT + deep / 2)))
	for edge: Vector3i in _edges[Vector2i.DOWN]:
		var deep := _reach(Vector2i.UP, Vector2i((edge.y + edge.z) / 2, edge.x))
		var rows := Vector2i(maxi(0, SOUTH_AT - deep / 2), BAND)
		_lay(canvas, atlas, edge, Vector2i.DOWN, rows)
		_turn(canvas, atlas, edge, Vector2i.DOWN, rows)


## Uma faixa do norte ou do sul. Dela só entram as linhas de rows.x a rows.y, porque num topo curto
## uma cobriria a outra.
func _lay(
	canvas: CanvasItem, atlas: Texture2D, edge: Vector3i, side: Vector2i, rows: Vector2i
) -> void:
	var corner := Vector2i(posmod(edge.y, LONG), BAND * int(side == Vector2i.UP) + rows.x)
	var from := Rect2i(corner, Vector2i(edge.z - edge.y, rows.y - rows.x))
	_stamp(canvas, atlas, from, Vector2i(edge.y, _top_line(edge, side) + rows.x))


## Os remates dela, nas pontas em que o topo faz uma quina para fora.
func _turn(
	canvas: CanvasItem, atlas: Texture2D, edge: Vector3i, side: Vector2i, rows: Vector2i
) -> void:
	for beside: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		var end := edge.y if beside == Vector2i.LEFT else edge.z
		var meets := func(other: Vector3i) -> bool:
			return other.x == end and (other.y if side == Vector2i.UP else other.z) == edge.x
		if not _edges[beside].any(meets):
			continue
		var column := maxi(beside.x, 0) + 2 * int(side == Vector2i.UP)
		var from := Rect2i(SIDE * column, 2 * BAND + rows.x, SIDE, rows.y - rows.x)
		_stamp(canvas, atlas, from, Vector2i(end - SIDE / 2, _top_line(edge, side) + rows.x))


## Onde fica a primeira linha das peças de uma beira.
static func _top_line(edge: Vector3i, side: Vector2i) -> int:
	return edge.x - (NORTH_AT if side == Vector2i.UP else SOUTH_AT)


static func _stamp(canvas: CanvasItem, atlas: Texture2D, from: Rect2i, at: Vector2i) -> void:
	var size := Vector2(from.size) * ArtTexture.PIXEL
	var source := Rect2(Vector2(PLACE + from.position) * ArtTexture.PIXEL, size)
	canvas.draw_texture_rect_region(atlas, Rect2(Vector2(at) * ArtTexture.PIXEL, size), source)


## O que as faces deixam à vista do topo de um bloco numa casa. No canto de dentro, as faces das
## casas vizinhas entram nesta, e o topo ali é mais curto.
func _top_of(cell: Vector2i) -> Array[Rect2i]:
	var is_low := _shape.is_low(cell)
	var ends := Vector2i(0, TILE)
	var ahead := {}
	for step: Vector2i in [Vector2i.UP, Vector2i.DOWN]:
		ahead[step] = _shape.is_open(cell + step)
	if ahead[Vector2i.UP] and not is_low:
		ends.x = _art(TileAtlas.WIDE if _shape.shows_back(cell) else TileAtlas.LOW)
	if ahead[Vector2i.DOWN]:
		ends.y = _art(RoomPainter.FACE_TOP)
	var across := Vector2i(0, TILE)
	var out: Array[Rect2i] = []
	for side: int in [-1, 1]:
		var beside := cell + Vector2i(side, 0)
		var width := 0
		var nook := ends
		if _shape.is_open(beside):
			width = 0 if is_low else _art(_shape.width_of(cell, side))
			nook.y = nook.x
		else:
			if not ahead[Vector2i.DOWN] and _shape.is_open(beside + Vector2i.DOWN):
				width = _art(_shape.width_of(cell + Vector2i.DOWN, side))
				nook.y = _art(RoomPainter.FACE_TOP)
			if not ahead[Vector2i.UP] and _shape.is_open(beside + Vector2i.UP):
				width = maxi(width, _art(_shape.width_of(cell + Vector2i.UP, side)))
				var is_tall := _shape.shows_back_beside(beside, -side)
				nook.x = _art(TileAtlas.WIDE if is_tall else TileAtlas.LOW)
		if side < 0:
			across.x = width
			_add(out, cell, Vector2i(0, width), nook)
		else:
			across.y = TILE - width
			_add(out, cell, Vector2i(across.y, TILE), nook)
	_add(out, cell, across, ends)
	return out


static func _add(out: Array[Rect2i], cell: Vector2i, across: Vector2i, ends: Vector2i) -> void:
	if across.x < across.y and ends.x < ends.y:
		var corner := cell * TILE + Vector2i(across.x, ends.x)
		out.append(Rect2i(corner, Vector2i(across.y - across.x, ends.y - ends.x)))


## Os trechos de um lado de um retângulo do topo em que não há outro encostado.
static func _edges_of(top: Rect2i, side: Vector2i, others: Array) -> Array[Vector3i]:
	var axis := Vector2i.AXIS_X if side.y else Vector2i.AXIS_Y
	var over := 1 - axis
	var ahead := side[over] > 0
	var at := top.end[over] if ahead else top.position[over]
	var free: Array[Vector2i] = [Vector2i(top.position[axis], top.end[axis])]
	for other: Rect2i in others:
		if (other.position[over] if ahead else other.end[over]) != at:
			continue
		var left: Array[Vector2i] = []
		for span: Vector2i in free:
			left.append(Vector2i(span.x, mini(span.y, other.position[axis])))
			left.append(Vector2i(maxi(span.x, other.end[axis]), span.y))
		free = left.filter(func(span: Vector2i) -> bool: return span.x < span.y)
	var out: Array[Vector3i] = []
	for span: Vector2i in free:
		out.append(Vector3i(at, span.x, span.y))
	return out


## Quanto do topo há de um ponto até a beira de um lado.
func _reach(side: Vector2i, from: Vector2i) -> int:
	var over := Vector2i.AXIS_X if side.x else Vector2i.AXIS_Y
	var along := from[1 - over]
	var nearest := LONG * LONG
	for edge: Vector3i in _edges[side]:
		var far := (edge.x - from[over]) * side[over]
		if far >= 0 and along >= edge.y and along <= edge.z:
			nearest = mini(nearest, far)
	return nearest


static func _art(length: float) -> int:
	return roundi(length / ArtTexture.PIXEL)
