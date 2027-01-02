class_name Gorilla
extends Boss
## Chefe das Ruínas, a dungeon 3: o gorila dos quatro pilares. É o exame da mola forte. A luta é a
## que Marcelo desenhou em 2026-12-27, no lugar do cão de três cabeças, que foi guardar uma sala do
## Castelo final.
##
## Em cada canto da sala há um pilar (obstacles/perch.gd). Ele bate no peito, pula para um deles e
## de lá joga pedras e cocos (enemies/grenade.gd), onde a espada não chega. Depois da última, senta
## e cochila. Só então apanha, e só de quem subiu no pilar com o pulo da mola forte.
##
## Com doze_damage_cap de dano ele acorda, arma o tapa, com o mesmo aviso do golpe de quem cola nos
## outros chefes (enemies/cling.gd), e varre o pilar em volta. Quem não desce a tempo apanha. Dali
## ele pula para outro pilar, nunca para o que tem o Giorgino em cima. Se ninguém bate, ele acorda
## sozinho e muda de pilar, com o tapa só para quem estiver ao lado.
##
## Cochilando, ele não conta há quanto tempo o Giorgino está colado nele: a hora de bater é essa.
## Quem sobe antes, com ele ainda jogando, é empurrado para fora na hora: ele larga o que ia fazer,
## recolhe os braços num gesto curto e o joga do pilar. "Você só consegue ficar lá em cima se ele
## estiver dormindo" (Marcelo, 2026-12-27). O empurrão não tira vida, porque não dá tempo de fugir.
## Com menos vida, joga mais e mais depressa, e dorme menos.

enum Phase {
	DORMANT, DRUM, CROUCH, LEAP, LAND, WAIT, WINDUP, THROW, SIT, DOZE, RISE, WARN, SNAP, SHOVE
}

## As fases em que ele está sentado, de guarda baixa, e apanha.
const RESTING: Array[Phase] = [Phase.SIT, Phase.DOZE]
## As fases que ele larga para empurrar quem subiu.
const THROWING: Array[Phase] = [Phase.WAIT, Phase.WINDUP, Phase.THROW]
const ROCK := preload("res://enemies/gorilla_rock.tscn")
const COCONUT := preload("res://enemies/rock.tscn")
## Ticks batendo no peito, de se encolher para o pulo, do voo, do pouso, de armar o braço, do
## lance, de se sentar e de se levantar, os do desenho dele.
const DRUM_TICKS := 48
const CROUCH_TICKS := 14
const LEAP_TICKS := 42
const LAND_TICKS := 14
const WINDUP_TICKS := 24
const THROW_TICKS := 20
const SIT_TICKS := 24
const RISE_TICKS := 18
## O tick do lance em que a mão se abre, e onde a pedra e os cocos estão nele: quanto à frente dele
## quando se vê de lado, quanto de frente ou de costas, e a que altura do chão.
const RELEASE := 5
const ROCK_HAND := Vector3(44.0, 18.0, 65.0)
const COCONUT_HAND := Vector3(46.0, 18.0, 50.0)
## Ticks do empurrão inteiro, e o tick em que os braços se esticam.
const SHOVE_TICKS := 24
const SHOVE_RELEASE := 8
## Quanto o Giorgino jogado para fora sobe, e até onde vai depois da beira do pilar, em pixels. Ele
## só recupera o controle abaixo do alto do pilar, para não subir de novo sem tocar o chão.
const TOSS_HEIGHT := 12.0
const TOSS_REACH := 72.0
## Ticks de um ronco, e quantos antes de acordar ele começa a se mexer.
const SNORE_TICKS := 60
const STIR_TICKS := 44
## Altura do pulo de um pilar a outro, em pixels.
const LEAP_HEIGHT := 96.0
## Onde ele senta, a partir do meio do chão de cima do pilar.
const SEAT := Vector2(0.0, 16.0)
## O que ele joga em cada subida, com a vida cheia, com dois terços e com um terço: pedra (R) ou
## três cocos (C).
const VOLLEYS: Array[String] = ["RRCR", "RCRCR", "CRCRCR"]
## Quanto dois cocos caem dos lados do terceiro, em pixels.
const SPREAD := 56.0

@export_group("Gorila")
## Segundos entre um lance e outro, e segundos de cochilo, em cada terço da vida.
@export var throw_gaps: Array[float] = [0.5, 0.4, 0.3]
@export var doze_times: Array[float] = [5.5, 4.8, 4.2]
## Segundos à frente do Giorgino, no passo dele, em que os cocos caem.
@export_range(0.0, 1.0, 0.05) var coconut_lead := 0.5
## Dano que ele aceita num cochilo antes de acordar.
@export_range(1, 60, 1) var doze_damage_cap := 6

var _phase := Phase.DORMANT
var _phase_tick := 0
## O pilar em que ele está ou para onde pula, e de onde.
var _perch: Perch
var _from := Vector2.ZERO
## Quantas vezes ele já mudou de pilar, e os pilares, do que ele deixou há mais tempo ao de agora.
var _hops := 0
var _route: Array[Perch] = []
## Em que terço da vida ele chegou ao pilar, 0 com ela cheia, e o que falta jogar dali.
var _mood := 0
var _volley := ""
## O gesto do lance de agora: a pedra vai com as duas mãos, e os cocos, com uma (toss).
var _gesture := &"throw"
var _doze_damage := 0


func reset() -> void:
	super()
	if _defeated:
		return
	_perch = null
	_hops = 0
	_route.clear()
	_volley = ""
	_doze_damage = 0
	art.lift = 0.0
	_set_phase(Phase.DORMANT)


## Verdadeiro sentado no pilar, quando ele apanha.
func is_down() -> bool:
	return _phase in RESTING


## Só sentado ele apanha, só de quem está no mesmo pilar e até o limite do cochilo.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _defeated:
		return
	if not is_down() or not _is_visited():
		_refuse()
		return
	var before := health
	_take_damage(mini(amount, doze_damage_cap - _doze_damage), kind)
	_doze_damage += before - health
	if not _defeated and _doze_damage >= doze_damage_cap:
		_wake()


## Se o Giorgino está em cima do pilar dele.
func _is_visited() -> bool:
	var player := Player.find(get_tree())
	if not player or player.is_dead():
		return false
	return _perch != null and Perch.under(player) == _perch


func _physics_process(_delta: float) -> void:
	if _defeated:
		return
	if _phase in THROWING and _is_visited():
		_face_player()
		_set_phase(Phase.SHOVE)
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.DORMANT:
			if elapsed >= GameMath.ticks(wake_time):
				Sfx.play(wake_sound, self)
				_set_phase(Phase.DRUM)
		Phase.DRUM:
			if elapsed >= DRUM_TICKS:
				_crouch()
		Phase.CROUCH:
			if elapsed >= CROUCH_TICKS:
				Sfx.play(&"ape_leap", self)
				_let_pass()
				_set_phase(Phase.LEAP)
		Phase.LEAP:
			_fly(float(elapsed) / LEAP_TICKS)
			if elapsed >= LEAP_TICKS:
				_land()
		Phase.LAND:
			if elapsed >= LAND_TICKS:
				_mood = clampi(3 - ceili(3.0 * health / max_health), 0, VOLLEYS.size() - 1)
				_volley = VOLLEYS[_mood]
				_set_phase(Phase.WAIT)
		Phase.WAIT:
			if elapsed >= GameMath.ticks(throw_gaps[_mood]):
				_wind_up()
		Phase.WINDUP:
			if elapsed >= WINDUP_TICKS:
				_set_phase(Phase.THROW)
		Phase.THROW:
			if elapsed == RELEASE:
				_throw()
			if elapsed >= THROW_TICKS:
				_go_on()
		Phase.SIT:
			if elapsed >= SIT_TICKS:
				_set_phase(Phase.DOZE)
		Phase.DOZE:
			_doze(elapsed)
		Phase.RISE:
			if elapsed >= RISE_TICKS:
				_after_rise()
		Phase.WARN:
			_face_player()
			if elapsed >= GameMath.ticks(Cling.WARNING):
				_snap()
				_set_phase(Phase.SNAP)
		Phase.SNAP:
			if elapsed >= SNAP_TICKS:
				_crouch()
		Phase.SHOVE:
			if elapsed == SHOVE_RELEASE:
				Sfx.play(snap_sound, self)
				if _is_visited():
					_toss()
			if elapsed >= SHOVE_TICKS:
				_go_on()
	if _phase != Phase.LEAP:
		_bar_again()
	_keep_player_in()
	_update_visuals()


func _set_phase(phase: Phase) -> void:
	_phase = phase
	_phase_tick = Clock.tick


## Escolhe o pilar e se encolhe virado para ele.
func _crouch() -> void:
	_perch = _next_perch()
	_from = global_position
	_look = GameMath.snap_8(_seat() - _from)
	_drawn_look = _look
	_set_phase(Phase.CROUCH)


## Um dos outros pilares, menos o que tem o Giorgino em cima. Ele vai ora ao que deixou há mais
## tempo, ora ao seguinte: passa por todos, e a ordem não se decora de saída.
func _next_perch() -> Perch:
	if not _route:
		_route = Perch.all(self)
	var visited := Perch.under(Player.find(get_tree()))
	var free := _route.filter(
		func(perch: Perch) -> bool: return perch != _perch and perch != visited
	)
	_hops += 1
	var next: Perch = free[_hops % 2]
	_route.erase(next)
	_route.append(next)
	return next


func _seat() -> Vector2:
	return _perch.floor_area().get_center() + SEAT


## No ar, num arco. A sombra segue pelo chão.
func _fly(share: float) -> void:
	var t := minf(share, 1.0)
	global_position = _from.lerp(_seat(), t)
	art.lift = LEAP_HEIGHT * 4.0 * t * (1.0 - t)


func _land() -> void:
	art.lift = 0.0
	Sfx.play(&"ape_land", self)
	Shake.start(self, 3.0)
	_stir()
	_set_phase(Phase.LAND)


## O braço se arma, com um som para a pedra e outro para os cocos.
func _wind_up() -> void:
	_face_player()
	_gesture = &"throw" if _volley[0] == "R" else &"toss"
	Sfx.play(&"ape_throw_warn" if _volley[0] == "R" else &"ape_coco_warn", self)
	_set_phase(Phase.WINDUP)


## A pedra cai onde o Giorgino está, e os cocos, em leque, onde ele vai estar.
func _throw() -> void:
	var player := Player.find(get_tree())
	if not player:
		return
	Sfx.play(&"ape_throw", self)
	var what := _volley[0]
	_volley = _volley.substr(1)
	if what == "R":
		_launch(ROCK, ROCK_HAND, player.global_position)
		return
	var target := player.global_position + player.velocity * coconut_lead
	var aside := (target - global_position).normalized().orthogonal() * SPREAD
	for side: int in [-1, 0, 1]:
		_launch(COCONUT, COCONUT_HAND, target + aside * side)


func _launch(what: PackedScene, hand: Vector3, target: Vector2) -> void:
	var thrown := what.instantiate() as Grenade
	FloorEffects.of(self).add_child(thrown)
	var inside := arena.grow(-ChapterMap.TILE / 2.0)
	# À frente dele, no lado em que a folha o mostra (SpriteSheet.clip_for).
	var from := global_position + Vector2(0.0, signf(_drawn_look.y) * hand.y)
	if absf(_drawn_look.x) > absf(_drawn_look.y):
		from = global_position + Vector2(signf(_drawn_look.x) * hand.x, 0.0)
	thrown.launch(from, hand.z, target.clamp(inside.position, inside.end))


## Joga a seguinte ou, sem mais nenhuma, senta cansado.
func _go_on() -> void:
	if _volley:
		_set_phase(Phase.WAIT)
		return
	_doze_damage = 0
	Sfx.play(&"ape_tired", self)
	_set_phase(Phase.SIT)


## Ronca, se mexe no fim e acorda sozinho.
func _doze(elapsed: int) -> void:
	var left := GameMath.ticks(doze_times[_mood]) - elapsed
	if left == STIR_TICKS:
		Sfx.play(&"ape_stir", self)
	elif left > STIR_TICKS and elapsed % SNORE_TICKS == 0:
		Sfx.play(&"ape_snore", self)
	if left <= 0:
		_wake()


func _wake() -> void:
	_set_phase(Phase.RISE)


## De pé, dá o tapa em quem está no pilar com ele ou vai embora.
func _after_rise() -> void:
	if _is_visited():
		_warn_snap()
	else:
		_crouch()


func _warn_snap() -> void:
	super()
	_set_phase(Phase.WARN)


## Quem já pulou do pilar não apanha, mesmo perto. Quem ficou apanha e cai dele.
func _snap() -> void:
	Sfx.play(snap_sound, self)
	if _is_visited():
		Player.find(get_tree()).take_hit(snap_damage, _look)
		_toss()


## Joga o Giorgino do pilar para o chão da sala, pelo lado mais longe do gorila entre os que têm
## chão embaixo.
func _toss() -> void:
	var player := Player.find(get_tree())
	var away := player.global_position - global_position
	var map := Chapter.find(get_tree()).map
	var way := Vector2.ZERO
	for side: Vector2 in [Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT, Vector2.UP]:
		var foot := _perch.way_down(player.global_position, side, Vector2.ONE * Perch.CLEAR)
		if map.is_firm(ChapterMap.cell_of(foot)):
			if not way or away.dot(side) > away.dot(way):
				way = side
	var edge := _perch.floor_area().get_support(way)
	var run := (edge - player.global_position).dot(way) + TOSS_REACH
	player.leap.hop(TOSS_HEIGHT, &"land")
	player.add_impact_velocity(way * sqrt(2.0 * player.friction * run) - player.velocity)


## A sequência de cada fase.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _phase_tick
	var left := SpriteSheet.ENDLESS
	var clip := &"idle"
	if _phase in [Phase.LAND, Phase.WAIT, Phase.WINDUP]:
		_face_player()
	match _phase:
		Phase.DORMANT:
			clip = &"rest"
			left = GameMath.ticks(wake_time) - elapsed
		Phase.DRUM:
			clip = &"drum"
		Phase.CROUCH:
			clip = &"leap_windup"
		Phase.LEAP:
			clip = &"leap"
		Phase.LAND:
			clip = &"land"
		Phase.WINDUP:
			clip = &"throw_windup" if _gesture == &"throw" else &"toss_windup"
		Phase.THROW:
			clip = _gesture
		Phase.SIT:
			clip = &"sit"
		Phase.DOZE:
			clip = &"doze"
			if GameMath.ticks(doze_times[_mood]) - elapsed <= STIR_TICKS:
				clip = &"stir"
				elapsed += STIR_TICKS - GameMath.ticks(doze_times[_mood])
		Phase.RISE:
			clip = &"rise"
		Phase.WARN:
			clip = &"snap_windup"
		Phase.SNAP:
			clip = &"snap"
		Phase.SHOVE:
			clip = &"shove"
	var warning := _phase in [Phase.WINDUP, Phase.WARN]
	_show(clip, _drawn_look, elapsed, left, Hit.NO_FLASH, warning)
