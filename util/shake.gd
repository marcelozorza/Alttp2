class_name Shake
extends Node
## Tremor curto da tela, para explosões e pancadas de chefe. Mexe só no desvio
## da câmera, em pixels inteiros da arte, e some sozinho. Um tremor novo só
## vale se for mais forte que o que resta do anterior.

## Quanto o tremor perde por tick.
const FADE := 0.22

## O tick em que o último começou.
static var _last := -1000

var _strength := 0.0


## Treme a tela de quem chama. strength é o desvio inicial, em pixels.
static func start(near: Node, strength: float) -> void:
	var camera := near.get_viewport().get_camera_2d()
	if not camera:
		return
	var shake := camera.get_node_or_null(^"Shake") as Shake
	if not shake:
		shake = Shake.new()
		shake.name = "Shake"
		camera.add_child(shake)
	shake._strength = maxf(shake._strength, strength)
	_last = Clock.tick


## Verdadeiro até o tick seguinte ao começo de um tremor, para quem se assusta com ele
## (world/wildlife/).
static func just_began() -> bool:
	return Clock.tick - _last <= 1


func _physics_process(_delta: float) -> void:
	var camera := get_parent() as Camera2D
	_strength = maxf(0.0, _strength - FADE)
	if _strength <= 0.0:
		camera.offset = Vector2.ZERO
		return
	var turn := Clock.tick * 2.4
	camera.offset = ArtTexture.pixel(Vector2(cos(turn), sin(turn * 1.3)) * _strength)
