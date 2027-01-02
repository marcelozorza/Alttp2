class_name Footing
extends RefCounted
## O pé de quem está de pé no chão. O reflexo (world/mirror.gd) e a sombra das luzes
## (world/lighting/cast_shadows.gd) desenham de novo, a partir dele, o quadro em que
## cada um está.
##
## Quem tem um Sprite2D se inscreve com plant ou, se ele não sai do chão, põe o
## sprite no grupo já na cena. Quem se desenha a si mesmo usa paint ou stand no
## lugar de SpriteSheet.draw.

const GROUP := &"standing"
## Onde cada nó guarda o pé dele.
const SLOT := &"footing"
## De quantos em quantos ticks quem desenha procura quem está perto da tela.
const LOOK_TICKS := 4
## Quanto a base de um objeto tem da largura do desenho dele, ou da mancha embaixo dele.
const BASE := 0.9

## De quem é, o nó dele que nunca sai do chão e a altura do pé a partir desse nó.
var body: Node2D
var ground: Node2D
var foot := 0.0
## Verdadeiro para quem anda, e não para o que é jogado ou fica parado.
var walks := false
## De quem é uma peça de uma fila, como a estaca de uma grade, o lado para onde ela segue.
var row := Vector2.ZERO
## De um objeto pousado no chão, a largura da base: as luzes só esticam a sombra dela. Zero em
## quem deita a silhueta inteira.
var base := 0.0
## Falso para a peça que faz parte da parede, como o portão de frente, que já vem com a sombra
## desenhada no chão, e para o que é fogo: as luzes não esticam a sombra nem acendem a borda.
var casts := true
## Quanto do corpo aparece (fade).
var solid := 1.0
## Quanto dele está embaixo da água, em pixels, com a linha dela no pé (sink).
var sunk := 0.0
## O maior lado do corpo no primeiro quadro que a sombra dele mostrou, ou zero antes disso. O
## quadro muda de tamanho a cada pose, e a força da sombra não pode mudar com ele.
var heft := 0.0

## De quem se desenha a si mesmo: a folha, o quadro, o lugar e se está virado.
var _sheet: SpriteSheet
var _index := 0
var _at := Vector2.ZERO
var _flipped := false


## Inscreve o sprite de quem anda. ground é o nó dele que nunca sai do chão, e foot,
## a altura do pé a partir desse nó.
static func plant(sprite: Sprite2D, on: Node2D, height := 0.0) -> void:
	var one := _of(sprite)
	one.ground = on
	one.foot = height
	one.walks = true


## Desenha um quadro no _draw de node, como SpriteSheet.draw, e o inscreve. height é
## a altura do chão a partir da origem.
static func paint(
	node: Node2D,
	sheet: SpriteSheet,
	index: int,
	at := Vector2.ZERO,
	flipped := false,
	height := 0.0
) -> void:
	sheet.draw(node, index, at, flipped)
	var one := _of(node)
	one.ground = node
	one.foot = height
	one._sheet = sheet
	one._index = index
	one._at = at
	one._flipped = flipped


## O mesmo para um objeto pousado no chão, com a origem na base, e a sombra
## embaixo dele, de shadow pixels de largura.
static func stand(
	node: Node2D,
	sheet: SpriteSheet,
	index: int,
	shadow: float,
	at := Vector2.ZERO,
	flipped := false
) -> void:
	GroundShadow.draw(node, Vector2(0.0, -2.0), shadow)
	paint(node, sheet, index, at, flipped)
	rest(node, minf(shadow, sheet.painted[index].size.x) * BASE)


## O mesmo para uma caixa, que pisa com a base reta, de width pixels de largura.
static func stand_box(
	node: Node2D, sheet: SpriteSheet, index: int, width: float, at := Vector2.ZERO, flipped := false
) -> void:
	GroundShadow.box(node, width)
	paint(node, sheet, index, at, flipped)
	rest(node, width * BASE)


## Diz que node, já inscrito, é uma peça de uma fila que segue para o lado de side.
static func line_up(node: Node2D, side: Vector2) -> void:
	_of(node).row = side


## Diz que node, já inscrito, é um objeto pousado no chão, com a base de width pixels.
static func rest(node: Node2D, width: float) -> void:
	_of(node).base = width


## Diz que node, já inscrito, faz parte da parede ou é fogo, e que as luzes não esticam a sombra
## dele.
static func shade_apart(node: Node2D) -> void:
	_of(node).casts = false


## Quanto aparece do corpo de node, já inscrito. O contorno segue inteiro
## (world/lighting/body.gdshaderinc), e o reflexo some na mesma medida.
static func fade(node: Node2D, amount: float) -> void:
	_of(node).solid = amount
	node.set_instance_shader_parameter(&"faded", 1.0 - amount)


## Diz quanto do corpo de node, já inscrito, a água cobre. Dentro dela ele não faz sombra, e o
## reflexo começa onde ela o corta.
static func sink(node: Node2D, depth: float) -> void:
	_of(node).sunk = depth


## Tira do chão quem entrou num buraco, até ele se desenhar com paint de novo.
static func leave(node: Node2D) -> void:
	if node.has_meta(SLOT):
		node.remove_meta(SLOT)
		node.remove_from_group(GROUP)


## Quem está a menos de reach pixels do que canvas mostra na tela.
static func near(canvas: CanvasItem, reach: float) -> Array[Footing]:
	var view := Stage.view_of(canvas).grow(reach)
	var found: Array[Footing] = []
	for node: Node2D in canvas.get_tree().get_nodes_in_group(GROUP):
		if view.has_point(node.global_position):
			found.append(_of(node))
	return found


static func _of(node: Node2D) -> Footing:
	if node.has_meta(SLOT):
		return node.get_meta(SLOT)
	var made := Footing.new()
	made.body = node
	made.ground = node.get_parent()
	node.set_meta(SLOT, made)
	node.add_to_group(GROUP)
	return made


## Falso para quem saiu de cena ou se escondeu desde a última procura.
func is_shown() -> bool:
	return is_instance_valid(body) and body.is_visible_in_tree()


## Quanto do corpo aparece. O Giorgino some em parte ao piscar depois de uma pancada.
func opacity() -> float:
	return body.modulate.a * solid


## O ponto do chão em que ele pisa.
func place() -> Vector2:
	return ground.global_position + Vector2(0.0, foot)


## Desenha em canvas o quadro em que ele está, com a origem em at.
func trace(canvas: CanvasItem, at: Vector2, tint := Color.WHITE) -> void:
	if _sheet:
		_sheet.draw(canvas, _index, at + _at, _flipped, tint)
		return
	var sprite := body as Sprite2D
	if not sprite.texture:
		return
	var source := sprite.region_rect
	if not sprite.region_enabled:
		source.size = sprite.texture.get_size()
	var target := Rect2(at + sprite.offset, source.size)
	if sprite.flip_h:
		target.size.x = -target.size.x
	canvas.draw_texture_rect_region(sprite.texture, target, source, tint)
