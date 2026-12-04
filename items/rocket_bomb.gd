class_name RocketBomb
extends Node2D
## Bomba voadora da bazuca (coleira de fusão, chama + bomba, decisão de
## 2026-12-04). Voa reta na direção da frente, como a bola de fogo, com um
## rastro de fogo, e explode no impacto com algo sólido ou ao fim do alcance,
## 8 casas.
##
## A explosão é pesada (Hit.Kind.HEAVY_BLAST): raio de 2 casas, 4 vezes o
## dano da bomba nos inimigos, empurrão forte, abre tudo o que a bomba e a
## bomba forte abrem e é a única coisa que abre a muralha de ferro
## (obstacles/iron_wall.gd). O Giorgino perto da explosão perde o mesmo que
## na bomba. O desenho é a explosão da bomba ampliada: o projeto não tem
## tremor de tela.
##
## A posição é a do chão. O desenho fica um pouco acima, com a sombra embaixo.

const FRAMES: Array[Texture2D] = [
	preload("res://art/rocket_bomb_1.svg"),
	preload("res://art/rocket_bomb_2.svg"),
]
const FRAME_TICKS := 3
const SHADOW_COLOR := Color(0.0, 0.0, 0.0, 0.35)
## Altura do desenho acima do chão, em pixels.
const DRAW_HEIGHT := 12.0
## Lado dos quadros da explosão ampliada: o desenho da bomba (112 px para
## 52 px de raio) na escala do raio da bazuca.
const BLAST_FRAME_SIZE := Bomb.BLAST_FRAME_SIZE * 64.0 / 52.0
const BLAST_TINT := Color(1.0, 0.85, 0.7, 1.0)

## Velocidade, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 360.0
## Distância máxima, em pixels: 8 casas.
@export_range(16.0, 640.0, 1.0) var max_distance := 8.0 * ChapterMap.TILE
## Raio da explosão, em pixels: 2 casas.
@export_range(8.0, 160.0, 1.0) var blast_radius := 2.0 * ChapterMap.TILE
## Dano antes do multiplicador do alvo. A explosão pesada vale 4 vezes a
## explosão comum (Hit.factor).
@export_range(1, 10, 1) var damage := 1
## Empurrão, em pixels por segundo para massa 1: o dobro da bomba.
@export_range(0.0, 2400.0, 10.0) var blast_impulse := 960.0

var direction := Vector2.RIGHT
var shooter: CollisionObject2D

var _traveled := 0.0
var _blast_tick := -1
var _shape := RectangleShape2D.new()
var _blast_shape := CircleShape2D.new()


func _ready() -> void:
	add_to_group("rockets")
	_shape.size = Vector2(12.0, 12.0)


func _physics_process(delta: float) -> void:
	queue_redraw()
	if _blast_tick >= 0:
		if Clock.tick - _blast_tick >= Bomb.BLAST_TICKS:
			queue_free()
		return
	if _touches_something() or _traveled >= max_distance:
		_explode()
		return
	var step := direction * speed * delta
	position += step
	_traveled += step.length()


## Diz se algo sólido, parede, bloqueio, bomba ou inimigo, toca a bomba.
func _touches_something() -> bool:
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _shape
	query.transform = Transform2D(0.0, global_position)
	query.collision_mask = Layers.SCENERY | Layers.ENEMY
	if is_instance_valid(shooter):
		var excluded: Array[RID] = [shooter.get_rid()]
		query.exclude = excluded
	return not get_world_2d().direct_space_state.intersect_shape(query, 1).is_empty()


func _explode() -> void:
	_blast_tick = Clock.tick
	remove_from_group("rockets")
	Sfx.play(&"big_explosion")
	_blast_shape.radius = blast_radius
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _blast_shape
	query.transform = Transform2D(0.0, global_position)
	var handled: Array[Object] = []
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 64):
		var target: Object = result["collider"]
		if target in handled:
			continue
		handled.append(target)
		var target_node := target as Node2D
		var away := (target_node.global_position - global_position) if target_node else Vector2.ZERO
		var push := away.normalized() if away != Vector2.ZERO else direction
		if target.has_method("take_hit"):
			target.call("take_hit", damage, push, Hit.Kind.HEAVY_BLAST)
		var body := target as MomentumBody
		if body:
			body.add_impact_velocity(push * blast_impulse / body.mass)


func _draw() -> void:
	if _blast_tick >= 0:
		var elapsed := Clock.tick - _blast_tick
		var frame := mini(elapsed / Bomb.BLAST_FRAME_TICKS, Bomb.BLAST_FRAMES.size() - 1)
		var side := BLAST_FRAME_SIZE
		var rect := Rect2(Vector2(-side, -side - 16.0) / 2.0, Vector2(side, side))
		draw_texture_rect(Bomb.BLAST_FRAMES[frame], rect, false, BLAST_TINT)
		return
	draw_rect(Rect2(Vector2(-6.0, -2.0), Vector2(12.0, 4.0)), SHADOW_COLOR)
	draw_set_transform(Vector2(0.0, -DRAW_HEIGHT), direction.angle())
	var texture := FRAMES[posmod(Clock.tick / FRAME_TICKS, FRAMES.size())]
	# A bomba fica na ponta e o rastro de fogo atrás, para a esquerda.
	var size := texture.get_size()
	draw_texture(texture, Vector2(-size.x + 8.0, -size.y / 2.0).floor())
	draw_set_transform(Vector2.ZERO)
