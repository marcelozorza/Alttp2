class_name DiscSocket
extends Node2D
## Encaixe na forma do frisbee, na parede da sala da pantera (enemies/panther.gd), um no meio
## de cada parede sem porta (pedido de Marcelo em 2026-12-26: "um buraco que seja na forma do
## frisbee, para a pessoa entender que ela tem que jogar o frisbee ali dentro").
##
## O frisbee lançado contra um encaixe aberto fica preso nele por HOLD_TIME segundos, e enquanto
## está preso a pantera apanha. No fim ele treme, se solta e volta sozinho à mão. O encaixe usado
## fica fechado, com a tampa de ferro, até os três terem sido usados, e aí os três reabrem juntos
## (Marcelo, 2026-12-26, depois de vencê-la fácil demais: antes ele reabria com o seguinte). Assim
## a luta anda pela sala, e sempre há um aberto, porque o último a se fechar abre todos.
##
## Eles ficam fechados até a pantera acordar, e se fecham de vez com ela vencida. O frisbee
## nunca se perde: o encaixe que se fecha solta o que segura.
##
## A origem é o meio das duas casas de parede que ele ocupa.

enum State { SHUT, OPEN, HELD }

const GROUP := &"disc_sockets"
const SHEET := preload("res://art/disc_socket.res")
## Casas de parede que ele ocupa.
const TILES := 2
## Segundos em que o frisbee fica preso, e os ticks antes de se soltar em que ele treme.
const HOLD_TIME := 3.5
const LOOSE_TICKS := 40
## Largura, em pixels, em que o frisbee entra, e a distância da face da parede em que ele já
## está nela. Quem fica de frente para qualquer uma das duas casas acerta.
const MOUTH := 52.0
const REACH := 14.0
## A luz do aberto, curta, e a de quem segura o frisbee.
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.TORCH_DOOR]
const OPEN_REACH := 52.0
const HELD_REACH := 96.0

## O lado da sala em que ele fica.
var side := Vector2.UP

var _state := State.SHUT
var _state_tick := 0
var _disc: Boomerang
var _light: Lighting.Source


## As duas casas do meio de cada parede da sala da pantera, pelo lado dela. A parede com
## porta fica de fora, e uma sala sem pantera não tem nenhuma.
static func places_in(map: ChapterMap, room: Rect2i) -> Dictionary[Vector2i, Rect2i]:
	var places: Dictionary[Vector2i, Rect2i] = {}
	if not room.has_point(map.find(MapLegend.PANTHER)):
		return places
	var middle := room.position + room.size / 2 - Vector2i.ONE
	var last := room.end - Vector2i.ONE
	var sides := {
		Vector2i.UP: Rect2i(middle.x, room.position.y, TILES, 1),
		Vector2i.LEFT: Rect2i(room.position.x, middle.y, 1, TILES),
		Vector2i.RIGHT: Rect2i(last.x, middle.y, 1, TILES),
		Vector2i.DOWN: Rect2i(middle.x, last.y, TILES, 1),
	}
	for way: Vector2i in sides:
		if ChapterMap.cells_in(sides[way]).all(map.is_wall):
			places[way] = sides[way]
	return places


## O encaixe aberto em que o frisbee acaba de bater, ou null.
static func facing(disc: Boomerang) -> DiscSocket:
	for socket: DiscSocket in _all(disc):
		if socket._state == State.OPEN and socket._meets(disc):
			return socket
	return null


## O que segura o frisbee agora, ou null.
static func holding(near: Node) -> DiscSocket:
	for socket: DiscSocket in _all(near):
		if socket._state == State.HELD:
			return socket
	return null


## Abre todos, ou fecha todos e solta o frisbee.
static func set_all(near: Node, open: bool) -> void:
	for socket: DiscSocket in _all(near):
		socket._free_disc()
		socket._enter(State.OPEN if open else State.SHUT)


## Um fio de centelhas de um ponto a cada encaixe aberto, que se acende: é ali.
static func point_from(near: Node2D, from: Vector2) -> void:
	for socket: DiscSocket in _all(near):
		if socket._state == State.OPEN:
			SparkThread.run(near, from, socket.heart(), &"torch")
			Lighting.flash(socket.heart(), LIGHT)


static func _all(near: Node) -> Array[Node]:
	return near.get_tree().get_nodes_in_group(GROUP)


func _ready() -> void:
	add_to_group(GROUP)
	_light = Lighting.add(self, 0.0, LIGHT, 0.0, heart() - global_position)
	_state_tick = Clock.tick - SHEET.duration(_clip(&"shut"))


## O meio da boca, na face da parede.
func heart() -> Vector2:
	return global_position - side * ChapterMap.TILE / 4.0


## Prende o frisbee.
func take(disc: Boomerang) -> void:
	_disc = disc
	_enter(State.HELD)
	Lighting.flash(heart(), LIGHT)
	Sfx.play(&"disc_lock", self)


## Ticks que faltam para o frisbee se soltar.
func ticks_left() -> int:
	return GameMath.ticks(HOLD_TIME) - (Clock.tick - _state_tick) if _state == State.HELD else 0


func _physics_process(_delta: float) -> void:
	if _light:
		_light.radius = {State.OPEN: OPEN_REACH, State.HELD: HELD_REACH}.get(_state, 0.0)
	if _state == State.HELD:
		if ticks_left() == LOOSE_TICKS:
			Sfx.play(&"disc_loose", self)
		if ticks_left() <= 0 or not is_instance_valid(_disc):
			_let_go()
	queue_redraw()


## Solta o frisbee e se fecha. Quando este era o último aberto, os três reabrem.
func _let_go() -> void:
	_free_disc()
	_enter(State.SHUT)
	Sfx.play(&"disc_free", self)
	if _all(self).all(func(socket: DiscSocket) -> bool: return socket._state == State.SHUT):
		set_all(self, true)


## Se o frisbee vai de encontro à parede dele, encostado nela, na altura da boca.
func _meets(disc: Boomerang) -> bool:
	if not disc.direction.is_equal_approx(side):
		return false
	var gap := global_position - disc.global_position
	var depth := gap.dot(side) - ChapterMap.TILE / 2.0
	return depth <= REACH and absf(gap.dot(side.orthogonal())) <= MOUTH / 2.0


func _free_disc() -> void:
	if is_instance_valid(_disc):
		_disc.release()
	_disc = null


func _enter(state: State) -> void:
	if state != _state:
		_state = state
		_state_tick = Clock.tick


func _clip(pose: StringName) -> StringName:
	return StringName(("side_" if side.x else "front_") + pose)


func _draw() -> void:
	var pose := &"open"
	var age := Clock.tick - _state_tick
	if _state == State.SHUT:
		pose = &"shut"
	elif _state == State.HELD:
		pose = &"loose" if ticks_left() <= LOOSE_TICKS else &"held"
	SHEET.draw(self, SHEET.frame(_clip(pose), age), Vector2.ZERO, side == Vector2.RIGHT)
