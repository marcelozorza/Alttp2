class_name Pursuit
extends RefCounted
## Por onde um inimigo comum chega ao Giorgino (2026-12-24).
##
## Com o caminho livre, ele vem direto, numa das 8 direções, como sempre veio. Com uma
## parede, um degrau ou um buraco no meio, ele dá a volta (world/chapter/room_paths.gd).
## Sem volta possível, ou longa demais, ele volta para o lugar dele e fica olhando. Por
## vontade própria, ninguém entra num buraco: só o bote, o golpe e o vento jogam lá dentro.

enum Course { STRAIGHT, THREAD, AROUND, HOME, STAND }

## Ticks entre uma decisão e a seguinte, e entre um caminho e o seguinte.
const PLAN_TICKS := 8
const ROUTE_TICKS := 30
## Quanto da frente dele tem de estar livre para um passo numa das 8 direções, em pixels.
const STEP_AHEAD := 24.0
## Perto assim do Giorgino, ele vem direto mesmo raspando na parede.
const NEAR := 48.0
## Distância do meio da casa em que ele já segue para a próxima. Quem é largo passa rente à
## quina, e precisa chegar mais perto.
const ARRIVED := 6.0
const WIDE_ARRIVED := 1.5
## Folga entre o corpo e o que está ao lado, para quem anda rente à parede. É menos que a
## distância em que o Godot segura um corpo do outro.
const SLIM := Vector2(0.1, 0.1)
## Andou menos que isto entre uma decisão e outra, em pixels, e ele está preso numa quina.
const STUCK := 1.0
## Altura acima da base em que ele olha para o Giorgino, para o chão não contar.
const EYES := Vector2(0.0, -3.0)
## Folga entre os pés dele e a beira de um buraco, e quanto da ponta do caminho pode raspar
## numa: o Giorgino às vezes está bem na beira.
const RIM := Vector2(6.0, 6.0)
const RIM_SLACK := 8.0
## Quantas vezes a vista dele o caminho pode ter.
const PATIENCE := 1.5
## Casas à frente em que ele corta caminho.
const SHORTCUT := 6
## O que barra o caminho de qualquer um.
const SOLID := Layers.SCENERY | Layers.ANCHORED
## Mais largo que isto, ele não passa num corredor de uma casa.
const WIDE := float(ChapterMap.TILE)

var _enemy: Enemy
var _body: CollisionShape2D
var _shape := RectangleShape2D.new()
var _feet := RectangleShape2D.new()
var _gait := RoomPaths.Gait.WALK
var _arrival := ARRIVED
var _course := Course.STAND
var _point := Vector2.ZERO
var _next_plan := 0
var _next_route := 0
var _was_at := Vector2.INF


func _init(enemy: Enemy, body: CollisionShape2D) -> void:
	_enemy = enemy
	_body = body
	var size := (body.shape as RectangleShape2D).size
	_shape.size = size - SLIM
	_feet.size = RIM
	if enemy.hover:
		_gait = RoomPaths.Gait.FLY
	elif size.x > WIDE:
		_gait = RoomPaths.Gait.WIDE
		_arrival = WIDE_ARRIVED


## Esquece o caminho, para quem volta ao começo.
func forget() -> void:
	_next_plan = 0
	_next_route = 0
	_was_at = Vector2.INF


## Ele parou de vir (golpe, atordoado, bote, fora de vista). Sem isto, ao voltar a vir ele
## comparava o lugar de agora com o de antes da parada, se achava preso numa quina e recuava
## até o meio da casa à toa (2027-01-01).
func pause() -> void:
	_was_at = Vector2.INF


## Para onde ele anda agora. Zero, ele fica onde está.
func heading(to_player: Vector2) -> Vector2:
	var arrived := _is_en_route() and _middle().distance_to(_point) < _arrival
	if Clock.tick >= _next_plan or arrived:
		_plan(to_player, arrived)
	match _course:
		Course.STRAIGHT:
			return GameMath.snap_8(to_player)
		Course.THREAD:
			return to_player.normalized()
		Course.AROUND, Course.HOME:
			return _middle().direction_to(_point)
	return Vector2.ZERO


## Se não há nada entre ele e o Giorgino, para o bote não sair contra a parede nem por
## cima do buraco.
func is_clear(to_player: Vector2) -> bool:
	var from := _enemy.global_position + EYES
	var ray := PhysicsRayQueryParameters2D.create(
		from, _enemy.global_position + to_player, SOLID, _spared()
	)
	if not _enemy.get_world_2d().direct_space_state.intersect_ray(ray).is_empty():
		return false
	return stays_firm(to_player)


func _is_en_route() -> bool:
	return _course == Course.AROUND or _course == Course.HOME


func _middle() -> Vector2:
	return _body.global_position


## O corpo dele e o do Giorgino não barram nada.
func _spared() -> Array[RID]:
	var spared: Array[RID] = [_enemy.get_rid()]
	var player := Player.find(_enemy.get_tree())
	if player:
		spared.append(player.get_rid())
	return spared


func _plan(to_player: Vector2, arrived: bool) -> void:
	_next_plan = Clock.tick + PLAN_TICKS
	var stuck := not arrived and _course != Course.STAND and _middle().distance_to(_was_at) < STUCK
	_was_at = Vector2.INF if arrived else _middle()
	var near := to_player.length() < NEAR
	if stuck:
		_back_off()
	elif is_clear(to_player) if near else _fits(to_player):
		var step := GameMath.snap_8(to_player) * minf(STEP_AHEAD, to_player.length())
		_course = Course.STRAIGHT if near or _fits(step) else Course.THREAD
		_next_route = 0
	elif arrived or Clock.tick >= _next_route:
		_find_way()


## Preso numa quina, ele volta ao meio da casa em que está antes de seguir.
func _back_off() -> void:
	var chapter := Chapter.find(_enemy.get_tree())
	if not chapter:
		return
	_course = Course.AROUND
	_point = chapter.paths.spot(_middle(), _gait)
	_next_plan = Clock.tick + 2 * PLAN_TICKS
	_next_route = 0


func _find_way() -> void:
	_next_route = Clock.tick + ROUTE_TICKS
	var chapter := Chapter.find(_enemy.get_tree())
	if not chapter:
		_course = Course.STRAIGHT
		return
	var way := chapter.paths.to_player(_middle(), _gait)
	if way and _length(way) <= _enemy.sight_range * PATIENCE:
		_course = Course.AROUND
		_point = _next_point(way)
		return
	way = chapter.paths.to_point(_middle(), _enemy.home() + _body.position, _gait)
	_course = Course.HOME if way.size() > 1 else Course.STAND
	if _course == Course.HOME:
		_point = _next_point(way)


## A casa mais longe do caminho até onde ele cabe em linha reta. Sem caber nem até a
## seguinte, ele antes se ajeita no meio da casa em que está.
func _next_point(way: PackedVector2Array) -> Vector2:
	for index: int in range(mini(way.size() - 1, SHORTCUT), 0, -1):
		if _fits(way[index] - _middle()):
			return way[index]
	var aligned := _middle().distance_to(way[0]) < _arrival
	return way[mini(1, way.size() - 1)] if aligned else way[0]


func _length(way: PackedVector2Array) -> float:
	var length := 0.0
	for index: int in range(1, way.size()):
		length += way[index].distance_to(way[index - 1])
	return length


## Se o corpo dele cabe no caminho reto, sem parede nem buraco.
func _fits(motion: Vector2) -> bool:
	return _run(_shape, _middle(), motion, SOLID) >= 1.0 and stays_firm(motion)


## Se os pés dele não passam por um buraco no caminho reto. Quem voa não liga.
func stays_firm(motion: Vector2) -> bool:
	if _enemy.hover:
		return true
	var length := motion.length()
	return _run(_feet, _enemy.global_position, motion, Layers.HOLE) * length >= length - RIM_SLACK


## Quanto do caminho uma forma anda sem bater em nada, de 0 a 1.
func _run(shape: Shape2D, from: Vector2, motion: Vector2, mask: int) -> float:
	var probe := Probe.new(shape, from, _spared())
	probe.collision_mask = mask
	probe.motion = motion
	return _enemy.get_world_2d().direct_space_state.cast_motion(probe)[0]
