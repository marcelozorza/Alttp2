class_name MapPainter
## Pinta o mapa da dungeon casa por casa numa imagem só, em pixels de arte.
##
## O mapa muda pouco enquanto a tela está aberta, então ele é pintado uma vez,
## ao abrir, e a tela só mostra a imagem. Desenhar cada casa a cada quadro
## custava milhares de pedidos à placa de vídeo.

## Chão comum, chão alto e chão mais alto.
const FLOOR_COLORS: Array[Color] = [Color("b5a48c"), Color("dccfab"), Color("f5edcf")]
const FLOOR_SHADE := 0.94
const WALL_COLOR := Color("3e486a")
const WALL_FACE := Color("5b688b")
const WALL_DARK := Color("282f4a")
## Buraco no chão (world/hole_field.gd).
const HOLE_COLOR := Color("08060c")
## Abismo, com um tom azulado da névoa, e os bloqueios da coleira de fusão:
## muralha de ferro e gelo eterno.
const ABYSS_COLOR := Color("1b1036")
const UNSEEN_COLOR := Color("282736")
const UNSEEN_LINE := Color("403f54")
const INK := Color("120d18")
const CHEST_COLOR := Color("e6a531")
const CHEST_LIGHT := Color("fff4b8")
## O baú aberto é o mesmo dourado bem mais escuro, pedido de Marcelo, para não
## se confundir com o chão.
const CHEST_OPEN_COLOR := Color("80431f")
const SKULL_COLOR := Color("fffbec")
const BLOCK_COLORS := {
	ChapterMap.Block.CRACKED: Color("de8037"),
	ChapterMap.Block.BOARDED: Color("965f3c"),
	ChapterMap.Block.ICE: Color("8bc0e4"),
	ChapterMap.Block.THICK_ICE: Color("33629f"),
	ChapterMap.Block.IRON_WALL: Color("5d5f7a"),
	ChapterMap.Block.ETERNAL_ICE: Color("1f3a72"),
	ChapterMap.Block.LEDGE: Color("4b3f52"),
	ChapterMap.Block.TALL_LEDGE: Color("4b3f52"),
	ChapterMap.Block.LOCKED: Color("d43d40"),
	ChapterMap.Block.BOSS_DOOR: Color("aa83e2"),
	ChapterMap.Block.GATE: Color("7d7596"),
}
const BOSS_CHARACTERS := ["*", "&", "%", "$"]
## Lado da caveira do chefe, em casas.
const SKULL_CELLS := 3.0


## O mapa inteiro, com side pixels de arte por casa. As salas ainda não vistas
## são blocos escuros, sem nada dentro.
static func paint(chapter: Chapter, side: int) -> ArtTexture:
	var map := chapter.map
	# Um múltiplo de 3 pixels de arte, para o tamanho no mundo ser inteiro.
	var size := Vector2i(map.width, map.height) * side
	size = Vector2i(ceili(size.x / 3.0), ceili(size.y / 3.0)) * 3
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	var visited := {}
	for room: Rect2i in chapter.visited_rooms():
		visited[room] = true
	var room_tiles := chapter.room_tiles()
	var drawn := {}
	for sy: int in ceili(float(map.height) / room_tiles.y):
		for sx: int in ceili(float(map.width) / room_tiles.x):
			var room := chapter.room_at(Vector2i(sx, sy))
			var cells := Rect2i(room.position * room_tiles, room.size * room_tiles)
			if drawn.has(room) or not _room_exists(map, cells):
				continue
			drawn[room] = true
			if visited.has(room):
				_paint_room(image, chapter, cells, side)
			else:
				_paint_unseen(image, Rect2i(cells.position * side, cells.size * side), side)
	for character: String in BOSS_CHARACTERS:
		var cell := map.find(character)
		if cell != ChapterMap.NO_CELL:
			var skull := roundi(SKULL_CELLS * side)
			paint_skull(
				image, cell * side + (Vector2i(side, side) - Vector2i(skull, skull)) / 2, skull
			)
	return ArtTexture.from_image(image, size * 2 / 3)


## Se a sala tem alguma casa no mapa. Telas vazias da grade não são salas.
static func _room_exists(map: ChapterMap, cells: Rect2i) -> bool:
	for y: int in range(cells.position.y, cells.end.y):
		for x: int in range(cells.position.x, cells.end.x):
			if map.tile(Vector2i(x, y)) != " ":
				return true
	return false


static func _paint_unseen(image: Image, rect: Rect2i, side: int) -> void:
	image.fill_rect(rect, INK)
	image.fill_rect(rect.grow(-1), UNSEEN_LINE)
	image.fill_rect(rect.grow(-2), UNSEEN_COLOR)
	# Hachura larga, para se ver que falta explorar.
	var inner := rect.grow(-2)
	for y: int in range(inner.position.y, inner.end.y):
		for x: int in range(inner.position.x, inner.end.x):
			if posmod(x + y, side * 2) < 2:
				image.set_pixel(x, y, UNSEEN_LINE)


static func _paint_room(image: Image, chapter: Chapter, cells: Rect2i, side: int) -> void:
	var map := chapter.map
	for y: int in range(cells.position.y, cells.end.y):
		for x: int in range(cells.position.x, cells.end.x):
			var cell := Vector2i(x, y)
			var character := map.tile(cell)
			if character == " ":
				continue
			var rect := Rect2i(cell * side, Vector2i(side, side))
			if character == "#":
				_paint_wall(image, map, cell, rect)
				continue
			var block := _block_at(chapter, map, cell)
			if block == ChapterMap.Block.LEDGE or block == ChapterMap.Block.TALL_LEDGE:
				image.fill_rect(rect, BLOCK_COLORS[block])
			elif BLOCK_COLORS.has(block):
				paint_block(image, rect, BLOCK_COLORS[block])
			else:
				_paint_floor(image, map, cell, rect)
			if ChapterMap.is_location(character):
				paint_chest(image, rect, chapter.chest_is_open(character))


static func _paint_floor(image: Image, map: ChapterMap, cell: Vector2i, rect: Rect2i) -> void:
	var character := map.tile(cell)
	if character == MapLegend.HOLE:
		image.fill_rect(rect, HOLE_COLOR)
		return
	if character == MapLegend.ABYSS:
		image.fill_rect(rect, ABYSS_COLOR)
		return
	var color := FLOOR_COLORS[map.height_level(cell)]
	if posmod(cell.x + cell.y, 2) == 1:
		color = Color(color.r * FLOOR_SHADE, color.g * FLOOR_SHADE, color.b * FLOOR_SHADE)
	image.fill_rect(rect, color)
	# Sombra da parede de cima.
	if map.tile(cell + Vector2i.UP) == "#":
		image.fill_rect(Rect2i(rect.position, Vector2i(rect.size.x, 1)), color.darkened(0.35))


## Topo escuro e, onde a parede dá para a sala, a face clara embaixo.
static func _paint_wall(image: Image, map: ChapterMap, cell: Vector2i, rect: Rect2i) -> void:
	image.fill_rect(rect, WALL_COLOR)
	var below := map.tile(cell + Vector2i.DOWN)
	if below != "#" and below != " ":
		var face := maxi(rect.size.y / 2, 2)
		var top := rect.end.y - face
		image.fill_rect(Rect2i(rect.position.x, top, rect.size.x, face), WALL_FACE)
		image.fill_rect(Rect2i(rect.position.x, rect.end.y - 1, rect.size.x, 1), WALL_DARK)
	for step: Vector2i in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
		if map.tile(cell + step) == " ":
			var edge := Rect2i(rect.position, Vector2i.ONE)
			edge.size = Vector2i(1, rect.size.y) if step.x else Vector2i(rect.size.x, 1)
			if step.x > 0 or step.y > 0:
				edge.position = rect.end - edge.size
			image.fill_rect(edge, INK)


## Tipo do bloqueio ainda no lugar, ou -1 se a casa está livre.
static func _block_at(chapter: Chapter, map: ChapterMap, cell: Vector2i) -> int:
	var character := map.tile(cell)
	if ChapterMap.is_slot(character) and not chapter.block_cleared(character, cell):
		return map.block_type(character)
	return -1


## Bloqueio com borda escura e um filete claro em cima.
static func paint_block(image: Image, rect: Rect2i, color: Color) -> void:
	image.fill_rect(rect, color.darkened(0.45))
	image.fill_rect(rect.grow(-1), color)
	image.fill_rect(
		Rect2i(rect.position + Vector2i.ONE, Vector2i(rect.size.x - 2, 1)), color.lightened(0.4)
	)


static func paint_chest(image: Image, rect: Rect2i, is_open: bool) -> void:
	image.fill_rect(rect, INK)
	var inner := rect.grow(-1)
	image.fill_rect(inner, CHEST_OPEN_COLOR if is_open else CHEST_COLOR)
	if not is_open:
		image.fill_rect(Rect2i(inner.position, Vector2i(inner.size.x, 1)), CHEST_LIGHT)
		var middle := inner.position + inner.size / 2
		image.fill_rect(Rect2i(inner.position.x, middle.y, inner.size.x, 1), INK)


## Caveira do chefe num quadrado de lado side: crânio, mandíbula e dois olhos.
static func paint_skull(image: Image, corner: Vector2i, side: int) -> void:
	var parts: Array[Rect2i] = [_share(corner, side, Rect2(0.16, 0.07, 0.68, 0.53))]
	parts.append(_share(corner, side, Rect2(0.28, 0.58, 0.44, 0.30)))
	for part: Rect2i in parts:
		image.fill_rect(part.grow(1), INK)
	for part: Rect2i in parts:
		image.fill_rect(part, SKULL_COLOR)
	for left: float in [0.27, 0.55]:
		image.fill_rect(_share(corner, side, Rect2(left, 0.27, 0.18, 0.18)), INK)


## Pedaço de um quadrado, com o lugar e o tamanho em fração do lado.
static func _share(corner: Vector2i, side: int, part: Rect2) -> Rect2i:
	var at := Vector2i((part.position * side).round())
	var size := Vector2i((part.size * side).round())
	return Rect2i(corner + at, size.max(Vector2i.ONE))


## Amostra de um item da legenda, com side pixels de arte de lado.
static func sample(kind: String, side: int) -> ArtTexture:
	var image := Image.create_empty(side, side, false, Image.FORMAT_RGBA8)
	var rect := Rect2i(0, 0, side, side)
	var blocks := {
		"locked": ChapterMap.Block.LOCKED,
		"boss_door": ChapterMap.Block.BOSS_DOOR,
		"cracked": ChapterMap.Block.CRACKED,
		"ice": ChapterMap.Block.ICE,
		"thick_ice": ChapterMap.Block.THICK_ICE,
		"ledge": ChapterMap.Block.LEDGE,
		"gate": ChapterMap.Block.GATE,
	}
	match kind:
		"chest", "open_chest":
			paint_chest(image, rect, kind == "open_chest")
		"skull":
			paint_skull(image, Vector2i.ZERO, side)
		"player":
			image.fill_rect(rect, INK)
			image.fill_rect(rect.grow(-1), Color.WHITE)
		"high":
			image.fill_rect(rect, INK)
			image.fill_rect(rect.grow(-1), FLOOR_COLORS[1])
		_:
			paint_block(image, rect, BLOCK_COLORS[blocks[kind]])
	return ArtTexture.from_image(image, Vector2i(side, side) * 2 / 3)
