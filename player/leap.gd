class_name Leap
extends Node
## A altura dos pés do Giorgino acima do chão: o pulo da mola, os degraus altos
## e a passagem por cima dos inimigos.
##
## A mola dá um pulo vertical: ele sobe no eixo da câmera, cresce na tela
## (player/player_art.gd) e mantém o controle do chão, sem ganhar distância. Com
## ela ele sobe degraus altos. Com a mola forte o pulo é mais alto e demorado, e
## sobe o degrau duplo (obstacles/ledge.gd).
##
## No ar, ele passa por cima dos inimigos comuns: troca para a camada AIR, que
## eles não veem, e deixa de ver a deles (physics/layers.gd). O bote também não o
## alcança. Ao cair em cima de um inimigo, segue passando até sair de cima, para
## não ser empurrado para fora de uma vez.

## Desvios laterais, em pixels, tentados ao cruzar um degrau desalinhado.
const LEDGE_SEARCH := [
	0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6, -7, 7, -8, 8, -9, 9, -10, 10, -11, 11, -12, 12
]

## A mola do ícone, que aparece sob os pés e se solta no ar, e a poeira que as patas levantam
## na saída e no pouso, uma sequência para cada piso. DIRT é a do mundo aberto.
const SPRING := preload("res://art/boing.res")
const DUST := preload("res://art/step_dust.res")
const DIRT := &"dirt"
## Onde a poeira sobe, a partir das patas: num ponto só na saída, e dos dois lados no pouso,
## que o corpo esconde. O pulo da mola forte, duas vezes mais alto, levanta mais.
const LIFTOFF: Array[Vector2] = [Vector2.ZERO]
const STRONG_LIFTOFF: Array[Vector2] = [Vector2(-8.0, 1.0), Vector2(8.0, 1.0)]
const TOUCHDOWN: Array[Vector2] = [Vector2(-9.0, 1.0), Vector2(9.0, 1.0)]
const STRONG_TOUCHDOWN: Array[Vector2] = [
	Vector2(-9.0, 2.0), Vector2(9.0, 2.0), Vector2(-19.0, -1.0), Vector2(19.0, -1.0)
]

## Ticks empurrando a borda de um pilar até descer dele.
const EDGE_TICKS := 8

## Altura do pulo da mola, em pixels. Com o passo fixo, o pico real fica um
## pouco abaixo (41 px para 44). Precisa passar da altura dos degraus, que é
## de 32 pixels.
@export_range(16.0, 96.0, 1.0) var jump_height := 44.0
## Tempo no ar do pulo, em segundos.
@export_range(0.2, 1.5, 0.05) var jump_time := 0.5
## Altura do pulo com a mola forte, em pixels. Precisa passar da altura do
## degrau duplo, que é de 32 pixels.
@export_range(16.0, 128.0, 1.0) var strong_jump_height := 80.0
## Tempo no ar do pulo com a mola forte, em segundos.
@export_range(0.2, 1.5, 0.05) var strong_jump_time := 0.65

## Altura dos pés acima do chão, em pixels.
var height := 0.0
## Puxado pela guia, que o leva pelo alto (items/leash.gd): passa por cima dos inimigos como no
## pulo.
var carried := false

var _speed := 0.0
## Altura e tempo do pulo em andamento, da mola comum ou da forte. Fora de um
## pulo, os da mola comum, que também regem a queda de um degrau.
var _peak := 0.0
var _air_time := 0.0
## O som do próximo pouso.
var _landing := &"land"
## No ar por um pulo da mola, e não por um degrau ou uma queda.
var _jumped := false
## Há quantos ticks ele empurra a borda do pilar em que está.
var _edge := 0
## No ar, ou no chão ainda em cima de um inimigo.
var _passing_enemies := false

@onready var _player: Player = get_parent()
@onready var _feet: CollisionShape2D = $"../Feet"


func _ready() -> void:
	_peak = jump_height
	_air_time = jump_time


func is_airborne() -> bool:
	return height > 0.0 or _speed > 0.0


## No ar pelo pulo da mola forte.
func is_strong() -> bool:
	return is_airborne() and _peak > jump_height


## Quanto do pulo já passou, pela velocidade: 0 no impulso, meio no alto e 1 ao tocar o
## chão. Quem desce de um degrau começa do meio, e quem flutua sem pular fica nele.
func progress() -> float:
	var launch := 4.0 * _peak / _air_time
	return clampf(0.5 - 0.5 * _speed / launch, 0.0, 1.0)


func jump(strong: bool) -> void:
	_peak = strong_jump_height if strong else jump_height
	_air_time = strong_jump_time if strong else jump_time
	_speed = 4.0 * _peak / _air_time
	_landing = &"land_strong" if strong else &"land"
	_jumped = true
	Sfx.play(&"jump_strong" if strong else &"jump")
	_raise_dust(STRONG_LIFTOFF if strong else LIFTOFF)
	OneShot.under(_player, SPRING, &"pop_strong" if strong else &"pop", _soles())


## Chega do andar de cima, com os pés a esta altura do chão.
func drop_from(top: float) -> void:
	height = top
	_landing = &"land_deep"


## Um pulinho sem a mola. Sem som de pouso, é o com que ele entra na água e sai dela, e quem o vê e
## ouve é a água (player/wading.gd).
func hop(rise: float, landing := &"") -> void:
	_speed = 4.0 * sqrt(_peak * rise) / _air_time
	_landing = landing


## Gravidade do pulo, calculada para que a altura e o tempo no ar sejam os
## exportados para a mola em uso.
func fall(delta: float) -> void:
	if not is_airborne():
		return
	_speed -= 8.0 * _peak / (_air_time * _air_time) * delta
	height += _speed * delta
	if height <= 0.0:
		height = 0.0
		_speed = 0.0
		if _jumped:
			_jumped = false
			IceCracks.pound(_player)
		_touch(STRONG_TOUCHDOWN if _peak > jump_height else TOUCHDOWN, _landing)
		_peak = jump_height
		_air_time = jump_time
		_landing = &"land"


## Volta ao chão de quem voava com as orelhas, no tick em que as patas encostam.
func touch_down() -> void:
	if not _player.is_dead():
		_touch(TOUCHDOWN, &"land")


## A poeira e o som das patas saem juntos. Sobre um buraco, ele cai, e não há pouso. O do
## pulinho da água não faz nenhum dos dois.
func _touch(places: Array[Vector2], sound: StringName) -> void:
	if sound and _is_over_floor():
		_raise_dust(places)
		Sfx.play(sound)


func _soles() -> Vector2:
	return _player.global_position + Vector2(0.0, PlayerArt.SOLE)


## Diz se há piso embaixo dele. O mundo aberto não tem buraco, mas tem água.
func _is_over_floor() -> bool:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return not _player.wading.is_over_water()
	return chapter.map.is_firm(ChapterMap.cell_of(_player.global_position))


## Poeira rasteira, da cor do piso. Sobre um buraco não há piso.
func _raise_dust(places: Array[Vector2]) -> void:
	if not _is_over_floor():
		return
	var chapter := Chapter.find(get_tree())
	var clip := DIRT
	if chapter:
		clip = StringName(chapter.theme_of(ChapterMap.cell_of(_player.global_position)).name)
	for place: Vector2 in places:
		OneShot.spawn(_player, DUST, clip, _soles() + place, false)


## Degraus altos. Encostado na face vindo do sul, com a mola e alto o bastante,
## o Giorgino sobe. O degrau duplo tem 32 pixels, e só o pulo da mola forte
## chega lá. Encostado vindo do norte, ele desce num salto. Nos dois casos ele
## cruza a face de uma vez, trocando posição por altura, e o desenho alcança a
## nova posição em poucos ticks.
func try_ledge(direction: Vector2, delta: float) -> void:
	if get_tree().has_group(Perch.GROUP):
		_try_perch(_player.velocity if _player.is_knocked_back() else direction, delta)
	var vertical := Vector2(0.0, signf(direction.y))
	var ledge := _touched(vertical, delta) as Ledge
	if not ledge:
		return
	var feet_half := (_feet.shape as RectangleShape2D).size.y / 2.0
	if vertical.y < 0.0:
		if _player.has_tool(Item.Id.SPRING) and height >= ledge.step_height():
			_cross_ledge(ledge.top() - feet_half - 2.0, -ledge.step_height())
	else:
		for far: float in ledge.landings():
			if _cross_ledge(ledge.bottom() + feet_half + 2.0 + far, ledge.step_height() + far):
				return


## No que ele encosta indo para push, ou null.
func _touched(push: Vector2, delta: float) -> Object:
	var probe := push * maxf(4.0, absf(_player.velocity.dot(push)) * delta + 2.0)
	var collision := KinematicCollision2D.new()
	if push and _player.test_move(_player.global_transform, probe, collision):
		return collision.get_collider()
	return null


## O pilar se sobe de qualquer lado com o pulo da mola forte. De cima, quem empurra a borda por
## EDGE_TICKS desce, e quem está no ar ou foi arremessado passa direto.
func _try_perch(direction: Vector2, delta: float) -> void:
	for push: Vector2 in [Vector2(0.0, signf(direction.y)), Vector2(signf(direction.x), 0.0)]:
		var perch := _touched(push, delta) as Perch
		if perch:
			_climb(perch, push)
			return
	_edge = 0


func _climb(perch: Perch, push: Vector2) -> void:
	var from := _player.global_position
	var half := (_feet.shape as RectangleShape2D).size / 2.0
	if perch.floor_area().has_point(from):
		_edge += 1
		if _edge >= EDGE_TICKS or is_airborne() or _player.is_knocked_back():
			var depth := Perch.BACK_STEP if push.y < 0.0 else Perch.STEP
			_cross(perch.way_down(from, push, half), depth)
	elif _player.has_tool(Item.Id.SPRING) and height >= Perch.STEP:
		var to := perch.way_up(from, push, half)
		_cross(to, -Perch.STEP if push.y < 0.0 else to.y - from.y)


## No ar, troca de camada para passar por cima dos inimigos. De volta ao chão,
## volta à camada comum assim que não houver inimigo embaixo dos pés.
func pass_enemies() -> void:
	if is_airborne() or carried:
		_set_passing_enemies(true)
	elif _passing_enemies and feet_fit(_player.global_position, Layers.ENEMY):
		_set_passing_enemies(false)


func _set_passing_enemies(passing: bool) -> void:
	if passing == _passing_enemies:
		return
	_passing_enemies = passing
	_player.collision_layer = Layers.AIR if passing else Layers.SCENERY
	_player.collision_mask = Layers.SCENERY if passing else Layers.SCENERY | Layers.ENEMY


## Diz se achou onde pousar.
func _cross_ledge(target_y: float, height_change: float) -> bool:
	for offset: int in LEDGE_SEARCH:
		if _cross(Vector2(_player.global_position.x + offset, target_y), height_change):
			return true
	return false


## Passa para o outro lado da beira, se os pés couberem lá. O desenho alcança em poucos ticks.
func _cross(target: Vector2, height_change: float) -> bool:
	if not feet_fit(target, _player.collision_mask):
		return false
	var drawn_before := _player.global_position - Vector2(0.0, height)
	_player.global_position = target
	height = maxf(height + height_change, 0.0)
	_player.art.lag = drawn_before - (target - Vector2(0.0, height))
	_edge = 0
	if height_change > 0.0:
		Sfx.play(&"ledge_drop")
	return true


## Diz se os pés caberiam na posição, sem encostar em nada destas camadas.
func feet_fit(at: Vector2, layers: int) -> bool:
	var probe := Probe.new(_feet.shape, at + _feet.position, [_player.get_rid()])
	probe.collision_mask = layers
	return probe.is_clear(_player)
