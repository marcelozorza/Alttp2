class_name Stairway
extends Node2D
## Escadaria: um lance de degraus na face de um chão alto, visto de frente, que se
## sobe e desce andando, sem a mola (2026-12-24).
##
## Tem a altura da face em que está: uma casa ao lado do degrau comum e duas ao lado
## do degrau duplo. É só desenho, porque as casas dela são chão. A origem fica no
## canto superior esquerdo.

## Altura de cada degrau, em pixels, e o tom da quina e da sombra dele.
const TREAD := 8.0
const EDGE := Color(1.0, 1.0, 1.0, 0.34)
const RISER := Color(0.0, 0.0, 0.0, 0.30)

## Tamanho em pixels.
var size := Vector2(64.0, 32.0)
## Atlas do tema da sala.
var atlas: Texture2D


func _draw() -> void:
	var from := Rect2(Vector2(TileAtlas.LEDGE) * TileAtlas.TILE, Vector2.ONE * TileAtlas.TILE)
	for y: int in int(size.y / TileAtlas.TILE):
		for x: int in int(size.x / TileAtlas.TILE):
			var source := from
			source.position.x += x % TileAtlas.PATTERN * TileAtlas.TILE
			var corner := Vector2(x, y) * TileAtlas.TILE
			draw_texture_rect_region(atlas, Rect2(corner, from.size), source)
	for step: int in int(size.y / TREAD):
		var top := step * TREAD
		draw_rect(Rect2(0.0, top, size.x, 2.0), EDGE)
		draw_rect(Rect2(0.0, top + TREAD - 3.0, size.x, 3.0), RISER)
