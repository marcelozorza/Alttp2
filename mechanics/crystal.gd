class_name Crystal
extends StaticBody2D
## Cristal: interruptor de golpe. Reage a qualquer golpe, de perto ou de
## longe: espada, chama ou explosão. Cada golpe troca o estado da sala, que
## abre as barreiras azuis e fecha as laranja, ou o contrário
## (mechanics/room_mechanisms.gd).
##
## A gema gira sobre o pedestal, azul com a sala no estado apagado e laranja no
## aceso, as cores das barreiras, e ilumina o chão em volta. Um golpe que vale
## a faz clarear por FLASH_TICKS ticks.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido a cada golpe que vale.
signal struck

const SIZE := Vector2(22.0, 14.0)
## Ticks em que um golpe novo é ignorado depois de um que valeu.
const DEBOUNCE_TICKS := 10
## Ticks em que a gema fica clara depois de um golpe que vale.
const FLASH_TICKS := 6
const SHEET := preload("res://art/crystal.res")
const FLASH_MATERIAL := preload("res://util/flash.tres")
const LIGHTS := {false: Color("#3f84d8"), true: Color("#de8037")}
const LIGHT_REACH := 74.0

## Estado da sala, mostrado pela cor.
var lit := false:
	set(value):
		lit = value
		if _light:
			_light.color = LIGHTS[lit]

var _struck_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	collision_layer = Layers.SCENERY
	add_child(BoxShape.standing(SIZE))
	material = FLASH_MATERIAL
	_light = Lighting.add(self, LIGHT_REACH, LIGHTS[lit], 0.1, Vector2(0.0, -20.0))


func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if Clock.tick - _struck_tick < DEBOUNCE_TICKS:
		return
	_struck_tick = Clock.tick
	Sfx.play(&"switch_press")
	struck.emit()


func _physics_process(_delta: float) -> void:
	var left := 1.0 - float(Clock.tick - _struck_tick) / FLASH_TICKS
	set_instance_shader_parameter(&"flash", Color(1.0, 1.0, 1.0, 0.8 * maxf(left, 0.0)))
	queue_redraw()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 26.0)
	SHEET.draw(self, SHEET.frame(&"orange" if lit else &"blue", Clock.tick))
