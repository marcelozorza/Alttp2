class_name HomeEntrance
extends WorldDoor
## A casa do Giorgino no mundo: a porta está sempre aberta e a luz, sempre acesa. Não tem
## número, porque não é uma dungeon.

signal entered

const SHEET := preload("res://art/entrance_home.res")


func _ready() -> void:
	super()
	_light_door(DOOR_LIGHT)


func _touched() -> void:
	super()
	entered.emit()


func _draw() -> void:
	SHEET.draw(self, SHEET.frame(&"front", 0))
