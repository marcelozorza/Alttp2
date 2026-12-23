class_name TileAtlas
## As posições de cada desenho no atlas de um tema, em casas. Todo tema usa a
## mesma ordem, a de tools/pixel/themes.py. Com um atlas só, a sala inteira
## vai para a placa de vídeo num pedido de desenho.

const TILE := float(ChapterMap.TILE)
## Lado do padrão que se repete no chão e no topo das paredes, em casas.
const PATTERN := 4
## Chão comum, alto e mais alto, e o tamanho do padrão de cada um. O do comum
## é um pouco maior que a sala, então nada se repete dentro dela e a sala ao
## lado mostra outro pedaço, sem emenda.
const FLOORS: Array[Vector2i] = [Vector2i(0, 12), Vector2i(0, 24), Vector2i(12, 24)]
const FLOOR_PATTERNS: Array[Vector2i] = [Vector2i(22, 12), Vector2i(12, 12), Vector2i(12, 12)]
const CAP := Vector2i(12, 0)
const FACES: Array[Vector2i] = [Vector2i(0, 4), Vector2i(4, 4)]
## O breu que toma aos poucos o topo de uma parede grossa: 16 peças, cada uma
## no encontro de quatro casas (tools/pixel/masonry.py, gloom_pieces).
const GLOOM := Vector2i(8, 4)
## A parede dos buracos, quatro casas que se repetem: a que some numa casa só e
## a que desce duas.
const HOLE_FACE := Vector2i(12, 4)
const DEEP_FACE := Vector2i(12, 5)
## Um enfeite para cada casa de cada face, na ordem delas.
const WALL_DETAILS := Vector2i(0, 6)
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
## A coluna da parede e o topo dela, um em cada quina da casa.
const PIER := Vector2i(4, 0)
const POST := Vector2i(5, 0)
## As peças do centro da sala, duas por tema.
const EMBLEMS: Array[Vector2i] = [Vector2i(16, 0), Vector2i(16, 4)]
## Moldura do chão, em quartos de casa: a tira de cima e a de baixo dividem uma
## linha, as dos lados dividem outra, e cada quina ocupa um quarto.
const FRAME_ALONG := Vector2i(16, 8)
const FRAME_DOWN := Vector2i(16, 9)
const FRAME_INNER := Vector2i(20, 8)
const FRAME_OUTER := Vector2i(20, 9)
## Faces de degrau, quatro casas que se repetem. A dupla tem duas de altura.
const LEDGE := Vector2i(0, 10)
const TALL_LEDGE := Vector2i(4, 10)


## Região de uma casa do atlas.
static func region(from: Vector2i) -> Rect2:
	return Rect2(Vector2(from) * TILE, Vector2(TILE, TILE))


## Desenha uma casa do atlas numa casa do mapa.
static func stamp(canvas: CanvasItem, atlas: Texture2D, from: Vector2i, cell: Vector2i) -> void:
	stamp_at(canvas, atlas, from, Vector2(cell) * TILE)


## Desenha uma casa do atlas com o canto num ponto qualquer do mundo.
static func stamp_at(canvas: CanvasItem, atlas: Texture2D, from: Vector2i, corner: Vector2) -> void:
	canvas.draw_texture_rect_region(atlas, Rect2(corner, Vector2(TILE, TILE)), region(from))


## Desenha só um quarto da casa. side aponta para a quina dele: (-1, -1) é a de
## cima e da esquerda. source é o quarto do desenho, quando não é o mesmo.
static func stamp_quarter(
	canvas: CanvasItem,
	atlas: Texture2D,
	from: Vector2i,
	cell: Vector2i,
	side: Vector2i,
	source := Vector2i.ZERO,
	tint := Color.WHITE
) -> void:
	var half := Vector2(TILE, TILE) / 2.0
	var corner := Vector2((source if source else side).maxi(0)) * half
	canvas.draw_texture_rect_region(
		atlas,
		Rect2(Vector2(cell) * TILE + Vector2(side.maxi(0)) * half, half),
		Rect2(Vector2(from) * TILE + corner, half),
		tint
	)


## A casa do padrão que cabe nesta casa do mapa.
static func pattern(from: Vector2i, cell: Vector2i, size := Vector2i(PATTERN, PATTERN)) -> Vector2i:
	return from + Vector2i(posmod(cell.x, size.x), posmod(cell.y, size.y))
