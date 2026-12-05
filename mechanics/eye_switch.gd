class_name EyeSwitch
extends StaticBody2D
## Olho de pedra: interruptor que só o osso bumerangue aciona (2026-12-04).
## Espada, chama e explosão não fazem nada. Acertado, o olho abre e fica
## aberto, e com todos os olhos da sala abertos as portas do olho abrem de vez
## (mechanics/room_mechanisms.gd).
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido quando o olho abre.
signal opened

const SIZE := Vector2(22.0, 14.0)
const CLOSED_TEXTURE := preload("res://art/eye_switch.svg")
const OPEN_TEXTURE := preload("res://art/eye_switch_open.svg")

var open := false


func _ready() -> void:
	collision_layer = Layers.SCENERY
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = Vector2(0.0, -SIZE.y / 2.0)
	add_child(shape)


## Nenhum golpe comum abre o olho.
func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	pass


## O osso bumerangue acertou: o olho abre.
func strike() -> void:
	if open:
		return
	open = true
	Sfx.play(&"switch_press")
	queue_redraw()
	opened.emit()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 24.0)
	var texture := OPEN_TEXTURE if open else CLOSED_TEXTURE
	draw_texture(texture, Vector2(-texture.get_width() / 2.0, -texture.get_height()))
