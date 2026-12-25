class_name TimedPlate
extends Area2D
## Placa de pressão com tempo. Pisada, fica ligada por hold_time segundos e
## abre as portas verdes da sala enquanto isso: é preciso correr para pegar
## a porta aberta. O anel em volta mostra o tempo que resta. Pular ou
## flutuar por cima não a liga. O osso bumerangue que passa por cima dela a
## liga também (press), de longe e por cima de buracos (2026-12-05).
##
## Solta, a gema fica apagada. Pisada, o disco afunda, a gema acende e as doze
## marcas do mostrador se apagam uma a uma com o tempo. As portas contam junto com ele
## (ticked), porque quem corre para elas está de costas para a placa.
##
## A origem fica no centro da casa, na camada dos interruptores.

signal changed(active: bool)
## Apagou uma marca, e sobram left.
signal ticked(left: int)

const SIZE := Vector2(24.0, 24.0)
const SHEET := preload("res://art/timed_plate.res")
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.TIMED_GATE]
const LIGHT_REACH := 60.0
## As marcas do mostrador, e quantas, no fim, tocam mais agudo.
const MARKS := 12
const LAST_MARKS := 3

## Segundos ligada depois de pisada.
var hold_time := 4.0
var active := false

var _press_tick := -100000
## Quando o disco afundou ou voltou.
var _move_tick := -1000
var _light: Lighting.Source


func _ready() -> void:
	add_to_group("timed_plates")
	add_child(BoxShape.make(SIZE))
	monitorable = false
	collision_mask = Layers.SCENERY
	_light = Lighting.add(self, 0.0, LIGHT)


## Liga a placa como se alguém pisasse nela agora: o osso bumerangue.
func press() -> void:
	_press_tick = Clock.tick


func _physics_process(_delta: float) -> void:
	for body: Node2D in get_overlapping_bodies():
		var player := body as Player
		if player and not player.is_floating():
			_press_tick = Clock.tick
	var now_active := Clock.tick - _press_tick < GameMath.ticks(hold_time)
	if now_active != active:
		active = now_active
		_move_tick = Clock.tick
		Sfx.play(&"switch_press" if active else &"switch_release", self)
		if _light:
			_light.radius = LIGHT_REACH if active else 0.0
		changed.emit(active)
	if active:
		_tick_down()
	if active or Clock.tick - _move_tick <= SHEET.duration(&"release"):
		queue_redraw()


## Quantas marcas ainda estão acesas.
func left() -> int:
	return MARKS - (Clock.tick - _press_tick) / _mark() if active else 0


## Ticks de uma marca.
func _mark() -> int:
	return GameMath.ticks(hold_time) / MARKS


## Um tique a cada marca que se apaga. A última é a placa que volta.
func _tick_down() -> void:
	var spent := Clock.tick - _press_tick
	if spent > 0 and spent % _mark() == 0:
		Sfx.play(&"plate_last" if left() <= LAST_MARKS else &"plate_tick", self)
		ticked.emit(left())


## O disco que afunda ou volta, e depois o mostrador ou a placa solta.
func _draw() -> void:
	var moved := Clock.tick - _move_tick
	var moving := &"press" if active else &"release"
	if moved < SHEET.duration(moving):
		SHEET.draw(self, SHEET.frame(moving, moved))
		return
	var clip := &"time" if active else &"off"
	var spent := float(Clock.tick - _press_tick) / GameMath.ticks(hold_time)
	SHEET.draw(self, SHEET.frame(clip, floori(spent * SHEET.duration(clip))))
