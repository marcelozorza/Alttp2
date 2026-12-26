class_name Spotlight
extends ColorRect
## Véu escuro sobre a tela inteira que se fecha numa poça de luz em volta de um
## ponto, achatada como a que cai no chão. É o fundo das telas de derrota e de
## fim, com o Giorgino no meio da luz, e a cortina do palco entre duas telas do
## jogo.

const SHADER := preload("res://ui/spotlight.gdshader")
## A meia largura que deixa a tela inteira à vista, com o meio em qualquer ponto dela, e a
## que não deixa nada, em pixels do mundo.
const OPEN := 790.0
const SHUT := -54.0
## Quanto a altura da poça tem da largura dela, como no shader.
const FLAT := 0.8

var _radius := OPEN


func _init(shade: Color, radius := OPEN) -> void:
	color = shade
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var paint := ShaderMaterial.new()
	paint.shader = SHADER
	material = paint
	_resize(radius)


## Fecha a luz, em volta de um ponto da tela, até a meia largura pedida.
func close_on(at: Vector2, radius: float, time: float) -> Tween:
	_radius = minf(_radius, _reach(at))
	return _sweep(at, radius, time, Tween.EASE_OUT)


## Abre a luz, em volta de um ponto da tela, até sair dela.
func open_from(at: Vector2, time: float) -> Tween:
	return _sweep(at, _reach(at), time, Tween.EASE_IN)


func _sweep(at: Vector2, radius: float, time: float, easing: Tween.EaseType) -> Tween:
	(material as ShaderMaterial).set_shader_parameter(&"center", at * ArtTexture.DENSITY)
	var tween := create_tween().set_trans(Tween.TRANS_QUAD).set_ease(easing)
	tween.tween_method(_resize, _radius, radius, time)
	return tween


## A meia largura que vai do ponto ao canto mais longe dele na tela.
static func _reach(at: Vector2) -> float:
	return (at.max(Stage.SCREEN - at) / Vector2(1.0, FLAT)).length()


func _resize(radius: float) -> void:
	_radius = radius
	(material as ShaderMaterial).set_shader_parameter(&"radius", radius * ArtTexture.DENSITY)
