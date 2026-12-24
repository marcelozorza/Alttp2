class_name FencePost
extends Node2D
## Uma estaca da grade (obstacles/switch_door.gd): a coluna de ferro que sobe do chão com a
## cabeça do que a abre. É um objeto de pé, na camada dos personagens, que passam pela
## frente e por trás dela. A origem fica no meio da base.

const SHEET := preload("res://art/fence.res")
## Largura da sombra no chão.
const SHADOW := 14.0
## O quadro de quem está toda no chão, onde a grade desenha a ponta dela.
const BURIED := -1

var _index := BURIED
var _shift := Vector2.ZERO


func _init() -> void:
	material = Lighting.BODY


## Mostra um quadro de SHEET, ou BURIED. shift é o tremor do golpe errado.
func pose(index: int, shift: Vector2) -> void:
	if index == _index and shift == _shift:
		return
	_index = index
	_shift = shift
	queue_redraw()


func _draw() -> void:
	if _index == BURIED:
		Footing.leave(self)
	else:
		Footing.stand(self, SHEET, _index, SHADOW, _shift)
