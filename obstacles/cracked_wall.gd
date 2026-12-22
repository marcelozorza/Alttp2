class_name CrackedWall
extends Obstacle
## Parede rachada, feita da parede do tema da sala. Só a explosão da bomba abre
## a passagem. As rachaduras de beira clara são a marca que o jogador aprende a
## procurar.

const FALLBACK_ATLAS := preload("res://art/tiles_stone.res")

## Atlas do tema da sala, dado pelo capítulo ao criar a parede.
var atlas: Texture2D = FALLBACK_ATLAS


func _draw() -> void:
	if cleared:
		return
	_draw_shadow()
	for part: Array in _parts():
		var target: Rect2 = part[1]
		target.position += _shake_offset()
		draw_texture_rect_region(atlas, target, part[0])


## A parede se parte em pedaços dela mesma.
func _clear() -> void:
	super()
	var shatter := Shatter.new()
	for part: Array in _parts():
		shatter.add(_texture(), part[0], part[1], size / 2.0)
	add_child(shatter)


func _texture() -> Texture2D:
	return atlas


## Linha do atlas com os desenhos deste tipo de parede.
func _row() -> Vector2i:
	return TileAtlas.CRACKED


## Pedaços do desenho, cada um com a região da textura e onde ela vai: duas
## casas juntas de frente, uma sozinha, ou o topo nas casas de trás.
func _parts() -> Array[Array]:
	var parts: Array[Array] = []
	var tiles := Vector2i(size / TileAtlas.TILE)
	for y: int in tiles.y:
		for x: int in tiles.x:
			var from := 2
			if y < tiles.y - 1:
				from = 3
			elif tiles.x > 1:
				from = x % 2
			parts.append(
				[
					TileAtlas.region(_row() + Vector2i(from, 0)),
					Rect2(Vector2(x, y) * TileAtlas.TILE, Vector2.ONE * TileAtlas.TILE)
				]
			)
	return parts
