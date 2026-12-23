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
## e as outras mostram só o topo. O sorteio dos enfeites depende só da
## posição, e a mesma dungeon fica igual em toda partida.

const PLAIN_FLOOR := ".:^"
## Chão que aceita tapete: o liso e o que tem personagem em cima.
const CARPET_FLOOR := ".@muiwsxyz*&%$"
const ROOM_TILES := ChapterRooms.ROOM_TILES
## Casas do tapete no centro da sala.
const CARPET_TILES := Vector2i(6, 4)
## Distância mínima entre dois enfeites de parede.
const WALL_PROP_GAP := 2
## Altura do topo da parede na casa da face, em pixels do mundo.
const CAP_HEIGHT := 8.0
## Quanto de uma sala tem de estar na tela para as tochas dela acenderem, em
## pixels do mundo. A ponta das chamas passa do alto da sala, e sem isso ela
## aparecia na borda da sala de cima.
const LIT_MARGIN := 6.0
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
## Luzes das tochas, para a iluminação: [posição, tema].
var torches: Array[Array] = []

## Materiais do fundo dos buracos, pela textura das nuvens.
var _pit_looks := {}
## Chamas de cada sala, pela área da sala no mundo.
var _flames := {}


## Uma tela de 20 por 10 casas. Desenha o que é fixo.
class RoomCanvas:
	extends Node2D

	var view: MapView
	var area: Rect2i
	var look: DungeonTheme

	func _draw() -> void:
		view.paint_room(self, area, look)


func _process(_delta: float) -> void:
	for look: ShaderMaterial in _pit_looks.values():
		look.set_shader_parameter(&"seconds", Clock.tick / 60.0)
	var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
	for area: Rect2 in _flames:
		(_flames[area] as Flames).lit = view.intersects(area.grow(-LIT_MARGIN))


## O material do fundo dos buracos, um só para todas as salas.
func pit_look(clouds: Texture2D) -> ShaderMaterial:
	if not _pit_looks.has(clouds):
		_pit_looks[clouds] = PitCanvas.make_look(clouds)
	return _pit_looks[clouds]


## Remonta as salas. Chamado depois de definir map e theme.
func refresh() -> void:
	for child: Node in get_children():
		child.queue_free()
	torches.clear()
	_flames.clear()
	if not map:
		return
	if not theme:
		theme = DungeonTheme.stone()
	for y: int in ceili(float(map.height) / ROOM_TILES.y):
		for x: int in ceili(float(map.width) / ROOM_TILES.x):
			var room := RoomCanvas.new()
			room.view = self
			room.area = Rect2i(Vector2i(x, y) * ROOM_TILES, ROOM_TILES)
			room.look = room_themes.get(Vector2i(x, y), theme)
			if _is_empty(room.area):
				room.free()
				continue
			PitCanvas.add_to(self, room.area, room.look)
			add_child(room)
			_add_flames(room)


## Tema de uma tela, na posição dela em telas.
func theme_at(screen: Vector2i) -> DungeonTheme:
	return room_themes.get(screen, theme)


## Tema de uma casa, para os bloqueios feitos da parede da sala.
func theme_of(cell: Vector2i) -> DungeonTheme:
	return theme_at(Vector2i((Vector2(cell) / Vector2(ROOM_TILES)).floor()))


func _is_empty(area: Rect2i) -> bool:
	for y: int in range(area.position.y, area.end.y):
		for x: int in range(area.position.x, area.end.x):
			if map.tile(Vector2i(x, y)) != " ":
				return false
	return true


## Pinta uma sala: primeiro o chão e as paredes, depois os enfeites.
func paint_room(canvas: CanvasItem, area: Rect2i, look: DungeonTheme) -> void:
	var cells: Array[Vector2i] = []
	for y: int in range(area.position.y, area.end.y):
		for x: int in range(area.position.x, area.end.x):
			if map.tile(Vector2i(x, y)) != " ":
				cells.append(Vector2i(x, y))
	for cell: Vector2i in cells:
		var character := map.tile(cell)
		if character == "#":
			_paint_wall(canvas, look, cell)
		elif _is_pit(character):
			_paint_pit(canvas, look, cell)
		else:
			_paint_floor(canvas, look, cell)
	if look.carpet:
		_paint_carpet(canvas, look, area)
	for cell: Vector2i in cells:
		if _is_floor(cell) and not _is_pit(map.tile(cell)):
			_paint_shadows(canvas, look, cell)
			if _is_plain(cell):
				_paint_floor_prop(canvas, look, cell)
	for prop: Array in _wall_props(area, look):
		canvas.draw_texture(prop[0], prop[1])


# ---------------------------------------------------------------- chão


func _paint_floor(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := map.height_level(cell)
	var atlas := look.atlas
	var from := TileAtlas.pattern(TileAtlas.FLOORS[level], cell, TileAtlas.FLOOR_PATTERNS[level])
	TileAtlas.stamp(canvas, atlas, from, cell)
	if _is_plain(cell) and _chance(cell, 4) < look.decal_chance:
		var index := _chance(cell, 9) % TileAtlas.DECAL_COUNT
		TileAtlas.stamp(canvas, atlas, TileAtlas.DECALS + Vector2i(index % 4, index / 4), cell)
	for step: Vector2i in TileAtlas.LIPS:
		var other := map.tile(cell + step)
		if _is_pit(other) or (_is_plain(cell + step) and map.height_level(cell + step) < level):
			TileAtlas.stamp(canvas, atlas, TileAtlas.LIPS[step], cell)


## Sombra das paredes e do chão mais alto sobre esta casa.
func _paint_shadows(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := map.height_level(cell)
	for step: Vector2i in SIDE_SHADOWS:
		if _shades(cell + step, level):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)
	for step: Vector2i in DIAGONALS:
		if (
			map.tile(cell + step) == "#"
			and not _shades(cell + Vector2i(step.x, 0), level)
			and not _shades(cell + Vector2i(0, step.y), level)
		):
			TileAtlas.stamp(canvas, look.atlas, DIAGONALS[step], cell)


func _shades(cell: Vector2i, level: int) -> bool:
	return map.tile(cell) == "#" or (_is_plain(cell) and map.height_level(cell) > level)


## A parede do buraco, na casa de cima, e a sombra dos lados. O fundo é do
## PitCanvas, que fica embaixo.
func _paint_pit(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	if not _is_pit(map.tile(cell + Vector2i.UP)):
		var face := TileAtlas.HOLE_FACE + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
		TileAtlas.stamp(canvas, look.atlas, face, cell)
	for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		if not _is_pit(map.tile(cell + step)):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)


# ---------------------------------------------------------------- paredes


func _paint_wall(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var atlas := look.atlas
	var is_face := _is_face(cell)
	if is_face:
		var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
		var variant := _chance(block, 13) % TileAtlas.FACES.size()
		var column := posmod(cell.x, TileAtlas.PATTERN)
		TileAtlas.stamp(canvas, atlas, TileAtlas.FACES[variant] + Vector2i(column, 0), cell)
		if _chance(cell, 3) < look.wall_detail_chance:
			var detail := Vector2i(variant * TileAtlas.PATTERN + column, 0)
			TileAtlas.stamp(canvas, atlas, TileAtlas.WALL_DETAILS + detail, cell)
	elif _touches_floor(cell):
		TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.CAP, cell), cell)
	else:
		var deep := TileAtlas.SOLID
		if _touches_floor(cell, 2):
			deep = TileAtlas.pattern(TileAtlas.DEEP_CAP, cell)
		TileAtlas.stamp(canvas, atlas, deep, cell)
		return
	var north := _is_floor(cell + Vector2i.UP)
	var east := _is_floor(cell + Vector2i.RIGHT)
	var west := _is_floor(cell + Vector2i.LEFT)
	if north:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_N, cell)
	if east:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_E, cell)
	elif not is_face and _is_face(cell + Vector2i.RIGHT):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_E_LOW, cell)
	if west:
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_W, cell)
	elif not is_face and _is_face(cell + Vector2i.LEFT):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_W_LOW, cell)
	if not north and not east and _is_floor(cell + Vector2i(1, -1)):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_NE, cell)
	if not north and not west and _is_floor(cell + Vector2i(-1, -1)):
		TileAtlas.stamp(canvas, atlas, TileAtlas.EDGE_NW, cell)


func _touches_floor(cell: Vector2i, reach := 1) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if _is_floor(cell + Vector2i(x, y)):
				return true
	return false


func _is_face(cell: Vector2i) -> bool:
	return map.tile(cell) == "#" and _is_floor(cell + Vector2i.DOWN)


# ---------------------------------------------------------------- enfeites


## Os enfeites pendurados numa sala: [textura, posição].
func _wall_props(area: Rect2i, look: DungeonTheme) -> Array[Array]:
	var props: Array[Array] = []
	for y: int in range(area.position.y, area.end.y):
		var last := area.position.x - WALL_PROP_GAP
		var last_sconce := (
			area.position.x - look.sconce_spacing / 2 - _chance(Vector2i(0, y), 1) % 3
		)
		for x: int in range(area.position.x, area.end.x):
			var cell := Vector2i(x, y)
			if x - last < WALL_PROP_GAP or not _holds_wall_prop(cell):
				continue
			var texture: Texture2D = null
			if look.sconce and x - last_sconce >= look.sconce_spacing:
				texture = look.sconce
				last_sconce = x
			elif not look.hangings.is_empty() and _chance(cell, 2) < look.hanging_chance:
				texture = look.hangings[_chance(cell, 7) % look.hangings.size()]
			if texture:
				last = x
				props.append([texture, _hang(texture, cell)])
	return props


## O enfeite fica no meio da face, abaixo do topo da parede. O que é mais alto
## que a face se apoia no pé dela.
static func _hang(texture: Texture2D, cell: Vector2i) -> Vector2:
	var tile := TileAtlas.TILE
	var size := texture.get_size()
	var room := tile - CAP_HEIGHT - size.y
	var top := CAP_HEIGHT + (room / 2.0 if room > 0.0 else room)
	return Vector2(cell) * tile + ArtTexture.snap(Vector2((tile - size.x) / 2.0, top))


func _add_flames(room: RoomCanvas) -> void:
	var look := room.look
	if not look.sconce:
		return
	var points: Array[Vector2] = []
	for prop: Array in _wall_props(room.area, look):
		if prop[0] == look.sconce:
			var corner: Vector2 = prop[1]
			for wick: Vector2 in look.wicks:
				points.append(corner + wick)
			torches.append([corner + look.sconce.get_size() / 2.0, look])
	if look.flame and not points.is_empty():
		var flames := Flames.new()
		flames.sheet = look.flame
		flames.positions = points
		room.add_child(flames)
		var corner := Vector2(room.area.position) * TileAtlas.TILE
		_flames[Rect2(corner, Vector2(ROOM_TILES) * TileAtlas.TILE)] = flames


## Vale onde há parede com face dos dois lados, para nada cair numa quina.
func _holds_wall_prop(cell: Vector2i) -> bool:
	return _is_face(cell) and _is_face(cell + Vector2i.LEFT) and _is_face(cell + Vector2i.RIGHT)


## Ossos, neve e afins, sempre junto de uma parede.
func _paint_floor_prop(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	if look.floor_props.is_empty() or _chance(cell, 5) >= look.floor_prop_chance:
		return
	var beside := false
	for step: Vector2i in [Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
		beside = beside or map.tile(cell + step) == "#"
	if not beside:
		return
	var prop: Texture2D = look.floor_props[_chance(cell, 8) % look.floor_props.size()]
	var size := prop.get_size()
	var tile := TileAtlas.TILE
	var corner := ArtTexture.snap(Vector2((tile - size.x) / 2.0, tile - size.y - 4.0))
	canvas.draw_texture(prop, Vector2(cell) * tile + corner)


## Tapete no centro da sala, quando o chão ali é liso.
func _paint_carpet(canvas: CanvasItem, look: DungeonTheme, area: Rect2i) -> void:
	var rug := Rect2i(area.position + (ROOM_TILES - CARPET_TILES) / 2, CARPET_TILES)
	for y: int in range(rug.position.y, rug.end.y):
		for x: int in range(rug.position.x, rug.end.x):
			if not CARPET_FLOOR.contains(map.tile(Vector2i(x, y))):
				return
	for y: int in range(rug.position.y, rug.end.y):
		for x: int in range(rug.position.x, rug.end.x):
			var piece := Vector2i(1, 1)
			piece.x = 0 if x == rug.position.x else 2 if x == rug.end.x - 1 else 1
			piece.y = 0 if y == rug.position.y else 2 if y == rug.end.y - 1 else 1
			TileAtlas.stamp(canvas, look.atlas, TileAtlas.CARPET + piece, Vector2i(x, y))


# ---------------------------------------------------------------- casas


static func _is_pit(character: String) -> bool:
	return character == MapLegend.HOLE or character == MapLegend.ABYSS


func _is_floor(cell: Vector2i) -> bool:
	var character := map.tile(cell)
	return character != "#" and character != " "


func _is_plain(cell: Vector2i) -> bool:
	return PLAIN_FLOOR.contains(map.tile(cell))


## Número de 0 a 99 que depende só da casa e do sal.
static func _chance(cell: Vector2i, salt: int) -> int:
	var h := (cell.x * 73856093) ^ (cell.y * 19349663) ^ (salt * 83492791)
	h = (h ^ (h >> 13)) * 1274126177
	return (h & 0x7fffffff) % 100
