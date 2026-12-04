class_name FireWall
extends Obstacle
## Parede de fogo (bloqueio da ventarola, decisão de 2026-12-04): labaredas
## altas que fecham a passagem. Fere quem encosta: empurra para trás e tira
## 1 ponto de vida. Nenhum golpe a apaga, nem a espada nem a chama, que só a
## fazem tremer. Só o sopro da ventarola (items/hand_fan.gd) apaga, com
## BLOW_TIME segundos de sopro seguido. Soprada, a chama baixa, e se o sopro
## para antes do tempo ela volta inteira.
##
## A origem fica no canto superior esquerdo, como todo bloqueio. As chamas
## sobem FLAME_RISE pixels acima da casa.

const FRAMES: Array[Texture2D] = [
	preload("res://art/fire_wall_1.svg"),
	preload("res://art/fire_wall_2.svg"),
]
const FRAME_TICKS := 8
const FLAME_RISE := 12.0
## Segundos de sopro seguido para apagar.
const BLOW_TIME := 0.5
## Quanto a chama baixa com o sopro quase completo.
const BLOWN_SHRINK := 0.5
## Ticks em que a chama apagada afunda até sumir.
const FADE_TICKS := 20
const DAMAGE := 1
## Velocidade com que a chama empurra quem encosta, e a folga do encosto.
const PUSH_SPEED := 260.0
const TOUCH_MARGIN := 3.0
## Meia largura e meia altura dos pés do personagem (player.tscn).
const FEET_HALF := Vector2(12.0, 8.0)

var _blow_ticks := 0
var _last_blow_tick := -1000


## Sopro da ventarola, uma vez por tick. Conta só o sopro seguido.
func blow(_direction: Vector2) -> void:
	if cleared or _last_blow_tick == Clock.tick:
		return
	if Clock.tick - _last_blow_tick > 1:
		_blow_ticks = 0
	_last_blow_tick = Clock.tick
	_blow_ticks += 1
	if _blow_ticks >= GameMath.ticks(BLOW_TIME):
		cleared = true
		_clear_tick = Clock.tick
		Sfx.play(_clear_sound())


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _clear_sound() -> StringName:
	return &"fire_out"


func _clear_animation_ticks() -> int:
	return FADE_TICKS


func _physics_process(delta: float) -> void:
	super(delta)
	if cleared:
		return
	queue_redraw()
	var player := get_tree().get_first_node_in_group("player") as Player
	if player and not player.is_dead() and _touches(player.global_position):
		var away := _away(player.global_position)
		player.take_hit(DAMAGE, away, Hit.Kind.FIRE)
		player.add_impact_velocity(away * PUSH_SPEED - player.velocity)


## Diz se os pés do personagem encostam nas chamas.
func _touches(feet: Vector2) -> bool:
	var area := Rect2(global_position, size).grow_individual(
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN,
		FEET_HALF.x + TOUCH_MARGIN,
		FEET_HALF.y + TOUCH_MARGIN
	)
	return area.has_point(feet)


## Direção reta da chama para quem encosta, pelo lado de maior folga.
func _away(feet: Vector2) -> Vector2:
	var offset := feet - (global_position + size / 2.0)
	var relative := Vector2(offset.x / size.x, offset.y / size.y)
	if absf(relative.x) > absf(relative.y):
		return Vector2(signf(offset.x), 0.0)
	return Vector2(0.0, 1.0 if offset.y >= 0.0 else -1.0)


## Fração da altura das chamas: baixa com o sopro e afunda ao apagar.
func _flame_height() -> float:
	if cleared:
		return (1.0 - BLOWN_SHRINK) * maxf(0.0, 1.0 - float(_ticks_since_clear()) / FADE_TICKS)
	if Clock.tick - _last_blow_tick > 1:
		return 1.0
	return 1.0 - BLOWN_SHRINK * float(_blow_ticks) / GameMath.ticks(BLOW_TIME)


## Casa por casa, de cima para baixo, com os quadros alternados entre casas
## vizinhas para a parede não parecer carimbo.
func _draw() -> void:
	var height := _flame_height()
	if height <= 0.0:
		return
	_draw_shadow()
	var offset := _shake_offset()
	var tile := 32.0
	var full := FRAMES[0].get_size()
	var visible_height := floorf(full.y * height)
	var source := Rect2(0.0, full.y - visible_height, full.x, visible_height)
	var phase := floori(float(Clock.tick) / FRAME_TICKS)
	for y: int in int(size.y / tile):
		for x: int in int(size.x / tile):
			var bottom := offset + Vector2(x * tile, (y + 1) * tile)
			var target := Rect2(bottom - Vector2(0.0, visible_height), source.size)
			draw_texture_rect_region(FRAMES[posmod(phase + x + y, 2)], target, source)
