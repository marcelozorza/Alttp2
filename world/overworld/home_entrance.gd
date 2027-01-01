class_name HomeEntrance
extends WorldDoor
## A casa do Giorgino no mundo: a porta está sempre aberta e a luz, sempre acesa. Não tem
## número, porque não é uma dungeon.

signal entered

const SHEET := preload("res://art/entrance_home.res")
## As paredes da casinha, com a tigela, passam das duas casas da porta.
const BASE := Vector2(-44.0, 43.0)


func _ready() -> void:
	super()
	_light_door(DOOR_LIGHT)


func _base() -> Vector2:
	return BASE


func _touched() -> void:
	super()
	entered.emit()


func _draw() -> void:
	SHEET.draw(self, SHEET.frame(&"front", 0))
