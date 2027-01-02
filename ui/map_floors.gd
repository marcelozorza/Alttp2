class_name MapFloors
extends RefCounted
## Os andares do mapa da pausa (pedido de Marcelo em 2027-01-01: "o que é empilhado
## realmente ficar empilhado"). O mapa mostra um andar por vez, e o L e o R trocam de andar.
## Numa dungeon de um andar só não há troca nenhuma.
##
## A Torre diz o andar de cada sala nos dados (FLOORS) e quanto um andar está deslocado do
## outro (ChapterFloors). Nas outras, o andar sai das passagens: as salas ligadas por porta ou
## vão ficam no mesmo andar, a ponta de escada que sobe leva ao andar de cima, a que desce e o
## buraco de queda levam ao de baixo. O térreo é o da entrada. Nada disso muda o mapa em
## texto: as salas continuam onde estão, só a tela as separa.
##
## O minimapa do HUD segue a mesma regra, e só mostra as salas do andar em que o Giorgino está.

## Quatro direções, para achar a sala vizinha de uma casa de passagem.
const SIDES: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]

## O andar de um chefe que já caiu.
const NOWHERE := -99

## O mapa da dungeon em curso e os andares dele, que não mudam enquanto ela está aberta.
static var _known: MapFloors
static var _known_map: ChapterMap

## Os andares que há, de baixo para cima.
var levels: Array[int] = []
## O andar de cada sala.
var _level_of: Dictionary[Rect2i, int] = {}
## O que somar a uma casa do mapa em texto para ela ficar sobre a mesma casa dos outros
## andares, por andar. Só a Torre tem: nas outras, cada andar fica no meio da tela.
var _shifts: Dictionary[int, Vector2] = {}


## Os andares da dungeon, contados uma vez só.
static func of(chapter: Chapter) -> MapFloors:
	if chapter.map != _known_map:
		_known_map = chapter.map
		_known = MapFloors.new(chapter)
	return _known


func _init(chapter: Chapter) -> void:
	var all := chapter.rooms.all_of(chapter.map)
	if chapter.data.floors:
		for room: Rect2i in all:
			var level := chapter.floors.level_of(room.position)
			_level_of[room] = maxi(level, 0)
		for level: int in _level_of.values():
			_shifts[level] = chapter.floors.shift_of(level)
	else:
		_survey(chapter, all)
	for level: int in _level_of.values():
		if level not in levels:
			levels.append(level)
	levels.sort()


## Se há mais de um andar para mostrar.
func has_many() -> bool:
	return levels.size() > 1


## O andar de uma sala.
func level_of(room: Rect2i) -> int:
	return _level_of.get(room, 0)


## O andar do chefe, enquanto ele está lá.
func lair_level(chapter: Chapter) -> int:
	var lair := chapter.map.find(chapter.data.goal)
	if chapter.stays_beaten() or lair == ChapterMap.NO_CELL:
		return NOWHERE
	return level_of(chapter.rooms.of_cell(lair))


## As salas de um andar.
func rooms_on(level: int) -> Array[Rect2i]:
	var found: Array[Rect2i] = []
	for room: Rect2i in _level_of:
		if _level_of[room] == level:
			found.append(room)
	return found


## A janela, em casas do mapa em texto, em que cada andar aparece. Tem o mesmo tamanho em todos,
## para a escala não mudar de um para o outro. Na Torre os andares ficam alinhados uns sobre os
## outros, e nas outras cada um fica no meio.
func window_of(level: int) -> Rect2:
	var extent := Vector2.ZERO
	var union := Rect2()
	for other: int in levels:
		var bounds := _bounds(other)
		extent = extent.max(bounds.size)
		union = bounds if other == levels[0] else union.merge(bounds)
	if is_stacked():
		return Rect2(union.position - _shifts[level], union.size)
	return Rect2(_bounds(level).get_center() - extent / 2.0, extent)


## Se os andares têm de ficar alinhados uns sobre os outros na tela.
func is_stacked() -> bool:
	return not _shifts.is_empty()


## O retângulo que as salas de um andar ocupam, já no alinhamento dele.
func _bounds(level: int) -> Rect2:
	var rooms := rooms_on(level)
	var all := rooms[0]
	for room: Rect2i in rooms:
		all = all.merge(room)
	return Rect2(Vector2(all.position) + _shifts.get(level, Vector2.ZERO), all.size)


## O nome de um andar, para o jogador.
static func name_of(level: int) -> String:
	if level == 0:
		return "Térreo"
	if level == -1:
		return "Subsolo"
	if level < 0:
		return "%dº subsolo" % -level
	return "%dº andar" % level


## Dá a cada sala um andar, a partir da entrada, andando pelas portas no mesmo andar e pelas
## escadas e quedas para cima e para baixo.
func _survey(chapter: Chapter, all: Array[Rect2i]) -> void:
	var links := {}
	for room: Rect2i in all:
		links[room] = _doors_of(chapter, room)
	_link_stairs(chapter, links)
	var landings := chapter.rooms.drop_landings(chapter.map, chapter.data.drops)
	for cell: Vector2i in landings:
		_link(links, chapter.rooms.of_cell(cell), chapter.rooms.of_cell(landings[cell]), -1)
	var first := chapter.rooms.of_cell(chapter.exit_cell) if all else Rect2i()
	if chapter.exit_cell == ChapterMap.NO_CELL and all:
		first = all[0]
	# Primeiro tudo o que se alcança pelas portas, depois o que pede escada, para o andar de uma
	# sala vir do caminho com menos troca de andar.
	var waiting: Array[Rect2i] = [first]
	_level_of[first] = 0
	while waiting:
		var room: Rect2i = waiting.pop_front()
		for link: Array in links.get(room, []):
			var other: Rect2i = link[0]
			if _level_of.has(other):
				continue
			_level_of[other] = _level_of[room] + int(link[1])
			if link[1] == 0:
				waiting.push_front(other)
			else:
				waiting.push_back(other)
	for room: Rect2i in all:
		if not _level_of.has(room):
			_level_of[room] = 0


## As salas vizinhas de uma, ligadas por uma casa da borda dela que não é parede.
func _doors_of(chapter: Chapter, room: Rect2i) -> Array:
	var found: Array = []
	var inside := room.grow(-1)
	for cell: Vector2i in ChapterMap.cells_in(room):
		if inside.has_point(cell) or not chapter.map.is_inside(cell):
			continue
		for side: Vector2i in SIDES:
			var next := cell + side
			if room.has_point(next) or not chapter.map.is_inside(next):
				continue
			var other := chapter.rooms.of_cell(next)
			if other != room and not found.any(func(link: Array) -> bool: return link[0] == other):
				found.append([other, 0])
	return found


## Cada escada liga as salas das duas pontas, uma um andar acima da outra.
func _link_stairs(chapter: Chapter, links: Dictionary) -> void:
	for character: String in MapLegend.STAIRWELLS:
		var ends := chapter.map.slot_groups(character)
		if ends.size() != 2:
			continue
		var step := -1 if ends[0].position in chapter.data.ways_down else 1
		_link(
			links,
			chapter.rooms.of_cell(ends[0].position),
			chapter.rooms.of_cell(ends[1].position),
			step
		)


## Liga duas salas nos dois sentidos: quem vai de from a to muda step andares.
static func _link(links: Dictionary, from: Rect2i, to: Rect2i, step: int) -> void:
	if from == to:
		return
	if not links.has(from):
		links[from] = []
	if not links.has(to):
		links[to] = []
	links[from].append([to, step])
	links[to].append([from, -step])
