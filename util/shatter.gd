class_name Shatter
extends Node2D
## Pedaços de um desenho que se partiu: a própria textura, cortada em
## quadrados, que saltam, caem no chão e somem. Serve a qualquer parede que uma
## explosão abre.

const PIECE := 12.0
const LIFE_TICKS := 44
const GRAVITY := 0.34
## Ticks do fim em que os pedaços encolhem.
const SHRINK_TICKS := 14

var _texture: Texture2D
var _parts: Array[Rect2] = []
var _points := PackedVector2Array()
var _speeds := PackedVector2Array()
## Altura de cada pedaço acima do chão e a velocidade dela.
var _heights := PackedFloat32Array()
var _rises := PackedFloat32Array()
var _born_tick := 0


## Parte a região source de texture, desenhada em target, no espaço de owner.
## Pode ser chamada uma vez por região, e os pedaços se somam.
func add(texture: Texture2D, source: Rect2, target: Rect2, center: Vector2) -> void:
	_texture = texture
	for y: int in ceili(source.size.y / PIECE):
		for x: int in ceili(source.size.x / PIECE):
			var corner := Vector2(x, y) * PIECE
			_parts.append(Rect2(source.position + corner, Vector2(PIECE, PIECE)))
			var point := target.position + corner
			_points.append(point)
			var away := (point - center) / 26.0
			_speeds.append(away + Vector2(randf_range(-0.8, 0.8), randf_range(-0.5, 0.7)))
			_heights.append(randf_range(2.0, 10.0))
			_rises.append(randf_range(1.6, 4.4))


func _ready() -> void:
	_born_tick = Clock.tick
	z_index = 1


func _physics_process(_delta: float) -> void:
	if Clock.tick - _born_tick >= LIFE_TICKS:
		queue_free()
		return
	for i: int in _points.size():
		_rises[i] -= GRAVITY
		_heights[i] += _rises[i]
		if _heights[i] <= 0.0:
			_heights[i] = 0.0
			_rises[i] *= -0.35
			_speeds[i] *= 0.45
		_points[i] += _speeds[i]
	queue_redraw()


func _draw() -> void:
	var left := LIFE_TICKS - (Clock.tick - _born_tick)
	var side := PIECE * clampf(float(left) / SHRINK_TICKS, 0.0, 1.0)
	for i: int in _points.size():
		var shadow := Rect2(_points[i] + Vector2(0.0, side), Vector2(side, 2.0))
		draw_rect(shadow, Color(0.03, 0.02, 0.07, 0.3))
	for i: int in _points.size():
		var at := ArtTexture.pixel(_points[i] - Vector2(0.0, _heights[i]))
		var part := _parts[i]
		part.size = Vector2(side, side)
		draw_texture_rect_region(_texture, Rect2(at, part.size), part)
