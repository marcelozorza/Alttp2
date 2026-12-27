class_name Lighting
extends Node2D
## Luz da tela: escuro do ambiente, clarão das tochas e sombra das nuvens.
##
## O mapa de luz é uma imagem pequena, de um quarto da tela em cada lado, com
## as luzes somadas. Ela ilumina o mundo num desenho só, abaixo da interface.
## Assim cem luzes custam quase o mesmo que uma, e nenhuma quebra o lote dos
## outros desenhos. O ambiente e os degraus de cada luz são do shader
## (world/lighting/lighting.gdshader), que corta a soma em três tons. Duas
## poças que se tocam viram uma só. A de uma luminária de parede nasce no pé
## da parede e se deita no chão.
##
## Luz 1 mostra o desenho com a cor dele. Mais que isso clareia, e é o que faz
## a parede em volta de uma tocha acender. O mapa guarda até HEADROOM.
##
## Quem brilha pede a luz com Lighting.add, preso ao próprio nó, e ela some
## com ele. Nada aqui muda a jogabilidade.

## Pixels do mundo por pixel do mapa de luz.
const SCALE := 4.0
const GLOW := preload("res://art/light.res")
## A poça deitada de uma luz presa à parede do fundo e à de um lado. A da direita é a mesma,
## espelhada. O desenho tem um terço do tamanho dela no mundo.
const FLOOR_GLOW := preload("res://art/light_pool.res")
const SIDE_GLOW := preload("res://art/light_pool_side.res")
const FLOOR_SCALE := 3.0
## Da luz ao pé da parede, no chão, e o lugar do pé em cada desenho, em pixels do mundo.
const WALL_FOOT: Dictionary[Vector2, Vector2] = {
	Vector2.UP: Vector2(0.0, 12.0),
	Vector2.LEFT: Vector2(6.0, 20.0),
	Vector2.RIGHT: Vector2(-6.0, 20.0),
}
const FLOOR_FOOT := Vector2(129.0, 44.0)
const SIDE_FOOT := Vector2(40.0, 60.0)
## Duas luzes da mesma parede a até esta distância se emendam numa faixa: cada poça se alarga
## este tanto vezes a distância entre as duas. Mais longe, cada uma fica sozinha.
const JOINED := 270.0
const SPAN := 1.7
const CLOUDS := preload("res://art/clouds.res")
const SHADER := preload("res://world/lighting/lighting.gdshader")
## O material de todo personagem, que recebe no corpo a luz do lugar e o clarão dos
## golpes. Cada dono ocupa um dos 256 lugares que a placa tem para a dungeon inteira
## (tools/slots_test.gd conta quantos há em cada uma).
const BODY := preload("res://world/lighting/body.tres")
## A mesma luz sem ocupar lugar, para o que existe às centenas: o que está de pé e parado, como
## a estaca de uma cerca, e o que faz parte da parede, como a folha de uma porta.
const STILL := preload("res://world/lighting/still.tres")
const BUILT := preload("res://world/lighting/built.tres")
## Segundos para o ambiente e as luzes mudarem de uma sala para outra.
const BLEND_TIME := 0.5
## Quanto a câmera anda até as luzes fixas perto da tela serem escolhidas de
## novo, em pixels do mundo.
const SLACK := 48.0
## Vento das nuvens, em pixels do mundo por tick.
const WIND := Vector2(0.22, 0.07)
const LAYER := 90
## A maior luz que cabe no mapa, que por isso a guarda dividida por este valor. Tem folga para
## uma forja entre duas tochas: cortada no canal mais forte, a soma delas saía esverdeada.
const HEADROOM := 3.0
## Clareira em volta do personagem, em pixels do mundo: ali o escuro do ambiente
## some. De dia, não muda nada.
const PLAYER_REACH := 120.0
## Até onde vai a poça das luzes fixas sem parede, com a beira, em pixels do mundo. A luz em si
## vai mais longe, e é ela que estica as sombras.
const POOL := 96.0
## O que sobra da luz do lugar e das tochas na penumbra (set_dusk), e os segundos até ela cair ou
## voltar.
const DUSK := Color(0.46, 0.49, 0.72)
const DUSK_LAMPS := 0.55
const DUSK_TIME := 1.0
## A clareira das cenas sem ele.
const NOWHERE := Vector2(-9999.0, -9999.0)
## Cor da luz de tudo que queima.
const FIRE := Color("#ff942a")
## O ouro do que o jogador acaba de acionar: o botão, a grade, o bloco no lugar, o baú.
const GOLD := Color("#e6a531")
## Alcance e ticks do clarão de um mecanismo ou de um prêmio (flash).
const FLASH_REACH := 120.0
const FLASH_TICKS := 15
## O que sobra da cor onde o sol não bate.
const SUNLESS := Color(0.58, 0.60, 0.72)
## De uma luz fixa, que quase sempre está na parede, ao chão embaixo dela, em pixels
## do mundo.
const WALL_DROP := 24.0

## Iluminação da cena em curso, ou null nas telas sem luz.
static var current: Lighting

## Sombra de nuvens, para as cenas a céu aberto, onde o sol também faz a sombra de
## quem está de pé (CastShadows). Zero desliga.
@export_range(0.0, 1.0, 0.01) var clouds := 0.0:
	set(value):
		clouds = value
		_base.queue_redraw()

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
## Se a luz deve cair, e quanto ela já caiu, de 0 a 1.
var _is_dusk := false
var _dusk := 0.0
## As luzes presas a um nó e os clarões, as fixas num ponto do mundo e, destas,
## as que chegam a _around, a tela com uma folga em volta.
var _loose: Array[Source] = []
var _fixed: Array[Source] = []
var _near: Array[Source] = []
var _around := Rect2()
## As luzes de cada parede do fundo, pela altura delas no mundo.
var _rows: Dictionary[int, Array] = {}
var _map := SubViewport.new()
var _base := Node2D.new()
var _canvas := Node2D.new()
var _view := Rect2()
## O que o mapa cobre: a tela, a partir de um múltiplo de SCALE. Assim cada ponto dele cai
## sempre no mesmo lugar do mundo, e a beira das poças não anda com a câmera.
var _covered := Rect2()


## Uma luz: um ponto do mundo ou um nó que ela acompanha.
class Source:
	extends RefCounted

	var node: Node2D
	var at := Vector2.ZERO
	var radius := 96.0
	var color := Color.WHITE
	## Na fixa, o desenho da poça, se ele sai espelhado e o lugar dele no mapa, contado da luz.
	## A solta muda de tamanho, e a dela se mede a cada tick.
	var pool: Texture2D
	var mirrored := false
	var spot := Rect2()
	## Quanto a luz treme, de 0 a 1.
	var flicker := 0.0
	var phase := 0.0
	## Tick em que o clarão nasceu e quantos dura, ou -1 para ficar acesa.
	var born := 0
	var life := -1
	## De 0 a 1: apaga aos poucos fora da sala em curso.
	var presence := 1.0
	## Com que força chega à tela neste tick, sem o tremor, e o tremor dela.
	var steady := 0.0
	var wave := 0.0

	## Alarga a poça deitada, sem tirar o meio dela do lugar.
	func widen(width: float) -> void:
		spot = spot.grow_individual(0.0, 0.0, maxf(width - spot.size.x, 0.0), 0.0)
		spot.position.x = -spot.size.x / 2.0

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

	## Com que força brilha neste tick, sem o tremor.
	func strength() -> float:
		if node and not node.is_visible_in_tree():
			return 0.0
		return presence * (1.0 - float(Clock.tick - born) / life if life >= 0 else 1.0)

	## O tremor da chama neste tick, em volta de zero.
	func tremor() -> float:
		if flicker <= 0.0:
			return 0.0
		var beat := Clock.tick * 0.19 + phase
		return flicker * (sin(beat) * 0.5 + sin(beat * 2.3 + 1.0) * 0.3 + sin(beat * 5.1) * 0.2)

	## A cor dela no mapa. O canal mais forte, que marca a beira dos degraus, fica parado. No
	## tremor só os outros mudam: a chama esquenta e esfria, e a poça não ferve.
	func glow() -> Color:
		var peak := color.v
		return color.lerp(Color(peak, peak, peak), wave) * steady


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


## O clarão do que acaba de ser acionado ou ganho.
static func flash(at: Vector2, color: Color) -> void:
	burst(at, FLASH_REACH, color, FLASH_TICKS)


## Luz fixa num ponto do mundo. wall é o lado em que fica a parede que a segura.
func add_at(at: Vector2, radius: float, color: Color, flicker := 0.0, wall := Vector2.ZERO) -> void:
	var source := Source.new()
	source.at = at
	source.radius = radius
	source.color = color
	source.flicker = flicker
	source.phase = at.x * 0.37 + at.y * 0.73
	if wall == Vector2.ZERO:
		var reach := Vector2.ONE * minf(radius, POOL) / SCALE
		source.pool = GLOW
		source.spot = Rect2(-reach, reach * 2.0)
	else:
		_lay(source, wall)
	_fixed.append(source)
	_near.append(source)


## Deita uma vez só a poça de uma luz presa a uma parede.
func _lay(source: Source, wall: Vector2) -> void:
	source.pool = FLOOR_GLOW if wall == Vector2.UP else SIDE_GLOW
	var size := source.pool.get_size() * FLOOR_SCALE
	var foot := FLOOR_FOOT if wall == Vector2.UP else SIDE_FOOT
	if wall == Vector2.RIGHT:
		foot.x = size.x - foot.x
	source.spot = Rect2((WALL_FOOT[wall] - foot) / SCALE, size / SCALE)
	source.mirrored = wall == Vector2.RIGHT
	if wall != Vector2.UP:
		return
	# Um sorteio pelo lugar, para as poças de uma fila não saírem todas iguais.
	source.mirrored = fposmod(source.phase, 2.0) < 1.0
	var row: Array = _rows.get_or_add(roundi(source.at.y), [])
	for other: Source in row:
		var apart := absf(other.at.x - source.at.x)
		if apart <= JOINED:
			source.widen(apart * SPAN / SCALE)
			other.widen(apart * SPAN / SCALE)
	row.append(source)


func _enter_tree() -> void:
	current = self


func _exit_tree() -> void:
	if current == self:
		current = null
		tell(&"glow", null)


func _ready() -> void:
	process_physics_priority = Stage.AFTER_CAMERA
	z_as_relative = false
	z_index = LAYER
	_shown = ambient
	_map.disable_3d = true
	_map.size = Vector2i((Stage.SCREEN / SCALE).ceil()) + Vector2i.ONE
	_map.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_map.transparent_bg = false
	add_child(_map)
	_canvas.material = CanvasItemMaterial.new()
	(_canvas.material as CanvasItemMaterial).blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_canvas.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_canvas.draw.connect(_draw_lights)
	_base.draw.connect(_draw_base)
	_map.add_child(_base)
	_map.add_child(_canvas)
	var look := ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter(&"headroom", HEADROOM)
	look.set_shader_parameter(&"reach", PLAYER_REACH)
	material = look
	tell(&"glow", _map.get_texture())
	tell(&"headroom", HEADROOM)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	# A onda de choque (enemies/shockwave.gd) também lê a tela. Sem uma cópia
	# própria, a luz receberia a dela, sem o que foi desenhado depois.
	RenderingServer.canvas_item_set_copy_to_backbuffer(get_canvas_item(), true, Rect2())


## Penumbra de sono: a luz da sala em curso cai aos poucos, também em volta do Giorgino, ou volta
## (enemies/panther.gd).
static func set_dusk(falls: bool) -> void:
	if current:
		current._is_dusk = falls


## Diz aos corpos algo que vale para todos eles.
static func tell(what: StringName, value: Variant) -> void:
	for look: ShaderMaterial in [BODY, STILL, BUILT]:
		look.set_shader_parameter(what, value)


## Apaga as luzes de um nó que saiu da cena.
func _drop(node: Node2D) -> void:
	_loose = _loose.filter(func(source: Source) -> bool: return source.node != node)


func _physics_process(delta: float) -> void:
	_shown = _shown.lerp(ambient, minf(1.0, delta / BLEND_TIME * 3.0))
	_dusk = move_toward(_dusk, float(_is_dusk), delta / DUSK_TIME)
	_view = Rect2(get_canvas_transform().affine_inverse().origin, Stage.SCREEN)
	_cover(Rect2((_view.position / SCALE).floor() * SCALE, Vector2(_map.size) * SCALE))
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
	_canvas.queue_redraw()
	# O fundo do mapa só anda com as nuvens. Sem elas, é um branco parado.
	if clouds > 0.0:
		_base.queue_redraw()
	_tell_shader()


## O que o shader lê neste tick: o ambiente e onde fica a clareira do Giorgino.
func _tell_shader() -> void:
	var player := Player.find(get_tree())
	var look := material as ShaderMaterial
	look.set_shader_parameter(&"ambient", _shown)
	var share := smoothstep(0.0, 1.0, _dusk)
	look.set_shader_parameter(&"dusk", Color.WHITE.lerp(DUSK, share))
	look.set_shader_parameter(&"embers", lerpf(1.0, DUSK_LAMPS, share))
	look.set_shader_parameter(&"clearing", player.global_position if player else NOWHERE)


## Leva o mapa para outra parte do mundo, só quando a câmera passa de um múltiplo de SCALE.
func _cover(area: Rect2) -> void:
	if area == _covered:
		return
	_covered = area
	queue_redraw()
	var told := Vector4(area.position.x, area.position.y, area.size.x, area.size.y)
	tell(&"covered", told)


## Mede com que força uma luz chega à tela. step é quanto ela acende ou apaga por
## tick ao trocar de sala. A que não chega para aqui, antes das contas da chama.
func _weigh(source: Source, step: float) -> void:
	var place := source.place()
	if room.has_area():
		source.presence = move_toward(source.presence, float(room.has_point(place)), step)
	source.steady = 0.0
	if source.presence > 0.0 and source.radius > 0.0:
		if _view.grow(source.radius).has_point(place):
			source.steady = source.strength()
	if source.steady <= 0.0:
		return
	source.wave = source.tremor()
	var foot := source.foot()
	var bright := maxf(source.color.v, 0.01)
	var power := source.steady * (1.0 + source.wave)
	lamps.append(Vector4(foot.x, foot.y, source.radius, power * bright))
	tints.append(source.color / bright)


## O mapa de luz esticado sobre a parte do mundo que a câmera vê.
func _draw() -> void:
	draw_texture_rect(_map.get_texture(), _covered, false)


func _draw_base() -> void:
	var area := Rect2(Vector2.ZERO, Vector2(_map.size))
	_base.draw_rect(area, _stored(Color.WHITE))
	if clouds <= 0.0:
		return
	var size := CLOUDS.get_size()
	var from := (_covered.position + WIND * Clock.tick) / SCALE
	var corner := Vector2(-fposmod(from.x, size.x), -fposmod(from.y, size.y))
	while corner.y < area.size.y:
		var x := corner.x
		while x < area.size.x:
			_base.draw_texture(CLOUDS, Vector2(x, corner.y), Color(_stored(Color.WHITE), clouds))
			x += size.x
		corner.y += size.y


func _is_near(light: Source) -> bool:
	return _around.grow(light.radius).has_point(light.at)


func _draw_lights() -> void:
	for sources: Array[Source] in [_near, _loose]:
		for source: Source in sources:
			if source.steady > 0.0:
				_draw_pool(source)


## A poça de uma luz: a que já foi medida ou, na solta, redonda, do tamanho que ela tem agora.
func _draw_pool(source: Source) -> void:
	var spot := source.spot
	if not source.pool:
		var reach := Vector2.ONE * source.radius / SCALE
		spot = Rect2(-reach, reach * 2.0)
	spot.position += (source.place() - _covered.position) / SCALE
	if source.mirrored:
		spot.size.x = -spot.size.x
	var drawing := source.pool if source.pool else GLOW
	_canvas.draw_texture_rect(drawing, spot, false, _stored(source.glow()))


## Uma luz como o mapa a guarda.
func _stored(light: Color) -> Color:
	return Color(light / HEADROOM, 1.0)
