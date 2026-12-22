class_name FirePatch
extends Node2D
## Chama no chão deixada pelo rastro (mechanics/trail.gd). Fica alguns segundos,
## fere o personagem que pisa nela e some. Pular por cima ou flutuar com as
## orelhas de voo não fere. Fica com os efeitos do chão, que somem ao trocar
## de sala. O sopro da ventarola (items/hand_fan.gd) apaga na hora
## (extinguish). O fogo diminui em três tamanhos com o tempo que resta.

const LIFE_TICKS := 170
const RADIUS := 13.0
const DAMAGE := 1
const SHEET := preload("res://art/fire_patch.res")
const LIGHT := Color("#ff942a")
const STAGES: Array[StringName] = [&"big", &"mid", &"small"]

var _born_tick := 0


func _ready() -> void:
	add_to_group("fire_patches")
	_born_tick = Clock.tick
	Lighting.add(self, 56.0, LIGHT, 0.2)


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


func _draw() -> void:
	var age := Clock.tick - _born_tick
	var stage := STAGES[clampi(age * STAGES.size() / LIFE_TICKS, 0, STAGES.size() - 1)]
	SHEET.draw(self, SHEET.frame(stage, Clock.tick + get_index() * 5))
