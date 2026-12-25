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
## pula com a mola, e a investida em linha reta. O anel é desenhado em duas
## metades, a de trás atrás do corpo e a da frente por cima.

const FIRE := preload("res://art/fire_patch.res")
const SMOKE := preload("res://art/smoke.res")
## Fogueiras do anel, da maior para a menor. O sopro baixa cada uma para a
## seguinte.
const FIRES: Array[StringName] = [&"big", &"mid", &"small"]
const LIGHT_COLOR := Color(1.0, 0.56, 0.22)
const LIGHT_REACH := 170.0
## Raios do anel em volta dos pés, em pixels: a elipse do chão em
## perspectiva.
const RING_RADIUS := Vector2(52.0, 26.0)
## Labaredas no anel.
const RING_FLAMES := 14
## Segundos de sopro seguido para apagar o anel, e quantos a mais a cada ciclo de
## cycle_damage pontos que ele já perdeu.
const RING_BLOW_TIME := 0.6
const BLOW_STEP := 0.2
## Ticks em que o anel cresce ao acender de novo, ainda sem queimar.
const RELIGHT_TICKS := 40
## Altura do anel em brasas, antes de ele acordar.
const EMBERS := 0.3
## Dano do anel em quem entra nele, e o empurrão para fora.
const RING_DAMAGE := 1
const RING_PUSH_SPEED := 260.0
## Distância, em pixels, em que uma parede atrás dele segura o empurrão do anel.
const WALL_BEHIND := 2.0

## Dano que o espantalho aceita com o anel apagado antes de atear fogo de novo.
@export_range(1, 40, 1) var cycle_damage := 4

var _wind := SteadyWind.new(RING_BLOW_TIME)
var _relight_tick := -1000
var _cycle_taken := 0
## Lugar de cada fogueira do anel, do fundo para a frente.
var _fires: Array[Vector2] = []
var _light: Lighting.Source
var _back := Node2D.new()
var _front := Node2D.new()


func _ready() -> void:
	super()
	for index: int in RING_FLAMES:
		var spot := Vector2.from_angle(TAU * index / RING_FLAMES) * RING_RADIUS
		_fires.append(ArtTexture.snap(spot))
	_fires.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.y < b.y)
	_back.draw.connect(_draw_ring.bind(_back, false))
	add_child(_back)
	move_child(_back, 0)
	_front.draw.connect(_draw_ring.bind(_front, true))
	add_child(_front)
	_light = Lighting.add(self, LIGHT_REACH, LIGHT_COLOR, 0.14)


func reset() -> void:
	super()
	_feed_ring()
	_cycle_taken = 0
	# Até acordar, só brasas.
	_relight_tick = Clock.tick + GameMath.ticks(wake_time)


## Diz se o anel de fogo está aceso.
func ring_lit() -> bool:
	return _shell


## Sopro da ventarola (items/hand_fan.gd), a cada tick.
func blow(_direction: Vector2) -> void:
	if _state != State.DEAD and _shell and _wind.feel():
		_break_shell(&"fire_out")
		_cycle_taken = 0
		_wind.forget()
		for fire: Vector2 in _fires:
			OneShot.spawn(self, SMOKE, &"rise", global_position + fire)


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


## Ateia fogo de novo: o anel volta, crescendo.
func _relight() -> void:
	_shell = true
	_relight_tick = Clock.tick
	_feed_ring()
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


## Quanto o anel já cresceu desde que acendeu, das brasas a 1.
func _ring_growth() -> float:
	return clampf(float(Clock.tick - _relight_tick) / RELIGHT_TICKS, EMBERS, 1.0)


## Altura do anel, de 0 a 1: baixa com o sopro e cresce ao acender.
func _ring_height() -> float:
	return minf(1.0 - 0.6 * _wind.share(), _ring_growth()) if _shell else 0.0


func _update_visuals() -> void:
	super()
	_back.queue_redraw()
	_front.queue_redraw()
	if _light:
		_light.radius = LIGHT_REACH * _ring_height()


func _draw_ring(canvas: Node2D, front: bool) -> void:
	var height := _ring_height()
	if height <= 0.0 or _state == State.DEAD:
		return
	for index: int in _fires.size():
		if (_fires[index].y > 0.0) == front:
			var size := clampi(
				floori((1.0 - height) * FIRES.size()) + index % 2, 0, FIRES.size() - 1
			)
			var frame := FIRE.frame(FIRES[size], Clock.tick + index * 11)
			FIRE.draw(canvas, frame, _fires[index], index % 3 == 0)
