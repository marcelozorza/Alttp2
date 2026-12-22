class_name RailView
extends Node2D
## Trilho do bloco pesado: um canal rebaixado com borda de ferro. O bloco só
## tomba dentro dele (objects/heavy_block.gd). O fundo é transparente e
## escurece o chão de qualquer tema. Fica por baixo dos interruptores e dos
## objetos. A ideia foi aprovada por Marcelo numa prévia em 2026-11-12.

const SHEET := preload("res://art/rail.res")
## Vizinhos na ordem dos bits do quadro: cima, direita, baixo e esquerda.
const SIDES: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]

## Casas do trilho, as chaves de um dicionário de Vector2i.
var cells := {}


func _draw() -> void:
	for cell: Vector2i in cells:
		var mask := 0
		for bit: int in SIDES.size():
			if cells.has(cell + SIDES[bit]):
				mask |= 1 << bit
		SHEET.draw(self, mask, Vector2(cell * ChapterMap.TILE))
