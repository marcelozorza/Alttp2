class_name FloorSwitch
extends Area2D
## Interruptor no chão. Fica pressionado enquanto o personagem está em cima,
## o que abre a grade da sala só enquanto ele fica ali, e de vez quando um
## bloco pesado para em cima dele: o bloco trava no lugar, e o losango dele acende.
## É o mecanismo do bloco pesado sobre o interruptor.
##
## A origem fica no centro da casa. Ele fica numa camada própria (Switches),
## acima do chão e abaixo dos objetos. Pular por cima não o pressiona.

signal changed(pressed: bool)

const SHEET := preload("res://art/floor_switch.res")
const SIZE := Vector2(24.0, 24.0)
## Distância, em pixels, do centro do bloco ao lugar certo para ele travar.
const SNAP_DISTANCE := 12.0
## Onde fica a origem de um bloco em cima do interruptor, relativa à do
## interruptor: no centro da base do bloco, embaixo da casa.
const BLOCK_OFFSET := Vector2(0.0, 16.0)
## A luz da gema acesa, com o personagem em cima.
const LIGHT := Color("#e6a531")
const LIGHT_REACH := 60.0

var pressed := false
## Um bloco travou em cima: fica pressionado de vez.
var held := false

## Quando a pedra afundou ou voltou.
var _move_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	add_child(BoxShape.make(SIZE))
	monitorable = false
	_light = Lighting.add(self, 0.0, LIGHT)


## Recebe o bloco: ele trava no lugar, e o interruptor não solta mais.
func seat(block: HeavyBlock) -> void:
	block.lock_at(global_position + BLOCK_OFFSET)
	held = true
	pressed = true
	# O bloco cobre a gema, e quem brilha é a dele.
	if _light:
		_light.radius = 0.0
	queue_redraw()


func _physics_process(_delta: float) -> void:
	if Clock.tick - _move_tick <= SHEET.duration(&"press"):
		queue_redraw()
	if held:
		return
	var was_pressed := pressed
	pressed = false
	for body: Node2D in get_overlapping_bodies():
		if body is Player:
			pressed = pressed or not (body as Player).is_airborne()
		elif body is HeavyBlock and _fits(body as HeavyBlock):
			seat(body as HeavyBlock)
			(body as HeavyBlock).shine()
	if held:
		Sfx.play(&"switch_lock", self)
		Sfx.play(&"solved")
	elif pressed != was_pressed:
		Sfx.play(&"switch_press" if pressed else &"switch_release", self)
	if pressed != was_pressed:
		_move_tick = Clock.tick
		if _light:
			_light.radius = LIGHT_REACH if pressed and not held else 0.0
		changed.emit(pressed)


## Se o bloco parou perto o bastante do lugar certo para travar.
func _fits(block: HeavyBlock) -> bool:
	var distance := block.global_position.distance_to(global_position + BLOCK_OFFSET)
	return not block.is_tumbling() and distance <= SNAP_DISTANCE


## A pedra que afunda ou volta, e depois a que fica embaixo ou em cima.
func _draw() -> void:
	var moved := Clock.tick - _move_tick
	var clip := &"press" if pressed else &"release"
	if moved >= SHEET.duration(clip):
		clip = &"pressed" if pressed else &"up"
	SHEET.draw(self, SHEET.frame(clip, moved))


## As grades de uma sala abrem enquanto algum interruptor dela está pressionado. Recebe os
## interruptores e as grades da sala, e os lugares do que mudou agora.
static func sync_gates(
	switches: Array, gates: Array, silently := false, causes := PackedVector2Array()
) -> void:
	var any_pressed := switches.any(func(switch: FloorSwitch) -> bool: return switch.pressed)
	for gate: SwitchDoor in gates:
		gate.set_open(any_pressed, silently, causes)
