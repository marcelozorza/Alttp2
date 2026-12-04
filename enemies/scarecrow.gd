class_name Scarecrow
extends Boss
## Chefe da dungeon 5, o moinho dos ventos: o espantalho de palha em chamas.
## É o exame da ventarola.
##
## Ele vive cercado por um anel de fogo (a "casca" do chefe comum). Com o anel
## aceso, nada o fere: a espada, a chama e a bomba só o fazem piscar em cinza,
## e quem entra no anel se queima, como na parede de fogo. Só o sopro da
## ventarola apaga o anel, com RING_BLOW_TIME segundos de sopro seguido, e o
## anel baixa enquanto é soprado. Apagado, o espantalho apanha da espada e da
## bomba. A chama, em vez de ferir, acende o anel de novo na hora: palha
## queima. Ele mesmo ateia fogo de novo depois de shell_regrow_time segundos,
## ou assim que leva cycle_damage pontos de dano, então são alguns ciclos de
## soprar e bater. Com 14 de vida e 4 por ciclo, são 4 ciclos.
##
## Os ataques são os do guardião de gelo: a pancada que solta a onda, que se
## pula com a mola, e a investida em linha reta. Desenho de frente, aos pulos
## na vara (tools/art/scarecrow.py).

## Labaredas do anel, em dois quadros.
const RING_FRAMES: Array[Texture2D] = [
	preload("res://art/scarecrow_flame_1.svg"),
	preload("res://art/scarecrow_flame_2.svg"),
]
const RING_FRAME_TICKS := 6
## Raios do anel em volta dos pés, em pixels: a elipse do chão em
## perspectiva.
const RING_RADIUS := Vector2(52.0, 26.0)
## Labaredas no anel.
const RING_FLAMES := 14
## Segundos de sopro seguido para apagar o anel.
const RING_BLOW_TIME := 0.6
## Ticks em que o anel cresce ao acender de novo.
const RELIGHT_TICKS := 12
## Dano do anel em quem entra nele, e o empurrão para fora.
const RING_DAMAGE := 1
const RING_PUSH_SPEED := 260.0

## Dano que o espantalho aceita com o anel apagado antes de atear fogo de novo.
@export_range(1, 40, 1) var cycle_damage := 4

var _blow_ticks := 0
var _last_blow_tick := -1000
var _relight_tick := -1000
var _cycle_taken := 0


func reset() -> void:
	super()
	_blow_ticks = 0
	_cycle_taken = 0


## Diz se o anel de fogo está aceso.
func ring_lit() -> bool:
	return _shell


## Sopro da ventarola (items/hand_fan.gd), uma vez por tick. Conta só o sopro
## seguido, como a parede de fogo.
func blow(_direction: Vector2) -> void:
	if _state == State.DEAD or not _shell or _last_blow_tick == Clock.tick:
		return
	if Clock.tick - _last_blow_tick > 1:
		_blow_ticks = 0
	_last_blow_tick = Clock.tick
	_blow_ticks += 1
	if _blow_ticks >= GameMath.ticks(RING_BLOW_TIME):
		_shell = false
		_shell_break_tick = Clock.tick
		_hit_tick = Clock.tick
		_cycle_taken = 0
		_blow_ticks = 0
		Sfx.play(&"fire_out")


## Com o anel aceso, nada fere. Apagado, a chama acende o anel de novo, e a
## espada e a bomba ferem conforme o multiplicador.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if _shell:
		_immune_tick = Clock.tick
		Sfx.play(&"immune")
		return
	if Hit.is_fire(kind):
		_relight()
		return
	var before := health
	_take_damage(amount, kind)
	_cycle_taken += before - health
	if _state != State.DEAD and _cycle_taken >= cycle_damage:
		_relight()


func _update_state() -> void:
	if not _shell and Clock.tick - _shell_break_tick >= GameMath.ticks(shell_regrow_time):
		_relight()
	super()


func _physics_process(delta: float) -> void:
	super(delta)
	if _state != State.DEAD and _shell:
		_burn_player()


## Ateia fogo de novo: o anel volta, crescendo.
func _relight() -> void:
	_shell = true
	_relight_tick = Clock.tick
	_blow_ticks = 0
	Sfx.play(&"fire_shoot")


## Quem pisa dentro do anel se queima e é empurrado para fora. No ar, passa.
func _burn_player() -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if not player or player.is_dead() or player.is_airborne():
		return
	var offset := player.global_position - global_position
	var scaled := Vector2(offset.x / RING_RADIUS.x, offset.y / RING_RADIUS.y)
	if scaled.length() > 1.0:
		return
	var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
	player.take_hit(RING_DAMAGE, away, Hit.Kind.FIRE)
	player.add_impact_velocity(away * RING_PUSH_SPEED - player.velocity)


## Altura do anel, de 0 a 1: baixa com o sopro e cresce ao acender.
func _ring_height() -> float:
	if not _shell:
		return 0.0
	var height := 1.0
	if Clock.tick - _last_blow_tick <= 1:
		height = 1.0 - 0.6 * float(_blow_ticks) / GameMath.ticks(RING_BLOW_TIME)
	var growing := Clock.tick - _relight_tick
	if growing < RELIGHT_TICKS:
		height = minf(height, float(growing + 1) / RELIGHT_TICKS)
	return height


## O anel em duas metades: a de trás antes do corpo e a da frente depois.
func _draw() -> void:
	var height := _ring_height()
	if height > 0.0:
		_draw_ring(height, false)
	super()
	if height > 0.0:
		_draw_ring(height, true)


func _draw_ring(height: float, front: bool) -> void:
	var phase := floori(float(Clock.tick) / RING_FRAME_TICKS)
	var full := RING_FRAMES[0].get_size()
	var visible_height := floorf(full.y * height)
	var source := Rect2(0.0, full.y - visible_height, full.x, visible_height)
	for index: int in RING_FLAMES:
		var angle := TAU * index / RING_FLAMES
		var spot := Vector2(cos(angle) * RING_RADIUS.x, sin(angle) * RING_RADIUS.y)
		if (spot.y > 0.0) != front:
			continue
		var bottom := (spot + Vector2(-full.x / 2.0, 0.0)).floor()
		var target := Rect2(bottom - Vector2(0.0, visible_height), source.size)
		draw_texture_rect_region(RING_FRAMES[posmod(phase + index, 2)], target, source)
