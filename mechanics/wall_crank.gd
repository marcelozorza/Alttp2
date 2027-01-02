class_name WallCrank
extends WallDevice
## Manivela na parede da sala da toupeira (enemies/drill_mole.gd), uma no meio de cada parede
## sem porta (pedido de Marcelo em 2026-12-27). O cabo dela acaba no mesmo gancho dos postes da
## guia, e só a guia a alcança: presa nele, ela o puxa para baixo, e do teto cai uma pedra
## enorme em cima da toupeira, onde ela estiver.
##
## A manivela usada fica travada até as três terem sido usadas. As três voltam juntas quando a
## toupeira torna a cavar. Com a pedra no ar ou ela caída, nenhuma se move, para não gastar uma
## à toa.

## O cabo chegou embaixo.
signal turned

enum State { SPENT, READY, TURNING }

const GROUP := &"wall_cranks"
const SHEET := preload("res://art/wall_crank.res")
## Ticks que a guia leva puxando o cabo.
const TURN_TICKS := 18
## O gancho do cabo, onde a argola da guia prende, a partir do meio das duas casas: à espera e
## em cada quadro da volta. Na parede de frente e na do oeste, que a do leste espelha. Saem de
## grips, em tools/pixel/sprites/sockets.py.
const FRONT_GRIPS: Array[Vector2] = [
	Vector2(13.0, -5.0),
	Vector2(14.0, -4.0),
	Vector2(14.0, 0.0),
	Vector2(12.0, 7.0),
	Vector2(7.0, 12.0),
	Vector2(4.0, 14.0),
	Vector2(5.0, 13.0),
]
const SIDE_GRIPS: Array[Vector2] = [
	Vector2(10.0, -15.0),
	Vector2(11.0, -16.0),
	Vector2(14.0, -17.0),
	Vector2(19.0, -16.0),
	Vector2(23.0, -12.0),
	Vector2(24.0, -10.0),
	Vector2(24.0, -11.0),
]
const POSES: Dictionary[State, StringName] = {
	State.SPENT: &"spent", State.READY: &"ready", State.TURNING: &"turn"
}
## A luz da que está pronta.
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.TORCH_DOOR]
const READY_REACH := 52.0

var _state := State.SPENT
var _state_tick := 0
## Se a pedra tem em quem cair.
var _armed := false
var _light: Lighting.Source


## A manivela pronta a que a guia chega, ou null.
static func facing(leash: Leash, tip: Vector2) -> WallCrank:
	for crank: WallCrank in all(leash):
		if crank._state == State.READY and crank._armed and crank.meets(tip, leash.direction):
			return crank
	return null


static func all(near: Node) -> Array[Node]:
	return near.get_tree().get_nodes_in_group(GROUP)


## A toupeira cava: as que restam funcionam, e, sem nenhuma, as três voltam. Com uma girando, a
## pedra já vem, e nenhuma se arma: é o puxão dado no fim da patada.
static func arm(near: Node) -> void:
	var cranks := all(near)
	if cranks.any(func(crank: WallCrank) -> bool: return crank._state == State.TURNING):
		return
	var spent := cranks.all(func(crank: WallCrank) -> bool: return crank._state == State.SPENT)
	for crank: WallCrank in cranks:
		crank._armed = true
		if spent:
			crank._enter(State.READY)


## Trava todas, com a luta por começar ou acabada.
static func lock_all(near: Node) -> void:
	for crank: WallCrank in all(near):
		crank._armed = false
		crank._enter(State.SPENT)


## Um fio de centelhas de um ponto a cada manivela pronta, que se acende: é ali.
static func point_from(near: Node2D, from: Vector2) -> void:
	for crank: WallCrank in all(near):
		if crank._state == State.READY and crank._armed:
			SparkThread.run(near, from, crank.heart(), &"torch")
			Lighting.flash(crank.heart(), LIGHT)


func _ready() -> void:
	add_to_group(GROUP)
	_light = Lighting.add(self, 0.0, LIGHT, 0.0, heart() - global_position)
	_state_tick = Clock.tick - SHEET.duration(_clip(&"spent"))


## Onde a guia segura o cabo agora.
func grip() -> Vector2:
	var grips := FRONT_GRIPS if side.y else SIDE_GRIPS
	var step := 0
	if _state == State.TURNING:
		step = 1 + (Clock.tick - _state_tick) / SHEET.pace(_clip(&"turn"))
	var at := grips[mini(step, grips.size() - 1)]
	return global_position + (at * Vector2(-1.0, 1.0) if side == Vector2.RIGHT else at)


## A guia prendeu no cabo e puxa.
func turn() -> void:
	for crank: WallCrank in all(self):
		crank._armed = false
	_enter(State.TURNING)
	Sfx.play(&"disc_loose", self)


func is_turning() -> bool:
	return _state == State.TURNING


func _physics_process(_delta: float) -> void:
	if _light:
		_light.radius = READY_REACH if _state == State.READY else 0.0
	if _state == State.TURNING and Clock.tick - _state_tick >= TURN_TICKS:
		_enter(State.SPENT)
		Sfx.play(&"switch_lock", self)
		Lighting.flash(heart(), LIGHT)
		turned.emit()
	queue_redraw()


func _enter(state: State) -> void:
	if state != _state:
		_state = state
		_state_tick = Clock.tick


func _draw() -> void:
	var index := SHEET.frame(_clip(POSES[_state]), Clock.tick - _state_tick)
	SHEET.draw(self, index)
