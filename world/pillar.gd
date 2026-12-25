class_name Pillar
extends Sprite2D
## Coluna solta no meio do chão. É mais alta que a casa dela e fica entre os
## personagens, então esconde quem passa por trás, e abre caminho para ele (Cover).
## A colisão é a da parede.


func _init(cell: Vector2i, look: Texture2D) -> void:
	var place := RoomDecor.place_of_pillar(cell, look)
	texture = look
	centered = false
	position = ChapterMap.center_of(cell)
	offset = place.position - position
	place.size.y -= TileAtlas.TILE / 2.0
	Cover.over(self, place)
	Footing.plant(self, self, TileAtlas.TILE / 2.0)
	Footing.rest(self, TileAtlas.TILE - 2.0)
