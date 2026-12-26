class_name Vista
extends Control
## O morro em que o Giorgino aparece grande, montado de trás para a frente: as
## nuvens andam, a árvore balança com o vento, e quem está atrás do morro fica
## atrás da relva. É a base da tela de título (TitleArt, de noite) e da de
## vitória (VictoryArt, na manhã seguinte).
##
## Os desenhos saem de tools/pixel/title.py. São grandes, então cada tela carrega
## os dela ao abrir, e eles saem da memória com ela.

## A primeira linha das nuvens, do que se vê ao longe e do morro.
const CLOUDS_TOP := 94.0
const FAR_TOP := 160.0
const HILL_TOP := 284.0
## Ticks que as nuvens de longe e as de perto levam para andar um pixel de arte.
const FAR_PACE := 14
const NEAR_PACE := 8

var _ticks := 0
var _clouds := ShaderMaterial.new()
var _wind := ShaderMaterial.new()
## O que é desenhado de novo a cada tick.
var _canvases: Array[Node2D] = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_clouds.shader = preload("res://ui/clouds.gdshader")
	_wind.shader = preload("res://world/overworld/sway.gdshader")


func _physics_process(_delta: float) -> void:
	_ticks += 1
	_clouds.set_shader_parameter(&"drift", Vector2(_ticks / FAR_PACE, _ticks / NEAR_PACE))
	_wind.set_shader_parameter(&"ticks", float(_ticks))
	for canvas: Node2D in _canvases:
		canvas.queue_redraw()


## Um desenho parado, a partir da linha top da tela.
func _add_still(texture: Texture2D, top := 0.0) -> Sprite2D:
	var still := Sprite2D.new()
	still.texture = texture
	still.centered = false
	still.position.y = top
	add_child(still)
	return still


## Uma camada que se desenha sozinha a cada tick.
func _add_canvas(paint: Callable) -> void:
	var canvas := Node2D.new()
	canvas.draw.connect(paint.bind(canvas))
	_canvases.append(canvas)
	add_child(canvas)


## As nuvens, nas cores de tones, acesas perto da coluna glow.
func _add_clouds(tones: Texture2D, glow: float) -> void:
	_clouds.set_shader_parameter(&"tones", tones)
	_clouds.set_shader_parameter(&"glow", glow * ArtTexture.DENSITY)
	_add_still(load("res://art/title_clouds.res") as Texture2D, CLOUDS_TOP).material = _clouds


## As árvores, cada uma com o pé no lugar dela, das de trás às da frente.
func _add_grove(sheet: SpriteSheet, places: Dictionary[StringName, Vector2]) -> void:
	for tree: StringName in places:
		var sprite := Sprite2D.new()
		sheet.apply(sprite, sheet.frame(tree, 0))
		sprite.position = places[tree]
		sprite.material = _wind
		add_child(sprite)
