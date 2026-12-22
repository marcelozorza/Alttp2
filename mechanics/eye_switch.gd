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
const SHEET := preload("res://art/eye_switch.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT := Color("#7c53bd")
## Meio do olho.
const EYE := Vector2(0.0, -18.0)

var open := false

var _open_tick := -1000


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


## Nenhum golpe comum abre o olho.
func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	pass


## O osso bumerangue acertou: o olho abre.
func strike() -> void:
	if open:
		return
	open = true
	_open_tick = Clock.tick
	Lighting.add(self, 74.0, LIGHT, 0.1, EYE)
	OneShot.spawn(self, TWINKLE, &"pop", global_position + EYE)
	Sfx.play(&"switch_press")
	queue_redraw()
	opened.emit()


func _physics_process(_delta: float) -> void:
	if open and Clock.tick - _open_tick <= SHEET.duration(&"open"):
		queue_redraw()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 26.0)
	SHEET.draw(self, SHEET.frame(&"open" if open else &"closed", Clock.tick - _open_tick))
