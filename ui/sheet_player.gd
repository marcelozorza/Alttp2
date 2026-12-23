class_name SheetPlayer
extends Node2D
## Uma sequência de uma folha que roda sozinha, também com o jogo parado. É o
## que se mexe nas telas de derrota, de fim e de vitória.

var _sheet: SpriteSheet
var _clip: StringName
var _ticks := 0


func _init(sheet: SpriteSheet, clip: StringName, at := Vector2.ZERO) -> void:
	_sheet = sheet
	_clip = clip
	position = at


func _physics_process(_delta: float) -> void:
	_ticks += 1
	queue_redraw()


func _draw() -> void:
	_sheet.draw(self, _sheet.frame(_clip, _ticks))
