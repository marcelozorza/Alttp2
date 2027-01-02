class_name Mirror
extends Node2D
## O reflexo de quem está de pé na água, no gelo, nas poças e no piso polido: o
## mesmo quadro de cabeça para baixo, a partir do pé, só onde o chão brilha. É
## só desenho.
##
## Um nó só, logo acima do chão, desenha todos os que estão perto da tela
## (world/footing.gd), e as paredes de cada sala ficam num nó à parte, que não se
## redesenha. O shader (world/mirror.gdshader) apaga o que cai fora do brilho e
## enfraquece o que fica longe do pé.

const LOOK := preload("res://world/mirror.gdshader")
## Quanto o gelo liso e a poça refletem. O do piso polido vem do tema.
const ICE_SHINE := 0.5
const POOL_SHINE := 0.55
## Cor que diz ao shader que a peça é da parede, que some mais depressa.
const STILL := Color(1.0, 0.0, 1.0)
## Até onde, além da tela, alguém ainda pode aparecer refletido nela.
const REACH := 96.0
## As casas em volta da do pé, para os lados e para baixo, aonde chega o reflexo
## do maior chefe.
const SPILL := Rect2i(-3, 0, 7, 5)
## Altura do salto em que o reflexo cai a um terço.
const FAR := 40.0
## Quem anda numa poça abre um anel na água a cada tantos pixels, menos no ar.
const STRIDE := 18.0
const ON_FOOT := 2.0

## Quanto o piso fica acima do que reflete: na água, a altura do barranco.
var drop := 0.0

var _look := ShaderMaterial.new()
## Quem está perto da tela. Algum pode ter saído de cena desde a última procura.
var _near: Array[Footing] = []
## Casas do pé em que o reflexo de alguém cai em parte num piso que brilha. Sem
## nenhuma, o lugar inteiro brilha.
var _bright := {}
## Casas com poça, o último passo de cada um na água e os anéis: [ponto, tick].
var _wet := {}
var _treads := {}
var _rings: Array[Array] = []


## As paredes de uma sala e o que há nelas e em pé no chão, de cabeça para
## baixo. As chamas, que se mexem, vêm à parte.
class Walls:
	extends Node2D

	var view: MapView
	var decor: RoomDecor

	func _draw() -> void:
		for cell: Vector2i in ChapterMap.cells_in(decor.area):
			if decor.is_face(cell):
				_stamp(RoomPainter.face_at(cell), Vector2(cell) * TileAtlas.TILE)
		for one: Array in decor.pedestals:
			Pedestal.reflect(self, decor.look, one, STILL)
		for corner: Vector2 in decor.piers:
			_stamp(TileAtlas.PIER, corner)
		for prop: Array in decor.ground.strewn + decor.hangings:
			_hang(prop[0], prop[1])
		for piece: Array in decor.furniture:
			var size := (piece[0] as Texture2D).get_size()
			_flip(piece[0], Rect2(Vector2.ZERO, size), piece[1], RoomDecor.foot_of(piece).y)
		for corner: Vector2 in decor.torches:
			_hang(decor.sconces[corner][0], corner)
		decor.corners.reflect(self, STILL)

	func _stamp(from: Vector2i, corner: Vector2) -> void:
		var piece := TileAtlas.region(from)
		_flip(decor.look.atlas, piece, corner, _foot(piece.size, corner))

	func _hang(texture: Texture2D, corner: Vector2) -> void:
		var size := texture.get_size()
		_flip(texture, Rect2(Vector2.ZERO, size), corner, _foot(size, corner))

	## O pé do que está na parede é o dela. O do resto é a base do desenho.
	func _foot(size: Vector2, corner: Vector2) -> float:
		if view.map.is_wall(ChapterMap.cell_of(corner + size / 2.0)):
			return Mirror.foot_of_wall(corner.y + size.y / 2.0)
		return corner.y + size.y

	## O pé, que é a linha do reflexo, fica no zero de quem desenha.
	func _flip(texture: Texture2D, piece: Rect2, corner: Vector2, foot: float) -> void:
		draw_set_transform(Vector2(corner.x, foot), 0.0, Vector2(1.0, -1.0))
		var place := Rect2(Vector2(0.0, corner.y - foot), piece.size)
		draw_texture_rect_region(texture, place, piece, STILL)


## O pé da parede que passa por esta altura.
static func foot_of_wall(y: float) -> float:
	return (floorf(y / TileAtlas.TILE) + 1.0) * TileAtlas.TILE


func _init() -> void:
	_look.shader = LOOK
	material = _look


## Reflete na água do mundo, que é onde a imagem do chão é transparente.
func on_water(ground: Texture2D, bank: float) -> void:
	drop = bank
	_shine_on(ground, ground.get_size())
	_look.set_shader_parameter(&"water", true)


## Reflete nos pisos da dungeon que brilham: o gelo liso, as poças e o polido do
## tema, fora dos tapetes. Sem nenhum, o nó sai de cena.
func on_floor(view: MapView) -> void:
	var map := view.map
	var ground := Image.create_empty(map.width, map.height, false, Image.FORMAT_RGBA8)
	ground.fill(Color.BLACK)
	var polished := false
	for decor: RoomDecor in view.decors:
		if decor.look.shine > 0.0:
			polished = true
			_polish(ground, view, decor)
	for cell: Vector2i in map.iced_cells():
		_brighten(cell)
		ground.set_pixelv(cell, Color(Color.BLACK, 1.0 - ICE_SHINE))
	for decor: RoomDecor in view.decors:
		for puddle: Array in decor.ground.puddles:
			_flood(ground, puddle[0], puddle[1])
		if decor.look.shine > 0.0 or decor.ground.puddles:
			_add_walls(view, decor)
	if not (polished or _bright):
		queue_free()
		return
	if polished:
		_bright.clear()
	var sheet := ImageTexture.create_from_image(ground)
	_shine_on(sheet, map.area().size)
	view.reshaped.connect(_on_floor_reshaped.bind(view, ground, sheet))
	_look.set_shader_parameter(&"pools", RoomPainter.POOLS)


## O chão que caiu não reflete mais, e o que se refez, sim.
func _on_floor_reshaped(
	cells: Array[Vector2i], view: MapView, ground: Image, sheet: ImageTexture
) -> void:
	for cell: Vector2i in cells:
		var shine := view.theme_of(cell).shine if view.map.is_firm(cell) else 0.0
		ground.set_pixelv(cell, Color(Color.BLACK, 1.0 - shine))
	sheet.update(ground)


## O piso polido de uma sala, fora do tapete.
func _polish(ground: Image, view: MapView, decor: RoomDecor) -> void:
	for cell: Vector2i in ChapterMap.cells_in(decor.area):
		if view.map.is_firm(cell) and not decor.ground.has_rug(cell):
			ground.set_pixelv(cell, Color(Color.BLACK, 1.0 - decor.look.shine))


## Numa poça, cada casa guarda também de que casa da folha ela é, porque só a
## água reflete.
func _flood(ground: Image, pool: Rect2i, corner: Vector2i) -> void:
	for from: Vector2i in ChapterMap.cells_in(pool):
		var cell := corner + from - pool.position
		var shine := Color8(from.x, from.y, 255)
		shine.a = 1.0 - POOL_SHINE
		ground.set_pixelv(cell, shine)
		_wet[cell] = true
		_brighten(cell)


func _brighten(cell: Vector2i) -> void:
	for step: Vector2i in ChapterMap.cells_in(SPILL):
		_bright[cell - step] = true


func _add_walls(view: MapView, decor: RoomDecor) -> void:
	var walls := Walls.new()
	walls.view = view
	walls.decor = decor
	_put_behind(walls)
	view.postpone(decor.area, walls)
	if not decor.look.flame:
		return
	var wicks := decor.wicks()
	for i: int in wicks.size():
		wicks[i].y = 2.0 * foot_of_wall(wicks[i].y) - wicks[i].y
	var flames := Loops.of(decor.look.flame, wicks)
	flames.upended = true
	_put_behind(flames)
	view.enliven(decor.area, flames)


## Quem anda fica na frente das paredes também no reflexo.
func _put_behind(canvas: Node2D) -> void:
	canvas.material = _look
	canvas.show_behind_parent = true
	add_child(canvas)


func _shine_on(ground: Texture2D, area: Vector2) -> void:
	_look.set_shader_parameter(&"ground", ground)
	_look.set_shader_parameter(&"area", area)


func _physics_process(_delta: float) -> void:
	_look.set_shader_parameter(&"ticks", float(Clock.tick))
	if Clock.tick % Footing.LOOK_TICKS == 0:
		_near = Footing.near(self, REACH)
	if _wet:
		_open_rings()
	queue_redraw()


func _open_rings() -> void:
	var lasts := MapView.LEAK.duration(&"tread")
	while _rings and Clock.tick - int(_rings[0][1]) >= lasts:
		_rings.pop_front()
	for one: Footing in _near:
		if not one.walks or not one.is_shown():
			continue
		var at := one.place()
		var lift := one.ground.global_position.y - one.body.global_position.y
		if not _wet.has(ChapterMap.cell_of(at)) or lift > ON_FOOT:
			continue
		if at.distance_to(_treads.get(one.body.get_instance_id(), Vector2.INF)) >= STRIDE:
			_treads[one.body.get_instance_id()] = at
			_rings.append([ArtTexture.pixel(at), Clock.tick])


func _draw() -> void:
	for one: Footing in _near:
		if one.is_shown():
			_paint(one)
	for ring: Array in _rings:
		draw_set_transform(ring[0])
		var index := MapView.LEAK.frame(&"tread", Clock.tick - int(ring[1]))
		MapView.LEAK.draw(self, index)


func _paint(one: Footing) -> void:
	var ground := one.place()
	if _bright and not _bright.has(ChapterMap.cell_of(ground)):
		return
	var line := ground.y + (0.0 if one.sunk > 0.0 else drop)
	var flip := Transform2D(Vector2.RIGHT, Vector2.UP, Vector2(0.0, 2.0 * line))
	# O pé fica no zero de quem desenha, e o shader mede a altura a partir dele.
	var place := (flip * one.body.global_transform).translated_local(Vector2(0.0, one.foot))
	place.origin = ArtTexture.pixel(place.origin)
	draw_set_transform_matrix(place)
	# No ar, o reflexo já começa mais fraco.
	var lift := maxf(place.origin.y - line, 0.0)
	var tint := Color(Color.WHITE, exp(-lift / FAR) * one.opacity())
	one.trace(self, Vector2(0.0, -one.foot), tint)
