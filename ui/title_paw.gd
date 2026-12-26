class_name TitlePaw
extends Node2D
## A pata do ponteiro, de lado, que aponta a opção escolhida no menu do título. Ela para
## encostada na primeira letra, qualquer que seja o tamanho da opção, corre até a
## seguinte quando o foco muda, e balança de leve.

## A das três opções grandes tem o tamanho da letra delas, e a outra, o das pequenas.
const BIG := preload("res://art/ui_paw_big.res")
const SMALL := preload("res://art/ui_paw.res")
## Do dedo à primeira letra, e quanto a pata recua no balanço.
const GAP := 5.0
const SWAY := 2.0
const SWAY_TICKS := 60
## A letra grande fica abaixo do meio do botão, e a pata desce com ela.
const BIG_DROP := 4.0
## Parte do caminho que ela anda a cada tick.
const PACE := 0.45

var _art: Texture2D = BIG
var _stop := Vector2.ZERO
var _at := Vector2.ZERO
var _ticks := 0


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	visible = false


## Leva a pata até a opção. Na primeira vez ela já aparece lá.
func point_at(option: Button) -> void:
	var font := option.get_theme_font(&"font")
	var middle := option.get_global_rect().get_center()
	var text := Fonts.width_of(font, option.text)
	var is_big := font == Fonts.TITLE
	_art = BIG if is_big else SMALL
	var size := _art.get_size()
	var drop := BIG_DROP if is_big else 0.0
	_stop = middle - Vector2(text / 2.0 + GAP + size.x, size.y / 2.0 - drop)
	_ticks = 0
	if not visible:
		_at = _stop
		visible = true
	_place()
	queue_redraw()


func _physics_process(_delta: float) -> void:
	_ticks += 1
	_at = _at.lerp(_stop, PACE)
	_place()


func _place() -> void:
	var back := SWAY * (0.5 - 0.5 * cos(TAU * _ticks / SWAY_TICKS))
	position = ArtTexture.pixel(_at - Vector2(back, 0.0))


func _draw() -> void:
	draw_texture(_art, Vector2.ZERO)
