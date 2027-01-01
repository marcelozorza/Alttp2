class_name DiscSocket
extends WallDevice
## Encaixe do frisbee, na parede da sala da pantera (enemies/panther.gd), um no meio de cada
## parede sem porta (pedido de Marcelo em 2026-12-26: "um buraco que seja na forma do frisbee,
## para a pessoa entender que ela tem que jogar o frisbee ali dentro"). Desde 2026-12-28 cada um
## é uma vitrola de corneta (tools/pixel/models/phonograph.py): aberta, a tampa está levantada e o
## prato vazio, de ferro com a beira verde acesa, espera o disco; com ele preso, o frisbee gira no
## prato como um disco, com o braço da agulha baixado, enquanto toca a canção de ninar.
##
## O frisbee lançado contra um encaixe aberto fica preso nele por HOLD_TIME segundos, e enquanto
## está preso a pantera apanha. No fim ele pula no prato, se solta e volta sozinho à mão. O
## encaixe usado fica fechado, com a tampa de ferro, até os três terem sido usados, e aí os três
## reabrem juntos (Marcelo, 2026-12-26, depois de vencê-la fácil demais: antes ele reabria com o
## seguinte). Assim a luta anda pela sala, e sempre há um aberto, porque o último a se fechar
## abre todos.
##
## Eles ficam fechados até a pantera acordar, e se fecham de vez com ela vencida. O frisbee
## nunca se perde: o encaixe que se fecha solta o que segura.

enum State { SHUT, OPEN, HELD }

const GROUP := &"disc_sockets"
const SHEET := preload("res://art/disc_socket.res")
## Segundos em que o frisbee fica preso, e os ticks antes de se soltar em que ele pula no prato.
const HOLD_TIME := 5.0
const LOOSE_TICKS := 40
## A luz do aberto, curta, e a de quem segura o frisbee.
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.TORCH_DOOR]
const OPEN_REACH := 52.0
const HELD_REACH := 96.0

var _state := State.SHUT
var _state_tick := 0
var _disc: Boomerang
var _light: Lighting.Source


## O encaixe aberto em que o frisbee acaba de bater, ou null.
static func facing(disc: Boomerang) -> DiscSocket:
	for socket: DiscSocket in _all(disc):
		if socket._state == State.OPEN and socket.meets(disc.global_position, disc.direction):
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


func _free_disc() -> void:
	if is_instance_valid(_disc):
		_disc.release()
	_disc = null


func _enter(state: State) -> void:
	if state != _state:
		_state = state
		_state_tick = Clock.tick


func _draw() -> void:
	var pose := &"open"
	var age := Clock.tick - _state_tick
	if _state == State.SHUT:
		pose = &"shut"
	elif _state == State.HELD:
		pose = &"loose" if ticks_left() <= LOOSE_TICKS else &"held"
	SHEET.draw(self, SHEET.frame(_clip(pose), age))


## A sequência de uma pose, conforme a parede. Cada uma tem o desenho dela: a do fundo de frente,
## e as dos lados em pé, de costas para a parede e viradas para a sala, a do leste espelhada e
## com a luz do mesmo lado que as outras.
func _clip(pose: StringName) -> StringName:
	var wall := &"front_"
	if side == Vector2.LEFT:
		wall = &"west_"
	elif side == Vector2.RIGHT:
		wall = &"east_"
	return StringName(wall + pose)
