class_name Spotlight
extends ColorRect
## Véu escuro sobre a tela inteira que se fecha num círculo de luz em volta de
## um ponto. É o fundo das telas de derrota e de fim, com o Giorgino no meio da
## luz, e a cortina do palco entre duas telas do jogo.

const SHADER := preload("res://ui/spotlight.gdshader")
## Raio que deixa a tela inteira à vista, com o meio em qualquer ponto dela, e o
## que não deixa nada, em pixels do mundo.
const OPEN := 740.0
const SHUT := -50.0

var _radius := OPEN


func _init(shade: Color, radius := OPEN) -> void:
	color = shade
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var paint := ShaderMaterial.new()
	paint.shader = SHADER
	material = paint
	_resize(radius)


## Fecha o círculo, em volta de um ponto da tela, até o raio pedido.
func close_on(at: Vector2, radius: float, time: float) -> Tween:
	_radius = minf(_radius, _reach(at))
	return _sweep(at, radius, time, Tween.EASE_OUT)


## Abre o círculo, em volta de um ponto da tela, até sair dela.
func open_from(at: Vector2, time: float) -> Tween:
	return _sweep(at, _reach(at), time, Tween.EASE_IN)


func _sweep(at: Vector2, radius: float, time: float, easing: Tween.EaseType) -> Tween:
	(material as ShaderMaterial).set_shader_parameter(&"center", at * ArtTexture.DENSITY)
	var tween := create_tween().set_trans(Tween.TRANS_QUAD).set_ease(easing)
	tween.tween_method(_resize, _radius, radius, time)
	return tween


## Distância do ponto ao canto mais longe dele na tela.
static func _reach(at: Vector2) -> float:
	return at.max(Stage.SCREEN - at).length()


func _resize(radius: float) -> void:
	_radius = radius
	(material as ShaderMaterial).set_shader_parameter(&"radius", radius * ArtTexture.DENSITY)
