class_name Gargoyle
extends Boss
## Chefe da Torre suspensa, a dungeon 6: a gárgula (2026-12-04). É o exame das
## orelhas de voo.
##
## A sala é um poço de buracos com plataformas soltas. A gárgula voa em
## círculos sobre o poço, alta demais para a espada, e só desce para atacar:
## avisa piscando em amarelo, com um alvo vermelho no chão onde o Giorgino
## está, e mergulha em linha reta até ali. Depois do mergulho ela plana até uma
## plataforma que não é a do Giorgino e pousa. Pousada, exausta, de asas
## largadas no chão, é a única hora em que apanha: o Giorgino precisa voar com
## as orelhas até a plataforma dela e descer para golpear, porque voando não usa
## a espada. Quando as asas se erguem, antes do corpo, a hora acabou. Ela
## decola de novo depois de perch_time segundos ou depois de levar
## perch_damage_limit de dano, e as asas, na decolagem, empurram quem estiver
## perto, o que perto de um buraco é perigo.
##
## As plataformas saem do mapa: cada grupo de casas firmes da sala, entre os
## buracos, é uma plataforma, e ela pousa no meio dele. Das que o Giorgino
## alcança num voo (PERCH_REACH), menos a dele, ela escolhe a que não usa há
## mais tempo, e assim leva a luta pela sala inteira (2026-12-24). A ordem era
## da esquerda para a direita, e quem perdia um pouso via o seguinte a duas
## telas dali.
##
## A sala tem duas telas de largura, e os círculos são em volta do que a tela
## mostra, não da sala: o aviso do mergulho é sempre dado à vista.
##
## Com metade da vida, ela mergulha duas vezes seguidas: sobe de onde bateu e
## trava o alvo de novo, com o mesmo aviso.
##
## Voando, o corpo não tem colisão: ela passa por cima do Giorgino e dos
## buracos. A altura é só desenho, com a sombra no chão.

enum Phase { SLEEP, CIRCLE, WINDUP, DIVE, GLIDE, PERCH, TAKEOFF }

## O que a batida do mergulho arranca do piso.
const RUBBLE := {&"mid": 4, &"small": 10}
## Riscos de vento que as asas soltam em roda na decolagem.
const GUSTS := 14
## Ticks de uma volta das asas no desenho do voo, e o tick dela em que elas descem.
const WING_TICKS := 30
const WING_DOWN := 12

## Menor plataforma, em casas, em que ela pousa.
const MIN_PERCH_CELLS := 4
## Alvo vermelho do mergulho, no chão.
const TARGET := preload("res://art/dive_target.res")
## Quanto o centro do voo em círculos fica abaixo do meio da sala, em pixels.
const CIRCLE_DROP := 40.0
## Até onde, no vão da porta, o vento das asas empurra, em pixels.
const DOORWAY := 16.0
## Raio do voo em círculos, como fração da tela ou da sala, a que for menor.
const CIRCLE_RADIUS := Vector2(0.32, 0.16)
## Distância, em pixels, da plataforma mais longe que o Giorgino alcança voando
## enquanto ela plana e pousa: 13 casas.
const PERCH_REACH := 13.0 * ChapterMap.TILE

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

var _phase := Phase.SLEEP
var _phase_tick := 0
var _altitude := 0.0
var _angle := 0.0
var _target := Vector2.ZERO
var _perches: Array[Vector2] = []
## Casa firme de cada plataforma, para saber em qual está o Giorgino.
var _perch_of_cell := {}
var _perch_index := -1
## Tick do último pouso em cada plataforma.
var _perch_ticks := {}
var _perch_damage := 0
## Mergulhos já dados desde o último voo em círculos.
var _dives := 0
var _aim := Vector2.DOWN


## O alvo do mergulho. Fica no chão, embaixo de quem está nele, do aviso à batida.
class Mark:
	extends Node2D

	var diver: Gargoyle
	## De que mergulho ele é, dos que ela dá em seguida.
	var dive := 0
	var _born_tick := Clock.tick

	func _physics_process(_delta: float) -> void:
		if is_instance_valid(diver) and diver.is_aiming(dive):
			queue_redraw()
		else:
			queue_free()

	func _draw() -> void:
		TARGET.draw(self, TARGET.frame(&"aim", Clock.tick - _born_tick))


func reset() -> void:
	super()
	_take_back_shadow()
	_altitude = 0.0
	_perch_damage = 0
	_perch_index = -1
	_perch_ticks.clear()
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
		_refuse()
		return
	var before := health
	_take_damage(amount, kind)
	_perch_damage += before - health
	if _state != State.DEAD and _perch_damage >= perch_damage_limit:
		_take_off()


## Verdadeiro voando, para os testes.
func is_flying() -> bool:
	return _phase != Phase.PERCH and _phase != Phase.SLEEP


func is_perched() -> bool:
	return _phase == Phase.PERCH


func is_aiming(dive: int) -> bool:
	return dive == _dives and (_phase == Phase.WINDUP or _phase == Phase.DIVE)


func perches() -> Array[Vector2]:
	return _perches


func _physics_process(delta: float) -> void:
	if _state == State.DEAD:
		return
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.SLEEP:
			if elapsed == GameMath.ticks(wake_time) - WAKE_LEAD:
				Sfx.play(wake_sound, self)
			if elapsed >= GameMath.ticks(wake_time):
				_take_off()
		Phase.TAKEOFF:
			_altitude = move_toward(_altitude, fly_altitude, fly_altitude / takeoff_time * delta)
			_gust(delta)
			if elapsed >= GameMath.ticks(takeoff_time):
				_angle = (global_position - _circle_center()).angle()
				_set_phase(Phase.CIRCLE)
		Phase.CIRCLE:
			_flap(elapsed)
			_circle(delta)
			if elapsed >= GameMath.ticks(circle_time):
				_dives = 0
				_aim_dive()
		Phase.WINDUP:
			# No segundo mergulho, ela sobe de novo enquanto avisa.
			_altitude = move_toward(
				_altitude, fly_altitude, fly_altitude / dive_windup_time * delta
			)
			if elapsed >= GameMath.ticks(dive_windup_time):
				Sfx.play(&"gargoyle_dive", self)
				_set_phase(Phase.DIVE)
		Phase.DIVE:
			_dive(delta)
		Phase.GLIDE:
			# Antes de bater asa, o desenho sai do mergulho.
			_flap(elapsed - core_sheet.entrance_ticks(&"glide_down"))
			_glide(delta)
		Phase.PERCH:
			if elapsed >= GameMath.ticks(perch_time):
				_take_off()
	_update_visuals()
	queue_redraw()


## O couro das asas, no tick em que elas descem no desenho.
func _flap(elapsed: int) -> void:
	if elapsed % WING_TICKS == WING_DOWN:
		Sfx.play(&"wing_flap", self)


## Voo em elipse sobre o meio da tela, chegando aos poucos à órbita.
func _circle(delta: float) -> void:
	_angle += TAU * circle_turns * delta
	var radius := _arena_rect().size.min(Stage.SCREEN) * CIRCLE_RADIUS
	var goal := _circle_center() + Vector2(cos(_angle), sin(_angle)) * radius
	global_position = global_position.move_toward(goal, glide_speed * SPEED_SCALE * delta)
	_altitude = move_toward(_altitude, fly_altitude, fly_altitude * delta)


## O centro da elipse acompanha a câmera, que para nas paredes da sala. Ele fica
## um pouco abaixo do meio, para o desenho, que sobe pela altura do voo, não
## sumir atrás da parede de cima.
func _circle_center() -> Vector2:
	var middle := _arena_center() + Vector2(0.0, CIRCLE_DROP)
	var camera := get_viewport().get_camera_2d()
	if camera:
		middle.x = camera.global_position.x
	return middle


## Trava o alvo onde o Giorgino está e começa o aviso.
func _aim_dive() -> void:
	_target = global_position + _to_player()
	Sfx.play(warning_sound, self)
	_set_phase(Phase.WINDUP)
	var mark := Mark.new()
	mark.diver = self
	mark.dive = _dives
	FloorEffects.of(self).add_child(mark)
	mark.global_position = _target


## Mergulho em linha reta até o alvo, descendo. Acerta quem estiver nele ao
## chegar, uma vez, e segue planando até uma plataforma.
func _dive(delta: float) -> void:
	var start_distance := maxf(global_position.distance_to(_target), 1.0)
	global_position = global_position.move_toward(_target, dive_speed * SPEED_SCALE * delta)
	var left := global_position.distance_to(_target)
	_altitude = minf(
		_altitude, fly_altitude * left / maxf(start_distance, dive_speed * SPEED_SCALE * delta)
	)
	if left > 0.5:
		return
	_altitude = 0.0
	Sfx.play(&"boss_slam", self)
	_kick_up(RUBBLE, 5)
	Scars.crack(self, global_position)
	var player := Player.find(get_tree())
	if player and player.global_position.distance_to(_target) <= dive_reach:
		player.take_hit(dive_damage, (player.global_position - _target).normalized())
	_dives += 1
	if _dives < _dives_now():
		_aim_dive()
		return
	_choose_perch()
	_set_phase(Phase.GLIDE)


func _dives_now() -> int:
	return 2 if health * 2 <= max_health else 1


## Voo baixo até a plataforma escolhida, onde pousa.
func _glide(delta: float) -> void:
	if _perch_index < 0:
		_set_phase(Phase.TAKEOFF)
		return
	var goal := _perches[_perch_index]
	global_position = global_position.move_toward(goal, glide_speed * SPEED_SCALE * delta)
	var distance := global_position.distance_to(goal)
	_altitude = minf(fly_altitude * 0.5, distance * 0.3)
	if distance > 0.5:
		return
	_altitude = 0.0
	_perch_damage = 0
	Sfx.play(&"perch_land", self)
	_kick_up({}, 4)
	_set_phase(Phase.PERCH)


## Pedaços e poeira do piso em que ela bate. Sobre o buraco não há piso.
func _kick_up(counts: Dictionary, puffs: int) -> void:
	var chapter := Chapter.find(get_tree())
	if not chapter or chapter.map.is_firm(ChapterMap.cell_of(global_position)):
		Debris.spout(self, global_position, counts, puffs, 0.9, 0.0, false)


func _take_off() -> void:
	Sfx.play(&"wing_beat", self)
	_kick_up({}, 6)
	_set_phase(Phase.TAKEOFF)


## Vento das asas na decolagem: empurra o Giorgino que está perto para longe, mas não
## para fora da sala. Uma das plataformas dá na porta, e sair repunha a vida dela.
func _gust(delta: float) -> void:
	var player := Player.find(get_tree())
	if not player or player.is_airborne():
		return
	var away := player.global_position - global_position
	if away.length() > gust_reach or away == Vector2.ZERO:
		return
	var push := away.normalized() * gust_speed * delta
	if _arena_rect().grow(DOORWAY).has_point(player.global_position + push):
		player.shove(push)


## A plataforma do próximo pouso, que não é a do Giorgino nem a de agora: das que
## ele alcança, a que ela não usa há mais tempo, e a mais perto no empate. Sem
## nenhuma ao alcance, a mais perto dele.
func _choose_perch() -> void:
	var here := global_position + _to_player()
	var player_perch: int = _perch_of_cell.get(ChapterMap.cell_of(here), -1)
	var before := _perch_index
	var best := Vector2(INF, INF)
	for index: int in _perches.size():
		if index == player_perch or (index == before and _perches.size() > 2):
			continue
		var gap := _perches[index].distance_to(here)
		var rest: float = _perch_ticks.get(index, -1.0) if gap <= PERCH_REACH else INF
		var rank := Vector2(rest, gap)
		if rank < best:
			best = rank
			_perch_index = index
	_perch_ticks[_perch_index] = Clock.tick


## Guarda onde ela pousa em cada plataforma, a casa mais perto do meio, e de que
## plataforma é cada casa.
func _find_perches() -> void:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return
	for cells: Array[Vector2i] in _islands(chapter.map):
		var middle := _middle(cells)
		var nearest := cells[0]
		for cell: Vector2i in cells:
			_perch_of_cell[cell] = _perches.size()
			if Vector2(cell).distance_to(middle) < Vector2(nearest).distance_to(middle):
				nearest = cell
		_perches.append(ChapterMap.center_of(nearest) + Vector2(0.0, 12.0))


## Plataformas da sala: os grupos de casas firmes entre os buracos, lidos do
## mapa do capítulo, da esquerda para a direita.
func _islands(map: ChapterMap) -> Array[Array]:
	var room := _arena_rect()
	var first := ChapterMap.cell_of(room.position)
	var last := ChapterMap.cell_of(room.end - Vector2.ONE)
	var place := Rect2i(first, last - first + Vector2i.ONE)
	var firm := func(cell: Vector2i) -> bool: return place.has_point(cell) and map.is_firm(cell)
	var islands: Array[Array] = []
	var found := {}
	for start: Vector2i in ChapterMap.cells_in(place):
		if found.has(start) or not map.is_firm(start):
			continue
		var island := ChapterMap.spread(start, firm)
		for cell: Vector2i in island:
			found[cell] = true
		if island.size() >= MIN_PERCH_CELLS:
			islands.append(island)
	islands.sort_custom(func(a: Array, b: Array) -> bool: return _middle(a).x < _middle(b).x)
	return islands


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


## Troca de fase. Só pousada (ou dormindo) o corpo tem colisão.
func _set_phase(phase: Phase) -> void:
	_phase = phase
	_phase_tick = Clock.tick
	_set_solid(phase == Phase.PERCH or phase == Phase.SLEEP)


## A sequência de cada fase. Voando, olha para onde vai. No aviso, no
## mergulho e pousada, olha para o Giorgino.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _phase_tick
	var clip := &"fly"
	var color := Hit.NO_FLASH
	var look := _to_player()
	match _phase:
		Phase.SLEEP:
			clip = &"perch"
			look = Vector2.DOWN
		Phase.TAKEOFF:
			clip = &"takeoff"
		Phase.PERCH:
			clip = &"land"
			color = Hit.TIRED_FLASH if posmod(elapsed, 40) < 20 else Hit.NO_FLASH
		Phase.WINDUP:
			clip = &"windup"
		Phase.DIVE:
			clip = &"dive"
			look = _aim
		Phase.CIRCLE:
			look = Vector2(-sin(_angle), cos(_angle) * 0.5) * signf(circle_turns)
		Phase.GLIDE:
			clip = &"glide"
			look = _perches[_perch_index] - global_position if _perch_index >= 0 else look
	if _phase == Phase.WINDUP:
		_aim = _target - global_position
	art.lift = _altitude
	_show(clip, look, elapsed, SpriteSheet.ENDLESS, color, _phase == Phase.WINDUP)
	if is_flying():
		_lend_shadow()
	else:
		_take_back_shadow()


## No ar, a sombra fica na camada dos efeitos do chão, e a nuvem que as asas levantam passa
## por cima dela.
func _lend_shadow() -> void:
	if not is_instance_valid(art.shadow_layer):
		var shade := Node2D.new()
		shade.draw.connect(art.draw_shadow.bind(shade))
		var layer := FloorEffects.of(self)
		layer.add_child(shade)
		layer.move_child(shade, 0)
		art.shadow_layer = shade
	art.shadow_layer.global_position = art.global_position


func _take_back_shadow() -> void:
	if is_instance_valid(art.shadow_layer):
		art.shadow_layer.queue_free()
	art.shadow_layer = null


func _draw() -> void:
	if _phase != Phase.TAKEOFF:
		return
	for number: int in GUSTS:
		var age := Clock.tick - _phase_tick - number % 3 * 2
		if age >= 0 and age < Wind.GUST_LIFE:
			var way := Vector2.from_angle(TAU * (number + 0.5) / GUSTS)
			Wind.streak(self, way, number, age, Vector2(Wind.GUST_START, 0.0))
