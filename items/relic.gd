class_name Relic
extends Area2D
## Relíquia do fim do capítulo. Salta de dentro do último estouro do chefe até
## o meio da sala, ou até onde a tela a mostra (Chapter._relic_spot), e tocar
## nela ali conclui o capítulo.

signal collected

const SHEET := preload("res://art/relic.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT := Color("#fff1c4")
## Meio da relíquia, que flutua acima do chão.
const CENTER := Vector2(0.0, -32.0)
## Altura dos pés dela em repouso, e a de onde ela sai no corpo do chefe.
const REST_HEIGHT := 14.0
## O que ela ocupa em volta do lugar em que flutua, da sombra ao alto dela, com folga.
const SPACE := Rect2(-28.0, -72.0, 56.0, 84.0)
const LEAP_START := 34.0
## Ticks do salto, a altura dele e de quantos em quantos ticks ela solta um
## brilho no caminho.
const LEAP_TICKS := 32
const LEAP_HEIGHT := 78.0
const TRAIL_TICKS := 3
## Ticks do estouro do chefe antes de ela sair.
const BURST_TICKS := 3

var _collected := false
var _landed := false
var _shine: Shine
## Chão de onde ela salta, em pontos do mundo, e o tick do salto.
var _from := Vector2.ZERO
var _leap_tick := 0


## Diz de onde ela salta: o chão do chefe que acabou de cair.
func leap_from(at: Vector2) -> void:
	_from = at
	_leap_tick = Clock.tick + BossFall.LAST_BLAST + BURST_TICKS


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 22.0
	shape.shape = circle
	add_child(shape)
	body_entered.connect(_on_body_entered)
	# No ar ela não se pega, e passa por cima da nuvem do estouro.
	monitoring = false
	z_as_relative = false
	z_index = 51


func _physics_process(_delta: float) -> void:
	queue_redraw()
	if _landed:
		return
	var age := Clock.tick - _leap_tick
	if age >= LEAP_TICKS:
		_land()
	elif age > 0 and age % TRAIL_TICKS == 0:
		var at := _ground(age) - Vector2(0.0, _height(age)) + CENTER + Vector2(0.0, REST_HEIGHT)
		OneShot.spawn(self, TWINKLE, &"pop", global_position + at)


## Chega ao lugar: acende e já pode ser tocada.
func _land() -> void:
	_landed = true
	monitoring = true
	z_as_relative = true
	z_index = 0
	Lighting.add(self, 150.0, LIGHT, 0.06)
	Lighting.flash(global_position, LIGHT)
	_shine = Shine.new()
	_shine.position = CENTER
	add_child(_shine)


## Caído, ele não a leva: a tela de derrota já vem vindo. A do chão some, porque a tela de
## fim (ui/end_screen.gd) desenha a que ele ergue, e a luz dela fica.
func _on_body_entered(body: Node2D) -> void:
	var player := body as Player
	if _collected or not player or player.is_dead():
		return
	_collected = true
	_shine.hide()
	queue_redraw()
	Sfx.play(&"relic")
	collected.emit()


## Chão embaixo dela, a partir do lugar de repouso, depois de tantos ticks do
## salto.
func _ground(age: int) -> Vector2:
	var flown := clampf(float(age) / LEAP_TICKS, 0.0, 1.0)
	return (_from - global_position) * (1.0 - flown)


func _height(age: int) -> float:
	var flown := clampf(float(age) / LEAP_TICKS, 0.0, 1.0)
	var arc := 4.0 * flown * (1.0 - flown)
	return lerpf(LEAP_START, REST_HEIGHT, flown) + LEAP_HEIGHT * arc


func _draw() -> void:
	var age := Clock.tick - _leap_tick
	if age < 0 or _collected:
		return
	var ground := _ground(age)
	# Flutua só depois de chegar.
	var bob := sin(maxi(age - LEAP_TICKS, 0) * 0.08) * 4.0
	GroundShadow.draw(self, ArtTexture.pixel(ground), 42.0)
	var at := ground - Vector2(0.0, _height(age) - bob)
	var index := SHEET.frame(&"turn", Clock.tick)
	Footing.paint(self, SHEET, index, ArtTexture.pixel(at), false, ground.y)
