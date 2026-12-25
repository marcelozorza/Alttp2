class_name Shockwave
extends Node2D
## Onda de choque que corre pelo chão a partir da pancada do chefe. Só machuca
## quem está no chão: no ar, com o pulo da mola, ela passa por baixo.
##
## A onda alta, do colosso, é mais grossa e sobe mais: o pulo comum não passa
## dela, só o pulo da mola forte. É o exame da melhoria, como a onda comum é o
## exame da mola.
##
## O desenho é o próprio piso da sala, que levanta numa crista
## (shockwave.gdshader) e solta poeira e pedras do tema por onde passa. As
## paredes e os buracos cortam a onda.

const CREST := preload("res://enemies/shockwave.gdshader")
## Altura da crista comum e da alta, em pixels do mundo.
const CREST_HEIGHT := 7.0
const TALL_CREST := 15.0
## Folga do desenho em volta da frente da onda.
const MARGIN := 24.0
## Espaço entre as pedras que a frente arranca.
const STONE_GAP := 25.0
## Ticks e altura do salto de uma pedra, na onda comum e na alta.
const STONE_TICKS := 18
const HOP := 18.0
const TALL_HOP := 34.0
## Volta entre uma pedra e a seguinte: a das sementes do girassol, que não
## forma fileira.
const GOLDEN_TURN := 2.399963
## Altura dos pés que a onda alta exige, acima do pico do pulo comum.
const TALL_CLEARANCE := 52.0
const TALL_THICKNESS := 28.0
## Casas em volta da sala que o desenho ainda lê, sob a barra do HUD.
const ROOM_MARGIN := 2
## Segundos que o desenho de prepare fica na tela.
const PREPARE_TIME := 1.0

## Velocidade da frente da onda, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 240.0
## Raio em que a onda some, em pixels.
@export_range(32.0, 2000.0, 1.0) var max_radius := 380.0
## Espessura da frente da onda, em pixels.
@export_range(4.0, 40.0, 1.0) var thickness := 16.0
## Dano em quem estiver no chão.
@export_range(1, 10, 1) var damage := 2
## Empurrão para fora, em pixels por segundo para massa 1.
@export_range(0.0, 1200.0, 10.0) var impulse := 320.0
## Altura dos pés, em pixels, a partir da qual a onda passa por baixo.
@export_range(0.0, 40.0, 1.0) var clearance := 8.0

var _tall := false
var _radius := 0.0
var _hit := false
var _map: ChapterMap
var _room := Rect2i()
var _rubble: SpriteSheet
var _crest := ShaderMaterial.new()
var _loose := Node2D.new()


## Põe na tela um ponto transparente com o shader da onda, para a placa de vídeo
## montá-lo quando o chefe acorda, e não no meio da primeira pancada.
static func prepare(near: Node2D) -> void:
	var dot := Node2D.new()
	var paint := ShaderMaterial.new()
	paint.shader = CREST
	dot.material = paint
	dot.draw.connect(dot.draw_rect.bind(Rect2(0.0, 0.0, 1.0, 1.0), Color.WHITE))
	near.add_child(dot)
	near.get_tree().create_timer(PREPARE_TIME).timeout.connect(dot.queue_free)


## Solta a onda dos pés do chefe. tall é a onda alta.
func start(at: Vector2, tall: bool) -> void:
	global_position = at
	_tall = tall
	if tall:
		clearance = TALL_CLEARANCE
		thickness = TALL_THICKNESS
	var chapter := Chapter.find(get_tree())
	if chapter:
		_map = chapter.map
		_room = chapter.rooms.of_point(at)
	var theme := Chapter.theme_under(self, at)
	_rubble = theme.rubble
	_crest.shader = CREST
	_crest.set_shader_parameter(&"tones", theme.tones)
	_crest.set_shader_parameter(&"center", at)
	_survey()
	Sfx.play(&"wave_roll", self)
	material = _crest
	_loose.draw.connect(_draw_loose)
	add_child(_loose)


func _physics_process(delta: float) -> void:
	_radius += _pace() * delta
	if _radius > max_radius:
		queue_free()
		return
	if not _hit:
		_check_player()
	queue_redraw()
	_loose.queue_redraw()


func _pace() -> float:
	return speed * Creature.SPEED_SCALE


func _check_player() -> void:
	var player := Player.find(get_tree())
	if not player or player.get_height() >= clearance:
		return
	var away := player.global_position - global_position
	if absf(away.length() - _radius) > thickness / 2.0 + 8.0:
		return
	_hit = true
	var direction := away.normalized() if away != Vector2.ZERO else Vector2.DOWN
	player.take_hit(damage, direction, Hit.Kind.SHOCKWAVE)
	player.add_impact_velocity(direction * impulse)


## Marca para o shader as casas de chão que a onda alcança. Numa sala, só as dela e as que
## a tela mostra em volta: a onda que corre uma sala grande inteira tem raio para milhares.
func _survey() -> void:
	var first := ChapterMap.cell_of(global_position - Vector2.ONE * max_radius)
	var side := ceili(max_radius * 2.0 / ChapterMap.TILE) + 1
	var area := Rect2i(first, Vector2i.ONE * side)
	if _room.has_area():
		area = area.intersection(_room.grow(ROOM_MARGIN))
	var cells := Image.create_empty(area.size.x, area.size.y, false, Image.FORMAT_L8)
	for cell: Vector2i in ChapterMap.cells_in(area):
		var spot := cell - area.position
		cells.set_pixelv(spot, Color.WHITE if _is_ground(cell) else Color.BLACK)
	_crest.set_shader_parameter(&"ground", ImageTexture.create_from_image(cells))
	_crest.set_shader_parameter(&"corner", Vector2(area.position * ChapterMap.TILE))


func _is_ground(cell: Vector2i) -> bool:
	return not _map or _map.is_firm(cell)


## A crista perde altura até o raio máximo.
func _draw() -> void:
	var fade := minf(1.0, 0.4 + 1.6 * (1.0 - _radius / max_radius))
	var crest := (TALL_CREST if _tall else CREST_HEIGHT) * fade
	_crest.set_shader_parameter(&"radius", _radius * ArtTexture.DENSITY)
	_crest.set_shader_parameter(&"crest", crest * ArtTexture.DENSITY)
	draw_rect(Rect2().grow(_radius + MARGIN), Color.WHITE)


## As pedras que a frente arrancou nos últimos ticks, com a mesma folga entre
## todas. Cada uma nasce quando a frente chega ao lugar dela.
func _draw_loose() -> void:
	var step := _pace() / Engine.physics_ticks_per_second
	var behind := maxf(_radius - step * STONE_TICKS, 0.0)
	var last := ceili(pow(_radius / STONE_GAP, 2.0))
	for number: int in range(floori(pow(behind / STONE_GAP, 2.0)), last):
		var reach := STONE_GAP * sqrt(number + 0.5)
		var age := (_radius - reach) / step
		var spot := Vector2.from_angle(number * GOLDEN_TURN) * reach
		if age < 0.0 or age >= STONE_TICKS:
			continue
		if _is_ground(ChapterMap.cell_of(global_position + spot)):
			_draw_stone(number, int(age), spot)


## A pedra salta para fora, girando, e some ao cair.
func _draw_stone(number: int, age: int, spot: Vector2) -> void:
	var clip := &"mid" if number % 3 == 0 or _tall else &"small"
	var turn := number * Debris.TURNS + (age / 2 + number) % Debris.TURNS
	var t := (age + 0.5) / STONE_TICKS
	var height := (TALL_HOP if _tall else HOP) * 4.0 * t * (1.0 - t)
	spot += spot.normalized() * 12.0 * t - Vector2(0.0, height)
	_rubble.draw(_loose, _rubble.frame(clip, turn), ArtTexture.pixel(spot))
