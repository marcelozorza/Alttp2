class_name Mirror
extends Node2D
## O reflexo de quem está de pé na água, no gelo e no piso polido: o mesmo
## quadro de cabeça para baixo, a partir do pé, só onde o chão brilha. É só
## desenho.
##
## Quem tem um Sprite2D se inscreve com reflect ou, se ele não sai do chão, põe
## o sprite no grupo já na cena. Quem se desenha a si mesmo usa paint ou stand
## no lugar de SpriteSheet.draw. Um nó só, logo acima do chão, desenha todos os
## que estão perto da tela, e o shader (world/mirror.gdshader) apaga o que cai
## fora do brilho e enfraquece o que fica longe do pé.

const LOOK := preload("res://world/mirror.gdshader")
const GROUP := &"mirrored"
## Onde cada um guarda o nó que fica no chão, a altura do pé a partir dele e,
## se ele se desenha a si mesmo, a folha, o quadro, o lugar e se está virado.
const FOOTING := &"footing"
## Quanto o gelo liso reflete. O do piso polido vem do tema.
const ICE_SHINE := 0.5
## Até onde, além da tela, alguém ainda pode aparecer refletido nela.
const REACH := 96.0
## Altura do salto em que o reflexo cai a um terço.
const FAR := 40.0

## Quanto o piso fica acima do que reflete: na água, a altura do barranco.
var drop := 0.0

var _look := ShaderMaterial.new()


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


## Reflete nos pisos da dungeon que brilham: o gelo liso e o polido do tema,
## fora dos tapetes. Sem nenhum, o nó sai de cena.
func on_floor(view: MapView) -> void:
	var map := view.map
	var ground := Image.create_empty(map.width, map.height, false, Image.FORMAT_RGBA8)
	var shines := false
	for y: int in map.height:
		for x: int in map.width:
			var cell := Vector2i(x, y)
			var shine := ICE_SHINE if map.tile(cell) == MapLegend.ICE else view.shine_at(cell)
			shines = shines or shine > 0.0
			ground.set_pixelv(cell, Color(0.0, 0.0, 0.0, 1.0 - shine))
	if shines:
		_shine_on(ImageTexture.create_from_image(ground), map.area().size)
	else:
		queue_free()


func _shine_on(ground: Texture2D, area: Vector2) -> void:
	_look.set_shader_parameter(&"ground", ground)
	_look.set_shader_parameter(&"area", area)


func _physics_process(_delta: float) -> void:
	_look.set_shader_parameter(&"ticks", float(Clock.tick))
	queue_redraw()


func _draw() -> void:
	var view := (get_canvas_transform().affine_inverse() * get_viewport_rect()).grow(REACH)
	for body: Node2D in get_tree().get_nodes_in_group(GROUP):
		if view.has_point(body.global_position) and body.is_visible_in_tree():
			_paint(body)


func _paint(body: Node2D) -> void:
	var footing: Array = body.get_meta(FOOTING, [body.get_parent(), 0.0])
	var foot: float = footing[1]
	var line := (footing[0] as Node2D).global_position.y + foot + drop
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
	var source := sprite.region_rect
	if not sprite.region_enabled:
		source.size = sprite.texture.get_size()
	var target := Rect2(sprite.offset - Vector2(0.0, foot), source.size)
	if sprite.flip_h:
		target.size.x = -target.size.x
	# No ar, o reflexo já começa mais fraco.
	var lift := maxf(place.origin.y - line, 0.0)
	draw_texture_rect_region(sprite.texture, target, source, Color(1.0, 1.0, 1.0, exp(-lift / FAR)))
