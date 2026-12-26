class_name RoomCorners
extends RefCounted
## O que o tempo e o dono da casa juntam nos cantos de dentro de uma sala: teia, neve,
## cortina, corrente. É só desenho, sem colisão, e nem todo canto leva.
##
## Um canto é a casa livre com parede em dois lados que se encontram, e a peça se prende na
## quina do chão. Cada tema tem as suas (DungeonTheme.corners), com um desenho para cada canto
## e cada largura da parede do lado (tools/pixel/corners.py). Entra a da vez (PieceTurns), e ela
## fica de fora onde taparia uma tocha, uma janela, um portão ou outra coisa da sala.

const SIDES: Array[Vector2i] = [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]
## De cada cem cantos, quantos levam uma peça, e os sais dos sorteios.
const DRESSED := 58
const CHANCE_SALT := 31
const KIND_SALT := 32
## As que só se prendem na parede e podem ficar por cima de um buraco. As outras põem alguma
## coisa no chão do canto.
const HUNG: Array[StringName] = [
	&"web", &"drape", &"roses", &"chain", &"leash", &"laurel", &"garland", &"brace"
]
## Do canto ao meio da coluna que fica encostada nele, no máximo, em pixels do mundo.
const PIER_REACH := 24.0
## Duas quinas a menos disto uma da outra, dos dois lados de uma parede fina, levam uma peça só.
const APART := 2.0 * TileAtlas.TILE
## O que a aba das chaves (ui/hud.gd) cobre no alto da sala, a partir do canto dela.
const KEYS := Rect2(0.0, -8.0, 68.0, 36.0)

var pieces: Array[Piece] = []

var _map: ChapterMap
var _shape: WallShape
var _look: DungeonTheme


## Uma peça posta: qual, a casa e o lado dela em que fica o canto, o quadro, a quina do chão
## em que ela se prende e o lugar que ela ocupa, em pixels do mundo.
class Piece:
	var kind: StringName
	var cell: Vector2i
	var side: Vector2i
	var frame: int
	var spot: Vector2
	var place: Rect2


## taken são os lugares da parede que já têm dono, em pixels do mundo. Os das peças entram
## nele também.
func _init(map: ChapterMap, shape: WallShape, decor: RoomDecor, taken: Array[Rect2]) -> void:
	_map = map
	_shape = shape
	_look = decor.look
	var keys := Rect2(KEYS.position + Vector2(decor.area.position) * TileAtlas.TILE, KEYS.size)
	for cell: Vector2i in ChapterMap.cells_in(decor.area):
		# Quase todas as casas ficam de fora já aqui, longe das paredes dos lados.
		if not (map.is_wall(cell + Vector2i.LEFT) or map.is_wall(cell + Vector2i.RIGHT)):
			continue
		if not (map.is_clear(cell) or map.is_pit(cell)):
			continue
		for side: Vector2i in SIDES:
			if _is_corner(cell, side) and CellLot.chance(cell + side, CHANCE_SALT) < DRESSED:
				_dress(cell, side, decor, taken, keys)


## Pinta as peças, cada uma a partir da quina dela. A parede do sul esconde a face enquanto
## uma rachada está de pé no trecho dela, e o que se prende ali só aparece depois.
func paint(canvas: CanvasItem) -> void:
	for piece: Piece in pieces:
		if _has_back(piece.cell, piece.side) or not piece.kind in HUNG:
			_look.corner_sheet.draw(canvas, piece.frame, piece.spot)


## Pinta de cabeça para baixo as que estão presas na parede do norte, a única que o piso que
## brilha reflete.
func reflect(canvas: CanvasItem, tint: Color) -> void:
	for piece: Piece in pieces:
		if piece.side.y < 0 and piece.kind in HUNG:
			canvas.draw_set_transform(piece.spot, 0.0, Vector2(1.0, -1.0))
			_look.corner_sheet.draw(canvas, piece.frame, Vector2.ZERO, false, tint)


## Verdadeiro onde duas paredes se encontram desse lado da casa. A rachada, a que tem uma
## escada e a do sul que só mostra a beira não servem, nem o canto do lado de um portão, que se
## inclina para ele, nem o que o arco de uma escada da sala de baixo cobre.
func _is_corner(cell: Vector2i, side: Vector2i) -> bool:
	for step: Vector2i in [Vector2i(side.x, 0), Vector2i(0, side.y), side]:
		if not _map.is_wall(cell + step):
			return false
	var around := ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i.ONE * 3))
	if not _has_back(cell, side) or around.any(_map.is_locked):
		return false
	var below := ChapterMap.cells_in(Rect2i(cell + side + Vector2i(-1, 1), Vector2i(3, 1)))
	return side.y < 0 or not below.any(_has_stairs)


func _has_stairs(cell: Vector2i) -> bool:
	return MapLegend.STAIRWELLS.contains(_map.tile(cell))


## Verdadeiro se a parede do norte ou do sul de um canto mostra nele a face de dentro inteira. A
## do norte mostra sempre.
func _has_back(cell: Vector2i, side: Vector2i) -> bool:
	return side.y < 0 or _shape.shows_back_beside(cell + Vector2i.DOWN, side.x)


## Põe no canto a primeira peça que cabe nele e no limite das pequenas (PieceTurns.fresh).
func _dress(
	cell: Vector2i, side: Vector2i, decor: RoomDecor, taken: Array[Rect2], keys: Rect2
) -> void:
	var spot := Vector2(cell + (side + Vector2i.ONE) / 2) * TileAtlas.TILE
	if pieces.any(func(one: Piece) -> bool: return one.spot.distance_to(spot) < APART):
		return
	var has_floor := _has_floor(cell, decor.ground)
	for kind: StringName in _choices(cell + side, spot):
		var clip := _clip_for(kind, cell, side, spot, decor.piers)
		if not (has_floor or kind in HUNG) or not _look.corner_sheet.clips.has(clip):
			continue
		var piece := Piece.new()
		piece.kind = kind
		piece.cell = cell
		piece.side = side
		piece.frame = _look.corner_sheet.frame(clip, 0)
		piece.spot = spot
		piece.place = _look.corner_sheet.bounds(piece.frame)
		piece.place.position += spot
		if piece.place.intersects(keys) or taken.any(piece.place.intersects):
			continue
		# Do meio da peça, porque cada canto a puxa para um lado.
		var middle := piece.place.get_center() / TileAtlas.TILE
		if _look.turns.fresh([kind], middle).is_empty():
			continue
		pieces.append(piece)
		_look.turns.take(kind, middle)
		taken.append(piece.place)
		if not kind in HUNG:
			decor.ground.take([cell])
		return


## As peças do tema na ordem em que se tentam num canto: a da vez primeiro. Entre as que nunca
## saíram, vale o sorteio.
func _choices(lot: Vector2i, spot: Vector2) -> Array:
	var count := _look.corners.size()
	var first := CellLot.pick(lot, KIND_SALT, count)
	var kinds := _look.corners.slice(first) + _look.corners.slice(0, first)
	var turn := _look.turns.order(kinds, spot / TileAtlas.TILE)
	return turn.map(func(i: int) -> StringName: return kinds[i])


## Verdadeiro no chão livre, sem nada posto nem a peça do centro da sala.
func _has_floor(cell: Vector2i, ground: RoomFloor) -> bool:
	if not ground.is_open(Rect2i(cell, Vector2i.ONE)):
		return false
	return not ground.emblems.any(func(one: RoomFloor.Emblem) -> bool: return one.covers(cell))


## O desenho certo: o canto, a parede do lado estreita e, nas peças que mudam com ela, a
## coluna encostada nele.
func _clip_for(
	kind: StringName, cell: Vector2i, side: Vector2i, spot: Vector2, piers: Array[Vector2]
) -> StringName:
	var clip := "%s_%s%s" % [kind, "n" if side.y < 0 else "s", "w" if side.x < 0 else "e"]
	if _shape.width_of(cell + Vector2i(side.x, 0), -side.x) < TileAtlas.WIDE:
		clip += "_narrow"
	if not _look.corner_sheet.clips.has(StringName(clip + "_pier")):
		return StringName(clip)
	var foot := Vector2(TileAtlas.TILE / 2.0, TileAtlas.TILE)
	var has_pier := piers.any(
		func(corner: Vector2) -> bool: return (corner + foot).distance_to(spot) < PIER_REACH
	)
	return StringName(clip + "_pier" if has_pier else clip)
