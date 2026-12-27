class_name Grenade
extends Node2D
## O que um inimigo joga de longe. Voa em arco até o centro de uma casa e
## estoura numa área em volta dela. A área aparece no chão assim que a coisa
## sai da mão, e a poça cresce dentro dela até o estouro, como aviso. Quem
## estiver com os pés na área no estouro sofre o efeito. Só afeta o personagem
## e não empurra.
##
## A bola de gosma (grenade.tscn) pega três por três casas e trava a espada. A
## poça que fica é só desenho: o efeito acontece todo no estouro. Por isso ela
## borbulha pouco e seca logo, para o olho deixar de ver perigo ali. O coco do
## macaco (rock.tscn) cai numa casa só e machuca.
##
## O aviso e a poça são pintados no chão: a parede esconde o que passa por baixo
## dela, e a poça não cobre buraco. Na beira dele, ela acaba em gomos, e encostada
## na parede, no contorno e na sombra do pé dela.

const BRINK := preload("res://enemies/goo_brink.tres")
## A vida da poça na folha: ela se abre, borbulha e seca. São duas formas, e a
## segunda é a primeira de cabeça para baixo.
const POOL_LIFE: Array[Array] = [
	[&"spread_a", &"live_a", &"dry_a"], [&"spread_b", &"live_b", &"dry_b"]
]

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
## Som do estouro (audio/sfx.gd): cada coisa estoura como o que ela é.
@export var burst_sound := &"grenade_burst"

@export_group("Desenho")
## O que voa (sequência fly), o aviso da área (aim) e o estouro (burst).
@export var ball: SpriteSheet
@export var aim: SpriteSheet
@export var burst: SpriteSheet
## A poça que se abre no chão e seca (POOL_LIFE). Vazia, nada fica.
@export var pool: SpriteSheet

var _from := Vector2.ZERO
var _from_height := 0.0
var _launch_tick := 0
var _burst_tick := -1
## Casas da área, a partir do centro dela: as que o aviso ocupa, menos a parede,
## e as que a poça ocupa, só de chão.
var _aimed: Array[Rect2] = []
var _firm: Array[Rect2] = []
## As que são buraco e as que são parede, um bit para cada uma, e a forma da poça, em
## POOL_LIFE.
var _pits := 0
var _walls := 0
var _shape := 0
var _air := Node2D.new()


func _ready() -> void:
	_air.z_index = 1
	_air.draw.connect(_draw_air)
	add_child(_air)


## Lança a granada. Ela sai de from, os pés de quem joga, à altura from_height,
## e cai no centro da casa de target. Chamar depois de entrar na árvore.
func launch(from: Vector2, from_height: float, target: Vector2) -> void:
	var middle := ChapterMap.cell_of(target)
	global_position = ChapterMap.center_of(middle)
	_from = from
	_from_height = from_height
	_launch_tick = Clock.tick
	# As formas se alternam como as casas de um tabuleiro.
	_shape = posmod(middle.x + middle.y, 2) if pool else 0
	_survey(Rect2i(middle, Vector2i.ONE).grow(area_tiles / 2))


## Separa as casas da área em que há chão das que a parede tapa e das de buraco.
func _survey(area: Rect2i) -> void:
	var chapter := Chapter.find(get_tree())
	var cells := ChapterMap.cells_in(area)
	for index: int in cells.size():
		var cell := cells[index]
		var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
		place.position -= global_position
		if not chapter or chapter.map.is_inside(cell) and not _is_face(chapter.map, cell):
			_aimed.append(place)
			if not chapter or chapter.map.is_firm(cell):
				_firm.append(place)
			elif chapter.map.is_pit(cell):
				_pits |= 1 << index
		else:
			_walls |= 1 << index


## A face de um degrau ou a de um pilar, que fica embaixo do chão de cima dele.
func _is_face(map: ChapterMap, cell: Vector2i) -> bool:
	if map.tile(cell) != MapLegend.PERCH:
		return map.is_ledge(cell)
	return map.tile(cell + Vector2i(0, ceili(Perch.STEP / ChapterMap.TILE))) != MapLegend.PERCH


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
	if not pool:
		return burst.duration(&"burst")
	var ticks := 0
	for clip: StringName in POOL_LIFE[_shape]:
		ticks += pool.duration(clip)
	return ticks


## Quadro da poça tantos ticks depois do estouro.
func _pool_frame(age: int) -> int:
	for clip: StringName in POOL_LIFE[_shape]:
		if age < pool.duration(clip):
			return pool.frame(clip, age)
		age -= pool.duration(clip)
	var last: StringName = POOL_LIFE[_shape].back()
	return pool.frame(last, pool.duration(last))


func _explode() -> void:
	_burst_tick = Clock.tick
	if pool and (_pits or _walls):
		material = BRINK
		set_instance_shader_parameter(&"pits", _pits)
		set_instance_shader_parameter(&"walls", _walls)
	Sfx.play(burst_sound, self)
	var shape := RectangleShape2D.new()
	shape.size = Vector2.ONE * float(area_tiles * ChapterMap.TILE)
	for target: Object in Probe.new(shape, global_position).touched(self):
		var player := target as Player
		if not player:
			continue
		if sword_lock_time > 0.0:
			player.lock_sword(sword_lock_time)
		if damage > 0:
			var away := player.global_position - global_position
			player.take_hit(damage, away.normalized() if away != Vector2.ZERO else Vector2.DOWN)


## No chão: o aviso da área e a sombra durante o voo, e depois a poça.
func _draw() -> void:
	if _burst_tick < 0:
		var frame := aim.frame(&"aim", int(_progress() * aim.duration(&"aim")))
		# A marca da segunda forma é a da primeira, também de cabeça para baixo.
		if _shape:
			draw_set_transform(Vector2.ZERO, 0.0, -Vector2.ONE)
		for place: Rect2 in _aimed:
			aim.draw_part(self, frame, Rect2(-place.end, place.size) if _shape else place)
		draw_set_transform(Vector2.ZERO)
		GroundShadow.draw(self, _ground_offset(), ball.cell.x)
	elif pool:
		var frame := _pool_frame(Clock.tick - _burst_tick)
		for place: Rect2 in _firm:
			pool.draw_part(self, frame, place)


## No ar: a bola segue em linha reta no chão, sobe e desce num arco, e estoura.
func _draw_air() -> void:
	if _burst_tick < 0:
		var t := _progress()
		var height := _from_height * (1.0 - t) + arc_height * 4.0 * t * (1.0 - t)
		var at := ArtTexture.pixel(_ground_offset() - Vector2(0.0, height))
		ball.draw(_air, ball.frame(&"fly", Clock.tick - _launch_tick), at)
	elif Clock.tick - _burst_tick < burst.duration(&"burst"):
		burst.draw(_air, burst.frame(&"burst", Clock.tick - _burst_tick))
