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
## soprar e bater. Com 14 de vida e 4 por ciclo, são 4 ciclos, e cada um pede
## um sopro BLOW_STEP segundos mais longo que o anterior.
##
## O anel que reacende já o protege, mas só queima quando acaba de crescer: é o
## tempo de quem estava batendo nele sair de dentro.
##
## Os ataques são os do guardião de gelo: a pancada que solta a onda, que se
## pula com a mola, e a investida em linha reta. O desenho do anel é de
## enemies/fire_ring.gd.

const LIGHT_COLOR := Color(1.0, 0.56, 0.22)
const LIGHT_REACH := 170.0
## Raios do anel em volta dos pés, em pixels: a elipse do chão em
## perspectiva.
const RING_RADIUS := Vector2(52.0, 26.0)
## Segundos de sopro seguido para apagar o anel, e quantos a mais a cada ciclo de
## cycle_damage pontos que ele já perdeu.
const RING_BLOW_TIME := 0.6
const BLOW_STEP := 0.2
## Ticks em que o anel cresce ao acender de novo, ainda sem queimar.
const RELIGHT_TICKS := 40
## Quanto da luz do anel as brasas dão, antes de ele acordar.
const EMBERS := 0.3
## Dano do anel em quem entra nele, e o empurrão para fora.
const RING_DAMAGE := 1
const RING_PUSH_SPEED := 260.0
## Distância, em pixels, em que uma parede atrás dele segura o empurrão do anel.
const WALL_BEHIND := 2.0

## Ticks de um pulo na estaca, o tick dele em que a ponta bate no chão e a velocidade, em
## pixels por segundo, abaixo da qual ele está parado.
const HOP_TICKS := 18
const LANDING_TICK := 15
const STANDING_SPEED := 2.0
## Ticks do aviso da investida em que a risada presa escapa (scarecrow_charge_warn, em
## tools/sfx.py), e quanto a poeira de cada uma fica mais para trás que a anterior, em pixels.
const CHUCKLES: Array[int] = [4, 14, 23, 31, 36]
const CHUCKLE_APART := 9.0

## Dano que o espantalho aceita com o anel apagado antes de atear fogo de novo.
@export_range(1, 40, 1) var cycle_damage := 4

var _wind := SteadyWind.new(RING_BLOW_TIME)
var _relight_tick := -1000
var _cycle_taken := 0
var _ring: FireRing
var _light: Lighting.Source


func _ready() -> void:
	super()
	_ring = FireRing.new(RING_RADIUS)
	add_child(_ring)
	move_child(_ring, 0)
	add_child(_ring.front)
	_light = Lighting.add(self, LIGHT_REACH, LIGHT_COLOR, 0.14)


func reset() -> void:
	super()
	_feed_ring()
	_cycle_taken = 0
	# Até acordar, só brasas. O fogo pega lá atrás e fecha do lado de quem entra na sala.
	_relight_tick = Clock.tick + GameMath.ticks(wake_time)
	_ring.kindle(Vector2.UP)


## Diz se o anel de fogo está aceso.
func ring_lit() -> bool:
	return _shell


## Sopro da ventarola (items/hand_fan.gd), a cada tick.
func blow(direction: Vector2) -> void:
	if _state == State.DEAD or not _shell:
		return
	_ring.blow(direction)
	if _wind.feel():
		_break_shell(&"fire_out")
		_cycle_taken = 0
		_wind.forget()
		_ring.go_out()


## Com o anel aceso, nada fere. Apagado, a chama acende o anel de novo, e a
## espada e a bomba ferem conforme o multiplicador.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if _shell:
		_refuse()
		return
	if Hit.is_fire(kind):
		_relight()
		return
	var before := health
	_take_damage(amount, kind)
	_cycle_taken += before - health
	if _state != State.DEAD and _cycle_taken >= cycle_damage:
		_relight()


## O anel volta de uma vez, sem aviso antes: quem avisa é ele mesmo, que cresce.
func _regrow(left: int) -> void:
	if left <= 0:
		_relight()


func _physics_process(delta: float) -> void:
	super(delta)
	if _state != State.DEAD and _shell and _ring_growth() >= 1.0:
		_burn_player()
	_shed_dust()


## A poeira do assoalho: um tufo cada vez que a estaca pisa e, no aviso da investida, um por
## risada, cada vez mais longe do lado para onde ele vai.
func _shed_dust() -> void:
	var elapsed := Clock.tick - _state_tick
	if _state == State.APPROACH and velocity.length() > STANDING_SPEED:
		if elapsed % HOP_TICKS == LANDING_TICK and elapsed < _last_landing():
			_puff()
	elif _state == State.CHARGE_WINDUP and elapsed in CHUCKLES:
		_puff(-_charge_direction * CHUCKLE_APART * (CHUCKLES.find(elapsed) + 1))


## O tick da caminhada em que acaba o último pulo inteiro que cabe nela.
func _last_landing() -> int:
	return _state_ticks() / HOP_TICKS * HOP_TICKS


## Ateia fogo de novo: o anel volta, crescendo. O fogo pega do lado oposto ao do Giorgino e
## corre a volta até fechar nele, no instante em que começa a queimar.
func _relight() -> void:
	_shell = true
	_relight_tick = Clock.tick
	_feed_ring()
	_ring.kindle(-_look)
	Sfx.play(&"ring_relight", self)


## Os braços são de pau, e o chão do moinho, de tábua.
func _slam_sound() -> StringName:
	return &"slam_wood"


## Quanto mais ferido, mais palha solta: cada ciclo pede um sopro mais longo.
func _feed_ring() -> void:
	var cycles := (max_health - health) / cycle_damage
	_wind = SteadyWind.new(RING_BLOW_TIME + BLOW_STEP * cycles)


## Quem pisa dentro do anel se queima e é empurrado para fora. No ar, passa.
func _burn_player() -> void:
	var player := Player.find(get_tree())
	if not player or player.is_dead() or player.is_airborne():
		return
	var offset := player.global_position - global_position
	var scaled := Vector2(offset.x / RING_RADIUS.x, offset.y / RING_RADIUS.y)
	if scaled.length() > 1.0:
		return
	var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
	player.take_hit(RING_DAMAGE, away, Hit.Kind.FIRE)
	# Jogado contra a parede a cada quadro, ele ficaria preso no fogo, sem controle. Com ela
	# nas costas, o anel só queima, e ele sai andando.
	if not player.test_move(player.global_transform, away * WALL_BEHIND):
		player.add_impact_velocity(away * RING_PUSH_SPEED - player.velocity)


## Ele se levanta com o anel de brasas pegando fogo em volta. O fogo já está no som de
## acordar dele.
func _stir() -> void:
	_relight_tick = Clock.tick


## Quanto o anel já cresceu desde que acendeu. Com 1, a volta fechou, e ele queima.
func _ring_growth() -> float:
	return float(Clock.tick - _relight_tick) / RELIGHT_TICKS


## Quanto o anel ilumina, de 0 a 1: menos com o sopro, e cada vez mais ao acender.
func _ring_glow() -> float:
	return minf(1.0 - 0.6 * _wind.share(), clampf(_ring_growth(), EMBERS, 1.0)) if _shell else 0.0


func _update_visuals() -> void:
	super()
	if _shell:
		_ring.burn(_ring_growth(), _wind.share(), velocity)
	if _light:
		_light.radius = LIGHT_REACH * _ring_glow()


## Ele não começa golpe no ar: depois do último pulo inteiro, espera no chão. No aviso da
## investida, o corpo dá um tranco a cada risada que escapa.
func _show(
	clip: StringName,
	look: Vector2,
	elapsed: int,
	left := SpriteSheet.ENDLESS,
	color := Hit.NO_FLASH,
	warning := false
) -> void:
	if clip == &"walk":
		elapsed = mini(elapsed, _last_landing())
	elif clip == &"charge_windup":
		var entrance := art.sheet.entrance_ticks(art.sheet.clip_for(clip, look))
		if elapsed >= entrance:
			elapsed = entrance + _since_chuckle(elapsed)
	super(clip, look, elapsed, left, color, warning)


func _since_chuckle(elapsed: int) -> int:
	var last := 0
	for tick: int in CHUCKLES:
		if tick <= elapsed:
			last = tick
	return elapsed - last
