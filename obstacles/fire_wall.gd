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
## sobem acima da casa.

const SHEET := preload("res://art/fire_wall.res")
const SMOKE := preload("res://art/smoke.res")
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
## Até onde a luz vai além do tamanho da parede, em pixels.
const LIGHT_REACH := 70.0
## Meia largura e meia altura dos pés do personagem (player.tscn).
const FEET_HALF := Vector2(12.0, 8.0)

var _blow_ticks := 0
var _last_blow_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	super()
	_light = Lighting.add(self, 0.0, Lighting.FIRE, 0.12, size / 2.0)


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
		for foot: Vector2 in _feet():
			OneShot.spawn(self, SMOKE, &"rise", global_position + foot)
		Sfx.play(_clear_sound())


func _opens_with(_kind: Hit.Kind) -> bool:
	return false


func _clear_sound() -> StringName:
	return &"fire_out"


func _clear_animation_ticks() -> int:
	return FADE_TICKS


func _physics_process(delta: float) -> void:
	super(delta)
	if _light:
		_light.radius = (LIGHT_REACH + maxf(size.x, size.y)) * _flame_height()
	if cleared:
		return
	queue_redraw()
	var player := Player.find(get_tree())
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


## Casa por casa, de cima para baixo, cada uma no próprio passo para a parede
## não parecer carimbo. Soprada, só o alto da chama aparece, como se afundasse.
func _draw() -> void:
	var height := _flame_height()
	if height <= 0.0:
		return
	var step := 0
	for foot: Vector2 in _feet():
		var index := SHEET.frame(&"burn", Clock.tick + step)
		step += 13
		if height >= 1.0:
			SHEET.draw(self, index, _shake_offset() + foot)
		else:
			SHEET.draw_sunk(self, index, _shake_offset() + foot, height)


## O pé da chama de cada casa da parede, de cima para baixo.
func _feet() -> PackedVector2Array:
	var feet := PackedVector2Array()
	var tile := float(ChapterMap.TILE)
	for y: int in int(size.y / tile):
		for x: int in int(size.x / tile):
			feet.append(Vector2(x + 0.5, y + 1.0) * tile - Vector2(0.0, 4.0))
	return feet
