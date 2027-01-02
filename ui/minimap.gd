class_name Minimap
extends RefCounted
## Minimapa do HUD (pedido de Marcelo em 2026-11-07): no canto inferior
## esquerdo, só as salas em que o personagem já esteve, um bloco por sala, do
## tamanho dela, com a sala atual piscando. Fora de um capítulo não há mapa. O
## mapa inteiro, casa por casa, é a tela de mapa (ui/map_screen.gd).
##
## Desde 2026-11-08 (pedido de Marcelo) cada passagem entre salas aparece como
## um corredor que liga os dois blocos, também quando a sala do outro lado ainda
## não foi visitada, para mostrar as saídas. Passagem é um trecho da divisa em
## que as duas casas, uma de cada lado, não são parede, incluindo portas
## trancadas e bloqueios.
##
## Numa dungeon de mais de um andar, só aparecem as salas do andar em que ele está, como no mapa
## da pausa (2027-01-01, ui/map_floors.gd).
##
## É a miniatura do pergaminho da tela de mapa: salas nas cores que têm no jogo, em
## contorno de tinta, e papel vazio no lugar das que faltam. O papel e as salas viram
## uma imagem só, refeita quando algo novo aparece, e o pisca só pinta a sala atual por
## cima dela. Todas as medidas daqui são em pixels de arte.
##
## Numa dungeon escura o papel claro era a maior mancha de luz da tela, e o olho passava por
## ele antes de achar o Giorgino. Nela o papel fica na sombra, e as salas é que clareiam.

## O papel, a tinta do contorno e os dois lados de uma dobra dele, nas dungeons claras e nas
## escuras.
const PAPERS: Dictionary[bool, ArtTexture] = {
	false: preload("res://art/minimap_paper.res"),
	true: preload("res://art/minimap_paper_dark.res"),
}
const INKS: Dictionary[bool, Color] = {false: Color("4a2c2a"), true: Color("2d1d28")}
const FOLDS: Dictionary[bool, Array] = {
	false: [Color("a67b50"), Color("d4b485")], true: [Color("452d33"), Color("81604e")]
}
## Os tons do piso da sala, da sombra à luz, no tema dela, e os da sala atual acesa.
const TONES: Array[int] = [2, 3, 5]
const CURRENT: Array[Color] = [Color("b97322"), Color("fbd45e"), Color("fff4b8")]
## A luminância que separa claro de escuro: a do tom do meio do piso diz se a dungeon é
## escura, e no papel escuro a sala usa o primeiro tom do piso dela que passa daqui.
const BRIGHT := 0.5
## Cor do corredor com uma porta ainda fechada, a mesma do mapa (pedido de Marcelo).
const DOORS := {
	ChapterMap.Block.LOCKED: MapPainter.BLOCKS[ChapterMap.Block.LOCKED][2],
	ChapterMap.Block.BOSS_DOOR: MapPainter.BLOCKS[ChapterMap.Block.BOSS_DOOR][2],
}
## Quantas casas para dentro da sala, a partir da divisa, uma porta pode estar.
const DOOR_DEPTH := 3
## Vão entre duas salas, largura do corredor que o atravessa, com o traço dos dois lados,
## e a margem do papel em volta das salas.
const GAP := Vector2i(4, 3)
const CORRIDOR := 6
const MARGIN := 9
## Entre duas passagens, o pilar mais fino que ainda se vê como pilar.
const PILLAR := 4
## Pixels do mundo por casa no HUD, e o maior tamanho do mapa, que encolhe para caber.
const HUD_SCALE := 1.0
const HUD_SIZE := Vector2(100.0, 60.0)
## Passos de física de cada fase do pisca.
const BLINK_TICKS := 20

## Aberturas já calculadas, por sala e lado, do mapa em _openings_map. O
## desenho em texto não muda durante o capítulo, então cada divisa é medida
## uma vez só, e não a cada quadro para cada sala visitada (lag no PC,
## 2026-11-20).
static var _openings_cache := {}
static var _openings_map: ChapterMap
static var _papers: Dictionary[bool, Image] = {}

## O papel com as salas, e o tamanho dele no mundo.
var texture: ArtTexture
var size := Vector2.ZERO

var _chapter: Chapter
var _is_dark := false
## Pixels de arte por casa, e a casa do mapa que fica no canto do papel.
var _side := 1.0
var _corner := Vector2.ZERO


## Uma passagem da divisa: a distância em casas do canto da sala ao meio dela, a casa do
## meio, do lado de fora, e a da porta que a fecha, se há uma.
class Opening:
	var at := 0.0
	var beyond := ChapterMap.NO_CELL
	var door := ChapterMap.NO_CELL


func _init(chapter: Chapter) -> void:
	var map := chapter.map
	_chapter = chapter
	var theme := (chapter.get_node(^"MapView") as MapView).theme
	_is_dark = theme.colors[TONES[1]].get_luminance() < BRIGHT
	var window := Rect2(0.0, 0.0, map.width, map.height)
	var rooms: Array = chapter.rooms.visited.keys()
	var floors := MapFloors.of(chapter)
	if floors.has_many():
		var level := floors.level_of(chapter.rooms.current)
		window = floors.window_of(level)
		rooms = rooms.filter(func(room: Rect2i) -> bool: return floors.level_of(room) == level)
	_corner = window.position
	_side = minf(HUD_SCALE, minf(HUD_SIZE.x / window.size.x, HUD_SIZE.y / window.size.y))
	_side *= ArtTexture.DENSITY
	var whole := Vector2i((window.size * _side).round())
	whole += Vector2i.ONE * 2 * MARGIN
	size = Vector2(whole) / ArtTexture.DENSITY
	var image := _cut_paper(whole)
	for room: Rect2i in rooms:
		_fill_room(_block(room), _tones_of(room), INKS[_is_dark], image.fill_rect)
	# A tinta de todos os corredores antes do chão, para um não riscar o do lado, e as
	# portas por último, para o corredor da sala vizinha não as cobrir.
	var grounds := {}
	var doors := {}
	for room: Rect2i in rooms:
		_ink_ways_out(image, room, grounds, doors)
	for ways: Dictionary in [grounds, doors]:
		for way: Rect2i in ways:
			image.fill_rect(way, ways[way])
	texture = _to_texture(image)


## Fase do pisca: verdadeiro na metade acesa. Usa os passos de física do Godot,
## que seguem contando com o jogo parado e não dependem do monitor.
static func blink_on() -> bool:
	return Engine.get_physics_frames() / BLINK_TICKS % 2 == 0


## Desenha o minimapa com o canto em origin e, se houver, a sala lit acesa.
func draw(canvas: CanvasItem, origin: Vector2, lit: Rect2i) -> void:
	canvas.draw_texture(texture, origin)
	if lit.has_area():
		_light_up(canvas, origin, lit)


func _light_up(canvas: CanvasItem, origin: Vector2, lit: Rect2i) -> void:
	var fill := func(place: Rect2i, color: Color) -> void:
		var corner := origin + Vector2(place.position) / ArtTexture.DENSITY
		canvas.draw_rect(Rect2(corner, Vector2(place.size) / ArtTexture.DENSITY), color)
	_fill_room(_block(lit), CURRENT, Color.TRANSPARENT, fill)


## Lugar de uma sala no papel, já com o vão que a separa das vizinhas.
func _block(room: Rect2i) -> Rect2i:
	var from := Vector2i(((Vector2(room.position) - _corner) * _side).round())
	var to := Vector2i(((Vector2(room.end) - _corner) * _side).round())
	return Rect2i(from + Vector2i.ONE * MARGIN, to - from - GAP)


func _tones_of(room: Rect2i) -> Array[Color]:
	var colors := _chapter.theme_of(room.position).colors
	var steps := TONES
	if _is_dark:
		var last := DungeonTheme.RAMP - 1
		var step := TONES[1]
		while step < last and colors[step].get_luminance() < BRIGHT:
			step += 1
		steps = [step - 1, step, mini(step + 1, last)]
	var tones: Array[Color] = []
	tones.assign(steps.map(func(tone: int) -> Color: return colors[tone]))
	return tones


## Um bloco com a luz na beira de cima e a sombra na de baixo. Sem tinta, só o miolo dele.
func _fill_room(block: Rect2i, tones: Array[Color], ink: Color, fill: Callable) -> void:
	if ink.a > 0.0:
		fill.call(block, ink)
	var inner := block.grow(-1)
	fill.call(inner, tones[1])
	fill.call(Rect2i(inner.position, Vector2i(inner.size.x, 1)), tones[2])
	fill.call(Rect2i(inner.position.x, inner.end.y - 1, inner.size.x, 1), tones[0])


## A tinta dos corredores que saem de uma sala, para quem não passou por eles saber que
## existem. O lugar e a cor do chão de cada um vão para grounds, ou para doors se uma porta
## o fecha.
func _ink_ways_out(image: Image, room: Rect2i, grounds: Dictionary, doors: Dictionary) -> void:
	var block := _block(room)
	var floor_tone := _tones_of(room)[1]
	for side: Vector2i in ChapterMap.STEPS:
		# O chão entra pelo contorno das duas salas.
		var reach := side.abs() * 2 - Vector2i.ONE
		var last := Rect2i()
		for opening: Opening in _openings(_chapter.map, room, side):
			var next := _block(_chapter.rooms.of_cell(opening.beyond))
			var place := _corridor(block, next, side, opening.at * _side)
			image.fill_rect(place, INKS[_is_dark])
			var way := place.grow_individual(reach.x, reach.y, reach.x, reach.y)
			var tone := _door_tone(opening.door)
			if tone.a > 0.0:
				doors[way] = tone
				continue
			# Duas passagens com um pilar fino no meio viram uma, ou ele seria só um risco.
			if way.grow(PILLAR).intersects(last):
				way = way.merge(last)
			grounds[way] = floor_tone
			last = way


## A cor da porta de uma casa, ou transparente se ela já se abriu ou não há nenhuma.
func _door_tone(cell: Vector2i) -> Color:
	if cell == ChapterMap.NO_CELL or _chapter.block_cleared(_chapter.map.tile(cell), cell):
		return Color.TRANSPARENT
	return DOORS[_chapter.map.block_at(cell)]


## O corredor que sai de um bloco para o vizinho pelo lado side, a at pixels do canto
## dele. Perto de uma quina, ele se afasta dela até caber na frente dos dois.
static func _corridor(block: Rect2i, next: Rect2i, side: Vector2i, at: float) -> Rect2i:
	var middle := roundi(at) - CORRIDOR / 2
	var place := Rect2i(block.position + Vector2i(middle, middle), Vector2i.ONE * CORRIDOR)
	var low := block.position.max(next.position)
	var high := (block.end.min(next.end) - place.size).max(low)
	place.position = place.position.clamp(low, high)
	if side.x != 0:
		place.size.x = GAP.x
		place.position.x = block.end.x if side.x > 0 else block.position.x - GAP.x
	else:
		place.size.y = GAP.y
		place.position.y = block.end.y if side.y > 0 else block.position.y - GAP.y
	return place


## O papel no tamanho pedido: as quatro quinas do maior, que se encontram nas dobras.
func _cut_paper(whole: Vector2i) -> Image:
	if not _papers.has(_is_dark):
		_papers[_is_dark] = PAPERS[_is_dark].get_image()
	var paper := _papers[_is_dark]
	var image := Image.create_empty(whole.x, whole.y, false, Image.FORMAT_RGBA8)
	var near := whole / 2
	var far := whole - near
	var end := paper.get_size() - far
	image.blit_rect(paper, Rect2i(Vector2i.ZERO, near), Vector2i.ZERO)
	image.blit_rect(paper, Rect2i(end.x, 0, far.x, near.y), Vector2i(near.x, 0))
	image.blit_rect(paper, Rect2i(0, end.y, near.x, far.y), Vector2i(0, near.y))
	image.blit_rect(paper, Rect2i(end, far), near)
	var tones: Array = FOLDS[_is_dark]
	for line: int in tones.size():
		var fold := near - Vector2i.ONE * line
		image.fill_rect(Rect2i(fold.x, MARGIN / 2, 1, whole.y - MARGIN), tones[line])
		image.fill_rect(Rect2i(MARGIN / 2, fold.y, whole.x - MARGIN, 1), tones[line])
	return image


## A textura tem lados múltiplos de 3, com a sobra vazia à direita e embaixo.
static func _to_texture(image: Image) -> ArtTexture:
	var cell := (image.get_size() + Vector2i(2, 2)) / 3
	image.crop(cell.x * 3, cell.y * 3)
	return ArtTexture.from_image(image, cell * 2)


## Trechos abertos da divisa entre a sala e as vizinhas do lado side.
static func _openings(map: ChapterMap, room: Rect2i, side: Vector2i) -> Array[Opening]:
	if map != _openings_map:
		_openings_map = map
		_openings_cache.clear()
	var key := [room, side]
	if not _openings_cache.has(key):
		_openings_cache[key] = _measure_openings(map, room, side)
	return _openings_cache[key]


static func _measure_openings(map: ChapterMap, room: Rect2i, side: Vector2i) -> Array[Opening]:
	var along := side.abs()
	along = Vector2i(along.y, along.x)
	var length := room.size.x if along.x != 0 else room.size.y
	var inner := room.position
	if side.x > 0 or side.y > 0:
		inner += (room.size - Vector2i.ONE) * side
	var result: Array[Opening] = []
	var run_start := -1
	for i: int in length + 1:
		var here := inner + along * i
		var open := i < length and map.is_inside(here) and map.is_inside(here + side)
		if open and run_start < 0:
			run_start = i
		elif not open and run_start >= 0:
			var opening := Opening.new()
			var middle := inner + along * ((run_start + i) / 2)
			opening.at = (run_start + i) / 2.0
			opening.beyond = middle + side
			opening.door = _door_near(map, middle, side)
			result.append(opening)
			run_start = -1
	return result


## A casa da porta logo depois da divisa, para dentro da sala, ou NO_CELL.
static func _door_near(map: ChapterMap, from: Vector2i, side: Vector2i) -> Vector2i:
	for step: int in DOOR_DEPTH:
		var cell := from - side * step
		if ChapterMap.is_slot(map.tile(cell)) and DOORS.has(map.block_at(cell)):
			return cell
	return ChapterMap.NO_CELL
