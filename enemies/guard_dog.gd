class_name GuardDog
extends Boss
## O cão de guarda, chefe do canil abandonado (dungeon 4, 2026-12-04): um
## cachorro enorme, marrom de ferrugem, de coleira de espinhos de ferro. É o
## exame do frisbee.
##
## Ele não para de investir. Trota de lado até ficar na reta do Giorgino, agacha
## com a direção travada (o aviso amarelo de sempre), corre reto pela sala, numa
## das quatro direções, até bater na parede, recupera o fôlego por um instante e
## procura a reta de novo. Correndo, nada o fere: espada, chama e bomba só o fazem
## piscar em cinza.
##
## Só o frisbee na cara, enquanto ele prepara ou corre a investida, o
## derruba: ele tem de vir de frente, contra a direção da corrida. Derrubado,
## ele fica tonto por stun_time segundos, mais escuro e com estrelas na
## cabeça, e só então a espada fere, um golpe a cada hit_cooldown segundos.
## Depois ele levanta, toma distância e volta a investir, mais bravo: cada
## derrubada encurta o aviso, até min_windup_time. A vida dá de 3 a 4 derrubadas.
##
## Usa os estados do chefe comum: SLAM_RECOVER é o tempo derrubado, porque ele
## nunca dá a pancada no chão.

## Ticks de corrida antes de contar a batida na parede.
const CRASH_GRACE_TICKS := 4
## Fração da velocidade da investida abaixo da qual ele bateu em algo.
const CRASH_SPEED_FRACTION := 0.35
## Quanto, em pixels, ele pode estar fora da reta do Giorgino e já agachar.
const LANE_SLACK := 6.0
## Quanto o focinho passa da base, em pixels. Correndo, ele morde até quem se encolhe no
## vão da porta, onde a base dele não entra.
const SNOUT := 20.0

## Segundos derrubado pelo frisbee.
@export_range(0.5, 5.0, 0.1) var stun_time := 2.0
## Segundos entre dois golpes que valem, derrubado.
@export_range(0.0, 2.0, 0.05) var hit_cooldown := 0.35
## Segundos parado depois de bater na parede, antes do próximo aviso.
@export_range(0.1, 3.0, 0.05) var crash_recover_time := 0.45
## Distância, em pixels, da base em que o frisbee conta como acerto.
@export_range(0.0, 48.0, 1.0) var disc_reach := 14.0
## Segundos tomando distância do Giorgino depois de levantar.
@export_range(0.0, 3.0, 0.05) var retreat_time := 0.9
## Segundos que cada derrubada tira do aviso, e o aviso mais curto de todos, que ainda dá
## tempo de sair da frente andando.
@export_range(0.0, 1.0, 0.05) var windup_step := 0.1
@export_range(0.1, 3.0, 0.05) var min_windup_time := 0.6

var _stun_until_tick := 0
var _retreat_until_tick := 0
var _retreat_way := Vector2.UP
var _falls := 0
var _last_position := Vector2.ZERO
## Frisbees que já o acertaram ou passaram por ele, para cada lance contar uma
## vez.
var _discs_seen: Array[Object] = []


func _ready() -> void:
	super()
	_shell = false


func reset() -> void:
	super()
	_shell = false
	_stun_until_tick = 0
	_retreat_until_tick = 0
	_falls = 0
	_discs_seen.clear()
	_last_position = global_position


## Diz se ele está derrubado pelo frisbee.
func is_stunned() -> bool:
	return _state == State.SLAM_RECOVER


## Derrubado, a espada e a bomba ferem, uma vez a cada hit_cooldown. De pé,
## nada o fere.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if not is_stunned():
		_refuse()
	elif Clock.tick - _hit_tick >= GameMath.ticks(hit_cooldown):
		_take_damage(amount, kind)


func _update_state() -> void:
	var moved := global_position - _last_position
	_last_position = global_position
	_face_player()
	_check_discs()
	var elapsed := Clock.tick - _state_tick
	var over := elapsed >= _state_ticks()
	match _state:
		State.DORMANT, State.CHARGE_RECOVER:
			if over:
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
				_retreat_until_tick = Clock.tick + GameMath.ticks(retreat_time)
				_retreat_way = _way_out()
				_enter(State.APPROACH)


func _state_ticks() -> int:
	match _state:
		State.CHARGE_WINDUP:
			return GameMath.ticks(maxf(charge_windup_time - windup_step * _falls, min_windup_time))
		State.CHARGE_RECOVER:
			return GameMath.ticks(crash_recover_time)
		State.SLAM_RECOVER:
			return _stun_until_tick - _state_tick
	return super()


## Agacha virado para o Giorgino, na direção das quatro mais perto dele.
func _start_windup() -> void:
	_charge_direction = GameMath.snap_4(_gap())
	_enter(State.CHARGE_WINDUP)


## Do meio da base até o Giorgino.
func _gap() -> Vector2:
	return _to_player() - _base.position


## O que falta andar de lado para a investida reta passar por cima do Giorgino. Zero já
## na reta. Sem isso ele ia e vinha entre duas paredes, na mesma linha, sem nunca ameaçar
## quem ficava duas casas ao lado.
func _off_lane() -> Vector2:
	var gap := _gap()
	var aside := gap - gap * GameMath.snap_4(gap).abs()
	return aside if aside.length() > LANE_SLACK else Vector2.ZERO


func _is_retreating() -> bool:
	return Clock.tick < _retreat_until_tick


## Para onde ele toma distância: para longe do Giorgino ou, com a parede nas costas, para
## o lado que tem mais sala.
func _way_out() -> Vector2:
	var away := -GameMath.snap_4(_gap())
	var best := away
	for way: Vector2 in [away.orthogonal(), -away.orthogonal()]:
		if _room_ahead(way) > _room_ahead(best):
			best = way
	return best


## Pixels livres até a parede, contados só até onde ele chega nesse tempo.
func _room_ahead(way: Vector2) -> float:
	var wall := arena.get_center() + arena.size * way / 2.0
	var room := (wall - _base.global_position).dot(way)
	return minf(room, walk_speed * SPEED_SCALE * retreat_time)


## Entre uma investida e outra, ele olha para onde trota: para longe, logo depois de
## levantar, e depois para a reta do Giorgino.
func _face_player() -> void:
	super()
	if _state != State.APPROACH:
		return
	if _is_retreating():
		_look = _retreat_way
	elif _off_lane() != Vector2.ZERO:
		_look = _off_lane().normalized()
	_drawn_look = _look


## A mordida vai do corpo até a ponta do focinho.
func _check_charge_hit() -> void:
	var ahead := _charge_direction * SNOUT
	_reach.size = (_base.shape as RectangleShape2D).size + REACH_MARGIN + ahead.abs()
	var probe := Probe.new(_reach, _base.global_position + ahead / 2.0, [get_rid()])
	for target: Object in probe.touched(self, 32):
		if target is Player:
			(target as Player).take_hit(charge_damage, _charge_direction)
			_charge_landed = true


## Procura o frisbee junto da base. O frisbee bate nele como numa parede
## e volta, então o acerto conta também no tick em que o frisbee já virou.
func _check_discs() -> void:
	var base := (_base.shape as RectangleShape2D).size
	var area := Rect2(global_position + _base.position - base / 2.0, base).grow(disc_reach)
	for node: Node in get_tree().get_nodes_in_group("boomerangs"):
		var disc := node as Boomerang
		if disc == null or disc in _discs_seen:
			continue
		if not area.has_point(disc.global_position):
			continue
		_discs_seen.append(disc)
		_disc_hit(disc)
	# Esquece os que já voltaram à mão.
	for index: int in range(_discs_seen.size() - 1, -1, -1):
		if not is_instance_valid(_discs_seen[index]):
			_discs_seen.remove_at(index)


## O frisbee só derruba de frente, durante o aviso ou a corrida.
func _disc_hit(disc: Boomerang) -> void:
	var charging := _state == State.CHARGE or _state == State.CHARGE_WINDUP
	if not charging or disc.direction.dot(_charge_direction) > -0.5:
		_refuse()
		return
	_falls += 1
	_stun_until_tick = Clock.tick + GameMath.ticks(stun_time)
	velocity *= 0.25
	Sfx.play(&"bonk", self)
	_enter(State.SLAM_RECOVER)


## Derrubado, fica deitado, tonto, com estrelas em volta da cabeça.
func _update_visuals() -> void:
	art.dizzy = is_stunned()
	if not is_stunned():
		super()
		return
	var elapsed := Clock.tick - _state_tick
	_show(&"stunned", _drawn_look, elapsed, _state_ticks() - elapsed, Hit.TIRED_FLASH)
