class_name Pillar
extends Sprite2D
## Coluna solta no meio do chão. É mais alta que a casa dela e fica entre os
## personagens, então esconde quem passa por trás. Com alguém ali, fica quase
## transparente, para nenhum inimigo sumir da vista. A colisão é a da parede.

const COVERED_ALPHA := 0.4
const FADE_TIME := 0.15

## A parte que passa por cima da casa de trás, em pixels do mundo.
var _cover: Rect2
var _goal := 1.0
var _fade: Tween


func _init(cell: Vector2i, look: Texture2D) -> void:
	var place := RoomDecor.place_of_pillar(cell, look)
	texture = look
	centered = false
	position = ChapterMap.center_of(cell)
	offset = place.position - position
	_cover = Rect2(place.position, Vector2(place.size.x, place.size.y - TileAtlas.TILE / 2.0))
	Mirror.reflect(self, self, TileAtlas.TILE / 2.0)


## Abre caminho para quem está atrás dela.
func make_way(bodies: Array[Rect2]) -> void:
	var goal := 1.0
	for body: Rect2 in bodies:
		if body.end.y < position.y and _cover.intersects(body):
			goal = COVERED_ALPHA
			break
	if goal == _goal:
		return
	_goal = goal
	if _fade:
		_fade.kill()
	_fade = create_tween()
	_fade.tween_property(self, "modulate:a", goal, FADE_TIME)
