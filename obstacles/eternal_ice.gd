class_name EternalIce
extends IceBlock
## Gelo eterno (bloqueio do lança-chamas, decisão de 2026-12-04): um bloco de
## gelo enorme, azul-escuro quase preto com veios brancos, sempre com pelo
## menos 2 por 2 casas. A chama e a chama forte só o fazem tremer. Só o
## lança-chamas, a combinação da ventarola com a chama pela coleira de fusão
## (items/fusion.gd), derrete, com SCORCH_TIME segundos de fogo seguido.

const ETERNAL_FRONT_TEXTURE := preload("res://art/eternal_ice.svg")
const ETERNAL_TOP_TEXTURE := preload("res://art/eternal_ice_top.svg")
const ETERNAL_MELT_TICKS := 40
## Segundos de lança-chamas seguido para derreter.
const SCORCH_TIME := 1.0
## Brilho que o gelo ganha enquanto esquenta.
const GLOW_COLOR := Color(1.0, 0.55, 0.2, 0.0)

var _scorch_ticks := 0
var _last_scorch_tick := -1000


## Fogo do lança-chamas, uma vez por tick. Conta só o fogo seguido: uma
## pausa de mais de um tick recomeça a conta.
func scorch() -> void:
	if cleared or _last_scorch_tick == Clock.tick:
		return
	if Clock.tick - _last_scorch_tick > 1:
		_scorch_ticks = 0
	_last_scorch_tick = Clock.tick
	_scorch_ticks += 1
	if _scorch_ticks >= GameMath.ticks(SCORCH_TIME):
		cleared = true
		_clear_tick = Clock.tick
		Sfx.play(_clear_sound())
	queue_redraw()


func _physics_process(delta: float) -> void:
	super(delta)
	# Sem fogo, o brilho some no tick seguinte.
	if Clock.tick - _last_scorch_tick == 2:
		queue_redraw()


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _open_delay() -> int:
	return ETERNAL_MELT_TICKS


func _front_texture() -> Texture2D:
	return ETERNAL_FRONT_TEXTURE


func _top_texture() -> Texture2D:
	return ETERNAL_TOP_TEXTURE


func _melt_ticks() -> int:
	return ETERNAL_MELT_TICKS


## O desenho do gelo, e por cima um brilho laranja que cresce enquanto o
## lança-chamas esquenta o bloco.
func _draw() -> void:
	super()
	if cleared or Clock.tick - _last_scorch_tick > 1:
		return
	var heat := float(_scorch_ticks) / GameMath.ticks(SCORCH_TIME)
	draw_rect(Rect2(_shake_offset(), size), Color(GLOW_COLOR, 0.35 * heat))
