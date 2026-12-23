class_name RoomDecor
extends RefCounted
## Compõe os enfeites de uma sala. Aqui se decide o lugar de cada coisa, e o
## MapView pinta.
##
## Cada trecho de parede se divide em vãos iguais, com uma coluna entre eles, e
## os vãos se enchem em espelho: tocha, bandeira, tocha. As passagens ficam
## entre duas colunas, e as portas entre duas tochas. O centro leva a peça do
## tema quando o chão ali está livre. Tudo sai da forma da sala e de um sorteio
## por posição, então a mesma dungeon fica igual em toda partida.

## Quem fica sobre a peça do centro sem a esconder: personagens e as marcas de
## onde eles nascem.
const STANDING := MapLegend.PLAYER + "_"
## Até quantas casas de parede levam 1, 3 e 5 vãos. Daí em diante, a largura
## de um vão, em casas. O número de vãos é sempre ímpar, para haver um no meio.
const BAYS := {5: 1, 10: 3, 15: 5}
const BAY := 2.6
## Distância mínima entre duas tochas, em casas.
const TORCH_GAP := 2.6
## Do fim do trecho ao meio da coluna que fica na ponta, em casas.
const PIER_INSET := 0.25
## Altura do topo da parede na casa da face, em pixels do mundo.
const CAP_HEIGHT := 8.0
## Do pé da parede ao começo da luz de uma janela, em pixels do mundo.
const LIGHT_GAP := 6.0
## Distância mínima das peças altas ao meio da tela, em casas, e o pé delas
## dentro da casa. Rente à parede, ninguém passa por trás.
const GUARD_REACH := 2.0
const GUARD_FOOT := 0.5
## Enfeites soltos pelo chão, por tela da sala, e a distância entre eles.
const LITTER := 3
const LITTER_GAP := 4.0
## Faixas de casas por onde se passa de uma sala à outra, dentro da tela.
const PATH_COLUMNS := Vector2i(8, 11)
const PATH_ROWS := Vector2i(3, 6)
## As poças na folha delas, em casas: as grandes e as pequenas, na ordem de
## tools/pixel/water.py. Cada água do tema tem as suas linhas da folha. E a
## distância mínima entre duas na sala.
const WIDE_POOLS: Array[Rect2i] = [Rect2i(0, 0, 3, 2), Rect2i(3, 0, 3, 2)]
const SMALL_POOLS: Array[Rect2i] = [Rect2i(6, 0, 2, 1), Rect2i(6, 1, 2, 1)]
const POOL_ROWS := 2
const POOL_GAP := 5.0
## Quanto a goteira cai ao lado do meio da poça, em fração da largura dela,
## para não passar na frente da tocha.
const LEAK_SIDE := 0.22

## Casas da sala e o tema dela.
var area: Rect2i
var look: DungeonTheme
## Cantos das tochas e das colunas, em pixels do mundo.
var torches: Array[Vector2] = []
var piers: Array[Vector2] = []
## Bandeiras e o que fica no chão: [desenho, canto].
var hangings: Array[Array] = []
var strewn: Array[Array] = []
## A luz das janelas e do sol no piso: [desenho, canto].
var glows: Array[Array] = []
## Poças: [peça da folha, casa do canto].
var puddles: Array[Array] = []
## Casas da peça do centro. Sem lugar para ela, não tem área.
var emblem := Rect2i()

var _map: ChapterMap
## O meio das colunas entre dois vãos, em casas, por linha.
var _columns := {}


func _init(map: ChapterMap, room: Rect2i, theme: DungeonTheme) -> void:
	_map = map
	area = room
	look = theme
	_place_emblem()
	var walls := _walls()
	# As portas escolhem as tochas primeiro, e os trechos longos as respeitam.
	walls.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return a.size.x < b.size.x)
	for wall: Rect2i in walls:
		_dress(wall)
	_post_guards()
	if look.water != DungeonTheme.Water.NONE:
		_flood()
	_strew()


## Número de 0 a 99 que depende só da casa e do sal.
static func chance(cell: Vector2i, salt: int) -> int:
	var h := (cell.x * 73856093) ^ (cell.y * 19349663) ^ (salt * 83492791)
	h = (h ^ (h >> 13)) * 1274126177
	return (h & 0x7fffffff) % 100


## A sala em pixels do mundo.
func pixels() -> Rect2:
	return Rect2(Vector2(area.position) * TileAtlas.TILE, Vector2(area.size) * TileAtlas.TILE)


## Onde nasce cada chama das tochas.
func wicks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for corner: Vector2 in torches:
		for wick: Vector2 in look.wicks:
			points.append(corner + wick)
	return points


## Os cantos das peças de parede que se mexem, pela folha de cada uma.
func moving() -> Dictionary:
	var corners := {}
	for hanging: Array in hangings:
		if look.loops.has(hanging[0]):
			var none: Array[Vector2] = []
			corners.get_or_add(look.loops[hanging[0]], none).append(hanging[1])
	return corners


## Onde bate a gota de cada poça.
func leaks() -> Array[Vector2]:
	var points: Array[Vector2] = []
	for puddle: Array in puddles:
		var size := Vector2((puddle[0] as Rect2i).size)
		var spot := Vector2(puddle[1]) + size * Vector2(0.5 + LEAK_SIDE, 0.5)
		points.append(ArtTexture.snap(spot * TileAtlas.TILE))
	return points


## Os trechos de parede vistos de frente, de uma casa de altura.
func _walls() -> Array[Rect2i]:
	var walls: Array[Rect2i] = []
	for y: int in range(area.position.y, area.end.y):
		var length := 0
		for x: int in range(area.position.x, area.end.x + 1):
			if x < area.end.x and _map.is_face(Vector2i(x, y)):
				length += 1
			elif length > 0:
				walls.append(Rect2i(x - length, y, length, 1))
				length = 0
	return walls


func _dress(wall: Rect2i) -> void:
	var left := float(wall.position.x)
	var length := wall.size.x
	if length < 3 and _guards_door(wall):
		_hang(look.sconce, left + length / 2.0, wall.position.y)
		return
	# As pontas encostam na passagem ou, nos trechos longos, na parede do lado.
	if length > 5 or _map.is_inside(wall.position + Vector2i.LEFT):
		_add_pier(left + PIER_INSET, wall.position.y)
	if length > 5 or _map.is_inside(Vector2i(wall.end.x, wall.position.y)):
		_add_pier(wall.end.x - PIER_INSET, wall.position.y)
	if length < 3:
		return
	var bays := int(length / BAY) | 1
	for limit: int in BAYS:
		if length <= limit:
			bays = BAYS[limit]
			break
	var width := float(length) / bays
	for i: int in bays:
		var order := mini(i, bays - 1 - i)
		var texture := look.sconce
		if order % 2 == 1 or not texture:
			texture = _hanging(Vector2i(area.position.x + order, wall.position.y))
		_hang(texture, left + (i + 0.5) * width, wall.position.y)
	for i: int in range(1, bays):
		_add_pier(left + i * width, wall.position.y)
		_columns.get_or_add(wall.position.y, []).append(left + i * width)


## Verdadeiro no batente de uma porta: o bloqueio está ao lado ou logo abaixo.
func _guards_door(wall: Rect2i) -> bool:
	for step: Vector2i in [Vector2i.LEFT, Vector2i(wall.size.x, 0), Vector2i.DOWN]:
		if ChapterMap.is_slot(_map.tile(wall.position + step)):
			return true
	return false


func _hanging(key: Vector2i) -> Texture2D:
	if look.hangings.is_empty():
		return null
	return look.hangings[chance(key, 7) % look.hangings.size()]


## Pendura um desenho com o meio em x, medido em casas. O que é mais alto que
## a face se apoia no pé dela.
func _hang(texture: Texture2D, x: float, y: int) -> void:
	if not texture:
		return
	var tile := TileAtlas.TILE
	var size := texture.get_size()
	var room := tile - CAP_HEIGHT - size.y
	var top := CAP_HEIGHT + (room / 2.0 if room > 0.0 else room)
	var corner := ArtTexture.snap(Vector2(x * tile - size.x / 2.0, y * tile + top))
	if texture != look.sconce:
		hangings.append([texture, corner])
		_cast_light(texture, x, y + 1)
		return
	for other: Vector2 in torches:
		var apart := (other - corner).abs() / tile
		if maxf(apart.x, apart.y) < TORCH_GAP:
			return
	torches.append(corner)


## A luz da janela no piso, só onde ele é livre e plano até onde ela chega.
func _cast_light(window: Texture2D, x: float, y: int) -> void:
	var light: Texture2D = look.window_lights.get(window)
	if not light:
		return
	var tile := TileAtlas.TILE
	var size := light.get_size()
	var corner := ArtTexture.snap(Vector2(x * tile - size.x / 2.0, y * tile + LIGHT_GAP))
	var from := ChapterMap.cell_of(corner)
	var to := ChapterMap.cell_of(corner + size - Vector2.ONE)
	var level := _map.height_level(from)
	for row: int in range(from.y, to.y + 1):
		for column: int in range(from.x, to.x + 1):
			var cell := Vector2i(column, row)
			if not _map.is_firm(cell) or _map.height_level(cell) != level:
				return
	glows.append([light, corner])


## Põe uma coluna com o meio em x, medido em casas.
func _add_pier(x: float, y: int) -> void:
	piers.append(ArtTexture.snap(Vector2(x - 0.5, y) * TileAtlas.TILE))


## Verdadeiro onde o chão está livre e todo na mesma altura.
func _is_open(place: Rect2i) -> bool:
	var level := _map.height_level(place.position)
	for y: int in range(place.position.y, place.end.y):
		for x: int in range(place.position.x, place.end.x):
			var cell := Vector2i(x, y)
			var character := _map.tile(cell)
			var is_free := (
				_map.is_plain(cell)
				or STANDING.contains(character)
				or MapLegend.ENEMIES.has(character)
				or MapLegend.BOSSES.has(character)
			)
			if not is_free or _map.height_level(cell) != level:
				return false
	return true


func _place_emblem() -> void:
	var size := look.emblem
	var place := Rect2i(area.position + (area.size - size) / 2, size)
	if not _is_open(place):
		return
	emblem = place
	if look.sun_pool:
		var middle := Vector2(area.position * 2 + area.size) / 2.0 * TileAtlas.TILE
		glows.append([look.sun_pool, ArtTexture.snap(middle - look.sun_pool.get_size() / 2.0)])


## Um par de peças altas, armadura ou coluna, à frente das colunas da parede do
## norte mais perto do meio.
func _post_guards() -> void:
	if not look.guard:
		return
	var tile := TileAtlas.TILE
	var size := look.guard.get_size()
	var y := area.position.y
	for left: int in range(area.position.x, area.end.x, ChapterRooms.ROOM_TILES.x):
		var middle := left + ChapterRooms.ROOM_TILES.x / 2.0
		var nearest := middle - left
		for x: float in _columns.get(y, []):
			var reach := absf(x - middle)
			if reach >= GUARD_REACH and reach < nearest:
				if _takes_guard(middle - reach, y) and _takes_guard(middle + reach, y):
					nearest = reach
		if nearest == middle - left:
			continue
		for x: float in [middle - nearest, middle + nearest]:
			var foot := Vector2(x, y + 1 + GUARD_FOOT) * tile
			strewn.append([look.guard, ArtTexture.snap(foot - Vector2(size.x / 2.0, size.y))])


func _takes_guard(x: float, y: int) -> bool:
	var cell := Vector2i(floori(x), y)
	return _map.is_face(cell) and _map.is_plain(cell + Vector2i.DOWN)


## Duas poças por tela: a grande aos pés de uma tocha, que se vê nela, e a
## pequena em qualquer lugar.
func _flood() -> void:
	var size := ChapterRooms.ROOM_TILES
	for y: int in range(area.position.y, area.end.y, size.y):
		for x: int in range(area.position.x, area.end.x, size.x):
			var screen := Rect2i(Vector2i(x, y), size)
			var lit: Array[Vector2i] = []
			for corner: Vector2 in torches:
				var cell := ChapterMap.cell_of(corner)
				if screen.has_point(cell):
					lit.append(cell + Vector2i(-1, 1))
			_pour(lit, WIDE_POOLS)
			var cells: Array[Vector2i] = []
			for index: int in size.x * size.y:
				cells.append(screen.position + Vector2i(index % size.x, index / size.x))
			_pour(cells, SMALL_POOLS)


## Abre uma poça na primeira casa sorteada em que ela cabe inteira.
func _pour(corners: Array[Vector2i], pools: Array[Rect2i]) -> void:
	corners.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _lot(a) < _lot(b))
	for corner: Vector2i in corners:
		var pool := pools[chance(corner, 6) % pools.size()]
		var place := Rect2i(corner, pool.size)
		if place.intersects(emblem) or not _is_open(place):
			continue
		if puddles.all(func(other: Array) -> bool: return corner.distance_to(other[1]) >= POOL_GAP):
			pool.position.y += look.water * POOL_ROWS
			puddles.append([pool, corner])
			return


## Ossos, neve e afins: poucos, junto das paredes e fora do caminho.
func _strew() -> void:
	if look.floor_props.is_empty():
		return
	var cells: Array[Vector2i] = []
	for y: int in range(area.position.y, area.end.y):
		for x: int in range(area.position.x, area.end.x):
			if _takes_litter(Vector2i(x, y)):
				cells.append(Vector2i(x, y))
	cells.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _lot(a) < _lot(b))
	var chosen: Array[Vector2i] = []
	var most := LITTER * area.get_area() / (ChapterRooms.ROOM_TILES.x * ChapterRooms.ROOM_TILES.y)
	for cell: Vector2i in cells:
		if chosen.size() >= most:
			break
		if chosen.all(func(other: Vector2i) -> bool: return other.distance_to(cell) >= LITTER_GAP):
			chosen.append(cell)
	var tile := TileAtlas.TILE
	for cell: Vector2i in chosen:
		var prop: Texture2D = look.floor_props[chance(cell, 8) % look.floor_props.size()]
		var size := prop.get_size()
		var corner := Vector2((tile - size.x) / 2.0, tile - size.y - 4.0)
		strewn.append([prop, Vector2(cell) * tile + ArtTexture.snap(corner)])


## A vez da casa no sorteio do que fica no chão.
func _lot(cell: Vector2i) -> int:
	return chance(cell, 5) * 1000 + cell.x


func _takes_litter(cell: Vector2i) -> bool:
	if not _map.is_plain(cell):
		return false
	for puddle: Array in puddles:
		if Rect2i(puddle[1], (puddle[0] as Rect2i).size).has_point(cell):
			return false
	var place := Vector2i(
		posmod(cell.x, ChapterRooms.ROOM_TILES.x), posmod(cell.y, ChapterRooms.ROOM_TILES.y)
	)
	if place.x >= PATH_COLUMNS.x and place.x <= PATH_COLUMNS.y:
		return false
	if place.y >= PATH_ROWS.x and place.y <= PATH_ROWS.y:
		return false
	for step: Vector2i in [Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
		if _map.is_wall(cell + step):
			return true
	return false
