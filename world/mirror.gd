class_name Mirror
extends Node2D
## O reflexo de quem está de pé na água, no gelo, nas poças e no piso polido: o
## mesmo quadro de cabeça para baixo, a partir do pé, só onde o chão brilha. É
## só desenho.
##
## Quem tem um Sprite2D se inscreve com reflect ou, se ele não sai do chão, põe
## o sprite no grupo já na cena. Quem se desenha a si mesmo usa paint ou stand
## no lugar de SpriteSheet.draw. Um nó só, logo acima do chão, desenha todos os
## que estão perto da tela, e as paredes de cada sala ficam num nó à parte, que
## não se redesenha. O shader (world/mirror.gdshader) apaga o que cai fora do
## brilho e enfraquece o que fica longe do pé.

const LOOK := preload("res://world/mirror.gdshader")
const GROUP := &"mirrored"
## Onde cada um guarda o nó que fica no chão, a altura do pé a partir dele e,
## se ele se desenha a si mesmo, a folha, o quadro, o lugar e se está virado.
const FOOTING := &"footing"
## Quanto o gelo liso e a poça refletem. O do piso polido vem do tema.
const ICE_SHINE := 0.5
const POOL_SHINE := 0.55
## Cor que diz ao shader que a peça é da parede, que some mais depressa.
const STILL := Color(1.0, 0.0, 1.0)
## Até onde, além da tela, alguém ainda pode aparecer refletido nela, e de
## quantos em quantos ticks o espelho procura quem está por ali.
const REACH := 96.0
const LOOK_TICKS := 4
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
var _near: Array[Node2D] = []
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
			if view.map.is_face(cell):
				_stamp(view.face_at(cell), Vector2(cell) * TileAtlas.TILE)
		for corner: Vector2 in decor.piers:
			_stamp(TileAtlas.PIER, corner)
		for prop: Array in decor.strewn + decor.hangings:
			_hang(prop[0], prop[1])
		for piece: Array in decor.furniture:
			var size := (piece[0] as Texture2D).get_size()
			_flip(piece[0], Rect2(Vector2.ZERO, size), piece[1], RoomDecor.foot_of(piece).y)
		for corner: Vector2 in decor.torches:
			_hang(decor.look.sconce, corner)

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


## Põe um desenho entre os que se refletem. ground é o nó dele que nunca sai
## do chão, e foot, a altura do pé a partir desse nó.
static func reflect(body: Sprite2D, ground: Node2D, foot := 0.0) -> void:
	body.set_meta(FOOTING, [ground, foot])
	body.add_to_group(GROUP)


## Desenha um quadro no _draw de body, como SpriteSheet.draw, e o reflexo dele
## onde o piso brilha. foot é a altura do chão a partir da origem.
static func paint(
	body: Node2D, sheet: SpriteSheet, index: int, at := Vector2.ZERO, flipped := false, foot := 0.0
) -> void:
	sheet.draw(body, index, at, flipped)
	body.set_meta(FOOTING, [body, foot, sheet, index, at, flipped])
	body.add_to_group(GROUP)


## O mesmo para um objeto pousado no chão, com a origem na base, e a sombra
## embaixo dele, de shadow pixels de largura.
static func stand(
	body: Node2D,
	sheet: SpriteSheet,
	index: int,
	shadow: float,
	at := Vector2.ZERO,
	flipped := false
) -> void:
	GroundShadow.draw(body, Vector2(0.0, -2.0), shadow)
	paint(body, sheet, index, at, flipped)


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
	for cell: Vector2i in map.find_all(MapLegend.ICE):
		_brighten(cell)
		ground.set_pixelv(cell, Color(Color.BLACK, 1.0 - ICE_SHINE))
	for decor: RoomDecor in view.decors:
		for puddle: Array in decor.puddles:
			_flood(ground, puddle[0], puddle[1])
		if decor.look.shine > 0.0 or decor.puddles:
			_add_walls(view, decor)
	if not (polished or _bright):
		queue_free()
		return
	if polished:
		_bright.clear()
	_shine_on(ImageTexture.create_from_image(ground), map.area().size)
	_look.set_shader_parameter(&"pools", MapView.POOLS)


## O piso polido de uma sala, fora do tapete.
func _polish(ground: Image, view: MapView, decor: RoomDecor) -> void:
	for cell: Vector2i in ChapterMap.cells_in(decor.area):
		if view.map.is_firm(cell) and not (decor.look.rug and decor.emblem.has_point(cell)):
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
	view.postpone(decor, walls)
	if not decor.look.flame:
		return
	var wicks := decor.wicks()
	for i: int in wicks.size():
		wicks[i].y = 2.0 * foot_of_wall(wicks[i].y) - wicks[i].y
	var flames := Loops.of(decor.look.flame, wicks)
	flames.upended = true
	_put_behind(flames)
	view.enliven(decor, flames)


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
	if Clock.tick % LOOK_TICKS == 0:
		_look_around()
	if _wet:
		_open_rings()
	queue_redraw()


func _look_around() -> void:
	var view := Stage.view_of(self).grow(REACH)
	_near.clear()
	for body: Node2D in get_tree().get_nodes_in_group(GROUP):
		if view.has_point(body.global_position):
			_near.append(body)


func _open_rings() -> void:
	var lasts := MapView.LEAK.duration(&"tread")
	while _rings and Clock.tick - int(_rings[0][1]) >= lasts:
		_rings.pop_front()
	for body: Variant in _near:
		var footing: Array = body.get_meta(FOOTING, []) if is_instance_valid(body) else []
		# Só quem tem pés, e não o que é jogado ou fica parado.
		if footing.size() != 2:
			continue
		var ground: Vector2 = (footing[0] as Node2D).global_position
		var at := ground + Vector2(0.0, footing[1])
		if not _wet.has(ChapterMap.cell_of(at)) or ground.y - body.global_position.y > ON_FOOT:
			continue
		if at.distance_to(_treads.get(body.get_instance_id(), Vector2.INF)) >= STRIDE:
			_treads[body.get_instance_id()] = at
			_rings.append([ArtTexture.pixel(at), Clock.tick])


func _draw() -> void:
	for body: Variant in _near:
		if is_instance_valid(body) and body.is_visible_in_tree():
			_paint(body)
	for ring: Array in _rings:
		draw_set_transform(ring[0])
		var index := MapView.LEAK.frame(&"tread", Clock.tick - int(ring[1]))
		MapView.LEAK.draw(self, index)


func _paint(body: Node2D) -> void:
	var footing: Array = body.get_meta(FOOTING, [body.get_parent(), 0.0])
	var foot: float = footing[1]
	var ground := (footing[0] as Node2D).global_position + Vector2(0.0, foot)
	if _bright and not _bright.has(ChapterMap.cell_of(ground)):
		return
	var line := ground.y + drop
	var flip := Transform2D(Vector2.RIGHT, Vector2.UP, Vector2(0.0, 2.0 * line))
	# O pé fica no zero de quem desenha, e o shader mede a altura a partir dele.
	var place := (flip * body.global_transform).translated_local(Vector2(0.0, foot))
	place.origin = ArtTexture.pixel(place.origin)
	draw_set_transform_matrix(place)
	var sprite := body as Sprite2D
	if not sprite:
		var at: Vector2 = footing[4] - Vector2(0.0, foot)
		(footing[2] as SpriteSheet).draw(self, footing[3], at, footing[5])
		return
	if not sprite.texture:
		return
	var source := sprite.region_rect
	if not sprite.region_enabled:
		source.size = sprite.texture.get_size()
	var target := Rect2(sprite.offset - Vector2(0.0, foot), source.size)
	if sprite.flip_h:
		target.size.x = -target.size.x
	# No ar, o reflexo já começa mais fraco.
	var lift := maxf(place.origin.y - line, 0.0)
	draw_texture_rect_region(sprite.texture, target, source, Color(1.0, 1.0, 1.0, exp(-lift / FAR)))
