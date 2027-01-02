class_name Pedestal
extends Sprite2D
## A estátua de um pedestal, que fica no lugar de um bloco solto de parede de 2x2 casas. A
## base se pinta com o chão (RoomPainter), barra como a parede e é um desenho pronto também
## vazia. A estátua é mais alta que as casas dela e fica entre os personagens, então esconde
## quem passa por trás, e abre caminho para ele (Cover).

## Do canto das casas à origem do desenho, que é o meio do degrau de baixo, e quanto a estátua
## passa por cima delas, em pixels do mundo.
const FOOT := Vector2(32.0, 34.0)
const RISE := 32.0


func _init(place: Rect2i, look: DungeonTheme, kind: int) -> void:
	var corner := ChapterMap.pixels_of(place).position
	position = corner + FOOT
	look.pedestals.apply(self, look.pedestals.frame(&"statue", kind))
	Cover.over(self, place_of(place))


## O lugar da estátua no mundo, em pixels: a fileira de trás e a metade do norte da base.
static func place_of(place: Rect2i) -> Rect2:
	var block := ChapterMap.pixels_of(place)
	return Rect2(block.position - Vector2(0.0, RISE), Vector2(block.size.x, RISE + FOOT.y))


## Pinta a base, com a origem do desenho no meio do degrau de baixo.
static func paint_base(canvas: CanvasItem, look: DungeonTheme, place: Rect2i, kind: int) -> void:
	var at := ChapterMap.pixels_of(place).position + FOOT
	look.pedestals.draw(canvas, look.pedestals.frame(&"base", kind), at)


## Pinta a face da base de cabeça para baixo, como o piso polido a mostra.
static func reflect(canvas: CanvasItem, look: DungeonTheme, one: Array, tint: Color) -> void:
	var block := ChapterMap.pixels_of(one[0])
	var foot := Vector2(block.position.x + FOOT.x, block.end.y * 2.0 - block.position.y - FOOT.y)
	var front := Rect2(Vector2(-FOOT.x, block.size.y / 2.0 - FOOT.y), block.size)
	canvas.draw_set_transform(foot, 0.0, Vector2(1.0, -1.0))
	look.pedestals.draw_part(canvas, look.pedestals.frame(&"base", one[1]), front, tint)
	canvas.draw_set_transform(Vector2.ZERO)
