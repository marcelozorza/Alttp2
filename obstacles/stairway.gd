class_name Stairway
extends Node2D
## Escadaria: um lance de degraus na face de um chão alto, visto de frente, que se
## sobe e desce andando, sem a mola (2026-12-24).
##
## Tem a altura da face em que está: uma casa ao lado do degrau comum e duas ao lado
## do degrau duplo. A largura é livre, a partir de duas casas, com uma guarda de pedra em
## cada ponta. É só desenho, porque as casas dela são chão. A origem fica no canto superior
## esquerdo.

## A coluna da ponta do leste no atlas. As do meio são a 1 e a 2, que se revezam.
const LAST := 3

## Tamanho em pixels.
var size := Vector2(64.0, 32.0)
## Atlas do tema da sala.
var atlas: Texture2D


func _draw() -> void:
	var tiles := Vector2i(size / TileAtlas.TILE)
	var from := TileAtlas.STAIRS if tiles.y == 1 else TileAtlas.TALL_STAIRS
	for x: int in tiles.x:
		var column := 0
		if x > 0:
			column = LAST if x == tiles.x - 1 else 1 + (x - 1) % 2
		for y: int in tiles.y:
			TileAtlas.stamp(self, atlas, from + Vector2i(column, y), Vector2i(x, y))
