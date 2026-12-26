class_name Puddle
extends Node2D
## A poça que o gelo derretido deixa no chão (obstacles/ice_block.gd): uma só, do tamanho que
## ele tinha. É só desenho, e fica embaixo de quem a põe.

const LOOK := preload("res://obstacles/puddle.tres")
## Níveis de água entre cheia e seca.
const STEPS := 14.0

## Quanta água há, de 0, seca, a 1.
var fill := 0.0:
	set(value):
		fill = ceilf(clampf(value, 0.0, 1.0) * STEPS) / STEPS
		visible = fill > 0.0
		set_instance_shader_parameter(&"fill", fill)

var _size: Vector2


func _init(size: Vector2) -> void:
	_size = size
	fill = 0.0
	show_behind_parent = true


func _ready() -> void:
	material = LOOK
	set_instance_shader_parameter(&"area", _size * ArtTexture.DENSITY)
	var lot := CellLot.chance(ChapterMap.cell_of(global_position), 7)
	set_instance_shader_parameter(&"seed", float(lot))


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, _size), Color.WHITE)
