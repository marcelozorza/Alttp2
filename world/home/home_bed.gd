class_name HomeBed
extends Node2D
## A cama da casa do Giorgino (pedido de Marcelo em 2027-01-01). Quem encosta nela e aperta na
## direção dela, como quem tenta subir, some por um instante e aparece debaixo da colcha,
## dormindo. A luz da sala cai e a música dá lugar à canção de ninar, a mesma das vitrolas da
## Pantera. Qualquer botão de jogo o acorda, e ele sai da cama para o lado por onde entrou.
##
## O desenho dele dormindo é a cama inteira de novo (home_sleeper, de tools/pixel/sprites/home.py),
## por cima da do desenho da sala, no mesmo lugar.

const SLEEPER := preload("res://art/home_sleeper.res")
## O canto de cima da cama no desenho da sala, em pixels de arte (BED em tools/pixel/home.py).
const SLEEPER_AT := Vector2(187.0, 36.0) * ArtTexture.PIXEL
const LULLABY := &"lullaby"
## Ticks apertando contra a cama até subir nela: um esbarrão de passagem não o põe para dormir.
const CLIMB_TICKS := 12
## Ticks da troca: ele some enquanto a cama com ele dormindo aparece, e o contrário ao acordar.
const FADE_TICKS := 14
## Ticks dormindo antes de um botão o acordar, para o mesmo aperto não subir e descer.
const SETTLE_TICKS := 40
## Folga, em pixels, entre os pés dele e a cama que ainda conta como encostar.
const TOUCH := 3.0
## O pé dele que bate nos móveis (Feet, em player/player.tscn).
const FEET := Vector2(24.0, 16.0)
## Os botões que o acordam. A pausa e o menu de itens abrem por cima dele dormindo.
const WAKERS: Array[StringName] = [
	&"attack",
	&"item_y",
	&"item_x",
	&"item_a",
	&"item_l",
	&"item_r",
	&"move_up",
	&"move_down",
	&"move_left",
	&"move_right",
	&"ui_accept",
]

var player: Player
## A faixa que toca na casa, e que a canção de ninar interrompe.
var music := &""

var _asleep := false
var _pressing := 0
var _since := 0
## Acordado, ele só sobe de novo depois de soltar a direção.
var _released := true
## Onde ele estava ao subir, e para onde volta ao acordar.
var _spot := Vector2.ZERO
var _sleeper: Loops


func _ready() -> void:
	Music.prepare(LULLABY)
	_sleeper = Loops.of(SLEEPER, [SLEEPER_AT])
	_sleeper.visible = false
	add_child(_sleeper)


## Se ele está dormindo na cama.
func is_asleep() -> bool:
	return _asleep


func _physics_process(_delta: float) -> void:
	_since += 1
	var share := clampf(float(_since) / FADE_TICKS, 0.0, 1.0)
	if _since <= FADE_TICKS:
		_sleeper.modulate.a = share if _asleep else 1.0 - share
		player.modulate.a = 1.0 - share if _asleep else share
		_sleeper.visible = _asleep or share < 1.0
	if _asleep:
		if _since > SETTLE_TICKS and _woken():
			_wake()
		return
	var way := _way()
	_released = _released or way == Vector2.ZERO
	_pressing = _pressing + 1 if _released and _climbing(way) else 0
	if _pressing >= CLIMB_TICKS:
		_fall_asleep()


func _way() -> Vector2:
	return GameMath.snap_8(Input.get_vector("move_left", "move_right", "move_up", "move_down"))


## Se ele está encostado na cama e apertando na direção dela.
func _climbing(way: Vector2) -> bool:
	if way == Vector2.ZERO or player.process_mode == Node.PROCESS_MODE_DISABLED:
		return false
	if player.is_airborne() or player.state != Player.State.WALK:
		return false
	var feet := Rect2(player.global_position - FEET / 2.0, FEET)
	return HomeLayout.BED.intersects(Rect2(feet.position + way * TOUCH, feet.size))


func _woken() -> bool:
	return WAKERS.any(func(action: StringName) -> bool: return Input.is_action_just_pressed(action))


func _fall_asleep() -> void:
	_asleep = true
	_pressing = 0
	_since = 0
	_spot = player.global_position
	player.velocity = Vector2.ZERO
	player.process_mode = Node.PROCESS_MODE_DISABLED
	_sleeper.visible = true
	_sleeper.modulate.a = 0.0
	Music.interrupt(music, LULLABY)
	Lighting.set_dusk(true)


func _wake() -> void:
	_asleep = false
	_since = 0
	_released = false
	player.global_position = _spot
	player.facing = Vector2.DOWN
	# Volta a andar só no tick seguinte, senão o botão que o acordou já seria um golpe.
	player.set_deferred(&"process_mode", Node.PROCESS_MODE_INHERIT)
	Music.resume()
	Lighting.set_dusk(false)
