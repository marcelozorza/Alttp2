class_name MapPainter
extends RefCounted
## O mapa da dungeon desenhado no pergaminho, casa por casa, em pixels de arte.
##
## O mapa muda pouco enquanto a tela está aberta, então ele é pintado uma vez,
## ao abrir, em duas imagens: as salas em que o personagem já esteve, com as
## cores que têm no jogo, e o rascunho das que faltam. Os sinais pequenos, como
## baú e cadeado, saem de uma folha só (MARKS), e quem mostra o mapa os desenha
## por cima. O guizo que troca as barreiras aparece na cor em que está, a mesma das que estão de
## pé (pedido de Marcelo em 2027-01-02).
##
## Com page, pinta só as salas de um andar (ui/map_floors.gd), e o nome do andar fica no alto da
## tela, não em cada sala.

## Padrão de cada bloqueio.
enum Look { PLAIN, GLINT, RIVETS, BARS, PLANKS, FLAMES, STEPS, FLIGHT, RIM }

const MARKS: SpriteSheet = preload("res://art/map_marks.res")
const INK := Color("120d18")
## Padrão e tons claro, médio e escuro de cada bloqueio, na cor que ele tem no
## jogo. As portas são exceção: a trancada em vermelho e a do chefe em roxo,
## pedido de Marcelo. O degrau tem a cor da parede do tema.
const BLOCKS := {
	ChapterMap.Block.LOCKED: [Look.PLAIN, Color("f27057"), Color("d43d40"), Color("9e2439")],
	ChapterMap.Block.BOSS_DOOR: [Look.PLAIN, Color("d9bcfb"), Color("aa83e2"), Color("7c53bd")],
	ChapterMap.Block.CRACKED: [Look.PLAIN, Color("f7b159"), Color("de8037"), Color("b5522d")],
	ChapterMap.Block.BOARDED: [Look.PLANKS, Color("e2b77b"), Color("be8a50"), Color("6b3f33")],
	ChapterMap.Block.ICE: [Look.GLINT, Color("ecfaff"), Color("8bc0e4"), Color("5a93c8")],
	ChapterMap.Block.THICK_ICE: [Look.GLINT, Color("8bc0e4"), Color("33629f"), Color("1f3a72")],
	ChapterMap.Block.ETERNAL_ICE: [Look.GLINT, Color("bfe2f5"), Color("1f3a72"), Color("141a42")],
	ChapterMap.Block.IRON_WALL: [Look.RIVETS, Color("b2b7cb"), Color("5d5f7a"), Color("282736")],
	ChapterMap.Block.FIRE_WALL: [Look.FLAMES, Color("ffcf52"), Color("ff942a"), Color("e5571d")],
	ChapterMap.Block.GATE: [Look.BARS, Color("c9d9ea"), Color("97abc9"), Color("3e4a70")],
	ChapterMap.Block.SHUTTER: [Look.BARS, Color("f27057"), Color("d43d40"), Color("360f28")],
	ChapterMap.Block.BARRIER: [Look.BARS, Color("b4e4ff"), Color("3f84d8"), Color("141a42")],
	ChapterMap.Block.BARRIER_ALT: [Look.BARS, Color("ffae86"), Color("e5571d"), Color("4a1a24")],
	ChapterMap.Block.TORCH_DOOR: [Look.BARS, Color("fff4b8"), Color("e6a531"), Color("4a2320")],
	ChapterMap.Block.TIMED_GATE: [Look.BARS, Color("d9ee88"), Color("62ab4a"), Color("143c3b")],
	ChapterMap.Block.EYE_DOOR: [Look.BARS, Color("d9bcfb"), Color("7c53bd"), Color("1b1036")],
	ChapterMap.Block.PINWHEEL_DOOR: [Look.BARS, Color("cdf7dc"), Color("3cb09a"), Color("0f2a3f")],
}
const LEDGES := {ChapterMap.Block.LEDGE: Look.PLAIN, ChapterMap.Block.TALL_LEDGE: Look.STEPS}
## As passagens que não são porta, no mesmo formato: a escadaria e o buraco que leva ao
## andar de baixo.
const PLACES := {
	&"stairway": [Look.FLIGHT, Color("fff4b8"), Color("e6a531"), Color("6b3f33")],
	&"drop": [Look.RIM, Color("fff4b8"), Color("120d18"), Color("e6a531")],
}
## Sinal de uma escada entre andares: o número dela, o mesmo nas duas pontas.
const STAIRS := "stairs_%d"
## Sinal que vai no meio de um bloqueio.
const BLOCK_MARKS := {
	ChapterMap.Block.LOCKED: &"lock",
	ChapterMap.Block.BOSS_DOOR: &"lock",
	ChapterMap.Block.CRACKED: &"crack",
}
## Altura de cada língua da parede de fogo, em sextos da casa.
const TONGUES: Array[int] = [3, 5, 4, 2, 4, 3]
const CLOUD := Color("84bdf0")
const BLACK := [Color("7c53bd"), Color("1b1036")]
## Traço, hachura e tom de uma sala ainda não vista.
const PENCIL := Color("7c5136")
const HATCH := Color(0.49, 0.32, 0.21, 0.42)
const UNSEEN := Color(0.49, 0.32, 0.21, 0.16)
const HATCH_STEP := 9
## A folga em volta de um sinal, a partir do meio dele, a altura da etiqueta de um andar e o que
## sobra dos lados do nome, em pixels de arte.
const MARK_ROOM := 9
const LABEL_HEIGHT := 21
const LABEL_MARGIN := 5
## De quantas em quantas casas se procura um lugar livre.
const SEEK_STEP := 2
## Tons do piso pela altura, e onde começam os da parede na tira do tema.
const FLOOR_TONES: Array[int] = [4, 5, 6]
const WALL := DungeonTheme.RAMP

## As salas visitadas e o rascunho das outras, do mesmo tamanho.
var rooms: ArtTexture
var sketch: ArtTexture
## Sinais por cima do mapa: a sequência em MARKS e o meio dela, em pixels do
## mundo a partir do canto do mapa.
var marks: Array[Array] = []
## As etiquetas dos andares: o nome e o lugar, em pixels do mundo a partir do canto do mapa.
var labels: Array[Array] = []
## O que aparece no mapa, para a legenda: os bloqueios, pelo tipo, e os sinais,
## pelo nome.
var kinds := {&"hero": true}

var _chapter: Chapter
var _map: ChapterMap
## Pixels de arte por casa.
var _side := 6
var _image: Image
var _paper: Image
## Cores do tema da sala que está sendo pintada: as do piso e as da parede.
var _tones := PackedColorArray()
var _depth := INK
var _has_clouds := false
## As escadas entre andares na ordem dos números delas. A 1 é a que tem a ponta mais
## embaixo no mapa, onde costuma ficar a entrada.
var _stairs: Array[String] = []
## Lugares do mapa em que já há um sinal ou um bloqueio, em pixels de arte.
var _taken: Array[Rect2i] = []
## As salas do andar que aparece, ou vazio para todas.
var _page: Array[Rect2i] = []


func _init(chapter: Chapter, side: int, page: Array[Rect2i] = []) -> void:
	_chapter = chapter
	_page = page
	_map = chapter.map
	_side = side
	# Um múltiplo de 3 pixels de arte, para o tamanho no mundo ser inteiro.
	var size := Vector2i((Vector2(_map.width, _map.height) * side / 3.0).ceil()) * 3
	_image = Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	_paper = Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	_stairs.assign(MapLegend.STAIRWELLS.split(""))
	_stairs.sort_custom(func(a: String, b: String) -> bool: return _lowest(a) > _lowest(b))
	_mark_hero()
	_paint_rooms()
	_label_floors()
	rooms = ArtTexture.from_image(_image, size * 2 / 3)
	sketch = ArtTexture.from_image(_paper, size * 2 / 3)


## Cor de um bloqueio e o padrão dele, com as da parede do tema nos degraus.
static func look_of(kind: int, tones: PackedColorArray) -> Array:
	if LEDGES.has(kind):
		return [LEDGES[kind], tones[WALL + 6], tones[WALL + 4], tones[WALL + 1]]
	return BLOCKS[kind]


## Sinal de um item da legenda, ou vazio se ele só tem amostra de cor.
static func mark_of(key: Variant) -> StringName:
	if key is StringName:
		if key == &"stairwell":
			return StringName(STAIRS % 1)
		return key if MARKS.clips.has(key) else &""
	return BLOCK_MARKS.get(key, &"")


## Amostras de cor da legenda, uma embaixo da outra, cada uma com side pixels
## de arte de lado. A linha de um sinal fica vazia.
static func samples(keys: Array, theme: DungeonTheme, side: int) -> ArtTexture:
	var image := Image.create_empty(side, side * keys.size(), false, Image.FORMAT_RGBA8)
	for i: int in keys.size():
		var rect := Rect2i(0, side * i, side, side)
		if keys[i] is StringName and mark_of(keys[i]):
			continue
		image.fill_rect(rect, INK)
		rect = rect.grow(-1)
		image.fill_rect(rect, theme.colors[FLOOR_TONES[1]])
		if LEDGES.has(keys[i]):
			# O degrau aparece com o chão alto em cima dele.
			rect = rect.grow_side(SIDE_TOP, -rect.size.y / 3)
		if keys[i] is int:
			paint_block(image, rect, look_of(keys[i], theme.colors))
		elif PLACES.has(keys[i]):
			paint_block(image, rect, PLACES[keys[i]])
	return ArtTexture.from_image(image, image.get_size() * 2 / 3)


## Pinta uma casa de um bloqueio, sem o contorno.
static func paint_block(image: Image, rect: Rect2i, look: Array) -> void:
	var light: Color = look[1]
	var dark: Color = look[3]
	var at := rect.position
	var size := rect.size
	image.fill_rect(rect, look[2])
	match look[0]:
		Look.GLINT:
			for step: int in size.y / 2:
				image.set_pixel(at.x + size.x / 2 - step, at.y + 1 + step, light)
		Look.RIVETS:
			image.set_pixelv(at + size / 2, light)
		Look.BARS:
			for x: int in range(2, size.x, 3):
				image.fill_rect(Rect2i(at.x + x, at.y, 1, size.y), dark)
			image.fill_rect(Rect2i(at.x, at.y + size.y / 2, size.x, 1), look[2])
		Look.PLANKS:
			for y: int in range(3, size.y, 3):
				image.fill_rect(Rect2i(at.x, at.y + y - 1, size.x, 1), dark)
		Look.FLAMES:
			for x: int in size.x:
				var tall := size.y * TONGUES[x % TONGUES.size()] / 6
				image.fill_rect(Rect2i(at.x + x, at.y, 1, size.y - tall), dark)
				image.set_pixel(at.x + x, at.y + size.y - maxi(tall / 2, 1), light)
			return
		Look.STEPS:
			image.fill_rect(Rect2i(at.x, at.y + size.y / 2 - 1, size.x, 1), dark)
			image.fill_rect(Rect2i(at.x, at.y + size.y / 2, size.x, 1), light)
		Look.FLIGHT:
			for y: int in range(0, size.y, 2):
				image.fill_rect(Rect2i(at.x, at.y + y, size.x, 1), light)
				image.fill_rect(Rect2i(at.x, at.y + y + 1, size.x, 1), dark)
			return
		Look.RIM:
			image.fill_rect(rect, light)
			image.fill_rect(rect.grow(-1), dark)
			image.fill_rect(rect.grow(-2), look[2])
			return
	image.fill_rect(Rect2i(at, Vector2i(size.x, 1)), light)
	image.fill_rect(Rect2i(at.x, rect.end.y - 1, size.x, 1), dark)


## O lugar do Giorgino, que quem mostra o mapa desenha, e os que ficam bem em cima e bem embaixo
## dele, nos outros andares.
func _mark_hero() -> void:
	var player := _chapter.player()
	if not player:
		return
	var place := player.global_position / ChapterMap.TILE
	_take(place * _side)
	for other: Vector2 in _chapter.floors.above_and_below(place):
		if not _shows(_chapter.rooms.of_cell(Vector2i(other.floor()))):
			continue
		kinds[&"echo"] = true
		_mark_at(&"echo", other * _side)


## O nome do andar em cada sala, também nas que ele ainda não viu, no canto de baixo.
func _label_floors() -> void:
	if _page:
		return
	for room: Rect2i in _chapter.floors.rooms():
		var text := _chapter.floors.name_of(room)
		var width := ceili(Fonts.width_of(Fonts.SMALL, text) * ArtTexture.DENSITY)
		var size := Vector2i(width + 2 * LABEL_MARGIN, LABEL_HEIGHT)
		var place := _free_place(room, size, Vector2(0.0, 1.0))
		_taken.append(place)
		var corner := Vector2(place.position) / ArtTexture.DENSITY
		labels.append([text, Rect2(corner, Vector2(place.size) / ArtTexture.DENSITY)])


## O lugar deste tamanho, em pixels de arte, que não tapa nada e fica mais perto de um ponto da
## sala, de (0, 0), o canto de cima, a (1, 1), o de baixo. Sem nenhum, o próprio ponto.
func _free_place(room: Rect2i, size: Vector2i, point: Vector2) -> Rect2i:
	var area := Rect2i(room.position * _side, room.size * _side).grow(-_side)
	var goal := area.position + Vector2i((Vector2(area.size - size) * point).round())
	var near := _taken.filter(area.intersects)
	var best := Rect2i(goal, size)
	var least := INF
	for at: Vector2i in ChapterMap.cells_in(Rect2i(Vector2i.ZERO, room.size / SEEK_STEP)):
		var place := Rect2i(area.position + at * SEEK_STEP * _side, size)
		var far := place.position.distance_squared_to(goal)
		if far >= least or not area.encloses(place) or not _is_whole(place):
			continue
		if not near.any(place.intersects):
			least = far
			best = place
	return best


## Se o lugar está todo no mapa. O canto de uma sala de contorno irregular pode não estar.
func _is_whole(place: Rect2i) -> bool:
	for corner: Vector2i in [place.position, place.end - Vector2i.ONE]:
		if (
			_map.tile(corner / _side) == " "
			or _map.tile(Vector2i(corner.x, place.end.y - 1) / _side) == " "
		):
			return false
	return true


func _paint_rooms() -> void:
	for room: Rect2i in _chapter.rooms.all_of(_map):
		if not _shows(room):
			continue
		if _chapter.rooms.visited.has(room):
			_paint_room(room)
		else:
			_sketch_room(Rect2i(room.position * _side, room.size * _side))
	# Sem o chefe, a sala dele é uma sala como as outras. O miniboss não se anuncia.
	if _chapter.stays_beaten():
		return
	var lair := _map.find(_chapter.data.goal)
	if lair != ChapterMap.NO_CELL and _shows(_chapter.rooms.of_cell(lair)):
		_mark(&"skull", Rect2i(lair, Vector2i.ONE))
		kinds[&"skull"] = true


## Se a sala está no andar que aparece.
func _shows(room: Rect2i) -> bool:
	return _page.is_empty() or room in _page


## Contorno a lápis, que passa um pouco das quinas, e uma hachura.
func _sketch_room(rect: Rect2i) -> void:
	var inner := rect.grow(-1)
	_paper.fill_rect(inner, UNSEEN)
	for along: int in range(HATCH_STEP, inner.size.x + inner.size.y, HATCH_STEP):
		for y: int in range(maxi(0, along - inner.size.x + 1), mini(along + 1, inner.size.y)):
			_paper.set_pixel(inner.position.x + along - y, inner.position.y + y, HATCH)
	for side: int in 2:
		var far := side * (inner.size - Vector2i.ONE)
		_paper.fill_rect(
			Rect2i(rect.position.x - 1, inner.position.y + far.y, rect.size.x + 2, 1), PENCIL
		)
		_paper.fill_rect(
			Rect2i(inner.position.x + far.x, rect.position.y - 1, 1, rect.size.y + 2), PENCIL
		)


## Uma sala visitada: primeiro o piso e as paredes, depois os bloqueios que
## ainda estão no lugar, que têm contorno por cima dos vizinhos.
func _paint_room(cells: Rect2i) -> void:
	var theme := _chapter.theme_of(cells.position)
	_tones = theme.colors
	_depth = theme.depth
	_has_clouds = theme.clouds > 0.0
	var blocks: Array[Vector2i] = []
	for cell: Vector2i in ChapterMap.cells_in(cells):
		var character := _map.tile(cell)
		if character == " ":
			continue
		var rect := Rect2i(cell * _side, Vector2i(_side, _side))
		if character == "#":
			_paint_wall(cell, rect)
			continue
		if MapLegend.STAIRWELLS.contains(character):
			_paint_floor(cell, rect, character)
			if not _continues(cell):
				kinds[&"stairwell"] = true
				_mark(StringName(STAIRS % (_stairs.find(character) + 1)), _span(cell))
			continue
		var place := _place_of(character)
		if place:
			kinds[place] = true
			_paint_place(cell, rect, place)
			continue
		_paint_floor(cell, rect, character)
		if ChapterMap.is_location(character):
			var chest := &"open_chest" if _chapter.chest_is_open(character) else &"chest"
			kinds[chest] = true
			_mark(chest, Rect2i(cell, Vector2i.ONE))
		elif character == MapLegend.BELL:
			var bell := &"orange_bell" if _chapter.mechanisms.is_orange(cells) else &"blue_bell"
			kinds[bell] = true
			_mark(bell, Rect2i(cell, Vector2i.ONE))
		elif ChapterMap.is_slot(character) and not _chapter.block_cleared(character, cell):
			blocks.append(cell)
	if cells.has_point(_chapter.exit_cell):
		kinds[&"exit"] = true
		_mark(&"exit", Rect2i(_chapter.exit_cell, Vector2i(1, 2)))
	for cell: Vector2i in blocks:
		_image.fill_rect(Rect2i(cell * _side, Vector2i(_side, _side)).grow(1), INK)
	for cell: Vector2i in blocks:
		var kind := _map.block_at(cell)
		var rect := Rect2i(cell * _side, Vector2i(_side, _side))
		kinds[kind] = true
		_taken.append(rect.grow(1))
		paint_block(_image, rect, look_of(kind, _tones))
		if BLOCK_MARKS.has(kind) and not _continues(cell):
			_mark(BLOCK_MARKS[kind], _span(cell))


## Nome em PLACES do que há na casa, ou vazio.
static func _place_of(character: String) -> StringName:
	if character == MapLegend.DROP:
		return &"drop"
	return &"stairway" if character == MapLegend.STAIRWAY else &""


## A linha da ponta mais embaixo de uma escada entre andares, ou -1 se o mapa não a tem.
func _lowest(stairs: String) -> int:
	var cells := _map.find_all(stairs)
	return cells[-1].y if cells else -1


## A borda do buraco só aparece onde ele acaba.
func _paint_place(cell: Vector2i, rect: Rect2i, place: StringName) -> void:
	var look: Array = PLACES[place]
	if place != &"drop":
		paint_block(_image, rect, look)
		return
	_image.fill_rect(rect, look[2])
	for step: Vector2i in ChapterMap.STEPS:
		if _map.tile(cell + step) != MapLegend.DROP:
			var edge := Rect2i(rect.position, rect.size)
			edge.size = Vector2i(1, rect.size.y) if step.x else Vector2i(rect.size.x, 1)
			if step.x > 0 or step.y > 0:
				edge.position = rect.end - edge.size
			_image.fill_rect(edge, look[1])


## Se a casa é a continuação do bloqueio da esquerda ou do de cima.
func _continues(cell: Vector2i) -> bool:
	var character := _map.tile(cell)
	return (
		_map.tile(cell + Vector2i.LEFT) == character or _map.tile(cell + Vector2i.UP) == character
	)


## O retângulo de um bloqueio, a partir da primeira casa dele.
func _span(first: Vector2i) -> Rect2i:
	var character := _map.tile(first)
	var size := Vector2i.ONE
	while _map.tile(first + Vector2i(size.x, 0)) == character:
		size.x += 1
	while _map.tile(first + Vector2i(0, size.y)) == character:
		size.y += 1
	return Rect2i(first, size)


func _mark(clip: StringName, cells: Rect2i) -> void:
	_mark_at(clip, (Vector2(cells.position) + Vector2(cells.size) / 2.0) * _side)


## Um sinal com o meio neste pixel de arte.
func _mark_at(clip: StringName, middle: Vector2) -> void:
	marks.append([clip, middle.round() / ArtTexture.DENSITY])
	_take(middle)


func _take(middle: Vector2) -> void:
	_taken.append(Rect2i(Vector2i(middle.round()), Vector2i.ZERO).grow(MARK_ROOM))


## Piso no tom da altura, com a junta de cada par de casas, e a sombra da
## parede de cima.
func _paint_floor(cell: Vector2i, rect: Rect2i, character: String) -> void:
	var above := _map.tile(cell + Vector2i.UP)
	var top := Rect2i(rect.position, Vector2i(rect.size.x, 1))
	if character == MapLegend.HOLE or character == MapLegend.BLACK_HOLE:
		var is_black := character == MapLegend.BLACK_HOLE
		_image.fill_rect(rect, BLACK[1] if is_black else _depth)
		if above != character:
			top.size.y = 2
			_image.fill_rect(top, BLACK[0] if is_black else _tones[1])
		elif _has_clouds and posmod(cell.x * 5 + cell.y * 7, 13) == 0:
			_image.fill_rect(Rect2i(rect.position + Vector2i(1, 3), Vector2i(_side, 1)), CLOUD)
			_image.fill_rect(Rect2i(rect.position + Vector2i(3, 2), Vector2i(_side / 2, 1)), CLOUD)
		return
	var level := _map.height_level(cell)
	if level > 0:
		kinds[&"high"] = true
	var tone := FLOOR_TONES[level]
	_image.fill_rect(rect, _tones[tone])
	var joint := _tones[tone].lerp(_tones[tone - 1], 0.5)
	if cell.x % 2 == 0:
		_image.fill_rect(Rect2i(rect.position, Vector2i(1, rect.size.y)), joint)
	if cell.y % 2 == 0:
		_image.fill_rect(top, joint)
	if above == "#":
		top.size.y = 2
		_image.fill_rect(top, _tones[tone - 2])


## Topo escuro, mais escuro longe da sala, e a face clara onde a parede dá para
## ela.
func _paint_wall(cell: Vector2i, rect: Rect2i) -> void:
	var is_deep := true
	for near: Vector2i in ChapterMap.cells_in(Rect2i(cell, Vector2i.ONE).grow(1)):
		is_deep = is_deep and not _map.is_inside(near)
	_image.fill_rect(rect, _tones[WALL + (1 if is_deep else 2)])
	if _map.is_face(cell):
		var face := maxi(rect.size.y / 2, 2)
		var front := Rect2i(rect.position.x, rect.end.y - face, rect.size.x, face)
		_image.fill_rect(front, _tones[WALL + 4])
		front.size.y = 1
		_image.fill_rect(front, _tones[WALL + 5])
	for step: Vector2i in ChapterMap.STEPS:
		if _map.tile(cell + step) == " ":
			var edge := Rect2i(rect.position, Vector2i.ONE)
			edge.size = Vector2i(1, rect.size.y) if step.x else Vector2i(rect.size.x, 1)
			if step.x > 0 or step.y > 0:
				edge.position = rect.end - edge.size
			_image.fill_rect(edge, INK)
