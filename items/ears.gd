class_name Ears
extends Node2D
## Orelhas de voo (2026-12-26, Marcelo jogando: "você aperta, ele começa a voar, e ele só
## desce se você apertar de novo", por até "4 segundos"). Até então o voo pedia um aperto
## a cada meio segundo, no ritmo, ideia que ele mesmo descartou.
##
## O primeiro aperto, com os pés no chão, ergue o Giorgino uns pixels e o faz flutuar
## (soma 1 em Player.floating_sources). Outro aperto, ou o fim de flight_time, encerra o
## voo, e ele desce. Sobre um buraco, cai (world/hole_field.gd). De volta ao chão, pode
## voar outra vez na hora. O maior vão do jogo que só o voo cruza tem 11 casas, e o tempo
## inteiro dá para 18 (tools/check_chapter.py confere, com FLIGHT_GAP).
##
## Voando, ele anda a speed_factor da velocidade, não usa a espada nem outro item
## (Toolbelt.is_flying) e passa por cima de buraco, fogo no chão, gelo e placas de
## pressão, que só olham Player.is_floating.
##
## As Orelhas x2 (Marcelo, 2026-12-27: "o voo é mais alto") se abrem no dobro do tamanho
## (sequência flap_strong) e o erguem a strong_height, com a sombra pequena longe embaixo dele.
## Só elas cruzam o buraco negro (world/hole_field.gd), que o puxa para baixo o voo inteiro: em
## cima dele o Giorgino afunda entre uma batida e outra, bate as orelhas mais depressa e anda a
## pulled_factor da velocidade do voo, com o redemoinho arrancando o ar em volta dele.
##
## Fica dentro do Visual do personagem, criado no primeiro voo. Como filho, roda depois do
## personagem em cada tick e ergue o desenho que ele acabou de posicionar. O Giorgino bate
## as orelhas a cada beat_ticks (sequência flap): cada batida faz a sombra dele saltar
## (shadow_beat) e sopra poeira ou, em cima do céu aberto, só ar. O tempo que resta está na
## medalha da coleira, acima da cabeça, que se esvazia. No último segundo ela pisca em
## vermelho, e as batidas saem no dobro da pressa, cada uma com um toque.

const MEDAL := preload("res://art/flight_medal.res")
const POOF := preload("res://art/poof.res")
## O sopro da batida em cima do céu aberto, onde não há chão que levante poeira.
const DRAFT := preload("res://art/draft.res")
## Centro da medalha, 6 pixels de arte acima da orelha mais alta do voo, da comum e da x2.
const MEDAL_CENTER := Vector2(0.0, -86.0 * ArtTexture.PIXEL)
const STRONG_MEDAL_CENTER := Vector2(0.0, -109.0 * ArtTexture.PIXEL)
## Ticks em que as x2 ainda estão do tamanho comum, antes de se abrirem.
const SPREAD_TICKS := 5
## Quanto a batida das x2 o balança, em pixels. Em cima do buraco negro ele fica mais baixo
## (SAG), afunda até a batida seguinte (STRUGGLE) e é levado um pouco para o meio (TUG).
const HEAVE := 3.0
const SAG := 5.0
const STRUGGLE := 9.0
const TUG := 4.0
## O meio do desenho dele a partir dos pés, em pixels, de onde o redemoinho arranca o ar.
const BODY_MIDDLE := Vector2(0.0, -24.0)
## Quanto o puxão o pega por tick, na entrada do buraco negro, e o larga, na saída.
const GRIP := 0.05
## Que parte da subida que falta as x2 vencem por tick, e com que pressa ele desce delas.
const THRUST := 0.16
const DESCENT := 2.5

## Segundos de voo, do aperto até ele descer sozinho.
@export_range(0.5, 10.0, 0.1) var flight_time := 4.0
## Segundos do fim do voo em que o aviso toca e pisca.
@export_range(0.0, 3.0, 0.1) var warning_time := 1.0
## Ticks entre uma batida das orelhas e a seguinte. No aviso, metade.
@export_range(10, 120, 2) var beat_ticks := 30
## O mesmo com as Orelhas x2, mais largas, e em cima do buraco negro.
@export_range(10, 120, 2) var strong_beat_ticks := 34
@export_range(10, 120, 2) var pulled_beat_ticks := 20
## Quanto o desenho sobe voando, em pixels. Não cresce como no pulo.
@export_range(0.0, 24.0, 0.5) var lift_height := 6.0
## O mesmo com as Orelhas x2.
@export_range(0.0, 48.0, 0.5) var strong_height := 24.0
## Velocidade de andar e correr voando, como fração da normal.
@export_range(0.1, 1.0, 0.05) var speed_factor := 0.8
## Quanto sobra dela em cima do buraco negro.
@export_range(0.1, 1.0, 0.05) var pulled_factor := 0.65

var player: Player
var flying := false
## Em cima de um buraco negro. O campo de buracos diz, a cada tick (world/hole_field.gd).
var pulled := false

var _start_tick := 0
var _last_flap_tick := 0
var _lift := 0.0
## Quanto o puxão do buraco negro já o segura, de 0 a 1, e o buraco embaixo dele, se houver.
var _grip := 0.0
var _vortex: BlackHole


## O aperto do botão: no chão, começa o voo, e voando, o encerra.
func toggle() -> void:
	if flying:
		land()
		return
	if player.is_airborne() or player.is_dead():
		return
	flying = true
	player.floating_sources += 1
	_start_tick = Clock.tick
	_flap()


## Fim do voo: ele desce, e o som do pouso espera as patas encostarem. Sobre um buraco, o
## buraco o derruba.
func land() -> void:
	if not flying:
		return
	flying = false
	player.floating_sources -= 1


## Ticks de voo que restam.
func ticks_left() -> int:
	return maxi(_start_tick + GameMath.ticks(flight_time) - Clock.tick, 0) if flying else 0


## Verdadeiro no último segundo do voo.
func is_ending() -> bool:
	return flying and ticks_left() <= GameMath.ticks(warning_time)


## Fração da batida em curso, de 0 a 1.
func beat_progress() -> float:
	return clampf(float(Clock.tick - _last_flap_tick) / _beat(), 0.0, 1.0)


## Velocidade no voo, como fração da do ar.
func pace() -> float:
	return speed_factor * (pulled_factor if pulled else 1.0)


## Verdadeiro com as Orelhas x2 já abertas no dobro do tamanho.
func are_spread() -> bool:
	return player.belt.is_soaring() and Clock.tick - _start_tick >= SPREAD_TICKS


## Quanto a sombra dele cresce ou encolhe com a batida, em relação à de quem anda. A do voo
## das x2 é pequena, porque ele está longe do chão.
func shadow_beat() -> float:
	if _lift > lift_height:
		return 1.0 - 0.45 * _lift / strong_height
	return 1.25 - 0.35 * beat_progress() if flying else 1.0


func _physics_process(_delta: float) -> void:
	if flying:
		if player.is_knocked_back():
			# Arremessado, sem controle: o tempo de voo espera junto.
			_start_tick += 1
		if player.is_dead() or player.state == Player.State.FALL:
			land()
		elif ticks_left() == 0:
			Sfx.play(&"ears_spent")
			land()
		elif Clock.tick - _last_flap_tick >= _beat():
			_flap()
	var was_up := _lift > 0.0
	_lift = move_toward(_lift, _height(), _haste())
	_grip = move_toward(_grip, 1.0 if flying and pulled else 0.0, GRIP)
	_vortex = BlackHole.under(get_tree(), player.global_position) if _grip > 0.0 else null
	if _vortex:
		_vortex.pull.fray(player.global_position + BODY_MIDDLE - Vector2(0.0, _lift))
	if was_up and _lift <= 0.0:
		player.leap.touch_down()
	# O personagem acabou de posicionar o desenho neste tick: sobe por cima.
	get_parent().position.y -= _lift
	if are_spread():
		get_parent().position += ArtTexture.pixel(_sway())
	# No chão, não há medalha nem sombra a desenhar.
	if was_up or _lift > 0.0:
		queue_redraw()
		player.queue_redraw()


func _exit_tree() -> void:
	land()


## Uma batida das orelhas, com o que ela levanta: poeira no chão, só ar no céu aberto e nada em
## cima do buraco negro, que engole o que houver.
func _flap() -> void:
	_last_flap_tick = Clock.tick
	Sfx.play(&"ears_flap_strong" if player.belt.is_soaring() else &"ears_flap")
	if is_ending():
		Sfx.play(&"ears_warning")
	if pulled:
		return
	if player.over_sky:
		OneShot.under(player, DRAFT, &"open", player.global_position + Player.SHADOW_CENTER)
	else:
		OneShot.spawn(player, POOF, &"puff", player.global_position, false)


func _beat() -> int:
	if player.belt.is_soaring():
		return pulled_beat_ticks if pulled or is_ending() else strong_beat_ticks
	return beat_ticks / 2 if is_ending() else beat_ticks


## A altura que ele procura agora.
func _height() -> float:
	if not flying:
		return 0.0
	return strong_height if player.belt.is_soaring() else lift_height


## Quanto a altura muda por tick. As x2 o erguem de um arranco.
func _haste() -> float:
	if _height() > lift_height:
		return maxf(1.0, (strong_height - _lift) * THRUST)
	return DESCENT if _lift > lift_height else 1.0


## O balanço da batida das x2: ele sobe com ela e desce até a seguinte.
func _sway() -> Vector2:
	var swell := sin(pow(beat_progress(), 0.6) * PI)
	var down := _grip * (SAG + STRUGGLE * (1.0 - swell)) - HEAVE * swell
	if not _vortex:
		return Vector2(0.0, down)
	var aside := (_vortex.eye - player.global_position).limit_length(TUG)
	return Vector2(0.0, down) + aside * _grip * (1.0 - swell)


## A medalha acima da cabeça, que se esvazia com o tempo de voo e pisca no fim dele.
func _draw() -> void:
	if not flying:
		return
	var warning := GameMath.ticks(warning_time)
	var clip := &"low" if is_ending() else &"drain"
	var whole := warning if is_ending() else GameMath.ticks(flight_time) - warning
	var left := ticks_left() if is_ending() else ticks_left() - warning
	var elapsed := (whole - left) * MEDAL.duration(clip) / maxi(whole, 1)
	var center := STRONG_MEDAL_CENTER if player.belt.is_soaring() else MEDAL_CENTER
	MEDAL.draw(self, MEDAL.frame(clip, elapsed), center)
