class_name TileAtlas
## As posições de cada desenho no atlas de um tema, em casas. Todo tema usa a
## mesma ordem, a de tools/pixel/themes.py. Com um atlas só, a sala inteira
## vai para a placa de vídeo num pedido de desenho.

const TILE := float(ChapterMap.TILE)
## Lado do padrão que se repete no chão e no topo das paredes, em casas.
const PATTERN := 4

const FLOORS: Array[Vector2i] = [Vector2i(16, 0), Vector2i(4, 0), Vector2i(8, 0)]
## O chão comum cobre a sala inteira, e por isso o padrão dele é maior.
const FLOOR_PATTERNS: Array[int] = [8, 4, 4]
const CAP := Vector2i(12, 0)
const FACES: Array[Vector2i] = [Vector2i(0, 4), Vector2i(4, 4)]
const SOLID := Vector2i(4, 5)
const HOLE_FILL := Vector2i(8, 4)
const HOLE_FACE := Vector2i(12, 4)
const ABYSS := Vector2i(12, 6)
const WALL_DETAILS := Vector2i(0, 6)
const WALL_DETAIL_COUNT := 8
const DECALS := Vector2i(0, 0)
const DECAL_COUNT := 16
const EDGE_N := Vector2i(0, 8)
const EDGE_E := Vector2i(1, 8)
const EDGE_W := Vector2i(3, 8)
const EDGE_NE := Vector2i(4, 8)
const EDGE_E_LOW := Vector2i(5, 8)
const EDGE_W_LOW := Vector2i(6, 8)
const EDGE_NW := Vector2i(7, 8)
const SHADOW_N := Vector2i(8, 8)
const SHADOW_E := Vector2i(9, 8)
const SHADOW_S := Vector2i(10, 8)
const SHADOW_W := Vector2i(11, 8)
const SHADOW_NE := Vector2i(12, 8)
const SHADOW_SE := Vector2i(13, 8)
const SHADOW_SW := Vector2i(14, 8)
const SHADOW_NW := Vector2i(15, 8)
const LIPS := {
	Vector2i.UP: Vector2i(0, 9),
	Vector2i.RIGHT: Vector2i(1, 9),
	Vector2i.DOWN: Vector2i(2, 9),
	Vector2i.LEFT: Vector2i(3, 9),
}
const CARPET := Vector2i(8, 9)
## Faces de degrau, quatro casas que se repetem. A dupla tem duas de altura.
const LEDGE := Vector2i(0, 10)
const TALL_LEDGE := Vector2i(4, 10)
## Parede rachada e com tábuas: duas casas de frente, uma sozinha e o topo.
const CRACKED := Vector2i(11, 9)
const BOARDED := Vector2i(11, 10)


## Região de uma casa do atlas.
static func region(from: Vector2i) -> Rect2:
	return Rect2(Vector2(from) * TILE, Vector2(TILE, TILE))


## Desenha uma casa do atlas numa casa do mapa.
static func stamp(canvas: CanvasItem, atlas: Texture2D, from: Vector2i, cell: Vector2i) -> void:
	canvas.draw_texture_rect_region(
		atlas, Rect2(Vector2(cell) * TILE, Vector2(TILE, TILE)), region(from)
	)


## A casa do padrão que cabe nesta casa do mapa.
static func pattern(from: Vector2i, cell: Vector2i, columns := PATTERN, rows := 0) -> Vector2i:
	return from + Vector2i(posmod(cell.x, columns), posmod(cell.y, rows if rows else columns))
