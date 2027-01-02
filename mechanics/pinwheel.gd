class_name Pinwheel
extends RoomTrigger
## Cata-vento (mecanismo da ventarola, decisão de 2026-12-04): quatro pás
## de papel numa haste, o caractere "✱" do mapa. A brisa o gira devagar, e o
## sopro da ventarola (items/hand_fan.gd), depressa. Com SPIN_TIME segundos de sopro
## seguido ele dispara e trava: dois braços de ferro prendem as pás, elas perdem a cor e
## uma lâmpada fica acesa no meio. Com todos os da sala travados, as portas do cata-vento
## abrem de vez. Marcelo acionava um e não sabia se tinha feito alguma coisa
## (2026-12-26). Travado, nada mais o move. A espada, a chama e a bomba nunca o movem.

const SHEET := preload("res://art/pinwheel.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.PINWHEEL_DOOR]
## O meio da roda.
const HUB := Vector2(0.0, -30.0)
## Base sólida, só a vareta fincada no chão.
const SIZE := Vector2(12.0, 8.0)
## Segundos de sopro seguido para girar de vez.
const SPIN_TIME := 1.0
## Passo da volta por tick: rápido com o sopro e devagar só com a brisa.
const FAST := 1.5
const SLOW := 0.35
## O tick em que os braços de ferro batem nas pás, com o estalo e o brilho.
const LATCH := 6
## Alcance da luz do cata-vento travado, a da lâmpada dele.
const LAMP_REACH := 40.0

var _wind := SteadyWind.new(SPIN_TIME)
## Onde a volta está, em ticks da sequência.
var _turn := 0.0
var _lock_tick := -1000


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))


## Sopro da ventarola, a cada tick.
func blow(_direction: Vector2) -> void:
	if not held and not _wind.is_blowing():
		Sfx.play(&"pinwheel_turn", self)
	if _wind.feel() and not held:
		_lock_tick = Clock.tick
		hold()
		changed.emit()


func heart() -> Vector2:
	return global_position + HUB


## Travado, a lâmpada dele fica acesa.
func hold() -> void:
	if not held:
		Lighting.add(self, LAMP_REACH, LIGHT, 0.0, HUB)
	super()


func _physics_process(_delta: float) -> void:
	if not held:
		_turn += FAST if _wind.is_blowing() else SLOW
		queue_redraw()
		return
	var since := Clock.tick - _lock_tick
	if since <= SHEET.duration(&"locked"):
		queue_redraw()
	if since == LATCH:
		OneShot.spawn(self, TWINKLE, &"pop", heart())
		Lighting.flash(heart(), LIGHT)
		Sfx.play(&"pinwheel_lock", self)


func _draw() -> void:
	var frame := SHEET.frame(&"spin", int(_turn))
	if held:
		frame = SHEET.frame(&"locked", Clock.tick - _lock_tick)
	Footing.stand(self, SHEET, frame, 20.0)
