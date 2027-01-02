class_name Gargoyle
extends Boss
## Chefe da Torre suspensa, a dungeon 6: a gárgula (2026-12-04). É o exame das
## orelhas de voo.
##
## A sala é um poço de buracos com plataformas soltas. A gárgula voa em
## círculos sobre o poço, alta demais para a espada, e só desce para atacar:
## avisa piscando em amarelo, com um alvo vermelho no chão, e mergulha em linha
## reta até ali. Onde o mergulho acaba ela fica, exausta, de asas largadas no
## chão, e só nessa hora apanha (pedido de Marcelo em 2026-12-27: "ele tem que
## dar o rasante e descansar no mesmo lugar"). Até a V13.1 ela planava até outra
## plataforma antes de descansar, e nada ligava o cansaço ao mergulho.
##
## No resto da luta todo golpe que a alcança soa e pisca em cinza, sem ferir.
## Quando as asas se erguem, antes do corpo, a hora acabou. Ela decola de novo
## depois de perch_time segundos ou depois de levar perch_damage_limit de dano,
## e as asas, na decolagem, empurram quem estiver perto, o que perto de um
## buraco é perigo.
##
## O alvo é o lugar do Giorgino, ou, com ele em cima do buraco, o ponto mais
## perto dele na plataforma mais perto. Assim o mergulho sempre acaba em chão
## firme, com lugar para pousar ao lado dela. As plataformas saem do mapa: os
## retângulos de casas firmes da sala, entre os buracos, sem as que vão cair.
##
## A sala tem mais de duas telas de largura, e os círculos são em volta do que a
## tela mostra, não da sala: o aviso do mergulho é sempre dado à vista.
##
## Quem passa mais de um segundo batendo nela descansando leva o golpe de quem cola no chefe
## (enemies/cling.gd): ela varre em volta sem levantar, e só então descansa o resto do tempo ou
## decola. Na beira do buraco, o golpe fere sem empurrar.
##
## Ela mergulha duas vezes seguidas, e com metade da vida, três: sobe de onde bateu,
## trava o alvo de novo, com um aviso mais curto, e descansa onde o último acaba. Até a
## v0.13.7 era um mergulho só, e dois com metade da vida, e ela saía mais fácil que a
## Pantera da IV (2027-01-01: 27 s e um golpe no piloto, contra 73 s e oito e meio).
##
## O chão em que ela bate racha, e as quatro casas em volta caem quando ela sobe (2027-01-02, pedido
## de Marcelo, ver FloorCrater). As plataformas vão ficando menores, e nunca somem: de cada uma
## sobra sempre um pedaço inteiro de LEAST_CELLS casas, e o pé da porta não cai. Onde só sobra isso,
## a batida marca o chão e mais nada.
##
## Voando, ela não barra ninguém: passa por cima do Giorgino e dos buracos. A
## altura é só desenho, com a sombra no chão.

enum Phase { SLEEP, CIRCLE, WINDUP, DIVE, PERCH, SNAP_WINDUP, SNAP, TAKEOFF }

## As fases em que ela está no chão, cansada, e apanha.
const RESTING: Array[Phase] = [Phase.PERCH, Phase.SNAP_WINDUP, Phase.SNAP]

## O que a batida do mergulho arranca do piso.
const RUBBLE := {&"mid": 4, &"small": 10}
## Riscos de vento que as asas soltam em roda na decolagem.
const GUSTS := 14
## Ticks de uma volta das asas no desenho do voo, e o tick dela em que elas descem.
const WING_TICKS := 30
const WING_DOWN := 12

## Menor plataforma, em casas, em que ela mergulha.
const MIN_PLATFORM_CELLS := 4
## O maior retângulo que ela sempre deixa em cada plataforma, em casas, e o menor lado dele.
const LEAST_CELLS := 8
const LEAST_SIDE := 2
## Quanto do corpo fica dos dois lados, atrás e à frente do ponto em que ela pousa, em
## pixels. Quem se encosta no canto da plataforma ainda está ao alcance do mergulho.
const FOOTING_SIDE := 20.0
const FOOTING_BACK := 16.0
const FOOTING_FRONT := 4.0
## A menos disto do alvo, em pixels, ele está embaixo dela, e ela não se vira para mergulhar.
const UNDERFOOT := 8.0
## Alvo vermelho do mergulho, no chão.
const TARGET := preload("res://art/dive_target.res")
## Quanto o centro do voo em círculos fica abaixo do meio da sala, em pixels.
const CIRCLE_DROP := 40.0
## Até onde, no vão da porta, o vento das asas empurra, em pixels.
const DOORWAY := 16.0
## Raio do voo em círculos, como fração da tela ou da sala, a que for menor.
const CIRCLE_RADIUS := Vector2(0.32, 0.16)

@export_group("Gárgula")
## Dano que ela aceita num descanso antes de decolar assustada.
@export_range(1, 20, 1) var perch_damage_limit := 3
## Segundos de descanso, se não apanhar até o limite.
@export_range(0.5, 10.0, 0.1) var perch_time := 2.5
## Segundos voando em círculos antes de cada mergulho.
@export_range(0.5, 10.0, 0.1) var circle_time := 2.6
## Velocidade do giro, em voltas por segundo.
@export_range(0.05, 2.0, 0.05) var circle_turns := 0.25
## Segundos de aviso antes do mergulho, com o alvo já travado.
@export_range(0.1, 3.0, 0.05) var dive_windup_time := 0.8
## Segundos de aviso dos mergulhos que vêm logo depois de outro, já sem voar em círculos.
@export_range(0.1, 3.0, 0.05) var follow_windup_time := 0.45
## Mergulhos seguidos a cada voo, e com metade da vida ou menos.
@export_range(1, 5, 1) var dives_per_flight := 2
@export_range(1, 5, 1) var wounded_dives := 3
## Velocidade do mergulho e do voo em círculos, em px/s.
@export_range(50.0, 1200.0, 1.0) var dive_speed := 460.0
@export_range(50.0, 800.0, 1.0) var circle_speed := 240.0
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
## Onde ela pode pousar em cada plataforma.
var _footings: Array[Rect2] = []
## O chão que ela já rachou ou derrubou nesta luta.
var _craters: Array[FloorCrater] = []
var _perch_damage := 0
var _perch_tick := 0
## Mergulhos já dados desde o último voo em círculos.
var _dives := 0
## Se o último desenho teve as rajadas da decolagem.
var _gusts_shown := false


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
	_drawn_look = Vector2.DOWN
	_mend_floor()
	_set_phase(Phase.SLEEP)


func set_active(active: bool) -> void:
	super(active)
	if active and _footings.is_empty():
		_find_footings()


## Só cansada ela apanha. No resto da luta, todo golpe só a faz piscar em cinza.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _state == State.DEAD:
		return
	if not is_perched() or _is_startled():
		_refuse()
		return
	var before := health
	_take_damage(amount, kind)
	_perch_damage += before - health
	if _state != State.DEAD and _is_startled() and _phase == Phase.PERCH:
		_take_off()


## Verdadeiro quando ela já levou o que aceita num descanso.
func _is_startled() -> bool:
	return _perch_damage >= perch_damage_limit


## Verdadeiro voando, para os testes.
func is_flying() -> bool:
	return not is_perched() and _phase != Phase.SLEEP


func is_perched() -> bool:
	return _phase in RESTING


func is_aiming(dive: int) -> bool:
	return dive == _dives and (_phase == Phase.WINDUP or _phase == Phase.DIVE)


## Onde ela pode pousar em cada plataforma, para os testes.
func footings() -> Array[Rect2]:
	return _footings


## O chão que ela rachou ou derrubou, para os testes.
func craters() -> Array[FloorCrater]:
	return _craters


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
			# Nos mergulhos seguidos, ela sobe de novo enquanto avisa.
			_altitude = move_toward(_altitude, fly_altitude, fly_altitude / _windup_time() * delta)
			if elapsed >= GameMath.ticks(_windup_time()):
				Sfx.play(&"gargoyle_dive", self)
				_set_phase(Phase.DIVE)
		Phase.DIVE:
			_dive(delta)
		Phase.PERCH:
			# Do mergulho ela cai de asas largadas: é o som de que cansou.
			if Clock.tick - _perch_tick == core_sheet.entrance_ticks(&"land_down"):
				Sfx.play(&"perch_land", self)
			_bar_again()
			if _is_fed_up():
				_warn_snap()
				_set_phase(Phase.SNAP_WINDUP)
			elif Clock.tick - _perch_tick >= GameMath.ticks(perch_time):
				_take_off()
		Phase.SNAP_WINDUP:
			_face_player()
			if elapsed >= GameMath.ticks(Cling.WARNING):
				_snap()
				_set_phase(Phase.SNAP)
		Phase.SNAP:
			if elapsed >= SNAP_TICKS:
				if _is_startled():
					_take_off()
				else:
					_set_phase(Phase.PERCH)
	_update_visuals()
	# Só a decolagem desenha alguma coisa aqui (as rajadas): redesenha nela e no tick
	# seguinte, que apaga a última.
	if _phase == Phase.TAKEOFF or _gusts_shown:
		queue_redraw()
	_gusts_shown = _phase == Phase.TAKEOFF


## O couro das asas, no tick em que elas descem no desenho.
func _flap(elapsed: int) -> void:
	if elapsed % WING_TICKS == WING_DOWN:
		Sfx.play(&"wing_flap", self)


## Voo em elipse sobre o meio da tela, chegando aos poucos à órbita.
func _circle(delta: float) -> void:
	_angle += TAU * circle_turns * delta
	var radius := _arena_rect().size.min(Stage.SCREEN) * CIRCLE_RADIUS
	var goal := _circle_center() + Vector2(cos(_angle), sin(_angle)) * radius
	global_position = global_position.move_toward(goal, circle_speed * SPEED_SCALE * delta)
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


## Trava o alvo no Giorgino, vira-se para ele e começa o aviso.
func _aim_dive() -> void:
	_target = _landing_near(global_position + _to_player())
	if global_position.distance_to(_target) > UNDERFOOT:
		_drawn_look = _target - global_position
	Sfx.play(warning_sound, self)
	_set_phase(Phase.WINDUP)
	var mark := Mark.new()
	mark.diver = self
	mark.dive = _dives
	FloorEffects.of(self).add_child(mark)
	mark.global_position = _target
	_let_floor_fall()


## Mergulho em linha reta até o alvo, descendo. Acerta quem estiver nele ao
## chegar, uma vez, e descansa ali mesmo.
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
	_crack_floor()
	var player := Player.find(get_tree())
	if player and player.global_position.distance_to(_target) <= dive_reach:
		player.take_hit(dive_damage, (player.global_position - _target).normalized())
	_dives += 1
	if _dives < _dives_now():
		_aim_dive()
		return
	_perch_damage = 0
	_perch_tick = Clock.tick
	_set_phase(Phase.PERCH)


func _dives_now() -> int:
	return wounded_dives if health * 2 <= max_health else dives_per_flight


## O aviso do primeiro mergulho de um voo é o inteiro. Os seguintes, mais curtos.
func _windup_time() -> float:
	return dive_windup_time if _dives == 0 else follow_windup_time


## Pedaços e poeira do piso em que ela bate.
func _kick_up(counts: Dictionary, puffs: int) -> void:
	Debris.spout(self, global_position, counts, puffs, 0.9, 0.0, false)


func _take_off() -> void:
	Sfx.play(&"wing_beat", self)
	_kick_up({}, 6)
	_set_phase(Phase.TAKEOFF)
	_let_floor_fall()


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


## O ponto mais perto deste em que ela cabe numa plataforma.
func _landing_near(point: Vector2) -> Vector2:
	var best := point
	var gap := INF
	for footing: Rect2 in _footings:
		var landing := point.clamp(footing.position, footing.end)
		if landing.distance_to(point) < gap:
			gap = landing.distance_to(point)
			best = landing
	return best


func _find_footings() -> void:
	_footings.clear()
	for cells: Array[Vector2i] in _islands():
		for block: Rect2i in _blocks_in(cells):
			var area := ChapterMap.pixels_of(block).grow_individual(
				-FOOTING_SIDE, -FOOTING_BACK, -FOOTING_SIDE, -FOOTING_FRONT
			)
			if block.get_area() >= MIN_PLATFORM_CELLS and area.size.x >= 0.0:
				_footings.append(area)


## Plataformas da sala: os grupos de casas firmes entre os buracos, lidos do
## mapa do capítulo, da esquerda para a direita. As casas que vão cair não contam.
func _islands() -> Array[Array]:
	var islands: Array[Array] = []
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return islands
	var place := _arena_cells()
	var stands := func(cell: Vector2i) -> bool: return place.has_point(cell) and _stands(cell)
	var found := {}
	for start: Vector2i in ChapterMap.cells_in(place):
		if found.has(start) or not stands.call(start):
			continue
		var island := ChapterMap.spread(start, stands)
		for cell: Vector2i in island:
			found[cell] = true
		if island.size() >= MIN_PLATFORM_CELLS:
			islands.append(island)
	islands.sort_custom(func(a: Array, b: Array) -> bool: return _middle(a).x < _middle(b).x)
	return islands


## Verdadeiro na casa de chão que não está para cair.
func _stands(cell: Vector2i) -> bool:
	var chapter := Chapter.find(get_tree())
	return chapter.map.is_firm(cell) and not chapter.holes().doomed.has(cell)


## Os retângulos de casas que cabem num grupo delas e que não estão dentro de outro maior.
static func _blocks_in(cells: Array[Vector2i]) -> Array[Rect2i]:
	var bounds := Rect2i(cells[0], Vector2i.ONE)
	for cell: Vector2i in cells:
		bounds = bounds.merge(Rect2i(cell, Vector2i.ONE))
	var blocks: Array[Rect2i] = []
	# Os mais altos primeiro: o que já cabe num deles fica de fora.
	for tall: int in range(bounds.size.y, 0, -1):
		for top: int in range(bounds.position.y, bounds.end.y - tall + 1):
			var heads: Array[Vector2i] = []
			for x: int in range(bounds.position.x, bounds.end.x):
				var column := ChapterMap.cells_in(Rect2i(x, top, 1, tall))
				if column.all(cells.has):
					heads.append(Vector2i(x, top))
			for run: Rect2i in ChapterMap.runs_of(heads):
				var block := Rect2i(run.position, Vector2i(run.size.x, tall))
				if not blocks.any(func(other: Rect2i) -> bool: return other.encloses(block)):
					blocks.append(block)
	return blocks


## A pancada racha as quatro casas em volta, que caem quando ela sobe. Se a plataforma ficaria
## pequena demais, sobra só a marca.
func _crack_floor() -> void:
	var cells := _loose_cells()
	if cells.is_empty():
		Scars.crack(self, global_position, true)
		return
	_craters.append(FloorCrater.open(self, cells))
	_find_footings()


## As casas que esta pancada derruba: o bloco de duas por duas em volta dela com mais chão que possa
## cair. Nenhuma, se com isso a plataforma perde o pedaço que tem de ficar.
func _loose_cells() -> Array[Vector2i]:
	var none: Array[Vector2i] = []
	var hit := ChapterMap.cell_of(global_position)
	var island := none
	for one: Array[Vector2i] in _islands():
		if one.has(hit):
			island = one
	var may_fall := func(cell: Vector2i) -> bool: return island.has(cell) and not _is_doorstep(cell)
	var loose := none
	var nearest := INF
	for corner: Vector2i in ChapterMap.cells_in(Rect2i(hit - Vector2i.ONE, Vector2i(2, 2))):
		var block := Rect2i(corner, Vector2i(2, 2))
		var cells := ChapterMap.cells_in(block).filter(may_fall)
		var gap := ChapterMap.pixels_of(block).get_center().distance_to(global_position)
		if cells.size() > loose.size() or cells.size() == loose.size() and gap < nearest:
			loose = cells
			nearest = gap
	var left := island.filter(func(cell: Vector2i) -> bool: return not loose.has(cell))
	return loose if _has_room(left) else none


## Se ainda cabem neste chão ela pousada e o Giorgino ao lado.
func _has_room(cells: Array[Vector2i]) -> bool:
	return not cells.is_empty() and _blocks_in(cells).any(_is_enough)


static func _is_enough(block: Rect2i) -> bool:
	return block.get_area() >= LEAST_CELLS and mini(block.size.x, block.size.y) >= LEAST_SIDE


## Verdadeiro nas casas por onde se entra na sala: as que tocam o vão da porta e as em volta delas.
func _is_doorstep(cell: Vector2i) -> bool:
	var place := _arena_cells()
	for near: Vector2i in ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i(3, 3))):
		for step: Vector2i in ChapterMap.STEPS:
			if place.has_point(near) and not place.has_point(near + step) and _stands(near + step):
				return true
	return false


## Ela subiu: o que rachou embaixo dela cai.
func _let_floor_fall() -> void:
	for crater: FloorCrater in _craters:
		crater.give_way()


func _mend_floor() -> void:
	if _craters.is_empty():
		return
	for crater: FloorCrater in _craters:
		crater.undo()
	_craters.clear()
	_find_footings()


static func _middle(cells: Array) -> Vector2:
	var sum := Vector2.ZERO
	for cell: Vector2i in cells:
		sum += Vector2(cell)
	return sum / cells.size()


func _arena_rect() -> Rect2:
	if arena.has_area():
		return arena
	return Rect2(_home - Vector2(320.0, 160.0), Vector2(640.0, 320.0))


func _arena_cells() -> Rect2i:
	var room := _arena_rect()
	var first := ChapterMap.cell_of(room.position)
	return Rect2i(first, ChapterMap.cell_of(room.end - Vector2.ONE) - first + Vector2i.ONE)


func _arena_center() -> Vector2:
	return _arena_rect().get_center()


## Troca de fase. Voando, a camada dela é a do ar: não barra ninguém, e a espada que a
## alcança soa recusada.
func _set_phase(phase: Phase) -> void:
	var rested := is_perched()
	_phase = phase
	_phase_tick = Clock.tick
	if phase != Phase.PERCH:
		_cling.reset()
	if phase == Phase.SLEEP:
		collision_layer = Layers.SCENERY
	elif not (rested and is_perched()):
		_let_pass()


## A sequência de cada fase. Voando, olha para onde vai. Do aviso à decolagem, ela não gira no
## lugar: fica do lado do alvo do mergulho, ou de quem levou o golpe dela.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _phase_tick
	var clip := &"fly"
	var color := Hit.NO_FLASH
	var look := _drawn_look
	match _phase:
		Phase.SLEEP:
			clip = &"perch"
		Phase.TAKEOFF:
			clip = &"takeoff"
		Phase.PERCH:
			clip = &"land"
			elapsed = Clock.tick - _perch_tick
			color = Hit.TIRED_FLASH if posmod(elapsed, 40) < 20 else Hit.NO_FLASH
		Phase.SNAP_WINDUP:
			clip = &"snap_windup"
		Phase.SNAP:
			clip = &"snap"
		Phase.WINDUP:
			clip = &"windup"
		Phase.DIVE:
			clip = &"dive"
		Phase.CIRCLE:
			look = Vector2(-sin(_angle), cos(_angle) * 0.5) * signf(circle_turns)
	art.lift = _altitude
	var warning := _phase in [Phase.WINDUP, Phase.SNAP_WINDUP]
	_show(clip, look, elapsed, SpriteSheet.ENDLESS, color, warning)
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
