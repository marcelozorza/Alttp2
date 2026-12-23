class_name TitleArt
extends Control
## Arte da tela de título: anoitecer com a lua cheia, o Giorgino grande atrás
## do morro (a montagem que Marcelo mandou em 2026-11-13) e o logotipo. O
## Giorgino respira, pisca e mexe a orelha, as estrelas cintilam e os
## vaga-lumes passeiam pela relva. Os desenhos saem de tools/pixel/title.py.
##
## Só com o cenário, é o fundo da tela de semente.

const BACK := preload("res://art/title_back.res")
const FRONT := preload("res://art/title_front.res")
const LOGO := preload("res://art/logo.res")
const HERO := preload("res://art/title_hero.res")
const LIGHT := preload("res://art/light.res")
const HERO_AT := Vector2(320.0, 212.0)
const LOGO_AT := Vector2(100.0, 4.0)
## Ticks entre uma piscada e outra, e entre um movimento de orelha e outro.
const BLINK_EVERY := 210
const EAR_EVERY := 510
const STARS: Array[Vector2] = [
	Vector2(40.0, 30.0),
	Vector2(88.0, 82.0),
	Vector2(66.0, 128.0),
	Vector2(22.0, 96.0),
	Vector2(148.0, 116.0),
	Vector2(560.0, 24.0),
	Vector2(612.0, 48.0),
	Vector2(584.0, 104.0),
	Vector2(546.0, 142.0),
	Vector2(624.0, 134.0),
	Vector2(500.0, 112.0),
]
const STAR_COLOR := Color("fff4b8")
const FIREFLIES := 14
const FIREFLY_COLOR := Color("fbd45e")

## Sem o Giorgino e o logotipo.
var scenery_only := false

var _ticks := 0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _physics_process(_delta: float) -> void:
	_ticks += 1
	queue_redraw()


func _draw() -> void:
	draw_texture(BACK, Vector2.ZERO)
	for i: int in STARS.size():
		_draw_star(STARS[i], sin(_ticks / 34.0 + i * 2.1))
	if not scenery_only:
		HERO.draw(self, _hero_frame(), HERO_AT)
	draw_texture(FRONT, Vector2(0.0, Stage.SCREEN.y - FRONT.get_height()))
	for i: int in FIREFLIES:
		_draw_firefly(i)
	if not scenery_only:
		draw_texture(LOGO, LOGO_AT)


func _hero_frame() -> int:
	var clip := &"idle"
	var elapsed := _ticks
	if _ticks % EAR_EVERY < HERO.duration(&"ear"):
		clip = &"ear"
		elapsed = _ticks % EAR_EVERY
	elif _ticks % BLINK_EVERY < HERO.duration(&"blink"):
		clip = &"blink"
	return HERO.frame(clip, elapsed)


## Estrela em cruz, que cresce e encolhe com glow de -1 a 1.
func _draw_star(at: Vector2, glow: float) -> void:
	if glow < -0.6:
		return
	var arm := (2.0 if glow > 0.5 else 1.0) * ArtTexture.PIXEL
	var tint := Color(STAR_COLOR, 0.35 + 0.30 * (glow + 1.0))
	draw_rect(
		Rect2(at - Vector2(arm, 0.0), Vector2(2.0 * arm + ArtTexture.PIXEL, ArtTexture.PIXEL)), tint
	)
	draw_rect(
		Rect2(at - Vector2(0.0, arm), Vector2(ArtTexture.PIXEL, 2.0 * arm + ArtTexture.PIXEL)), tint
	)


## Vaga-lume: passeia devagar numa curva própria, acendendo e apagando.
func _draw_firefly(index: int) -> void:
	var glow := sin(_ticks / 40.0 + index * 1.7)
	if glow < 0.0:
		return
	var home := Vector2(
		fposmod(index * 97.0 + 30.0, Stage.SCREEN.x), 280.0 + fposmod(index * 53.0, 60.0)
	)
	var drift := Vector2(
		sin(_ticks / 150.0 + index) * 26.0, sin(_ticks / 95.0 + index * 2.3) * 12.0
	)
	var at := ArtTexture.pixel(home + drift)
	var halo := 12.0 + 6.0 * glow
	draw_texture_rect(
		LIGHT,
		Rect2(at - Vector2.ONE * halo / 2.0, Vector2.ONE * halo),
		false,
		Color(FIREFLY_COLOR, 0.35 * glow)
	)
	draw_rect(
		Rect2(at - Vector2.ONE * ArtTexture.PIXEL, Vector2.ONE * 2.0 * ArtTexture.PIXEL),
		Color(STAR_COLOR, glow)
	)
