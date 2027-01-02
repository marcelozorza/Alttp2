class_name Wading
extends Node2D
## O Giorgino na água do mundo de fora, a do rio e a dos peixes. Da margem ele dá um pulinho e
## cai dentro, com respingo e som, anda na mesma velocidade com ela pela barriga, e sai com
## outro pulinho em qualquer margem que tenha chão. A água não fere. Quem sai fica com a parte
## de baixo molhada por alguns segundos, pingando, e seca de cima para baixo (pedido de Marcelo
## em 2026-12-27).
##
## Só roda quando o Giorgino chama, e só na cena que diz onde há água (begin). Nas dungeons nada
## muda. O corpo cortado pela água e o pelo molhado são do shader dele
## (world/lighting/body.gdshaderinc), que lê soak.

const SHEET := preload("res://art/wading.res")
## O meio do corpo na altura da água, a partir da origem do Giorgino.
const MIDDLE := Vector2(0.0, 5.0)
## Quanto dele fica embaixo da água, em pixels.
const DEPTH := 10.0
## Do meio do corpo à margem que ele toca, para os lados e para baixo. Para cima é mais, porque
## a face do barranco da margem aparece.
const REACH := Vector2(11.0, 8.0)
const REACH_UP := 15.0
## A altura do pulinho, a distância que ele cobre, onde tem de haver chão, e quanto do caminho
## precisa estar livre.
const HOP := 5.0
const LEAP := 30.0
const CLEARANCE := 24.0
## Ao cair, ele afunda depressa, passa um pouco do lugar e boia de volta: a velocidade do
## começo, a força que o devolve e o que a água freia. No ar, quanto ele sobe por tick.
const SINKING := 2.2
const LIFT := 0.12
const DRAG := 0.28
const RISING := 2.5
## O tapa da água segura quem cai: quanto da velocidade sobra na hora, e em quantos ticks ela
## volta inteira.
const HELD := 0.2
const HELD_TICKS := 18
## Quanto a margem o empurra de volta por tick, para nenhuma perna ficar em cima da terra.
const NUDGE := 1.0
## Pixels entre um anel e outro de quem anda, de quantos em quantos anéis a água soa, e ticks
## entre os de quem está parado.
const STRIDE := 15.0
const SOUND_EVERY := 2
const LULL := 72
## Ticks que o pelo leva para secar, e a parte do fim em que a linha da água desce.
const WET_TICKS := 360
const DRYING := 0.55
## Quanto do corpo está molhado, a partir da sola, em pixels.
const WET_LINE := 13.0
## Os pingos de quem saiu: os ticks entre os dois primeiros e entre os dois últimos, e o lugar
## de cada um a partir da sola.
const DRIPS := Vector2(6.0, 40.0)
const DRIP_SPOTS: Array[Vector2] = [
	Vector2(-7.0, 0.0),
	Vector2(5.0, 1.0),
	Vector2(-2.0, 2.0),
	Vector2(8.0, -1.0),
	Vector2(1.0, 1.0),
	Vector2(-5.0, 2.0),
]
const NEVER := -100000

## Verdadeiro com ele dentro da água, sem estar no ar.
var is_in := false
## Quanto o corpo está abaixo do lugar dele, em pixels.
var sunk := 0.0
## Para onde ele pula, sem que o botão mande, ou zero fora do pulinho.
var way := Vector2.ZERO

## Onde há água: func(point: Vector2) -> bool.
var _water_at: Callable
var _sinking := 0.0
## Se ele vem do ar.
var _aloft := false
var _last_spot := Vector2.ZERO
var _walked := 0.0
var _strides := 0
## A última queda, o último anel, a saída da água e o próximo pingo.
var _plunge_tick := NEVER
var _ring_tick := NEVER
var _left_tick := NEVER
var _drip_tick := 0
var _dripped := 0

@onready var _player: Player = get_parent()


## Diz onde há água. Quem já está dentro dela, ao continuar uma partida salva, fica.
func begin(water_at: Callable) -> void:
	_water_at = water_at
	if is_over_water():
		_enter()
		sunk = DEPTH


## O respingo de quem ou do que cai na água em at.
static func splash(who: Node2D, at: Vector2) -> void:
	OneShot.spawn(who, SHEET, &"swell", at, false)
	OneShot.spawn(who, SHEET, &"plunge", at)
	Sfx.play(&"splash", who)


func is_over_water() -> bool:
	return _water_at.is_valid() and _water_at.call(_middle())


## Um tick, depois de o Giorgino se mover. direction é para onde ele quis ir.
func follow(direction: Vector2) -> void:
	if not _water_at.is_valid():
		return
	var over := is_over_water()
	if _player.is_floating():
		if is_in:
			_emerge()
		_aloft = true
		sunk = move_toward(sunk, 0.0, RISING)
	elif over and is_in:
		_wade(direction)
	elif over and (_aloft or direction == Vector2.ZERO or _player.is_knocked_back()):
		_plunge()
	elif over or is_in:
		_hop(direction)
	else:
		_aloft = false
		way = Vector2.ZERO
		sunk = 0.0
	if not is_in:
		_drip()


## Quanto da velocidade de quem anda a água deixa.
func pace() -> float:
	var age := minf(float(Clock.tick - _plunge_tick) / HELD_TICKS, 1.0)
	return lerpf(HELD, 1.0, age * age) if is_in else 1.0


## O que o shader do corpo lê: a altura da água no mundo, ou zero fora dela, até onde o pelo
## está molhado, a partir da sola, quanto, e o tick, para a parte coberta ondular.
func soak() -> Vector4:
	var line := _middle().y if sunk > 0.0 and is_over_water() else 0.0
	if is_in:
		return Vector4(line, WET_LINE, 1.0, Clock.tick)
	var left := 1.0 - float(Clock.tick - _left_tick) / WET_TICKS
	if left <= 0.0:
		return Vector4.ZERO
	var held := minf(left / DRYING, 1.0)
	return Vector4(line, WET_LINE * held, 0.4 + 0.6 * held, Clock.tick)


func _middle() -> Vector2:
	return _player.global_position + MIDDLE


func _enter() -> void:
	is_in = true
	_aloft = false
	way = Vector2.ZERO
	_last_spot = _player.global_position
	_player.queue_redraw()


func _plunge() -> void:
	_enter()
	_sinking = SINKING
	splash(_player, _middle())
	_plunge_tick = Clock.tick
	_ring_tick = Clock.tick


## Sai da água, no pulinho, na mola, voando ou barranco abaixo. O respingo fica onde ele estava,
## na frente do corpo só para quem sai por cima.
func _emerge() -> void:
	is_in = false
	_left_tick = Clock.tick
	_drip_tick = Clock.tick
	OneShot.spawn(_player, SHEET, &"tread", _last_spot + MIDDLE, false)
	OneShot.spawn(_player, SHEET, &"leave", _last_spot + MIDDLE, way.y < 0.0)
	Sfx.play(&"splash_out", _player)
	_player.queue_redraw()
	queue_redraw()


## O pulinho da margem para a água e da água para a margem.
func _hop(direction: Vector2) -> void:
	way = direction
	_player.leap.hop(HOP)


func _wade(direction: Vector2) -> void:
	_sinking += (DEPTH - sunk) * LIFT - _sinking * DRAG
	sunk += _sinking
	queue_redraw()
	if _climbs(direction):
		_hop(direction)
		return
	_keep_off(direction)
	var spot := _player.global_position
	_walked += spot.distance_to(_last_spot)
	_last_spot = spot
	if _walked >= STRIDE:
		_walked = 0.0
		_strides += 1
		_open_ring()
		if _strides % SOUND_EVERY == 0:
			Sfx.play(&"wade", _player)
	elif Clock.tick - _ring_tick >= LULL:
		_open_ring()


func _open_ring() -> void:
	_ring_tick = Clock.tick
	OneShot.spawn(_player, SHEET, &"tread", _middle(), false)


## Verdadeiro para quem anda contra a margem com chão livre para pousar.
func _climbs(direction: Vector2) -> bool:
	if direction == Vector2.ZERO:
		return false
	for point: Vector2 in [_middle() + _reach(direction), _middle() + direction * LEAP]:
		if _water_at.call(point):
			return false
	return not _player.test_move(_player.global_transform, direction * CLEARANCE)


func _reach(direction: Vector2) -> Vector2:
	return direction * Vector2(REACH.x, REACH_UP if direction.y < 0.0 else REACH.y)


## Quem está perto demais da margem escorrega para dentro, menos se anda para fora.
func _keep_off(direction: Vector2) -> void:
	var push := Vector2.ZERO
	for side: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
		if not _water_at.call(_middle() + _reach(side)):
			push -= side
	if push != Vector2.ZERO and direction.dot(push) >= 0.0:
		_player.shove(push.normalized() * NUDGE)


## Pinga cada vez menos, até secar.
func _drip() -> void:
	var age := float(Clock.tick - _left_tick) / WET_TICKS
	if age >= 1.0 or Clock.tick < _drip_tick or _player.is_floating():
		return
	_drip_tick = Clock.tick + int(lerpf(DRIPS.x, DRIPS.y, age))
	_dripped += 1
	var sole := _player.global_position + Vector2(0.0, PlayerArt.SOLE)
	OneShot.under(_player, SHEET, &"drip", sole + DRIP_SPOTS[_dripped % DRIP_SPOTS.size()])


## O colar de espuma, por cima do corpo.
func _draw() -> void:
	if is_in:
		SHEET.draw(self, SHEET.frame(&"rest", Clock.tick), MIDDLE)
