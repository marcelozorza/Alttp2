class_name Pinwheel
extends RoomTrigger
## Cata-vento (mecanismo da ventarola, decisão de 2026-12-04): quatro pás
## coloridas numa vareta, o caractere "✱" do mapa. Gira enquanto recebe o
## sopro da ventarola (items/hand_fan.gd). Com SPIN_TIME segundos de sopro
## seguido, fica girando de vez, e com todos os cata-ventos da sala girando,
## as portas do cata-vento abrem de vez. O que já gira de vez tem o meio aceso.
## A espada, a chama e a bomba não o movem.

const SHEET := preload("res://art/pinwheel.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.PINWHEEL_DOOR]
## O meio da roda.
const HUB := Vector2(0.0, -25.0)
## Base sólida, só a vareta fincada no chão.
const SIZE := Vector2(12.0, 8.0)
## Segundos de sopro seguido para girar de vez.
const SPIN_TIME := 1.0
## Passo da volta por tick: rápido com o sopro e devagar depois, só com a brisa.
const FAST := 1.5
const SLOW := 0.35

var _wind := SteadyWind.new(SPIN_TIME)
## Onde a volta está, em ticks da sequência.
var _turn := 0.0


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


## Sopro da ventarola, a cada tick.
func blow(_direction: Vector2) -> void:
	if not held and not _wind.is_blowing():
		Sfx.play(&"pinwheel_turn", self)
	if _wind.feel() and not held:
		hold()
		OneShot.spawn(self, TWINKLE, &"pop", heart())
		Lighting.flash(heart(), LIGHT)
		Sfx.play(&"pinwheel_lock", self)
		changed.emit()


func heart() -> Vector2:
	return global_position + HUB


## Girando de vez, ele brilha.
func hold() -> void:
	if not held:
		Lighting.add(self, 62.0, LIGHT, 0.0, HUB)
	super()


func _physics_process(_delta: float) -> void:
	if not held and not _wind.is_blowing():
		return
	_turn += FAST if _wind.is_blowing() else SLOW
	queue_redraw()


func _draw() -> void:
	Footing.stand(self, SHEET, SHEET.frame(&"spin", int(_turn)), 18.0)
