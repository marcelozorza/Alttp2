class_name TimedTorch
extends StaticBody2D
## Tocha de chão com tempo, um braseiro que a chama acende. O fogo e a luz
## dele encolhem em três tamanhos com o tempo que resta.
##
## Acesa, a tocha apaga sozinha depois de burn_time segundos. Com todas as
## tochas da sala acesas ao mesmo tempo, as portas amarelas abrem de vez
## (mechanics/room_mechanisms.gd) e as tochas ficam acesas (held). O tempo é
## curto de propósito: é preciso correr de uma tocha à outra e não gastar
## chamas à toa, porque a recarga da chama não cabe no tempo de uma tocha.
##
## A origem fica no centro da base, para a ordenação por profundidade.

signal changed

const SIZE := Vector2(20.0, 14.0)
const SHEET := preload("res://art/brazier.res")
const FLAME := preload("res://art/brazier_flame.res")
const SMOKE := preload("res://art/smoke.res")
## Sequências da chama, da maior à menor.
const FLAMES: Array[StringName] = [&"big", &"mid", &"small"]
## Altura, a partir da origem, das brasas, onde nasce a chama.
const FLAME_BASE := Vector2(0.0, -17.0)
const LIGHT := Color("#ff942a")
const LIGHT_REACH := 128.0

## Segundos acesa (pedido de Marcelo em 2026-11-14: 4 segundos).
var burn_time := 4.0
var lit := false
## Ligado quando a porta já abriu: a tocha não apaga mais.
var held := false

var _lit_tick := 0
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	_light = Lighting.add(self, 0.0, LIGHT, 0.18, FLAME_BASE)


func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if not Hit.is_fire(kind):
		return
	_lit_tick = Clock.tick
	if not lit:
		lit = true
		Sfx.play(&"fire_hit")
		changed.emit()
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if _light:
		_light.radius = LIGHT_REACH * (0.55 + 0.45 * _remaining()) if lit else 0.0
	if not lit:
		return
	queue_redraw()
	if not held and Clock.tick - _lit_tick >= GameMath.ticks(burn_time):
		lit = false
		OneShot.spawn(self, SMOKE, &"rise", global_position + FLAME_BASE)
		Sfx.play(&"ice_melt")
		changed.emit()


## Fração do tempo que ainda resta, de 1 a 0.
func _remaining() -> float:
	if held:
		return 1.0
	return clampf(1.0 - float(Clock.tick - _lit_tick) / GameMath.ticks(burn_time), 0.0, 1.0)


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 24.0)
	SHEET.draw(self, SHEET.frame(&"lit" if lit else &"cold", 0))
	if not lit:
		return
	var size := clampi(floori((1.0 - _remaining()) * 3.0), 0, 2)
	FLAME.draw(self, FLAME.frame(FLAMES[size], Clock.tick + int(position.x)), FLAME_BASE)
