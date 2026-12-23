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

## As poças, em casas (RoomDecor), a gota que cai nelas e a pausa entre uma e
## outra, em ticks.
const POOLS := preload("res://art/pools.res")
const LEAK := preload("res://art/leak.res")
const LEAK_REST := 180
## Quanto de uma sala tem de estar na tela para o que se mexe nela acordar, em
## pixels. A ponta das chamas passa do alto da sala, e sem isso ela aparecia na
## borda da sala de cima.
const WAKE_MARGIN := 6.0
## Alcance da luz de uma janela, em pixels, e quanto treme a do fogo.
const WINDOW_REACH := 76.0
const FLICKER := 0.12
## Do canto do desenho dos raios de sol ao ponto em que eles batem.
const BEAM_FOOT := Vector2(150.0, 200.0)
## Ticks em que os raios enfraquecem e voltam, e quanto perdem.
const BEAM_BEAT := 420.0
const BEAM_FADE := 0.35
## Força do breu a uma casa da beirada da parede e a duas.
const GLOOM_FORCE := [0.55, 1.0]
## De quantos em quantos ticks as colunas soltas procuram quem está atrás delas, e
## quanto um ossinho ocupa em volta do meio dele, em pixels.
const LOOK_TICKS := 4
const DROP_REACH := 6.0
## A sombra do que pende da parede, nela: quanto cai para o lado e para baixo, e a
## força.
const HUNG_CAST := Vector2(2.0, 3.0) * ArtTexture.PIXEL
const HUNG_SHADE := Color(0.0, 0.0, 0.0, 0.32)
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

## O que se mexe nas salas, com o lugar da sala de cada um: [lugar, nó].
var _lively: Array[Array] = []
## O que fica parado numa sala e ainda não se desenhou: [lugar da sala, nó].
var _waiting: Array[Array] = []
## A parte do mundo que estava na tela no último tick.
var _seen := Rect2()
## As colunas soltas de todas as salas.
var _pillars: Array[Pillar] = []

## A quantas casas do chão fica cada parede (_depth) e se ela é um bloco solto no
## meio da sala (_is_block).
var _depths := {}
var _blocks := {}
## Materiais do fundo dos buracos, pela textura das nuvens.
var _pit_looks := {}
var _beams: Array[Sprite2D] = []
## A folha das poças, para as pegadas saberem onde há água.
var _pools := POOLS.get_image()
## Material das luzes, que somam em vez de cobrir.
var _adds := CanvasItemMaterial.new()


## Uma sala. Desenha o que é fixo.
class RoomCanvas:
	extends Node2D

	var view: MapView
	var decor: RoomDecor

	func _draw() -> void:
		view.paint_room(self, decor)


## As peças grandes de uma sala, com a sombra de cada uma, e a das colunas
## soltas. Ficam acima do Mirror, para o reflexo da parede passar por trás.
class FurnitureCanvas:
	extends Node2D

	const PILLAR_SHADOW := preload("res://art/pillar_shadow.res")
	## Do canto da casa de uma coluna ao da sombra dela.
	const PILLAR_CORNER := Vector2(-4.0, -2.0)
	## Do pé de uma peça ao meio da sombra dela.
	const SHADOW_DROP := Vector2(0.0, 3.0)

	var map: ChapterMap
	var decor: RoomDecor

	func _draw() -> void:
		for cell: Vector2i in decor.pillars:
			# No meio de um buraco, a sombra cairia no vazio.
			if map.is_firm(cell + Vector2i.RIGHT):
				draw_texture(PILLAR_SHADOW, Vector2(cell) * TileAtlas.TILE + PILLAR_CORNER)
		for piece: Array in decor.furniture:
			var width := (piece[0] as Texture2D).get_width()
			GroundShadow.draw(self, RoomDecor.foot_of(piece) + SHADOW_DROP, width)
		for piece: Array in decor.furniture:
			if not decor.look.loops.has(piece[0]):
				draw_texture(piece[0], piece[1])


## A luz das janelas e do sol numa sala, somada ao piso.
class GlowCanvas:
	extends Node2D

	var glows: Array[Array] = []

	func _draw() -> void:
		for glow: Array in glows:
			draw_texture(glow[0], glow[1])


func _init() -> void:
	_adds.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	process_physics_priority = Stage.AFTER_CAMERA


func _process(_delta: float) -> void:
	for look: ShaderMaterial in _pit_looks.values():
		look.set_shader_parameter(&"seconds", Clock.tick / 60.0)
	for beam: Sprite2D in _beams:
		var wave := sin(Clock.tick / BEAM_BEAT * TAU + beam.position.x)
		beam.modulate.a = 1.0 - BEAM_FADE * (0.5 + 0.5 * wave)
	if _waiting:
		_unveil(Stage.view_of(self))


func _physics_process(_delta: float) -> void:
	var view := Stage.view_of(self)
	if view != _seen:
		_seen = view
		for pair: Array in _lively:
			_wake(pair[0], pair[1])
	if _pillars and Clock.tick % LOOK_TICKS == 0:
		_make_way()


## Deixa para depois o desenho de um nó que fica parado numa sala. A dungeon
## inteira num quadro só travava a entrada.
func postpone(decor: RoomDecor, node: Node2D) -> void:
	node.visible = false
	_waiting.append([ChapterMap.pixels_of(decor.area), node])


## Desenha o que espera e está na tela e, do resto, o mais perto dela, um por
## quadro. Cada nó se desenha uma vez só, ao aparecer.
func _unveil(view: Rect2) -> void:
	var middle := view.get_center()
	var nearest := []
	var closest := INF
	for pair: Array in _waiting.duplicate():
		var place: Rect2 = pair[0]
		var distance := place.get_center().distance_to(middle)
		if place.intersects(view):
			_waiting.erase(pair)
			(pair[1] as Node2D).visible = true
		elif distance < closest:
			closest = distance
			nearest = pair
	if nearest:
		_waiting.erase(nearest)
		(nearest[1] as Node2D).visible = true


## Liga um nó que se mexe à sala dele: fora da tela, ele dorme e não gasta nada.
func enliven(decor: RoomDecor, node: Node2D) -> void:
	var place := ChapterMap.pixels_of(decor.area).grow(-WAKE_MARGIN)
	_lively.append([place, node])
	_wake(place, node)


func _wake(place: Rect2, node: Node2D) -> void:
	node.visible = _seen.intersects(place)
	node.set_physics_process(node.visible)


## O material de um fundo de buraco, um só para todas as salas.
func pit_look(clouds: String, drift: Vector2) -> ShaderMaterial:
	var key := [clouds, drift]
	if not _pit_looks.has(key):
		_pit_looks[key] = PitCanvas.make_look(clouds, drift)
	return _pit_looks[key]


## Monta as salas. Chamado depois de definir map e theme.
func build() -> void:
	for room: Rect2i in rooms.all_of(map):
		_build_room(ChapterRooms.cells_of(room), theme_at(room.position))


## Põe as peças grandes de todas as salas num nó acima dos reflexos, e as colunas
## soltas e os bichos do chão entre os personagens, porque elas escondem quem passa
## atrás.
func furnish(parent: Node2D, actors: Node2D) -> void:
	for decor: RoomDecor in decors:
		var canvas := FurnitureCanvas.new()
		canvas.map = map
		canvas.decor = decor
		parent.add_child(canvas)
		for one: Loops in _loops_of(decor.furniture, decor.look):
			canvas.add_child(one)
			enliven(decor, one)
		for cell: Vector2i in decor.pillars:
			var pillar := Pillar.new(cell, decor.look.pillar)
			actors.add_child(pillar)
			_pillars.append(pillar)
		_populate(decor, actors)


func _populate(decor: RoomDecor, actors: Node2D) -> void:
	var habitat := decor.habitat
	if habitat.haunts:
		actors.add_child(Critter.of(decor.look.critter, habitat.home, habitat.haunts))
	if habitat.flock:
		Flock.settle(actors, decor.look.flock, habitat.perch, habitat.flock)


## As colunas soltas abrem caminho para o Giorgino, os inimigos da sala dele e os
## ossinhos.
func _make_way() -> void:
	var bodies := rooms.foe_areas()
	var player := Player.find(get_tree())
	if player:
		bodies.append(player.area())
	for drop: Node2D in get_tree().get_nodes_in_group("bone_drops"):
		bodies.append(Rect2(drop.global_position, Vector2.ZERO).grow(DROP_REACH))
	for pillar: Pillar in _pillars:
		pillar.make_way(bodies)


func _build_room(area: Rect2i, look: DungeonTheme) -> void:
	if _is_empty(area):
		return
	PitCanvas.add_to(self, area, look)
	var room := RoomCanvas.new()
	room.view = self
	room.decor = RoomDecor.new(map, area, look)
	add_child(room)
	postpone(room.decor, room)
	decors.append(room.decor)
	_add_loops(room)
	_add_daylight(room)


## Tema de uma tela, na posição dela em telas.
func theme_at(screen: Vector2i) -> DungeonTheme:
	return room_themes.get(screen, theme)


## Tema de uma casa, para os bloqueios feitos da parede da sala.
func theme_of(cell: Vector2i) -> DungeonTheme:
	return theme_at(ChapterRooms.screen_of(cell))


## De que é o chão num ponto, para as pegadas.
func soil_at(point: Vector2) -> StringName:
	var cell := ChapterMap.cell_of(point)
	for decor: RoomDecor in decors:
		if decor.area.has_point(cell):
			return decor.soil_at(point, _pools)
	return PawPrints.NONE


func _is_empty(area: Rect2i) -> bool:
	return ChapterMap.cells_in(area).all(func(cell: Vector2i) -> bool: return map.tile(cell) == " ")


## Pinta uma sala: primeiro o chão e as paredes, depois os enfeites.
func paint_room(canvas: CanvasItem, decor: RoomDecor) -> void:
	var look := decor.look
	var cells := ChapterMap.cells_in(decor.area)
	for cell: Vector2i in cells:
		if map.is_wall(cell):
			_paint_wall(canvas, look, cell)
		elif map.is_pit(cell):
			_paint_pit(canvas, look, cell)
		elif map.is_firm(cell):
			_paint_floor(canvas, look, cell)
	# Quando a tela treme, ela mostra um pouco do que está em volta da sala. Onde
	# não há outra, a parede continua por mais uma casa.
	for cell: Vector2i in ChapterMap.cells_in(decor.area.grow(1)):
		if map.tile(cell) == " ":
			_paint_cap(canvas, look.atlas, cell)
	for one: RoomDecor.Emblem in decor.emblems:
		var corner := ArtTexture.snap(one.place.position * TileAtlas.TILE)
		canvas.draw_texture_rect_region(one.texture, Rect2(corner, one.piece.size), one.piece)
	for piece: Array in decor.tracks:
		var from: Rect2 = piece[0]
		canvas.draw_texture_rect_region(look.track, Rect2(piece[1], from.size), from)
	for puddle: Array in decor.puddles:
		var pool := puddle[0] as Rect2i
		var place := ChapterMap.pixels_of(Rect2i(puddle[1], pool.size))
		canvas.draw_texture_rect_region(POOLS, place, ChapterMap.pixels_of(pool))
	for cell: Vector2i in cells:
		if map.is_firm(cell):
			_paint_shadows(canvas, look, cell)
	for corner: Vector2 in decor.piers:
		TileAtlas.stamp_at(canvas, look.atlas, TileAtlas.PIER, corner)
	for prop: Array in decor.strewn:
		canvas.draw_texture(prop[0], prop[1])
	var torches := decor.torches.map(func(corner: Vector2) -> Array: return [look.sconce, corner])
	for prop: Array in decor.hangings + torches:
		# As janelas e a toca ficam para dentro da parede.
		if not (look.window_lights.has(prop[0]) or prop[0] == look.den):
			canvas.draw_texture(prop[0], prop[1] + HUNG_CAST, HUNG_SHADE)
		if not look.loops.has(prop[0]):
			canvas.draw_texture(prop[0], prop[1])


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
	var bounds := {}
	for step: Vector2i in ChapterMap.STEPS:
		bounds[step] = _bounds(cell + step, level)
	for side: Vector2i in DIAGONALS:
		var beside: bool = bounds[Vector2i(side.x, 0)]
		var ahead: bool = bounds[Vector2i(0, side.y)]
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


## Verdadeiro onde o piso acaba: na parede, no buraco ou ao pé de um chão mais alto.
func _bounds(cell: Vector2i, level: int) -> bool:
	return not map.is_firm(cell) or map.height_level(cell) > level


## Sombra das paredes e do chão mais alto sobre esta casa.
func _paint_shadows(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := map.height_level(cell)
	var shades := {}
	for step: Vector2i in SIDE_SHADOWS:
		shades[step] = _shades(cell + step, level)
		if shades[step]:
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)
	for side: Vector2i in DIAGONALS:
		if shades[Vector2i(side.x, 0)] or shades[Vector2i(0, side.y)]:
			continue
		if map.is_wall(cell + side):
			TileAtlas.stamp(canvas, look.atlas, DIAGONALS[side], cell)


func _shades(cell: Vector2i, level: int) -> bool:
	return map.is_wall(cell) or (map.is_plain(cell) and map.height_level(cell) > level)


## A parede do buraco, que some no escuro, e a sombra dos lados. O fundo é do
## PitCanvas, que fica embaixo.
func _paint_pit(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var column := Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
	var above := cell + Vector2i.UP
	if not map.is_pit(above):
		var face := TileAtlas.DEEP_FACE if _is_deep(cell) else TileAtlas.HOLE_FACE
		TileAtlas.stamp(canvas, look.atlas, face + column, cell)
	elif _is_deep(above):
		TileAtlas.stamp(canvas, look.atlas, TileAtlas.DEEP_FACE + column + Vector2i.DOWN, cell)
	for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		if not map.is_pit(cell + step):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)


## Se a parede que passa por esta casa desce duas: na maior parte do trecho, o
## buraco continua embaixo dela. Num vão raso, a segunda casa faria falta, e ele
## pareceria um degrau.
func _is_deep(cell: Vector2i) -> bool:
	while _is_brink(cell + Vector2i.LEFT):
		cell += Vector2i.LEFT
	var balance := 0
	while _is_brink(cell):
		balance += 1 if map.is_pit(cell + Vector2i.DOWN) else -1
		cell += Vector2i.RIGHT
	return balance > 0


## A casa de cima de um buraco. O abismo fica de fora: não tem fundo à vista.
func _is_brink(cell: Vector2i) -> bool:
	return map.tile(cell) == MapLegend.HOLE and not map.is_pit(cell + Vector2i.UP)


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
	else:
		_paint_cap(canvas, atlas, cell)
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


## O topo da parede.
func _paint_cap(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.CAP, cell), cell)
	_paint_gloom(canvas, atlas, cell)


## O pedaço da parede do tema que aparece na face desta casa.
func face_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := RoomDecor.chance(block, 13) % TileAtlas.FACES.size()
	return TileAtlas.FACES[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


## O breu no miolo de uma parede grossa, que se fecha aos poucos, de um lado ao
## outro das casas. Cada quarto da casa olha as quatro casas da quina dele, e
## fora do mapa vale a própria casa.
func _paint_gloom(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	var depths: Array[int] = []
	for around: Vector2i in ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i(3, 3))):
		depths.append(_depth(cell if map.tile(around) == " " else around))
	for level: int in range(1, depths.max()):
		var tint := Color(Color.WHITE, GLOOM_FORCE[level - 1])
		for side: Vector2i in DIAGONALS:
			var first := side.maxi(0)
			var piece := 0
			for i: int in 4:
				if depths[(first.y + i / 2) * 3 + first.x + i % 2] > level:
					piece |= 1 << i
			if piece:
				var from := TileAtlas.GLOOM + Vector2i(piece % 4, piece / 4)
				TileAtlas.stamp_quarter(canvas, atlas, from, cell, side, -side, tint)


## A quantas casas do chão fica uma parede, até 3. Um bloco solto no meio da sala e a
## parede entre dois lados dela são só beirada: com o miolo no breu, pareciam um
## buraco.
func _depth(cell: Vector2i) -> int:
	if not _depths.has(cell):
		var is_rim := _touches_floor(cell, 1) or _is_block(cell) or _is_between(cell)
		_depths[cell] = 1 if is_rim else 2 if _touches_floor(cell, 2) else 3
	return _depths[cell]


## Verdadeiro na parede com chão da mesma sala dos dois lados, ou em cima e embaixo.
func _is_between(cell: Vector2i) -> bool:
	var room := ChapterRooms.cells_of(rooms.of_cell(cell))
	for side: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
		if _sees_floor(cell, side, room) and _sees_floor(cell, -side, room):
			return true
	return false


## Diz se, andando para um lado, a parede acaba em chão antes de a sala acabar.
func _sees_floor(cell: Vector2i, side: Vector2i, room: Rect2i) -> bool:
	while room.has_point(cell):
		if map.is_inside(cell):
			return true
		cell += side
	return false


## Verdadeiro na parede que não encosta na borda da sala.
func _is_block(cell: Vector2i) -> bool:
	if not _blocks.has(cell):
		var room := ChapterRooms.cells_of(rooms.of_cell(cell))
		var wall := ChapterMap.spread(
			cell, func(at: Vector2i) -> bool: return room.has_point(at) and not map.is_inside(at)
		)
		var is_loose := wall.all(room.grow(-1).has_point)
		for part: Vector2i in wall:
			_blocks[part] = is_loose
	return _blocks[cell]


func _touches_floor(cell: Vector2i, reach: int) -> bool:
	for y: int in range(-reach, reach + 1):
		for x: int in range(-reach, reach + 1):
			if map.is_inside(cell + Vector2i(x, y)):
				return true
	return false


## O que se mexe na sala: os peixes embaixo do piso, as chamas, o que balança na parede
## e as goteiras.
func _add_loops(room: RoomCanvas) -> void:
	var decor := room.decor
	var look := decor.look
	for corner: Vector2 in decor.torches:
		var middle := corner + look.sconce.get_size() / 2.0
		lights.append([middle, DungeonTheme.TORCH_REACH, look.torch_light, FLICKER])
	for piece: Array in decor.furniture:
		if look.embers.has(piece[0]):
			var ember: Array = look.embers[piece[0]]
			lights.append([piece[1] + ember[0], ember[1], ember[2], FLICKER])
	if decor.habitat.fish:
		var lake := ChapterMap.pixels_of(decor.habitat.lake)
		var water := Transform2D(0.0, lake.size / 2.0, 0.0, lake.get_center())
		room.add_child(Shoal.of("big", water, 1))
		room.add_child(Shoal.of("small", water, decor.habitat.fish))
	var loops: Array[Loops] = []
	if look.flame:
		loops.append(Loops.of(look.flame, decor.wicks()))
	loops.append_array(_loops_of(decor.hangings, look))
	if decor.puddles:
		loops.append(Loops.of(LEAK, decor.leaks()))
		loops.back().rest = LEAK_REST
	for one: Loops in loops:
		room.add_child(one)
		enliven(decor, one)


## Um laço para cada folha das peças que se mexem.
func _loops_of(pieces: Array[Array], look: DungeonTheme) -> Array[Loops]:
	var corners := {}
	for piece: Array in pieces:
		if look.loops.has(piece[0]):
			var none: Array[Vector2] = []
			corners.get_or_add(look.loops[piece[0]], none).append(piece[1])
	var loops: Array[Loops] = []
	for sheet: SpriteSheet in corners:
		loops.append(Loops.of(sheet, corners[sheet]))
	return loops


func _add_daylight(room: RoomCanvas) -> void:
	var look := room.decor.look
	if room.decor.glows.is_empty():
		return
	var canvas := GlowCanvas.new()
	canvas.glows = room.decor.glows
	canvas.material = _adds
	room.add_child(canvas)
	# Os vitrais da peça do chefe acendem também a parede em volta deles.
	if look.window_lights.has(look.lair) and room.decor.lair_place.has_area():
		var panes := room.decor.lair_place.get_center()
		lights.append([panes, room.decor.lair_place.size.x / 2.0, look.window_glow, 0.0])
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
