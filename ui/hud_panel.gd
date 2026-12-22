class_name HudPanel
extends Node2D
## Uma parte do HUD: a vida, as chaves, os botões, o minimapa ou o relógio.
##
## O HUD entrega a cada tick tudo o que a parte mostra, e ela só se redesenha
## quando algum valor muda. Assim quase todo tick passa sem desenho nenhum, e
## nada do que aparece depende de um valor que ficou de fora da comparação.
##
## Com o Giorgino embaixo dela, a parte fica quase transparente, para não
## esconder o canto da sala.

const COVERED_ALPHA := 0.3
## Quanto a transparência muda por tick.
const FADE_STEP := 0.07

## Lugar que a parte cobre na tela, medido pelo desenho dela.
var area := Rect2()

var _paint: Callable
var _shown: Array = []


## paint recebe esta parte e, depois dela, os valores de show_values.
func _init(paint: Callable) -> void:
	_paint = paint


func show_values(values: Array) -> void:
	if values != _shown:
		_shown = values
		queue_redraw()


## Abre caminho para quem está neste lugar da tela.
func make_way(body: Rect2) -> void:
	var goal := COVERED_ALPHA if area.intersects(body) else 1.0
	if modulate.a != goal:
		modulate.a = move_toward(modulate.a, goal, FADE_STEP)


func _draw() -> void:
	if not _shown.is_empty():
		_paint.callv([self] + _shown)
