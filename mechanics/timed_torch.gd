class_name TimedTorch
extends StaticBody2D
## Tocha de chão com tempo, um braseiro que a chama acende. Arte de
## tools/art/gba_mecanismos.py: a tigela de ferro no pé de pedra, com as
## brasas acesas, e a chama por cima, que encolhe em três tamanhos com o tempo
## que resta e pisca entre dois quadros.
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
const TEXTURE := preload("res://art/timed_brazier.svg")
const LIT_TEXTURE := preload("res://art/timed_brazier_lit.svg")
## Quadros da chama, do maior ao menor, dois de cada tamanho.
const FLAMES: Array[Array] = [
	[preload("res://art/timed_flame_big_1.svg"), preload("res://art/timed_flame_big_2.svg")],
	[preload("res://art/timed_flame_mid_1.svg"), preload("res://art/timed_flame_mid_2.svg")],
	[preload("res://art/timed_flame_small_1.svg"), preload("res://art/timed_flame_small_2.svg")],
]
## Altura, a partir da origem, do fundo da tigela, onde nasce a chama.
const FLAME_BASE := -14.0

## Segundos acesa (pedido de Marcelo em 2026-11-14: 4 segundos).
var burn_time := 4.0
var lit := false
## Ligado quando a porta já abriu: a tocha não apaga mais.
var held := false

var _lit_tick := 0


func _ready() -> void:
	collision_layer = Layers.SCENERY
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	shape.position = Vector2(0.0, -SIZE.y / 2.0)
	add_child(shape)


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
	if not lit:
		return
	queue_redraw()
	if not held and Clock.tick - _lit_tick >= GameMath.ticks(burn_time):
		lit = false
		Sfx.play(&"ice_melt")
		changed.emit()


## Fração do tempo que ainda resta, de 1 a 0.
func _remaining() -> float:
	if held:
		return 1.0
	return clampf(1.0 - float(Clock.tick - _lit_tick) / GameMath.ticks(burn_time), 0.0, 1.0)


func _draw() -> void:
	GroundShadow.draw(self, Vector2(0.0, -2.0), 22.0)
	var bowl := LIT_TEXTURE if lit else TEXTURE
	draw_texture(bowl, Vector2(-13.0, -bowl.get_height()))
	if not lit:
		return
	# Tamanho pela fração que resta, em terços; o quadro troca a cada 6 ticks.
	var size := clampi(floori((1.0 - _remaining()) * 3.0), 0, 2)
	var frame := 0 if posmod(Clock.tick, 12) < 6 else 1
	var texture: Texture2D = FLAMES[size][frame]
	var art_size := texture.get_size()
	draw_texture(texture, Vector2(-floorf(art_size.x / 2.0), FLAME_BASE - art_size.y + 1.0))
