class_name GuardDog
extends Boss
## O cão de guarda, chefe do canil abandonado (dungeon 4, 2026-12-04): um
## cachorro enorme, marrom de ferrugem, de coleira de espinhos de ferro. É o
## exame do osso bumerangue.
##
## Ele não para de investir. Agacha com a direção travada (o aviso amarelo de
## sempre), corre reto pela sala, numa das quatro direções, até bater na
## parede, recupera o fôlego por um instante e investe de novo. Correndo,
## nada o fere: espada, chama e bomba só o fazem piscar em cinza.
##
## Só o osso bumerangue na cara, enquanto ele prepara ou corre a investida, o
## derruba: o osso tem de vir de frente, contra a direção da corrida. Derrubado,
## ele fica tonto por stun_time segundos, mais escuro e com estrelas na
## cabeça, e só então a espada fere, um golpe a cada hit_cooldown segundos.
## Depois ele levanta, procura o Giorgino e volta a investir. A vida dá de 3 a
## 4 derrubadas.
##
## Usa os estados do chefe comum: SLAM_RECOVER é o tempo derrubado, porque ele
## nunca dá a pancada no chão. O desenho é de perfil, virado para a direita,
## e vira para o lado da corrida.

const STAR_COLOR := Color(1.0, 0.88, 0.35, 1.0)
const STAR_OUTLINE := Color(0.12, 0.09, 0.12, 1.0)
## Ticks de uma volta das estrelas.
const STAR_TURN_TICKS := 48
## Ticks de corrida antes de contar a batida na parede.
const CRASH_GRACE_TICKS := 4
## Fração da velocidade da investida abaixo da qual ele bateu em algo.
const CRASH_SPEED_FRACTION := 0.35

## Segundos derrubado pelo osso.
@export_range(0.5, 5.0, 0.1) var stun_time := 2.0
## Segundos entre dois golpes que valem, derrubado.
@export_range(0.0, 2.0, 0.05) var hit_cooldown := 0.35
## Segundos parado depois de bater na parede, antes do próximo aviso.
@export_range(0.1, 3.0, 0.05) var crash_recover_time := 0.45
## Distância, em pixels, da base em que o osso conta como acerto.
@export_range(0.0, 48.0, 1.0) var bone_reach := 14.0

var _stun_until_tick := 0
var _last_position := Vector2.ZERO
## Ossos que já o acertaram ou passaram por ele, para cada lance contar uma
## vez.
var _bones_seen: Array[Object] = []


func _ready() -> void:
	super()
	_shell = false


func reset() -> void:
	super()
	_shell = false
	_stun_until_tick = 0
	_bones_seen.clear()
	_last_position = global_position


## Diz se ele está derrubado pelo osso.
func is_stunned() -> bool:
	return _state == State.SLAM_RECOVER


## Derrubado, a espada e a bomba ferem, uma vez a cada hit_cooldown. De pé,
## nada o fere.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	var now := Clock.tick
	if not is_stunned():
		_immune_tick = now
		Sfx.play(&"immune")
		return
	if now - _hit_tick < GameMath.ticks(hit_cooldown):
		return
	_take_damage(amount, kind)


func _update_state() -> void:
	var now := Clock.tick
	var moved := global_position - _last_position
	_last_position = global_position
	var to_player := _to_player()
	if to_player != Vector2.ZERO:
		_look = GameMath.snap_8(to_player)
	_check_bones()
	var elapsed := now - _state_tick
	match _state:
		State.DORMANT:
			if elapsed >= GameMath.ticks(wake_time):
				_start_windup()
		State.APPROACH:
			if elapsed >= GameMath.ticks(approach_time):
				_start_windup()
		State.CHARGE_WINDUP:
			if elapsed >= GameMath.ticks(charge_windup_time):
				_charge_landed = false
				velocity = _charge_direction * charge_speed * Enemy.SPEED_SCALE
				_enter(State.CHARGE)
		State.CHARGE:
			var expected := charge_speed * Enemy.SPEED_SCALE / Engine.physics_ticks_per_second
			var crashed := (
				elapsed > CRASH_GRACE_TICKS
				and moved.dot(_charge_direction) < expected * CRASH_SPEED_FRACTION
			)
			if crashed or elapsed >= GameMath.ticks(charge_time):
				velocity = Vector2.ZERO
				_enter(State.CHARGE_RECOVER)
		State.CHARGE_RECOVER:
			if elapsed >= GameMath.ticks(crash_recover_time):
				_start_windup()
		State.SLAM_RECOVER:
			if now >= _stun_until_tick:
				_enter(State.APPROACH)


## Agacha virado para o Giorgino, na direção das quatro mais perto dele.
func _start_windup() -> void:
	var to_player := _to_player()
	if absf(to_player.x) >= absf(to_player.y):
		_charge_direction = Vector2.RIGHT if to_player.x >= 0.0 else Vector2.LEFT
	else:
		_charge_direction = Vector2.DOWN if to_player.y >= 0.0 else Vector2.UP
	_enter(State.CHARGE_WINDUP)


## Procura o osso bumerangue junto da base. O osso bate nele como numa parede
## e volta, então o acerto conta também no tick em que o osso já virou.
func _check_bones() -> void:
	var base := (_base.shape as RectangleShape2D).size
	var area := Rect2(global_position + _base.position - base / 2.0, base).grow(bone_reach)
	for node: Node in get_tree().get_nodes_in_group("boomerangs"):
		var bone := node as Boomerang
		if bone == null or bone in _bones_seen:
			continue
		if not area.has_point(bone.global_position):
			continue
		_bones_seen.append(bone)
		_bone_hit(bone)
	# Esquece os ossos que já voltaram à mão.
	for index: int in range(_bones_seen.size() - 1, -1, -1):
		if not is_instance_valid(_bones_seen[index]):
			_bones_seen.remove_at(index)


## O osso só derruba de frente, durante o aviso ou a corrida.
func _bone_hit(bone: Boomerang) -> void:
	var charging := _state == State.CHARGE or _state == State.CHARGE_WINDUP
	if not charging or bone.direction.dot(_charge_direction) > -0.5:
		_immune_tick = Clock.tick
		Sfx.play(&"immune")
		return
	_stun_until_tick = Clock.tick + GameMath.ticks(stun_time)
	velocity *= 0.25
	Sfx.play(&"armor_break")
	_enter(State.SLAM_RECOVER)


## Correndo, olha para o lado da corrida. Fora dela, para o lado do Giorgino.
func _faces_left() -> bool:
	if _state == State.CHARGE or _state == State.CHARGE_WINDUP:
		if _charge_direction.x != 0.0:
			return _charge_direction.x < 0.0
	return _look.x < 0.0


## O cão não tem casca: o desenho é sempre o do corpo.
func _shell_texture() -> Texture2D:
	return _core_texture()


## Derrubado, três estrelas giram acima da cabeça.
func _draw() -> void:
	super()
	if not is_stunned():
		return
	var texture := _core_texture()
	var origin := _texture_offset(texture)
	var head_x := texture.get_width() * (0.25 if _faces_left() else 0.75)
	var center := origin + Vector2(head_x, texture.get_height() * 0.38)
	var turn := TAU * float(posmod(Clock.tick, STAR_TURN_TICKS)) / STAR_TURN_TICKS
	for index: int in 3:
		var angle := turn + TAU * index / 3.0
		var point := center + Vector2(cos(angle) * 16.0, sin(angle) * 5.0)
		_draw_star(point.round())


func _draw_star(point: Vector2) -> void:
	var outline := PackedVector2Array(
		[point + Vector2(0, -5), point + Vector2(2, -2), point + Vector2(5, 0)]
	)
	outline.append_array(
		[
			point + Vector2(2, 2),
			point + Vector2(0, 5),
			point + Vector2(-2, 2),
			point + Vector2(-5, 0),
			point + Vector2(-2, -2)
		]
	)
	draw_colored_polygon(outline, STAR_OUTLINE)
	var inner := PackedVector2Array()
	for vertex: Vector2 in outline:
		inner.append(point + (vertex - point) * 0.6)
	draw_colored_polygon(inner, STAR_COLOR)
