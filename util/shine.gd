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
## Com uma cor, escurece em pontos com ela o que está atrás dos raios, para o prêmio não se
## misturar com o que brilha na parede.
var shade := Color.TRANSPARENT

var _born_tick := 0
var _veil: Node2D


func _ready() -> void:
	_born_tick = _now()
	show_behind_parent = true
	if not _glow:
		_glow = CanvasItemMaterial.new()
		_glow.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = _glow
	if shade.a > 0.0:
		# Um nó à parte, porque este soma luz e não escurece nada.
		_veil = Node2D.new()
		_veil.show_behind_parent = true
		_veil.draw.connect(_draw_veil)
		add_child(_veil)


func _physics_process(_delta: float) -> void:
	if lasts > 0 and _now() - _born_tick >= lasts + SHEET.duration(&"fade"):
		queue_free()
		return
	queue_redraw()
	if _veil:
		_veil.queue_redraw()


func _now() -> int:
	return Engine.get_physics_frames() if on_screen else Clock.tick


func _draw_veil() -> void:
	SHEET.draw(_veil, _frame(_now() - _born_tick, "veil_"), Vector2.ZERO, false, shade)


## Quadro da idade dada: cresce, gira enquanto dura e some. O véu cresce e some com os raios.
func _frame(age: int, prefix := "") -> int:
	var grown := age - SHEET.duration(&"grow")
	if grown < 0:
		return SHEET.frame(prefix + "grow", age)
	if lasts == 0 or age < lasts:
		return SHEET.frame(prefix + "turn", grown)
	return SHEET.frame(prefix + "fade", age - lasts)


func _draw() -> void:
	var age := _now() - _born_tick
	SHEET.draw(self, _frame(age))
	if lasts > 0 and age >= lasts:
		return
	# Os que nasceram há menos tempo do que um cintilar dura.
	for number: int in range(maxi(age / TWINKLE_TICKS - 2, 0), age / TWINKLE_TICKS + 1):
		var life := age - number * TWINKLE_TICKS
		if life < TWINKLE.duration(&"pop"):
			var turn := number * 0.618 * TAU
			var far := TWINKLE_REACH * (0.6 + 0.4 * fposmod(number * 0.382, 1.0))
			var at := ArtTexture.pixel(Vector2.from_angle(turn) * far)
			TWINKLE.draw(self, TWINKLE.frame(&"pop", life), at)
