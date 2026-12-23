class_name Minimap
extends RefCounted
## Minimapa do HUD (pedido de Marcelo em 2026-11-07): no canto inferior
## esquerdo, só as salas em que o personagem já esteve, um bloco por sala de
## uma tela, com a sala atual piscando. Fora de um capítulo não há mapa. O
## mapa inteiro, casa por casa, é a tela de mapa (ui/map_screen.gd).
##
## Desde 2026-11-08 (pedido de Marcelo) cada passagem entre salas aparece como
## um corredor que liga os dois blocos, também quando a sala do outro lado ainda
## não foi visitada, para mostrar as saídas. Passagem é um trecho da divisa em
## que as duas casas, uma de cada lado, não são parede, incluindo portas
## trancadas e bloqueios.
##
## As funções estáticas desenham em qualquer CanvasItem.

## O bloco de uma sala visitada e o da atual, da sombra à luz.
const VISITED: Array[Color] = [Color("5b688b"), Color("8290ac"), Color("b2bfd0")]
const CURRENT: Array[Color] = [Color("b97322"), Color("e6a531"), Color("fbd45e")]
## Largura do corredor entre duas salas, e o vão entre elas.
const CORRIDOR := 4.0 * ArtTexture.PIXEL
const GAP := Vector2(4.0, 3.0) * ArtTexture.PIXEL
## Pixels por sala de uma tela no HUD.
const HUD_CELL := Vector2(20.0, 10.0)
## Passos de física de cada fase do pisca.
const BLINK_TICKS := 20

## Aberturas já calculadas, por tela e lado, do mapa em _openings_map. O
## desenho em texto não muda durante o capítulo, então cada divisa é medida
## uma vez só, e não a cada quadro para cada sala visitada (lag no PC,
## 2026-11-20).
static var _openings_cache := {}
static var _openings_map: ChapterMap


## Fase do pisca: verdadeiro na metade acesa. Usa os passos de física do Godot,
## que seguem contando com o jogo parado e não dependem do monitor.
static func blink_on() -> bool:
	return Engine.get_physics_frames() / BLINK_TICKS % 2 == 0


## Tamanho em pixels da grade de salas do capítulo, com cell pixels por sala.
static func rooms_size(chapter: Chapter, cell: Vector2) -> Vector2:
	return Vector2(ChapterRooms.screens_of(chapter.map)) * cell


## As salas visitadas, um bloco por sala de uma tela a partir de origin, com a
## sala lit acesa.
static func draw_rooms(
	canvas: CanvasItem,
	chapter: Chapter,
	visited: Array,
	lit: Rect2i,
	origin: Vector2,
	cell: Vector2
) -> void:
	for room: Rect2i in visited:
		var corner := origin + Vector2(room.position) * cell
		var block := Rect2(corner, Vector2(room.size) * cell - GAP)
		_draw_block(canvas, block, CURRENT if room == lit else VISITED)
		for screen: Vector2i in ChapterMap.cells_in(room):
			block = Rect2(origin + Vector2(screen) * cell, cell - GAP)
			_draw_ways_out(canvas, chapter.map, room, screen, block)


## Os corredores que saem de uma tela para fora da sala.
static func _draw_ways_out(
	canvas: CanvasItem, map: ChapterMap, room: Rect2i, screen: Vector2i, block: Rect2
) -> void:
	for side: Vector2i in ChapterMap.STEPS:
		if room.has_point(screen + side):
			continue
		for at: float in _openings(map, screen, side):
			canvas.draw_rect(_corridor(block, side, at), VISITED[0])


## Um bloco com a luz na beira de cima e a sombra na de baixo.
static func _draw_block(canvas: CanvasItem, block: Rect2, tones: Array[Color]) -> void:
	canvas.draw_rect(block, tones[1])
	var edge := Rect2(block.position, Vector2(block.size.x, ArtTexture.PIXEL))
	canvas.draw_rect(edge, tones[2])
	edge.position.y = block.end.y - ArtTexture.PIXEL
	canvas.draw_rect(edge, tones[0])


## O corredor que sai de um bloco pelo lado side, na fração at dele.
static func _corridor(block: Rect2, side: Vector2i, at: float) -> Rect2:
	var place := Rect2(block.position + block.size * at, Vector2.ZERO).grow(CORRIDOR / 2.0)
	if side.x != 0:
		place.size.x = GAP.x
		place.position.x = block.end.x if side.x > 0 else block.position.x - GAP.x
	else:
		place.size.y = GAP.y
		place.position.y = block.end.y if side.y > 0 else block.position.y - GAP.y
	return Rect2(ArtTexture.pixel(place.position), place.size)


## Trechos abertos da divisa entre a tela e a vizinha do lado side, como a
## fração do lado (0 a 1) onde fica o meio de cada trecho.
static func _openings(map: ChapterMap, screen: Vector2i, side: Vector2i) -> Array[float]:
	if map != _openings_map:
		_openings_map = map
		_openings_cache.clear()
	var key := Vector4i(screen.x, screen.y, side.x, side.y)
	if not _openings_cache.has(key):
		_openings_cache[key] = _measure_openings(map, screen, side)
	return _openings_cache[key]


static func _measure_openings(map: ChapterMap, screen: Vector2i, side: Vector2i) -> Array[float]:
	var room_tiles := ChapterRooms.ROOM_TILES
	var along := Vector2i(abs(side.y), abs(side.x))
	var length := room_tiles.x if along.x != 0 else room_tiles.y
	var start := screen * room_tiles
	var inner := start
	if side.x > 0:
		inner.x += room_tiles.x - 1
	elif side.y > 0:
		inner.y += room_tiles.y - 1
	var result: Array[float] = []
	var run_start := -1
	for i in range(length + 1):
		var open := false
		if i < length:
			var here := inner + along * i
			open = map.is_inside(here) and map.is_inside(here + side)
		if open and run_start < 0:
			run_start = i
		elif not open and run_start >= 0:
			result.append((run_start + i) / 2.0 / length)
			run_start = -1
	return result
