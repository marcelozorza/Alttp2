class_name Rays
extends ColorRect
## Raios de luz que giram devagar em volta de um ponto, na tela inteira. Ficam
## atrás do Giorgino grande, na tela de fim e na de vitória.

const SHADER := preload("res://ui/rays.gdshader")
## Quanto o leque gira por tick, em voltas de um raio.
const TURN := 0.0009

var _paint := ShaderMaterial.new()


## tint soma à tela, com a força no alfa. near e far são onde a luz começa e
## acaba, em pixels do mundo.
func _init(at: Vector2, near: float, far: float, tint: Color) -> void:
	color = tint
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_paint.shader = SHADER
	_paint.set_shader_parameter(&"center", at * ArtTexture.DENSITY)
	_paint.set_shader_parameter(&"near", near * ArtTexture.DENSITY)
	_paint.set_shader_parameter(&"far", far * ArtTexture.DENSITY)
	material = _paint


func _physics_process(_delta: float) -> void:
	_paint.set_shader_parameter(&"turn", Engine.get_physics_frames() * TURN)
