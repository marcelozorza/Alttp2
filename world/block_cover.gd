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
	var stamp := func(from: Vector2i, at: Vector2i, size: Vector2i) -> void:
		var place := Rect2(Vector2(at) * ArtTexture.PIXEL, Vector2(size) * ArtTexture.PIXEL)
		var source := Rect2(Vector2(PLACE + from) * ArtTexture.PIXEL, place.size)
		canvas.draw_texture_rect_region(atlas, place, source)
	for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		for edge: Vector3i in _edges[side]:
			var from := Vector2i(SIDE * maxi(side.x, 0), 3 * BAND + posmod(edge.y, LONG))
			stamp.call(from, Vector2i(edge.x - SIDE / 2, edge.y), Vector2i(SIDE, edge.z - edge.y))
	for edge: Vector3i in _edges[Vector2i.UP]:
		var middle := Vector2i((edge.y + edge.z) / 2, edge.x)
		if _reach(Vector2i.LEFT, middle) + _reach(Vector2i.RIGHT, middle) < THIN:
			continue
		var deep := _reach(Vector2i.DOWN, middle)
		var high := NORTH_AT + mini(BAND - NORTH_AT, deep)
		var top := edge.x - NORTH_AT
		stamp.call(
			Vector2i(posmod(edge.y, LONG), BAND),
			Vector2i(edge.y, top),
			Vector2i(edge.z - edge.y, high)
		)
		high = NORTH_AT + mini(BAND - NORTH_AT, deep / 2)
		for side: int in _corners(edge, Vector2i.UP):
			var x := (edge.y if side < 0 else edge.z) - SIDE / 2
			stamp.call(
				Vector2i(SIDE * (2 + maxi(side, 0)), 2 * BAND),
				Vector2i(x, top),
				Vector2i(SIDE, high)
			)
	for edge: Vector3i in _edges[Vector2i.DOWN]:
		# No topo curto a faixa do sul não sobe até a do norte.
		var skip := (
			SOUTH_AT
			- mini(SOUTH_AT, _reach(Vector2i.UP, Vector2i((edge.y + edge.z) / 2, edge.x)) / 2)
		)
		var top := edge.x - SOUTH_AT + skip
		stamp.call(
			Vector2i(posmod(edge.y, LONG), skip),
			Vector2i(edge.y, top),
			Vector2i(edge.z - edge.y, BAND - skip)
		)
		for side: int in _corners(edge, Vector2i.DOWN):
			var x := (edge.y if side < 0 else edge.z) - SIDE / 2
			stamp.call(
				Vector2i(SIDE * maxi(side, 0), 2 * BAND + skip),
				Vector2i(x, top),
				Vector2i(SIDE, BAND - skip)
			)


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


## Os lados em que uma beira do norte ou do sul acaba numa quina para fora.
func _corners(edge: Vector3i, side: Vector2i) -> Array[int]:
	var out: Array[int] = []
	for beside: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		var at := edge.y if beside.x < 0 else edge.z
		for other: Vector3i in _edges[beside]:
			if other.x == at and (other.y if side.y < 0 else other.z) == edge.x:
				out.append(beside.x)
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
