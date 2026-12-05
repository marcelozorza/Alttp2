class_name TimedPlate
extends Area2D
## Placa de pressão com tempo. Pisada, fica ligada por hold_time segundos e
## abre as portas verdes da sala enquanto isso: é preciso correr para pegar
## a porta aberta. O anel em volta mostra o tempo que resta. Pular ou
## flutuar por cima não a liga. O osso bumerangue que passa por cima dela a
## liga também (press), de longe e por cima de buracos (2026-12-05).
##
## Arte de tools/art/gba_mecanismos.py: solta, a gema fica apagada; pisada, o
## disco afunda, a gema acende e o arco do tempo corre no sulco do mostrador,
## desenhado aqui por cima do desenho.
##
## A origem fica no centro da casa, na camada dos interruptores.

signal changed(active: bool)

const SIZE := Vector2(24.0, 24.0)
const TEXTURE := preload("res://art/timed_plate.svg")
const LIT_TEXTURE := preload("res://art/timed_plate_lit.svg")
## Cor do arco do tempo, o verde mais claro da paleta.
const ARC_COLOR := Color("dff29a")

## Segundos ligada depois de pisada.
var hold_time := 4.0
var active := false

var _press_tick := -100000


func _ready() -> void:
	add_to_group("timed_plates")
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = SIZE
	shape.shape = rectangle
	add_child(shape)
	monitorable = false
	collision_mask = Layers.SCENERY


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
		Sfx.play(&"switch_press" if active else &"switch_release")
		changed.emit(active)
	if active:
		queue_redraw()


func _draw() -> void:
	draw_texture(LIT_TEXTURE if active else TEXTURE, Vector2(-16.0, -16.0))
	if not active:
		return
	var left := 1.0 - float(Clock.tick - _press_tick) / GameMath.ticks(hold_time)
	draw_arc(Vector2.ZERO, 9.0, -PI / 2.0, -PI / 2.0 + TAU * left, 24, ARC_COLOR, 3.0)
