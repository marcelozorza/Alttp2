class_name FirePatch
extends Node2D
## Chama no chão deixada pelo rastro (mechanics/trail.gd). Fica alguns segundos,
## fere o personagem que pisa nela e some. Pular por cima ou flutuar com as
## orelhas de voo não fere. Fica com os efeitos do chão, que somem ao trocar
## de sala. O sopro da ventarola (items/hand_fan.gd) apaga na hora
## (extinguish). Arte de tools/art/gba_efeitos.py: o disco de brasas com as
## línguas de fogo, que encolhe em quatro tamanhos com o tempo que resta e
## pisca entre dois quadros.

const LIFE_TICKS := 170
const RADIUS := 13.0
const DAMAGE := 1
## Raio do disco de brasas de cada tamanho do desenho, do maior ao menor.
const ART_RADII: Array[float] = [13.0, 11.0, 9.0, 7.0]
## Quadros de cada tamanho, na ordem de ART_RADII.
const ART: Array[Array] = [
	[preload("res://art/fire_patch_13_1.svg"), preload("res://art/fire_patch_13_2.svg")],
	[preload("res://art/fire_patch_11_1.svg"), preload("res://art/fire_patch_11_2.svg")],
	[preload("res://art/fire_patch_9_1.svg"), preload("res://art/fire_patch_9_2.svg")],
	[preload("res://art/fire_patch_7_1.svg"), preload("res://art/fire_patch_7_2.svg")],
]
## Pixel do desenho que fica na origem: o centro do disco de brasas.
const ART_CENTER := Vector2(14.0, 22.0)

var _born_tick := 0


func _ready() -> void:
	add_to_group("fire_patches")
	_born_tick = Clock.tick


## Apagada pelo sopro: some na hora.
func extinguish() -> void:
	if is_queued_for_deletion():
		return
	Sfx.play(&"fire_out")
	queue_free()


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	if age >= LIFE_TICKS:
		queue_free()
		return
	queue_redraw()
	var player := get_tree().get_first_node_in_group("player") as Player
	if not player or player.is_floating():
		return
	if player.global_position.distance_to(global_position) <= RADIUS:
		player.take_hit(DAMAGE, Vector2.ZERO, Hit.Kind.FIRE)


## O disco encolhe da área inteira até a metade, como o tempo que resta, no
## tamanho de desenho mais próximo, e pisca a cada 4 ticks.
func _draw() -> void:
	var left := 1.0 - float(Clock.tick - _born_tick) / LIFE_TICKS
	var radius := RADIUS * (0.5 + 0.5 * left)
	var size := 0
	for i: int in ART_RADII.size():
		if absf(ART_RADII[i] - radius) < absf(ART_RADII[size] - radius):
			size = i
	var frame := 0 if posmod(Clock.tick, 8) < 4 else 1
	draw_texture(ART[size][frame] as Texture2D, -ART_CENTER)
