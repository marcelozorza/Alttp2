class_name MapView
extends Node2D
## Desenha o mapa de uma dungeon: chão, paredes, sombras, buracos e enfeites.
##
## Cada sala é um nó próprio, e o motor pula as que estão fora da tela. Todas
## as casas de uma sala vêm do atlas do tema (TileAtlas), então a sala inteira
## é um pedido de desenho só, montado uma vez. O fundo dos buracos fica embaixo,
## num nó à parte (PitCanvas), porque se mexe.
##
## A parede é vista de cima e de frente: a casa com chão ao sul mostra a face,
## e as outras mostram só o topo. O lugar das tochas, das colunas e dos outros
## enfeites vem do RoomDecor.

const ROOM_TILES := ChapterRooms.ROOM_TILES
## As poças, em casas (RoomDecor), a gota que cai nelas e a pausa entre uma e
## outra, em ticks.
const POOLS := preload("res://art/pools.res")
const LEAK := preload("res://art/leak.res")
const LEAK_REST := 180
## Alcance do clarão de uma tocha e o da luz de uma janela, em pixels.
const TORCH_REACH := 170.0
const WINDOW_REACH := 76.0
## Do canto do desenho dos raios de sol ao ponto em que eles batem.
const BEAM_FOOT := Vector2(150.0, 200.0)
## Ticks em que os raios enfraquecem e voltam, e quanto perdem.
const BEAM_BEAT := 420.0
const BEAM_FADE := 0.35
const DIAGONALS := {
	Vector2i(1, -1): TileAtlas.SHADOW_NE,
	Vector2i(1, 1): TileAtlas.SHADOW_SE,
	Vector2i(-1, 1): TileAtlas.SHADOW_SW,
	Vector2i(-1, -1): TileAtlas.SHADOW_NW,
}
const SIDE_SHADOWS := {
	Vector2i.UP: TileAtlas.SHADOW_N,
	Vector2i.RIGHT: TileAtlas.SHADOW_E,
	Vector2i.DOWN: TileAtlas.SHADOW_S,
	Vector2i.LEFT: TileAtlas.SHADOW_W,
}

var map: ChapterMap
## Tema da dungeon e, em room_themes, o das telas que fogem dele, por posição
## da tela em telas de 20 por 10.
var theme: DungeonTheme
var room_themes := {}
## Salas da dungeon. Sem isto, cada tela é uma.
var rooms := ChapterRooms.new([])
## O que clareia as salas, para a iluminação: [posição, alcance, cor, tremor].
var lights: Array[Array] = []
## Os enfeites de cada sala montada.
var decors: Array[RoomDecor] = []

## Materiais do fundo dos buracos, pela textura das nuvens.
var _pit_looks := {}
var _beams: Array[Sprite2D] = []
## Material das luzes, que somam em vez de cobrir.
var _adds := CanvasItemMaterial.new()


## Uma sala. Desenha o que é fixo.
class RoomCanvas:
	extends Node2D

	var view: MapView
	var decor: RoomDecor

	func _draw() -> void:
		view.paint_room(self, decor)


## A luz das janelas e do sol numa sala, somada ao piso.
class GlowCanvas:
	extends Node2D

	var glows: Array[Array] = []

	func _draw() -> void:
		for glow: Array in glows:
			draw_texture(glow[0], glow[1])


func _init() -> void:
	_adds.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD


func _process(_delta: float) -> void:
	for look: ShaderMaterial in _pit_looks.values():
		look.set_shader_parameter(&"seconds", Clock.tick / 60.0)
	for beam: Sprite2D in _beams:
		var wave := sin(Clock.tick / BEAM_BEAT * TAU + beam.position.x)
		beam.modulate.a = 1.0 - BEAM_FADE * (0.5 + 0.5 * wave)


## O material do fundo dos buracos, um só para todas as salas.
func pit_look(clouds: Texture2D) -> ShaderMaterial:
	if not _pit_looks.has(clouds):
		_pit_looks[clouds] = PitCanvas.make_look(clouds)
	return _pit_looks[clouds]


## Remonta as salas. Chamado depois de definir map e theme.
func refresh() -> void:
	for child: Node in get_children():
		child.queue_free()
	lights.clear()
	decors.clear()
	_beams.clear()
	if not map:
		return
	if not theme:
		theme = DungeonTheme.stone()
	for y: int in ceili(float(map.height) / ROOM_TILES.y):
		for x: int in ceili(float(map.width) / ROOM_TILES.x):
			var screen := Vector2i(x, y)
			var room := rooms.room_at(screen)
			# Uma sala de várias telas é montada na primeira delas.
			if room.position == screen:
				_build(Rect2i(room.position * ROOM_TILES, room.size * ROOM_TILES), theme_at(screen))


func _build(area: Rect2i, look: DungeonTheme) -> void:
	if _is_empty(area):
		return
	PitCanvas.add_to(self, area, look)
	var room := RoomCanvas.new()
	room.view = self
	room.decor = RoomDecor.new(map, area, look)
	add_child(room)
	decors.append(room.decor)
	_add_loops(room)
	_add_daylight(room)


## Tema de uma tela, na posição dela em telas.
func theme_at(screen: Vector2i) -> DungeonTheme:
	return room_themes.get(screen, theme)


## Tema de uma casa, para os bloqueios feitos da parede da sala.
func theme_of(cell: Vector2i) -> DungeonTheme:
	return theme_at(Vector2i((Vector2(cell) / Vector2(ROOM_TILES)).floor()))


## Quanto o piso de uma casa reflete, de 0 a 1. O tapete não brilha.
func shine_at(cell: Vector2i) -> float:
	var shine := theme_of(cell).shine
	if shine == 0.0 or not map.is_firm(cell):
		return 0.0
	for decor: RoomDecor in decors:
		if decor.look.rug and decor.emblem.has_point(cell):
			return 0.0
	return shine


func _is_empty(area: Rect2i) -> bool:
	for y: int in range(area.position.y, area.end.y):
		for x: int in range(area.position.x, area.end.x):
			if map.tile(Vector2i(x, y)) != " ":
				return false
	return true


## Pinta uma sala: primeiro o chão e as paredes, depois os enfeites.
func paint_room(canvas: CanvasItem, decor: RoomDecor) -> void:
	var look := decor.look
	var cells: Array[Vector2i] = []
	for y: int in range(decor.area.position.y, decor.area.end.y):
		for x: int in range(decor.area.position.x, decor.area.end.x):
			if map.tile(Vector2i(x, y)) != " ":
				cells.append(Vector2i(x, y))
	for cell: Vector2i in cells:
		if map.is_wall(cell):
			_paint_wall(canvas, look, cell)
		elif map.is_pit(cell):
			_paint_pit(canvas, look, cell)
		else:
			_paint_floor(canvas, look, cell)
	for y: int in decor.emblem.size.y:
		for x: int in decor.emblem.size.x:
			var step := Vector2i(x, y)
			TileAtlas.stamp(
				canvas, look.atlas, TileAtlas.EMBLEM + step, decor.emblem.position + step
			)
	for puddle: Array in decor.puddles:
		var pool := puddle[0] as Rect2i
		var size := Vector2(pool.size) * TileAtlas.TILE
		canvas.draw_texture_rect_region(
			POOLS,
			Rect2(Vector2(puddle[1]) * TileAtlas.TILE, size),
			Rect2(Vector2(pool.position) * TileAtlas.TILE, size)
		)
	for cell: Vector2i in cells:
		if map.is_firm(cell):
			_paint_shadows(canvas, look, cell)
	for corner: Vector2 in decor.piers:
		TileAtlas.stamp_at(canvas, look.atlas, TileAtlas.PIER, corner)
	for prop: Array in decor.strewn + decor.hangings:
		if not look.loops.has(prop[0]):
			canvas.draw_texture(prop[0], prop[1])
	for corner: Vector2 in decor.torches:
		canvas.draw_texture(look.sconce, corner)


# ---------------------------------------------------------------- chão


func _paint_floor(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := map.height_level(cell)
	var atlas := look.atlas
	var from := TileAtlas.pattern(TileAtlas.FLOORS[level], cell, TileAtlas.FLOOR_PATTERNS[level])
	TileAtlas.stamp(canvas, atlas, from, cell)
	if map.is_plain(cell) and RoomDecor.chance(cell, 4) < look.decal_chance:
		var index := RoomDecor.chance(cell, 9) % TileAtlas.DECAL_COUNT
		TileAtlas.stamp(canvas, atlas, TileAtlas.DECALS + Vector2i(index % 4, index / 4), cell)
	_paint_frame(canvas, look, cell, level)
	for step: Vector2i in TileAtlas.LIPS:
		var other := cell + step
		if map.is_pit(other) or (map.is_plain(other) and map.height_level(other) < level):
			TileAtlas.stamp(canvas, atlas, TileAtlas.LIPS[step], cell)


## A moldura junto das paredes. Cada quarto da casa olha as duas casas do lado
## dele e a da quina.
func _paint_frame(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i, level: int) -> void:
	for side: Vector2i in DIAGONALS:
		var beside := _bounds(cell + Vector2i(side.x, 0), level)
		var ahead := _bounds(cell + Vector2i(0, side.y), level)
		var from := TileAtlas.FRAME_OUTER
		if beside and ahead:
			from = TileAtlas.FRAME_INNER
		elif beside:
			from = TileAtlas.FRAME_DOWN + Vector2i(posmod(cell.y, TileAtlas.PATTERN), 0)
		elif ahead:
			from = TileAtlas.FRAME_ALONG + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
		elif not _bounds(cell + side, level):
			continue
		TileAtlas.stamp_quarter(canvas, look.atlas, from, cell, side)


## Verdadeiro onde o piso acaba: numa parede ou ao pé de um chão mais alto.
func _bounds(cell: Vector2i, level: int) -> bool:
	return map.is_wall(cell) or map.is_pit(cell) or map.height_level(cell) > level


## Sombra das paredes e do chão mais alto sobre esta casa.
func _paint_shadows(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := map.height_level(cell)
	for step: Vector2i in SIDE_SHADOWS:
		if _shades(cell + step, level):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)
	for step: Vector2i in DIAGONALS:
		if (
			map.is_wall(cell + step)
			and not _shades(cell + Vector2i(step.x, 0), level)
			and not _shades(cell + Vector2i(0, step.y), level)
		):
			TileAtlas.stamp(canvas, look.atlas, DIAGONALS[step], cell)


func _shades(cell: Vector2i, level: int) -> bool:
	return map.is_wall(cell) or (map.is_plain(cell) and map.height_level(cell) > level)


## A parede do buraco, na casa de cima, e a sombra dos lados. O fundo é do
## PitCanvas, que fica embaixo.
func _paint_pit(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	if not map.is_pit(cell + Vector2i.UP):
		var face := TileAtlas.HOLE_FACE + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
		TileAtlas.stamp(canvas, look.atlas, face, cell)
	for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		if not map.is_pit(cell + step):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)


# ---------------------------------------------------------------- paredes


func _paint_wall(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var atlas := look.atlas
	var is_face := map.is_face(cell)
	if is_face:
		var face := face_at(cell)
		TileAtlas.stamp(canvas, atlas, face, cell)
		if RoomDecor.chance(cell, 3) < look.wall_detail_chance:
			var detail := TileAtlas.WALL_DETAILS + Vector2i(face.x - TileAtlas.FACES[0].x, 0)
			TileAtlas.stamp(canvas, atlas, detail, cell)
	elif _touches_floor(cell):
		TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.CAP, cell), cell)
	else:
		var deep := TileAtlas.SOLID
		if _touches_floor(cell, 2):
			deep = TileAtlas.pattern(TileAtlas.DEEP_CAP, cell)
		TileAtlas.stamp(canvas, atlas, deep, cell)
		return
	var north := map.is_inside(cell + Vector2i.UP)
	var east := map.is_inside(cell + Vector2i.RIGHT)
	var west := map.is_inside(cell + Vector2i.LEFT)
	if north:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_N, cell)
	if east:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_E, cell)
	elif not is_face and map.is_face(cell + Vector2i.RIGHT):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_E_LOW, cell)
	if west:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_W, cell)
	elif not is_face and map.is_face(cell + Vector2i.LEFT):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_W_LOW, cell)
	if not north and not east and map.is_inside(cell + Vector2i(1, -1)):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_NE, cell)
	if not north and not west and map.is_inside(cell + Vector2i(-1, -1)):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_NW, cell)
	if north and not is_face:
		for side: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1)]:
			if west if side.x < 0 else east:
				TileAtlas.stamp_quarter(canvas, atlas, TileAtlas.POST, cell, side)


## O pedaço da parede do tema que aparece na face desta casa.
func face_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := RoomDecor.chance(block, 13) % TileAtlas.FACES.size()
	return TileAtlas.FACES[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


func _touches_floor(cell: Vector2i, reach := 1) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if map.is_inside(cell + Vector2i(x, y)):
				return true
	return false


## O que se mexe na sala: as chamas, o que balança na parede e as goteiras.
func _add_loops(room: RoomCanvas) -> void:
	var decor := room.decor
	var look := decor.look
	for corner: Vector2 in decor.torches:
		lights.append([corner + look.sconce.get_size() / 2.0, TORCH_REACH, look.torch_light, 0.12])
	if look.flame:
		room.add_child(Loops.of(look.flame, decor.wicks(), decor.pixels()))
	var moving := decor.moving()
	for sheet: SpriteSheet in moving:
		room.add_child(Loops.of(sheet, moving[sheet], decor.pixels()))
	if decor.puddles:
		var leaks := Loops.of(LEAK, decor.leaks(), decor.pixels())
		leaks.rest = LEAK_REST
		room.add_child(leaks)


func _add_daylight(room: RoomCanvas) -> void:
	var look := room.decor.look
	if room.decor.glows.is_empty():
		return
	var canvas := GlowCanvas.new()
	canvas.glows = room.decor.glows
	canvas.material = _adds
	room.add_child(canvas)
	for glow: Array in canvas.glows:
		var texture := glow[0] as Texture2D
		var middle: Vector2 = glow[1] + texture.get_size() / 2.0
		lights.append([middle, maxf(texture.get_width(), WINDOW_REACH), look.window_glow, 0.0])
		if texture == look.sun_pool:
			var beam := Sprite2D.new()
			beam.texture = look.sunbeam
			beam.centered = false
			beam.position = ArtTexture.snap(middle - BEAM_FOOT)
			beam.material = _adds
			beam.z_as_relative = false
			beam.z_index = Lighting.LAYER + 1
			room.add_child(beam)
			_beams.append(beam)
