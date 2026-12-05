class_name Gargoyle
extends Boss
## Chefe da Torre suspensa, a dungeon 6: a gárgula (2026-12-04). É o exame das
## orelhas de voo.
##
## A sala é um poço de buracos com plataformas soltas. A gárgula voa em
## círculos sobre o poço, alta demais para a espada, e só desce para atacar:
## avisa piscando em amarelo, com um alvo vermelho no chão onde o Giorgino
## está, e mergulha em linha reta até ali. Depois do mergulho ela plana até uma
## plataforma que não é a do Giorgino e pousa. Pousada, de asas fechadas, é a
## única hora em que apanha: o Giorgino precisa voar com as orelhas até a
## plataforma dela e descer para golpear, porque voando não usa a espada. Ela
## decola de novo depois de perch_time segundos ou depois de levar
## perch_damage_limit de dano, e as asas, na decolagem, empurram quem estiver
## perto, o que perto de um buraco é perigo.
##
## As plataformas saem do mapa: cada grupo de casas firmes da sala, entre os
## buracos, é uma plataforma, e ela pousa no meio dele. A ordem de pouso é a
## das plataformas da esquerda para a direita, pulando a do Giorgino.
##
## Voando, o corpo não tem colisão: ela passa por cima do Giorgino e dos
## buracos. A altura é só desenho, com a sombra no chão. Arte de
## tools/art/gargoyle.py, provisória.

enum Phase { SLEEP, CIRCLE, WINDUP, DIVE, GLIDE, PERCH, TAKEOFF }

## Menor plataforma, em casas, em que ela pousa.
const MIN_PERCH_CELLS := 4
## Raio do alvo vermelho do mergulho, em pixels.
const TARGET_RADIUS := 18.0
const TARGET_COLOR := Color(0.85, 0.23, 0.25, 0.8)
## Quanto o centro do voo em círculos fica abaixo do meio da sala, em pixels.
const CIRCLE_DROP := 40.0

@export_group("Gárgula")
## Dano que ela aceita numa pousada antes de decolar assustada.
@export_range(1, 20, 1) var perch_damage_limit := 4
## Segundos pousada, se não apanhar até o limite.
@export_range(0.5, 10.0, 0.1) var perch_time := 3.5
## Segundos voando em círculos antes de cada mergulho.
@export_range(0.5, 10.0, 0.1) var circle_time := 2.6
## Velocidade do giro, em voltas por segundo.
@export_range(0.05, 2.0, 0.05) var circle_turns := 0.25
## Segundos de aviso antes do mergulho, com o alvo já travado.
@export_range(0.1, 3.0, 0.05) var dive_windup_time := 0.8
## Velocidade do mergulho e do voo planado até a plataforma, em px/s.
@export_range(50.0, 1200.0, 1.0) var dive_speed := 460.0
@export_range(50.0, 800.0, 1.0) var glide_speed := 240.0
## Dano do mergulho em quem estiver no alvo.
@export_range(1, 10, 1) var dive_damage := 2
## Distância do alvo, em pixels, em que o mergulho acerta.
@export_range(4.0, 80.0, 1.0) var dive_reach := 30.0
## Altura do voo, em pixels de desenho.
@export_range(0.0, 120.0, 1.0) var fly_altitude := 48.0
## Segundos da decolagem e o vento das asas: velocidade e alcance.
@export_range(0.1, 3.0, 0.05) var takeoff_time := 0.5
@export_range(0.0, 400.0, 1.0) var gust_speed := 110.0
@export_range(0.0, 300.0, 1.0) var gust_reach := 90.0

@export_group("Desenhos da gárgula")
@export var fly_frames: Array[Texture2D] = []
@export var perch_frame: Texture2D
@export var windup_frame: Texture2D
@export var dive_frame: Texture2D
## Ticks de cada batida de asa no voo.
@export_range(2, 30, 1) var flap_ticks := 8

var _phase := Phase.SLEEP
var _phase_tick := 0
var _altitude := 0.0
var _angle := 0.0
var _target := Vector2.ZERO
var _perches: Array[Vector2] = []
## Casa firme de cada plataforma, para saber em qual está o Giorgino.
var _perch_of_cell := {}
var _perch_index := -1
var _perch_damage := 0


func reset() -> void:
	super()
	_altitude = 0.0
	_perch_damage = 0
	_perch_index = -1
	_set_phase(Phase.SLEEP)


func set_active(active: bool) -> void:
	super(active)
	if active and _perches.is_empty():
		_find_perches()


## Só pousada ela apanha. No ar, todo golpe só a faz piscar em cinza.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if _phase != Phase.PERCH:
		_immune_tick = Clock.tick
		Sfx.play(&"immune")
		return
	var before := health
	_take_damage(amount, kind)
	_perch_damage += before - health
	if _state != State.DEAD and _perch_damage >= perch_damage_limit:
		_set_phase(Phase.TAKEOFF)


## Verdadeiro voando, para os testes.
func is_flying() -> bool:
	return _phase != Phase.PERCH and _phase != Phase.SLEEP


func is_perched() -> bool:
	return _phase == Phase.PERCH


func perches() -> Array[Vector2]:
	return _perches


func _physics_process(delta: float) -> void:
	if _state == State.DEAD:
		return
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.SLEEP:
			if elapsed >= GameMath.ticks(wake_time):
				Sfx.play(&"boss_wake")
				_set_phase(Phase.TAKEOFF)
		Phase.TAKEOFF:
			_altitude = move_toward(_altitude, fly_altitude, fly_altitude / takeoff_time * delta)
			_gust(delta)
			if elapsed >= GameMath.ticks(takeoff_time):
				_angle = (global_position - _arena_center() - Vector2(0.0, CIRCLE_DROP)).angle()
				_set_phase(Phase.CIRCLE)
		Phase.CIRCLE:
			_circle(delta)
			if elapsed >= GameMath.ticks(circle_time):
				_target = _player_ground()
				Sfx.play(&"boss_windup")
				_set_phase(Phase.WINDUP)
		Phase.WINDUP:
			if elapsed >= GameMath.ticks(dive_windup_time):
				Sfx.play(&"boss_charge")
				_set_phase(Phase.DIVE)
		Phase.DIVE:
			_dive(delta)
		Phase.GLIDE:
			_glide(delta)
		Phase.PERCH:
			if elapsed >= GameMath.ticks(perch_time):
				_set_phase(Phase.TAKEOFF)
	queue_redraw()


## Voo em elipse sobre o centro da sala, chegando aos poucos à órbita.
func _circle(delta: float) -> void:
	_angle += TAU * circle_turns * delta
	var room := _arena_rect()
	# A elipse fica um pouco abaixo do meio, para o desenho, que sobe pela
	# altura do voo, não sumir atrás da parede de cima.
	var radius := Vector2(room.size.x * 0.32, room.size.y * 0.16)
	var middle := _arena_center() + Vector2(0.0, CIRCLE_DROP)
	var goal := middle + Vector2(cos(_angle), sin(_angle)) * radius
	global_position = global_position.move_toward(goal, glide_speed * Enemy.SPEED_SCALE * delta)
	_altitude = move_toward(_altitude, fly_altitude, fly_altitude * delta)


## Mergulho em linha reta até o alvo, descendo. Acerta quem estiver nele ao
## chegar, uma vez, e segue planando até uma plataforma.
func _dive(delta: float) -> void:
	var start_distance := maxf(global_position.distance_to(_target), 1.0)
	global_position = global_position.move_toward(_target, dive_speed * Enemy.SPEED_SCALE * delta)
	var left := global_position.distance_to(_target)
	_altitude = minf(
		_altitude,
		fly_altitude * left / maxf(start_distance, dive_speed * Enemy.SPEED_SCALE * delta)
	)
	if left > 0.5:
		return
	_altitude = 0.0
	Sfx.play(&"boss_slam")
	var player := _player()
	if player and player.global_position.distance_to(_target) <= dive_reach:
		player.take_hit(dive_damage, (player.global_position - _target).normalized())
	_choose_perch()
	_set_phase(Phase.GLIDE)


## Voo baixo até a plataforma escolhida, onde pousa.
func _glide(delta: float) -> void:
	if _perch_index < 0:
		_set_phase(Phase.TAKEOFF)
		return
	var goal := _perches[_perch_index]
	global_position = global_position.move_toward(goal, glide_speed * Enemy.SPEED_SCALE * delta)
	var distance := global_position.distance_to(goal)
	_altitude = minf(fly_altitude * 0.5, distance * 0.3)
	if distance > 0.5:
		return
	_altitude = 0.0
	_perch_damage = 0
	Sfx.play(&"boss_slam")
	_set_phase(Phase.PERCH)


## Vento das asas na decolagem: empurra o Giorgino que está perto para longe.
func _gust(delta: float) -> void:
	var player := _player()
	if not player or player.is_airborne():
		return
	var away := player.global_position - global_position
	if away.length() > gust_reach or away == Vector2.ZERO:
		return
	player.shove(away.normalized() * gust_speed * delta)


## Próxima plataforma da fila, pulando a do Giorgino e a de agora.
func _choose_perch() -> void:
	if _perches.is_empty():
		_perch_index = -1
		return
	var player_perch: int = _perch_of_cell.get(ChapterMap.cell_of(_player_ground()), -1)
	var current := _perch_index
	for step: int in _perches.size():
		var index := posmod(current + 1 + step, _perches.size())
		if index != player_perch and (index != current or _perches.size() == 1):
			_perch_index = index
			return
	_perch_index = posmod(current + 1, _perches.size())


## Plataformas da sala: os grupos de casas firmes entre os buracos, lidos do
## mapa do capítulo, da esquerda para a direita.
func _find_perches() -> void:
	var chapter := get_tree().get_first_node_in_group("chapter")
	if not chapter:
		return
	var map := chapter.get("map") as ChapterMap
	if not map:
		return
	var room := _arena_rect()
	var first := ChapterMap.cell_of(room.position)
	var last := ChapterMap.cell_of(room.end - Vector2.ONE)
	var seen := {}
	var groups: Array = []
	for y: int in range(first.y, last.y + 1):
		for x: int in range(first.x, last.x + 1):
			var cell := Vector2i(x, y)
			if seen.has(cell) or not _is_firm(map, cell):
				continue
			var cells: Array[Vector2i] = [cell]
			seen[cell] = true
			var index := 0
			while index < cells.size():
				for step: Vector2i in ChapterMap.STEPS:
					var next: Vector2i = cells[index] + step
					var inside := next.x >= first.x and next.x <= last.x
					inside = inside and next.y >= first.y and next.y <= last.y
					if inside and not seen.has(next) and _is_firm(map, next):
						seen[next] = true
						cells.append(next)
				index += 1
			if cells.size() >= MIN_PERCH_CELLS:
				groups.append(cells)
	groups.sort_custom(func(a: Array, b: Array) -> bool: return _middle(a).x < _middle(b).x)
	for cells: Array in groups:
		var middle := _middle(cells)
		var best: Vector2i = cells[0]
		for cell: Vector2i in cells:
			if Vector2(cell).distance_to(middle) < Vector2(best).distance_to(middle):
				best = cell
		for cell: Vector2i in cells:
			_perch_of_cell[cell] = _perches.size()
		_perches.append((Vector2(best) + Vector2(0.5, 0.5)) * ChapterMap.TILE + Vector2(0.0, 12.0))


static func _is_firm(map: ChapterMap, cell: Vector2i) -> bool:
	return not "#, ".contains(map.tile(cell))


static func _middle(cells: Array) -> Vector2:
	var sum := Vector2.ZERO
	for cell: Vector2i in cells:
		sum += Vector2(cell)
	return sum / cells.size()


func _arena_rect() -> Rect2:
	if arena.has_area():
		return arena
	return Rect2(_home - Vector2(320.0, 160.0), Vector2(640.0, 320.0))


func _arena_center() -> Vector2:
	return _arena_rect().get_center()


func _player() -> Player:
	return get_tree().get_first_node_in_group("player") as Player


func _player_ground() -> Vector2:
	var player := _player()
	return player.global_position if player else global_position


## Troca de fase. Só pousada (ou dormindo) o corpo tem colisão.
func _set_phase(phase: Phase) -> void:
	_phase = phase
	_phase_tick = Clock.tick
	var solid := phase == Phase.PERCH or phase == Phase.SLEEP
	_base.set_deferred("disabled", not solid)


## O quadro pousada é também o das nuvens da derrota.
func _core_texture() -> Texture2D:
	return perch_frame


func _shell_texture() -> Texture2D:
	return _frame()


func _frame() -> Texture2D:
	match _phase:
		Phase.SLEEP, Phase.PERCH:
			return perch_frame
		Phase.WINDUP, Phase.TAKEOFF:
			return windup_frame
		Phase.DIVE:
			return dive_frame
	if fly_frames.is_empty():
		return perch_frame
	var step := floori(float(Clock.tick) / flap_ticks)
	return fly_frames[posmod(step, fly_frames.size())]


## Desenho no alto, pela altura, com a sombra no chão; o alvo do mergulho em
## vermelho; amarelo piscando no aviso, branco ao apanhar e cinza no golpe sem
## efeito. A barra de vida acompanha o desenho.
func _draw() -> void:
	var now := Clock.tick
	var texture := _frame()
	if not texture:
		return
	if _phase == Phase.WINDUP or _phase == Phase.DIVE:
		var local := _target - global_position
		draw_arc(local, TARGET_RADIUS, 0.0, TAU, 24, TARGET_COLOR, 3.0)
		draw_arc(local, TARGET_RADIUS * 0.4, 0.0, TAU, 12, TARGET_COLOR, 2.0)
	var shadow := texture.get_width() * (1.0 - 0.4 * _altitude / maxf(fly_altitude, 1.0))
	GroundShadow.draw(self, Vector2.ZERO, shadow)
	var tint := Color.WHITE
	var shake := Vector2.ZERO
	if _phase == Phase.WINDUP:
		var blink := posmod(now - _phase_tick, 8) < 4
		shake = Vector2(2.0 if blink else -2.0, 0.0)
		if blink:
			tint = Hit.WINDUP_COLOR
	if now - _hit_tick < FLASH_TICKS:
		tint = Hit.HIT_TINT
	elif now - _immune_tick < FLASH_TICKS:
		tint = Hit.IMMUNE_COLOR
	var origin := _texture_offset(texture) + shake + Vector2(0.0, -_altitude)
	draw_texture(texture, origin, tint)
	var bar_width := texture.get_width() * float(maxi(health, 0)) / max_health
	var frame := Rect2(origin + Vector2(0.0, -8.0), Vector2(texture.get_width(), 4.0))
	draw_rect(frame.grow(DoorArt.OUTLINE), DoorArt.OUTLINE_COLOR)
	draw_rect(Rect2(frame.position, Vector2(bar_width, 4.0)), HEALTH_COLOR)
