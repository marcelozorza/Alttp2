class_name PitFall
extends Node2D
## Queda num buraco: o desenho de quem cai vai para o meio da casa, encolhe em
## degraus e escurece, até sumir no fundo. É só desenho: o inimigo e a bomba já
## saíram do jogo quando ela começa. O Giorgino usa as mesmas contas no desenho
## dele (player/player_art.gd).

const TICKS := 24
## Tamanhos por que o desenho passa até sumir.
const STEPS := 8
## Quanto ele desce na tela até o fim, em pixels.
const SINK := 14.0
const DARK := Color(0.05, 0.05, 0.14)

var _body := Sprite2D.new()
var _middle := 0.0
var _born_tick := 0
var _from := Vector2.ZERO


## Deixa cair o quadro de uma folha no lugar de near, que está saindo do jogo.
static func drop(near: Node2D, sheet: SpriteSheet, frame: int, flipped := false) -> void:
	var fall := PitFall.new()
	fall._middle = sheet.bounds(frame, flipped).get_center().y
	sheet.apply(fall._body, frame, flipped)
	var layer := near.get_tree().get_first_node_in_group("floor_effects")
	(layer if layer else near.get_parent()).add_child(fall)
	fall._from = near.global_position
	fall._place(0.0)


func _ready() -> void:
	_born_tick = Clock.tick
	_body.material = CreatureArt.FLASH_MATERIAL
	add_child(_body)


func _physics_process(_delta: float) -> void:
	var fallen := float(Clock.tick - _born_tick) / TICKS
	if fallen >= 1.0:
		queue_free()
	else:
		_place(fallen)


func _place(fallen: float) -> void:
	global_position = _from + shift(_from, fallen, _middle)
	scale = Vector2.ONE * size_at(fallen)
	_body.set_instance_shader_parameter(&"flash", shade(fallen))


## Tamanho do desenho na fração fallen da queda.
static func size_at(fallen: float) -> float:
	return 1.0 - floorf(clampf(fallen, 0.0, 1.0) * STEPS) / STEPS


## Desvio do desenho de quem caiu em from. O meio do corpo, na altura middle,
## fica no lugar enquanto ele encolhe, e o conjunto vai para o meio da casa e
## desce.
static func shift(from: Vector2, fallen: float, middle: float) -> Vector2:
	var tile := (Vector2(ChapterMap.cell_of(from)) + Vector2(0.5, 0.5)) * ChapterMap.TILE
	var aside := (tile - from) * minf(fallen * 2.0, 1.0)
	return ArtTexture.pixel(aside + Vector2(0.0, middle * (1.0 - size_at(fallen)) + SINK * fallen))


## Sombra do fundo sobre o desenho.
static func shade(fallen: float) -> Color:
	return Color(DARK, 0.9 * fallen)
