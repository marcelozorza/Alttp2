class_name Home
extends Node2D
## A casa do Giorgino, uma sala só, com as coisas dele e sem perigo nenhum, como a casa do Link
## no começo do jogo (pedido de Marcelo em 2026-12-26). O mapa fica em home_layout.gd, e o
## desenho, em home_view.gd. A cama em que ele dorme fica em home_bed.gd.
##
## Aqui se anda, se pausa e se salva como no mundo, e continuar uma partida salva em casa volta
## a ela, no mesmo ponto. A porta fica no meio da parede do sul e dá na frente da casa.

const GROUP := &"home"
## A parede e a porta.
const SOLID := "#"
const EXIT := "h"
const PLAYER_SCENE := preload("res://player/player.tscn")
const MUSIC := &"title"

var map: ChapterMap

var _player: Player
var _leaving := false

@onready var _walls: StaticBody2D = $Walls
@onready var _objects: Node2D = $Objects
@onready var _camera: Camera2D = $Camera


## Se a cena em curso é a casa.
static func is_open(tree: SceneTree) -> bool:
	return tree.get_first_node_in_group(GROUP) != null


func _ready() -> void:
	add_to_group(GROUP)
	Music.play(MUSIC)
	map = ChapterMap.new(HomeLayout.MAP, {})
	MapWalls.build(
		map.cells.filter(func(cell: Vector2i) -> bool: return SOLID.contains(map.tile(cell))),
		_walls
	)
	for place: Rect2 in HomeLayout.FURNITURE:
		_walls.add_child(BoxShape.make(place.size, place.get_center()))
	_player = PLAYER_SCENE.instantiate() as Player
	# De frente para a porta, que tem duas casas.
	_player.position = ChapterMap.center_of(map.find("@")) + Vector2(ChapterMap.TILE / 2.0, 0.0)
	if Progress.return_spot != Progress.NO_SPOT:
		_player.position = Progress.return_spot
	Progress.return_spot = Progress.NO_SPOT
	Progress.return_entrance = Progress.NO_ENTRANCE
	_objects.add_child(_player)
	_player.facing = Vector2.UP
	_player.restore(Progress.tools, Progress.max_health)
	var bed := HomeBed.new()
	bed.player = _player
	bed.music = MUSIC
	# Por cima do desenho da sala e por baixo de quem anda.
	$View.add_child(bed)
	_camera.make_current()
	_camera.position = CameraFollow.centered(_player.global_position, map.area())
	_camera.reset_smoothing()


func _physics_process(_delta: float) -> void:
	if Progress.active:
		Progress.run_ticks += 1
	_camera.position = CameraFollow.pushed(_camera.position, _player.global_position, map.area())
	if not _leaving and map.tile(ChapterMap.cell_of(_player.global_position)) == EXIT:
		_leaving = true
		# O mesmo som de quem sai de uma dungeon: a porta da casa fazia barulho só na entrada.
		Sfx.play(&"leave_dungeon")
		Flow.leave_home.call_deferred(get_tree())
