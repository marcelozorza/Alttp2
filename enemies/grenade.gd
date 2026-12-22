class_name Grenade
extends Node2D
## O que um inimigo joga de longe. Voa em arco até o centro de uma casa e
## estoura numa área em volta dela. A área aparece no chão assim que a coisa
## sai da mão, e um quadrado cresce dentro dela até o estouro, como aviso.
## Quem estiver com os pés na área no estouro sofre o efeito. Só afeta o
## personagem e não empurra.
##
## A bola de gosma (grenade.tscn) pega três por três casas e trava a espada. A
## poça que fica é só desenho: o efeito acontece todo no estouro. O coco do
## macaco (rock.tscn) cai numa casa só e machuca.

## Ticks em que os restos ficam no chão, e quantos deles são de sumir.
const REMAINS_TICKS := 90
const REMAINS_FADE_TICKS := 30

## Segundos no ar, da mão até o chão. É o tempo para sair da área.
@export_range(0.1, 2.0, 0.05) var flight_time := 0.7
## Lado da área do estouro, em casas.
@export_range(1, 7, 1) var area_tiles := 3
## Altura extra do arco, em pixels, além da altura da mão.
@export_range(0.0, 128.0, 1.0) var arc_height := 40.0
## Segundos com a espada travada para quem estiver na área. Zero não trava.
@export_range(0.0, 10.0, 0.5) var sword_lock_time := 3.0
## Dano em quem estiver na área. Zero não machuca.
@export_range(0, 10, 1) var damage := 0

@export_group("Desenho")
## O que voa (sequência fly), o aviso da área (aim) e o estouro (burst).
@export var ball: SpriteSheet
@export var aim: SpriteSheet
@export var burst: SpriteSheet
## O que fica no chão depois do estouro. Vazio, nada fica.
@export var remains: Texture2D

var _from := Vector2.ZERO
var _from_height := 0.0
var _launch_tick := 0
var _burst_tick := -1
var _air := Node2D.new()


func _ready() -> void:
	_air.z_index = 1
	_air.draw.connect(_draw_air)
	add_child(_air)


## Lança a granada. Ela sai de from, os pés de quem joga, à altura from_height,
## e cai no centro da casa de target. Chamar depois de entrar na árvore.
func launch(from: Vector2, from_height: float, target: Vector2) -> void:
	var tile := float(ChapterMap.TILE)
	global_position = ((target / tile).floor() + Vector2(0.5, 0.5)) * tile
	_from = from
	_from_height = from_height
	_launch_tick = Clock.tick


func _physics_process(_delta: float) -> void:
	if _burst_tick >= 0:
		if Clock.tick - _burst_tick >= _burst_ticks():
			queue_free()
	elif _progress() >= 1.0:
		_explode()
	queue_redraw()
	_air.queue_redraw()


## Fração do voo já percorrida, de 0 a 1.
func _progress() -> float:
	var flight := maxi(GameMath.ticks(flight_time), 1)
	return minf(float(Clock.tick - _launch_tick) / flight, 1.0)


## Posição da granada no chão, relativa ao centro da área. É onde fica a sombra.
func _ground_offset() -> Vector2:
	return (_from - global_position) * (1.0 - _progress())


## Ticks entre o estouro e o fim, com o que fica no chão.
func _burst_ticks() -> int:
	return burst.duration(&"burst") + (REMAINS_TICKS if remains else 0)


func _explode() -> void:
	_burst_tick = Clock.tick
	Sfx.play(&"grenade_burst")
	var shape := RectangleShape2D.new()
	shape.size = Vector2.ONE * float(area_tiles * ChapterMap.TILE)
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = shape
	query.transform = Transform2D(0.0, global_position)
	for result: Dictionary in get_world_2d().direct_space_state.intersect_shape(query, 64):
		var player := result["collider"] as Player
		if not player:
			continue
		if sword_lock_time > 0.0:
			player.lock_sword(sword_lock_time)
		if damage > 0:
			var away := player.global_position - global_position
			player.take_hit(damage, away.normalized() if away != Vector2.ZERO else Vector2.DOWN)


## No chão: o aviso da área e a sombra durante o voo, e depois os restos.
func _draw() -> void:
	if _burst_tick < 0:
		aim.draw(self, aim.frame(&"aim", int(_progress() * aim.duration(&"aim"))))
		GroundShadow.draw(self, _ground_offset(), ball.cell.x)
		return
	var left := _burst_ticks() - (Clock.tick - _burst_tick)
	if remains and left <= REMAINS_TICKS:
		var tint := Color(Color.WHITE, minf(float(left) / REMAINS_FADE_TICKS, 1.0))
		draw_texture(remains, -remains.get_size() / 2.0, tint)


## No ar: a bola segue em linha reta no chão, sobe e desce num arco, e estoura.
func _draw_air() -> void:
	if _burst_tick < 0:
		var t := _progress()
		var height := _from_height * (1.0 - t) + arc_height * 4.0 * t * (1.0 - t)
		var at := ArtTexture.pixel(_ground_offset() - Vector2(0.0, height))
		ball.draw(_air, ball.frame(&"fly", Clock.tick - _launch_tick), at)
	elif Clock.tick - _burst_tick < burst.duration(&"burst"):
		burst.draw(_air, burst.frame(&"burst", Clock.tick - _burst_tick))
