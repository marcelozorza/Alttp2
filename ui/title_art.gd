class_name TitleArt
extends Vista
## Arte da tela de título: anoitecer com a lua cheia, o Giorgino grande atrás
## do morro (a montagem que Marcelo mandou em 2026-11-13) e o logotipo. O
## Giorgino respira, pisca e mexe a orelha, as estrelas cintilam, os vaga-lumes
## passeiam pela relva e um brilho corre pelo logotipo.
##
## Só com o cenário, é o fundo da tela de semente.

const HERO_AT := Vector2(320.0, 212.0)
const LOGO_AT := Vector2(100.0, 4.0)
## Ticks entre uma piscada e outra, e entre um movimento de orelha e outro. São
## múltiplos da respiração, que é a sequência idle, para um desenho emendar no
## outro.
const BLINK_EVERY := 216
const EAR_EVERY := 540
## Coluna da lua.
const MOON := 320.0
const GROVE: Dictionary[StringName, Vector2] = {
	&"fir_a": Vector2(142.0, 312.0),
	&"fir_b": Vector2(494.0, 316.0),
	&"bush_a": Vector2(460.0, 324.0),
	&"bush_e": Vector2(174.0, 324.0),
	&"oak": Vector2(558.0, 324.0),
	&"bush_b": Vector2(520.0, 338.0),
	&"fir_c": Vector2(618.0, 340.0),
	&"oak_big": Vector2(56.0, 346.0),
	&"bush_d": Vector2(600.0, 360.0),
	&"bush_c": Vector2(20.0, 364.0),
}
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
const LIGHT := preload("res://art/light.res")
const FIREFLIES := 14
const FIREFLY_COLOR := Color("fbd45e")
## O brilho do logotipo: de quantos em quantos ticks ele passa, quanto anda por
## tick e quanto já andou ao abrir a tela, em pixels de arte.
const GLEAM_EVERY := 480
const GLEAM_SPEED := 16.0
const GLEAM_START := -900.0

var _hero: SpriteSheet
var _gleam: ShaderMaterial


func _init(scenery_only := false) -> void:
	super()
	_add_still(load("res://art/title_sky.res") as Texture2D)
	_add_canvas(_draw_stars)
	_add_clouds(load("res://art/title_cloud_tones.res") as Texture2D, MOON)
	_add_still(load("res://art/title_far.res") as Texture2D, FAR_TOP)
	if not scenery_only:
		_hero = load("res://art/title_hero.res") as SpriteSheet
		_add_canvas(_draw_hero)
	_add_still(load("res://art/title_hill.res") as Texture2D, HILL_TOP)
	_add_grove(load("res://art/title_trees.res") as SpriteSheet, GROVE)
	_add_canvas(_draw_fireflies)
	if not scenery_only:
		var logo := _add_still(load("res://art/logo.res") as Texture2D)
		logo.position = LOGO_AT
		_gleam = ShaderMaterial.new()
		_gleam.shader = preload("res://ui/gleam.gdshader")
		logo.material = _gleam


func _physics_process(delta: float) -> void:
	super(delta)
	if _gleam:
		var gone := GLEAM_START + _ticks % GLEAM_EVERY * GLEAM_SPEED
		_gleam.set_shader_parameter(&"at", gone)


func _draw_hero(canvas: Node2D) -> void:
	var clip := &"idle"
	var elapsed := _ticks
	if _ticks % EAR_EVERY < _hero.duration(&"ear"):
		clip = &"ear"
		elapsed = _ticks % EAR_EVERY
	elif _ticks % BLINK_EVERY < _hero.duration(&"blink"):
		clip = &"blink"
		elapsed = _ticks % BLINK_EVERY
	_hero.draw(canvas, _hero.frame(clip, elapsed), HERO_AT)


## Estrelas em cruz, que crescem e encolhem cada uma no seu tempo.
func _draw_stars(canvas: Node2D) -> void:
	for i: int in STARS.size():
		var glow := sin(_ticks / 34.0 + i * 2.1)
		if glow < -0.6:
			continue
		var arm := (2.0 if glow > 0.5 else 1.0) * ArtTexture.PIXEL
		var long := 2.0 * arm + ArtTexture.PIXEL
		var tint := Color(STAR_COLOR, 0.35 + 0.30 * (glow + 1.0))
		var at := STARS[i]
		canvas.draw_rect(Rect2(at.x - arm, at.y, long, ArtTexture.PIXEL), tint)
		canvas.draw_rect(Rect2(at.x, at.y - arm, ArtTexture.PIXEL, long), tint)


## Vaga-lumes: passeiam devagar, cada um numa curva própria, acendendo e
## apagando.
func _draw_fireflies(canvas: Node2D) -> void:
	for i: int in FIREFLIES:
		var glow := sin(_ticks / 40.0 + i * 1.7)
		if glow < 0.0:
			continue
		var home := Vector2(
			fposmod(i * 97.0 + 30.0, Stage.SCREEN.x), 280.0 + fposmod(i * 53.0, 60.0)
		)
		var drift := Vector2(sin(_ticks / 150.0 + i) * 26.0, sin(_ticks / 95.0 + i * 2.3) * 12.0)
		var at := ArtTexture.pixel(home + drift)
		var halo := Vector2.ONE * (12.0 + 6.0 * glow)
		canvas.draw_texture_rect(
			LIGHT, Rect2(at - halo / 2.0, halo), false, Color(FIREFLY_COLOR, 0.35 * glow)
		)
		var core := Vector2.ONE * ArtTexture.PIXEL
		canvas.draw_rect(Rect2(at - core, 2.0 * core), Color(STAR_COLOR, glow))
