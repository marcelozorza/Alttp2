class_name DoorReveal
extends Node
## A câmera mostra a grade que abre fora da tela, uma regra só para todo mecanismo de sala:
## pira, guizo, cata-vento, placa, interruptor e arena. Pedido de Marcelo em
## 2026-12-26: ele ouvia a vinheta e não via o que tinha aberto.
##
## Só conta para quem joga. A passagem fica livre no tick do mecanismo, e a grade espera a
## câmera para se mexer: o fio de centelhas sai na direção dela, o jogo para, a câmera vai até
## lá, as estacas descem com o som delas e a vinheta, e a câmera volta. Cada grade se mostra uma
## vez por visita, para a placa e o guizo das cercas, que se usam muitas vezes, não cansarem.
##
## A grade que pede vários cata-ventos ou guizos roxos se mostra a cada um: a câmera vai até ela,
## a lâmpada dele se acende, e se vê quantas faltam. Marcelo girou três cata-ventos sem saber o
## que tinham feito (2026-12-26).
##
## A grade embaixo dos botões ou do minimapa conta como fora da tela, e os dois somem enquanto a
## câmera mostra. No celeiro do moinho, a grade do cata-vento abria atrás dos botões, e Marcelo
## só ouviu (2026-12-26).

## Ticks em que o jogo ainda corre, para o mecanismo reagir e o fio sair.
const THREAD := 16
## Pixels que a câmera anda por tick, e o menor e o maior tempo do caminho.
const PACE := 14.0
const LEAST_WAY := 20
const MOST_WAY := 40
## Ticks da câmera parada diante da grade antes de ela abrir e depois.
const BEFORE := 8
const AFTER := 22

## Os nós que desenham conforme a câmera e seguem com o jogo parado.
var _views: Array = []
var _camera: Camera2D
var _hud: Control
var _rooms: ChapterRooms
## As grades que já se mostraram ou que já se viu abrir.
var _known := {}
## As que vão se mostrar agora, e a que fica no meio da tela.
var _doors: Array = []
var _jingle := false
var _room := Rect2i()
var _age := 0
var _showing := false
## De onde a câmera sai e aonde vai, os ticks do caminho e os do que há para ver.
var _from := Vector2.ZERO
var _to := Vector2.ZERO
var _way := 0
var _opens := 0


func _init(camera: Camera2D, hud: Control, rooms: ChapterRooms, views: Array) -> void:
	_camera = camera
	_hud = hud
	_rooms = rooms
	_views = views + [camera, hud]


func _ready() -> void:
	set_physics_process(false)


## Só um teste sai da dungeon no meio, e o jogo não pode ficar parado.
func _exit_tree() -> void:
	if _showing:
		get_tree().paused = false


## A câmera está longe do Giorgino, com o jogo parado.
func is_showing() -> bool:
	return _showing


## Abre as grades da sala em curso que algo acaba de mover. causes são os lugares do que as
## moveu. Com jingle, a vinheta de charada resolvida toca quando elas abrem. closing são as que
## fecham no mesmo golpe: com uma delas à vista, já se vê o que ele fez. rest são os segundos que
## a vinheta espera quando não há câmera, para outro som acabar antes dela.
func open(
	doors: Array, causes: PackedVector2Array, jingle := false, closing: Array = [], rest := 0.0
) -> void:
	var moved := doors.filter(func(door: SwitchDoor) -> bool: return not door.open)
	var apart := not (moved + closing).any(_is_seen) and not moved.all(_is_known)
	for door: SwitchDoor in moved:
		_known[door] = true
		door.set_open(true, apart, causes)
		if apart:
			door.stand_by()
	if apart:
		_wait(moved, jingle)
	elif jingle and moved and rest > 0.0:
		get_tree().create_timer(rest, false, true).timeout.connect(Sfx.play.bind(&"solved"))
	elif jingle and moved:
		Sfx.play(&"solved")


## Mostra nas grades a lâmpada que acaba de se acender, a de um dos vários mecanismos que elas
## pedem. cause é o lugar dele.
func count(doors: Array, cause: Vector2) -> void:
	if doors.is_empty():
		return
	var apart := not doors.any(_is_seen)
	for door: MechDoor in doors:
		door.trace(cause)
		door.stand_by()
		if not apart:
			door.come_down()
	if apart:
		_wait(doors, false)


func _is_known(door: SwitchDoor) -> bool:
	return _known.has(door)


## Metade da grade está à vista na tela, fora do que o HUD cobre, ou vai estar assim que a
## câmera, que segue o Giorgino com um atraso, chegar aonde vai.
func _is_seen(door: SwitchDoor) -> bool:
	var view := Rect2(_camera.position - Stage.SCREEN / 2.0, Stage.SCREEN)
	view = view.grow_side(SIDE_TOP, -CameraFollow.HUD_HEIGHT)
	var area := Rect2(door.global_position, door.size)
	var in_view := view.intersection(area).get_area()
	for cover: Rect2 in _hud.call("covers"):
		cover.position += _camera.position - Stage.SCREEN / 2.0
		in_view -= cover.intersection(area).get_area()
	return in_view >= area.get_area() / 2.0


func _wait(doors: Array, jingle: bool) -> void:
	_give_up()
	_doors = doors
	_jingle = jingle
	_room = _rooms.current
	_age = 0
	set_physics_process(true)


## A câmera não vai mais, e as que esperavam por ela descem onde estão.
func _give_up() -> void:
	_come_down()
	_doors = []
	set_physics_process(false)


func _come_down() -> void:
	for door: SwitchDoor in _doors:
		door.come_down()
	if _doors and _jingle:
		Sfx.play(&"solved")


func _physics_process(_delta: float) -> void:
	_age += 1
	if _showing:
		_show()
	elif _changed_mind():
		_give_up()
	# No tick em que quem olha em volta da câmera olha, porque parado o relógio não anda.
	elif _age >= THREAD and Clock.tick % Footing.LOOK_TICKS == 0:
		_leave()


## Ele mudou de sala, caiu, ou as grades já não têm o que mostrar: fecharam de novo.
func _changed_mind() -> bool:
	var player := Player.find(get_tree())
	if _rooms.current != _room or player == null or player.is_dead():
		return true
	return not _doors.all(func(door: SwitchDoor) -> bool: return door.is_waiting())


func _leave() -> void:
	var at := Player.find(get_tree()).global_position
	var nearest: SwitchDoor = _doors[0]
	for door: SwitchDoor in _doors:
		if door.middle().distance_to(at) < nearest.middle().distance_to(at):
			nearest = door
	_from = _camera.position
	_to = CameraFollow.centered(nearest.middle(), _rooms.pixels(_room))
	_way = clampi(roundi(_from.distance_to(_to) / PACE), LEAST_WAY, MOST_WAY)
	_opens = nearest.show_ticks()
	_age = 0
	_hold(true)


## Para o jogo e solta a câmera, ou devolve os dois.
func _hold(showing: bool) -> void:
	_showing = showing
	get_tree().paused = showing
	process_mode = Node.PROCESS_MODE_ALWAYS if showing else Node.PROCESS_MODE_INHERIT
	# A água que espelha sai da cena na dungeon que não tem nenhuma.
	for view: Node in _views.filter(is_instance_valid):
		view.process_mode = process_mode
	_camera.position_smoothing_enabled = not showing


## A câmera vai, as grades abrem e a câmera volta.
func _show() -> void:
	var there := _way + BEFORE
	var back := there + _opens + AFTER
	if _age <= _way:
		_look(float(_age) / _way)
	elif _age == there:
		_come_down()
	elif _age > there and _age <= back:
		for door: SwitchDoor in _doors:
			door.advance()
	elif _age > back:
		_look(1.0 - float(_age - back) / _way)
	if _age == back + _way:
		_doors = []
		_hold(false)
		_camera.reset_smoothing()
		set_physics_process(false)


func _look(share: float) -> void:
	_camera.position = _from.lerp(_to, smoothstep(0.0, 1.0, share))
