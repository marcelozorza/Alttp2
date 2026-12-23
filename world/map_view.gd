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
## Quanto de uma sala tem de estar na tela para as tochas dela acenderem, em
## pixels do mundo. A ponta das chamas passa do alto da sala, e sem isso ela
## aparecia na borda da sala de cima.
const LIT_MARGIN := 6.0
## Altura de cada faixa do reflexo da parede no piso polido, em pixels do
## mundo, e a força de cada uma, do pé para longe.
const GLOSS_BAND := 6.0
const GLOSS: Array[float] = [1.2, 1.0, 0.8, 0.6, 0.4, 0.2]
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

## Casas cobertas por um tapete, uma área por sala.
var _rugs: Array[Rect2i] = []
## Materiais do fundo dos buracos, pela textura das nuvens.
var _pit_looks := {}
## Chamas de cada sala e o reflexo delas, pela área da sala no mundo.
var _flames := {}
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
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	for area: Rect2 in _flames:
		for flames: Loops in _flames[area]:
			flames.lit = view.intersects(area.grow(-LIT_MARGIN))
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
	_rugs.clear()
	_flames.clear()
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
	if look.rug:
		_rugs.append(room.decor.emblem)
	_add_flames(room)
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
	var is_rug := _rugs.any(func(rug: Rect2i) -> bool: return rug.has_point(cell))
	return 0.0 if is_rug else shine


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
	for cell: Vector2i in cells:
		if map.is_firm(cell):
			_paint_shadows(canvas, look, cell)
	for cell: Vector2i in cells:
		if map.is_face(cell):
			_reflect(
				canvas, look.atlas, TileAtlas.region(_face(cell)), Vector2(cell) * TileAtlas.TILE
			)
	for corner: Vector2 in decor.piers:
		_reflect(canvas, look.atlas, TileAtlas.region(TileAtlas.PIER), corner)
	for corner: Vector2 in decor.piers:
		TileAtlas.stamp_at(canvas, look.atlas, TileAtlas.PIER, corner)
	for prop: Array in decor.strewn + decor.hangings:
		_draw_reflected(canvas, prop[0], prop[1])
	for corner: Vector2 in decor.torches:
		_draw_reflected(canvas, look.sconce, corner)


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
		var face := _face(cell)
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
func _face(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := RoomDecor.chance(block, 13) % TileAtlas.FACES.size()
	return TileAtlas.FACES[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


func _touches_floor(cell: Vector2i, reach := 1) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if map.is_inside(cell + Vector2i(x, y)):
				return true
	return false


func _draw_reflected(canvas: CanvasItem, texture: Texture2D, corner: Vector2) -> void:
	_reflect(canvas, texture, Rect2(Vector2.ZERO, texture.get_size()), corner)
	canvas.draw_texture(texture, corner)


## O pé do que fica na parede ou de pé no chão: a linha onde o piso começa,
## logo abaixo da peça que tem este canto e este tamanho.
func _foot(corner: Vector2, size: Vector2) -> Vector2:
	var middle := corner + size / 2.0
	var cell := ChapterMap.cell_of(middle)
	if map.is_wall(cell):
		return Vector2(middle.x, (cell.y + 1) * TileAtlas.TILE)
	return Vector2(middle.x, corner.y + size.y)


## Uma peça de cabeça para baixo no piso polido, a partir do pé dela, mais
## fraca a cada faixa.
func _reflect(canvas: CanvasItem, texture: Texture2D, piece: Rect2, corner: Vector2) -> void:
	var foot := _foot(corner, piece.size)
	var shine := shine_at(ChapterMap.cell_of(foot))
	if shine == 0.0:
		return
	var base := foot.y - corner.y - piece.size.y
	for band: int in GLOSS.size():
		var low := maxf(band * GLOSS_BAND, base)
		var high := minf((band + 1) * GLOSS_BAND, base + piece.size.y)
		if high > low:
			# Altura negativa espelha, e o canto segue sendo o de cima.
			canvas.draw_texture_rect_region(
				texture,
				Rect2(corner.x, foot.y + low, piece.size.x, low - high),
				Rect2(piece.position.x, piece.end.y + base - high, piece.size.x, high - low),
				Color(1.0, 1.0, 1.0, shine * GLOSS[band])
			)


func _add_flames(room: RoomCanvas) -> void:
	var look := room.decor.look
	var points: Array[Vector2] = []
	var glints: Array[Vector2] = []
	for corner: Vector2 in room.decor.torches:
		var size := look.sconce.get_size()
		var foot := _foot(corner, size)
		for wick: Vector2 in look.wicks:
			var point := corner + wick
			points.append(point)
			if shine_at(ChapterMap.cell_of(foot)) > 0.0:
				glints.append(Vector2(point.x, 2.0 * foot.y - point.y))
		lights.append([corner + size / 2.0, TORCH_REACH, look.torch_light, 0.12])
	if not look.flame:
		return
	_burn(room, points)
	# As mesmas chamas no piso polido, de cabeça para baixo.
	var mirrored := _burn(room, glints)
	mirrored.upended = true
	mirrored.modulate.a = look.shine


## Acende uma chama em cada ponto da sala.
func _burn(room: RoomCanvas, points: Array[Vector2]) -> Loops:
	var flames := Loops.new()
	flames.sheet = room.decor.look.flame
	flames.positions = points
	room.add_child(flames)
	var area := Rect2(room.decor.area)
	area = Rect2(area.position * TileAtlas.TILE, area.size * TileAtlas.TILE)
	_flames.get_or_add(area, []).append(flames)
	return flames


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
