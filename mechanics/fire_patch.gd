class_name FirePatch
extends Node2D
## Chama no chão deixada pelo rastro (mechanics/trail.gd). Fica alguns segundos,
## fere o personagem que pisa nela e some. Pular por cima ou flutuar com as
## orelhas de voo não fere. Fica com os efeitos do chão, que somem ao trocar
## de sala. O sopro da ventarola (items/hand_fan.gd) apaga na hora
## (extinguish). O fogo cresce ao nascer, diminui em três tamanhos com o tempo
## que resta e acaba em fumaça. Cada chama da trilha tem tamanho, passo e lado
## próprios.

const LIFE_TICKS := 170
const RADIUS := 13.0
const DAMAGE := 1
const SHEET := preload("res://art/fire_patch.res")
const SMOKE := preload("res://art/smoke.res")
const STAGES: Array[StringName] = [&"big", &"mid", &"small"]
## Ticks da menor chama até a maior, ao nascer.
const GROW_TICKS := 12

## Quantas chamas já nasceram, para as vizinhas não saírem iguais.
static var _born_count := 0

var _born_tick := 0
var _number := 0


func _ready() -> void:
	add_to_group("fire_patches")
	_born_tick = Clock.tick
	_born_count += 1
	_number = _born_count
	# Fraca, porque as chamas da trilha ficam umas sobre as outras.
	Lighting.add(self, 56.0, Lighting.FIRE * 0.4, 0.2)


## Apagada pelo sopro: some na hora.
func extinguish() -> void:
	if is_queued_for_deletion():
		return
	Sfx.play(&"fire_out", self)
	_go_out()


func _go_out() -> void:
	OneShot.spawn(self, SMOKE, &"rise", global_position)
	queue_free()


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	if age >= LIFE_TICKS:
		_go_out()
		return
	queue_redraw()
	var player := Player.find(get_tree())
	if not player or player.is_floating():
		return
	if player.global_position.distance_to(global_position) <= RADIUS:
		player.take_hit(DAMAGE, Vector2.ZERO, Hit.Kind.FIRE)


func _draw() -> void:
	var age := Clock.tick - _born_tick
	var smallest := STAGES.size() - 1
	var growing := smallest - age * smallest / GROW_TICKS
	var stage := maxi(age * STAGES.size() / LIFE_TICKS, growing) + _number % 2
	var frame := SHEET.frame(STAGES[mini(stage, smallest)], Clock.tick + _number * 5)
	var aside := Vector2(posmod(_number * 7, 5) - 2, posmod(_number * 3, 4) - 2)
	SHEET.draw(self, frame, ArtTexture.pixel(aside), _number % 3 == 0)
