class_name FloorBelow
extends Control
## O andar de baixo, visto pelo buraco que leva a ele: o chão e as paredes de verdade do lugar em
## que se vai cair, com os baús que há nele, menores pela distância e na penumbra.
##
## Ele acompanha uma parte do passo da câmera, e por isso passa mais devagar que o chão de cima,
## que é o que diz que está lá embaixo (Marcelo, 2026-12-27). Com o Giorgino na beira, o que se vê
## no meio do buraco é a casa em que ele pousa.

## O tamanho do andar de baixo perto do de cima.
const FAR := 0.5
## Quanto do passo da câmera ele acompanha.
const FOLLOW := 0.35
## Quanto se vê além do buraco, no andar de baixo, quando ele aparece na beira da tela, em casas.
const REACH := Vector2i(8, 5)
const SHADE := Color(0.80, 0.86, 1.0)

## Os baús da dungeon, para desenhar os que estão à vista.
var chests: Array[Chest] = []:
	set(value):
		chests = value
		for chest: Chest in value:
			chest.opened.connect(func(_chest: Chest) -> void: _shelf.queue_redraw())
		_shelf.queue_redraw()

var _floor := Node2D.new()
var _shelf := Node2D.new()
## As casas do andar de baixo que o buraco pode mostrar.
var _window := Rect2i()
## O centro da câmera com o Giorgino no meio do buraco, e o lugar do andar de baixo nessa hora.
var _rest := Vector2.ZERO
var _corner := Vector2.ZERO


## O buraco em place, em casas, que leva ao que está a step dele. area é a sala dele, em pixels.
func _init(place: Rect2i, step: Vector2i, area: Rect2) -> void:
	var hole := ChapterMap.pixels_of(place)
	position = hole.position
	size = hole.size
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	modulate = SHADE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_rest = CameraFollow.centered(hole.get_center(), area)
	var landing := Rect2i(place.position + step, place.size)
	_window = landing.grow_individual(REACH.x, REACH.y, REACH.x, REACH.y)
	_corner = hole.size / 2.0 - ChapterMap.pixels_of(landing).get_center() * FAR
	_floor.scale = Vector2.ONE * FAR
	add_child(_floor)
	_shelf.draw.connect(_draw_chests)
	add_child(_shelf)
	_shelf.scale = _floor.scale


func window() -> Rect2i:
	return _window


## Põe uma peça do andar de baixo, no lugar dela no mapa, por cima das que já estão.
func lay(piece: Node2D) -> void:
	_floor.add_child(piece)


## Acompanha a câmera, com o centro em view.
func follow(view: Vector2) -> void:
	_floor.position = ArtTexture.pixel(_corner + (view - _rest) * FOLLOW)
	_shelf.position = _floor.position


func _draw_chests() -> void:
	for chest: Chest in chests:
		if _window.has_point(ChapterMap.cell_of(chest.position)):
			var clip := &"empty" if chest.is_open else &"closed"
			_shelf.draw_set_transform(chest.position)
			GroundShadow.box(_shelf, Chest.SIZE.x)
			Chest.SHEET.draw(_shelf, Chest.SHEET.frame(clip, 0), Vector2.ZERO)
