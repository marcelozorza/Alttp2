class_name Pinwheel
extends StaticBody2D
## Cata-vento (mecanismo da ventarola, decisão de 2026-12-04): quatro pás
## coloridas numa vareta, o caractere "✱" do mapa. Gira enquanto recebe o
## sopro da ventarola (items/hand_fan.gd). Com SPIN_TIME segundos de sopro
## seguido, fica girando de vez, e com todos os cata-ventos da sala girando,
## as portas do cata-vento abrem de vez (mechanics/room_mechanisms.gd). A
## espada, a chama e a bomba não o movem.
##
## A origem fica no centro da base, para a ordenação por profundidade.

## Emitido quando o cata-vento passa a girar de vez.
signal spun

const FRAMES: Array[Texture2D] = [
	preload("res://art/pinwheel_1.svg"),
	preload("res://art/pinwheel_2.svg"),
]
## Base sólida, só a vareta fincada no chão.
const SIZE := Vector2(12.0, 8.0)
## Segundos de sopro seguido para girar de vez.
const SPIN_TIME := 1.0
## Ticks de cada quadro: rápido com o sopro e devagar depois, só com a brisa.
const FAST_TICKS := 3
const SLOW_TICKS := 10

## Ligado quando o cata-vento já girou o bastante: não para mais.
var spinning := false

var _blow_ticks := 0
var _last_blow_tick := -1000


func _ready() -> void:
	collision_layer = Layers.SCENERY
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = Vector2(0.0, -SIZE.y / 2.0)
	add_child(shape)


## Sopro da ventarola, uma vez por tick. Conta só o sopro seguido.
func blow(_direction: Vector2) -> void:
	if _last_blow_tick == Clock.tick:
		return
	if Clock.tick - _last_blow_tick > 1:
		_blow_ticks = 0
	_last_blow_tick = Clock.tick
	_blow_ticks += 1
	if not spinning and _blow_ticks >= GameMath.ticks(SPIN_TIME):
		spinning = true
		Sfx.play(&"switch_press")
		spun.emit()


func _physics_process(_delta: float) -> void:
	if spinning or _is_blown():
		queue_redraw()


func _is_blown() -> bool:
	return Clock.tick - _last_blow_tick <= 1


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 16.0)
	var frame := 0
	if _is_blown():
		frame = posmod(floori(float(Clock.tick) / FAST_TICKS), 2)
	elif spinning:
		frame = posmod(floori(float(Clock.tick) / SLOW_TICKS), 2)
	var texture := FRAMES[frame]
	var art_size := texture.get_size()
	draw_texture(texture, Vector2(-floorf(art_size.x / 2.0), -art_size.y + 1.0))
