class_name Cover
extends RefCounted
## O que é mais alto que os personagens e esconde quem passa atrás ou embaixo: uma coluna
## solta, a parede em volta de um portão. Com alguém ali, fica quase transparente, para
## ninguém sumir da vista. Quem confere os lugares é o MapView, para todos de uma vez.

const GROUP := &"covers"
## Onde cada nó guarda o que ele cobre.
const SLOT := &"cover"
const COVERED_ALPHA := 0.4
const FADE_TIME := 0.15

var _piece: Node2D
## O que o desenho esconde, em pixels do mundo.
var _place: Rect2
var _goal := 1.0
var _fade: Tween


## Diz que piece esconde quem está em place e com o pé atrás da origem dele.
static func over(piece: Node2D, place: Rect2) -> void:
	var one := Cover.new()
	one._piece = piece
	one._place = place
	piece.set_meta(SLOT, one)
	piece.add_to_group(GROUP)


static func of(piece: Node2D) -> Cover:
	return piece.get_meta(SLOT)


## Abre caminho para quem está atrás dele. Longe de view, a parte do mundo que a tela mostra,
## só faz a conta quem ainda não voltou a aparecer inteiro.
func make_way(bodies: Array[Rect2], view: Rect2) -> void:
	if _goal == 1.0 and not _place.intersects(view):
		return
	var is_hidden := func(body: Rect2) -> bool:
		return body.end.y < _piece.global_position.y and _place.intersects(body)
	var goal := COVERED_ALPHA if bodies.any(is_hidden) else 1.0
	if goal != _goal:
		_fade_to(goal)


func _fade_to(goal: float) -> void:
	_goal = goal
	if _fade:
		_fade.kill()
	_fade = _piece.create_tween()
	_fade.tween_property(_piece, ^"modulate:a", goal, FADE_TIME)
