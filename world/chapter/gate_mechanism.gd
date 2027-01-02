class_name GateMechanism
extends RefCounted
## Mecanismo da grade: o bloco pesado ("0"), o interruptor ("=") e a grade
## (bloqueio GATE). A grade de uma sala abre enquanto um interruptor da sala
## está pressionado, e de vez quando um bloco trava num interruptor. O bloco
## só tomba dentro do trilho que vai dele ao interruptor (build_rails), e um
## bloco solto volta ao lugar quando o personagem entra de novo na sala.

## Interruptores e grades de cada sala.
var room_switches := {}
var room_gates := {}
## Mostra a grade que abre fora da tela.
var reveal: DoorReveal

## Casa em que cada bloco pesado nasce, e o interruptor de cada casa.
var _block_cells := {}
var _switches := {}


func add_switch(switch: FloorSwitch, cell: Vector2i, room: Rect2i) -> void:
	switch.changed.connect(_on_switch_changed.bind(switch, room))
	room_switches.get_or_add(room, []).append(switch)
	_switches[cell] = switch


func add_gate(gate: SwitchDoor, room: Rect2i) -> void:
	room_gates.get_or_add(room, []).append(gate)


func add_block(block: HeavyBlock, cell: Vector2i) -> void:
	_block_cells[block] = cell


## Casa do interruptor em que cada bloco travou, pela casa em que ele nasce,
## para o estado guardado da dungeon.
func locked_blocks() -> Dictionary:
	var seats := {}
	for block: HeavyBlock in _block_cells:
		if block.locked:
			var seat := block.global_position - FloorSwitch.BLOCK_OFFSET
			seats[_block_cells[block]] = ChapterMap.cell_of(seat)
	return seats


## Trava de novo, sem som, os blocos de um estado guardado (ver locked_blocks). Num mapa de
## antes que ainda vale, o bloco e o interruptor podem ter mudado de casa: ficam os mais perto.
func lock_blocks(seats: Dictionary) -> void:
	for from: Vector2i in seats:
		var born := _nearest(_block_cells.values(), from)
		var seat := _nearest(_switches.keys(), seats[from])
		(_switches[seat] as FloorSwitch).seat(_block_cells.find_key(born))
	for room: Rect2i in room_switches:
		FloorSwitch.sync_gates(room_switches[room], room_gates.get(room, []), true)


static func _nearest(cells: Array, to: Vector2i) -> Vector2i:
	var best: Vector2i = cells[0]
	for cell: Vector2i in cells:
		if cell.distance_squared_to(to) < best.distance_squared_to(to):
			best = cell
	return best


## O bloco só tomba dentro do trilho dele, e um sem trilho não anda. Devolve o desenho dos
## trilhos.
func build_rails(map: ChapterMap, rooms: ChapterRooms) -> RailView:
	var view := RailView.new()
	for block: HeavyBlock in _block_cells:
		var from: Vector2i = _block_cells[block]
		for cell: Vector2i in rail_of(map, from, rooms.of_cell(from)):
			block.rail[cell] = true
			view.cells[cell] = true
	return view


## O trilho do bloco pesado de uma casa: dali até o interruptor mais próximo da mesma sala,
## em linha reta ou com uma curva. Vazio sem caminho de chão até um interruptor.
static func rail_of(map: ChapterMap, from: Vector2i, room: Rect2i) -> Array[Vector2i]:
	var path: Array[Vector2i] = []
	var best := -1
	for to: Vector2i in map.find_all(MapLegend.FLOOR_SWITCH).filter(room.has_point):
		var distance := absi(to.x - from.x) + absi(to.y - from.y)
		if best >= 0 and distance >= best:
			continue
		var found := _rail_path(map, from, to, true)
		if found.is_empty():
			found = _rail_path(map, from, to, false)
		if not found.is_empty():
			path = found
			best = distance
	return path


## O interruptor em que um bloco travou abre de vez, com a vinheta.
func _on_switch_changed(pressed: bool, switch: FloorSwitch, room: Rect2i) -> void:
	if pressed:
		var causes := PackedVector2Array([switch.global_position])
		reveal.open(room_gates.get(room, []), causes, switch.held)
	else:
		FloorSwitch.sync_gates(room_switches[room], room_gates.get(room, []))


## Casas de from a to, primeiro na horizontal ou primeiro na vertical. Vazio
## se alguma casa do caminho não for chão no nível do bloco.
static func _rail_path(
	map: ChapterMap, from: Vector2i, to: Vector2i, horizontal_first: bool
) -> Array[Vector2i]:
	var corner := Vector2i(to.x, from.y) if horizontal_first else Vector2i(from.x, to.y)
	var path: Array[Vector2i] = [from]
	for target: Vector2i in [corner, to]:
		while path[-1] != target:
			var cell := path[-1] + (target - path[-1]).sign()
			var is_free := map.is_plain(cell) or "=0".contains(map.tile(cell))
			if not is_free or map.height_level(cell) != map.height_level(from):
				return []
			path.append(cell)
	return path
