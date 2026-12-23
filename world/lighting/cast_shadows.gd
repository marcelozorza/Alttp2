class_name CastShadows
extends Node2D
## A sombra que as tochas, as chamas e as explosões esticam no chão, para longe
## delas: a silhueta de quem está de pé (world/footing.gd), deitada a partir do pé.
## É só desenho, e a mancha embaixo do pé (GroundShadow) segue a mesma.
##
## Um nó só, entre o piso e os móveis, desenha todos os que estão perto da tela. O
## shader (world/lighting/cast_shadows.gdshader) deita cada um conforme as luzes em
## volta. Sem nenhuma, como nas salas de sol, nada se desenha.

const LOOK := preload("res://world/lighting/cast_shadows.gdshader")
## Quantas luzes o shader soma. A tela mais acesa das dungeons tem 31.
const MOST := 40
## Até onde, além da tela, a sombra de alguém ainda chega nela.
const REACH := 64.0
## Quanto do brilho do piso polido se tira da sombra: ali o reflexo já ocupa o
## lugar dela.
const GLARE := 1.4

var _look := ShaderMaterial.new()
var _near: Array[Footing] = []


## As sombras dos móveis de uma sala. O desenho é um só, e quem as move é a luz.
class Still:
	extends Node2D

	var decor: RoomDecor

	func _draw() -> void:
		for piece: Array in decor.furniture:
			var foot := RoomDecor.foot_of(piece)
			draw_set_transform(foot)
			draw_texture(piece[0], (piece[1] as Vector2) - foot)


func _init() -> void:
	_look.shader = LOOK
	material = _look
	process_physics_priority = Stage.AFTER_CAMERA + 1


## Diz ao shader onde a sombra cai: em cada casa, a altura do chão, que nas
## paredes e nos buracos é zero, e quanto dela aparece.
func on_floor(view: MapView) -> void:
	var map := view.map
	var ground := Image.create_empty(map.width, map.height, false, Image.FORMAT_RG8)
	for decor: RoomDecor in view.decors:
		var force := 1.0 - decor.look.shine * GLARE
		for cell: Vector2i in ChapterMap.cells_in(decor.area):
			if map.is_firm(cell):
				var level := (map.height_level(cell) + 1) / 3.0
				ground.set_pixelv(cell, Color(level, 1.0 if decor.has_rug(cell) else force, 0.0))
		if decor.furniture:
			_add_still(view, decor)
	_look.set_shader_parameter(&"ground", ImageTexture.create_from_image(ground))
	_look.set_shader_parameter(&"area", map.area().size)
	_spread(self, map.area())


func _add_still(view: MapView, decor: RoomDecor) -> void:
	var still := Still.new()
	still.decor = decor
	still.material = _look
	add_child(still)
	_spread(still, ChapterMap.pixels_of(decor.area))
	view.postpone(decor, still)


## O shader leva o desenho para fora do lugar dele, e o motor esconderia o que, sem
## isso, estaria fora da tela.
func _spread(canvas: Node2D, place: Rect2) -> void:
	RenderingServer.canvas_item_set_custom_rect(canvas.get_canvas_item(), true, place)


func _physics_process(_delta: float) -> void:
	var light := Lighting.current
	var lamps := light.lamps.slice(0, MOST)
	visible = not lamps.is_empty()
	if not visible:
		return
	if Clock.tick % Footing.LOOK_TICKS == 0:
		_near = Footing.near(self, REACH)
	_look.set_shader_parameter(&"count", lamps.size())
	lamps.resize(MOST)
	_look.set_shader_parameter(&"lamps", lamps)
	_look.set_shader_parameter(&"ambient", light.ambient.v)
	queue_redraw()


func _draw() -> void:
	for one: Footing in _near:
		if one.is_shown():
			_lay(one)


## O pé fica no zero de quem desenha, e o shader mede a altura a partir dele. No
## salto e no voo, o quadro começa mais alto, e a sombra se solta do pé.
func _lay(one: Footing) -> void:
	var place := one.place()
	draw_set_transform(ArtTexture.pixel(place))
	one.trace(self, one.body.global_position - place)
