class_name MechanismBuilder
extends RefCounted
## Monta os objetos de mecanismo a partir dos caracteres do mapa
## (MapLegend.MECHANISMS) e liga cada um ao mecanismo da sala dele
## (mechanics/room_mechanisms.gd). A cena do capítulo chama add() para cada
## casa que ela mesma não conhece. O chão de gelo e o que machuca são um nó só por
## capítulo cada, criado na primeira casa deles.

## Deslocamento do centro da casa até a base de um objeto de pé.
const BASE_OFFSET := Vector2(0.0, 8.0)
## Script de cada objeto que abre portas de vez, e o tipo das portas.
const TRIGGERS := {
	&"torch": [preload("res://mechanics/timed_torch.gd"), ChapterMap.Block.TORCH_DOOR],
	&"eye": [preload("res://mechanics/door_bell.gd"), ChapterMap.Block.EYE_DOOR],
	&"pinwheel": [preload("res://mechanics/pinwheel.gd"), ChapterMap.Block.PINWHEEL_DOOR],
}
const DIRECTIONS := {
	"right": Vector2.RIGHT,
	"left": Vector2.LEFT,
	"up": Vector2.UP,
	"down": Vector2.DOWN,
}

var _chapter: Chapter
## Camada do chão (interruptores) e camada dos objetos de pé.
var _ground: Node2D
var _objects: Node2D
var _ice: IceField
var _hurt: HurtFloor


func _init(chapter: Chapter, ground: Node2D, objects: Node2D) -> void:
	_chapter = chapter
	_ground = ground
	_objects = objects


## Cria o objeto de um caractere de mecanismo. Devolve se o caractere era de
## mecanismo.
func add(character: String, cell: Vector2i) -> bool:
	if not MapLegend.MECHANISMS.has(character):
		return false
	var entry: Array = MapLegend.MECHANISMS[character]
	var room := _chapter.rooms.of_cell(cell)
	var center := ChapterMap.center_of(cell)
	var mechanisms := _chapter.mechanisms
	match entry[0]:
		&"crystal":
			var bell := JingleBell.new()
			_stand(bell, center)
			mechanisms.add_bell(bell, room)
		&"plate":
			var plate := TimedPlate.new()
			plate.position = center + _aside(cell)
			plate.hold_time = _chapter.data.plate_times.get(room.position, plate.hold_time)
			_ground.add_child(plate)
			mechanisms.add_plate(plate, room)
		&"torch", &"eye", &"pinwheel":
			var parts: Array = TRIGGERS[entry[0]]
			var trigger := (parts[0] as GDScript).new() as RoomTrigger
			if trigger is TimedTorch:
				var torch := trigger as TimedTorch
				torch.lasts = _chapter.data.lasting_torches
				torch.burn_time = _chapter.data.torch_times.get(room.position, torch.burn_time)
			_stand(trigger, center)
			mechanisms.add_trigger(trigger, parts[1], room)
		&"fan":
			var fan := Fan.new()
			fan.direction = DIRECTIONS[entry[1]]
			fan.band = Wind.band_of(_chapter.map, cell)
			if not _chapter.theme_of(cell).open_sky:
				fan.map = _chapter.map
			_stand(fan, center)
			_chapter.rooms.register(fan, cell)
		&"spawn":
			mechanisms.add_spawn_point(center + BASE_OFFSET, room)
		&"ice":
			if not _ice:
				var view := _chapter.get_node("MapView") as MapView
				_ice = IceField.new(view)
				view.add_child(_ice)
				for iced: Vector2i in _chapter.map.iced_cells():
					_ice.cells[iced] = true
				_add_cracks()
		&"hurt":
			if not _hurt:
				var view := _chapter.get_node("MapView") as MapView
				_hurt = HurtFloor.new()
				view.add_child(_hurt)
				for hurt: Vector2i in _chapter.map.find_all(MapLegend.HURT_FLOOR):
					_hurt.cells[hurt] = true
				_hurt.build(view)
	return true


## O que racha e quebra no gelo, por cima do reflexo, e a neve da beirada por cima de tudo. Cada
## sala com gelo o avisa quando o Giorgino entra nela. Sobre as tábuas do moinho nada racha
## (DungeonTheme.ice_breaks), e sobre o piso do castelo nada fura (DungeonTheme.ice_opens).
func _add_cracks() -> void:
	var mirror := _chapter.get_node("Mirror")
	var theme := (_chapter.get_node("MapView") as MapView).theme
	if not theme.ice_breaks:
		mirror.add_child(_ice.snow)
		return
	var cracks := IceCracks.new(_ice, _chapter.holes(), _chapter.rooms)
	cracks.opens = theme.ice_opens
	mirror.add_child(cracks)
	mirror.add_child(_ice.snow)
	var rooms := {}
	for cell: Vector2i in _ice.cells:
		if not rooms.has(_chapter.rooms.of_cell(cell)):
			rooms[_chapter.rooms.of_cell(cell)] = true
			_chapter.rooms.register(cracks, cell)


## Põe um objeto de pé na casa, com a origem na base.
func _stand(node: Node2D, center: Vector2) -> void:
	node.position = center + BASE_OFFSET
	_objects.add_child(node)


## Para onde o botão de tempo, maior que a casa, se afasta do que não é chão livre ao lado dela.
func _aside(cell: Vector2i) -> Vector2:
	var away := Vector2.ZERO
	for step: Vector2i in TimedPlate.ASIDE:
		var beside := cell + step
		if not _chapter.map.is_clear(beside) and _chapter.map.tile(beside) != MapLegend.ICE:
			away += TimedPlate.ASIDE[step]
	return away
