class_name Railing
extends RefCounted
## A grade de lanças no alto das paredes de uma sala. Onde há grade, não se pula: só não a têm os
## degraus, que a mola alcança, e os pedestais com estátua.
##
## A sala se vê como uma caixa aberta (RoomPainter), e na casa de uma parede o que não é face é o
## topo dela. As lanças ficam de pé na beira do topo. Cada casa tem SPOTS por SPOTS lugares para
## uma, e por isso a distância entre elas é a mesma de frente e de lado, e as duas fileiras se
## encontram na quina.

const SPOTS := 3
## Distância entre dois lugares, em pixels do mundo.
const PITCH := TileAtlas.TILE / SPOTS
## Os lugares de uma casa são os bits de um número, do canto do noroeste ao do sudeste. Aqui, os
## de cada linha e os de cada coluna.
const ROWS: Array[int] = [0b000000111, 0b000111000, 0b111000000]
const COLUMNS: Array[int] = [0b001001001, 0b010010010, 0b100100100]
const ALL := 0b111111111
## O tamanho de uma lança, com as travessas até o meio do caminho das vizinhas. A folha tem uma
## para cada soma dos lados em que há vizinha, WEST e EAST (tools/pixel/railings.py).
const SIZE := Vector2(16.0, 24.0) * ArtTexture.PIXEL
const WEST := 1
const EAST := 2

var _shape: WallShape
var _room: Rect2i
var _sheet: Texture2D
## As casas dos pedestais, e se há uma estátua neles.
var _plinths: Dictionary[Vector2i, bool]
var _is_planted := false
## O que se pinta, do fundo para a frente: [lugar no mundo, lugar na folha]. A ponta que passa por
## cima do chão atrás de uma parede fina vai à parte, pela linha de casas.
var _stands: Array[Array] = []
var _tips: Dictionary[int, Array] = {}
## Os nós das pontas, pela linha de casas, e o pai deles.
var _rows: Dictionary[int, Tips] = {}
var _front: Node2D


## Uma lança: o pé dela, em pixels do mundo, e se na mesma casa há face da parede logo atrás, logo
## na frente e de cada lado.
class Spear:
	extends RefCounted

	var foot: Vector2
	var north: bool
	var south: bool
	var west: bool
	var east: bool


## As pontas que passam por cima do chão, numa linha de casas. Ficam entre os personagens: quem
## está atrás da parede some um pouco nelas, e quem está na frente as esconde.
class Tips:
	extends Node2D

	var railing: Railing
	var row: int

	func _draw() -> void:
		draw_set_transform(-position)
		railing.paint_tips(self, row)


func _init(
	shape: WallShape, room: Rect2i, sheet: Texture2D, plinths: Dictionary[Vector2i, bool]
) -> void:
	_shape = shape
	_room = room
	_sheet = sheet
	_plinths = plinths


## Uma parede rachada se ergueu ou caiu: as lanças mudam na próxima pintura.
func uproot() -> void:
	_is_planted = false
	if _front:
		_add_rows()
	for tips: Tips in _rows.values():
		tips.queue_redraw()


func paint(canvas: CanvasItem) -> void:
	_plant()
	_stamp(canvas, _stands)


func paint_tips(canvas: CanvasItem, row: int) -> void:
	_plant()
	_stamp(canvas, _tips.get(row, []))


## Pinta de novo as lanças com o pé dentro de place, em pixels do mundo, por cima do que as cobriu.
func paint_over(canvas: CanvasItem, place: Rect2) -> void:
	_plant()
	for piece: Array in _stands:
		var spot: Rect2 = piece[0]
		if place.has_point(Vector2(spot.get_center().x, spot.end.y)):
			canvas.draw_texture_rect_region(_sheet, spot, piece[1])


## O pé de cada lança, em pixels do mundo.
func feet() -> Array[Vector2]:
	_plant()
	var all: Array[Vector2] = []
	for piece: Array in _stands:
		var place: Rect2 = piece[0]
		all.append(Vector2(place.get_center().x, place.end.y))
	return all


## Um nó com as pontas de cada linha em que pode haver alguma, para ficar entre os personagens.
func make_tips() -> Node2D:
	_front = Node2D.new()
	_front.y_sort_enabled = true
	_add_rows()
	return _front


func _add_rows() -> void:
	for y: int in range(_room.position.y + 1, _room.end.y):
		var cells := ChapterMap.cells_in(Rect2i(_room.position.x, y, _room.size.x, 1))
		if _rows.has(y) or not cells.any(_backs_onto_floor):
			continue
		var tips := Tips.new()
		tips.railing = self
		tips.row = y
		tips.position.y = (y + 0.5) * TileAtlas.TILE
		_front.add_child(tips)
		_rows[y] = tips


func _backs_onto_floor(cell: Vector2i) -> bool:
	return _shape.is_wall(cell) and _shape.is_open(cell + Vector2i.UP)


func _stamp(canvas: CanvasItem, pieces: Array) -> void:
	for piece: Array in pieces:
		canvas.draw_texture_rect_region(_sheet, piece[0], piece[1])


# --- Onde elas ficam ------------------------------------------------------


func _plant() -> void:
	if _is_planted:
		return
	_is_planted = true
	_stands.clear()
	_tips.clear()
	# As lanças pela linha de lugares e, nela, pela coluna.
	var lines: Dictionary[int, Dictionary] = {}
	for cell: Vector2i in ChapterMap.cells_in(_room):
		if _has_rim(cell):
			_line_rim(cell, lines)
	_join_twins(lines)
	var order := lines.keys()
	order.sort()
	for y: int in order:
		var line := lines[y]
		_level(line)
		for x: int in line:
			var links := WEST * int(line.has(x - 1)) + EAST * int(line.has(x + 1))
			_raise((line[x] as Spear).foot, links)


## Verdadeiro na casa de parede que leva grade. Longe do chão o topo não tem beira.
func _has_rim(cell: Vector2i) -> bool:
	if not _shape.is_wall(cell) or _shape.depth_of(cell) > 1:
		return false
	return _shape.ledge_of(cell) == cell and not _plinths.get(cell, false)


## Põe uma lança em cada lugar do topo que encosta numa face. low são os lugares em que a quina
## do topo é a da face baixa de uma parede fina, um pouco mais para baixo.
func _line_rim(cell: Vector2i, lines: Dictionary[int, Dictionary]) -> void:
	var is_lid := _shape.is_low(cell)
	var faces := _faces_in(cell, is_lid)
	var low := 0 if is_lid else _low_in(cell)
	var rim := (_grow(faces) | low | (_lid_edge(cell) if is_lid else 0)) & ~faces
	for index: int in SPOTS * SPOTS:
		var bit := 1 << index
		if not rim & bit:
			continue
		var spot := Vector2i(index % SPOTS, index / SPOTS)
		var spear := Spear.new()
		spear.foot = Vector2(cell) * TileAtlas.TILE + (Vector2(spot) + Vector2(0.5, 0.5)) * PITCH
		if low & bit:
			spear.foot.y = cell.y * TileAtlas.TILE + TileAtlas.LOW
		spear.north = faces << SPOTS & bit != 0
		spear.south = faces >> SPOTS & bit != 0
		spear.west = (faces & ~COLUMNS[2]) << 1 & bit != 0
		spear.east = (faces & ~COLUMNS[0]) >> 1 & bit != 0
		var at := cell * SPOTS + spot
		lines.get_or_add(at.y, {})[at.x] = spear


## Os lugares dados e os que encostam neles, também na diagonal.
static func _grow(spots: int) -> int:
	var wide := spots | (spots & ~COLUMNS[2]) << 1 | (spots & ~COLUMNS[0]) >> 1
	return (wide | wide << SPOTS | wide >> SPOTS) & ALL


## Os lugares que são face da parede. O bloco baixo (is_lid) só tem a da frente.
func _faces_in(cell: Vector2i, is_lid: bool) -> int:
	var north := cell + Vector2i.UP
	var south := cell + Vector2i.DOWN
	var faces := 0
	if _shape.is_open(south):
		faces |= ROWS[1] | ROWS[2]
	if is_lid:
		return faces
	if _shape.is_open(north) and _shape.shows_back(cell):
		faces |= ROWS[0] | ROWS[1]
	if _shape.is_stub(cell):
		return faces
	for side: int in [-1, 1]:
		var beside := cell + Vector2i(side, 0)
		if _shape.is_open(beside):
			faces |= _columns_at(cell, side)
			continue
		if not _shape.is_open(south) and _shape.is_open(beside + Vector2i.DOWN):
			faces |= _columns_at(south, side) & ~ROWS[0]
		var turns := not _shape.is_open(north) and _shape.is_open(beside + Vector2i.UP)
		if turns and _shape.shows_back_beside(beside, -side):
			faces |= _columns_at(north, side) & ~ROWS[2]
	return faces


## Os lugares em que a quina do topo é a da face baixa.
func _low_in(cell: Vector2i) -> int:
	var north := cell + Vector2i.UP
	if _shape.is_open(north):
		return 0 if _shape.shows_back(cell) else ROWS[0]
	var low := 0
	for side: int in [-1, 1]:
		var beside := cell + Vector2i(side, 0)
		if _shape.is_open(beside) or not _shape.is_open(beside + Vector2i.UP):
			continue
		if not _shape.shows_back_beside(beside, -side):
			low |= _grow(_columns_at(north, side)) & ROWS[0]
	return low


## A beira da laje de um bloco baixo, do lado do chão.
func _lid_edge(cell: Vector2i) -> int:
	var edge := ROWS[0] if _shape.is_open(cell + Vector2i.UP) else 0
	if _shape.is_open(cell + Vector2i.LEFT):
		edge |= COLUMNS[0]
	if _shape.is_open(cell + Vector2i.RIGHT):
		edge |= COLUMNS[2]
	return edge


## As colunas que a face de um lado toma: uma, na parede estreita, ou duas.
func _columns_at(cell: Vector2i, side: int) -> int:
	var columns := COLUMNS[0 if side < 0 else 2]
	if _shape.width_of(cell, side) != TileAtlas.NARROW:
		columns |= COLUMNS[1]
	return columns


## Numa parede de duas casas, a beira de um lado fica a um lugar da do outro, e as duas fileiras se
## embolavam. Fica uma: a da frente ou, vista de lado, no meio.
func _join_twins(lines: Dictionary[int, Dictionary]) -> void:
	for y: int in lines:
		var line := lines[y]
		var ahead: Dictionary = lines.get(y + 1, {})
		for x: int in line.keys():
			var one: Spear = line.get(x)
			if not one:
				continue
			var south: Spear = ahead.get(x) if one.north else null
			var east: Spear = line.get(x + 1) if one.west else null
			if south and south.south:
				line.erase(x)
			elif east and east.east:
				one.foot.x += PITCH / 2.0
				line.erase(x + 1)


## Lanças vizinhas ficam na altura da mais baixa: na emenda de uma parede fina com uma grossa, as
## travessas de uma davam num degrau com as da outra.
func _level(line: Dictionary) -> void:
	var columns := line.keys()
	columns.sort()
	for way: int in [1, -1]:
		for x: int in columns:
			var one: Spear = line[x]
			var before: Spear = line.get(x - way)
			if before:
				one.foot.y = maxf(one.foot.y, before.foot.y)
		columns.reverse()


## Separa a ponta que passa por cima do chão de trás. A que passa do alto da sala não se pinta:
## cairia na borda da de cima.
func _raise(foot: Vector2, links: int) -> void:
	var place := Rect2(foot - Vector2(SIZE.x / 2.0, SIZE.y), SIZE)
	var from := Rect2(Vector2(SIZE.x * links, 0.0), SIZE)
	var row := floori(foot.y / TileAtlas.TILE)
	var over := row * TileAtlas.TILE - place.position.y
	var behind := Vector2i(floori(foot.x / TileAtlas.TILE), row - 1)
	var is_out := not _room.has_point(behind)
	if over > 0.0 and (is_out or _shape.is_open(behind)):
		var size := Vector2(SIZE.x, over)
		if not is_out:
			var tip := [Rect2(place.position, size), Rect2(from.position, size)]
			_tips.get_or_add(row, []).append(tip)
		place = place.grow_side(SIDE_TOP, -over)
		from = from.grow_side(SIDE_TOP, -over)
	_stands.append([place, from])
