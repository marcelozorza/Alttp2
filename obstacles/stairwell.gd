class_name Stairwell
extends StaticBody2D
## Uma ponta de uma escada entre andares: um vão na parede do norte, com degraus que
## sobem ou que descem (2026-12-24).
##
## O vão é sólido, como a parede. O Giorgino passa por ele quando anda para o norte
## contra os degraus, e quem percebe é world/chapter/stairwells.gd. A origem fica no
## canto superior esquerdo.

const FRAME := Color("120d18")
const STEPS := 4
const HIGH := Color("f4e6c4")
const LOW := Color("2a2436")

## Tamanho em pixels.
var size := Vector2(64.0, 32.0)
## Leva para cima ou para baixo.
var goes_up := true


func _ready() -> void:
	add_child(BoxShape.make(size, size / 2.0))


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), FRAME)
	var inner := Rect2(4.0, 2.0, size.x - 8.0, size.y - 2.0)
	for step: int in STEPS:
		var far := float(STEPS - 1 - step) / (STEPS - 1)
		var tone := LOW.lerp(HIGH, far if goes_up else 1.0 - far)
		var top := inner.position.y + inner.size.y * step / STEPS
		draw_rect(Rect2(inner.position.x, top, inner.size.x, inner.size.y / STEPS), tone)
		draw_rect(Rect2(inner.position.x, top, inner.size.x, 2.0), tone.lightened(0.25))
