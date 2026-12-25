class_name EternalIce
extends IceBlock
## Gelo eterno (bloqueio do lança-chamas, decisão de 2026-12-04): uma pilha de
## gelo enorme, azul-escuro quase preto com veios brancos, sempre com pelo
## menos 2 por 2 casas. A chama e a chama forte só o fazem tremer. Só o
## lança-chamas, a combinação da ventarola com a chama pela coleira de fusão
## (items/fusion.gd), derrete, com SCORCH_TIME segundos de fogo seguido.

const ETERNAL_SHEET := preload("res://art/ice_eternal.res")
const ETERNAL_MELT_TICKS := 40
## Segundos de lança-chamas seguido para derreter.
const SCORCH_TIME := 1.0
## Esquentando, o gelo clareia até a cor do gelo comum. Sem fogo, escurece nestes ticks.
const THAW := Color("#6fbaf1")
const COOLING := 24
## De quantos em quantos ticks ele solta uma nuvem de vapor e um pingo, e a parte do calor
## em que começa a tremer.
const STEAM_EVERY := 10
const SHIVER := 0.55

var _scorch_ticks := 0
var _last_scorch_tick := -1000
## Quanto o gelo já esquentou, de 0 a 1, para o desenho.
var _heat := 0.0


func _ready() -> void:
	super()
	material = Lighting.BODY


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


## O gelo clareia e solta vapor enquanto o lança-chamas o esquenta, e sem fogo escurece.
func _physics_process(delta: float) -> void:
	super(delta)
	if _is_heating():
		_heat = float(_scorch_ticks) / GameMath.ticks(SCORCH_TIME)
		if _scorch_ticks % STEAM_EVERY == 0:
			_steam_off(_scorch_ticks / STEAM_EVERY)
	elif not cleared:
		_heat = move_toward(_heat, 0.0, 1.0 / COOLING)
	set_instance_shader_parameter(&"flash", Color(THAW, 0.8 * _heat))


func _is_heating() -> bool:
	return not cleared and Clock.tick - _last_scorch_tick <= 1


## Uma nuvem sai do alto do gelo, e um pingo cai na frente dele.
func _steam_off(turn: int) -> void:
	var spot := _spot(turn * 3)
	var clip := &"steam_0" if turn % 2 == 0 else &"steam_1"
	OneShot.spawn(self, MELT, clip, global_position + spot - Vector2(0.0, FACE))
	OneShot.spawn(self, MELT, &"splash", global_position + Vector2(spot.x, size.y + 3.0), false)


## Quase derretido, o gelo treme sem parar.
func _shake_offset() -> Vector2:
	if _is_heating() and _heat > SHIVER:
		return Vector2(ArtTexture.PIXEL * (1.0 if Clock.tick % 6 < 3 else -1.0), 0.0)
	return super()


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _sheet() -> SpriteSheet:
	return ETERNAL_SHEET


func _melt_ticks() -> int:
	return ETERNAL_MELT_TICKS
