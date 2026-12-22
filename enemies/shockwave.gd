class_name Shockwave
extends Node2D
## Onda de choque que corre pelo chão a partir da pancada do chefe. Só machuca
## quem está no chão: no ar, com o pulo da mola, ela passa por baixo.
##
## A onda alta, do colosso, é mais grossa e sobe mais: o pulo comum não passa
## dela, só o pulo da mola forte. É o exame da melhoria, como a onda comum é o
## exame da mola.
##
## O anel é montado por peças espalhadas no raio. A onda comum é poeira clara,
## e a alta, lajotas que saltam do chão, com poeira por dentro.

const DUST := preload("res://art/wave_dust.res")
const ROCK := preload("res://art/wave_rock.res")
const HAZE := preload("res://art/wave_haze.res")
## Distância entre as peças de cada anel, em pixels, medida no arco.
const DUST_SPACING := 11.0
const ROCK_SPACING := 13.0
const HAZE_SPACING := 14.0
## Altura dos pés que a onda alta exige, acima do pico do pulo comum.
const TALL_CLEARANCE := 52.0
const TALL_THICKNESS := 28.0

## Velocidade da frente da onda, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 240.0
## Raio em que a onda some, em pixels.
@export_range(32.0, 800.0, 1.0) var max_radius := 380.0
## Espessura da frente da onda, em pixels.
@export_range(4.0, 40.0, 1.0) var thickness := 16.0
## Dano em quem estiver no chão.
@export_range(1, 10, 1) var damage := 2
## Empurrão para fora, em pixels por segundo para massa 1.
@export_range(0.0, 1200.0, 10.0) var impulse := 320.0
## Altura dos pés, em pixels, a partir da qual a onda passa por baixo.
@export_range(0.0, 40.0, 1.0) var clearance := 8.0
## Ligada, a onda é alta: só o pulo da mola forte passa.
@export var tall := false

var _radius := 0.0
var _hit := false


func _ready() -> void:
	if tall:
		clearance = TALL_CLEARANCE
		thickness = TALL_THICKNESS


func _physics_process(delta: float) -> void:
	_radius += speed * Enemy.SPEED_SCALE * delta
	if _radius > max_radius:
		queue_free()
		return
	if not _hit:
		_check_player()
	queue_redraw()


func _check_player() -> void:
	var player := get_tree().get_first_node_in_group("player") as Player
	if not player or player.get_height() >= clearance:
		return
	var away := player.global_position - global_position
	if absf(away.length() - _radius) > thickness / 2.0 + 8.0:
		return
	_hit = true
	var direction := away.normalized() if away != Vector2.ZERO else Vector2.DOWN
	player.take_hit(damage, direction, Hit.Kind.SHOCKWAVE)
	player.add_impact_velocity(direction * impulse)


## A frente da onda fica no raio, com o anel de poeira miúda e fraca por
## dentro. Tudo some aos poucos até o raio máximo.
func _draw() -> void:
	var alpha := minf(1.0, 1.6 * (1.0 - _radius / max_radius))
	if tall:
		_draw_ring(HAZE, _radius - 18.0, HAZE_SPACING, alpha * 0.5)
		_draw_ring(DUST, _radius - 6.0, DUST_SPACING, alpha * 0.9)
		_draw_ring(ROCK, _radius, ROCK_SPACING, alpha)
	else:
		_draw_ring(HAZE, _radius - 10.0, HAZE_SPACING, alpha * 0.5)
		_draw_ring(DUST, _radius, DUST_SPACING, alpha)


## Espalha as peças no círculo, das de cima para as de baixo, para as da frente
## cobrirem as de trás. Começa no alto e desce pelos dois lados ao mesmo tempo.
func _draw_ring(sheet: SpriteSheet, radius: float, spacing: float, alpha: float) -> void:
	if radius < 1.0:
		return
	var count := maxi(6, ceili(TAU * radius / spacing))
	var tint := Color(Color.WHITE, alpha)
	for step: int in count:
		var side := 1 if step % 2 == 0 else -1
		var turn := side * floorf((step + 1) / 2.0) / count
		var spot := Vector2.from_angle(TAU * turn - PI / 2.0) * radius
		# Cada peça ferve no próprio passo, e metade delas espelhada.
		var index := sheet.frame(&"boil", Clock.tick + step * 7)
		sheet.draw(self, index, ArtTexture.pixel(spot), step % 4 < 2, tint)
