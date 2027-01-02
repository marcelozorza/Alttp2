class_name FloorCrater
extends Node2D
## O chão que a pancada de um chefe racha e que cai quando ele levanta (2027-01-02, pedido de
## Marcelo para a gárgula): "o chão tem a marca de quebrado. Aí quando o gárgula levanta, aquela
## parte, aqueles 4 quadrados em volta de onde ele bateu, caem. Quer dizer, com o tempo as
## plataformas vão ficando menores".
##
## Rachado, a marca cobre só as casas que vão cair, para se saber de onde sair. Quando o chefe
## sobe (give_way), elas tremem por GIVE_TICKS, soltas umas das outras, e só então caem: viram
## buraco (Chapter.reshape_floor), e o piso encolhe em degraus até sumir lá embaixo, como quem
## cai (PitFall). Quem a criou diz quando o chão se refaz (undo).
##
## Fica junto das marcas do chão (Scars), por baixo dos personagens.

## Ticks entre o chefe subir e o chão cair. Dá para ver o tremor e andar duas casas.
const GIVE_TICKS := 45
## De quantos em quantos ticks uma casa que treme muda de lugar, para onde, em pixels de arte, e
## em que parte do tempo o tremor dobra.
const SHAKE_PACE := 3
const SHAKES: Array[Vector2] = [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]
const ROUGH := 0.6
## Ticks entre uma casa começar a cair e a seguinte.
const STAGGER := 3
## Ticks em que a rachadura se abre.
const OPENING := 8
const RUBBLE := {&"mid": 3, &"small": 8}

var cells: Array[Vector2i] = []

var _chapter: Chapter
var _map_view: MapView
var _born_tick := 0
## O tick em que o chefe subiu, ou -1 antes disso.
var _gives_tick := -1
var _look := 0
var _theme: DungeonTheme


## Racha estas casas. A rachadura sai do meio delas, para todas ficarem marcadas por igual.
static func open(near: Node, some: Array[Vector2i]) -> FloorCrater:
	var scars := near.get_tree().get_first_node_in_group(Scars.GROUP) as Scars
	var crater := FloorCrater.new()
	crater.cells = some
	crater._chapter = Chapter.find(near.get_tree())
	crater._map_view = scars.map_view
	for cell: Vector2i in some:
		crater.position += ChapterMap.center_of(cell) / some.size()
	crater.position = ArtTexture.pixel(crater.position)
	crater._born_tick = Clock.tick
	crater._look = (some[0].x + some[0].y) % Scars.LOOKS
	crater._theme = scars.map_view.theme_of(some[0])
	for cell: Vector2i in some:
		crater._chapter.holes().doomed[cell] = true
	scars.add_child(crater)
	return crater


## O chefe subiu: o chão treme e cai.
func give_way() -> void:
	if _gives_tick >= 0:
		return
	_gives_tick = Clock.tick
	Sfx.play(&"floor_give", self)


func has_fallen() -> bool:
	return _gives_tick >= 0 and Clock.tick - _gives_tick >= GIVE_TICKS


## Refaz o chão, se ele caiu, e apaga a marca.
func undo() -> void:
	for cell: Vector2i in cells:
		_chapter.holes().doomed.erase(cell)
	if _chapter.map.fallen.has(cells[0]):
		_chapter.reshape_floor(cells, false)
	queue_free()


func _physics_process(_delta: float) -> void:
	if _gives_tick < 0:
		if Clock.tick - _born_tick <= OPENING:
			queue_redraw()
		return
	queue_redraw()
	var age := Clock.tick - _gives_tick
	if age == GIVE_TICKS:
		_fall()
	elif age > GIVE_TICKS + STAGGER * cells.size() + PitFall.TICKS:
		# O chão já não está aqui. O nó fica, para se refazer.
		visible = false
		set_physics_process(false)


func _fall() -> void:
	for cell: Vector2i in cells:
		_chapter.holes().doomed.erase(cell)
	_chapter.reshape_floor(cells, true)
	Debris.spout(self, position, RUBBLE, 5, 0.8, 0.0, false)


func _draw() -> void:
	var age := Clock.tick - _gives_tick if _gives_tick >= 0 else -1
	for number: int in cells.size():
		if age < 0:
			_paint_clefts(cells[number])
		elif age < GIVE_TICKS:
			_shake(cells[number], number, age)
		else:
			_sink(cells[number], age - GIVE_TICKS - STAGGER * number)


## A casa solta, que treme em cima do escuro da fenda em volta dela.
func _shake(cell: Vector2i, number: int, age: int) -> void:
	var force := 2.0 if age >= GIVE_TICKS * ROUGH else 1.0
	var step := (age / SHAKE_PACE + number) % SHAKES.size()
	draw_set_transform(Vector2.ZERO)
	draw_rect(_place_of(cell), _theme.colors[Scars.DARK])
	_paint_tile(cell, SHAKES[step] * ArtTexture.PIXEL * force, 1.0)


## A casa que cai, cada vez menor e mais da cor do fundo.
func _sink(cell: Vector2i, ticks: int) -> void:
	var gone := clampf(float(ticks) / PitFall.TICKS, 0.0, 1.0)
	if gone >= 1.0:
		return
	_paint_tile(cell, ArtTexture.pixel(Vector2(0.0, PitFall.SINK * gone)), PitFall.size_at(gone))
	draw_rect(_place_of(cell), PitFall.shade(_theme.depth, gone))


## O piso de uma casa com as fendas dela, fora do lugar e em outro tamanho.
func _paint_tile(cell: Vector2i, off: Vector2, size: float) -> void:
	var middle := ChapterMap.center_of(cell)
	# O MapView pinta em pontos do mundo, e este nó fica no meio da rachadura.
	var place := Transform2D(0.0, Vector2.ONE * size, 0.0, middle + off - position)
	draw_set_transform_matrix(place * Transform2D(0.0, -middle))
	_map_view.paint_tile(self, cell)
	draw_set_transform_matrix(place * Transform2D(0.0, position - middle))
	_paint_clefts(cell)


## As fendas que passam por esta casa.
func _paint_clefts(cell: Vector2i) -> void:
	for coat: Array in [["cleft_", Scars.DARK], ["lip_", Scars.LIT]]:
		var clip := StringName(coat[0] + str(_look))
		var frame := Scars.SHEET.frame(clip, Clock.tick - _born_tick)
		Scars.SHEET.draw_part(self, frame, _place_of(cell), _theme.colors[coat[1]])


## O lugar de uma casa a partir do meio da rachadura.
func _place_of(cell: Vector2i) -> Rect2:
	var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
	return Rect2(place.position - position, place.size)
