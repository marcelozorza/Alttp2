class_name Spotlight
extends ColorRect
## Véu escuro sobre a tela inteira que se fecha num círculo de luz em volta de
## um ponto. É o fundo das telas de derrota e de fim, com o Giorgino no meio da
## luz.

const SHADER := preload("res://ui/spotlight.gdshader")
## Raio que deixa a tela inteira à vista, e o que não deixa nada, em pixels do
## mundo.
const OPEN := 470.0
const SHUT := -50.0

var _radius := OPEN


func _init(shade: Color) -> void:
	color = shade
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var paint := ShaderMaterial.new()
	paint.shader = SHADER
	material = paint
	_resize(OPEN)


## Leva o círculo, em volta de um ponto da tela, ao raio pedido.
func close_on(at: Vector2, radius: float, time: float) -> Tween:
	(material as ShaderMaterial).set_shader_parameter(&"center", at * ArtTexture.DENSITY)
	var tween := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_method(_resize, _radius, radius, time)
	return tween


func _resize(radius: float) -> void:
	_radius = radius
	(material as ShaderMaterial).set_shader_parameter(&"radius", radius * ArtTexture.DENSITY)
