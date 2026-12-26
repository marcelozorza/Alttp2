class_name Panther
extends Boss
## A pantera, chefe do canil abandonado (dungeon 4). É o exame do frisbee.
##
## Ela não para de investir. Trota de lado até ficar na reta do Giorgino, agacha
## com a direção travada (o aviso amarelo de sempre), corre reto pela sala, numa
## das quatro direções, até bater na parede, recupera o fôlego por um instante e
## procura a reta de novo. Eriçada, nada a fere: espada, chama, bomba e frisbee só a fazem
## piscar em cinza.
##
## O que a abre está na sala, e não nela (pedido de Marcelo em 2026-12-26). No meio de cada
## parede sem porta há um encaixe na forma do frisbee (mechanics/disc_socket.gd). Enquanto o
## frisbee está preso num deles, ela fica parada, de olhos nele, e só então a espada fere, um
## golpe a cada hit_cooldown segundos. Quando ele se solta, ela toma distância e volta a
## investir, mais brava: cada vez encurta o aviso, até min_windup_time. A vida dá de 3 a 4
## vezes.
##
## Até ela ser pega pela primeira vez, cada golpe que ela rebate solta um fio de centelhas
## até os encaixes abertos, que se acendem.
##
## Até 2026-12-26 o chefe era um cão de guarda, e o frisbee na cara dele o derrubava.
##
## Usa os estados do chefe comum: SLAM_RECOVER é o tempo em que ela olha o frisbee, porque
## ela nunca dá a pancada no chão.

## Ticks de corrida antes de contar a batida na parede.
const CRASH_GRACE_TICKS := 4
## Fração da velocidade da investida abaixo da qual ela bateu em algo.
const CRASH_SPEED_FRACTION := 0.35
## Quanto, em pixels, ela pode estar fora da reta do Giorgino e já agachar.
const LANE_SLACK := 6.0
## Quanto o focinho passa da base, em pixels. Correndo, ela morde até quem se encolhe no
## vão da porta, onde a base dela não entra.
const SNOUT := 20.0
## Ticks entre uma vez e outra em que ela aponta os encaixes.
const POINT_TICKS := 90
## Ticks entre a trava do encaixe, que fecha no sexto, e a voz dela, que sumiria atrás.
const PURR_LAG := 10
## O meio do corpo, a partir dos pés, de onde saem e aonde chegam os fios de centelhas.
const HEART := Vector2(0.0, -24.0)

## Segundos entre dois golpes que valem, com ela de olhos no frisbee.
@export_range(0.0, 2.0, 0.05) var hit_cooldown := 0.35
## Segundos parado depois de bater na parede, antes do próximo aviso.
@export_range(0.1, 3.0, 0.05) var crash_recover_time := 0.45
## Segundos tomando distância do Giorgino depois de morder e de o frisbee se soltar.
@export_range(0.0, 3.0, 0.05) var retreat_time := 0.9
## Segundos que cada vez tira do aviso, e o aviso mais curto de todos, que ainda dá
## tempo de sair da frente andando.
@export_range(0.0, 1.0, 0.05) var windup_step := 0.1
@export_range(0.1, 3.0, 0.05) var min_windup_time := 0.6

var _charm_until_tick := 0
var _retreat_until_tick := 0
var _retreat_way := Vector2.UP
## Quantas vezes o frisbee já a prendeu nesta luta.
var _charms := 0
var _point_tick := -POINT_TICKS
var _last_position := Vector2.ZERO


func _ready() -> void:
	super()
	_shell = false


func reset() -> void:
	super()
	_shell = false
	_charm_until_tick = 0
	_retreat_until_tick = 0
	_charms = 0
	_last_position = global_position
	DiscSocket.set_all(self, false)


## Diz se ela está parada, de olhos no frisbee preso.
func is_charmed() -> bool:
	return _state == State.SLAM_RECOVER


## Só enquanto ela olha o frisbee a espada e a bomba ferem, uma vez a cada hit_cooldown.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if not is_charmed():
		_refuse()
		_point_at_sockets()
	elif Clock.tick - _hit_tick >= GameMath.ticks(hit_cooldown):
		_take_damage(amount, kind)


## Mostra, sem texto, onde está o que a abre. Quem já descobriu não precisa mais.
func _point_at_sockets() -> void:
	if _charms == 0 and Clock.tick - _point_tick >= POINT_TICKS:
		_point_tick = Clock.tick
		DiscSocket.point_from(self, _heart())


func _heart() -> Vector2:
	return global_position + HEART


func _update_state() -> void:
	var moved := global_position - _last_position
	_last_position = global_position
	_face_player()
	var elapsed := Clock.tick - _state_tick
	var over := elapsed >= _state_ticks()
	var socket := DiscSocket.holding(self)
	if socket and not is_charmed():
		_watch_disc(socket)
		return
	match _state:
		State.DORMANT:
			if over:
				DiscSocket.set_all(self, true)
				_enter(State.APPROACH)
		State.CHARGE_RECOVER:
			if over:
				if _charge_landed:
					_start_retreat()
				_enter(State.APPROACH)
		State.APPROACH:
			if over or not _is_retreating() and _off_lane() == Vector2.ZERO:
				_start_windup()
		State.CHARGE_WINDUP:
			if over:
				_charge()
		State.CHARGE:
			var expected := charge_speed * SPEED_SCALE / Engine.physics_ticks_per_second
			var crashed := (
				elapsed > CRASH_GRACE_TICKS
				and moved.dot(_charge_direction) < expected * CRASH_SPEED_FRACTION
			)
			if crashed or over:
				velocity = Vector2.ZERO
				if crashed:
					Sfx.play(&"wall_slam", self)
				_enter(State.CHARGE_RECOVER)
		State.SLAM_RECOVER:
			if over:
				_start_retreat()
				_enter(State.APPROACH)


## O frisbee acaba de se prender: ela para onde está e se vira para ele até ele se soltar.
func _watch_disc(socket: DiscSocket) -> void:
	_charms += 1
	_charm_until_tick = Clock.tick + socket.ticks_left()
	velocity *= 0.25
	_look = GameMath.snap_8(socket.heart() - _heart())
	_drawn_look = _look
	SparkThread.run(self, socket.heart(), _heart(), &"torch")
	_enter(State.SLAM_RECOVER)


func _state_ticks() -> int:
	match _state:
		State.CHARGE_WINDUP:
			return _windup_ticks()
		State.CHARGE_RECOVER:
			return GameMath.ticks(crash_recover_time)
		State.SLAM_RECOVER:
			return _charm_until_tick - _state_tick
	return super()


## O aviso, mais curto a cada vez que o frisbee a prendeu.
func _windup_ticks() -> int:
	return GameMath.ticks(maxf(charge_windup_time - windup_step * _charms, min_windup_time))


## Agacha virada para o Giorgino, na direção das quatro mais perto dele.
func _start_windup() -> void:
	_charge_direction = GameMath.snap_4(_gap())
	_enter(State.CHARGE_WINDUP)


## Do meio da base até o Giorgino.
func _gap() -> Vector2:
	return _to_player() - _base.position


## O que falta andar de lado para a investida reta passar por cima do Giorgino. Zero já
## na reta. Sem isso ela ia e vinha entre duas paredes, na mesma linha, sem nunca ameaçar
## quem ficava duas casas ao lado.
func _off_lane() -> Vector2:
	var gap := _gap()
	var aside := gap - gap * GameMath.snap_4(gap).abs()
	return aside if aside.length() > LANE_SLACK else Vector2.ZERO


## Depois de morder, e depois de o frisbee se soltar, ela se afasta. Sem isso, quem ela
## arremessasse no vão da porta ficaria preso atrás do corpo dela, mordido sem parar.
func _start_retreat() -> void:
	_retreat_until_tick = Clock.tick + GameMath.ticks(retreat_time)
	_retreat_way = _way_out()


func _is_retreating() -> bool:
	return Clock.tick < _retreat_until_tick


## Para onde ela toma distância: para longe do Giorgino ou, com a parede nas costas, para
## o lado que tem mais sala.
func _way_out() -> Vector2:
	var away := -GameMath.snap_4(_gap())
	var best := away
	for way: Vector2 in [away.orthogonal(), -away.orthogonal()]:
		if _room_ahead(way) > _room_ahead(best):
			best = way
	return best


## Pixels livres até a parede, contados só até onde ela chega nesse tempo.
func _room_ahead(way: Vector2) -> float:
	var wall := arena.get_center() + arena.size * way / 2.0
	var room := (wall - _base.global_position).dot(way)
	return minf(room, walk_speed * SPEED_SCALE * retreat_time)


## Entre uma investida e outra, ela olha para onde trota: para longe, enquanto toma
## distância, e depois para a reta do Giorgino. O frisbee no ar puxa os olhos dela, se ele não
## está atrás.
func _face_player() -> void:
	if is_charmed():
		return
	super()
	if _state != State.APPROACH:
		return
	if _is_retreating():
		_look = _retreat_way
	elif _off_lane() != Vector2.ZERO:
		_look = _off_lane().normalized()
	_drawn_look = _look
	for disc: Boomerang in get_tree().get_nodes_in_group("boomerangs"):
		var toward := disc.global_position - _heart()
		if toward.dot(_look) > 0.0:
			_drawn_look = GameMath.snap_8(toward)


## A mordida vai do corpo até a ponta do focinho.
func _check_charge_hit() -> void:
	var ahead := _charge_direction * SNOUT
	_reach.size = (_base.shape as RectangleShape2D).size + REACH_MARGIN + ahead.abs()
	var probe := Probe.new(_reach, _base.global_position + ahead / 2.0, [get_rid()])
	for target: Object in probe.touched(self, 32):
		if target is Player:
			(target as Player).take_hit(charge_damage, _charge_direction)
			_charge_landed = true


func _play_state_sounds() -> void:
	super()
	if is_charmed() and Clock.tick - _state_tick == PURR_LAG:
		Sfx.play(&"panther_charmed", self)


func _die() -> void:
	DiscSocket.set_all(self, false)
	super()


## Presa pelo frisbee, ela fica com a cor cheia, porque não está cansada.
func _update_visuals() -> void:
	if not is_charmed():
		super()
		return
	var elapsed := Clock.tick - _state_tick
	_show(&"stunned", _drawn_look, elapsed, _state_ticks() - elapsed)
