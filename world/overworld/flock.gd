class_name Flock
extends Node2D
## Um bando de passarinhos do mundo de chegada, em volta de um ponto do chão. O
## susto de um passa para os vizinhos, e o bando que está fora da tela dorme.

## Até onde eles se espalham em volta do meio, em pixels do mundo.
const SPREAD := Vector2(34.0, 16.0)
## Em quantos ticks o susto de um chega aos outros, no mínimo e no máximo.
const ALARM_TICKS := Vector2i(3, 14)
## Folga em volta da tela para o bando já estar acordado quando ela chega.
const MARGIN := 60.0

var _birds: Array[Bird] = []
var _dice := RandomNumberGenerator.new()
var _is_flying := false


## Põe um bando no chão de layer, que ordena os pássaros com o resto pela base.
static func settle(layer: Node2D, kind: String, spot: Vector2, count: int) -> void:
	var flock := Flock.new()
	flock.position = spot
	flock._dice.seed = hash([kind, spot])
	layer.add_child(flock)
	for i: int in count:
		var turn := TAU * (i + flock._dice.randf_range(-0.3, 0.3)) / count
		var away := Vector2.from_angle(turn) * SPREAD * flock._dice.randf_range(0.5, 1.0)
		var bird := Bird.of(kind, spot + away, flock._dice.randi())
		flock._birds.append(bird)
		layer.add_child(bird)


func _physics_process(_delta: float) -> void:
	var player := Player.find(get_tree())
	if not player or not (_is_flying or _is_near_screen()):
		return
	var danger := player.global_position
	_is_flying = false
	for bird: Bird in _birds:
		if bird.is_startled(danger):
			_alarm(bird, danger)
		bird.step(danger)
		_is_flying = _is_flying or bird.is_flying()


func _is_near_screen() -> bool:
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	return view.grow(MARGIN).has_point(position)


## O primeiro voa na hora, e os outros um pouco depois.
func _alarm(first: Bird, danger: Vector2) -> void:
	for bird: Bird in _birds:
		if bird.is_on_ground():
			var wait := 0 if bird == first else _dice.randi_range(ALARM_TICKS.x, ALARM_TICKS.y)
			bird.take_off(danger, wait)
