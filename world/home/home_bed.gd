class_name HomeBed
extends Node2D
## A cama da casa do Giorgino (pedido de Marcelo em 2027-01-01). Quem encosta nela e aperta na
## direção dela, como quem tenta subir, pula para dentro: ele some, a colcha cai por cima dele e
## ele aparece dormindo, com a cabeça de lado no travesseiro e os zês subindo. A luz da sala cai e
## a música dá lugar à canção de ninar, a mesma das vitrolas da Pantera. Qualquer botão de jogo o
## acorda: a colcha sobe, e ele sai da cama para o lado por onde entrou.
##
## O desenho dele dormindo é a cama inteira de novo (home_sleeper, de tools/pixel/sprites/home.py),
## por cima da do desenho da sala, no mesmo lugar.

## Acordado, pulando para dentro, dormindo e saindo.
enum Phase { AWAKE, TUCKING, ASLEEP, RISING }

const SLEEPER := preload("res://art/home_sleeper.res")
## O canto de cima da folha no desenho da sala, em pixels de arte: o da cama (BED em
## tools/pixel/home.py), subido da folga dos zês (HEADROOM em tools/pixel/sprites/home.py).
const SLEEPER_AT := Vector2(187.0, 0.0) * ArtTexture.PIXEL
const TUCK := &"tuck"
const BREATHE := &"breathe"
const LULLABY := &"lullaby"
## Ticks apertando contra a cama até subir nela: um esbarrão de passagem não o põe para dormir.
const CLIMB_TICKS := 12
## Ticks em que ele some ao pular na cama, e em que volta ao sair dela.
const FADE_TICKS := 6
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

var _phase := Phase.AWAKE
var _pressing := 0
## Ticks desde que a fase começou. Quem entra na casa já chega com tudo assentado.
var _since := FADE_TICKS
## Acordado, ele só sobe de novo depois de soltar a direção.
var _released := true
## Onde ele estava ao subir, e para onde volta ao acordar.
var _spot := Vector2.ZERO
## O quadro da folha à vista, ou -1 com a cama vazia do desenho da sala.
var _frame := -1


func _ready() -> void:
	Music.prepare(LULLABY)


## Quem sai dormindo, pelo menu da pausa, devolve a faixa: a tela inicial toca a mesma da casa, e
## sem isto a canção de ninar seguia nela e na casa de volta, com ele já acordado.
func _exit_tree() -> void:
	if is_asleep():
		Music.resume()


## Se ele está na cama, pulando para dentro, dormindo ou saindo.
func is_asleep() -> bool:
	return _phase != Phase.AWAKE


## Ticks que ele leva para pular para dentro da cama, e para sair dela.
func tuck_ticks() -> int:
	return SLEEPER.duration(TUCK)


func _physics_process(_delta: float) -> void:
	_since += 1
	match _phase:
		Phase.AWAKE:
			if _since <= FADE_TICKS:
				player.modulate.a = float(_since) / FADE_TICKS
			var way := GameMath.snap_8(
				Input.get_vector("move_left", "move_right", "move_up", "move_down")
			)
			_released = _released or way == Vector2.ZERO
			_pressing = _pressing + 1 if _released and _climbing(way) else 0
			if _pressing >= CLIMB_TICKS:
				_fall_asleep()
		Phase.TUCKING:
			player.modulate.a = 1.0 - minf(1.0, float(_since) / FADE_TICKS)
			if _since >= tuck_ticks():
				_enter(Phase.ASLEEP)
		Phase.ASLEEP:
			if _since > SETTLE_TICKS and _woken():
				_wake()
		Phase.RISING:
			if _since >= tuck_ticks():
				_get_up()
	_show(_current_frame())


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


func _enter(next: Phase) -> void:
	_phase = next
	_since = 0


func _fall_asleep() -> void:
	_enter(Phase.TUCKING)
	_pressing = 0
	_spot = player.global_position
	player.velocity = Vector2.ZERO
	player.process_mode = Node.PROCESS_MODE_DISABLED
	Sfx.play(&"jump", player)
	Music.interrupt(music, LULLABY)
	Lighting.set_dusk(true)


func _wake() -> void:
	_enter(Phase.RISING)
	Music.resume()
	Lighting.set_dusk(false)


## A colcha já subiu: ele volta ao lado da cama, virado para a sala, e anda de novo.
func _get_up() -> void:
	_enter(Phase.AWAKE)
	_released = false
	player.global_position = _spot
	player.facing = Vector2.DOWN
	player.process_mode = Node.PROCESS_MODE_INHERIT
	player.modulate.a = 0.0
	Sfx.play(&"land", player)


## O quadro da folha que a fase pede: a colcha caindo, a respiração, ou a colcha subindo, que é
## a queda ao contrário.
func _current_frame() -> int:
	match _phase:
		Phase.TUCKING:
			return SLEEPER.frame(TUCK, _since)
		Phase.ASLEEP:
			return SLEEPER.frame(BREATHE, _since)
		Phase.RISING:
			var first: int = (SLEEPER.clips[TUCK] as PackedInt32Array)[0]
			return first + SLEEPER.length(TUCK) - 1 - (SLEEPER.frame(TUCK, _since) - first)
	return -1


func _show(frame: int) -> void:
	if frame != _frame:
		_frame = frame
		queue_redraw()


func _draw() -> void:
	if _frame >= 0:
		SLEEPER.draw(self, _frame, SLEEPER_AT)
