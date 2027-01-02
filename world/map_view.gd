class_name MapView
extends Node2D
## Monta as salas de uma dungeon e cuida do que se mexe nelas.
##
## O chão e as paredes de cada sala vão em pedaços, e o motor pula os que estão fora da
## tela. O RoomPainter pinta o que é fixo, e o lugar das tochas, das colunas e dos outros
## enfeites vem do RoomDecor. O fundo dos buracos fica embaixo, num nó à parte (PitCanvas),
## porque se mexe. O que se repete dorme fora da tela, e a luz de cada coisa vai para lights.

## Uma parede rachada se ergueu ou caiu.
signal sealed(place: Rect2i)
## O chão destas casas caiu ou se refez.
signal reshaped(cells: Array[Vector2i])

## A gota que cai nas poças e a pausa entre uma e outra, em ticks.
const LEAK := preload("res://art/leak.res")
const LEAK_REST := 180
## O material da sombra que desconta a luz já somada.
const SHADE := preload("res://world/lighting/shade.tres")
## O fio de fumaça das velas apagadas do castelo.
const CANDLE_SMOKE := preload("res://art/candle_smoke.res")
## Quanto de uma sala tem de estar na tela para o que se mexe nela acordar, em
## pixels. A ponta das chamas passa do alto da sala, e sem isso ela aparecia na
## borda da sala de cima.
const WAKE_MARGIN := 6.0
## Alcance da luz de uma janela, em pixels, e quanto treme a do fogo.
const WINDOW_REACH := 76.0
const FLICKER := 0.12
## Do canto do desenho dos raios do teto ao ponto em que eles batem.
const BEAM_FOOT := Vector2(150.0, 200.0)
## Do chão ao fundo do lampião pendurado no teto da mina, em pixels do mundo.
const LAMP_HEIGHT := 20.0
## Ticks em que os raios enfraquecem e voltam, e quanto perdem.
const BEAM_BEAT := 420.0
const BEAM_FADE := 0.35
## Ticks entre uma pá do moinho e outra na claraboia, quanto cada uma tira dos raios e em
## quantos degraus.
const SAIL_REST := 175
const SAIL_FADE := 0.4
const SAIL_STEPS := 3
## De quantos em quantos ticks as colunas soltas procuram quem está atrás delas, e
## quanto um ossinho ocupa em volta do meio dele, em pixels. Também quanto uma delas passa do
## lugar que esconde, para a que está na beira da tela contar.
const LOOK_TICKS := 4
const DROP_REACH := 6.0
const COVER_REACH := 64.0
## Tamanho de um pedaço do chão, em casas, e a quantas casas de uma parede que cai estão os
## que se pintam de novo no mesmo quadro. O resto da sala muda pouco e espera a vez.
const PATCH := Vector2i(8, 8)
const PATCH_REACH := 3
## O mesmo para um chão que cai: a plataforma inteira, para a beira dela não mudar aos pedaços.
const PLATFORM_REACH := 7

var map: ChapterMap
## Tema da dungeon e, em room_themes, o das salas que fogem dele, pela primeira
## casa da sala.
var theme: DungeonTheme
var room_themes := {}
## Salas da dungeon. Sem isto, cada tela é uma.
var rooms := ChapterRooms.new([])
## A casa do andar de baixo de cada casa de buraco que leva a ele (ChapterRooms.drop_landings).
var landings: Dictionary[Vector2i, Vector2i] = {}
## O que clareia as salas, para a iluminação: o que Lighting.add_at pede, na mesma ordem.
var lights: Array[Array] = []
## Os enfeites de cada sala montada.
var decors: Array[RoomDecor] = []

var _shape: WallShape
var _painter: RoomPainter
var _canvases: Array[RoomCanvas] = []
var _furnishings: Array[FurnitureCanvas] = []
var _patches: Array[PatchCanvas] = []
## O fundo dos buracos de cada sala que os tem.
var _pits: Dictionary[Rect2i, PitCanvas] = {}
## O andar de baixo em cada buraco que leva a ele, e o nó que os guarda embaixo de tudo.
var _below: Array[FloorBelow] = []
var _depths := Node2D.new()
## Os pedaços pintados antes de uma parede cair, um por quadro.
var _stale: Array[PatchCanvas] = []
## O que se mexe nas salas, com o lugar da sala de cada um: [lugar, nó].
var _lively: Array[Array] = []
## O que fica parado e ainda não se desenhou: [lugar, nó].
var _waiting: Array[Array] = []
## A parte do mundo que estava na tela no último tick.
var _seen := Rect2()
## Materiais do fundo dos buracos, pela textura das nuvens.
var _pit_looks := {}
var _beams: Array[Sprite2D] = []
## A pá do moinho que passa na frente de cada um deles.
var _sails: Dictionary[Sprite2D, Loops] = {}
## A folha das poças, para as pegadas saberem onde há água.
var _pools := RoomPainter.POOLS.get_image()
## Material das luzes, que somam em vez de cobrir.
var _adds := CanvasItemMaterial.new()


## Um pedaço do chão e das paredes de uma sala.
class PatchCanvas:
	extends Node2D

	var painter: RoomPainter
	var look: DungeonTheme
	var room: Rect2i
	var place: Rect2i

	func _draw() -> void:
		painter.lay(self, look, room, place)


## O que é fixo numa sala, por cima do chão.
class RoomCanvas:
	extends Node2D

	var painter: RoomPainter
	var decor: RoomDecor

	func _draw() -> void:
		painter.paint(self, decor)


## As peças grandes de uma sala, com a sombra de cada uma, a das colunas soltas e os
## enfeites de canto. Ficam acima do Mirror, para o reflexo da parede passar por trás.
class FurnitureCanvas:
	extends Node2D

	const PILLAR_SHADOW := preload("res://art/pillar_shadow.res")
	const PILLAR_SHADOW_SNOW := preload("res://art/pillar_shadow_snow.res")
	## Do canto da casa de uma coluna ao da sombra dela.
	const PILLAR_CORNER := Vector2(-4.0, -2.0)
	## Do pé de uma peça ao meio da sombra dela.
	const SHADOW_DROP := Vector2(0.0, 3.0)

	var map: ChapterMap
	var decor: RoomDecor

	func _draw() -> void:
		decor.corners.paint(self)
		var on_snow := decor.look.name == CastShadows.SNOW
		var shade := PILLAR_SHADOW_SNOW if on_snow else PILLAR_SHADOW
		for cell: Vector2i in decor.pillars:
			# No meio de um buraco, a sombra cairia no vazio.
			if map.is_firm(cell + Vector2i.RIGHT):
				draw_texture(shade, Vector2(cell) * TileAtlas.TILE + PILLAR_CORNER)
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
			var size := (glow[0] as Texture2D).get_size()
			# Com a largura negativa, o desenho sai espelhado no mesmo lugar.
			draw_texture_rect(
				glow[0], Rect2(glow[1], Vector2(-size.x if glow[2] else size.x, size.y)), false
			)


## A sombra do lampião pendurado, que diz a que altura ele está.
class LampShadow:
	extends Node2D

	const WIDTH := 16.0

	func _draw() -> void:
		GroundShadow.draw(self, Vector2.ZERO, WIDTH)


func _init() -> void:
	_adds.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	process_physics_priority = Stage.AFTER_CAMERA


func _process(_delta: float) -> void:
	for look: ShaderMaterial in _pit_looks.values():
		look.set_shader_parameter(&"seconds", Clock.tick / 60.0)
	for beam: Sprite2D in _beams:
		var wave := sin(Clock.tick / BEAM_BEAT * TAU + beam.position.x)
		beam.modulate.a = 1.0 - BEAM_FADE * (0.5 + 0.5 * wave)
		if _sails.has(beam):
			beam.modulate.a *= 1.0 - SAIL_FADE * _shade_of(_sails[beam])
	if _waiting:
		_unveil(Stage.view_of(self))
	elif _stale:
		_stale.pop_back().queue_redraw()


func _physics_process(_delta: float) -> void:
	var view := Stage.view_of(self)
	if view != _seen:
		_seen = view
		for pair: Array in _lively:
			_wake(pair[0], pair[1])
		for below: FloorBelow in _below:
			if view.intersects(below.get_rect()):
				below.follow(view.get_center())
	if Clock.tick % LOOK_TICKS == 0 and get_tree().has_group(Cover.GROUP):
		_make_way()


## Deixa para depois o desenho de um nó que fica parado num lugar, em casas. A dungeon
## inteira num quadro só travava a entrada.
func postpone(place: Rect2i, node: CanvasItem) -> void:
	node.visible = false
	_waiting.append([ChapterMap.pixels_of(place), node])


## Desenha o que espera e está na tela e, do resto, o mais perto dela, um por
## quadro. Cada nó se desenha uma vez só, ao aparecer.
func _unveil(view: Rect2) -> void:
	var middle := view.get_center()
	var nearest := -1
	var closest := INF
	# Uma volta só, guardando o que fica: apagar da lista um por um custava a lista
	# inteira a cada um, centenas de vezes no primeiro quadro.
	var kept: Array[Array] = []
	for pair: Array in _waiting:
		var place: Rect2 = pair[0]
		if place.intersects(view):
			(pair[1] as CanvasItem).visible = true
			continue
		var distance := place.get_center().distance_to(middle)
		if distance < closest:
			closest = distance
			nearest = kept.size()
		kept.append(pair)
	if nearest >= 0:
		(kept[nearest][1] as CanvasItem).visible = true
		kept.remove_at(nearest)
	_waiting = kept


## Liga um nó que se mexe à sala dele: fora da tela, ele dorme e não gasta nada.
func enliven(area: Rect2i, node: Node2D) -> void:
	var place := ChapterMap.pixels_of(area).grow(-WAKE_MARGIN)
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
	_shape = WallShape.new(map, rooms)
	_painter = RoomPainter.new(map, _shape)
	add_child(_depths)
	for room: Rect2i in rooms.all_of(map):
		_build_room(room, theme_at(room))
	var floors: Array[RoomFloor] = []
	floors.assign(decors.map(func(decor: RoomDecor) -> RoomFloor: return decor.ground))
	RoomFloor.tuck_in(floors)
	for place: Rect2i in map.slot_groups(MapLegend.DROP):
		_open_below(place)
	for place: Rect2i in map.slot_groups(MapLegend.BLACK_HOLE):
		var room := rooms.of_cell(place.position)
		var whirl := BlackHole.new(place, rooms.pixels(room))
		_depths.add_child(whirl)
		enliven(room, whirl)


## Uma parede rachada de pé (shut) se pinta com as outras, sem quina nem vão. Quando ela
## cai, as salas em volta se pintam de novo, com a passagem.
func seal(place: Rect2i, shut: bool) -> void:
	_shape.seal(place, shut)
	var around := place.grow(1)
	for canvas: RoomCanvas in _canvases:
		if canvas.decor.area.intersects(around):
			canvas.decor.railing.uproot()
			canvas.queue_redraw()
	for canvas: FurnitureCanvas in _furnishings:
		if canvas.decor.area.intersects(around):
			canvas.queue_redraw()
	for patch: PatchCanvas in _patches:
		# O pedaço que ainda espera para aparecer (postpone) se pinta ao aparecer, já com a
		# forma de agora. Na montagem, as rachadas de pé o pintavam duas vezes.
		if not patch.room.intersects(around) or not patch.visible:
			continue
		if patch.place.intersects(place.grow(PATCH_REACH)):
			patch.queue_redraw()
		elif patch not in _stale:
			_stale.append(patch)
	sealed.emit(place)


## O chão destas casas, todas de uma sala, cai (gone) ou se refaz.
func reshape(cells: Array[Vector2i], gone: bool) -> void:
	var room := rooms.of_cell(cells[0])
	for cell: Vector2i in cells:
		if gone:
			map.drop(cell)
		else:
			map.mend(cell)
		_shape.seal(Rect2i(cell, Vector2i.ONE), false)
	if _pits.has(room):
		_pits[room].spread_to(map, room)
	for patch: PatchCanvas in _patches:
		var around := patch.place.grow(PLATFORM_REACH)
		if patch.room == room and cells.any(around.has_point):
			patch.queue_redraw()
	for canvas: RoomCanvas in _canvases:
		if canvas.decor.area == room:
			canvas.queue_redraw()
	reshaped.emit(cells)


## Pinta o piso de uma casa em canvas, para o chão que treme e cai (FloorCrater).
func paint_tile(canvas: CanvasItem, cell: Vector2i) -> void:
	_painter.lay_tile(canvas, theme_of(cell), cell)


## As grades das salas que tocam place, em casas.
func railings_near(place: Rect2i) -> Array[Railing]:
	var found: Array[Railing] = []
	for decor: RoomDecor in decors:
		if decor.area.intersects(place):
			found.append(decor.railing)
	return found


## Verdadeiro na parede, com as rachadas que estão de pé e a que tem uma escada.
func is_wall(cell: Vector2i) -> bool:
	return _shape.is_wall(cell)


## Põe as peças grandes e as chamas de todas as salas num nó acima dos reflexos, e as
## colunas soltas e os bichos do chão entre os personagens, porque elas escondem quem
## passa atrás. A chama de uma parede fina sobe até o chão da sala de cima.
func furnish(parent: Node2D, actors: Node2D) -> void:
	for decor: RoomDecor in decors:
		var canvas := FurnitureCanvas.new()
		canvas.map = map
		canvas.decor = decor
		parent.add_child(canvas)
		_furnishings.append(canvas)
		# A ponta das peças mais altas passa do alto da sala, como a das chamas.
		enliven(decor.area, canvas)
		var loops := _loops_of(decor.furniture, decor.look)
		if decor.look.flame:
			loops.append(Loops.of(decor.look.flame, decor.wicks() + decor.side_wicks()))
		if decor.smokes():
			loops.append(Loops.of(CANDLE_SMOKE, decor.smokes()))
		for one: Loops in loops:
			canvas.add_child(one)
			enliven(decor.area, one)
		for one: Array in decor.pillar_pieces:
			actors.add_child(Pillar.new(one[0], one[1]))
		for one: Array in decor.pedestals.filter(func(some: Array) -> bool: return some[2]):
			actors.add_child(Pedestal.new(one[0], decor.look, one[1]))
		var tips := decor.railing.make_tips()
		actors.add_child(tips)
		postpone(decor.area, tips)
		_populate(decor, actors)


func _populate(decor: RoomDecor, actors: Node2D) -> void:
	var habitat := decor.habitat
	if habitat.haunts:
		actors.add_child(Critter.of(decor.look.critter, habitat.home, habitat.haunts))
	if habitat.flock:
		Flock.settle(actors, decor.look.flock, habitat.perch, habitat.flock)


## As colunas soltas e os portões abrem caminho para o Giorgino, os inimigos da sala dele e
## os ossinhos.
func _make_way() -> void:
	var bodies := rooms.foe_areas()
	var player := Player.find(get_tree())
	if player:
		bodies.append(player.area())
	for drop: Node2D in get_tree().get_nodes_in_group("bone_drops"):
		bodies.append(Rect2(drop.global_position, Vector2.ZERO).grow(DROP_REACH))
	var around := _seen.grow(COVER_REACH)
	for piece: Node2D in get_tree().get_nodes_in_group(Cover.GROUP):
		Cover.of(piece).make_way(bodies, around)


func _build_room(area: Rect2i, look: DungeonTheme) -> void:
	var pit := PitCanvas.add_to(self, area, look)
	if pit:
		_pits[area] = pit
	for place: Rect2i in ChapterRooms.split(area.grow(1), PATCH):
		var patch := _new_patch(look, area, place)
		add_child(patch)
		_patches.append(patch)
		postpone(place, patch)
	var room := _new_room_canvas(RoomDecor.new(map, area, look, _shape))
	add_child(room)
	_canvases.append(room)
	postpone(area, room)
	decors.append(room.decor)
	_add_loops(room)
	_add_daylight(room)


## Mostra num buraco o andar a que ele leva: o fundo dos buracos, o chão e o que é fixo na sala
## de lá, pintados outra vez, em outro tamanho.
func _open_below(place: Rect2i) -> void:
	# O canto de um buraco de contorno irregular pode ser de chão.
	var is_hole := func(cell: Vector2i) -> bool: return cell in landings
	var hole: Vector2i = ChapterMap.cells_in(place).filter(is_hole)[0]
	var step := landings[hole] - hole
	var room := rooms.of_cell(hole)
	var below := FloorBelow.new(place, step, rooms.pixels(room))
	var there := rooms.of_cell(hole + step)
	for canvas: RoomCanvas in _canvases:
		if canvas.decor.area == there:
			PitCanvas.add_under(self, below, canvas.decor.look)
			below.lay(_new_patch(canvas.decor.look, there, below.window()))
			below.lay(_new_room_canvas(canvas.decor))
	_depths.add_child(below)
	_below.append(below)
	# Esconder e mostrar de novo o repintaria inteiro a cada volta à sala.
	postpone(place, below)


## Os baús da dungeon, para os que se veem do andar de cima.
func show_chests(chests: Array[Chest]) -> void:
	for below: FloorBelow in _below:
		below.chests = chests


func _new_patch(look: DungeonTheme, room: Rect2i, place: Rect2i) -> PatchCanvas:
	var patch := PatchCanvas.new()
	patch.painter = _painter
	patch.look = look
	patch.room = room
	patch.place = place
	return patch


func _new_room_canvas(decor: RoomDecor) -> RoomCanvas:
	var canvas := RoomCanvas.new()
	canvas.painter = _painter
	canvas.decor = decor
	return canvas


## Tema de uma sala.
func theme_at(room: Rect2i) -> DungeonTheme:
	return room_themes.get(room.position, theme)


## Tema de uma casa, para os bloqueios feitos da parede da sala.
func theme_of(cell: Vector2i) -> DungeonTheme:
	return theme_at(rooms.of_cell(cell))


## De que é o chão num ponto, para as pegadas.
func soil_at(point: Vector2) -> StringName:
	var cell := ChapterMap.cell_of(point)
	for decor: RoomDecor in decors:
		if decor.area.has_point(cell):
			return decor.ground.soil_at(point, _pools)
	return PawPrints.NONE


## O que se mexe na sala: os peixes embaixo do piso, o que balança na parede e as
## goteiras. As chamas vêm depois, em furnish.
func _add_loops(room: RoomCanvas) -> void:
	var decor := room.decor
	var look := decor.look
	var lamps := decor.lamps()
	for lamp: Vector2 in lamps:
		lights.append([lamp, DungeonTheme.TORCH_REACH, look.torch_light, FLICKER, lamps[lamp]])
	for piece: Array in decor.furniture:
		if look.embers.has(piece[0]):
			var ember: Array = look.embers[piece[0]]
			lights.append([piece[1] + ember[0], ember[1], ember[2], FLICKER, Vector2.UP])
	if decor.habitat.fish:
		var lake := ChapterMap.pixels_of(decor.habitat.lake)
		var water := Transform2D(0.0, lake.size / 2.0, 0.0, lake.get_center())
		room.add_child(Shoal.of("big", water, 1))
		room.add_child(Shoal.of("small", water, decor.habitat.fish))
	var loops := _loops_of(decor.hangings, look)
	if decor.ground.puddles:
		loops.append(Loops.of(LEAK, decor.ground.leaks()))
		loops.back().rest = LEAK_REST
	for one: Loops in loops:
		room.add_child(one)
		enliven(decor.area, one)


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
	if room.decor.overhead != RoomDecor.NOWHERE:
		_add_overhead(room, look)
	if room.decor.glows.is_empty():
		return
	var canvas := GlowCanvas.new()
	canvas.glows = room.decor.glows
	canvas.material = _adds
	room.add_child(canvas)
	if look.sail and room.decor.overhead != RoomDecor.NOWHERE:
		_add_sail(room, look)
	# Os vitrais da peça do chefe acendem também a parede em volta deles.
	if look.window_lights.has(look.lair) and room.decor.lair_place.has_area():
		var panes := room.decor.lair_place.get_center()
		lights.append([panes, room.decor.lair_place.size.x / 2.0, look.window_glow, 0.0])
	for glow: Array in canvas.glows:
		var texture := glow[0] as Texture2D
		var middle: Vector2 = glow[1] + texture.get_size() / 2.0
		var reach := maxf(texture.get_width(), WINDOW_REACH)
		lights.append([middle, reach, look.glow_of(texture), 0.0])


## A pá do moinho que gira lá fora: a sombra dela cruza a luz da claraboia no piso, e só ela.
func _add_sail(room: RoomCanvas, look: DungeonTheme) -> void:
	var sail := Loops.of(look.sail, [room.decor.overhead])
	sail.rest = SAIL_REST
	sail.material = SHADE
	room.add_child(sail)
	enliven(room.decor.area, sail)
	_sails[_beams.back()] = sail


## Quanto da claraboia a pá tapa neste tick, de 0 a 1, em degraus.
func _shade_of(sail: Loops) -> float:
	var count := sail.sheet.length(sail.clip)
	var turn := sail.sheet.duration(sail.clip) + sail.rest
	var step := Clock.tick % turn / sail.sheet.pace(sail.clip)
	var depth := mini(step + 1, count - step) * 2.0 / count
	return maxf(ceilf(depth * SAIL_STEPS), 0.0) / SAIL_STEPS


## Os raios que descem pela abertura do teto ou o lampião pendurado nele, com a sombra
## embaixo, por cima de quem passa.
func _add_overhead(room: RoomCanvas, look: DungeonTheme) -> void:
	var spot := room.decor.overhead
	var piece := Sprite2D.new()
	piece.centered = false
	piece.z_as_relative = false
	if look.ceiling_lamp:
		piece.texture = look.ceiling_lamp
		var size := look.ceiling_lamp.get_size()
		piece.position = ArtTexture.snap(spot - Vector2(size.x / 2.0, size.y + LAMP_HEIGHT))
		piece.z_index = Lighting.LAYER - 1
		var shadow := LampShadow.new()
		shadow.position = spot
		room.add_child(shadow)
		lights.append([spot, DungeonTheme.TORCH_REACH, look.torch_light, FLICKER])
	else:
		piece.texture = look.sky_shaft
		var skipped := 0.0
		if room.decor.overhead_rise > 0.0:
			piece.texture = look.wall_shaft
			skipped = maxf(BEAM_FOOT.y - room.decor.overhead_rise, 0.0)
			var size := piece.texture.get_size()
			piece.region_enabled = true
			piece.region_rect = Rect2(0.0, skipped, size.x, size.y - skipped)
		piece.position = ArtTexture.snap(spot - BEAM_FOOT + Vector2(0.0, skipped))
		piece.z_index = Lighting.LAYER + 1
		piece.material = _adds
		_beams.append(piece)
	room.add_child(piece)
