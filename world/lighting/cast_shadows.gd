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
## Quantas luzes o shader soma, o mesmo número de lamps.gdshaderinc. A tela mais acesa, a da
## sala do Rei, tem 50, quase todas do brilho da lava nos buracos, e o que sobra é das
## chamas soltas. As que passam da conta não fazem sombra nem borda.
const MOST := 64
## Até onde, além da tela, a sombra de alguém ainda chega nela.
const REACH := 64.0
## Quanto do brilho do piso polido se tira da sombra das tochas: ali o reflexo já
## ocupa o lugar dela.
const GLARE := 1.4
## A partir desta largura, um móvel é largo demais para a sombra dele girar com a luz,
## e esta cor diz isso ao shader. A dos outros é branca.
const WIDE := 64.0
const BROAD := Color.BLACK
## A cor da peça de uma fila, que diz ao shader para que lado a fila segue.
const LINED := {Vector2.RIGHT: Color.MAGENTA, Vector2.DOWN: Color.YELLOW}
## O alfa da cor diz ao shader o que é a peça: a base de um objeto pousado no chão ou o corpo de
## alguém grande como um chefe. O dos outros é 1.
const RESTING := 0.5
const HEAVY := 0.8
## O corpo grande tem mais que isto no maior lado, em pixels do mundo.
const BULK := 60.0
## A altura de cada chão, de três, e a da parede, no mapa que os shaders leem.
const LEVEL := 0.25
const WALL := 1.0
## O tema em que a sombra cai na neve, e é azul.
const SNOW := "ice"
## As casas que o sol cruza antes de chegar a uma.
const SUNWARD: Array[Vector2i] = [Vector2i.LEFT, Vector2i.UP, -Vector2i.ONE]

## As sombras da cena em curso, ou null nas telas sem elas.
static var current: CastShadows

var _look := ShaderMaterial.new()
var _near: Array[Footing] = []
## Verdadeiro a céu aberto, onde quem faz a sombra é o sol.
var _sunny := false
## O mapa que os shaders leem, uma casa por ponto. Ele muda quando uma parede cai.
var _ground: Image
var _sheet: ImageTexture
## A primeira casa de duas colunas lado a lado, que faz a sombra das duas, e a segunda, que não
## faz nenhuma. O par que é uma peça só faz a dele sozinho.
var _twins: Dictionary[Vector2i, bool] = {}
## As casas de buraco que dão para o céu aberto.
var _sky: Dictionary[Vector2i, bool] = {}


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


## Verdadeiro se o ponto at de canvas cai na neve. canvas pode ser de uma tela por cima do
## mundo, como o Giorgino que festeja no fim do capítulo.
static func is_on_snow(canvas: CanvasItem, at: Vector2) -> bool:
	if not current or not current._ground:
		return false
	return current._read(current._cell_under(canvas, at)).b > 0.5


## Verdadeiro se o ponto at de canvas está em cima do céu aberto, onde nada faz sombra.
static func is_over_sky(canvas: CanvasItem, at: Vector2) -> bool:
	return current != null and current._sky.has(current._cell_under(canvas, at))


func _init() -> void:
	_look.shader = LOOK
	_tell(&"sunless", Lighting.SUNLESS)
	material = _look
	process_physics_priority = Stage.AFTER_CAMERA + 1


func _enter_tree() -> void:
	current = self


## Diz ao shader onde a sombra cai: em cada casa, a altura do chão, quanto dela
## aparece e se o chão é de neve.
func on_floor(view: MapView) -> void:
	var map := view.map
	_ground = Image.create_empty(map.width, map.height, false, Image.FORMAT_RGB8)
	_measure(Rect2i(0, 0, map.width, map.height), view)
	_sheet = ImageTexture.create_from_image(_ground)
	_lie(map.area(), _sheet, null)
	for decor: RoomDecor in view.decors:
		for cell: Vector2i in decor.pillars:
			if cell + Vector2i.RIGHT in decor.pillars and not decor.look.pillar_pairs:
				_twins[cell] = true
				_twins[cell + Vector2i.RIGHT] = false
		if decor.furniture:
			_add_still(view, decor)
	for decor: RoomDecor in view.decors:
		if decor.look.clouds > 0.0:
			_add_walls(view, decor)
	view.sealed.connect(_on_wall_sealed.bind(view))
	view.reshaped.connect(_on_floor_reshaped.bind(view))


## A altura de cada casa de um lugar, quanto da sombra aparece nela e se a sala é de neve.
func _measure(place: Rect2i, view: MapView) -> void:
	var map := view.map
	for decor: RoomDecor in view.decors:
		var force := 1.0 - decor.look.shine * GLARE
		var snow := float(decor.look.name == SNOW)
		for cell: Vector2i in ChapterMap.cells_in(place.intersection(decor.area)):
			var here := Color(0.0, 0.0, snow)
			_sky.erase(cell)
			if view.is_wall(cell):
				here.r = WALL
			elif map.is_firm(cell):
				here.r = _level_of(map, cell)
				here.g = 1.0 if decor.ground.has_rug(cell) else force
			elif map.tile(cell) == MapLegend.BLACK_HOLE:
				_sky[cell] = true
			elif decor.look.open_sky and map.tile(cell) == MapLegend.HOLE:
				_sky[cell] = true
			_ground.set_pixelv(cell, here)


static func _level_of(map: ChapterMap, cell: Vector2i) -> float:
	return (map.height_level(cell) + 1) * LEVEL


func _on_wall_sealed(place: Rect2i, view: MapView) -> void:
	_measure(place, view)
	_sheet.update(_ground)


func _on_floor_reshaped(cells: Array[Vector2i], view: MapView) -> void:
	for cell: Vector2i in cells:
		_measure(Rect2i(cell, Vector2i.ONE), view)
	_sheet.update(_ground)


## O mesmo no mundo de chegada, um chão só. shade é onde o sol já não bate, e ali
## ninguém faz outra sombra.
func on_land(shade: Texture2D, land: Rect2) -> void:
	_lie(land, null, shade)


func _exit_tree() -> void:
	if current == self:
		current = null
	Lighting.tell(&"count", 0)
	Lighting.tell(&"sun", Vector2.ZERO)


## O mapa em que as sombras caem.
func _lie(area: Rect2, ground: Texture2D, shade: Texture2D) -> void:
	_tell(&"ground", ground)
	_tell(&"shade", shade)
	_tell(&"area", area.size)
	_spread(self, area)


## As sombras e os corpos leem as mesmas luzes, o mesmo sol e o mesmo mapa.
func _tell(what: StringName, value: Variant) -> void:
	_look.set_shader_parameter(what, value)
	Lighting.tell(what, value)


func _add_still(view: MapView, decor: RoomDecor) -> void:
	var still := Still.new()
	still.decor = decor
	still.material = _look
	add_child(still)
	_spread(still, ChapterMap.pixels_of(decor.area))
	view.postpone(decor.area, still)


func _add_walls(view: MapView, decor: RoomDecor) -> void:
	var walls := Walls.new()
	for cell: Vector2i in ChapterMap.cells_in(decor.area):
		if view.map.is_firm(cell) and _is_shaded(view, cell):
			walls.cells.append(cell)
	if not walls.cells:
		return
	var look := _look.duplicate() as ShaderMaterial
	look.shader = WALL_LOOK
	look.set_shader_parameter(&"sun", WorldLayout.SUN)
	walls.material = look
	add_child(walls)
	view.postpone(decor.area, walls)


## Verdadeiro onde uma casa mais alta do lado do sol faz sombra, ou faz enquanto a
## parede rachada que há nela está de pé.
func _is_shaded(view: MapView, cell: Vector2i) -> bool:
	var here := _level_of(view.map, cell)
	return SUNWARD.any(
		func(side: Vector2i) -> bool:
			var next := cell + side
			var stands := view.map.block_at(next) in ChapterMap.BREAKABLE
			return stands or _read(next).r > here
	)


## A casa do mundo embaixo do ponto at de canvas.
func _cell_under(canvas: CanvasItem, at: Vector2) -> Vector2i:
	var seen := canvas.get_global_transform_with_canvas() * at
	return ChapterMap.cell_of(get_canvas_transform().affine_inverse() * seen)


## O que o mapa diz de uma casa. Fora dele, nada.
func _read(cell: Vector2i) -> Color:
	var inside := Rect2i(Vector2i.ZERO, _ground.get_size()).has_point(cell)
	return _ground.get_pixelv(cell) if inside else Color.BLACK


## O shader leva o desenho para fora do lugar dele, e o motor esconderia o que, sem
## isso, estaria fora da tela.
func _spread(canvas: Node2D, place: Rect2) -> void:
	RenderingServer.canvas_item_set_custom_rect(canvas.get_canvas_item(), true, place)


func _physics_process(_delta: float) -> void:
	var light := Lighting.current
	var lamps := light.lamps.slice(0, MOST)
	var tints := light.tints.slice(0, MOST)
	_sunny = light.clouds > 0.0
	_tell(&"count", lamps.size())
	visible = _sunny or not lamps.is_empty()
	if not visible:
		return
	if Clock.tick % Footing.LOOK_TICKS == 0:
		_near = Footing.near(self, REACH).filter(func(one: Footing) -> bool: return one.casts)
	for one: Footing in _near:
		if one.is_shown():
			one.body.set_instance_shader_parameter(&"foot", one.place())
	lamps.resize(MOST)
	tints.resize(MOST)
	_tell(&"lamps", lamps)
	_tell(&"tints", tints)
	_tell(&"ambient", light.ambient.v)
	_tell(&"sun", WorldLayout.SUN if _sunny else Vector2.ZERO)
	queue_redraw()


func _draw() -> void:
	for one: Footing in _near:
		if one.is_shown() and one.sunk == 0.0:
			_lay(one)


## O pé fica no zero de quem desenha, e o shader mede a altura a partir dele. No
## salto e no voo, o quadro começa mais alto, e a sombra se solta do pé.
func _lay(one: Footing) -> void:
	var place := one.place()
	if one.base > 0.0 and not _sunny:
		_lay_base(place, one.base, LINED.get(one.row, Color.WHITE))
		return
	draw_set_transform(ArtTexture.pixel(place))
	var mark: Color = LINED.get(one.row, Color.WHITE)
	if one.heft == 0.0 and one.body is Sprite2D:
		var size := (one.body as Sprite2D).region_rect.size
		one.heft = maxf(size.x, size.y)
	if one.heft > BULK:
		mark.a = HEAVY
	one.trace(self, one.body.global_position - place, mark)


## A de um objeto pousado no chão é a da base dele, uma caixa baixa, e o shader a estica. Duas
## colunas lado a lado têm uma base só.
func _lay_base(place: Vector2, width: float, mark: Color) -> void:
	var cell := ChapterMap.cell_of(place + Vector2.UP)
	if _twins.has(cell):
		if not _twins[cell]:
			return
		place.x += TileAtlas.TILE / 2.0
		width += TileAtlas.TILE
	draw_set_transform(ArtTexture.pixel(place))
	draw_rect(Rect2(-width / 2.0, -1.0, width, 1.0), Color(mark, RESTING))
