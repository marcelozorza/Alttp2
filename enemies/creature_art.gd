class_name CreatureArt
extends Node2D
## Desenho de um inimigo ou chefe: a sombra no chão, o quadro da folha, o
## clarão de golpe, a barra de vida e as estrelas de tonto.
##
## A origem do nó é o meio dos pés no chão. Quem usa escolhe a sequência com
## play, e o resto acompanha: a barra segue o alto do desenho e a sombra fica
## no chão enquanto ele sobe.

const STAR := preload("res://art/star.res")
## Altura da barra de vida e o espaço entre ela e o desenho.
const BAR_HEIGHT := 4.0
const BAR_GAP := 5.0
const BAR_EDGE := 4.0 / 3.0
const BAR_LINE := Color("#1b1626")
const BAR_EMPTY := Color("#4a3f56")
const BAR_LOST := Color("#fff1c4")
## Quanto a barra anda por tick quando a pose muda de altura, e quanto da vida
## perdida ela apaga por tick.
const BAR_SPEED := 2.5
const BAR_DRAIN := 0.012
## Ticks de uma volta das estrelas de tonto, e o tamanho da volta.
const STAR_TURN := 60
const STAR_RADIUS := Vector2(16.0, 5.0)
## O que, no nome de uma sequência, diz que os pés ficam no chão o tempo todo.
const PLANTED: Array[String] = [
	"windup", "hit", "slam", "recover", "halt", "kneel", "stunned", "reel", "fallen"
]

## Folha com as sequências. Um chefe troca de folha com a casca.
@export var sheet: SpriteSheet
## Largura da barra de vida.
@export_range(8.0, 96.0, 1.0) var bar_width := 26.0
@export var bar_color := Color("#6fcf5f")
## Largura da sombra. Zero mede pelo desenho.
@export_range(0.0, 160.0, 1.0) var shadow_width := 0.0

## Altura acima do chão, para quem voa.
var lift := 0.0
## Tremor do aviso.
var shake := Vector2.ZERO
## Estrelas girando em volta da cabeça.
var dizzy := false
## Desligada, a barra de vida some, para quem está debaixo do chão.
var bar_shown := true
## Vida que resta, de 0 a 1.
var life := 1.0:
	set(value):
		life = clampf(value, 0.0, 1.0)
		_drawn_life = maxf(_drawn_life, life)

var _clip := &""
var _index := 0
var _flipped := false
## A altura do chão a partir deste nó, na sequência de agora.
var _foot := 0.0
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
	if shown != _clip:
		_clip = shown
		_foot = sheet.footing(_grounded_clip(look))
		Footing.plant(_body, self, _foot)
	_index = sheet.frame(shown, elapsed, left)
	_flipped = look.x < 0.0 and shown.ends_with("_side")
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


## Largura da sombra no chão.
func shadow_span() -> float:
	if shadow_width > 0.0:
		return shadow_width
	return sheet.clip_bounds(_resting_clip(Vector2.DOWN)).size.x * 0.86


## Deixa o quadro de agora cair num buraco.
func fall() -> void:
	PitFall.drop(get_parent(), sheet, _index, _flipped, position)


## A sequência que diz onde fica o chão. Vale a de andar, porque no bote e na investida
## o corpo sai dele, menos nas que têm os pés plantados.
func _grounded_clip(look: Vector2) -> StringName:
	var planted := PLANTED.any(func(part: String) -> bool: return _clip.contains(part))
	return _clip if planted and lift == 0.0 else _resting_clip(look)


func _resting_clip(look: Vector2) -> StringName:
	var walk := sheet.clip_for(&"walk", look)
	return (
		walk
		if sheet.clips.has(walk)
		else sheet.clip_for((sheet.clips.keys()[0] as String).get_slice("_", 0), look)
	)


## Põe o quadro de agora no corpo, na altura e com o tremor de agora, e a barra
## em cima.
func _show_frame() -> void:
	sheet.apply(_body, _index, _flipped)
	_body.position = ArtTexture.pixel(shake - Vector2(0.0, lift))
	_update_top()


func _update_top() -> void:
	var head := bounds().position.y
	_head = move_toward(_head, head, BAR_SPEED) if _placed else head
	# Quem volta a aparecer já traz a barra no lugar.
	_placed = bar_shown
	_drawn_life = move_toward(_drawn_life, life, BAR_DRAIN)
	var place := _head - lift - BAR_GAP - BAR_HEIGHT
	_pushed = maxf(0.0, _ceiling() - place)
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
	GroundShadow.draw(self, Vector2.ZERO, shadow_span())


func _draw_top() -> void:
	if not bar_shown:
		return
	var bar := Rect2(-bar_width / 2.0, 0.0, bar_width, BAR_HEIGHT)
	_top.draw_rect(bar.grow(BAR_EDGE), BAR_LINE)
	_top.draw_rect(bar, BAR_EMPTY)
	if _drawn_life > life:
		_top.draw_rect(Rect2(bar.position, Vector2(bar_width * _drawn_life, BAR_HEIGHT)), BAR_LOST)
	var full := Vector2(bar_width * life, BAR_HEIGHT)
	_top.draw_rect(Rect2(bar.position, full), bar_color.darkened(0.22))
	_top.draw_rect(Rect2(bar.position, full * Vector2(1.0, 0.5)), bar_color.lightened(0.18))
	if dizzy:
		_draw_stars()


## Três estrelas em volta da cabeça. As de trás ficam menores no alto da volta.
func _draw_stars() -> void:
	var center := Vector2(0.0, BAR_GAP + BAR_HEIGHT + 4.0 - _pushed)
	for index: int in 3:
		var angle := TAU * (float(Clock.tick % STAR_TURN) / STAR_TURN + index / 3.0)
		var spot := center + Vector2(cos(angle), sin(angle)) * STAR_RADIUS
		STAR.draw(_top, STAR.frame(&"spin", Clock.tick + index * 7), ArtTexture.pixel(spot))
