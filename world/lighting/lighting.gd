class_name Lighting
extends Node2D
## Luz da tela: escuro do ambiente, clarão das tochas e sombra das nuvens.
##
## O mapa de luz é uma imagem pequena, de um quarto da tela em cada lado, com
## a cor do ambiente e as luzes somadas por cima. Ela ilumina o mundo num
## desenho só, abaixo da interface. Assim cem luzes custam quase o mesmo que
## uma, e nenhuma quebra o lote dos outros desenhos.
##
## Luz 1 mostra o desenho com a cor dele. Mais que isso clareia, e é o que faz
## a parede em volta de uma tocha acender. O mapa guarda até HEADROOM.
##
## Quem brilha pede a luz com Lighting.add, preso ao próprio nó, e ela some
## com ele. Nada aqui muda a jogabilidade.

## Pixels do mundo por pixel do mapa de luz.
const SCALE := 4.0
const GLOW := preload("res://art/light.res")
const CLOUDS := preload("res://art/clouds.res")
const SHADER := preload("res://world/lighting/lighting.gdshader")
## O material de todo personagem, que recebe no corpo a luz do lugar e o clarão dos
## golpes.
const BODY := preload("res://world/lighting/body.tres")
## Segundos para o ambiente e as luzes mudarem de uma sala para outra.
const BLEND_TIME := 0.5
## Quanto a câmera anda até as luzes fixas perto da tela serem escolhidas de
## novo, em pixels do mundo.
const SLACK := 48.0
## Vento das nuvens, em pixels do mundo por tick.
const WIND := Vector2(0.22, 0.07)
const LAYER := 90
## A maior luz que cabe no mapa, que por isso a guarda dividida por este valor.
const HEADROOM := 2.0
## Clareira em volta do personagem, em pixels do mundo: ali o escuro do ambiente
## some. De dia, não muda nada.
const PLAYER_REACH := 120.0
## Cor da luz de tudo que queima.
const FIRE := Color("#ff942a")
## O que sobra da cor onde o sol não bate.
const SUNLESS := Color(0.58, 0.60, 0.72)
## De uma luz fixa, que quase sempre está na parede, ao chão embaixo dela, em pixels
## do mundo.
const WALL_DROP := 24.0

## Iluminação da cena em curso, ou null nas telas sem luz.
static var current: Lighting

## Sombra de nuvens, para as cenas a céu aberto, onde o sol também faz a sombra de
## quem está de pé (CastShadows). Zero desliga.
@export_range(0.0, 1.0, 0.01) var clouds := 0.0

## A sala em curso, em pixels do mundo: a luz das vizinhas não atravessa a
## parede. Vazia, vale o mundo todo.
var room := Rect2()

## Cor do ambiente, que multiplica a tela.
var ambient := Color.WHITE:
	set(value):
		ambient = value
		if not is_inside_tree():
			_shown = value

## As luzes que chegam à tela neste tick, para as sombras e os corpos (CastShadows): o
## ponto do chão embaixo de cada uma, o alcance e a força, e a cor.
var lamps := PackedVector4Array()
var tints := PackedColorArray()

var _shown := Color.WHITE
## As luzes presas a um nó e os clarões, as fixas num ponto do mundo e, destas,
## as que chegam a _around, a tela com uma folga em volta.
var _loose: Array[Source] = []
var _fixed: Array[Source] = []
var _near: Array[Source] = []
var _around := Rect2()
var _map := SubViewport.new()
var _canvas := Node2D.new()
var _view := Rect2()


## Uma luz: um ponto do mundo ou um nó que ela acompanha.
class Source:
	extends RefCounted

	var node: Node2D
	var at := Vector2.ZERO
	var radius := 96.0
	var color := Color.WHITE
	## Quanto a luz treme, de 0 a 1.
	var flicker := 0.0
	var phase := 0.0
	## Tick em que o clarão nasceu e quantos dura, ou -1 para ficar acesa.
	var born := 0
	var life := -1
	## De 0 a 1: apaga aos poucos fora da sala em curso.
	var presence := 1.0
	## Com que força chega à tela neste tick.
	var power := 0.0

	## Onde está, no mundo.
	func place() -> Vector2:
		return at + node.global_position if node else at

	## O ponto do chão embaixo dela.
	func foot() -> Vector2:
		if node:
			return node.global_position
		return at if life >= 0 else Vector2(at.x, at.y + WALL_DROP)

	## O clarão que já apagou.
	func is_over() -> bool:
		return life >= 0 and Clock.tick - born >= life

	## Com que força brilha neste tick.
	func strength() -> float:
		if node and not node.is_visible_in_tree():
			return 0.0
		var shine := presence
		if life >= 0:
			shine *= 1.0 - float(Clock.tick - born) / life
		if flicker > 0.0:
			var beat := Clock.tick * 0.19 + phase
			var wave := sin(beat) * 0.5 + sin(beat * 2.3 + 1.0) * 0.3 + sin(beat * 5.1) * 0.2
			shine *= 1.0 + wave * flicker
		return shine


## Acende uma luz presa a um nó, ou devolve null numa cena sem iluminação.
## offset é onde ela fica em relação à origem do nó.
static func add(
	node: Node2D, radius: float, color: Color, flicker := 0.0, offset := Vector2.ZERO
) -> Source:
	if not current:
		return null
	var source := Source.new()
	source.node = node
	source.at = offset
	source.radius = radius
	source.color = color
	source.flicker = flicker
	source.phase = float(node.get_instance_id() % 997)
	current._loose.append(source)
	if not node.tree_exiting.is_connected(current._drop.bind(node)):
		node.tree_exiting.connect(current._drop.bind(node), CONNECT_ONE_SHOT)
	return source


## Clarão que nasce forte e apaga em poucos ticks: explosão, golpe, raio.
static func burst(at: Vector2, radius: float, color: Color, ticks: int) -> void:
	if not current:
		return
	var source := Source.new()
	source.at = at
	source.radius = radius
	source.color = color
	source.born = Clock.tick
	source.life = ticks
	current._loose.append(source)


## Luz fixa num ponto do mundo.
func add_at(at: Vector2, radius: float, color: Color, flicker := 0.0) -> void:
	var source := Source.new()
	source.at = at
	source.radius = radius
	source.color = color
	source.flicker = flicker
	source.phase = at.x * 0.37 + at.y * 0.73
	_fixed.append(source)
	_near.append(source)


func _enter_tree() -> void:
	current = self


func _exit_tree() -> void:
	if current == self:
		current = null
		BODY.set_shader_parameter(&"glow", null)


func _ready() -> void:
	process_physics_priority = Stage.AFTER_CAMERA
	z_as_relative = false
	z_index = LAYER
	_shown = ambient
	_map.disable_3d = true
	_map.size = Vector2i((Stage.SCREEN / SCALE).ceil())
	_map.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_map.transparent_bg = false
	add_child(_map)
	_canvas.material = CanvasItemMaterial.new()
	(_canvas.material as CanvasItemMaterial).blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_canvas.draw.connect(_draw_lights)
	var base := Node2D.new()
	base.draw.connect(_draw_base.bind(base))
	_map.add_child(base)
	_map.add_child(_canvas)
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("headroom", HEADROOM)
	material = look
	BODY.set_shader_parameter(&"glow", _map.get_texture())
	BODY.set_shader_parameter(&"headroom", HEADROOM)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	# A onda de choque (enemies/shockwave.gd) também lê a tela. Sem uma cópia
	# própria, a luz receberia a dela, sem o que foi desenhado depois.
	RenderingServer.canvas_item_set_copy_to_backbuffer(get_canvas_item(), true, Rect2())


## Apaga as luzes de um nó que saiu da cena.
func _drop(node: Node2D) -> void:
	_loose = _loose.filter(func(source: Source) -> bool: return source.node != node)


func _physics_process(delta: float) -> void:
	_shown = _shown.lerp(ambient, minf(1.0, delta / BLEND_TIME * 3.0))
	_view = Rect2(get_canvas_transform().affine_inverse().origin, Stage.SCREEN)
	if not _around.encloses(_view):
		_around = _view.grow(SLACK)
		_near = _fixed.filter(_is_near)
	for i: int in range(_loose.size() - 1, -1, -1):
		if _loose[i].is_over():
			_loose.remove_at(i)
	lamps.clear()
	tints.clear()
	for sources: Array[Source] in [_loose, _near]:
		for source: Source in sources:
			_weigh(source, delta / BLEND_TIME)
	for child: Node in _map.get_children():
		(child as CanvasItem).queue_redraw()
	queue_redraw()


## Mede com que força uma luz chega à tela. step é quanto ela acende ou apaga por
## tick ao trocar de sala.
func _weigh(source: Source, step: float) -> void:
	var place := source.place()
	if room.has_area():
		source.presence = move_toward(source.presence, float(room.has_point(place)), step)
	var reaches := source.radius > 0.0 and _view.grow(source.radius).has_point(place)
	source.power = source.strength() if reaches else 0.0
	if source.power > 0.0:
		var foot := source.foot()
		var bright := maxf(source.color.v, 0.01)
		lamps.append(Vector4(foot.x, foot.y, source.radius, source.power * bright))
		tints.append(source.color / bright)


## O mapa de luz esticado sobre a parte do mundo que a câmera vê.
func _draw() -> void:
	draw_texture_rect(_map.get_texture(), _view, false)


func _draw_base(base: Node2D) -> void:
	var area := Rect2(Vector2.ZERO, Vector2(_map.size))
	base.draw_rect(area, _stored(_shown))
	var player := Player.find(get_tree())
	if player:
		var clearing := _on_map(player.global_position, PLAYER_REACH)
		base.draw_texture_rect(GLOW, clearing, false, _stored(Color.WHITE))
	if clouds <= 0.0:
		return
	var size := CLOUDS.get_size()
	var from := (_view.position + WIND * Clock.tick) / SCALE
	var corner := Vector2(-fposmod(from.x, size.x), -fposmod(from.y, size.y))
	while corner.y < area.size.y:
		var x := corner.x
		while x < area.size.x:
			base.draw_texture(CLOUDS, Vector2(x, corner.y), Color(_stored(Color.WHITE), clouds))
			x += size.x
		corner.y += size.y


func _is_near(light: Source) -> bool:
	return _around.grow(light.radius).has_point(light.at)


func _draw_lights() -> void:
	for sources: Array[Source] in [_near, _loose]:
		for source: Source in sources:
			if source.power > 0.0:
				var reach := source.radius * (0.92 + 0.08 * source.power)
				var area := _on_map(source.place(), reach)
				_canvas.draw_texture_rect(GLOW, area, false, _stored(source.color * source.power))


## Onde cai no mapa uma luz que alcança reach pixels do mundo.
func _on_map(at: Vector2, reach: float) -> Rect2:
	var half := Vector2(reach, reach) / SCALE
	return Rect2((at - _view.position) / SCALE - half, half * 2.0)


## Uma luz como o mapa a guarda.
func _stored(light: Color) -> Color:
	return Color(light / HEADROOM, 1.0)
