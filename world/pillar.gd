class_name Pillar
extends Sprite2D
## Coluna solta no meio do chão. É mais alta que a casa dela e fica entre os
## personagens, então esconde quem passa por trás, e abre caminho para ele (Cover).
## A colisão é a da parede. Um par pode ser uma peça só, de duas casas.


func _init(cells: Rect2i, look: Texture2D) -> void:
	var place := RoomDecor.place_of_pillar(cells, look)
	texture = look
	centered = false
	position = ChapterMap.pixels_of(cells).get_center()
	offset = place.position - position
	place.size.y -= TileAtlas.TILE / 2.0
	Cover.over(self, place)
	Footing.plant(self, self, TileAtlas.TILE / 2.0)
	Footing.rest(self, place.size.x - 2.0)
