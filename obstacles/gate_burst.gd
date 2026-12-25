class_name GateBurst
extends Node2D
## O que sai de um portão trancado que se abre: a poeira, do pé dos dois batentes para fora, e, no
## do chefe, a luz da sala dele, no vão e no piso de quem abriu. Fica na camada do portão, com as
## folhas e quem passa por cima, e some sozinho. É só desenho: a passagem está livre desde o
## primeiro tick.
##
## A origem é a dos desenhos do portão, o meio dele no chão.

const LIGHT := preload("res://art/gate_light.res")
const BOSS_HEAP := &"heap_boss"
const HEAP := &"heap_locked"
## Quantas casas de piso a poeira do portão do chefe corre.
const BOSS_RUN := 2
## Quanto o pé do batente fica além do vão, no portão da frente.
const JAMB := 3.0
## O pé dos dois batentes de um portão do oeste, do norte ao sul, pelo comprimento em casas
## (tools/pixel/models/doors.py). O do leste é o mesmo, espelhado.
const SIDE_JAMBS := {
	1: [Vector2(15.0, -16.0), Vector2(-15.0, 16.0)],
	2: [Vector2(16.0, -32.0), Vector2(-24.0, 32.0)],
}
## Quanto a poeira anda para o sul num portão no fundo de um corredor.
const CORRIDOR_RUN := 20.0
## Até onde a luz alcança quem está de pé e as paredes, e com que força.
const GLOW_REACH := 110.0
const GLOW_FORCE := 0.5

var _gate: LockedDoor
## Quem abriu está à direita do portão.
var _right: bool
var _born := Clock.tick
var _map: ChapterMap
var _rubble: SpriteSheet
var _heaps: Array[Heap] = []
var _light: Node2D
var _tint: Color
var _floor: StringName
## Os pedaços da luz do piso, um por casa: ela não sobe na parede nem cai no buraco ou do degrau.
var _lit: Array[Rect2] = []


## Um monte de poeira no pé de um batente.
class Heap:
	var clip := HEAP
	var foot := Vector2.ZERO
	var leftward := false
	## Quanto ele anda para o sul, até sumir.
	var south := 0.0


func _init(gate: LockedDoor, middle: Vector2, right: bool) -> void:
	position = middle
	_gate = gate
	_right = right


func _ready() -> void:
	var chapter := Chapter.find(get_tree())
	_map = chapter.map if chapter else null
	var theme := Chapter.theme_under(self, global_position)
	_rubble = theme.rubble
	var tiles := roundi(maxf(_gate.size.x, _gate.size.y) / ChapterMap.TILE)
	if _gate.side == LockedDoor.FRONT:
		for way: float in [-1.0, 1.0]:
			_add_heap(Vector2(way * (tiles * ChapterMap.TILE / 2.0 + JAMB), 0.0), way)
	else:
		for foot: Vector2 in SIDE_JAMBS[tiles]:
			for way: float in [-1.0, 1.0]:
				_add_heap(foot * _facing(), way)
	if _gate.needs_boss_key:
		_tint = theme.gate_light
		_shine()


func _physics_process(_delta: float) -> void:
	if _age() >= maxi(_rubble.duration(BOSS_HEAP), LIGHT.duration(LockedDoor.FRONT)):
		queue_free()
	queue_redraw()
	if _light:
		_light.queue_redraw()


func _age() -> int:
	return Clock.tick - _born


## O portão do leste é o do oeste, espelhado.
func _facing() -> Vector2:
	return Vector2(-1.0 if _gate.side == LockedDoor.EAST else 1.0, 1.0)


## Põe um monte no pé de um batente, para correr rente à parede para o lado de way. No fundo de
## um corredor não há para onde: ele corre para dentro e sai para o sul.
func _add_heap(foot: Vector2, way: float) -> void:
	var heap := Heap.new()
	heap.foot = foot
	heap.leftward = way < 0.0
	var free := _floor_beside(foot, way)
	if free == 0 and _gate.side == LockedDoor.FRONT:
		heap.foot.x -= way * JAMB
		heap.leftward = way > 0.0
		heap.south = CORRIDOR_RUN
	elif free >= BOSS_RUN and _gate.needs_boss_key:
		heap.clip = BOSS_HEAP
	_heaps.append(heap)


## Quantas casas de piso há do pé de um batente para o lado de way, até BOSS_RUN.
func _floor_beside(foot: Vector2, way: float) -> int:
	# O piso do batente do sul de um portão de lado está ao norte dele.
	var near := Vector2(way, -1.0 if foot.y > 0.0 else 1.0) * ChapterMap.TILE / 4.0
	var cell := ChapterMap.cell_of(global_position + foot + near)
	for step: int in BOSS_RUN:
		if _map and not _map.is_firm(cell + Vector2i(int(way) * step, 0)):
			return step
	return BOSS_RUN


## Acende a luz da sala do chefe.
func _shine() -> void:
	_light = Node2D.new()
	_light.scale = _facing()
	_light.show_behind_parent = true
	_light.material = CanvasItemMaterial.new()
	(_light.material as CanvasItemMaterial).blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_light.draw.connect(_draw_light)
	add_child(_light)
	_floor = &"front_floor"
	if _gate.side != LockedDoor.FRONT:
		var ahead := _right == (_gate.side == LockedDoor.WEST)
		_floor = &"west_floor_right" if ahead else &"west_floor_left"
	var there := _light.global_transform
	var lit := there * LIGHT.clip_bounds(_floor)
	var first := ChapterMap.cell_of(lit.position)
	var size := ChapterMap.cell_of(lit.end) - first + Vector2i.ONE
	for cell: Vector2i in ChapterMap.cells_in(Rect2i(first, size)):
		if not _map or _map.is_firm(cell) and not _map.is_ledge(cell):
			var tile := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
			_lit.append(there.affine_inverse() * tile)
	Lighting.burst(lit.get_center(), GLOW_REACH, _tint * GLOW_FORCE, LIGHT.duration(_floor))


func _draw() -> void:
	for heap: Heap in _heaps:
		var done := minf(_age() / float(_rubble.duration(heap.clip)), 1.0)
		var foot := heap.foot + Vector2(0.0, heap.south * done)
		var frame := _rubble.frame(heap.clip, _age())
		if done < 1.0:
			_rubble.draw(self, frame, ArtTexture.pixel(foot), heap.leftward)


func _draw_light() -> void:
	if _age() >= LIGHT.duration(_floor):
		return
	var gap := LockedDoor.FRONT if _gate.side == LockedDoor.FRONT else LockedDoor.WEST
	LIGHT.draw(_light, LIGHT.frame(gap, _age()), Vector2.ZERO, false, _tint)
	for part: Rect2 in _lit:
		LIGHT.draw_part(_light, LIGHT.frame(_floor, _age()), part, _tint)
