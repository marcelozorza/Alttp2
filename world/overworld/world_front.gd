class_name WorldFront
extends Node2D
## Objetos do mundo de chegada que ficam na frente de um personagem: os que
## cobrem a caixa dele e têm o pé mais abaixo que o dele. Fica por cima dos
## personagens e redesenha só esses, que são poucos, a cada passo em que a
## lista muda. O resto do mundo é desenhado uma vez pelo WorldArt, abaixo.

## Lado dos quadrados da grade que separa os objetos por região, em pixels.
const CHUNK := 128
## Caixa de um personagem a partir do pé (a posição dele).
const ACTOR_BOX := Rect2(-24.0, -56.0, 48.0, 64.0)

## Nó cujos filhos são os personagens (o jogador e os inimigos).
var actors: Node2D

var _rects: Array[Rect2] = []
var _chunks := {}
var _shown := PackedInt32Array()


func _ready() -> void:
	WorldArt.load_textures()
	for index: int in WorldLayout.OBJECTS.size():
		var rect := WorldArt.object_rect(WorldLayout.OBJECTS[index])
		_rects.append(rect)
		for key: Vector2i in _keys(rect):
			if not _chunks.has(key):
				_chunks[key] = []
			(_chunks[key] as Array).append(index)


func _physics_process(_delta: float) -> void:
	if not actors:
		return
	var shown := {}
	for actor: Node in actors.get_children():
		if actor is CharacterBody2D and (actor as Node2D).visible:
			var foot := (actor as Node2D).global_position
			_cover(Rect2(ACTOR_BOX.position + foot, ACTOR_BOX.size), foot.y, shown)
	# Quem cobre um objeto redesenhado, com o pé mais abaixo, volta também, para
	# não ficar por baixo dele.
	for index: int in shown.keys():
		_cover(_rects[index], _rects[index].end.y, shown)
	var list := PackedInt32Array(shown.keys())
	list.sort()
	if list != _shown:
		_shown = list
		queue_redraw()


## Marca os objetos que cobrem a caixa e têm o pé abaixo de foot_y.
func _cover(box: Rect2, foot_y: float, shown: Dictionary) -> void:
	for key: Vector2i in _keys(box):
		for index: int in _chunks.get(key, []):
			if _rects[index].end.y > foot_y and _rects[index].intersects(box):
				shown[index] = true


func _keys(rect: Rect2) -> Array[Vector2i]:
	var keys: Array[Vector2i] = []
	var low := Vector2i((rect.position / CHUNK).floor())
	var high := Vector2i((rect.end / CHUNK).floor())
	for y: int in range(low.y, high.y + 1):
		for x: int in range(low.x, high.x + 1):
			keys.append(Vector2i(x, y))
	return keys


func _draw() -> void:
	for index: int in _shown:
		var entry: Array = WorldLayout.OBJECTS[index]
		draw_texture(WorldArt.textures[entry[0]], _rects[index].position)
