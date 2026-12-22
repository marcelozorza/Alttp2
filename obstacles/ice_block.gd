class_name IceBlock
extends Obstacle
## Parede de gelo. Só o fogo derrete, comum ou forte. O azul claro é o mesmo do
## inimigo de gelo, que também só cai com fogo.

const SHEET := preload("res://art/ice_block.res")
## Poça de cada tamanho: cheia, secando e as últimas gotas.
const PUDDLE := preload("res://art/puddle.res")
## Ticks para derreter. A passagem abre no fim.
const MELT_TICKS := 15
## Ticks em que a poça fica no chão depois de o gelo sumir: cheia no começo,
## e os últimos PUDDLE_DRY_TICKS secando em dois passos.
const PUDDLE_TICKS := 90
const PUDDLE_DRY_TICKS := 40
const DROP_COLOR := Color("#ecfaff")


func _opens_with(kind: Hit.Kind) -> bool:
	return Hit.is_fire(kind)


func _open_delay() -> int:
	return _melt_ticks()


func _clear_sound() -> StringName:
	return &"ice_melt"


## Folha do gelo deste tipo.
func _sheet() -> SpriteSheet:
	return SHEET


func _melt_ticks() -> int:
	return MELT_TICKS


func _clear_animation_ticks() -> int:
	return _melt_ticks() + PUDDLE_TICKS


## Derretendo, o gelo afunda no chão, como a porta trancada ao abrir (pedido
## de Marcelo em 2026-11-08), e deixa uma poça que cresce enquanto ele afunda e
## depois seca. Gotas saltam das bordas no derretimento.
func _draw() -> void:
	var height := 1.0
	var elapsed := _ticks_since_clear()
	if cleared:
		height = 1.0 - float(elapsed) / _melt_ticks()
		_draw_puddle(elapsed)
	_draw_shadow()
	BlockArt.draw(self, _sheet(), size, _shake_offset(), height)
	if cleared and height > 0.0:
		_draw_drops(1.0 - height)


## Poça onde estava o gelo: cresce em dois passos enquanto ele afunda, fica
## cheia e seca encolhendo.
func _draw_puddle(elapsed: int) -> void:
	var left := _clear_animation_ticks() - elapsed
	if left <= 0:
		return
	var grow := float(elapsed) / _melt_ticks()
	var stage := 0
	if grow < 0.35 or left <= PUDDLE_DRY_TICKS / 2:
		stage = 2
	elif grow < 0.7 or left <= PUDDLE_DRY_TICKS:
		stage = 1
	BlockArt.draw(self, PUDDLE, size, Vector2.ZERO, 1.0, "", stage)


## Gotas que saltam das bordas e caem enquanto o gelo afunda. t vai de 0 a 1.
func _draw_drops(t: float) -> void:
	for i: int in maxi(int(size.x / 32.0), 1) * 4:
		var side := -1.0 if i % 2 == 0 else 1.0
		var x := 4.0 + float(i * 11 % int(size.x - 8.0)) + side * 14.0 * t
		var y := size.y - 8.0 - 26.0 * t + 34.0 * t * t - float(i % 3) * 5.0
		var side_length := 2.0 if i % 3 else 3.0
		draw_rect(Rect2(ArtTexture.pixel(Vector2(x, y)), Vector2.ONE * side_length), DROP_COLOR)
