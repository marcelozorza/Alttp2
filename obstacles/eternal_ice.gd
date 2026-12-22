class_name EternalIce
extends IceBlock
## Gelo eterno (bloqueio do lança-chamas, decisão de 2026-12-04): um bloco de
## gelo enorme, azul-escuro quase preto com veios brancos, sempre com pelo
## menos 2 por 2 casas. A chama e a chama forte só o fazem tremer. Só o
## lança-chamas, a combinação da ventarola com a chama pela coleira de fusão
## (items/fusion.gd), derrete, com SCORCH_TIME segundos de fogo seguido.

const ETERNAL_SHEET := preload("res://art/ice_eternal.res")
const ETERNAL_MELT_TICKS := 40
## Segundos de lança-chamas seguido para derreter.
const SCORCH_TIME := 1.0
## Clarão que o gelo ganha enquanto esquenta (util/flash.gdshader).
const GLOW_COLOR := Color("#ff942a")
const FLASH_MATERIAL := preload("res://util/flash.tres")

var _scorch_ticks := 0
var _last_scorch_tick := -1000


func _ready() -> void:
	super()
	material = FLASH_MATERIAL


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
		_clear()
	queue_redraw()


## O brilho cresce enquanto o lança-chamas esquenta o bloco, e sem fogo some.
func _physics_process(delta: float) -> void:
	super(delta)
	var heat := 0.0
	if not cleared and Clock.tick - _last_scorch_tick <= 1:
		heat = float(_scorch_ticks) / GameMath.ticks(SCORCH_TIME)
	set_instance_shader_parameter(&"flash", Color(GLOW_COLOR, 0.6 * heat))


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _sheet() -> SpriteSheet:
	return ETERNAL_SHEET


func _melt_ticks() -> int:
	return ETERNAL_MELT_TICKS
