class_name Shine
extends Node2D
## Luz atrás de um prêmio, do que sai do baú à relíquia do chefe: raios que
## giram devagar e, em volta, um cintilar de cada vez. É só desenho.
##
## Quem o cria escolhe o lugar. Ele fica atrás de quem o criou, e soma luz ao
## que está embaixo em vez de cobrir.

const SHEET := preload("res://art/shine.res")
const TWINKLE := preload("res://art/twinkle.res")
## Ticks entre um cintilar e outro, e a que distância do centro eles nascem.
const TWINKLE_TICKS := 9
const TWINKLE_REACH := 24.0

static var _glow: CanvasItemMaterial

## Ticks acesos antes de sumir. Zero nunca some.
var lasts := 0
## Segue girando com o jogo parado, para as telas.
var on_screen := false

var _born_tick := 0


func _ready() -> void:
	_born_tick = _now()
	show_behind_parent = true
	if not _glow:
		_glow = CanvasItemMaterial.new()
		_glow.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = _glow


func _physics_process(_delta: float) -> void:
	if lasts > 0 and _now() - _born_tick >= lasts + SHEET.duration(&"fade"):
		queue_free()
	else:
		queue_redraw()


func _now() -> int:
	return Engine.get_physics_frames() if on_screen else Clock.tick


func _draw() -> void:
	var age := _now() - _born_tick
	var grown := age - SHEET.duration(&"grow")
	if grown < 0:
		SHEET.draw(self, SHEET.frame(&"grow", age))
	elif lasts == 0 or age < lasts:
		SHEET.draw(self, SHEET.frame(&"turn", grown))
	else:
		SHEET.draw(self, SHEET.frame(&"fade", age - lasts))
		return
	# Os que nasceram há menos tempo do que um cintilar dura.
	for number: int in range(maxi(age / TWINKLE_TICKS - 2, 0), age / TWINKLE_TICKS + 1):
		var life := age - number * TWINKLE_TICKS
		if life < TWINKLE.duration(&"pop"):
			var turn := number * 0.618 * TAU
			var far := TWINKLE_REACH * (0.6 + 0.4 * fposmod(number * 0.382, 1.0))
			var at := ArtTexture.pixel(Vector2.from_angle(turn) * far)
			TWINKLE.draw(self, TWINKLE.frame(&"pop", life), at)
