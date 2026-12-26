class_name TimedPlate
extends Area2D
## Botão de pressão com tempo. Pisado, fica ligado por hold_time segundos e
## abre as portas verdes da sala enquanto isso: é preciso correr para pegar
## a porta aberta. Pular ou flutuar por cima não o liga. O frisbee que passa
## por cima dele o liga também (press), de longe e por cima de buracos (2026-12-05).
##
## Solto, o disco verde sobe do aro, com a ampulheta da grade no meio e as luzes apagadas.
## Pisado, ele afunda, e as doze luzes acendem e se apagam uma a uma com o tempo. As portas
## contam junto com ele (ticked), porque quem corre para elas está de costas para o botão.
##
## A origem fica no meio da casa, na camada dos interruptores, ou um pouco para o lado
## (MechanismBuilder), porque o desenho é maior que ela.

signal changed(active: bool)
## Apagou uma luz, e sobram left.
signal ticked(left: int)

## A área que se pisa: com ela, o disco afunda quando o pé encosta no verde.
const SIZE := Vector2(24.0, 24.0)
## Quanto ele se afasta da parede, do buraco ou do objeto na casa de cada lado: a sobra do
## desenho para fora da casa e uma folga. Embaixo, também as pontas da grade de lanças.
const ASIDE := {
	Vector2i.LEFT: Vector2(10.0, 0.0),
	Vector2i.RIGHT: Vector2(-10.0, 0.0),
	Vector2i.UP: Vector2(0.0, 6.0),
	Vector2i.DOWN: Vector2(0.0, -10.0),
}
const SHEET := preload("res://art/timed_plate.res")
const LIGHT: Color = MechDoor.LIGHTS[ChapterMap.Block.TIMED_GATE]
const LIGHT_REACH := 72.0
## As luzes, e quantas, no fim, tocam mais agudo.
const MARKS := 12
const LAST_MARKS := 3

## Segundos ligado depois de pisado.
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


## Liga como se alguém pisasse nele agora: o frisbee.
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


## Quantas luzes ainda estão acesas.
func left() -> int:
	return MARKS - (Clock.tick - _press_tick) / _mark() if active else 0


## Ticks de uma luz.
func _mark() -> int:
	return GameMath.ticks(hold_time) / MARKS


## Um tique a cada luz que se apaga. A última é o disco que volta.
func _tick_down() -> void:
	var spent := Clock.tick - _press_tick
	if spent > 0 and spent % _mark() == 0:
		Sfx.play(&"plate_last" if left() <= LAST_MARKS else &"plate_tick", self)
		ticked.emit(left())


## O disco que afunda ou volta, e depois as luzes que restam ou ele solto.
func _draw() -> void:
	var moved := Clock.tick - _move_tick
	var moving := &"press" if active else &"release"
	if moved < SHEET.duration(moving):
		SHEET.draw(self, SHEET.frame(moving, moved))
		return
	var clip := &"time" if active else &"off"
	var spent := float(Clock.tick - _press_tick) / GameMath.ticks(hold_time)
	SHEET.draw(self, SHEET.frame(clip, floori(spent * SHEET.duration(clip))))
