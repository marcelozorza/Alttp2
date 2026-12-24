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
## As funções estáticas desenham em qualquer CanvasItem.

## O bloco de uma sala visitada e o da atual, da sombra à luz.
const VISITED: Array[Color] = [Color("5b688b"), Color("8290ac"), Color("b2bfd0")]
const CURRENT: Array[Color] = [Color("b97322"), Color("e6a531"), Color("fbd45e")]
## Largura do corredor entre duas salas, e o vão entre elas.
const CORRIDOR := 4.0 * ArtTexture.PIXEL
const GAP := Vector2(4.0, 3.0) * ArtTexture.PIXEL
## Pixels por casa no HUD, e o maior tamanho do mapa, que encolhe para caber.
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


## Fase do pisca: verdadeiro na metade acesa. Usa os passos de física do Godot,
## que seguem contando com o jogo parado e não dependem do monitor.
static func blink_on() -> bool:
	return Engine.get_physics_frames() / BLINK_TICKS % 2 == 0


## Pixels por casa com que o mapa do capítulo cabe no HUD.
static func scale_for(map: ChapterMap) -> float:
	return minf(HUD_SCALE, minf(HUD_SIZE.x / map.width, HUD_SIZE.y / map.height))


## As salas visitadas, um bloco por sala a partir de origin, com a sala lit acesa e
## scale pixels por casa.
static func draw_rooms(
	canvas: CanvasItem, chapter: Chapter, visited: Array, lit: Rect2i, origin: Vector2, scale: float
) -> void:
	for room: Rect2i in visited:
		var from := ArtTexture.pixel(Vector2(room.position) * scale)
		var to := ArtTexture.pixel(Vector2(room.end) * scale)
		var block := Rect2(origin + from, to - from - GAP)
		_draw_block(canvas, block, CURRENT if room == lit else VISITED)
		_draw_ways_out(canvas, chapter.map, room, block, scale)


## Os corredores que saem de uma sala, para quem não passou por eles saber que existem.
static func _draw_ways_out(
	canvas: CanvasItem, map: ChapterMap, room: Rect2i, block: Rect2, scale: float
) -> void:
	for side: Vector2i in ChapterMap.STEPS:
		for at: float in _openings(map, room, side):
			canvas.draw_rect(_corridor(block, side, at * scale), VISITED[0])


## Um bloco com a luz na beira de cima e a sombra na de baixo.
static func _draw_block(canvas: CanvasItem, block: Rect2, tones: Array[Color]) -> void:
	canvas.draw_rect(block, tones[1])
	var edge := Rect2(block.position, Vector2(block.size.x, ArtTexture.PIXEL))
	canvas.draw_rect(edge, tones[2])
	edge.position.y = block.end.y - ArtTexture.PIXEL
	canvas.draw_rect(edge, tones[0])


## O corredor que sai de um bloco pelo lado side, a at pixels do canto dele.
static func _corridor(block: Rect2, side: Vector2i, at: float) -> Rect2:
	var place := Rect2(block.position + Vector2(at, at), Vector2.ZERO).grow(CORRIDOR / 2.0)
	if side.x != 0:
		place.size.x = GAP.x
		place.position.x = block.end.x if side.x > 0 else block.position.x - GAP.x
	else:
		place.size.y = GAP.y
		place.position.y = block.end.y if side.y > 0 else block.position.y - GAP.y
	return Rect2(ArtTexture.pixel(place.position), place.size)


## Trechos abertos da divisa entre a sala e as vizinhas do lado side, pela distância em
## casas do canto da sala ao meio de cada trecho.
static func _openings(map: ChapterMap, room: Rect2i, side: Vector2i) -> Array[float]:
	if map != _openings_map:
		_openings_map = map
		_openings_cache.clear()
	var key := [room, side]
	if not _openings_cache.has(key):
		_openings_cache[key] = _measure_openings(map, room, side)
	return _openings_cache[key]


static func _measure_openings(map: ChapterMap, room: Rect2i, side: Vector2i) -> Array[float]:
	var along := side.abs()
	along = Vector2i(along.y, along.x)
	var length := room.size.x if along.x != 0 else room.size.y
	var inner := room.position
	if side.x > 0 or side.y > 0:
		inner += (room.size - Vector2i.ONE) * side
	var result: Array[float] = []
	var run_start := -1
	for i: int in length + 1:
		var open := false
		if i < length:
			var here := inner + along * i
			open = map.is_inside(here) and map.is_inside(here + side)
		if open and run_start < 0:
			run_start = i
		elif not open and run_start >= 0:
			result.append((run_start + i) / 2.0)
			run_start = -1
	return result
