class_name RoomPainter
extends RefCounted
## Pinta o que é fixo numa sala: chão, paredes, sombras, a beirada dos buracos e os
## enfeites parados. Todas as casas vêm do atlas do tema (TileAtlas), então a sala
## inteira é um pedido de desenho só, montado uma vez. O chão e as paredes são o que mais
## demora, e por isso vão em pedaços (lay), cada um num quadro.
##
## A câmera olha do meio da sala, como numa caixa aberta: toda parede mostra a face, com
## o pé no chão. As dos lados são mais estreitas onde há chão dos dois lados e nas portas.
## A do sul que é fina só mostra uma faixa da face: a do outro lado já enche a casa.

## A folha das poças (tools/pixel/water.py).
const POOLS := preload("res://art/pools.res")
## Força do breu a uma casa da beirada da parede e a duas.
const GLOOM_FORCE := [0.55, 1.0]
## A sombra do que pende da parede, nela: quanto cai para o lado e para baixo, e a
## força.
const HUNG_CAST := Vector2(2.0, 3.0) * ArtTexture.PIXEL
const HUNG_SHADE := Color(0.0, 0.0, 0.0, 0.32)
## Onde começa a quina clara na casa da face do norte, em pixels do mundo: acima dela é o
## topo da parede.
const FACE_TOP := 8.0 * ArtTexture.PIXEL
## Até quantas casas de largura uma ilha da torre fica sem a moldura do chão.
const ISLET := 2
## Um tom a menos nas faces do norte e dos lados de um bloco solto. A luz vem do alto e da
## frente, e a do sul fica como está.
const TURNED_SHADE := Color(0.76, 0.74, 0.80)
## A sombra de um bloco solto no piso, para o leste e para o sul: a largura de cada faixa, em
## pixels do mundo, da mais comprida à mais curta, e a força de cada uma. Elas se somam.
const BLOCK_CAST: Array[float] = [20.0, 14.0]
const BLOCK_CAST_FORCE := 0.20
## De cada cem pedras da borda de um buraco, quantas estão lascadas.
const CHIPPED_CHANCE := 22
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

var _map: ChapterMap
var _shape: WallShape
## As casas de piso já conferidas, e se são de uma ilha estreita (_is_islet).
var _islets: Dictionary[Vector2i, bool] = {}


func _init(map: ChapterMap, shape: WallShape) -> void:
	_map = map
	_shape = shape


## Pinta o chão e as paredes de um pedaço de uma sala, a área room, em casas. O pedaço pode
## passar uma casa dela: quando a tela treme, ela mostra um pouco do que está em volta da
## sala, e onde não há outra a parede continua.
func lay(canvas: CanvasItem, look: DungeonTheme, room: Rect2i, place: Rect2i) -> void:
	for cell: Vector2i in ChapterMap.cells_in(place):
		if _map.tile(cell) == " ":
			_paint_cap(canvas, look.atlas, cell)
		elif not room.has_point(cell):
			continue
		elif _shape.is_wall(cell):
			_paint_wall(canvas, look, cell)
		elif _shape.is_floor(cell):
			_paint_floor(canvas, look, cell)
		else:
			_paint_pit(canvas, look, cell)


## Pinta só o piso de uma casa.
func lay_tile(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	_paint_floor(canvas, look, cell)


## Pinta por cima do chão o que é da sala inteira: as sombras e os enfeites. O que estava no chão
## que caiu não fica solto no ar.
func paint(canvas: CanvasItem, decor: RoomDecor) -> void:
	for stain: Array in decor.stains:
		if _map.fallen.has(stain[1]):
			continue
		TileAtlas.stamp(canvas, decor.look.atlas, stain[0], stain[1])
	var look := decor.look
	_paint_trail(canvas, decor)
	for piece: Array in decor.ground.thresholds:
		var from := piece[0] as Rect2i
		var place := ChapterMap.pixels_of(Rect2i(piece[1], from.size))
		canvas.draw_texture_rect_region(look.threshold, place, ChapterMap.pixels_of(from))
	if decor.ground.burrows.is_finite():
		canvas.draw_texture(look.burrows, decor.ground.burrows)
	# A passadeira passa embaixo do tapete do centro, e os trilhos, em cima da plataforma.
	if look.rug:
		_paint_tracks(canvas, decor)
	for one: RoomFloor.Emblem in decor.ground.emblems:
		var corner := ArtTexture.snap(one.place.position * TileAtlas.TILE)
		canvas.draw_texture_rect_region(one.texture, Rect2(corner, one.piece.size), one.piece)
	if not look.rug:
		_paint_tracks(canvas, decor)
	for puddle: Array in decor.ground.puddles:
		var pool := puddle[0] as Rect2i
		var place := ChapterMap.pixels_of(Rect2i(puddle[1], pool.size))
		canvas.draw_texture_rect_region(POOLS, place, ChapterMap.pixels_of(pool))
	for patch: Array in decor.ground.patches:
		var piece := patch[0] as Rect2i
		var place := ChapterMap.pixels_of(Rect2i(patch[1], piece.size))
		piece.position.y += DungeonTheme.PATCH_ROW * _map.height_level(patch[1])
		canvas.draw_texture_rect_region(look.patches, place, ChapterMap.pixels_of(piece))
	# Uma volta para cada sombra. A do bloco solto não tem textura, e revezar as duas casa por casa
	# partia o desenho da sala em centenas de pedidos.
	var floors := ChapterMap.cells_in(decor.area).filter(_shape.is_floor)
	for cell: Vector2i in floors:
		_paint_shadows(canvas, look, cell)
	for cell: Vector2i in floors:
		_shade_ledge(canvas, cell)
	_cast_blocks(canvas, look, floors)
	for one: Array in decor.pedestals:
		Pedestal.paint_base(canvas, look, one[0], one[1])
	# Atrás de tudo o que pende da parede.
	decor.railing.paint(canvas)
	for corner: Vector2 in decor.piers:
		TileAtlas.stamp_at(canvas, look.atlas, TileAtlas.PIER, corner)
	for prop: Array in decor.ground.strewn:
		var middle: Vector2 = prop[1] + (prop[0] as Texture2D).get_size() / 2.0
		if not _map.fallen.has(ChapterMap.cell_of(middle)):
			canvas.draw_texture(prop[0], prop[1])
	var torches := decor.torches.map(
		func(corner: Vector2) -> Array: return [decor.sconces[corner][0], corner]
	)
	for pane: Array in decor.panes:
		canvas.draw_texture(pane[0], pane[1])
	for prop: Array in decor.hangings + torches + decor.brackets:
		# As janelas e a toca ficam para dentro da parede.
		if not (look.window_lights.has(prop[0]) or prop[0] == look.den):
			canvas.draw_texture(prop[0], prop[1] + HUNG_CAST, HUNG_SHADE)
		if not look.loops.has(prop[0]):
			canvas.draw_texture(prop[0], prop[1])


# ---------------------------------------------------------------- chão


func _paint_tracks(canvas: CanvasItem, decor: RoomDecor) -> void:
	for piece: Array in decor.ground.tracks:
		var from: Rect2 = piece[0]
		canvas.draw_texture_rect_region(decor.look.track, Rect2(piece[1], from.size), from)


## O piso gasto fica embaixo da moldura do chão, que a sala já pintou.
func _paint_trail(canvas: CanvasItem, decor: RoomDecor) -> void:
	for piece: Array in decor.ground.trail:
		var from := ChapterMap.pixels_of(Rect2i(piece[0], Vector2i.ONE))
		var place := ChapterMap.pixels_of(Rect2i(piece[1], Vector2i.ONE))
		canvas.draw_texture_rect_region(decor.look.trail, place, from)
	for piece: Array in decor.ground.trail:
		_paint_frame(canvas, decor.look, piece[1], _map.height_level(piece[1]))


func _paint_floor(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := _map.height_level(cell)
	var atlas := look.atlas
	var from := TileAtlas.pattern(TileAtlas.FLOORS[level], cell, TileAtlas.FLOOR_PATTERNS[level])
	var is_islet := look.open_sky and _is_islet(cell)
	if is_islet:
		from = TileAtlas.pattern(TileAtlas.ISLET_FLOOR, cell, Vector2i(2, 2))
	TileAtlas.stamp(canvas, atlas, from, cell)
	var decal := TileAtlas.NO_DECAL
	if _map.is_plain(cell):
		decal = TileAtlas.decal_of(cell, look.decal_chance)
	# As manchas são da sala inteira (RoomDecor.stains).
	if decal != TileAtlas.NO_DECAL and decal not in TileAtlas.STAINS:
		TileAtlas.stamp(canvas, atlas, decal, cell)
	if not is_islet:
		_paint_frame(canvas, look, cell, level)
	for step: Vector2i in TileAtlas.LIPS:
		var other := cell + step
		if _map.is_pit(other) or (_map.is_plain(other) and _map.height_level(other) < level):
			TileAtlas.stamp(canvas, atlas, TileAtlas.LIPS[step], cell)
		var is_chipped := not look.open_sky and CellLot.chance(cell + step, 17) < CHIPPED_CHANCE
		if is_chipped and _map.is_pit(other):
			var chip := TileAtlas.CHIPPED.find(step) * TileAtlas.CHIP_COUNT
			chip += TileAtlas.Brink.CHIPS + CellLot.chance(cell, 18) % TileAtlas.CHIP_COUNT
			TileAtlas.stamp(canvas, atlas, TileAtlas.brink(chip), cell)


## A moldura junto das paredes. Cada quarto da casa olha as duas casas do lado
## dele e a da quina.
func _paint_frame(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i, level: int) -> void:
	var bounds := {}
	for step: Vector2i in ChapterMap.STEPS:
		bounds[step] = _shape.ends_floor(cell + step, level)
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
		elif not _shape.ends_floor(cell + side, level):
			continue
		TileAtlas.stamp_quarter(canvas, look.atlas, from, cell, side)


## Verdadeiro na ilha da torre com ISLET casas de largura ou menos num dos lados. Ela fica só com
## a beira: com a moldura dos dois lados, o que sobrava do piso parecia uma gaveta. A grade separa
## da sala o piso na frente dela, e a passagem dela vai com a ilha. A procura para assim que o
## piso passa disso nos dois lados, e o que ela viu fica guardado.
func _is_islet(cell: Vector2i) -> bool:
	if _map.is_fence(cell):
		var beside := ChapterMap.STEPS.map(func(step: Vector2i) -> Vector2i: return cell + step)
		return beside.any(
			func(at: Vector2i) -> bool: return not _map.is_fence(at) and _is_islet(at)
		)
	if _islets.has(cell) or not _shape.is_floor(cell):
		return _islets.get(cell, false)
	var seen := {cell: true}
	var place := Rect2i(cell, Vector2i.ONE)
	var over_pit := false
	var next: Array[Vector2i] = [cell]
	while next and mini(place.size.x, place.size.y) <= ISLET:
		var at: Vector2i = next.pop_back()
		for step: Vector2i in ChapterMap.STEPS:
			var other := at + step
			over_pit = over_pit or _map.is_pit(other)
			if seen.has(other) or not _shape.is_floor(other) or _map.is_fence(other):
				continue
			seen[other] = true
			place = place.merge(Rect2i(other, Vector2i.ONE))
			next.append(other)
	var is_islet := over_pit and mini(place.size.x, place.size.y) <= ISLET
	for one: Vector2i in seen:
		_islets[one] = is_islet
	return is_islet


## Sombra do degrau que passa por cima desta casa, na ponta de uma parede.
func _shade_ledge(canvas: CanvasItem, cell: Vector2i) -> void:
	var above := cell + Vector2i.UP
	if _shape.ledge_of(above) == above:
		return
	canvas.draw_set_transform(Vector2(above) * TileAtlas.TILE)
	BlockArt.draw_shadow(canvas, Vector2(TileAtlas.TILE, TileAtlas.TILE))
	canvas.draw_set_transform(Vector2.ZERO)


## Sombra das paredes e do chão mais alto sobre esta casa.
func _paint_shadows(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var level := _map.height_level(cell)
	var shades := {}
	for step: Vector2i in SIDE_SHADOWS:
		shades[step] = _shades(cell + step, level)
		if not shades[step]:
			continue
		var from: Vector2i = SIDE_SHADOWS[step]
		if look.slants_shade and _starts_shade(cell, step, level):
			from = TileAtlas.SHADOW_STARTS[step]
		TileAtlas.stamp(canvas, look.atlas, from, cell)
	for side: Vector2i in DIAGONALS:
		if shades[Vector2i(side.x, 0)] or shades[Vector2i(0, side.y)]:
			continue
		if _shape.is_wall(cell + side):
			TileAtlas.stamp(canvas, look.atlas, DIAGONALS[side], cell)


## Verdadeiro na primeira casa da sombra de um muro, do lado da luz, que vem do alto e da
## esquerda.
func _starts_shade(cell: Vector2i, step: Vector2i, level: int) -> bool:
	if not TileAtlas.SHADOW_STARTS.has(step):
		return false
	var before := -Vector2i.ONE - step
	return not (_shades(cell + before, level) or _shades(cell + before + step, level))


## A sombra comprida dos blocos soltos. Com as quatro faces à vista, só a de toda parede não
## bastava, e eles se liam como buracos. Vai num pedido só para a sala inteira, porque cada
## polígono à parte seria um.
func _cast_blocks(canvas: CanvasItem, look: DungeonTheme, floors: Array) -> void:
	var points := PackedVector2Array()
	var triangles := PackedInt32Array()
	for cell: Vector2i in floors:
		for reach: float in BLOCK_CAST:
			var outline := _block_cast(cell, reach)
			for i: int in range(2, outline.size()):
				triangles.append_array([points.size(), points.size() + i - 1, points.size() + i])
			points.append_array(outline)
	if triangles:
		var shade := PackedColorArray([Color(look.colors[0], BLOCK_CAST_FORCE)])
		RenderingServer.canvas_item_add_triangle_array(
			canvas.get_canvas_item(), triangles, points, shade
		)


## O pedaço dessa sombra que cai numa casa, até reach da parede, a partir do canto do noroeste,
## de onde se vê todos os outros. A luz vem do alto e da esquerda, e por isso a sombra sai na
## diagonal da quina do norte e da do oeste, e no canto de dentro a de cima emenda na do lado.
func _block_cast(cell: Vector2i, reach: float) -> PackedVector2Array:
	var west := _casts(cell + Vector2i.LEFT)
	var north := _casts(cell + Vector2i.UP)
	var corner := _casts(cell - Vector2i.ONE)
	if not (west or north or corner):
		return PackedVector2Array()
	var tile := float(TileAtlas.TILE)
	var start := 0.0 if corner else reach
	var outline := PackedVector2Array([Vector2.ZERO])
	if north:
		outline.append_array([Vector2(tile, 0.0), Vector2(tile, reach)])
	else:
		outline.append(Vector2(reach, start))
	if north == west:
		outline.append(Vector2(reach, reach))
	if west:
		outline.append_array([Vector2(reach, tile), Vector2(0.0, tile)])
	else:
		outline.append(Vector2(start, reach))
	return Transform2D(0.0, Vector2(cell) * tile) * outline


## O bloco solto que faz essa sombra. A parede que continua um degrau faz só a dele.
func _casts(cell: Vector2i) -> bool:
	return _shape.is_loose(cell) and _shape.ledge_of(cell) == cell


func _shades(cell: Vector2i, level: int) -> bool:
	if _shape.is_wall(cell):
		return _shape.ledge_of(cell) == cell
	return _map.is_plain(cell) and _map.height_level(cell) > level


## As paredes do buraco, que somem no escuro, e a sombra dos lados e das quinas. O fundo é do
## PitCanvas, que fica embaixo.
func _paint_pit(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	if look.open_sky and _map.tile(cell) == MapLegend.HOLE:
		_paint_foot(canvas, look, cell)
		return
	var column := Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
	var above := cell + Vector2i.UP
	var bends: Array = DIAGONALS.keys().filter(_bends_pit.bind(cell))
	var lit := look.lit_black and _map.tile(cell) == MapLegend.BLACK_HOLE
	var deep := TileAtlas.BLACK_FACE if lit else TileAtlas.DEEP_FACE
	if _map.tile(cell) == MapLegend.DROP:
		for side: Vector2i in ChapterMap.STEPS.filter(_ends_pit.bind(cell)) + bends:
			TileAtlas.stamp(canvas, look.atlas, TileAtlas.WELL_SHADES[side], cell)
	if not _map.is_pit(above):
		var face := deep if _is_deep(cell) else TileAtlas.HOLE_FACE
		TileAtlas.stamp(canvas, look.atlas, face + column, cell)
	elif look.open_sky:
		# A rocha que pende da parede acaba aqui dentro, na frente das nuvens.
		_paint_foot(canvas, look, cell)
	elif _is_deep(above):
		TileAtlas.stamp(canvas, look.atlas, deep + column + Vector2i.DOWN, cell)
	for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT]:
		if _ends_pit(step, cell):
			TileAtlas.stamp(canvas, look.atlas, SIDE_SHADOWS[step], cell)
	for side: Vector2i in bends:
		TileAtlas.stamp(canvas, look.atlas, DIAGONALS[side], cell)
	# Na torre só o buraco que desce um andar passa daqui, e o atlas dela não tem as beiras.
	if look.open_sky:
		return
	if _ends_pit(Vector2i.DOWN, cell):
		var near := TileAtlas.brink(TileAtlas.Brink.NEAR + column.x, lit)
		TileAtlas.stamp(canvas, look.atlas, near, cell)
	for side: int in [-1, 1]:
		var piece := _brink_at(cell, side)
		if piece >= 0:
			var from := TileAtlas.brink(piece, lit)
			TileAtlas.stamp_side(canvas, look.atlas, from, cell, side, TileAtlas.BRINK_WIDTH)


## A peça da face do buraco que aparece num lado desta casa, ou -1. A face começa na borda e
## encontra a do norte e a do sul na diagonal, como as paredes da sala.
func _brink_at(cell: Vector2i, side: int) -> int:
	var above := cell + Vector2i.UP
	var ahead := Vector2i(side, 0)
	var corner := Vector2i(side, -1)
	var piece := -1
	if _ends_pit(ahead, cell):
		if not _map.is_pit(above):
			piece = TileAtlas.Brink.DEEP_CORNER if _is_deep(cell) else TileAtlas.Brink.CORNER
		elif _ends_pit(ahead, above) and _is_deep(above):
			piece = TileAtlas.Brink.DEEP_CORNER + 1
		elif _ends_pit(Vector2i.DOWN, cell):
			piece = TileAtlas.Brink.FOOT
		else:
			piece = TileAtlas.Brink.SIDE + posmod(cell.y, TileAtlas.PATTERN)
	elif _bends_pit(corner, cell):
		piece = TileAtlas.Brink.DEEP_BEND if _is_deep(cell + ahead) else TileAtlas.Brink.BEND
	elif _map.is_pit(above) and _bends_pit(corner, above) and _is_deep(above + ahead):
		piece = TileAtlas.Brink.DEEP_BEND + 1
	return piece


## No céu aberto não há parede que escureça nem sombra dos lados: só o pé do chão de cima, que
## afina para baixo e some para fora nas pontas de uma ilha. Cada linha começa o desenho numa
## casa, para as pedras de uma ilha não se repetirem na de baixo.
func _paint_foot(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var brink := cell if _is_brink(cell) else cell + Vector2i.UP
	var is_deep := _is_deep(brink)
	if not _is_brink(brink) or (brink != cell and not is_deep):
		return
	var along := cell.x + CellLot.chance(Vector2i(0, brink.y), 19)
	for side: int in [-1, 1]:
		var beside := brink + Vector2i(side, 0)
		var is_end := _map.is_pit(beside) and _map.is_pit(beside + Vector2i.UP)
		var from := TileAtlas.foot(along, cell.y - brink.y, is_end)
		if not is_deep:
			from = TileAtlas.LOW_FOOT_ENDS if is_end else TileAtlas.LOW_FOOT
			from.x += posmod(cell.x, TileAtlas.PATTERN)
		TileAtlas.stamp_side(canvas, look.atlas, from, cell, side, TileAtlas.TILE / 2.0)


## Se o buraco acaba deste lado da casa.
func _ends_pit(side: Vector2i, cell: Vector2i) -> bool:
	return not _map.is_pit(cell + side)


## Se o buraco dobra nesta quina da casa: segue pelos dois lados dela, e a quina é chão.
func _bends_pit(side: Vector2i, cell: Vector2i) -> bool:
	var sides := [Vector2i(side.x, 0), Vector2i(0, side.y)]
	return _ends_pit(side, cell) and not sides.any(_ends_pit.bind(cell))


## Se a parede que passa por esta casa desce duas: na maior parte do trecho, o
## buraco continua embaixo dela. Num vão raso, a segunda casa faria falta, e ele
## pareceria um degrau.
func _is_deep(cell: Vector2i) -> bool:
	if not _is_brink(cell):
		return false
	while _is_brink(cell + Vector2i.LEFT):
		cell += Vector2i.LEFT
	var balance := 0
	while _is_brink(cell):
		balance += 1 if _map.is_pit(cell + Vector2i.DOWN) else -1
		cell += Vector2i.RIGHT
	return balance > 0


## A casa de cima de um buraco que some no escuro. O que leva ao andar de baixo fica de fora: a
## parede dele é rasa, para se ver o que há embaixo.
func _is_brink(cell: Vector2i) -> bool:
	var is_walled := _map.tile(cell) in [MapLegend.HOLE, MapLegend.BLACK_HOLE]
	return is_walled and not _map.is_pit(cell + Vector2i.UP)


# ---------------------------------------------------------------- paredes


func _paint_wall(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var atlas := look.atlas
	if look.pedestals and _shape.pedestal_at(cell).has_area():
		_paint_under(canvas, look, cell)
		return
	# Os tijolos da face da parede são outros, e entre dois degraus a emenda aparecia.
	if _shape.ledge_of(cell) != cell:
		var along := Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)
		TileAtlas.stamp(canvas, atlas, TileAtlas.LEDGE + along, cell)
		return
	var is_low := _shape.is_low(cell)
	var is_loose := _shape.is_loose(cell)
	if is_low:
		_paint_lid(canvas, atlas, cell)
	elif is_loose:
		TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.LID, cell), cell)
	if _shape.is_open(cell + Vector2i.DOWN):
		_paint_face(canvas, look, cell, FACE_TOP if is_loose else 0.0)
	elif not is_loose:
		_paint_cap(canvas, atlas, cell)
	if is_low:
		return
	var tint := TURNED_SHADE if is_loose else Color.WHITE
	if _shape.is_open(cell + Vector2i.UP):
		_paint_back(canvas, atlas, cell, tint)
	if _shape.is_stub(cell):
		return
	for side: int in [-1, 1]:
		if _shape.is_open(cell + Vector2i(side, 0)):
			_paint_side(canvas, atlas, cell, side, tint)
		else:
			_paint_nooks(canvas, atlas, cell, side, tint)


## O piso embaixo de um pedestal, que aparece nas quinas dele, na altura do que há ao lado. No
## céu aberto não há piso.
func _paint_under(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i) -> void:
	var beside := _shape.pedestal_at(cell).position + Vector2i.LEFT
	if _map.is_pit(beside):
		return
	var level := _map.height_level(beside)
	var from := TileAtlas.pattern(TileAtlas.FLOORS[level], cell, TileAtlas.FLOOR_PATTERNS[level])
	TileAtlas.stamp(canvas, look.atlas, from, cell)


## A face do norte. skip é quanto do alto da casa fica como está, em pixels do mundo.
func _paint_face(canvas: CanvasItem, look: DungeonTheme, cell: Vector2i, skip: float) -> void:
	var face := face_at(cell)
	TileAtlas.stamp_side(canvas, look.atlas, face, cell, -1, TileAtlas.TILE, skip)
	if CellLot.chance(cell, 3) < look.wall_detail_chance:
		var detail := TileAtlas.WALL_DETAILS + Vector2i(face.x - TileAtlas.FACES[0].x, 0)
		TileAtlas.stamp(canvas, look.atlas, detail, cell)


## A laje de um bloco solto e baixo, com a quina onde ele acaba. Cada metade da casa olha o lado
## dela.
func _paint_lid(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.LID, cell), cell)
	var above := 2 * int(_shape.is_open(cell + Vector2i.UP))
	for side: int in [-1, 1]:
		var rims := above + int(_shape.is_open(cell + Vector2i(side, 0)))
		if rims:
			var from := TileAtlas.LID_RIMS + Vector2i(rims - 1, 0)
			TileAtlas.stamp_side(canvas, atlas, from, cell, side, TileAtlas.TILE / 2.0)


## A face do sul. Ela é baixa na parede fina e em cima do canto de outra sala: a quina dele sobe
## até ela, e a face inteira acaba ali, com uma sombra.
func _paint_back(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, tint: Color) -> void:
	if not _shape.shows_back(cell):
		var plain := TileAtlas.Low.PLAIN
		TileAtlas.stamp_low(canvas, atlas, plain, cell, -1, TileAtlas.TILE, TileAtlas.LOW, tint)
		return
	TileAtlas.stamp(canvas, atlas, _back_at(cell), cell, tint)
	for side: int in [-1, 1]:
		var nook := _shape.nook_below(cell, side)
		if nook:
			TileAtlas.stamp_low(canvas, atlas, TileAtlas.Low.PLAIN, cell, side, nook)
			TileAtlas.stamp_end(canvas, atlas, cell, side, nook)


## A parede com chão de um lado, na parte da casa que dá para ele. Ela vira na quina com a
## face do norte ou com a do sul.
func _paint_side(
	canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, side: int, tint: Color
) -> void:
	var north := _shape.is_open(cell + Vector2i.UP)
	var turn := TileAtlas.Turn.STRAIGHT
	if _shape.is_open(cell + Vector2i.DOWN):
		turn = TileAtlas.Turn.FRONT_CORNER
	elif north and _shape.shows_back(cell):
		turn = TileAtlas.Turn.BACK_CORNER
	var width := _shape.width_of(cell, side)
	var from := _side_at(cell, turn, side, width)
	var tile := TileAtlas.TILE
	TileAtlas.stamp_side(canvas, atlas, from, cell, side, width, 0.0, tile, tint)
	if north and not _shape.shows_back(cell):
		var strip := _low_at(TileAtlas.Low.CORNER, side, width)
		TileAtlas.stamp_low(canvas, atlas, strip, cell, side, width, TileAtlas.LOW, tint)


## Os cantos de dentro da sala: as faces das duas casas vizinhas continuam nesta e se
## encontram na diagonal.
func _paint_nooks(
	canvas: CanvasItem, atlas: Texture2D, cell: Vector2i, side: int, tint: Color
) -> void:
	var beside := cell + Vector2i(side, 0)
	var tile := TileAtlas.TILE
	var low := TileAtlas.LOW
	if not _shape.is_open(cell + Vector2i.DOWN) and _shape.is_open(beside + Vector2i.DOWN):
		var width := _shape.width_of(cell + Vector2i.DOWN, side)
		var nook := _side_at(cell, TileAtlas.Turn.FRONT_NOOK, side, width)
		TileAtlas.stamp_side(canvas, atlas, face_at(cell), cell, side, width, FACE_TOP)
		TileAtlas.stamp_side(canvas, atlas, nook, cell, side, width, 0.0, tile, tint)
	if not _shape.is_open(cell + Vector2i.UP) and _shape.is_open(beside + Vector2i.UP):
		var width := _shape.width_of(cell + Vector2i.UP, side)
		if _shape.shows_back_beside(beside, -side):
			var nook := _side_at(cell, TileAtlas.Turn.BACK_NOOK, side, width)
			TileAtlas.stamp_side(canvas, atlas, _back_at(cell), cell, side, width, 0.0, tile, tint)
			TileAtlas.stamp_side(canvas, atlas, nook, cell, side, width, 0.0, tile, tint)
		else:
			var from := _side_at(cell, TileAtlas.Turn.STRAIGHT, side, width)
			TileAtlas.stamp_side(canvas, atlas, from, cell, side, width, 0.0, low, tint)
			var strip := _low_at(TileAtlas.Low.NOOK, side, width)
			TileAtlas.stamp_low(canvas, atlas, strip, cell, side, width, low, tint)


## O topo da parede.
func _paint_cap(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	TileAtlas.stamp(canvas, atlas, TileAtlas.pattern(TileAtlas.CAP, cell), cell)
	_paint_gloom(canvas, atlas, cell)


## O pedaço da parede do tema que aparece na face desta casa.
static func face_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := CellLot.chance(block, 13) % TileAtlas.FACES.size()
	return TileAtlas.FACES[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


## O pedaço da face de dentro da parede do sul que aparece nesta casa.
static func _back_at(cell: Vector2i) -> Vector2i:
	var block := Vector2i(floori(float(cell.x) / TileAtlas.PATTERN), cell.y)
	var variant := CellLot.chance(block, 14) % TileAtlas.BACKS.size()
	return TileAtlas.BACKS[variant] + Vector2i(posmod(cell.x, TileAtlas.PATTERN), 0)


## O pedaço da parede de um lado que aparece nesta casa.
static func _side_at(cell: Vector2i, turn: TileAtlas.Turn, side: int, width: float) -> Vector2i:
	var phase := Vector2i(posmod(cell.y, TileAtlas.PATTERN), 0)
	if width == TileAtlas.WIDE:
		return TileAtlas.WIDE_SIDES + phase + Vector2i(turn * TileAtlas.PATTERN, maxi(side, 0))
	return TileAtlas.NARROW_SIDES[turn] + phase


## A tira da face baixa que encontra a parede de um lado, na quina ou no canto de dentro.
static func _low_at(turn: TileAtlas.Low, side: int, width: float) -> int:
	return turn + (1 + maxi(side, 0) if width == TileAtlas.WIDE else 0)


## O breu no miolo de uma parede grossa, que se fecha aos poucos, de um lado ao
## outro das casas. Cada quarto da casa olha as quatro casas da quina dele, e
## fora do mapa vale a própria casa.
func _paint_gloom(canvas: CanvasItem, atlas: Texture2D, cell: Vector2i) -> void:
	var depths: Array[int] = []
	for around: Vector2i in ChapterMap.cells_in(Rect2i(cell - Vector2i.ONE, Vector2i(3, 3))):
		depths.append(_shape.depth_of(cell if _map.tile(around) == " " else around))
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
