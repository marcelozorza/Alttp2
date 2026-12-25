class_name CastShadows
extends Node2D
## A sombra que as tochas, as chamas e as explosões esticam no chão, para longe
## delas: a silhueta de quem está de pé (world/footing.gd), deitada a partir do pé.
## É só desenho, e a mancha embaixo do pé (GroundShadow) segue a mesma. A céu aberto,
## quem faz a sombra é o sol, sempre para o mesmo lado (WorldLayout.SUN).
##
## As mesmas luzes acendem a borda de quem está perto delas, e a sombra das paredes e
## das árvores passa pelo corpo dele (world/lighting/body.gdshader).
##
## Um nó só, entre o piso e os móveis, desenha todos os que estão perto da tela. O
## shader (world/lighting/cast_shadows.gdshader) deita cada um conforme as luzes em
## volta. Sem nenhuma, nada se desenha.

const LOOK := preload("res://world/lighting/cast_shadows.gdshader")
const WALL_LOOK := preload("res://world/lighting/wall_shadows.gdshader")
## Quantas luzes o shader soma. A tela mais acesa das dungeons tem 31.
const MOST := 40
## Até onde, além da tela, a sombra de alguém ainda chega nela.
const REACH := 64.0
## Quanto do brilho do piso polido se tira da sombra das tochas: ali o reflexo já
## ocupa o lugar dela.
const GLARE := 1.4
## A partir desta largura, um móvel é largo demais para a sombra dele girar com a luz,
## e esta cor diz isso ao shader. A dos outros é branca.
const WIDE := 64.0
const BROAD := Color.BLACK
## A altura de cada chão, de três, e a da parede, no mapa que os shaders leem.
const LEVEL := 0.25
const WALL := 1.0
## As casas que o sol cruza antes de chegar a uma.
const SUNWARD: Array[Vector2i] = [Vector2i.LEFT, Vector2i.UP, -Vector2i.ONE]

var _look := ShaderMaterial.new()
var _near: Array[Footing] = []


## As sombras dos móveis de uma sala. O desenho é um só, e quem as move é a luz.
class Still:
	extends Node2D

	var decor: RoomDecor

	func _draw() -> void:
		for piece: Array in decor.furniture:
			var drawing := piece[0] as Texture2D
			var foot := RoomDecor.foot_of(piece)
			var mark := BROAD if drawing.get_width() > WIDE else Color.WHITE
			draw_set_transform(foot)
			draw_texture(drawing, (piece[1] as Vector2) - foot, mark)


## A sombra que o sol faz das paredes e dos degraus de uma sala. Só as casas que têm
## uma mais alta do lado dele se desenham.
class Walls:
	extends Node2D

	var cells: Array[Vector2i] = []

	func _draw() -> void:
		for cell: Vector2i in cells:
			draw_rect(ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE)), Color.WHITE)


func _init() -> void:
	_look.shader = LOOK
	_tell(&"sunless", Lighting.SUNLESS)
	material = _look
	process_physics_priority = Stage.AFTER_CAMERA + 1


## Diz ao shader onde a sombra cai: em cada casa, a altura do chão e quanto dela
## aparece.
func on_floor(view: MapView) -> void:
	var map := view.map
	var ground := Image.create_empty(map.width, map.height, false, Image.FORMAT_RG8)
	for decor: RoomDecor in view.decors:
		var force := 1.0 - decor.look.shine * GLARE
		for cell: Vector2i in ChapterMap.cells_in(decor.area):
			if map.is_wall(cell):
				ground.set_pixelv(cell, Color(WALL, 0.0, 0.0))
			elif map.is_firm(cell):
				var level := (map.height_level(cell) + 1) * LEVEL
				ground.set_pixelv(
					cell, Color(level, 1.0 if decor.ground.has_rug(cell) else force, 0.0)
				)
		if decor.furniture:
			_add_still(view, decor)
	_lie(map.area(), ImageTexture.create_from_image(ground), null)
	for decor: RoomDecor in view.decors:
		if decor.look.clouds > 0.0:
			_add_walls(view, decor, ground)


## O mesmo no mundo de chegada, um chão só. shade é onde o sol já não bate, e ali
## ninguém faz outra sombra.
func on_land(shade: Texture2D, land: Rect2) -> void:
	_lie(land, null, shade)


func _exit_tree() -> void:
	Lighting.BODY.set_shader_parameter(&"count", 0)
	Lighting.BODY.set_shader_parameter(&"sun", Vector2.ZERO)


## O mapa em que as sombras caem.
func _lie(area: Rect2, ground: Texture2D, shade: Texture2D) -> void:
	_tell(&"ground", ground)
	_tell(&"shade", shade)
	_tell(&"area", area.size)
	_spread(self, area)


## As sombras e os corpos leem as mesmas luzes, o mesmo sol e o mesmo mapa.
func _tell(what: StringName, value: Variant) -> void:
	_look.set_shader_parameter(what, value)
	Lighting.BODY.set_shader_parameter(what, value)


func _add_still(view: MapView, decor: RoomDecor) -> void:
	var still := Still.new()
	still.decor = decor
	still.material = _look
	add_child(still)
	_spread(still, ChapterMap.pixels_of(decor.area))
	view.postpone(decor.area, still)


func _add_walls(view: MapView, decor: RoomDecor, ground: Image) -> void:
	var walls := Walls.new()
	for cell: Vector2i in ChapterMap.cells_in(decor.area):
		var here := ground.get_pixelv(cell).r
		if here == 0.0 or here == WALL:
			continue
		for side: Vector2i in SUNWARD:
			if view.map.is_inside(cell) and _height(ground, cell + side) > here:
				walls.cells.append(cell)
				break
	if not walls.cells:
		return
	var look := _look.duplicate() as ShaderMaterial
	look.shader = WALL_LOOK
	look.set_shader_parameter(&"sun", WorldLayout.SUN)
	walls.material = look
	add_child(walls)
	view.postpone(decor.area, walls)


static func _height(ground: Image, cell: Vector2i) -> float:
	var inside := Rect2i(Vector2i.ZERO, ground.get_size()).has_point(cell)
	return ground.get_pixelv(cell).r if inside else 0.0


## O shader leva o desenho para fora do lugar dele, e o motor esconderia o que, sem
## isso, estaria fora da tela.
func _spread(canvas: Node2D, place: Rect2) -> void:
	RenderingServer.canvas_item_set_custom_rect(canvas.get_canvas_item(), true, place)


func _physics_process(_delta: float) -> void:
	var light := Lighting.current
	var lamps := light.lamps.slice(0, MOST)
	var tints := light.tints.slice(0, MOST)
	var sunny := light.clouds > 0.0
	_tell(&"count", lamps.size())
	visible = sunny or not lamps.is_empty()
	if not visible:
		return
	if Clock.tick % Footing.LOOK_TICKS == 0:
		_near = Footing.near(self, REACH)
	for one: Footing in _near:
		if one.is_shown():
			one.body.set_instance_shader_parameter(&"foot", one.place())
	lamps.resize(MOST)
	tints.resize(MOST)
	_tell(&"lamps", lamps)
	_tell(&"tints", tints)
	_tell(&"ambient", light.ambient.v)
	_tell(&"sun", WorldLayout.SUN if sunny else Vector2.ZERO)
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
