class_name Crystal
extends StaticBody2D
## Cristal: interruptor de golpe. Reage a qualquer golpe, de perto ou de
## longe: espada, chama ou explosão. Cada golpe troca o estado da sala, que
## abre as barreiras azuis e fecha as laranja, ou o contrário
## (mechanics/room_mechanisms.gd).
##
## Arte de tools/art/gba_mecanismos.py: a gema lapidada de pé no pedestal de
## pedra, azul com a sala no estado apagado e laranja no aceso, as cores das
## barreiras. Logo depois de um golpe que vale, a gema clareia um tom por
## FLASH_TICKS ticks.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido a cada golpe que vale.
signal struck

const SIZE := Vector2(22.0, 14.0)
## Ticks em que um golpe novo é ignorado depois de um que valeu.
const DEBOUNCE_TICKS := 10
## Ticks em que a gema fica clara depois de um golpe que vale.
const FLASH_TICKS := 6
const TEXTURE := preload("res://art/crystal.svg")
const LIT_TEXTURE := preload("res://art/crystal_lit.svg")
const FLASH_TEXTURE := preload("res://art/crystal_flash.svg")
const LIT_FLASH_TEXTURE := preload("res://art/crystal_lit_flash.svg")

## Estado da sala, mostrado pela cor.
var lit := false:
	set(value):
		lit = value
		queue_redraw()

var _struck_tick := -1000


func _ready() -> void:
	collision_layer = Layers.SCENERY
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = Vector2(0.0, -SIZE.y / 2.0)
	add_child(shape)


func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	if Clock.tick - _struck_tick < DEBOUNCE_TICKS:
		return
	_struck_tick = Clock.tick
	Sfx.play(&"switch_press")
	struck.emit()
	queue_redraw()


## Só redesenha enquanto a gema clareia depois da batida; a regra não passa
## por aqui.
func _physics_process(_delta: float) -> void:
	if Clock.tick - _struck_tick <= FLASH_TICKS:
		queue_redraw()


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 24.0)
	var flash := Clock.tick - _struck_tick < FLASH_TICKS
	var texture := LIT_TEXTURE if lit else TEXTURE
	if flash:
		texture = LIT_FLASH_TEXTURE if lit else FLASH_TEXTURE
	draw_texture(texture, Vector2(-texture.get_width() / 2.0, -texture.get_height()))
