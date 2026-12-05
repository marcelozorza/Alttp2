class_name Shockwave
extends Node2D
## Onda de choque que corre pelo chão a partir da pancada do chefe. Só machuca
## quem está no chão: no ar, com o pulo da mola, ela passa por baixo.
##
## A onda alta, do colosso, é mais grossa e sobe mais: o pulo comum não passa
## dela, só o pulo da mola forte. É o exame da melhoria, como a onda comum é o
## exame da mola.
##
## Arte de tools/art/gba_efeitos.py: o anel é montado por peças espalhadas no
## raio, sem girar, para os pixels não borrarem. A onda comum é poeira clara;
## a alta, pedras de arenito que saltam do chão, com poeira por dentro.

const PUFFS: Array[Texture2D] = [
	preload("res://art/shockwave_puff_1.svg"),
	preload("res://art/shockwave_puff_2.svg"),
	preload("res://art/shockwave_puff_3.svg"),
]
const ROCKS: Array[Texture2D] = [
	preload("res://art/shockwave_rock_1.svg"),
	preload("res://art/shockwave_rock_2.svg"),
	preload("res://art/shockwave_rock_3.svg"),
]
const DUST: Array[Texture2D] = [preload("res://art/shockwave_dust.svg")]
## Distância entre as peças de cada anel, em pixels, medida no arco.
const PUFF_SPACING := 7.0
const ROCK_SPACING := 9.0
const DUST_SPACING := 9.0
## Ticks até as peças trocarem de desenho, para a poeira ferver.
const ART_TICKS := 4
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
## dentro, como os arcos de antes; tudo some aos poucos até o raio máximo.
func _draw() -> void:
	var alpha := 1.0 - _radius / max_radius
	if tall:
		_draw_ring(DUST, _radius - 16.0, DUST_SPACING, alpha * 0.4)
		_draw_ring(PUFFS, _radius - 6.0, PUFF_SPACING, alpha * 0.7)
		_draw_ring(ROCKS, _radius, ROCK_SPACING, alpha)
	else:
		_draw_ring(DUST, _radius - 8.0, DUST_SPACING, alpha * 0.4)
		_draw_ring(PUFFS, _radius, PUFF_SPACING, alpha)


## Espalha as peças no círculo de raio radius, em pixel inteiro, das de cima
## para as de baixo, para as da frente cobrirem as de trás.
func _draw_ring(pieces: Array[Texture2D], radius: float, spacing: float, alpha: float) -> void:
	if radius < 1.0:
		return
	var count := maxi(6, ceili(TAU * radius / spacing))
	var spots: Array[Vector2] = []
	for i: int in count:
		# Um pixel para dentro ou para fora, fixo por peça, para o anel não
		# ficar duro como um compasso.
		var wobble := float(posmod(i * 13, 3) - 1)
		spots.append((Vector2.from_angle(TAU * i / count) * (radius + wobble)).round())
	var phase := Clock.tick / ART_TICKS
	var order := range(count)
	order.sort_custom(func(a: int, b: int) -> bool: return spots[a].y < spots[b].y)
	var tint := Color(1.0, 1.0, 1.0, alpha)
	for i: int in order:
		var piece := pieces[(i * 5 + i * i / 3 + phase) % pieces.size()]
		draw_texture(piece, spots[i] - (piece.get_size() / 2.0).floor(), tint)
