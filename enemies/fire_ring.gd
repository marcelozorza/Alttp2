class_name FireRing
extends Node2D
## O desenho do anel de fogo do espantalho: um fogo só, com o corpo da parede de fogo
## (util/fire.gdshaderinc), que dá a volta nele. Este nó é a metade de trás, e front, a da
## frente, para o corpo dele ficar no meio das duas. Quando o anel queima, apaga e volta, quem
## decide é o espantalho (enemies/scarecrow.gd).

const LOOK := preload("res://enemies/fire_ring.tres")
const SMOKE := preload("res://art/smoke.res")
## Quanto o desenho passa dos raios, em pixels do mundo: dos lados, as línguas que o vento
## deita, e em cima, elas e as fagulhas.
const SPILL := Vector4(40.0, 52.0, 40.0, 6.0)
## De quantos em quantos ticks o fogo muda, como o das tochas.
const PACE := 4
## Quanto as línguas dobram com o sopro, e em que velocidade o fogo de quem corre deita tanto
## quanto sobe, em pixels por segundo.
const BLOWN_BEND := 0.6
const FLAT_OUT := 320.0
## Quanto a dobra muda por tick, e os ticks em que o anel que o vento largou se fecha.
const BEND_SPEED := 0.12
const RECOVERY := 14
## Com que pressa acaba o pulo que o fogo dá quando a volta se fecha, em voltas.
const SURGE := 3.0
## Nuvens de fumaça do anel que apaga, e os ticks em que elas saem, do lado do vento ao outro.
const PUFFS := 14
const PUFF_TICKS := 16

## A metade da frente. Quem usa a põe por cima do corpo.
var front := Node2D.new()

var _radius: Vector2
## Para onde vai o sopro, quanto da volta ele já abriu e quanto as línguas dobram.
var _blown := Vector2.ZERO
var _opened := 0.0
var _bend := Vector2.ZERO


func _init(radius: Vector2) -> void:
	_radius = radius
	dress(self, -1.0, radius)
	dress(front, 1.0, radius)


## Faz de um nó o desenho de uma metade do anel ou, com side zero, dele inteiro em brasa.
static func dress(node: Node2D, side: float, radius: Vector2) -> void:
	node.material = LOOK
	node.set_instance_shader_parameter(&"side", side)
	node.set_instance_shader_parameter(&"radius", radius * ArtTexture.DENSITY)
	var area := Rect2(-radius, radius * 2.0)
	area = area.grow_individual(SPILL.x, SPILL.y, SPILL.z, SPILL.w)
	node.draw.connect(node.draw_rect.bind(area, Color.WHITE))


## O anel pega fogo pelo lado de from, e a volta fecha no oposto.
func kindle(from: Vector2) -> void:
	_opened = 0.0
	_bend = Vector2.ZERO
	_set_both(&"kindled", from.normalized())
	_show(0.0)
	visible = true
	front.visible = true


## Para onde vai o sopro da ventarola.
func blow(direction: Vector2) -> void:
	_blown = direction
	_set_both(&"blown", direction)


## O fogo deste tick. growth é quanto da volta ele já correu, e passa de 1 depois que ela
## fecha. share é quanto do sopro já veio, e velocity, a de quem o anel cerca.
func burn(growth: float, share: float, velocity: Vector2) -> void:
	_opened = maxf(share, _opened - 1.0 / RECOVERY)
	var bend := _blown * share * BLOWN_BEND - velocity / FLAT_OUT
	_bend = _bend.move_toward(bend, BEND_SPEED)
	if Clock.tick % PACE == 0:
		_show(growth)


## O anel apaga. No chão ficam as brasas, e a fumaça sai primeiro do lado de onde veio o vento.
func go_out() -> void:
	visible = false
	front.visible = false
	Embers.leave(self, _radius)
	for i: int in PUFFS:
		var way := Vector2.from_angle(TAU * i / PUFFS)
		var wait := roundi((1.0 + way.dot(_blown)) / 2.0 * PUFF_TICKS)
		OneShot.spawn(self, SMOKE, &"rise", global_position + way * _radius, true, wait)


func _show(growth: float) -> void:
	_set_both(&"seconds", Clock.tick / 60.0)
	_set_both(&"caught", clampf(growth, 0.0, 1.0))
	_set_both(&"surge", clampf(1.0 - (growth - 1.0) * SURGE, 0.0, 1.0) if growth >= 1.0 else 0.0)
	_set_both(&"opened", _opened)
	_set_both(&"wind", _bend)


func _set_both(parameter: StringName, value: Variant) -> void:
	set_instance_shader_parameter(parameter, value)
	front.set_instance_shader_parameter(parameter, value)


## O que fica onde o anel apagou: brasas que esfriam, em cima do chão queimado, que some.
class Embers:
	extends Node2D

	## Ticks que ele dura, e os do fim em que o queimado some, em tantos degraus.
	const TICKS := 120
	const FADE := 60
	const STEPS := 4.0
	const SOOT := 0.55

	var _born := Clock.tick
	var _soot := Color.BLACK

	static func leave(ring: Node2D, radius: Vector2) -> void:
		var embers := Embers.new()
		embers._soot = Chapter.theme_under(ring, ring.global_position).colors[Scars.DARK]
		FireRing.dress(embers, 0.0, radius)
		embers.set_instance_shader_parameter(&"blown", Vector2.DOWN)
		embers.set_instance_shader_parameter(&"opened", 1.0)
		FloorEffects.of(ring).add_child(embers)
		embers.global_position = ring.global_position
		embers._cool()

	func _physics_process(_delta: float) -> void:
		_cool()

	func _cool() -> void:
		var age := Clock.tick - _born
		if age >= TICKS:
			queue_free()
			return
		var left := ceilf(clampf(float(TICKS - age) / FADE, 0.0, 1.0) * STEPS) / STEPS
		set_instance_shader_parameter(&"seconds", (Clock.tick - Clock.tick % PACE) / 60.0)
		set_instance_shader_parameter(&"spent", age / 60.0)
		set_instance_shader_parameter(&"soot", Color(_soot, left * SOOT))
