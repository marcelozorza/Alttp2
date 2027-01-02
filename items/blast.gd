class_name Blast
## Explosão, a mesma para a bomba, a bomba forte e o foguete da Bomba x3: atinge tudo num
## raio, empurra os corpos pela física e mostra a bola de fogo, com o clarão, o
## tremor da tela e a fuligem no chão.

const SHEET := preload("res://art/explosion.res")
const STRONG_SHEET := preload("res://art/explosion_strong.res")
const BIG_SHEET := preload("res://art/explosion_big.res")
const LIGHT := Color("#ffb45c")
const LIGHT_TICKS := 22
## O Giorgino perto da explosão é empurrado no máximo como pela bomba comum (Bomb.blast_impulse):
## o foguete da Bomba x3 o arremessava 12 casas, quicando nas paredes, e o jogava no buraco negro
## diante das muralhas de ferro.
const PLAYER_PUSH := 480.0

var radius := 52.0
var damage := 1
## Empurrão, em pixels por segundo para massa 1.
var impulse := 480.0
var kind := Hit.Kind.BLAST


func _init(
	blast_radius: float, blast_damage: int, blast_impulse: float, blast_kind: Hit.Kind
) -> void:
	radius = blast_radius
	damage = blast_damage
	impulse = blast_impulse
	kind = blast_kind


## Explode em center. source é quem explode, que não se atinge, e fallback, a
## direção do golpe em quem está exatamente em cima dela.
func strike(source: Node2D, center: Vector2, fallback := Vector2.DOWN) -> void:
	var shape := CircleShape2D.new()
	shape.radius = radius
	var probe := Probe.new(shape, center)
	if source is CollisionObject2D:
		probe.exclude = [(source as CollisionObject2D).get_rid()]
	var handled: Array[Object] = []
	for target: Object in probe.touched(source):
		if not target in handled and not PitRailing.shields(target, center):
			handled.append(target)
			_hit(target, source.global_position, fallback)
	_show(source, center)


func _hit(target: Object, from: Vector2, fallback: Vector2) -> void:
	var node := target as Node2D
	var away := node.global_position - from if node else Vector2.ZERO
	var direction := away.normalized() if away != Vector2.ZERO else fallback
	if target.has_method("take_hit"):
		target.call("take_hit", damage, direction, kind)
	var body := target as MomentumBody
	if body:
		var push := minf(impulse, PLAYER_PUSH) if body is Player else impulse
		body.add_impact_velocity(direction * push / body.mass)


func _show(source: Node2D, center: Vector2) -> void:
	var sheet := SHEET
	if kind == Hit.Kind.HEAVY_BLAST:
		sheet = BIG_SHEET
	elif kind == Hit.Kind.STRONG_BLAST:
		sheet = STRONG_SHEET
	OneShot.spawn(source, sheet, &"boom", center)
	Lighting.burst(center, radius * 4.0, LIGHT, LIGHT_TICKS)
	Shake.start(source, radius / 20.0)
	Scars.burn(source, center, kind)
