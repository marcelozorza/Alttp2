class_name TimedPlate
extends Area2D
## Placa de pressão com tempo. Pisada, fica ligada por hold_time segundos e
## abre as portas verdes da sala enquanto isso: é preciso correr para pegar
## a porta aberta. O anel em volta mostra o tempo que resta. Pular ou
## flutuar por cima não a liga. O osso bumerangue que passa por cima dela a
## liga também (press), de longe e por cima de buracos (2026-12-05).
##
## Solta, a gema fica apagada. Pisada, o disco afunda, a gema acende e as doze
## marcas do mostrador se apagam uma a uma com o tempo.
##
## A origem fica no centro da casa, na camada dos interruptores.

signal changed(active: bool)

const SIZE := Vector2(24.0, 24.0)
const SHEET := preload("res://art/timed_plate.res")
const LIGHT := Color("#62ab4a")
const LIGHT_REACH := 60.0
## As marcas do mostrador, e quantas, no fim, tocam mais agudo.
const MARKS := 12
const LAST_MARKS := 3

## Segundos ligada depois de pisada.
var hold_time := 4.0
var active := false

var _press_tick := -100000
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
		Sfx.play(&"switch_press" if active else &"switch_release", self)
		if _light:
			_light.radius = LIGHT_REACH if active else 0.0
		changed.emit(active)
		queue_redraw()
	if active:
		_tick_down()
		queue_redraw()


## Um tique a cada marca que se apaga. A última é a placa que volta.
func _tick_down() -> void:
	var spent := Clock.tick - _press_tick
	var mark := GameMath.ticks(hold_time) / MARKS
	if spent > 0 and spent % mark == 0:
		var left := MARKS - spent / mark
		Sfx.play(&"plate_last" if left <= LAST_MARKS else &"plate_tick", self)


func _draw() -> void:
	var clip := &"time" if active else &"off"
	var spent := float(Clock.tick - _press_tick) / GameMath.ticks(hold_time)
	SHEET.draw(self, SHEET.frame(clip, floori(spent * SHEET.duration(clip))))
