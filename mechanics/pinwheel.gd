class_name Pinwheel
extends RoomTrigger
## Cata-vento (mecanismo da ventarola, decisão de 2026-12-04): quatro pás
## coloridas numa vareta, o caractere "✱" do mapa. Gira enquanto recebe o
## sopro da ventarola (items/hand_fan.gd). Com SPIN_TIME segundos de sopro
## seguido, fica girando de vez, e com todos os cata-ventos da sala girando,
## as portas do cata-vento abrem de vez. A espada, a chama e a bomba não o
## movem.

const SHEET := preload("res://art/pinwheel.res")
## Base sólida, só a vareta fincada no chão.
const SIZE := Vector2(12.0, 8.0)
## Segundos de sopro seguido para girar de vez.
const SPIN_TIME := 1.0
## Passo da volta por tick: rápido com o sopro e devagar depois, só com a brisa.
const FAST := 1.5
const SLOW := 0.35

var _blow_ticks := 0
var _last_blow_tick := -1000
## Onde a volta está, em ticks da sequência.
var _turn := 0.0


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


## Sopro da ventarola, uma vez por tick. Conta só o sopro seguido.
func blow(_direction: Vector2) -> void:
	if _last_blow_tick == Clock.tick:
		return
	if Clock.tick - _last_blow_tick > 1:
		_blow_ticks = 0
	_last_blow_tick = Clock.tick
	_blow_ticks += 1
	if not held and _blow_ticks >= GameMath.ticks(SPIN_TIME):
		hold()
		Sfx.play(&"switch_press")
		changed.emit()


func _physics_process(_delta: float) -> void:
	var blown := Clock.tick - _last_blow_tick <= 1
	if not held and not blown:
		return
	_turn += FAST if blown else SLOW
	queue_redraw()


func _draw() -> void:
	Footing.stand(self, SHEET, SHEET.frame(&"spin", int(_turn)), 18.0)
