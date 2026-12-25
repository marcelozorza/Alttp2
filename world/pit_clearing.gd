class_name PitClearing
extends Loops
## A abertura nas nuvens por onde se vê o andar de baixo: um buraco que leva a ele, solto no
## meio de um vão maior. O chão de lá é do PitCanvas, e aqui vão a orla de nuvem em volta e a
## distância, que o escurece.
##
## A folha (tools/pixel/pits.py) é a de um lugar de SHEET casas. Cada casa leva a fatia dela,
## e a das pontas traz junto a orla, que passa MARGIN pixels da beira.

const SHEET := Vector2i(6, 4)
const MARGIN := 42.0 * ArtTexture.PIXEL

## Os lugares abertos, em casas.
var places: Array[Rect2i] = []


static func over(frames: SpriteSheet, some: Array[Rect2i]) -> PitClearing:
	var clearing := PitClearing.new()
	clearing.sheet = frames
	clearing.clip = frames.clips.keys()[0]
	clearing.places = some
	return clearing


func _draw() -> void:
	var index := sheet.frame(clip, Clock.tick % sheet.duration(clip))
	for place: Rect2i in places:
		for cell: Vector2i in ChapterMap.cells_in(Rect2i(Vector2i.ZERO, place.size)):
			var from := Vector2i(
				_slice(cell.x, place.size.x, SHEET.x), _slice(cell.y, place.size.y, SHEET.y)
			)
			var part := Rect2(ChapterMap.pixels_of(Rect2i(from, Vector2i.ONE)))
			part = part.grow_individual(
				MARGIN if cell.x == 0 else 0.0,
				MARGIN if cell.y == 0 else 0.0,
				MARGIN if cell.x == place.size.x - 1 else 0.0,
				MARGIN if cell.y == place.size.y - 1 else 0.0
			)
			draw_set_transform(Vector2(place.position + cell - from) * TileAtlas.TILE)
			sheet.draw_part(self, index, part)


## A fatia de uma casa entre count: a primeira e a última são as pontas da folha, e as outras
## se seguem no meio.
static func _slice(at: int, count: int, last: int) -> int:
	if at == 0:
		return 0
	return last - 1 if at == count - 1 else 1 + (at - 1) % (last - 2)
