class_name HudPanel
extends Node2D
## Uma parte do HUD: a vida, as chaves, os botões, o minimapa ou o relógio.
##
## O HUD entrega a cada tick tudo o que a parte mostra, e ela só se redesenha
## quando algum valor muda. Assim quase todo tick passa sem desenho nenhum, e
## nada do que aparece depende de um valor que ficou de fora da comparação.
##
## Com o Giorgino, um inimigo ou algo que se aciona embaixo dela, a parte fica quase
## transparente, para o canto da sala não esconder nada que importe. Quando a câmera sai para
## mostrar uma grade que abre, ela some, e volta com o Giorgino.

const COVERED_ALPHA := 0.3
## Quanto a transparência muda a cada vez que o HUD confere.
const FADE_STEP := 0.14
## Alto e altura do rebaixo na madeira da barra, a partir do canto do HUD.
const SLOT_TOP := -2.0
const SLOT_HEIGHT := 26.0

## Lugares que a parte cobre na tela, medidos pelo desenho dela.
var covers: Array[Rect2] = []

var _paint: Callable
var _shown: Array = []


## paint recebe esta parte e, depois dela, os valores de show_values.
func _init(paint: Callable) -> void:
	_paint = paint


func show_values(values: Array) -> void:
	if values != _shown:
		_shown = values
		queue_redraw()


## Abre caminho para quem está num destes lugares da tela.
func make_way(bodies: Array[Rect2]) -> void:
	_fade_to(COVERED_ALPHA if _hides_any(bodies) else 1.0)


## Deixa a tela inteira para a câmera.
func step_aside() -> void:
	_fade_to(0.0)


func _fade_to(goal: float) -> void:
	if modulate.a != goal:
		modulate.a = move_toward(modulate.a, goal, FADE_STEP)


func _hides_any(bodies: Array[Rect2]) -> bool:
	for cover: Rect2 in covers:
		for body: Rect2 in bodies:
			if cover.intersects(body):
				return true
	return false


func _draw() -> void:
	if not _shown.is_empty():
		_paint.callv([self] + _shown)


## Rebaixo da barra de left a right, atrás do que a parte mostra. As bordas vão
## para fora até o par de pixels, que cai na grade da arte.
func draw_slot(left: float, right: float) -> void:
	var frame := Frames.box(&"slot")
	# O pontilhado do fundo se repete, no lugar de esticar.
	frame.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
	var from := floorf(left / 2.0) * 2.0
	var width := ceilf(right / 2.0) * 2.0 - from
	draw_style_box(frame, Rect2(from, SLOT_TOP, width, SLOT_HEIGHT))
