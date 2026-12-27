class_name CreatureArt
extends Node2D
## Desenho de um inimigo ou chefe: a sombra no chão, o quadro da folha, o
## clarão de golpe, a barra de vida e as estrelas de tonto.
##
## A origem do nó é o meio dos pés no chão. Quem usa escolhe a sequência com
## play, e o resto acompanha: a barra segue o alto do desenho e a sombra fica
## no chão enquanto ele sobe.

const STAR := preload("res://art/star.res")
## Espaço entre a barra de vida e o desenho.
const BAR_GAP := 5.0
## Quanto a barra anda por tick quando a pose muda de altura, e quanto da vida
## perdida ela apaga por tick.
const BAR_SPEED := 2.5
const BAR_DRAIN := 0.012
## Ticks de uma volta das estrelas de tonto, e o tamanho da volta.
const STAR_TURN := 60
const STAR_RADIUS := Vector2(16.0, 5.0)
## O que, no nome de uma sequência, diz que os pés ficam no chão o tempo todo.
const PLANTED: Array[String] = [
	"windup", "hit", "slam", "recover", "halt", "kneel", "reel", "fallen", "rest"
]
## Largura da sombra presa pela origem em relação à do corpo parado.
const SHADOW_SHARE := 0.86

## Folha com as sequências. Um chefe troca de folha com a casca.
@export var sheet: SpriteSheet
## Largura da barra de vida.
@export_range(8.0, 96.0, 1.0) var bar_width := 26.0
@export var bar_color := Color("#6fcf5f")
## A sombra tem o meio na origem, e não debaixo dos pés: vale para quem voa, para o
## espantalho, que se apoia numa vara, e para o gorila, que se apoia nos punhos.
@export var shadow_at_origin := false
## Anda aos pulos: o chão é o da pose de cansaço, porque andando o corpo todo sai dele.
@export var hops := false
## Quanto da cabeça a barra pode cobrir, em quem está colado no alto da tela, antes de cortar
## a cara. Daí ela vai para baixo dos pés. Zero para quem não precisa disso.
@export_range(0.0, 60.0, 1.0) var brow := 0.0

## Altura acima do chão, para quem voa.
var lift := 0.0
## Tremor do aviso.
var shake := Vector2.ZERO
## Estrelas girando em volta da cabeça.
var dizzy := false
## Desligada, a barra de vida some, para quem está debaixo do chão.
var bar_shown := true
## Onde a sombra é desenhada no lugar deste nó, para quem a quer embaixo dos efeitos do chão.
var shadow_layer: Node2D:
	set(value):
		if shadow_layer != value:
			shadow_layer = value
			queue_redraw()
## Vida que resta, de 0 a 1.
var life := 1.0:
	set(value):
		life = clampf(value, 0.0, 1.0)
		_drawn_life = maxf(_drawn_life, life)

var _clip := &""
var _index := 0
var _flipped := false
## A altura do chão a partir deste nó, na sequência de agora, e o lugar da sombra.
var _foot := 0.0
## O alto da cabeça de quem está de pé, a partir deste nó.
var _crown := 0.0
var _shadow := Rect2()
var _drawn_life := 1.0
## Alto do desenho, sem contar a altura do salto, que a barra acompanha na hora.
var _head := 0.0
var _placed := false
## Quanto a barra desceu para não ficar atrás do HUD.
var _pushed := 0.0
## O que a barra mostrava no último desenho dela.
var _top_shown: Array = []
var _body := Sprite2D.new()
var _top := Node2D.new()


func _ready() -> void:
	_body.material = Lighting.BODY
	add_child(_body)
	# A barra é interface: fica por cima da luz da sala, com a cor dela mesma.
	_top.z_index = Lighting.LAYER + 1
	_top.draw.connect(_draw_top)
	add_child(_top)
	play(&"idle", Vector2.DOWN, 0)


## Mostra o quadro da sequência depois de tantos ticks dela, a left ticks do
## fim. Sem a sequência na folha, vale a de andar ou a primeira, parada.
func play(clip: StringName, look: Vector2, elapsed: int, left := SpriteSheet.ENDLESS) -> void:
	var shown := sheet.clip_for(clip, look)
	if not sheet.clips.has(shown):
		shown = _resting_clip(look)
		elapsed = 0
	var flipped := look.x < 0.0 and shown.ends_with("_side")
	if shown != _clip or flipped != _flipped:
		_clip = shown
		_flipped = flipped
		_foot = sheet.footing(_grounded_clip(look))
		_crown = sheet.clip_bounds(_resting_clip(look)).position.y
		Footing.plant(_body, self, _foot)
		_lay_shadow(look)
	_index = sheet.frame(shown, elapsed, left)
	_show_frame()


## Cobre o desenho com uma cor. A transparência dela é a força.
func flash(color: Color) -> void:
	_body.set_instance_shader_parameter(&"flash", color)


## Parte pintada da sequência de agora, a partir deste nó, sem a altura.
func bounds() -> Rect2:
	return sheet.clip_bounds(_clip, _flipped)


## Lugar da parte pintada no mundo, já na altura em que ela está.
func painted_area() -> Rect2:
	var rect := bounds()
	rect.position += global_position - Vector2(0.0, lift)
	return rect


## Altura do alto do desenho acima do chão. É de onde sai o que ele joga.
func top_height() -> float:
	return lift - bounds().position.y


## Repõe a barra cheia no lugar, sem animação.
func settle() -> void:
	_drawn_life = life
	_placed = false
	dizzy = false
	flash(Hit.NO_FLASH)
	queue_redraw()


## Deixa o quadro de agora cair num buraco.
func fall() -> void:
	PitFall.drop(get_parent(), sheet, _index, _flipped, position)


## A sequência que diz onde fica o chão. Vale a de andar, porque no bote e na investida
## o corpo sai dele, menos nas que têm os pés plantados.
func _grounded_clip(look: Vector2) -> StringName:
	var planted := PLANTED.any(func(part: String) -> bool: return _clip.contains(part))
	if planted and lift == 0.0:
		return _clip
	return sheet.clip_for(&"recover", look) if hops else _resting_clip(look)


func _resting_clip(look: Vector2) -> StringName:
	var walk := sheet.clip_for(&"walk", look)
	return (
		walk
		if sheet.clips.has(walk)
		else sheet.clip_for((sheet.clips.keys()[0] as String).get_slice("_", 0), look)
	)


## Põe a sombra no chão. Ela vai até o meio do caminho entre onde ele pisa e a beira do
## corpo parado, de cada lado: a cabeça de um cachorro passa das patas.
func _lay_shadow(look: Vector2) -> void:
	var place := Rect2()
	if shadow_at_origin:
		var body := sheet.clip_bounds(_resting_clip(Vector2.DOWN))
		place = GroundShadow.around(Vector2.ZERO, body.size.x * SHADOW_SHARE)
	else:
		var clip := _resting_clip(look)
		var body := sheet.clip_bounds(clip, _flipped)
		var feet := sheet.stance(clip, _flipped)
		var left := (body.position.x + feet.x) / 2.0
		var right := (body.end.x + feet.y) / 2.0
		place = GroundShadow.under(Vector2((left + right) / 2.0, _foot), right - left)
	if place != _shadow:
		_shadow = place
		queue_redraw()


## Põe o quadro de agora no corpo, na altura e com o tremor de agora, e a barra
## em cima.
func _show_frame() -> void:
	sheet.apply(_body, _index, _flipped)
	_body.position = ArtTexture.pixel(shake - Vector2(0.0, lift))
	_update_top()
	if lift > 0.0:
		# Quem voa passa do piso ao céu aberto, onde a sombra some (GroundShadow).
		(shadow_layer if is_instance_valid(shadow_layer) else self).queue_redraw()


func _update_top() -> void:
	# Na passagem de uma pose para outra, o quadro pode ser mais alto que a sequência.
	var head := minf(bounds().position.y, sheet.bounds(_index).position.y)
	_head = move_toward(_head, head, BAR_SPEED) if _placed else head
	# Quem volta a aparecer já traz a barra no lugar.
	_placed = bar_shown
	_drawn_life = move_toward(_drawn_life, life, BAR_DRAIN)
	var place := _head - lift - BAR_GAP - Gauge.HEIGHT
	var ceiling := _ceiling()
	_pushed = maxf(0.0, ceiling - place)
	if brow > 0.0 and ceiling + Gauge.HEIGHT > _crown - lift + brow:
		_pushed = _foot - lift + BAR_GAP - place
	_top.position = ArtTexture.pixel(Vector2(0.0, place + _pushed))
	# Parada, a barra fica como está. As estrelas giram o tempo todo.
	var shown := [bar_shown, dizzy, life, _drawn_life]
	if dizzy or shown != _top_shown:
		_top_shown = shown
		_top.queue_redraw()


## Até onde a barra sobe, a partir deste nó. O HUD cobre o alto da tela, e quem tem a
## cabeça atrás dele mostra a vida logo abaixo. Quem está todo fora da tela, não.
func _ceiling() -> float:
	var top := CameraFollow.ceiling(self) + BAR_GAP - global_position.y
	return top if top < -lift else -INF


## Só a sombra, que fica no chão com o tamanho de sempre enquanto o corpo sobe.
func _draw() -> void:
	if not is_instance_valid(shadow_layer):
		draw_shadow(self)


func draw_shadow(canvas: CanvasItem) -> void:
	GroundShadow.lay(canvas, _shadow)


func _draw_top() -> void:
	if not bar_shown:
		return
	Gauge.draw(_top, bar_width, life, bar_color, _drawn_life)
	if dizzy:
		_draw_stars()


## Três estrelas em volta da cabeça. As de trás ficam menores no alto da volta.
func _draw_stars() -> void:
	var center := Vector2(0.0, BAR_GAP + Gauge.HEIGHT + 4.0 - _pushed)
	for index: int in 3:
		var angle := TAU * (float(Clock.tick % STAR_TURN) / STAR_TURN + index / 3.0)
		var spot := center + Vector2(cos(angle), sin(angle)) * STAR_RADIUS
		STAR.draw(_top, STAR.frame(&"spin", Clock.tick + index * 7), ArtTexture.pixel(spot))
